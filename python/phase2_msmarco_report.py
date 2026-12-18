"""Tables for scripts/phase2-msmarco.sh: ordering, pruning, impact bits, work budget.

usage: phase2_msmarco_report.py OUT_DIR     (prints markdown, writes summary.json)
"""
import json, sys
from pathlib import Path


def main(d: Path):
    j = lambda n: json.loads((d / f"{n}.json").read_text()) if (d / f"{n}.json").exists() else None
    rows, md = {}, []

    def line(name, label):
        m = j(f"mm-{name}-index") or j("mm-orig-index")
        q = {s: j(f"mm-{name}-{s}.quality") for s in ("dl19", "dl20", "dev")}
        lat = j(f"mm-{name}-dev")
        if not (q["dl19"] and lat):
            return
        n, p = m["docs"], m["postings"]
        rows[name] = {"bytes_per_page": m["bytes_per_doc"], "postings": p, "doc_id_bits": 8 * m["bytes"]["doc_ids"] / p,
                      "impact_bits": 8 * m["bytes"]["impacts"] / p, "quality": q, "latency": lat}
        md.append(f"| {label} | {m['bytes_per_doc']:.1f} | {p / n:.1f} | {8 * m['bytes']['doc_ids'] / p:.2f} | "
                  f"{q['dl19']['nDCG@10']:.4f} | {q['dl20']['nDCG@10']:.4f} | {q['dev']['MRR@10']:.4f} | {q['dev']['R@1000']:.4f} | "
                  f"{lat['mean_ms']:.2f} | {lat['p99_ms']:.2f} | {lat['ns_per_doc']:.3f} |")

    md.append("| Index | Bytes/passage | Postings/passage | Doc-id bits | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Dev R@1000 | Mean ms | p99 ms | ns/passage |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    line("orig", "Phase 1 (crawl order)")
    line("bp", "Graph bisection")
    for p in ("0.95", "0.9", "0.8"):
        line(f"bp-p{p}", f"Bisection + prune to {float(p):.0%} of score mass")
    for b in ("6", "5", "4"):
        line(f"bp-q{b}", f"Bisection, {b}-bit impacts")
    line("bp-hybrid", "Bisection, hybrid doc-id codec")
    for p in ("0.95", "0.9"):
        line(f"bp-p{p}-q6-hybrid", f"Bisection + prune {float(p):.0%} + 6-bit + hybrid")
    md.append("")
    md.append("Work budget: anytime ranking over 64 ranges, top 10 (dev latency; quality at depth 10).")
    md.append("")
    md.append("| Order | Ranges visited (budget) | Mean ranges | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Mean ms | p99 ms | Budget hit |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    labels = {"orig": "crawl order", "bp": "bisection", "bp-q6": "bisection, 6-bit", "bp-p0.95": "bisection, prune 95%",
              "bp-p0.95-q6-hybrid": "final, prune 95%", "bp-p0.9-q6-hybrid": "final, prune 90%"}
    for order in labels:
        for b in ("1", "2", "4", "8", "16", "32", "0"):
            name = f"{order}-any-b{b}"
            q = {s: j(f"mm-{name}-{s}.quality") for s in ("dl19", "dl20", "dev")}
            lat = j(f"mm-{name}-dev")
            if not (q["dl19"] and lat):
                continue
            rows[name] = {"quality": q, "latency": lat}
            md.append(f"| {labels[order]} | {b if b != '0' else 'until safe'} | {lat['mean_ranges']:.1f} | "
                      f"{q['dl19']['nDCG@10']:.4f} | {q['dl20']['nDCG@10']:.4f} | {q['dev']['MRR@10']:.4f} | "
                      f"{lat['mean_ms']:.2f} | {lat['p99_ms']:.2f} | {lat['budget_hit_share']:.0%} |")
    (d / "summary.json").write_text(json.dumps(rows, indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
