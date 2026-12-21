"""E5d (ROUTING.md): nDCG@10 vs unpruned exhaustive and time vs 95%-pruned exhaustive, for learned
routing (64 ranges) at several pruning levels; the cheapest setting within 0.01 on all three sets.

usage: python e5d_report.py RUN_DIR > RUN_DIR/summary.md   (also writes RUN_DIR/summary.json)
"""

import json
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])
SETS = ("dl19", "dl20", "dev")
j = lambda p: json.loads(p.read_text())
prunes = sorted({m.group(1) for f in d.glob("p*-index.json") if (m := re.match(r"p([\d.]+)-index\.json$", f.name))}, key=float, reverse=True)
ref = {s: j(d / f"p1.0-exh-{s}.quality.json")["nDCG@10"] for s in SETS}
t95 = j(d / "p0.95-exh-dev.json")["mean_ms"]
b95 = j(d / "p0.95-index.json")["bytes_per_doc"]
rows = []
for p in prunes:
    bpp = j(d / f"p{p}-index.json")["bytes_per_doc"]
    q = {s: j(d / f"p{p}-exh-{s}.quality.json")["nDCG@10"] for s in SETS}
    ms = j(d / f"p{p}-exh-dev.json")["mean_ms"]
    rows.append({"prune": p, "share": 1.0, "routed": False, "ndcg": q, "dev_ms": ms, "bytes": bpp})
    for f in (d / f"p{p}").glob("dev.x*.json"):
        m = re.match(r"dev\.x(\d+)\.json$", f.name)
        if not m:
            continue
        x = int(m.group(1))
        q = {s: j(d / f"p{p}" / f"{s}.x{x}.quality.json")["nDCG@10"] for s in SETS}
        rows.append({"prune": p, "share": x / 16, "routed": True, "ndcg": q, "dev_ms": j(f)["mean_ms"], "bytes": bpp})
for r in rows:
    r["worst_gap"] = max(ref[s] - r["ndcg"][s] for s in SETS)
    r["ok"] = r["worst_gap"] <= 0.01
    r["time_vs_p95_exh"] = r["dev_ms"] / t95
    r["bytes_vs_p95"] = r["bytes"] / b95
rows.sort(key=lambda r: (-float(r["prune"]), r["routed"], r["share"]))
ok = [r for r in rows if r["ok"]]
best = min(ok, key=lambda r: r["time_vs_p95_exh"]) if ok else None
(d / "summary.json").write_text(json.dumps({"reference": ref, "p95_exh_ms": t95, "rows": rows, "best": best}, indent=1))
print(f"## E5d: routing x pruning (reference: unpruned exhaustive DL19 {ref['dl19']:.4f}, DL20 {ref['dl20']:.4f}, dev {ref['dev']:.4f}; 95%-pruned exhaustive {t95:.3f} ms)\n")
print("| Pruning | Search | Share | DL19 | DL20 | Dev | Worst gap | Within 0.01 | Time vs 95% exhaustive | Bytes vs 95% |\n|---|---|---:|---:|---:|---:|---:|---|---:|---:|")
for r in rows:
    q = r["ndcg"]
    print(f"| {r['prune']} | {'routed' if r['routed'] else 'exhaustive'} | {r['share']:.4g} | {q['dl19']:.4f} | {q['dl20']:.4f} | {q['dev']:.4f} | "
          f"{r['worst_gap']:+.4f} | {'yes' if r['ok'] else 'no'} | {r['time_vs_p95_exh']:.2f} | {r['bytes_vs_p95']:.3f} |")
if best:
    print(f"\nCheapest within 0.01: pruning {best['prune']}, {'routed' if best['routed'] else 'exhaustive'} at share {best['share']:.4g}: "
          f"time {best['time_vs_p95_exh']:.2f}x 95%-pruned exhaustive, bytes {best['bytes_vs_p95']:.3f}x")
