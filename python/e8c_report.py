"""E8c report: words vs words + concepts, first stage and fused re-rank, against corpus size.

usage: e8c_report.py OUT
"""

import json
import math
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
KEY = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
lam = dict(l.split(" lambda=") for l in (out / "stages.log").read_text().splitlines() if " lambda=" in l)
q = {}
for f in (out / "runs").glob("n*-*.quality.json"):
    m = re.match(r"n(\d+)-(words|concepts)(?:-f([0-9.]+))?-(\w+)\.quality\.json$", f.name)
    if m:
        q[(int(m[1]), m[2], m[3] is not None, m[4])] = json.loads(f.read_text())[KEY.get(m[4], "MRR@10")]
ns = sorted({k[0] for k in q})
print(f"Lambda (tuned on training queries): words {lam.get('words')}, concepts {lam.get('concepts')}.\n")
print("Each cell: DL19 / DL20 / dev.\n")
print("| Passages | Words | Words + concepts | Words, fused re-rank | Words + concepts, fused re-rank |\n|---:|---|---|---|---|")
for n in ns:
    cell = lambda m, fz: " / ".join(f"{q.get((n, m, fz, s), float('nan')):.3f}" for s in KEY)
    print(f"| {n:,} | {cell('words', False)} | {cell('concepts', False)} | {cell('words', True)} | {cell('concepts', True)} |")
fit = {}
print("\nGain of concepts over words, as a straight line in log10(N), read at 100B:\n")
print("| Stage | Set | " + " | ".join(f"{n / 1e6:.1f}M" for n in ns) + " | Per 10x | Line at 100B |\n|---|---|" + "---:|" * (len(ns) + 2))
for fz, stage in ((False, "first stage"), (True, "fused re-rank")):
    for s in KEY:
        pts = [(math.log10(n), q[(n, "concepts", fz, s)] - q[(n, "words", fz, s)]) for n in ns
               if (n, "concepts", fz, s) in q and (n, "words", fz, s) in q]
        if len(pts) < 2:
            continue
        mx = sum(x for x, _ in pts) / len(pts); my = sum(y for _, y in pts) / len(pts)
        b = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
        fit[f"{stage}-{s}"] = {"gains": [y for _, y in pts], "per_10x": b, "at_100B": my + b * (11 - mx)}
        print(f"| {stage} | {s} | " + " | ".join(f"{y:+.3f}" for _, y in pts) + f" | {b:+.4f} | {my + b * (11 - mx):+.3f} |")
t = {m: json.loads((out / f"time-{m}-k200.json").read_text())["mean_ms"] for m in ("words", "concepts") if (out / f"time-{m}-k200.json").exists()}
if len(t) == 2:
    print(f"\nTime at k=200 on dev (one thread): words {t['words']:.2f} ms, words + concepts {t['concepts']:.2f} ms ({t['concepts'] / t['words']:.2f}x).")
(out / "summary.json").write_text(json.dumps({"lambda": lam, "quality": {"-".join(map(str, k)): v for k, v in q.items()}, "fit": fit, "time_ms": t}, indent=1))
