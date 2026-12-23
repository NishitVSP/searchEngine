"""E23b v1 judged trial (E23.md): Q's pools against Q + threshold-guided expansion, judged by the same MiniLM (E13g inputs).

  e23_trial.py gather OUT SET CAP XDIR...   global top 160 per query (full key) for base and cap: runs, pairs.tsv, df.json
  e23_trial.py texts OUT PASSAGES.jsonl.zst  the passages of every pair (texts.jsonl)
  e23_trial.py report OUT SET CAP QRELS      judged metric (dev: MRR@10, grade >= 1; DL: nDCG@10, trec_eval gains) for
                                             base and extended, paired difference with a 10,000-draw bootstrap (seed 2405)
"""
import json
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

K = 160


def load(d, name):
    return {json.loads(l)["qid"]: json.loads(l) for l in open(Path(d) / name)}


def top(sets, meta, q):
    keys = sorted((-(h[1] * meta[i]["score_unit"]), i, h[2], str(h[0])) for i, rows in enumerate(sets) for h in rows[q]["b0"])
    return [k[3] for k in keys[:K]]


def gather(out, s, cap, *xdirs):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); (out / "runs").mkdir(exist_ok=True)
    meta = [json.loads((Path(d) / "meta.json").read_text()) for d in xdirs]
    base = [load(d, "b0-base.jsonl") for d in xdirs]
    ext = [load(d, f"b0-x{cap}.jsonl") for d in xdirs]
    pairs = set()
    for name, sets in (("base", base), (f"x{cap}", ext)):
        with open(out / "runs" / f"{name}-{s}.trec", "w") as f:
            for q in sorted(sets[0]):
                for r, d in enumerate(top(sets, meta, q)):
                    f.write(f"{q} Q0 {d} {r + 1} {K - r} {name}\n")
                    pairs.add((s, q, d))
    with open(out / "pairs.tsv", "a") as f:
        for p in sorted(pairs):
            f.write("\t".join(p) + "\n")
    # document frequencies summed over the shards, as e19v2's gather
    df = defaultdict(lambda: defaultdict(int))
    n = 0
    for d in xdirs:
        n += int(json.loads((Path(d) / "meta.json").read_text())["docs"])
        for l in open(Path(d) / "q.qt.jsonl", encoding="utf-8"):
            r = json.loads(l)
            for x in r["stems"]:
                df[f"{s}\t{r['qid']}"][x["stem"]] += x["df"]
    p = out / "df.json"
    old = json.loads(p.read_text()) if p.exists() else {"n_docs": n, "df": {}}
    old["df"].update({k: dict(v) for k, v in df.items()})
    old["n_docs"] = n
    p.write_text(json.dumps(old))
    print(json.dumps({"set": s, "queries": len(base[0]), "pairs": len(pairs)}))


def texts(out, passages):
    out = Path(out)
    need = {l.rstrip("\n").split("\t")[2] for l in open(out / "pairs.tsv")}
    zs = subprocess.Popen(["zstd", "-dc", passages], stdout=subprocess.PIPE, text=True, encoding="utf-8")
    n = 0
    with open(out / "texts.jsonl", "w", encoding="utf-8") as f:
        for l in zs.stdout:
            i = l.find('"id": ') + 6
            j = l.find(",", i)
            if l[i:j] in need:
                f.write(l); n += 1
    zs.wait()
    print(json.dumps({"needed": len(need), "written": n}))


def metric(order, rel, s):
    if s.startswith("dev"):
        for i, d in enumerate(order[:10]):
            if rel.get(d, 0) >= 1:
                return 1.0 / (i + 1)
        return 0.0
    dcg = sum(rel.get(d, 0) / math.log2(i + 2) for i, d in enumerate(order[:10]))
    ideal = sorted(rel.values(), reverse=True)[:10]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def report(out, s, cap, qrels):
    out = Path(out)
    rel = defaultdict(dict)
    for l in open(qrels):
        q, _, d, g = l.split()
        rel[q][d] = int(g)
    logit = {}
    for f in sorted(out.glob("judge-*.tsv")):
        for l in open(f):
            ss, q, d, z = l.split()
            if ss == s:
                logit[(q, d)] = float(z)
    def runs(name):
        r = defaultdict(list)
        for l in open(out / "runs" / f"{name}-{s}.trec"):
            q, _, d, rank, *_ = l.split()
            r[q].append((int(rank), d))
        return {q: [d for _, d in sorted(v)] for q, v in r.items()}
    a, b = runs("base"), runs(f"x{cap}")
    qs = sorted(q for q in a if q in rel)
    def judged(pool, q):
        return [pool[i] for i in sorted(range(len(pool)), key=lambda j: (-logit[(q, pool[j])], j))]
    ja = np.array([metric(judged(a[q], q), rel[q], s) for q in qs])
    jb = np.array([metric(judged(b[q], q), rel[q], s) for q in qs])
    d = jb - ja
    rng = np.random.default_rng(2405)
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)]
    rec = {"set": s, "cap": int(cap), "queries": len(qs), "base": float(ja.mean()), "extended": float(jb.mean()),
           "diff": float(d.mean()), "ci95": [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
           "wins": int((d > 0).sum()), "losses": int((d < 0).sum()),
           "metric": "MRR@10" if s.startswith("dev") else "nDCG@10"}
    p = out / "trial.json"
    allr = json.loads(p.read_text()) if p.exists() else {}
    allr[s] = rec
    p.write_text(json.dumps(allr, indent=1))
    print(json.dumps(rec))


def gather_one(out, s, name, *xdirs):
    """Runs for one more pool (b0-<name>.jsonl) and the pairs not judged yet (pairs-new.tsv)."""
    out = Path(out)
    meta = [json.loads((Path(d) / "meta.json").read_text()) for d in xdirs]
    sets = [load(d, f"b0-{name}.jsonl") for d in xdirs]
    have = {tuple(l.rstrip("\n").split("\t")) for l in open(out / "pairs.tsv")}
    new = set()
    with open(out / "runs" / f"{name}-{s}.trec", "w") as f:
        for q in sorted(sets[0]):
            for r, d in enumerate(top(sets, meta, q)):
                f.write(f"{q} Q0 {d} {r + 1} {K - r} {name}\n")
                if (s, q, d) not in have:
                    new.add((s, q, d))
    with open(out / "pairs-new.tsv", "a") as f:
        for p in sorted(new):
            f.write("\t".join(p) + "\n")
    print(json.dumps({"set": s, "pool": name, "new_pairs": len(new)}))


def compare_pools(out, s, a_name, b_name, qrels):
    """Paired judged difference b - a (as report), into trial-<b>-vs-<a>.json."""
    out = Path(out)
    rel = defaultdict(dict)
    for l in open(qrels):
        q, _, d, g = l.split()
        rel[q][d] = int(g)
    logit = {}
    for f in sorted(out.glob("judge-*.tsv")):
        for l in open(f):
            ss, q, d, z = l.split()
            if ss == s:
                logit[(q, d)] = float(z)
    def runs(name):
        r = defaultdict(list)
        for l in open(out / "runs" / f"{name}-{s}.trec"):
            q, _, d, rank, *_ = l.split()
            r[q].append((int(rank), d))
        return {q: [d for _, d in sorted(v)] for q, v in r.items()}
    A, B = runs(a_name), runs(b_name)
    qs = sorted(q for q in A if q in rel)
    judged = lambda pool, q: [pool[i] for i in sorted(range(len(pool)), key=lambda j: (-logit[(q, pool[j])], j))]
    ja = np.array([metric(judged(A[q], q), rel[q], s) for q in qs])
    jb = np.array([metric(judged(B[q], q), rel[q], s) for q in qs])
    d = jb - ja
    rng = np.random.default_rng(2405)
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)]
    rec = {"set": s, "a": a_name, "b": b_name, "queries": len(qs), "a_mean": float(ja.mean()), "b_mean": float(jb.mean()),
           "diff": float(d.mean()), "ci95": [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
           "wins": int((d > 0).sum()), "losses": int((d < 0).sum())}
    p = out / f"trial-{b_name}-vs-{a_name}.json"
    allr = json.loads(p.read_text()) if p.exists() else {}
    allr[s] = rec
    p.write_text(json.dumps(allr, indent=1))
    print(json.dumps(rec))


if __name__ == "__main__":
    {"gather": gather, "gather_one": gather_one, "texts": texts, "report": report, "compare_pools": compare_pools}[sys.argv[1]](*sys.argv[2:])
