"""Table for scripts/phase5-router.sh: judged quality and latency per router and budget.

usage: router_report.py OUT_DIR
"""
import json, sys
from pathlib import Path


def main(d: Path):
    rec = json.loads((d / "route_recall.json").read_text())
    md = ["| Router | Ranges (of 64) | Recall of exhaustive top 10 (dev) | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Dev mean ms |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    summary = {}
    for r in ("bound", "mass", "ltr"):
        for b in (2, 4, 8, 16):
            q = {}
            for s in ("dl19", "dl20", "dev"):
                p = d / f"{s}.{r}.b{b}.quality.json"
                q[s] = json.loads(p.read_text()) if p.exists() else None
            lat = json.loads((d / f"dev.{r}.b{b}.json").read_text())
            if not all(q.values()):
                continue
            summary[f"{r}.b{b}"] = {"quality": q, "mean_ms": lat["mean_ms"], "recall": rec[f"dev.{r}"][str(b)]}
            md.append(f"| {r} | {b} | {rec[f'dev.{r}'][str(b)]:.3f} | {q['dl19']['nDCG@10']:.4f} | {q['dl20']['nDCG@10']:.4f} | "
                      f"{q['dev']['MRR@10']:.4f} | {lat['mean_ms']:.2f} |")
    (d / "summary.json").write_text(json.dumps(summary, indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
