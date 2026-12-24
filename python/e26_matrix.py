"""E26b (E26.md, directive 24E §5): matched quality matrix over routing arms and judge depths.

Layout: ROOT/<set>/x/<shard>/{meta.json, q.qt.jsonl, b0-<arm>.jsonl} for shards 0..S-1 (se e17-shard --only b0 --k 320
on frozen domains), ROOT/<set>.tsv the set's queries.
  e26_matrix.py merge ROOT SET S ARM...       manifest checks (S shards, every qid in every arm, nested Q..Q+3 domains),
                                              global top 320 per arm by (-score*unit, shard ordinal, internal id) -> pools
  e26_matrix.py pairs ROOT OUT SET...         union of (set, qid, external id) over every arm's 320 pool; df.json from the
                                              shards' q.qt.jsonl (summed); query files
  e26_matrix.py texts OUT PASSAGES.jsonl.zst  passage texts for the pairs (v1)
  e26_matrix.py evaluate ROOT OUT SET QRELS [COHORT=qidfile ...]
                                              per (arm, depth) metric (dev*: MRR@10 grade >= 1; else nDCG@10 trec gains),
                                              prespecified contrasts and the interaction, 10,000 paired draws, seed 2406
"""
import gzip
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from math import isfinite, log2
from pathlib import Path

import numpy as np

DEPTHS = (160, 192, 224, 256, 320)
NEST = ("Q", "Q1", "Q2", "Q3")


def merge320(rows_by_sid, units, expected_shards):
    """Directive 24E §5 reference: one global list of external ids (as str) for one query and arm."""
    assert set(rows_by_sid) == set(units) == set(range(expected_shards))
    flat = []
    for sid in range(expected_shards):
        unit = units[sid]
        if not isfinite(unit) or unit <= 0:
            raise ValueError("invalid score unit")
        for external_id, integer_score, internal_id in rows_by_sid[sid]:
            flat.append((-(integer_score * unit), sid, internal_id, external_id))
    flat.sort()
    if len({row[3] for row in flat}) != len(flat):
        raise ValueError("unexpected repeated external ID")
    return [str(row[3]) for row in flat[:max(DEPTHS)]]


def evaluate_prefix(pool, depth, logits, rel, dev=False):
    """Directive 24E §5 reference: the judge orders the first `depth` candidates; MRR@10 (dev) or nDCG@10."""
    prefix = pool[:depth]
    if not all(isfinite(logits[d]) for d in prefix):
        raise ValueError("invalid logit")
    order = sorted(range(len(prefix)), key=lambda j: (-logits[prefix[j]], j))
    gains = [rel.get(prefix[j], 0) for j in order[:10]]
    if dev:
        return next((1.0 / r for r, g in enumerate(gains, 1) if g >= 1), 0.0)

    def dcg(xs):
        return sum(x / log2(j + 2) for j, x in enumerate(xs[:10]))
    ideal = dcg(sorted(rel.values(), reverse=True))
    return dcg(gains) / ideal if ideal else 0.0


def merge(root, s, S, *arms):
    """Streaming: the S shard files of every arm are read in lockstep, one query at a time (memory per query only)."""
    root, S = Path(root), int(S)
    qids = [l.split("\t", 1)[0] for l in open(root / f"{s}.tsv", encoding="utf-8")]
    units = {}
    for sid in range(S):
        d = root / s / "x" / str(sid)
        if not (d / "meta.json").exists():
            raise SystemExit(f"invalid run: shard {sid} manifest missing")
        units[sid] = float(json.loads((d / "meta.json").read_text())["score_unit"])
    files = {a: [open(root / s / "x" / str(sid) / f"b0-{a}.jsonl") for sid in range(S)] for a in arms}
    chain = [a for a in NEST if a in arms] + (["H"] if "H" in arms else [])
    viol = 0
    pools = {a: {} for a in arms}
    fph = {a: hashlib.sha256() for a in arms}
    nranges = {a: 0 for a in arms}
    for q in qids:
        doms = {}
        for a in arms:
            rows_by_sid = {}
            for sid in range(S):
                line = files[a][sid].readline()
                if not line:
                    raise SystemExit(f"invalid run: shard {sid} arm {a} ends before qid {q}")
                r = json.loads(line)
                if r["qid"] != q:
                    raise SystemExit(f"invalid run: shard {sid} arm {a} has qid {r['qid']} where {q} was expected")
                rows_by_sid[sid] = [(h[0], h[1], h[2]) for h in r["b0"]]
                doms[(a, sid)] = r["domain"]
                fph[a].update(json.dumps(r["domain"]).encode())
                nranges[a] += len(r["domain"])
            pools[a][q] = merge320(rows_by_sid, units, S)
        for sid in range(S):
            for x, y in zip(chain, chain[1:]):
                if not set(doms[(x, sid)]) <= set(doms[(y, sid)]):
                    viol += 1
    for a in arms:
        for sid in range(S):
            if files[a][sid].readline():
                raise SystemExit(f"invalid run: shard {sid} arm {a} has extra records")
    rec = {"set": s, "queries": len(qids), "shards": S, "arms": list(arms), "nesting_violations": viol,
           "domain_fingerprints": {a: fph[a].hexdigest()[:16] for a in arms},
           "mean_ranges_per_shard_query": {a: nranges[a] / (len(qids) * S) for a in arms},
           "short_pools": {a: sum(len(pools[a][q]) < max(DEPTHS) for q in qids) for a in arms}}
    (root / s / "pools.json").write_text(json.dumps({"meta": rec, "pools": pools}))
    print(json.dumps(rec))
    if viol:
        raise SystemExit("invalid run: nested domains violated")


def pairs(root, out, *sets):
    root, out = Path(root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    seen = set()
    if (out / "pairs.tsv").exists():          # union with pairs already listed (a second layout of the same corpus)
        seen = {tuple(l.rstrip("\n").split("\t")) for l in open(out / "pairs.tsv")}
    df = defaultdict(lambda: defaultdict(int))
    n_docs = 0
    for s in sets:
        P = json.loads((root / s / "pools.json").read_text())["pools"]
        for a, pq in P.items():
            for q, pool in pq.items():
                for d in pool:
                    seen.add((s, q, d))
        n = 0
        for d in sorted((root / s / "x").iterdir(), key=lambda p: int(p.name)):
            n += int(json.loads((d / "meta.json").read_text())["docs"])
            for l in open(d / "q.qt.jsonl", encoding="utf-8"):
                r = json.loads(l)
                for x in r["stems"]:
                    df[f"{s}\t{r['qid']}"][x["stem"]] += x["df"]
        n_docs = n
        (out / f"{s}.tsv").write_bytes((root / f"{s}.tsv").read_bytes())
    with open(out / "pairs.tsv", "w") as f:
        for p in sorted(seen):
            f.write("\t".join(p) + "\n")
    new = {k: dict(v) for k, v in df.items()}
    if (out / "df.json").exists():            # corpus-wide statistics must agree between layouts
        old = json.loads((out / "df.json").read_text())
        assert old["n_docs"] == n_docs, (old["n_docs"], n_docs)
        for k, v in new.items():
            if k in old["df"] and old["df"][k] != v:
                raise SystemExit(f"document frequencies differ between layouts for {k}")
        old["df"].update(new); new = old["df"]
    (out / "df.json").write_text(json.dumps({"n_docs": n_docs, "df": new}))
    print(json.dumps({"sets": list(sets), "pairs": len(seen), "n_docs": n_docs}))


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


def boot(diffs_by_name, n, seed=2406, draws=10000, chunk=500):
    """Shared paired resampling (the same qid indices for every contrast), drawn in chunks to bound memory."""
    rng = np.random.default_rng(seed)
    means = {k: [] for k in diffs_by_name}
    left = draws
    while left:
        c = min(chunk, left); left -= c
        idx = rng.integers(0, n, size=(c, n))
        for k, v in diffs_by_name.items():
            means[k].append(v[idx].mean(axis=1))
    return {k: [float(np.quantile(np.concatenate(m), .025)), float(np.quantile(np.concatenate(m), .975))] for k, m in means.items()}


def evaluate(root, out, s, qrels, *cohorts):
    root, out = Path(root), Path(out)
    dev = s.startswith("dev") or s.startswith("t2k")
    rel = defaultdict(dict)
    for l in open(qrels):
        q, _, d, g = l.split()
        rel[q][d] = int(g)
    logits = {}
    for f in sorted(out.glob("judge-*.tsv")):
        for l in open(f):
            ss, q, d, z = l.split()
            if ss == s:
                logits[(q, d)] = float(z)
    P = json.loads((root / s / "pools.json").read_text())["pools"]
    qids = [l.split("\t", 1)[0] for l in open(root / f"{s}.tsv", encoding="utf-8")]
    qids = [q for q in qids if q in rel]                    # assessed queries only (all of them; empty pools score 0)
    M = {}
    for a, pq in P.items():
        for dep in DEPTHS:
            M[(a, dep)] = np.array([evaluate_prefix(pq[q], dep, {d: logits[(q, d)] for d in pq[q][:dep]}, rel[q], dev) for q in qids])
    cohort_sets = {"all": set(qids)}
    tag = next((c.split("=", 1)[1] for c in cohorts if c.startswith("tag=")), "")
    cohorts = [c for c in cohorts if not c.startswith("tag=")]
    for c in cohorts:
        name, f = c.split("=", 1)
        ids = {l.split("\t", 1)[0].strip() for l in open(f) if l.strip()}
        cohort_sets[name] = ids & set(qids)
        cohort_sets[name + "_complement"] = set(qids) - ids
    res = {"set": s, "metric": "MRR@10" if dev else "nDCG@10", "queries": len(qids), "cohorts": {}}
    arms = list(P)
    for cname, cq in cohort_sets.items():
        mask = np.array([q in cq for q in qids])
        n = int(mask.sum())
        if n == 0:
            continue
        cell = {f"{a}/{d}": float(M[(a, d)][mask].mean()) for a in arms for d in DEPTHS}
        diffs = {}
        def add(name, x, y):
            if x in M and y in M:
                diffs[name] = (M[x] - M[y])[mask]
        add("Q3/160-Q/160", ("Q3", 160), ("Q", 160))
        add("Q3/320-Q3/160", ("Q3", 320), ("Q3", 160))
        add("Q2/160-Q3/160", ("Q2", 160), ("Q3", 160))
        add("Q2/160-Q/160", ("Q2", 160), ("Q", 160))
        add("Q1/160-Q/160", ("Q1", 160), ("Q", 160))
        for d in DEPTHS:
            add(f"Q3/{d}-Q3/160", ("Q3", d), ("Q3", 160))
            add(f"H/{d}-Q3/{d}", ("H", d), ("Q3", d))
            add(f"H/{d}-Q/{d}", ("H", d), ("Q", d))
        if ("Q", 320) in M and ("Q3", 320) in M:
            diffs["interaction"] = ((M[("Q3", 320)] - M[("Q3", 160)]) - (M[("Q", 320)] - M[("Q", 160)]))[mask]
        ci = boot(diffs, n)
        res["cohorts"][cname] = {"queries": n, "means": cell,
                                 "contrasts": {k: {"diff": float(v.mean()), "ci95": ci[k], "wins": int((v > 0).sum()), "losses": int((v < 0).sum())}
                                               for k, v in diffs.items()}}
    pq = {f"{a}/{d}": [float(x) for x in M[(a, d)]] for a in arms for d in DEPTHS}
    sfx = f"{s}-{tag}" if tag else s
    (out / f"eval-{sfx}.json").write_text(json.dumps(res, indent=1))
    with gzip.open(out / f"perquery-{sfx}.json.gz", "wt") as f:
        json.dump({"qids": qids, "scores": pq}, f)
    print(json.dumps({c: {k: round(v["diff"], 4) for k, v in r["contrasts"].items() if "/" in k and k.count("/") == 2 and k.endswith("/160")} for c, r in res["cohorts"].items()}))


def verify(root, s, S, *arms):
    """True K160 (b0-<arm>-k160.jsonl) against the K320 merge cut at 160: ordered external-id equality per query."""
    root, S = Path(root), int(S)
    pools = json.loads((root / s / "pools.json").read_text())["pools"]
    units = {sid: float(json.loads((root / s / "x" / str(sid) / "meta.json").read_text())["score_unit"]) for sid in range(S)}
    rec = {}
    for a in arms:
        fs = [open(root / s / "x" / str(sid) / f"b0-{a}-k160.jsonl") for sid in range(S)]
        same = n = 0
        while True:
            lines = [f.readline() for f in fs]
            if not lines[0]:
                break
            rs = [json.loads(l) for l in lines]
            q = rs[0]["qid"]
            assert all(r["qid"] == q for r in rs)
            flat = sorted((-(h[1] * units[sid]), sid, h[2], str(h[0])) for sid, r in enumerate(rs) for h in r["b0"])
            same += [x[3] for x in flat[:160]] == pools[a][q][:160]
            n += 1
        rec[a] = {"queries": n, "ordered_equal": same}
    (root / s / "verify-k160.json").write_text(json.dumps(rec, indent=1))
    print(json.dumps({s: rec}))
    if any(v["ordered_equal"] != v["queries"] for v in rec.values()):
        raise SystemExit("K160 verification mismatch: quarantine")


def trec(b0file, out):
    """A TREC-format listing of a b0 file's local hits (external ids), for the text exporter."""
    with open(out, "w") as f:
        for l in open(b0file):
            r = json.loads(l)
            for i, h in enumerate(r["b0"]):
                f.write(f"{r['qid']} Q0 {h[0]} {i + 1} {h[1]} x\n")


if __name__ == "__main__":
    {"trec": trec, "merge": merge, "verify": verify, "pairs": pairs, "texts": texts, "evaluate": evaluate}[sys.argv[1]](*sys.argv[2:])
