"""E5b (ROUTING.md): recall of the exhaustive top 10 vs share of the corpus scored, by router and
number of ranges; the share needed for 90% and 95% recall; judged quality at 1/32, 1/16, 1/8.

usage: python e5b_report.py RUN_DIR > RUN_DIR/summary.md   (also writes RUN_DIR/summary.json)
"""

import json
import math
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])


def need(curve, target):  # smallest share reaching `target`, interpolated in log share
    pts = sorted(curve.items())
    for (f0, r0), (f1, r1) in zip(pts, pts[1:]):
        if r0 >= target:
            return f0
        if r1 >= target:
            t = (target - r0) / (r1 - r0)
            return math.exp(math.log(f0) + t * (math.log(f1) - math.log(f0)))
    return pts[0][0] if pts and pts[0][1] >= target else None


out = {"curves": {}, "need": {}, "quality": {}}
for sub in sorted(d.glob("*-r*"), key=lambda p: (p.name.split("-")[0], int(p.name.split("r")[-1]))):
    m = re.match(r"(mm|fw)-r(\d+)$", sub.name)
    if not m or not (sub / "route_recall.json").exists():
        continue
    corpus, r = m.group(1), int(m.group(2))
    rec = json.loads((sub / "route_recall.json").read_text())
    for router in ("bound", "mass", "ltr"):
        c = rec.get(f"dev.{router}")
        if not c:
            continue
        curve = {int(b) / r: v for b, v in c.items()}
        key = f"{corpus}.r{r}.{router}"
        out["curves"][key] = curve
        out["need"][key] = {"90": need(curve, 0.90), "95": need(curve, 0.95)}
    if corpus == "mm":
        for router in ("bound", "ltr"):
            for f in (32, 16, 8):
                q = {}
                for s, metric in (("dev", "MRR@10"), ("dl19", "nDCG@10"), ("dl20", "nDCG@10")):
                    p = sub / f"{s}.{router}.f{f}.quality.json"
                    if p.exists():
                        q[s] = json.loads(p.read_text())[metric]
                ms = sub / f"dev.{router}.f{f}.json"
                if ms.exists():
                    q["dev_ms"] = json.loads(ms.read_text())["mean_ms"]
                out["quality"][f"r{r}.{router}.1/{f}"] = q
exh = {}
for s, metric in (("dev", "MRR@10"), ("dl19", "nDCG@10"), ("dl20", "nDCG@10")):
    p = d / f"mm-{s}.exh.quality.json"
    if p.exists():
        exh[s] = json.loads(p.read_text())[metric]
out["exhaustive"] = exh
(d / "summary.json").write_text(json.dumps(out, indent=1))

pct = lambda x: "-" if x is None else f"{x:.1%}"
print("## E5b: share of the corpus scored for 90% / 95% of the exhaustive top 10 (dev questions)\n")
print("| Corpus | Ranges | bound 90% | bound 95% | learned 90% | learned 95% | mass 90% |")
print("|---|---:|---:|---:|---:|---:|---:|")
for key in sorted({k.rsplit(".", 1)[0] for k in out["need"]}, key=lambda k: (k.split(".")[0], int(k.split(".r")[1]))):
    corpus, r = key.split(".r")
    n = lambda router, t: out["need"].get(f"{key}.{router}", {}).get(t)
    print(f"| {'MS MARCO' if corpus == 'mm' else 'FineWeb 1M'} | {r} | {pct(n('bound', '90'))} | {pct(n('bound', '95'))} | "
          f"{pct(n('ltr', '90'))} | {pct(n('ltr', '95'))} | {pct(n('mass', '90'))} |")
print("\n### Recall at each share scored (learned / bound)\n")
fr = sorted({f for c in out["curves"].values() for f in c})
print("| Corpus, ranges | " + " | ".join(f"{f:.2%}" for f in fr) + " |\n|---|" + "---:|" * len(fr))
for key in sorted({k.rsplit(".", 1)[0] for k in out["curves"]}, key=lambda k: (k.split(".")[0], int(k.split(".r")[1]))):
    lc, bc = out["curves"].get(f"{key}.ltr", {}), out["curves"].get(f"{key}.bound", {})
    cells = [f"{lc[f]:.3f} / {bc[f]:.3f}" if f in lc and f in bc else "" for f in fr]
    print(f"| {key} | " + " | ".join(cells) + " |")
if out["quality"]:
    print(f"\n### MS MARCO judged quality (exhaustive: dev MRR@10 {exh.get('dev', 0):.3f}, DL19 {exh.get('dl19', 0):.3f}, DL20 {exh.get('dl20', 0):.3f})\n")
    print("| Ranges, router, share | dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | dev ms |\n|---|---:|---:|---:|---:|")
    for k, q in out["quality"].items():
        print(f"| {k} | {q.get('dev', 0):.3f} | {q.get('dl19', 0):.3f} | {q.get('dl20', 0):.3f} | {q.get('dev_ms', 0):.2f} |")
