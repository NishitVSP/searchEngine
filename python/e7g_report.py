"""E7g report: the hybrid at re-ranking depths 100-1,000 on MS MARCO v2 at 3M, 10M and 138M passages.

usage: e7g_report.py OUT      (OUT from .github/workflows/e7g.yml)
"""

import json
import math
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
SETS = ("dl21", "dl22")
q, size = {}, {}
for f in (out / "runs").glob("*.quality.json"):
    m = re.match(r"(?:bm25-(n\d+|full)|hy-(n\d+|full)-(f16|int8|bin)-d(\d+))-(dl2[12])\.quality\.json$", f.name)
    if m:
        key = ("bm25", m[1], 0) if m[1] else (m[3], m[2], int(m[4]))
        q[key + (m[5],)] = json.loads(f.read_text())
for f in out.glob("index-*.json"):
    size[f.stem[6:]] = json.loads(f.read_text())["docs"]
names = sorted(size, key=size.get)
depths = sorted({d for (k, _, d, _) in q if k != "bm25"})


def g(k, n, d, s, m="nDCG@10"):
    v = q.get((k, n, d, s))
    return v[m] if v else float("nan")


print("nDCG@10, DL21 / DL22. BM25 recall at the depth in brackets (relevance >= 2).\n")
print("| Passages | BM25 | " + " | ".join(f"1-bit, top {d}" for d in depths) + " | int8, top 1,000 | BM25 recall@100 / @1000 |")
print("|---:|---|" + "---|" * len(depths) + "---|---|")
for n in names:
    row = [" / ".join(f"{g('bm25', n, 0, s):.3f}" for s in SETS)]
    row += [" / ".join(f"{g('bin', n, d, s):.3f}" for s in SETS) for d in depths]
    row += [" / ".join(f"{g('int8', n, max(depths), s):.3f}" for s in SETS)]
    rec = "; ".join(f"{g('bm25', n, 0, s, 'R@100'):.3f} / {g('bm25', n, 0, s, 'R@1000'):.3f}" for s in SETS)
    print(f"| {size[n]:,} | " + " | ".join(row) + f" | {rec} |")


def line(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return b, my - b * mx


fit = {}
print("\nThe 1-bit hybrid's gain over BM25 (top 10), as a straight line in log10(N), read at 100B pages:\n")
print("| Depth | Set | " + " | ".join(f"Gain at {size[n] / 1e6:.0f}M" for n in names) + " | Per 10x | Line at 100B |")
print("|---:|---|" + "---:|" * (len(names) + 2))
for d in depths:
    for s in SETS:
        pts = [(math.log10(size[n]), g("bin", n, d, s) - g("bm25", n, 0, s)) for n in names]
        if any(math.isnan(y) for _, y in pts) or len(pts) < 2:
            continue
        b, a = line([x for x, _ in pts], [y for _, y in pts])
        fit[f"d{d}-{s}"] = {"gains": [y for _, y in pts], "per_10x": b, "at_100B": a + 11 * b}
        print(f"| {d} | {s} | " + " | ".join(f"{y:+.3f}" for _, y in pts) + f" | {b:+.4f} | {a + 11 * b:+.3f} |")
(out / "summary.json").write_text(json.dumps({"sizes": size, "quality": {"-".join(map(str, k)): v for k, v in q.items()},
                                              "fit": fit}, indent=1))
