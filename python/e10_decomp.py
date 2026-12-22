"""Where routed W loses nDCG@10 at 138M (third review, section 17): ceilings of each candidate pool (best ordering by
the judgments, linear gains as trec_eval) against W's actual ordering, from an e10-wr-v2 results folder.
  python python/e10_decomp.py RESULTS_DIR OUT.json"""
import gzip, json, math, sys
from pathlib import Path
L = Path(sys.argv[1])
judge = {}
for l in gzip.open(L / "judge.txt.gz", "rt"):
    q, d, s = l.split(); judge[(q, d)] = float(s)
def run(p):
    by = {}
    for l in open(p):
        q, _, d, r, *_ = l.split(); by.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}
def dcg(gains):
    return sum(x / math.log2(i + 2) for i, x in enumerate(gains[:10]))
res = {}
for s in ("dl21", "dl22"):
    g = {}
    for l in open(L / f"{s}.qrels"):
        q, _, d, r = l.split(); g.setdefault(q, {})[d] = int(r)
    full, routed, deep = (run(L / "runs" / f"{p}-full-{s}.trec") for p in ("full160", "routed160", "pool320full"))
    qs = [q for q in g if any(v > 0 for v in g[q].values())]
    def oracle(pool, q):
        gg = g[q]; ideal = dcg(sorted(gg.values(), reverse=True))
        return dcg(sorted((gg.get(d, 0) for d in pool.get(q, [])), reverse=True)) / ideal
    def wnd(pool, q):
        gg = g[q]; ideal = dcg(sorted(gg.values(), reverse=True))
        r = sorted(pool.get(q, []), key=lambda d: (-judge.get((q, d), -99), pool[q].index(d)))
        return dcg([gg.get(d, 0) for d in r]) / ideal
    m = lambda f: sum(f(q) for q in qs) / len(qs)
    o320, o160, o160r = m(lambda q: oracle(deep, q)), m(lambda q: oracle(full, q)), m(lambda q: oracle(routed, q))
    wr, wf = m(lambda q: wnd(routed, q)), m(lambda q: wnd(full, q))
    # per query: is routing (B) or the judge (E) the larger loss?
    bq = sum(1 for q in qs if oracle(full, q) - oracle(routed, q) > oracle(routed, q) - wnd(routed, q)) / len(qs)
    res[s] = dict(queries=len(qs), oracle_pool320=o320, oracle_full160=o160, oracle_routed160=o160r, W_routed=wr, W_full=wf,
                  loss_D_beyond_320=1 - o320, loss_C_161_320=o320 - o160, loss_B_routing=o160 - o160r, loss_E_judge_routed=o160r - wr,
                  loss_E_judge_full=o160 - wf, share_queries_routing_loss_larger=bq)
print("| Set | Queries | Ceiling with pool of 320 | with exhaustive top 160 | with routed top 160 | W routed (actual) | W full (actual) |")
print("|---|---:|---:|---:|---:|---:|---:|")
for s, v in res.items():
    print(f"| {s} | {v['queries']} | {v['oracle_pool320']:.4f} | {v['oracle_full160']:.4f} | {v['oracle_routed160']:.4f} | {v['W_routed']:.4f} | {v['W_full']:.4f} |")
print()
print("| Set | D: beyond 320 (lexical recall) | C: ranks 161-320 | B: routing | E: judge ranking (routed) | E: judge ranking (full) | queries where routing loses more than the judge |")
print("|---|---:|---:|---:|---:|---:|---:|")
for s, v in res.items():
    print(f"| {s} | {v['loss_D_beyond_320']:.4f} | {v['loss_C_161_320']:.4f} | {v['loss_B_routing']:.4f} | {v['loss_E_judge_routed']:.4f} | {v['loss_E_judge_full']:.4f} | {v['share_queries_routing_loss_larger']:.0%} |")
json.dump(res, open(sys.argv[2], "w"), indent=1)
