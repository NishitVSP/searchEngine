"""E8a report: words, concepts and both, with and without the 1-bit re-rank, per autoencoder.

usage: e8a_report.py OUT E8
"""

import json
import re
import sys
from pathlib import Path

out, e8 = Path(sys.argv[1]), Path(sys.argv[2])
KEY = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
NAMES = {"words": "Words (BM25)", "concepts": "Concepts alone", "both": "Words + concepts"}
rows = {}
for sae in ("plain", "bal"):
    st_f = e8 / f"sae-{sae}" / "stats.json"
    if not st_f.exists():
        continue
    st = json.loads(st_f.read_text())
    best = [l for l in (out / "stages.log").read_text().splitlines() if l.startswith(f"{sae} best")] if (out / "stages.log").exists() else []
    print(f"### Autoencoder: {sae} ({best[-1] if best else ''})\n")
    print(f"Concepts: {st['concepts']:,}, dead {st['dead']:,}; longest posting list {st['df_max']:,} pages, "
          f"median {st['df_p50']:,} (ratio {st['df_max'] / max(1, st['df_p50']):.0f}x); top 1% of concepts hold "
          f"{st['top1pct_share']:.0%} of postings.\n")
    print("| Method | DL19 | DL20 | dev | DL19 recall@1000 | + 1-bit re-rank of top 100 | ms/query (k=10) |")
    print("|---|---:|---:|---:|---:|---|---:|")
    for m, name in NAMES.items():
        q = {s: json.loads((out / "runs" / f"{sae}-{m}-{s}.quality.json").read_text()) for s in KEY
             if (out / "runs" / f"{sae}-{m}-{s}.quality.json").exists()}
        r = {s: json.loads((out / "runs" / f"{sae}-{m}-rr-{s}.quality.json").read_text()) for s in KEY
             if (out / "runs" / f"{sae}-{m}-rr-{s}.quality.json").exists()}
        if len(q) < 3:
            continue
        ms = json.loads((out / f"{sae}-{m}-dev.json").read_text())["mean_ms"]
        rr = " / ".join(f"{r[s][KEY[s]]:.3f}" for s in KEY) if len(r) == 3 else "-"
        print(f"| {name} | {q['dl19']['nDCG@10']:.3f} | {q['dl20']['nDCG@10']:.3f} | {q['dev']['MRR@10']:.3f} | "
              f"{q['dl19']['R@1000']:.3f} | {rr} | {ms:.2f} |")
        rows[f"{sae}-{m}"] = {"quality": q, "reranked": r, "ms": ms}
    print()
tune = {}
for f in (out / "runs").glob("*-train2k.quality.json"):
    tune[f.name[: -len("-train2k.quality.json")]] = json.loads(f.read_text())["MRR@10"]
print("Tuning (MRR@10 on 2,000 training queries): " + ", ".join(f"{k} {v:.3f}" for k, v in sorted(tune.items())))
(out / "summary.json").write_text(json.dumps({"rows": rows, "tuning": tune}, indent=1))
