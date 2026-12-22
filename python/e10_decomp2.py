"""Error decomposition, corrected (fourth review, section 16): a telescoping sum of oracle-ceiling differences over a
chain of candidate pools, ending at the actual judged ranking, with signed terms where pools are not nested.

  Oracle@10(P) = DCG@10 of P's judged documents placed best-first / the collection's IDCG@10 (trec_eval linear gains).
  1 - actual = (1 - O(deepest)) + sum over adjacent pools (O(P_i) - O(P_i+1)) + (O(last pool) - actual)

usage: e10_decomp2.py QRELS JUDGE_LOGITS OUT.json NAME=RUN [NAME=RUN ...]
  pools from deepest to the judged pool (the last one is the pool the judge orders); JUDGE_LOGITS: "qid docid logit" or
  "set qid docid logit" lines.
"""
import json
import math
import sys
from collections import Counter


def run(path):
    by = {}
    for l in open(path):
        q, _, d, r, *_ = l.split()
        by.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


def dcg(g):
    return sum(x / math.log2(i + 2) for i, x in enumerate(g[:10]))


qrels_path, judge_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
pools = [(a.split("=", 1)[0], run(a.split("=", 1)[1])) for a in sys.argv[4:]]
g = {}
for l in open(qrels_path):
    q, _, d, r = l.split()
    g.setdefault(q, {})[d] = int(r)
judge = {}
for l in open(judge_path):
    f = l.split()
    q, d, s = (f[1], f[2], f[3]) if len(f) == 4 else (f[0], f[1], f[2])
    judge[(q, d)] = float(s)
qs = [q for q in g if any(v > 0 for v in g[q].values())]
last = pools[-1][1]


def oracle(pool, q):
    ideal = dcg(sorted(g[q].values(), reverse=True))
    return dcg(sorted((g[q].get(d, 0) for d in pool.get(q, [])), reverse=True)) / ideal


def actual_rank(q):
    p = last.get(q, [])
    return sorted(p, key=lambda d: (-judge.get((q, d), -1e9), p.index(d)))


def actual(q):
    ideal = dcg(sorted(g[q].values(), reverse=True))
    return dcg([g[q].get(d, 0) for d in actual_rank(q)]) / ideal


terms = [("missing beyond " + pools[0][0], lambda q: 1 - oracle(pools[0][1], q))]
for (na, pa), (nb, pb) in zip(pools, pools[1:]):
    terms.append((f"{na} -> {nb}", lambda q, pa=pa, pb=pb: oracle(pa, q) - oracle(pb, q)))
terms.append(("judge ordering of " + pools[-1][0], lambda q: oracle(last, q) - actual(q)))
per = {q: [f(q) for _, f in terms] for q in qs}
mean = [sum(per[q][i] for q in qs) / len(qs) for i in range(len(terms))]
neg = [sum(per[q][i] < -1e-12 for q in qs) for i in range(len(terms))]
dominant = Counter(max(range(len(terms)), key=lambda i: per[q][i]) for q in qs)
ceil = {n: sum(oracle(p, q) for q in qs) / len(qs) for n, p in pools}
act = sum(actual(q) for q in qs) / len(qs)
# relevant documents (grade >= 2, or >= 1 when the set has no grade 2) by where they are
rel_min = 2 if any(v >= 2 for q in qs for v in g[q].values()) else 1
where = Counter()
for q in qs:
    rel = {d for d, v in g[q].items() if v >= rel_min}
    top10 = set(actual_rank(q)[:10])
    for d in rel:
        if d not in pools[0][1].get(q, []):
            where["absent from " + pools[0][0]] += 1
        elif any(d not in p.get(q, []) for _, p in pools[1:]):
            first_missing = next(n for n, p in pools[1:] if d not in p.get(q, []))
            where["lost before " + first_missing] += 1
        elif d in top10:
            where["reached the judge, in its top 10"] += 1
        else:
            where["reached the judge, below its top 10"] += 1
unjudged = sum(1 for q in qs for d in actual_rank(q)[:10] if d not in g[q]) / (10 * len(qs))
res = {"queries": len(qs), "ceilings": ceil, "actual": act, "terms": {n: m for (n, _), m in zip(terms, mean)},
       "queries_with_negative_term": {n: k for (n, _), k in zip(terms, neg)},
       "queries_dominated_by": {terms[i][0]: k for i, k in dominant.items()},
       "relevant_docs_by_fate": dict(where), "relevance_threshold": rel_min, "unjudged_share_of_actual_top10": unjudged,
       "check_sum": sum(mean), "check_1_minus_actual": 1 - act}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
