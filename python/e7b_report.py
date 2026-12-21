"""E7b report: routed BM25 + re-ranking by page codes, per depth and share of the index.

usage: e7b_report.py OUT     (OUT from scripts/e7b.sh)
"""

import json
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
unit = int((out / "unit").read_text()) if (out / "unit").exists() else 16
ref = json.loads((out / "ref-p95-k10-dev.json").read_text())["mean_ms"]
q = {}
for f in (out / "runs").glob("x*-k*-*.quality.json"):
    m = re.match(r"x(\d+)-k(\d+)-(\w+?)(\.rr)?\.quality\.json$", f.name)
    x, k, s, rr = int(m[1]), int(m[2]), m[3], bool(m[4])
    q[(k, x, s, rr)] = json.loads(f.read_text())
t = {}
for f in out.glob("x*-k*-dev.json"):
    m = re.match(r"x(\d+)-k(\d+)-dev\.json$", f.name)
    t[(int(m[2]), int(m[1]))] = json.loads(f.read_text())["mean_ms"]

key = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
print(f"Time unit: exhaustive 95%-pruned BM25 at k=10 on dev, {ref:.2f} ms a query (single thread).\n")
print("| Depth | Share | BM25 DL19 | BM25 DL20 | BM25 dev | Re-ranked DL19 | DL20 | dev | Worst loss vs whole index, re-ranked | Time (x unit) |")
print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
summary = []
for k in sorted({k for k, *_ in q}):
    for x in sorted({x for kk, x, *_ in q if kk == k}):
        if not all((k, x, s, rr) in q for s in key for rr in (False, True)):
            continue
        b = [q[(k, x, s, False)][key[s]] for s in key]
        r = [q[(k, x, s, True)][key[s]] for s in key]
        full = [q[(k, unit, s, True)][key[s]] for s in key] if all((k, unit, s, True) in q for s in key) else r
        loss = max(f - v for f, v in zip(full, r))
        time = t.get((k, x), float("nan")) / ref
        summary.append({"depth": k, "share": x / unit, "x": x, "unit": unit, "bm25": b, "reranked": r, "worst_loss": loss, "time_x": time})
        print(f"| {k} | {x}/{unit} | {b[0]:.4f} | {b[1]:.4f} | {b[2]:.4f} | {r[0]:.4f} | {r[1]:.4f} | {r[2]:.4f} | {loss:+.4f} | {time:.3f} |")
(out / "summary.json").write_text(json.dumps({"ref_ms": ref, "rows": summary}, indent=1))
