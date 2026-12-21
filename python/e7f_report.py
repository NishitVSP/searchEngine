"""E7f report: BM25 and the hybrid on MS MARCO v2 at 3M, 10M and 138M passages, TREC DL 2021 and 2022.

usage: e7f_report.py OUT      (OUT from scripts/e7f.sh)
"""

import json
import math
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
SETS = ("dl21", "dl22")
METHODS = {"bm25": "BM25", "hy-f16": "Hybrid, float", "hy-int8": "Hybrid, int8", "hy-bin": "Hybrid, 1-bit"}
q, size = {}, {}
for f in (out / "runs").glob("*.quality.json"):
    m = re.match(r"(bm25|hy)-(n\d+|full)(?:-(f16|int8|bin))?-(dl2[12])\.quality\.json$", f.name)
    if not m:
        continue
    meth = m[1] if m[1] == "bm25" else f"hy-{m[3]}"
    q[(meth, m[2], m[4])] = json.loads(f.read_text())
for f in out.glob("index-*.json"):
    size[f.stem[6:]] = json.loads(f.read_text())["docs"]
names = sorted(size, key=size.get)

print("nDCG@10, DL21 / DL22 (graded judgments; recall at relevance >= 2).\n")
print("| Passages | " + " | ".join(METHODS.values()) + " | BM25 recall@100 |")
print("|---:|" + "---|" * (len(METHODS) + 1))
for n in names:
    cells = [" / ".join(f"{q[(k, n, s)]['nDCG@10']:.3f}" if (k, n, s) in q else "-" for s in SETS) for k in METHODS]
    rec = " / ".join(f"{q[('bm25', n, s)]['R@100']:.3f}" if ("bm25", n, s) in q else "-" for s in SETS)
    print(f"| {size[n]:,} | " + " | ".join(cells) + f" | {rec} |")


def line(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return b, my - b * mx


fit = {}
print("\n1-bit hybrid's gain over BM25, as a straight line in log10(N), read at 100B pages:\n")
print("| Set | " + " | ".join(f"Gain at {size[n] / 1e6:.0f}M" for n in names) + " | Per 10x | Line at 100B |")
print("|---|" + "---:|" * (len(names) + 2))
for s in SETS:
    pts = [(math.log10(size[n]), q[("hy-bin", n, s)]["nDCG@10"] - q[("bm25", n, s)]["nDCG@10"]) for n in names
           if ("hy-bin", n, s) in q and ("bm25", n, s) in q]
    if len(pts) < 2:
        continue
    b, a = line([p[0] for p in pts], [p[1] for p in pts])
    fit[s] = {"gains": [p[1] for p in pts], "log10_n": [p[0] for p in pts], "per_10x": b, "at_100B": a + 11 * b}
    print(f"| {s} | " + " | ".join(f"{g:+.3f}" for _, g in pts) + f" | {b:+.4f} | {a + 11 * b:+.3f} |")
(out / "summary.json").write_text(json.dumps({"sizes": size, "quality": {"-".join(k): v for k, v in q.items()}, "fit": fit}, indent=1))
