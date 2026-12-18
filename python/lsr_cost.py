"""E4a in dollars: each learned sparse index priced by cost_model.py at 100B pages.

usage: lsr_cost.py SUMMARY.json > table.md

Each row's bytes/page and mean latency are taken relative to BM25 on the same machine (as built),
then to BM25's production layout (bisection + 95% pruning), which is what the cost model's web
inputs (index bytes/page, ns per probed page) were measured on: on MS MARCO that layout has
0.919x the bytes and 0.890x the time of BM25 as built (Phase 2, runs/phase2-msmarco). This
assumes the MS MARCO ratios carry over to web pages, which E4c/E4d still have to check.
"""

BM25_PROD_BYTES = 70.2 / 76.4  # mm-bp-p0.95 vs mm-orig, bytes/page
BM25_PROD_TIME = 1.848 / 2.077  # same, mean dev latency

import json
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cost_model  # noqa: E402


def main(path):
    rows = [r for r in json.load(open(path)) if r.get("layout") != "checks"]
    bm25 = {r["machine_of"]: r for r in rows if r["model"] == "bm25"}
    base = cost_model.Inputs()
    _, base_total, _ = cost_model.bill(base)
    print(f"Base (BM25 web inputs): index {base.index_bytes:.0f} B/page, {base.ns_per_doc:.3f} ns/page, ${base_total:,.0f}/month\n")
    print("| Model | Layout | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Bytes vs BM25 production | Time vs BM25 production | $/month at 100B |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        b = bm25.get(r["machine_of"])
        if not b or not r.get("bytes_per_page") or not r.get("mean_ms"):
            continue
        kb = r["bytes_per_page"] / b["bytes_per_page"] / BM25_PROD_BYTES
        kt = r["mean_ms"] / b["mean_ms"] / BM25_PROD_TIME
        p = replace(base, index_bytes=base.index_bytes * kb, ns_per_doc=base.ns_per_doc * kt)
        _, total, _ = cost_model.bill(p)
        name = "BM25" if r["model"] == "bm25" else r["model"]
        if r["model"] == "bm25" and r["machine_of"] != sorted(bm25)[0]:
            continue  # one BM25 row is enough
        print(f"| {name} | {r['layout']} | {r['dl19_ndcg10']:.3f} | {r['dl20_ndcg10']:.3f} | {r['dev_mrr10']:.3f} "
              f"| {kb:.2f}x | {kt:.2f}x | {total:,.0f} |")


if __name__ == "__main__":
    main(sys.argv[1])
