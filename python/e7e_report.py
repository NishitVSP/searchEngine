"""E7e report: quality vs corpus size, and each method's gain over BM25 fitted against log10(N).

usage: e7e_report.py OUT      (OUT from scripts/e7e.sh)
"""

import json
import re
import sys
from pathlib import Path

import numpy as np

out = Path(sys.argv[1])
KEY = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
METHODS = ("bm25", "dense", "bin", "int8")
NAMES = {"bm25": "BM25", "dense": "Dense, exact", "bin": "Hybrid, 1-bit", "int8": "Hybrid, int8"}
pts = {}
for d in sorted(out.glob("n*")):
    n = int(re.match(r"n(\d+)", d.name)[1])
    r = {}
    for m in METHODS:
        for s in KEY:
            f = d / "runs" / f"{m}-{s}.quality.json"
            if f.exists() and f.stat().st_size:
                r[(m, s)] = json.loads(f.read_text())
    pts[n] = r
ns = sorted(pts)
print("Each cell: DL19 nDCG@10 / DL20 nDCG@10 / dev MRR@10.\n")
print("| Passages | " + " | ".join(NAMES[m] for m in METHODS) + " | BM25 recall@100 (DL19 / DL20 / dev) |")
print("|---:|" + "---|" * (len(METHODS) + 1))
for n in ns:
    r = pts[n]
    cells = [" / ".join(f"{r[(m, s)][KEY[s]]:.3f}" if (m, s) in r else "-" for s in KEY) for m in METHODS]
    rec = " / ".join(f"{r[('bm25', s)]['R@100']:.3f}" if ("bm25", s) in r else "-" for s in KEY)
    print(f"| {n:,} | " + " | ".join(cells) + f" | {rec} |")

fit = {}
print("\nGain over BM25, fitted as a + b log10(N) over the points above, and that line read at 100B pages:\n")
print("| Method | Set | Gain at smallest N | Gain at 8.8M | Slope per 10x | Line at 100B |")
print("|---|---|---:|---:|---:|---:|")
for m in METHODS[1:]:
    for s in KEY:
        xs = [n for n in ns if (m, s) in pts[n] and ("bm25", s) in pts[n]]
        if len(xs) < 2:
            continue
        g = np.array([pts[n][(m, s)][KEY[s]] - pts[n][("bm25", s)][KEY[s]] for n in xs])
        b, a = np.polyfit(np.log10(xs), g, 1)
        at = a + b * 11
        fit[f"{m}-{s}"] = {"gains": g.tolist(), "ns": xs, "slope_per_10x": b, "at_100B": at}
        print(f"| {NAMES[m]} | {s} | {g[0]:+.3f} | {g[-1]:+.3f} | {b:+.4f} | {at:+.3f} |")
(out / "summary.json").write_text(json.dumps({"points": {str(n): {f"{m}-{s}": v for (m, s), v in pts[n].items()} for n in ns},
                                              "fit": fit}, indent=1))
