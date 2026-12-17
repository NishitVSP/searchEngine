"""Score TREC runs and print the Phase 0 report.

usage: evaluate.py OUT_DIR    (reads the JSON reports and run files written by scripts/phase0.sh)
"""
import json, os, sys, time
from collections import defaultdict
from pathlib import Path

import ir_measures
from ir_measures import nDCG, RR, R


def load_qrels(path):
    return list(ir_measures.read_trec_qrels(str(path)))


def load_run(path):
    return list(ir_measures.read_trec_run(str(path)))


def quality(run, qrels):
    ms = [nDCG @ 10, RR(rel=2) @ 10, R(rel=2) @ 1000]
    agg = ir_measures.calc_aggregate(ms, load_qrels(qrels), load_run(run))
    return {"nDCG@10": agg[nDCG @ 10], "MRR@10": agg[RR(rel=2) @ 10], "R@1000": agg[R(rel=2) @ 1000]}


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


def main(out: Path):
    data = Path(os.environ.get("DATA", Path.home() / "se-data"))
    pages = os.environ.get("PAGES", "1000000")
    rep = {name: json.loads((out / f"{name}.json").read_text()) for name in
           ["fineweb-index", "fineweb-latency", "fineweb-nav", "msmarco-index", "dl19", "dl20"]}
    rep["dl19"]["quality"] = quality(out / "dl19.trec", data / "msmarco" / "dl19.qrels")
    rep["dl20"]["quality"] = quality(out / "dl20.trec", data / "msmarco" / "dl20.qrels")
    nav_qrels = data / "nav" / f"qrels-{pages}.txt"
    rep["fineweb-nav"]["quality"] = nav_hit_at_1(out / "fineweb-nav.trec", nav_qrels)
    rep["created"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out / "summary.json").write_text(json.dumps(rep, indent=1))

    fi, fl, mi = rep["fineweb-index"], rep["fineweb-latency"], rep["msmarco-index"]
    comp = ", ".join(f"{k} {v:.0f}" for k, v in sorted(fi["components"].items(), key=lambda kv: -kv[1]))
    print("\n=== Phase 0 baseline (Tantivy BM25, doc ids + freqs, no positions) ===")
    print(f"FineWeb {fi['docs']:,} pages: {fi['bytes_per_doc']:.0f} bytes/page ({comp})")
    print(f"  build {fi['docs_per_second']:,.0f} pages/s, merge {fi['merge_seconds']:.0f} s")
    print(f"  latency top-{fl['latency_k']} over {fl['queries']:,} queries: p50 {fl['p50_ms']:.2f} ms, "
          f"p95 {fl['p95_ms']:.2f} ms, p99 {fl['p99_ms']:.2f} ms; {fl['throughput_qps']:,.0f} QPS on {fl['threads']} threads")
    nq = rep["fineweb-nav"]["quality"]
    print(f"  navigational hit@1: {nq['hit@1']:.3f} over {nq['targets']} Tranco homepages present in the sample")
    print(f"MS MARCO passages {mi['docs']:,}: {mi['bytes_per_doc']:.0f} bytes/passage")
    for name in ("dl19", "dl20"):
        q, l = rep[name]["quality"], rep[name]
        print(f"  TREC {name.upper()}: nDCG@10 {q['nDCG@10']:.3f}, MRR@10 {q['MRR@10']:.3f}, R@1000 {q['R@1000']:.3f}; "
              f"p50 {l['p50_ms']:.2f} ms, p99 {l['p99_ms']:.2f} ms")
    print(f"\nFull report: {out / 'summary.json'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
