"""E5c (ROUTING.md): nDCG@10 and time vs share scored; the cheapest setting within 0.01 nDCG@10 of
exhaustive search on DL19, DL20 and MS MARCO dev.

usage: python e5c_report.py RUN_DIR > RUN_DIR/summary.md   (also writes RUN_DIR/summary.json)
"""

import json
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])
SETS = ("dl19", "dl20", "dev")
j = lambda p: json.loads(p.read_text())
exh = {s: j(d / f"exh-{s}.quality.json")["nDCG@10"] for s in SETS}
exh_ms = j(d / "exh-dev.json")["mean_ms"]
rows = []
for sub in sorted((p for p in d.glob("r*") if p.is_dir() and re.fullmatch(r"r\d+", p.name)), key=lambda p: int(p.name[1:])):
    r = int(sub.name[1:])
    for router in ("ltr", "bound"):
        for f in sorted(sub.glob(f"dev.{router}.x*.json")):
            m = re.match(rf"dev\.{router}\.x(\d+)\.json$", f.name)
            if not m:
                continue
            x = int(m.group(1))
            q = {s: j(sub / f"{s}.{router}.x{x}.quality.json")["nDCG@10"] for s in SETS}
            ms = j(f)["mean_ms"]
            gap = max(exh[s] - q[s] for s in SETS)
            rows.append({"ranges": r, "router": router, "share": x / 16, "ndcg": q, "worst_gap": gap,
                         "ok": gap <= 0.01, "dev_ms": ms, "time_ratio": ms / exh_ms})
ok = [r for r in rows if r["ok"] and r["share"] < 1]
best = min(ok, key=lambda r: r["time_ratio"]) if ok else None
(d / "summary.json").write_text(json.dumps({"exhaustive": exh, "exhaustive_dev_ms": exh_ms, "rows": rows, "best": best}, indent=1))
print(f"## E5c: nDCG@10 vs share scored (exhaustive: DL19 {exh['dl19']:.4f}, DL20 {exh['dl20']:.4f}, dev {exh['dev']:.4f}; dev {exh_ms:.3f} ms)\n")
print("| Ranges | Router | Share | DL19 | DL20 | Dev | Worst gap | Within 0.01 | Time vs exhaustive |\n|---:|---|---:|---:|---:|---:|---:|---|---:|")
for r in rows:
    q = r["ndcg"]
    print(f"| {r['ranges']} | {r['router']} | {r['share']:.4g} | {q['dl19']:.4f} | {q['dl20']:.4f} | {q['dev']:.4f} | "
          f"{r['worst_gap']:+.4f} | {'yes' if r['ok'] else 'no'} | {r['time_ratio']:.2f} |")
if best:
    print(f"\nCheapest within 0.01: {best['ranges']} ranges, {best['router']}, share {best['share']:.4g}, time {best['time_ratio']:.2f}x exhaustive")
else:
    print("\nNo share below all of the ranges stays within 0.01 on all three sets.")
