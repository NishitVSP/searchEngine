"""Round 29 reproduction (REGISTRY-29.md). Read-only: it never modifies tracked files (scratch goes to a temp dir).

  python3 scripts/reproduce_29.py --check          stdlib: registry frozen, summary recomputed, seals, bands recounted,
                                                   the validator's mutation suite, sanitized timing digests
  python3 scripts/reproduce_29.py --proof          stdlib: E79 worked example, properties, exhaustive tiny series,
                                                   mutants; E81 toy fixtures; demo parts 1-3
  python3 scripts/reproduce_29.py --cell NAME [I]  numpy + E73 kernel (R29_KERNEL, E73_SCRATCH): recompute saved band
                                                   cell I of band NAME from scratch and compare (1e-8 s)
  python3 scripts/reproduce_29.py --e78 ROW [I]    recompute an old 28L ACK screen cell with policy A (1e-8 s)
  python3 scripts/reproduce_29.py --screen-cell NAME GRID [I]   recompute a saved screen cell (e.g. a failed candidate)
  python3 scripts/reproduce_29.py --band NAME      the whole band again (about an hour on two threads)
"""
import gzip
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
D = ROOT / "runs/phase29"


def check():
    ok = True
    r = subprocess.run(["git", "show", "ef52ddd:docs/registry-29.json"], cwd=ROOT, capture_output=True)
    frozen = r.returncode == 0 and hashlib.sha256(r.stdout).digest() == hashlib.sha256((ROOT / "docs/registry-29.json").read_bytes()).digest()
    print("registry frozen at ef52ddd:", frozen)
    ok &= frozen or r.returncode != 0          # a tarball without git history skips this check
    import e29_summary as S
    s = S.build()
    same = json.dumps(s, sort_keys=True) == json.dumps(json.loads((D / "summary.json").read_text()), sort_keys=True)
    print("summary recomputed from aggregates equals the committed summary:", same, s["counts"])
    ok &= same
    import e29_validate as V
    v = V.check_all()
    print("bands recounted from cells:", v["bands"])
    print("validator mutations caught:", v["mutations_caught"], "of", v["mutations_total"])
    ok &= v["mutations_caught"] == v["mutations_total"]
    for name, key in (("e80-busy-deltas.json.gz", ("e80-live.json", "deltas_sha256")), ("e82-deltas.json.gz", ("e82-transport.json", "deltas_sha256"))):
        with gzip.open(D / name, "rt", encoding="utf-8") as g:
            body = g.read()
        want = json.loads((D / key[0]).read_text())[key[1]]
        good = hashlib.sha256(body.encode()).hexdigest() == want
        print(name, "digest matches its analysis:", good)
        ok &= good
    print("check", "ok" if ok else "FAILED")
    return ok


def proof():
    import e79_gate as G
    ok, ex = G.worked_example()
    p = G.props(500)
    e = G.exhaustive()
    m = G.mutants()
    print("E79 worked example:", ok, ex["V_r"], ex["V_ack"], ex["A_r"])
    print("E79 properties:", p, "| exhaustive:", e, "| mutants caught:", sum(v is not None for v in m.values()), "of", len(m))
    import e81_quota as Q
    print("E81 quota rows N=5 m=3:", [Q.quota_row(t, 3, 5) for t in range(3)])
    bad, why = Q.turn([(0, 2)] * 4, 4, None, 0, [0] * 4, False)
    print("E81 infeasible toy rejected:", bad is None, why["kind"])
    subprocess.run([sys.executable, "-B", str(ROOT / "scripts/demo_29.py"), "--part", "1"], check=True)
    good = ok and p["failures"] == 0 and e["failures"] == 0 and all(v is not None for v in m.values()) and bad is None
    print("proof", "ok" if good else "FAILED")
    return good


def cell(name, i=0):
    import e83_grid as Gd
    import e83_replay as E
    os.environ.setdefault("E73_SCRATCH", tempfile.mkdtemp(prefix="r29-"))
    binp = os.environ["R29_KERNEL"]
    res = json.loads((D / f"e83-band-{name}.json").read_text())
    with gzip.open(D / f"e83-band-{name}.cells.json.gz", "rt") as g:
        cells = json.loads(g.read())
    c = cells[int(i)]
    jobs, _ = Gd.branch_jobs(res["branch"], "band", binp)
    key = (c["view"], c["lost"], c["tick"], c["seed"])
    job = next(j for j in jobs if (j["spec"]["view"], j["spec"].get("lost"), j["spec"]["tick"], j["spec"]["seed"]) == key)
    job = job | {"actives": (c["active"],)}
    got = E.cell(job)[0]
    d = abs(got["p99"] - c["p99"]) / 1e3, abs(got["judge_p99"] - c["judge_p99"]) / 1e3
    same = d[0] <= 1e-8 and d[1] <= 1e-8 and got["passes_e76"] == c["passes_e76"]
    print(json.dumps({"band": name, "cell": int(i), "key": list(key) + [c["active"]], "p99_err_s": d[0], "judge_err_s": d[1], "verdict_equal": got["passes_e76"] == c["passes_e76"], "ok": same}))
    return same


def screen_cell(name, grid, i=0):
    import e83_grid as Gd
    import e83_replay as E
    os.environ.setdefault("E73_SCRATCH", tempfile.mkdtemp(prefix="r29-"))
    binp = os.environ["R29_KERNEL"]
    res = json.loads((D / f"e83-screen-{name}.json").read_text())
    with gzip.open(D / f"e83-screen-{name}.{grid}.cells.json.gz", "rt") as g:
        cells = json.loads(g.read())
    c = cells[int(i)]
    jobs, _ = Gd.branch_jobs(res["branch"], grid, binp)
    key = (c["view"], c["lost"], c["tick"], c["seed"])
    job = next(j for j in jobs if (j["spec"]["view"], j["spec"].get("lost"), j["spec"]["tick"], j["spec"]["seed"]) == key) | {"actives": (c["active"],)}
    got = E.cell(job)[0]
    d = abs(got["p99"] - c["p99"]) / 1e3
    ok = d <= 1e-8 and got["passes_e76"] == c["passes_e76"]
    print(json.dumps({"screen": name, "grid": grid, "cell": int(i), "passes": c["passes_e76"], "p99_err_s": d, "verdict_equal": got["passes_e76"] == c["passes_e76"], "ok": ok}))
    return ok


def e78(row, i=0):
    import e83_grid as Gd
    import e83_replay as E
    os.environ.setdefault("E73_SCRATCH", tempfile.mkdtemp(prefix="r29-"))
    binp = os.environ["R29_KERNEL"]
    r = E.ROWS[row]
    old = json.loads((ROOT / f"runs/phase28l/e78-screen-{r['e78']}.json").read_text())["cells"]["ack"][int(i)]
    S = r["S_C0_ns"]
    pairs = Gd.e78_pairs(row)
    plan = E.make_plan("C0", r["H"], old["lost"])
    spec = E.spec_for(row, old["view"], old["lost"], old["tick"], old["seed"])
    got = E.cell({"binp": binp, "spec": spec, "plan": plan, "policy": "A", "S": S, "B": S // 3, "pairs": pairs, "offset": E.offset_for(old["seed"], len(pairs)),
                  "actives": (old["active"],), "scratch": os.environ["E73_SCRATCH"]})[0]
    d = abs(got["p99"] - old["p99"]) / 1e3
    print(json.dumps({"row": row, "cell": int(i), "p99_err_s": d, "verdict_equal": got["passes_e76"] == old["passes_e76"], "ok": d <= 1e-8 and got["passes_e76"] == old["passes_e76"]}))
    return d <= 1e-8


def band(name):
    import e83_grid as Gd
    import e83_replay as E
    os.environ.setdefault("E73_SCRATCH", tempfile.mkdtemp(prefix="r29-"))
    res = json.loads((D / f"e83-band-{name}.json").read_text())
    jobs, _ = Gd.branch_jobs(res["branch"], "band", os.environ["R29_KERNEL"])
    cells = E.run_pool(jobs, stop_first=True)
    with gzip.open(D / f"e83-band-{name}.cells.json.gz", "rt") as g:
        old = {E.ckey(c): c for c in json.loads(g.read())}
    worst = max(abs(c["p99"] - old[E.ckey(c)]["p99"]) / 1e3 for c in cells if E.ckey(c) in old)
    print(json.dumps({"band": name, "cells": len(cells), "max_p99_err_s": worst, "verdicts_equal": all(c["passes_e76"] == old[E.ckey(c)]["passes_e76"] for c in cells if E.ckey(c) in old)}))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "--check":
        sys.exit(0 if check() else 1)
    if a[0] == "--proof":
        sys.exit(0 if proof() else 1)
    if a[0] == "--cell":
        sys.exit(0 if cell(a[1], a[2] if len(a) > 2 else 0) else 1)
    if a[0] == "--e78":
        sys.exit(0 if e78(a[1], a[2] if len(a) > 2 else 0) else 1)
    if a[0] == "--screen-cell":
        sys.exit(0 if screen_cell(a[1], a[2], a[3] if len(a) > 3 else 0) else 1)
    if a[0] == "--band":
        band(a[1])
        sys.exit(0)
    raise SystemExit(__doc__)
