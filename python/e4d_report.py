"""E4d (LEARNED.md section 12): summary tables from a scripts/e4d.sh output directory.

usage: python e4d_report.py RUN_DIR > RUN_DIR/summary.md
"""

import json
import sys
from pathlib import Path

d = Path(sys.argv[1])


def j(name):
    f = d / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else {}


def postings(ix):
    return ix["postings"] / ix["docs"]


print("## A. MS MARCO documents (3,213,835 pages; TREC DL 2019/2020 documents, MS MARCO document dev)\n")
print("| Index | Postings/page | Bytes/page | Dev mean / p99 ms | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@100 | DL19 R@1000 |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
rows = [("BM25, whole page, as built", "bm25-built"), ("BM25, production (bisection + 95%)", "bm25-prod"),
        ("doc-v2-mini, first 512 tokens, as built", "lsr-built"), ("doc-v2-mini, bisection + 60%", "lsr-p0.6"),
        ("doc-v2-mini, bisection + 50%", "lsr-p0.5"), ("doc-v2-mini, bisection + 40%", "lsr-p0.4")]
for label, n in rows:
    ix, dv = j(f"{n}-index"), j(f"{n}-dev")
    a, b, c = (j(f"{n}-{s}.quality") for s in ("dl19", "dl20", "dev"))
    print(f"| {label} | {postings(ix):.1f} | {ix['bytes_per_doc']:.1f} | {dv['mean_ms']:.3f} / {dv['p99_ms']:.2f} | "
          f"{a['nDCG@10']:.4f} | {b['nDCG@10']:.4f} | {c['MRR@100']:.4f} | {a['R@1000']:.3f} |")
bp, lp = j("bm25-prod-index"), j("lsr-p0.4-index")
print(f"\nLearned 40% vs BM25 production: bytes/page {lp['bytes_per_doc'] / bp['bytes_per_doc']:.3f}x, "
      f"dev latency {j('lsr-p0.4-dev')['mean_ms'] / j('bm25-prod-dev')['mean_ms']:.3f}x\n")

print("## B. FineWeb (first 500,000 pages of sample-100BT file 0; MS MARCO dev questions)\n")
print("| Index | Postings/page | Bytes/page | Dev mean / p99 ms |\n|---|---:|---:|---:|")
for label, n, q in [("BM25 text + URL, production", "fw-bm25-prod", "fw-bm25-prod-fwdev"),
                    ("BM25 text + URL, production (run again after)", "fw-bm25-prod", "fw-bm25-prod-again-fwdev"),
                    ("doc-v2-mini, bisection + 40%", "fw-lsr-p0.4", "fw-lsr-p0.4-fwdev"),
                    ("URL field alone, production", "fw-url-prod", "fw-url-prod-fwdev")]:
    ix, dv = j(f"{n}-index"), j(q)
    if ix and dv:
        print(f"| {label} | {postings(ix):.1f} | {ix['bytes_per_doc']:.1f} | {dv['mean_ms']:.3f} / {dv['p99_ms']:.2f} |")
fb, fl, fu = j("fw-bm25-prod-index"), j("fw-lsr-p0.4-index"), j("fw-url-prod-index")
bt = (j("fw-bm25-prod-fwdev")["mean_ms"] + j("fw-bm25-prod-again-fwdev")["mean_ms"]) / 2
lt = j("fw-lsr-p0.4-fwdev")["mean_ms"]
print(f"\nLearned 40% vs BM25: bytes/page {fl['bytes_per_doc'] / fb['bytes_per_doc']:.3f}x, latency {lt / bt:.3f}x "
      f"(BM25 = mean of its two runs, {bt:.3f} ms)")
if fu:
    shared = fl["bytes"]["doc_table"] / fl["docs"]
    comb = fl["bytes_per_doc"] + fu["bytes_per_doc"] - shared
    ut = j("fw-url-prod-fwdev")["mean_ms"]
    print(f"With the URL field added back (one shared doc table): bytes/page {comb:.1f}, "
          f"{comb / fb['bytes_per_doc']:.3f}x; latency at most {lt + ut:.3f} ms, {(lt + ut) / bt:.3f}x")
