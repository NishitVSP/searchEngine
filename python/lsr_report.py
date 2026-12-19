"""Summarize E4a (scripts/lsr.sh, one directory per model) as markdown and JSON.

usage: lsr_report.py RESULTS_DIR OUT_DIR
RESULTS_DIR holds lsr-MODEL/ directories; writes OUT_DIR/summary.md and summary.json.
"""

import json
import sys
from pathlib import Path

LAYOUTS = ["bm25-built", "built", "bp", "bp-p0.95", "bp-p0.95-q6", "bp-p0.8"]


def load(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def main(res: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for mdir in sorted(d for d in res.iterdir() if d.is_dir() and d.name.startswith("lsr-")):
        model = mdir.name[4:]
        cpu = ""
        m = mdir / "machine.txt"
        if m.exists():
            cpu = next((l.split(":", 1)[1].strip() for l in m.read_text().splitlines() if "Model name" in l), "")
        bm25 = load(mdir / "bm25-built-dev.json") or {}
        found = sorted(f.name[:-len("-index.json")] for f in mdir.glob("*-index.json"))
        rest = sorted((x for x in found if x not in LAYOUTS), key=lambda x: (len(x), x))
        for lay in [x for x in LAYOUTS if x in found] + rest:
            idx = load(mdir / f"{lay}-index.json")
            dev = load(mdir / f"{lay}-dev.json")
            if not idx or not dev:
                continue
            r = {
                "model": "bm25" if lay == "bm25-built" else model,
                "layout": "built" if lay == "bm25-built" else lay,
                "machine_of": model,
                "cpu": cpu,
                "docs": idx.get("docs"),
                "bytes_per_page": idx.get("bytes_per_doc"),
                "postings_per_page": idx["postings"] / idx["docs"] if idx.get("docs") else None,
                "query_terms": dev.get("mean_terms"),
                "mean_ms": dev.get("mean_ms"),
                "p50_ms": dev.get("p50_ms"),
                "p99_ms": dev.get("p99_ms"),
                "mean_vs_bm25": dev["mean_ms"] / bm25["mean_ms"] if bm25.get("mean_ms") else None,
            }
            for s in ("dev", "dl19", "dl20"):
                q = load(mdir / f"{lay}-{s}.quality.json") or {}
                r[f"{s}_mrr10"] = q.get("MRR@10")
                r[f"{s}_ndcg10"] = q.get("nDCG@10")
                r[f"{s}_r1000"] = q.get("R@1000")
            rows.append(r)
        extra = {}
        for name in ("built-devbasic.quality.json", "deepimpact-query-check.json"):
            v = load(mdir / name)
            if v:
                extra[name] = v
        if extra:
            rows.append({"model": model, "layout": "checks", **extra})
    (out / "summary.json").write_text(json.dumps(rows, indent=1))

    f = lambda v, d=3: "" if v is None else f"{v:.{d}f}"
    lines = [
        "# E4a: learned term weights in our engine (MS MARCO passages)",
        "",
        "| Model | Layout | Bytes/page | Postings/page | Query terms | Dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | Dev R@1000 | Mean ms | p99 ms | Mean vs BM25 (same machine) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        if r["layout"] == "checks":
            continue
        lines.append(
            f"| {r['model']}{' (' + r['machine_of'] + ' machine)' if r['model'] == 'bm25' else ''} | {r['layout']} "
            f"| {f(r['bytes_per_page'], 0)} | {f(r['postings_per_page'], 1)} | {f(r['query_terms'], 1)} "
            f"| {f(r['dev_mrr10'])} | {f(r['dl19_ndcg10'])} | {f(r['dl20_ndcg10'])} | {f(r['dev_r1000'])} "
            f"| {f(r['mean_ms'], 2)} | {f(r['p99_ms'], 1)} | {f(r['mean_vs_bm25'], 2)}x |"
        )
    checks = [r for r in rows if r["layout"] == "checks"]
    if checks:
        lines += ["", "Checks:", ""]
        for c in checks:
            lines.append(f"- {c['model']}: " + json.dumps({k: v for k, v in c.items() if k not in ('model', 'layout')}))
    cpus = sorted({(r["machine_of"], r["cpu"]) for r in rows if r.get("cpu")})
    lines += ["", "Machines: " + "; ".join(f"{m}: {c}" for m, c in cpus)]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
