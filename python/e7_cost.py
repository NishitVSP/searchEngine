"""E7b priced at 100B pages: the hybrid (routed BM25 + int8 page vectors re-ranking) through cost_model.py.

usage: e7_cost.py E7B_SUMMARY_JSON [VEC_BYTES] [TIMING_JSON]
  E7B_SUMMARY_JSON  runs/phase7-e7b/summary.json, or an E7c code's summary.json
  VEC_BYTES         bytes a page of the stored vectors (default 384, int8)
  TIMING_JSON       runs/phase7-e7b-time/summary.json: repeated medians replace the single-run times

Each E7b setting changes three inputs of the base case:
  probe_frac   its measured time, in the unit probe_frac uses (exhaustive 95%-pruned BM25 at k=10); no
               safe starting threshold (E3f stores only each list's 10th impact, so it applies at k=10 only)
  index_bytes  + the vector bytes a page (384 for int8; E7a: smaller codes lose more than 0.01 at full depth)
  gpu_docs_s   the page GPUs also run bge-small: 134K tokens/s measured on the laptop RTX 3050 (E7a),
               x0.8 for 512-token pages, x6 to the RTX PRO 4000 (the factor gpu_docs_s already uses),
               ~1,290 pages/s, in series with the existing encoder's 1,500
Query encoding (19.9 core-ms per uncached query, E7a) adds 0.6 cores at 50 queries/s: inside the routers' slack.
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cost_model as cm  # noqa: E402

VEC_BYTES = float(sys.argv[2]) if len(sys.argv) > 2 else 384
TIMES = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else {}
TUNIT = int((Path(sys.argv[3]).parent / "unit").read_text()) if len(sys.argv) > 3 and (Path(sys.argv[3]).parent / "unit").exists() else 16
DENSE_DOCS_S = 134_000 / 512 * 0.8 * 6

rows = json.loads(Path(sys.argv[1]).read_text())["rows"]
base = cm.Inputs()
gpu = 1 / (1 / base.gpu_docs_s + 1 / DENSE_DOCS_S)
print(f"Base case (BM25, top 10, 5/16): ${cm.total(base):,.0f} at {base.qps:g} queries/s; vectors {VEC_BYTES:g} bytes a page\n")
print("| Depth | Share | Worst loss vs whole index | probe_frac | $/month at 50 q/s | at 100 q/s |")
print("|---:|---:|---:|---:|---:|---:|")
for r in rows:
    tkey = f"k{r['depth']}-x{round(r['share'] * TUNIT)}"
    t = TIMES.get(tkey, {}).get("x_ref", r["time_x"])
    if TIMES and tkey not in TIMES:
        continue
    r["time_x"] = t
    p = replace(base, probe_frac=r["time_x"], index_bytes=base.index_bytes + VEC_BYTES, gpu_docs_s=gpu)
    ok = "" if r["worst_loss"] <= 0.01 else " (misses the target)"
    print(f"| {r['depth']} | {r.get('x', round(r['share'] * 16))}/{r.get('unit', 16)} | {r['worst_loss']:+.4f}{ok} | {r['time_x']:.3f} | "
          f"{cm.total(p):,.0f} | {cm.total(replace(p, qps=100)):,.0f} |")
