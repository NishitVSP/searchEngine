#!/usr/bin/env python3
"""26A serving demo: the measured U path through the live request handler (se e38-serve) on a local shard.

  python3 scripts/serve_demo.py [--index DIR --queries TSV --route FILE --budgets TSV --se BIN --n 300]

Defaults point at the laptop's v1 shard 0 and its frozen t2kval routes; for the 104.9M-page shard pass the e31-runner
prep outputs. It prints the required inputs and exits 0 when any is missing. Nothing is downloaded. When everything is
present it (1) writes the E31 manifest if absent and a generation stamp, (2) serves N requests closed-loop with four
workers and prints a normal reply and any retried one by ordinal, (3) checks every served digest against the
independent in-process exact oracle (se e31-check, V/R/S/U agreement), (4) sends a stale-generation request and an
out-of-range route and shows both are rejected, and (5) shows that strict U refuses to start without a manifest.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=str(HOME / "se-runs/e23b-v1/p0/idx"))
    ap.add_argument("--queries", default=str(HOME / "se-runs/e27/t2ktrain.tsv"))
    ap.add_argument("--route", default=str(HOME / "se-runs/e27/t2ktrain/w/0/q.route"))
    ap.add_argument("--budgets", default=str(HOME / "se-runs/e27/t2ktrain/w/0/budgets-q3.tsv"))
    ap.add_argument("--se", default=shutil.which("se") or str(HOME / "se-target/release/se"))
    ap.add_argument("--n", type=int, default=1600)
    a = ap.parse_args()
    I = Path(a.index)
    need = [("engine binary (cargo build --release -p se)", Path(a.se))] + \
        [(f"index file {f}", I / f) for f in ("meta.json", "postings.bin", "terms.fst", "docs.bin", "rstats-64.bin")] + \
        [("queries (qid<TAB>text)", Path(a.queries)), ("router output (qid<TAB>r1,r2,...)", Path(a.route)),
         ("per-query budgets (qid<TAB>ranges)", Path(a.budgets))]
    missing = [(w, p) for w, p in need if not p.exists()]
    if missing:
        print("serve demo: required local inputs (nothing is downloaded):")
        for w, p in need:
            print(f"  [{'ok' if p.exists() else 'MISSING'}] {w}: {p}")
        print("Missing inputs; nothing run.")
        return 0
    env = dict(os.environ, SE_POSTINGS_ADVICE="lookahead-heads", SE_LOOKAHEAD_KB="32")
    run = lambda *c, **k: subprocess.run([str(x) for x in c], capture_output=True, text=True, env=env, check=True, **k)
    T = Path(tempfile.mkdtemp(prefix="se-demo-"))
    man = I / "e31-manifest.json"
    if not man.exists():
        run(a.se, "e31-manifest", "--index", I, "--ranges", 64)
    run(a.se, "e38-verify", "--index", I, "--manifest", man, "--stamp", T / "stamp.json")
    B = {l.split()[0]: int(l.split()[1]) for l in open(a.budgets)}
    R = {}
    for l in open(a.route):
        q, rs = l.rstrip("\n").split("\t")
        R[q] = [int(x) for x in rs.split(",") if x]
    with open(T / "q.tsv", "w", encoding="utf-8") as fq, open(T / "req.jsonl", "w", encoding="utf-8") as fr:
        for i, l in enumerate(open(a.queries, encoding="utf-8")):
            if i == a.n:
                break
            q, t = l.rstrip("\n").split("\t", 1)
            fq.write(l if l.endswith("\n") else l + "\n")
            fr.write(json.dumps({"ord": i, "q": t, "route": R.get(q, []), "budget": B.get(q, 4)}) + "\n")
    srv = f"{a.se} e38-serve --index {I} --floor --engine u --manifest {man} --stamp {T}/stamp.json --workers 4 --summary {T}/srv.json"
    run(sys.executable, ROOT / "python/e38_load.py", "run", "--server", srv, "--requests", T / "req.jsonl", "--mode", "closed:4",
        "--out", T / "served.tsv", "--summary", T / "served.json", "--summary-in", T / "srv.json", cwd=ROOT)
    s = json.load(open(T / "served.json"))
    rows = [l.rstrip("\n").split("\t") for l in open(T / "served.tsv")][1:]
    print(json.dumps({"served": s["requests"], "errors": s["errors"], "missing": s["missing"], "retried": s["retried"],
                      "generation": s["generation"], "req_per_s": round(s["req_per_s"], 1)}))
    print("normal reply, ordinal", rows[0][0], "digest", rows[0][-1])
    retried = [r for r in rows if r[-2] == "1"]
    print("retried reply:", ("ordinal " + retried[0][0] + " digest " + retried[0][-1]) if retried else "none in this slice")
    # the independent direct path (se e31-bench, one worker) over the same requests: identical reply digests
    run(a.se, "e31-bench", "--index", I, "--queries", T / "q.tsv", "--route", a.route, "--budgets", a.budgets, "--floor",
        "--arm", "U", "--workers", 1, "--manifest", man, "--out", T / "direct.tsv")
    with open(T / "direct.tsv") as f:
        h = f.readline().rstrip("\n").split("\t")
        direct = {r[0]: r[h.index("digest")] for r in (l.rstrip("\n").split("\t") for l in f)}
    served = {r[0]: r[-1] for r in rows if r[-3] == "1"}
    print("served digests equal to the direct path:", sum(direct.get(o) == d for o, d in served.items()), "of", len(served))
    chk = run(a.se, "e31-check", "--index", I, "--queries", T / "q.tsv", "--route", a.route, "--budgets", a.budgets, "--floor",
              "--manifest", man, "--out", T / "check.jsonl").stdout
    print("exact oracle (V/R/S/U, stored vs direct bounds, plan + repair):", json.loads(chk)["summary"])
    for name, req in (("stale generation", {"id": 1, "op": "shallow", "q": "test query", "route": [0, 1], "budget": 2, "gen": "deadbeef"}),
                      ("route outside the shard", {"id": 2, "op": "shallow", "q": "test query", "route": [99], "budget": 2})):
        r = subprocess.run([a.se, "e17-serve", "--index", str(I), "--floor", "--engine", "u", "--manifest", str(man)],
                           input=json.dumps(req) + "\n", capture_output=True, text=True, env=env)
        print(f"{name}: {r.stdout.strip()[:200]}")
    r = subprocess.run([a.se, "e17-serve", "--index", str(I), "--floor", "--engine", "u"], input="", capture_output=True, text=True, env=env)
    print("strict U without a manifest:", (r.stderr.strip().splitlines() or ["(no error)"])[-1][:200])
    print("outputs:", T)
    return 0


if __name__ == "__main__":
    sys.exit(main())
