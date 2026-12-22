"""E10-ADDENDUM section 3: W against FINAL on 8.8M passages, its predictions, timing and price.

usage: e10_w_report.py OUT     (OUT from scripts/e10-w.sh)
"""

import json
import subprocess
import sys
from pathlib import Path

out = Path(sys.argv[1])
KEY = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
FINAL = {"full": (0.704, 0.635, 0.306), "routed": (0.574, 0.516, 0.234)}
PRED = {"full": ((0.696, 0.745), (0.652, 0.719), (0.335, 0.381)), "routed": ((0.557, 0.632), (0.510, 0.606), (0.242, 0.297))}
q = {m: [json.loads((out / s / f"{m}-W.quality.json").read_text())[k] for s, k in KEY.items()] for m in ("full", "routed")}
pre = {m: [json.loads((out / s / f"{m}-pre.quality.json").read_text())["R@160"] for s in KEY] for m in ("full", "routed")}
print("| W | DL19 | DL20 | dev | R@160 (DL19 / DL20 / dev) | FINAL | beats FINAL on all three? |\n|---|---:|---:|---:|---|---|---|")
for m in ("full", "routed"):
    win = all(a > b for a, b in zip(q[m], FINAL[m]))
    print(f"| {m} | {q[m][0]:.4f} | {q[m][1]:.4f} | {q[m][2]:.4f} | {' / '.join(f'{x:.3f}' for x in pre[m])} | "
          f"{' / '.join(f'{x:.3f}' for x in FINAL[m])} | {'yes' if win else 'no'} |")
print("\n| Prediction (addendum) | Interval | Measured | Held? |\n|---|---|---|---|")
for m in ("full", "routed"):
    for (s, _), (lo, hi), v in zip(KEY.items(), PRED[m], q[m]):
        print(f"| W {m}, {s} | {lo:.3f}-{hi:.3f} | {v:.4f} | {'yes' if lo <= v <= hi else '**no**'} |")
b = json.loads((out / "judge-bench.json").read_text())
T = b["pairs_per_s_median"]
t = json.loads((out / "time" / "summary.json").read_text())
r = t["fk160-x1"]["median_ms"] / t["fk10-x5"]["median_ms"]
rf = t["fs200-x1"]["median_ms"] / t["fk10-x5"]["median_ms"]
print(f"\nJudge on the laptop: {T:,.0f} pairs/s (median of 5; {b['ms_per_request_median']:.1f} ms per 160-pair request). "
      f"GEX45 estimate min(4000, 4.4T) = {min(4000, 4.4 * T):,.0f}; stress min(4000, 2T) = {min(4000, 2 * T):,.0f}.")
print(f"Same session, one thread: W routed first stage (top 160, floor) = {r:.3f}x the base; FINAL (top 200 + sketch, floor) = {rf:.3f}x.\n")
for label, thr in (("central", min(4000, 4.4 * T)), ("stress", min(4000, 2 * T))):
    res = subprocess.run([sys.executable, "-I", "python/e10_cost.py", "--ratio", f"{r:.4f}", "--extra", "194", "--throughput", f"{thr:.0f}",
                          "--router_ms", "0"], capture_output=True, text=True, check=True).stdout.splitlines()
    for line in res:
        if line.startswith("{"):
            d = json.loads(line)
            print(f"W routed, {label} judge ({thr:,.0f} pairs/s): ${d['total']:,.0f}/month at {d['qps']} q/s ({d['servers']} {d['index_hw']}, {d['judge_gpus']} judge GPUs)")
(out / "summary.json").write_text(json.dumps({"quality": q, "r160": pre, "judge_pairs_s": T, "ratio_W": r, "ratio_FINAL": rf}, indent=1))
