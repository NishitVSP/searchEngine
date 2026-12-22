"""Paired-query bootstrap of the routed-W vs exhaustive-BM25 ladder slope and its 100B extrapolation (OLS and
endpoint-anchored), from an e10-wr-v2 results folder with sizes 3M, 10M and 138M (pools + judge.txt.gz).
BM25 ties are broken as trec_eval does (docno descending), so means reproduce the published table.
  python python/e10_extrap.py RESULTS_DIR  -> RESULTS_DIR/extrap.json"""
import gzip, json, math, random, sys
from pathlib import Path
L = Path(sys.argv[1])
sizes = {"n3000000": 3000658, "n10000000": 9999204, "full": 138364198}
judge = {}
for l in gzip.open(L / "judge.txt.gz", "rt"):
    q, d, s = l.split(); judge[(q, d)] = float(s)
def run(p, trec_ties=False):
    by = {}
    for l in open(p):
        q, _, d, r, sc, *_ = l.split(); by.setdefault(q, []).append((int(r), d, float(sc)))
    if trec_ties:  # trec_eval: score descending, then docno descending
        return {q: [d for _, d, _ in sorted(sorted(v, key=lambda t: t[1], reverse=True), key=lambda t: -t[2])] for q, v in by.items()}
    return {q: [d for _, d, _ in sorted(v)] for q, v in by.items()}
def ndcg(ranked, g):
    dcg = sum(g.get(d, 0) / math.log2(i + 2) for i, d in enumerate(ranked[:10]))
    ideal = sum(v / math.log2(i + 2) for i, v in enumerate(sorted(g.values(), reverse=True)[:10]))
    return dcg / ideal if ideal else 0.0
X = [math.log10(sizes[n]) for n in sizes]; x100 = math.log10(100e9); xend = X[-1]
def ols(y):
    mx = sum(X) / 3; my = sum(y) / 3
    b = sum((a - mx) * (c - my) for a, c in zip(X, y)) / sum((a - mx) ** 2 for a in X)
    return b, my - b * mx
out = {}
for s in ("dl21", "dl22"):
    g = {}
    for l in open(L / f"{s}.qrels"):
        q, _, d, r = l.split(); g.setdefault(q, {})[d] = int(r)
    qs = sorted(q for q in g if any(v > 0 for v in g[q].values()))
    per = {}
    for n in sizes:
        rr = run(L / "runs" / f"routed160-{n}-{s}.trec"); bf = run(L / "runs" / f"full160-{n}-{s}.trec", True)
        w = {q: sorted(rr.get(q, []), key=lambda d, q=q: (-judge[(q, d)], rr[q].index(d))) for q in qs}
        per[n] = {q: (ndcg(w[q], g[q]), ndcg(bf.get(q, []), g[q])) for q in qs}
    means = {n: (sum(v[0] for v in per[n].values()) / len(qs), sum(v[1] for v in per[n].values()) / len(qs)) for n in sizes}
    def stats(sample):
        y = [sum(per[n][q][0] - per[n][q][1] for q in sample) / len(sample) for n in sizes]
        b, a = ols(y)
        return b, a + b * x100, y[-1] + b * (x100 - xend), a
    b, ols100, anch100, a = stats(qs)
    rng = random.Random(2024 + len(s))
    bs = [stats([rng.choice(qs) for _ in qs]) for _ in range(10000)]
    ci = lambda i: (sorted(t[i] for t in bs)[250], sorted(t[i] for t in bs)[9749])
    out[s] = {"queries": len(qs), "W_routed": {n: means[n][0] for n in sizes}, "BM25_full": {n: means[n][1] for n in sizes},
              "diff": {n: means[n][0] - means[n][1] for n in sizes}, "slope_per_decade": b, "intercept_at_log10_1": a,
              "ols_at_100B": ols100, "anchored_at_100B": anch100, "ci95": {"slope": ci(0), "ols_at_100B": ci(1), "anchored_at_100B": ci(2)},
              "p_anchored_below_minus_0.010": sum(t[2] < -0.010 for t in bs) / len(bs)}
print(json.dumps(out, indent=1))
print("observed span (decades)", round(X[-1] - X[0], 3), "extrapolated", round(x100 - xend, 3), "ratio", round((x100 - xend) / (X[-1] - X[0]), 2), "size ratio", round(100e9 / 138364198))
json.dump(out, open(L / "extrap.json", "w"), indent=1)
