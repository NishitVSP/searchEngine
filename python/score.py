"""Score one TREC run.

usage: score.py RUN QRELS [--rel N] [--nav]
  default: nDCG@10, MRR@10, MRR@100, Recall@100, Recall@1000, with relevance >= N (default 2, TREC DL) for the binary measures
  --nav:   navigational hit@1 (top result is one of the target's homepages)
Prints JSON.
"""
import argparse, json
from collections import defaultdict

import ir_measures
from ir_measures import nDCG, RR, R


def quality(run, qrels, rel):
    ms = [nDCG @ 10, RR(rel=rel) @ 10, RR(rel=rel) @ 100, R(rel=rel) @ 100, R(rel=rel) @ 160, R(rel=rel) @ 1000]
    agg = ir_measures.calc_aggregate(ms, ir_measures.read_trec_qrels(qrels), ir_measures.read_trec_run(run))
    return {"nDCG@10": agg[nDCG @ 10], "MRR@10": agg[RR(rel=rel) @ 10], "MRR@100": agg[RR(rel=rel) @ 100],
            "R@100": agg[R(rel=rel) @ 100], "R@160": agg[R(rel=rel) @ 160], "R@1000": agg[R(rel=rel) @ 1000]}


def nav_hit_at_1(run, qrels):
    targets = defaultdict(set)
    for line in open(qrels):
        q, _, d, _ = line.split()
        targets[q].add(d)
    top1 = {}
    for line in open(run):
        q, _, d, rank, *_ = line.split()
        if rank == "1":
            top1[q] = d
    hits = sum(1 for q in targets if top1.get(q) in targets[q])
    return {"targets": len(targets), "hit@1": hits / max(1, len(targets))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("qrels")
    ap.add_argument("--rel", type=int, default=2)
    ap.add_argument("--nav", action="store_true")
    a = ap.parse_args()
    print(json.dumps(nav_hit_at_1(a.run, a.qrels) if a.nav else quality(a.run, a.qrels, a.rel)))
