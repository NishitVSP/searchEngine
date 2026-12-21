"""E3c (ROUTING.md): latency and time per page vs shard size, one shard and joined indexes.

usage: python bigshard_report.py OUT_DIR > OUT_DIR/summary.md   (also writes OUT_DIR/summary.json)
"""

import json
import math
import sys
from pathlib import Path

d = Path(sys.argv[1])
rows = []
for f in sorted(d.glob("*-dev.json")):
    name = f.name[: -len("-dev.json")]
    ix = json.loads((d / f"{name}-index.json").read_text())
    q = json.loads(f.read_text())
    rows.append({"name": name, "pages": ix["docs"], "bytes_per_page": ix["bytes_per_doc"], "mean_ms": q["mean_ms"],
                 "p99_ms": q["p99_ms"], "ns_per_page": q["mean_ms"] * 1e6 / ix["docs"], "evaluated": q["mean_evaluated"]})
rows.sort(key=lambda r: r["pages"])
lx = [math.log(r["pages"]) for r in rows]
ly = [math.log(r["mean_ms"]) for r in rows]
mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
b = sum((x - mx) * (y - my) for x, y in zip(lx, ly)) / sum((x - mx) ** 2 for x in lx) if len(rows) > 1 else float("nan")
out = {"rows": rows, "latency_exponent": b}
if len(rows) > 1:
    out["ns_ratio_last_vs_first"] = rows[-1]["ns_per_page"] / rows[0]["ns_per_page"]
    out["two_point_exponent"] = math.log(rows[-1]["mean_ms"] / rows[0]["mean_ms"]) / math.log(rows[-1]["pages"] / rows[0]["pages"])
(d / "summary.json").write_text(json.dumps(out, indent=2))
print("## E3c: one shard vs joined indexes (MS MARCO dev questions)\n")
print("| Index | Pages | Bytes/page | Mean ms | p99 ms | ns per page | Pages scored per query |\n|---|---:|---:|---:|---:|---:|---:|")
for r in rows:
    print(f"| {r['name']} | {r['pages']:,} | {r['bytes_per_page']:.1f} | {r['mean_ms']:.2f} | {r['p99_ms']:.1f} | {r['ns_per_page']:.4f} | {r['evaluated']:,.0f} |")
if len(rows) > 1:
    print(f"\nLatency exponent (fit over all points): {b:.3f}; first to last: {out['two_point_exponent']:.3f}; "
          f"time per page, last vs first: {out['ns_ratio_last_vs_first']:.3f}x")
