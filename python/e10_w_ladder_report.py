"""E10 stage 3 for W: quality vs corpus size for B (BM25 exhaustive), W and FINAL, full and routed 4/64; the slopes
of E10 D2 (per tenfold N, unweighted OLS on log10 N) and the D3.5 gate for v1.

usage: e10_w_ladder_report.py OUT     (OUT from scripts/e10-w-ladder.sh; 8.8M from runs/phase10-e10/w, runs/final-engine)
"""

import json
import math
import sys
from pathlib import Path

out = Path(sys.argv[1])
ROOT = Path(__file__).resolve().parents[1]
KEY = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
PRED = {"full": {"dl19": (-0.012, 0.022), "dl20": (-0.012, 0.028), "dev": (-0.012, 0.023)},
        "routed": {s: (-0.040, 0.030) for s in KEY}}
q = {}
for d in sorted(out.glob("n*")):
    n = int(d.name[1:])
    for s, k in KEY.items():
        for m in ("B", "Wfull", "Wrouted", "Ffull", "Frouted"):
            f = d / f"{s}.{m}.quality.json"
            if f.exists():
                q[(n, s, m)] = json.loads(f.read_text())[k]
N = 8841823
for s, k in KEY.items():
    q[(N, s, "B")] = json.loads((ROOT / f"runs/phase7-e7a/bm25-{s}.quality.json").read_text())[k]
    q[(N, s, "Wfull")] = json.loads((ROOT / f"runs/phase10-e10/w/{s}/full-W.quality.json").read_text())[k]
    q[(N, s, "Wrouted")] = json.loads((ROOT / f"runs/phase10-e10/w/{s}/routed-W.quality.json").read_text())[k]
    q[(N, s, "Ffull")] = json.loads((ROOT / f"runs/final-engine/exh-sketch-{s}.quality.json").read_text())[k]
    q[(N, s, "Frouted")] = json.loads((ROOT / f"runs/final-engine/r4-sketch-{s}.quality.json").read_text())[k]
ns = sorted({k[0] for k in q})
print("Each cell: DL19 / DL20 / dev (nDCG@10, nDCG@10, MRR@10).\n")
print("| Passages | BM25 exhaustive | W full | FINAL full | W routed 4/64 | FINAL routed 4/64 |\n|---:|---|---|---|---|---|")
for n in ns:
    c = lambda m: " / ".join(f"{q.get((n, s, m), float('nan')):.3f}" for s in KEY)
    print(f"| {n:,} | {c('B')} | {c('Wfull')} | {c('Ffull')} | {c('Wrouted')} | {c('Frouted')} |")


def slope(pts):
    xs = [math.log10(n) for n, _ in pts]
    ys = [y for _, y in pts]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


print("\nSlopes per tenfold N (unweighted OLS on log10 N):\n")
print("| Mode | Set | b(W-B) | b(W-F) | predicted b(W-F) | held? | D3.5 (b(W-B) >= 0 or b(W-F) >= 0) | W-F at 8.8M |")
print("|---|---|---:|---:|---|---|---|---:|")
gate, held = True, 0
res = {}
for mode, (w, f) in {"full": ("Wfull", "Ffull"), "routed": ("Wrouted", "Frouted")}.items():
    for s in KEY:
        pts_wb = [(n, q[(n, s, w)] - q[(n, s, "B")]) for n in ns if (n, s, w) in q]
        pts_wf = [(n, q[(n, s, w)] - q[(n, s, f)]) for n in ns if (n, s, w) in q and (n, s, f) in q]
        bwb, bwf = slope(pts_wb), slope(pts_wf)
        lo, hi = PRED[mode][s]
        ok = bwb >= 0 or bwf >= 0
        gate &= ok and pts_wf[-1][1] > 0
        held += lo <= bwf <= hi
        res[f"{mode}-{s}"] = {"b_WB": bwb, "b_WF": bwf, "WF_last": pts_wf[-1][1]}
        print(f"| {mode} | {s} | {bwb:+.4f} | {bwf:+.4f} | {lo:+.3f} to {hi:+.3f} | {'yes' if lo <= bwf <= hi else '**no**'} | "
              f"{'pass' if ok else '**FAIL**'} | {pts_wf[-1][1]:+.3f} |")
print(f"\nPredictions held: {held} of 6. D3.5 (v1 part) with positive W-F at the largest size: **{'PASS' if gate else 'FAIL'}**.")
(out / "summary.json").write_text(json.dumps({"quality": {f"{n}-{s}-{m}": v for (n, s, m), v in q.items()}, "slopes": res, "gate": gate}, indent=1))
