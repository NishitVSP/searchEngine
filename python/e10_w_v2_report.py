"""E10 stage 4 for W: MS MARCO v2 at 3M, 10M and 138M (14 shards each), W vs FINAL vs BM25, slopes and the D3.5 gate.

usage: e10_w_v2_report.py OUT      (OUT from .github/workflows/e10-w-v2.yml)
"""

import json
import math
import sys
from pathlib import Path

out = Path(sys.argv[1])
SETS = ("dl21", "dl22")
PRED = {"dl21": (-0.012, 0.027), "dl22": (-0.010, 0.037)}  # E10 D2, full mode, change of the advantage over FINAL per 10x
size = {f.stem[6:]: json.loads(f.read_text())["docs"] for f in out.glob("index-*.json")}
names = sorted(size, key=size.get)
q = {(n, s, m): json.loads((out / "runs" / f"{m}-{n}-{s}.quality.json").read_text())["nDCG@10"]
     for n in names for s in SETS for m in ("bm25", "W", "F") if (out / "runs" / f"{m}-{n}-{s}.quality.json").exists()}
print("nDCG@10, DL21 / DL22; every size is 14 shards with shard-local BM25 statistics.\n")
print("| Passages | BM25 | W (top 160 + MiniLM) | FINAL (top 200 + sketch) |\n|---:|---|---|---|")
for n in names:
    c = lambda m: " / ".join(f"{q.get((n, s, m), float('nan')):.3f}" for s in SETS)
    print(f"| {size[n]:,} | {c('bm25')} | {c('W')} | {c('F')} |")


def slope(pts):
    xs = [math.log10(x) for x, _ in pts]
    ys = [y for _, y in pts]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


print("\n| Set | b(W-B) per 10x | b(W-F) per 10x | predicted b(W-F) | held? | D3.5 (either >= 0) | W-F at 138M |\n|---|---:|---:|---|---|---|---:|")
gate, held, res = True, 0, {}
for s in SETS:
    wb = [(size[n], q[(n, s, "W")] - q[(n, s, "bm25")]) for n in names]
    wf = [(size[n], q[(n, s, "W")] - q[(n, s, "F")]) for n in names]
    bwb, bwf = slope(wb), slope(wf)
    lo, hi = PRED[s]
    ok = (bwb >= 0 or bwf >= 0) and wf[-1][1] > 0
    gate &= ok
    held += lo <= bwf <= hi
    res[s] = {"b_WB": bwb, "b_WF": bwf, "WF_138M": wf[-1][1]}
    print(f"| {s} | {bwb:+.4f} | {bwf:+.4f} | {lo:+.3f} to {hi:+.3f} | {'yes' if lo <= bwf <= hi else '**no**'} | "
          f"{'pass' if (bwb >= 0 or bwf >= 0) else '**FAIL**'} | {wf[-1][1]:+.3f} |")
print(f"\nPredictions held: {held} of 2. D3.5, v2 full part, with W-F > 0 at the largest size: **{'PASS' if gate else 'FAIL'}**.")
(out / "summary.json").write_text(json.dumps({"sizes": size, "quality": {f"{n}-{s}-{m}": v for (n, s, m), v in q.items()}, "slopes": res, "gate": gate}, indent=1))
