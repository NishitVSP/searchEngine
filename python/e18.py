"""E18 (E18.md): adaptive judge depth on existing logits. Fixed-depth curves on every set, then a train2k-only oracle.
Re-ranking only the first k BM25 candidates: those k ordered by logit (ties by BM25 rank), the rest after them in BM25
order. Depth k uses only the first k candidates' logits.
  python e18.py E15_WORK EXPORT_DIR DOC_REQS.jsonl  -> runs/phase18-e18/e18.json + tables
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import ir_measures
import numpy as np
from ir_measures import RR, nDCG

ROOT = Path(__file__).resolve().parents[1]
DEPTHS = (32, 64, 96, 128, 160)
QRELS = {"train2k": "train2k.qrels", "devfull": "dev.qrels", "dl19": "dl19.qrels", "dl20": "dl20.qrels"}


def pools(path):
    by = defaultdict(list)
    for l in open(path):
        q, _, d, r, *_ = l.split()
        by[q].append((int(r), d))
    return {q: [d for _, d in sorted(v)][:160] for q, v in by.items()}


def ranked(ds, logit, k):
    head = sorted(range(min(k, len(ds))), key=lambda i: (-logit[i], i))
    return [ds[i] for i in head] + ds[min(k, len(ds)):]


def per_query(qs_pools, logits, qrels, metric, k):
    lines = []
    for q, ds in qs_pools.items():
        order = ranked(ds, logits[q], k)
        lines += [ir_measures.ScoredDoc(q, d, float(len(order) - i)) for i, d in enumerate(order)]
    qset = set(qs_pools)
    qr = [r for r in qrels if r.query_id in qset]
    return {m.query_id: m.value for m in ir_measures.iter_calc([metric], qr, lines)}, qr


def main():
    W, X, docreq = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    M = Path.home() / "se-data/msmarco"
    lg = {}
    for l in open(W / "judge-exact.tsv"):
        q, d, z = l.split()
        lg[(q, d)] = float(z)
    out = {"passages": {}, "documents": {}}
    cache = {}
    for s in ("train2k", "devfull", "dl19", "dl20"):
        P = pools(W / f"{s}.b4.trec")
        logits = {q: [lg[(q, d)] for d in ds] for q, ds in P.items()}
        qrels = list(ir_measures.read_trec_qrels(str(M / QRELS[s])))
        metric = nDCG @ 10 if s.startswith("dl") else RR @ 10
        rec = {}
        for k in DEPTHS:
            per, qr = per_query(P, logits, qrels, metric, k)
            judged = sorted(per)
            rec[k] = {"quality": float(np.mean([per[q] for q in judged])), "queries": len(judged),
                      "mean_depth": float(np.mean([min(k, len(P[q])) for q in judged]))}
            cache[(s, k)] = per
        out["passages"][s] = rec
        print(s, {k: round(v["quality"], 4) for k, v in rec.items()}, flush=True)
    # documents: E13g's DL19/DL20 candidates with stored logits
    reqs = [json.loads(l) for l in open(docreq)]
    for s in ("dl19", "dl20"):
        P = {r["qid"]: [str(x) for x in r["keys"]] for r in reqs if r["set"] == s}
        logits = {r["qid"]: r["ref"] for r in reqs if r["set"] == s}
        qrels = list(ir_measures.read_trec_qrels(str(X / "q" / f"{s}.qrels")))
        rec = {}
        for k in DEPTHS:
            per, _ = per_query(P, logits, qrels, nDCG @ 10, k)
            rec[k] = {"quality": float(np.mean(list(per.values()))), "queries": len(per)}
        out["documents"][s] = rec
        print("doc", s, {k: round(v["quality"], 4) for k, v in rec.items()}, flush=True)
    # oracle on train2k: per-query k minimizing depth subject to the average quality of k = 160 (and the reverse view:
    # best quality at a given mean depth), Lagrangian over the per-query (depth, quality) choices
    qs = sorted(cache[("train2k", 160)])
    Q = {k: cache[("train2k", k)] for k in DEPTHS}
    oracle = {}
    for budget in (96, 112, 128, 144):
        lo, hi = 0.0, 1.0
        pick = lambda lam: {q: max(DEPTHS, key=lambda k: (Q[k].get(q, 0) - lam * k, -k)) for q in qs}
        mean_d = lambda c: float(np.mean([c[q] for q in qs]))
        while mean_d(pick(hi)) > budget and hi < 1e3:
            hi *= 2
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if mean_d(pick(mid)) > budget else (lo, mid)
        c = pick(hi)
        oracle[budget] = {"mean_depth": mean_d(c), "quality": float(np.mean([Q[c[q]].get(q, 0) for q in qs])),
                          "quality_full": float(np.mean([Q[160].get(q, 0) for q in qs]))}
    out["oracle_train2k"] = oracle
    (ROOT / "runs/phase18-e18").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase18-e18/e18.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(oracle, indent=1))


if __name__ == "__main__":
    main()
