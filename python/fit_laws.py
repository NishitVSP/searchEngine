"""Fit the per-shard scaling laws S1-S4 from a ladder run (scripts/phase2-ladder.sh).

usage: fit_laws.py LADDER_DIR [--extrapolate 1e8 1e9]
  S1  index bytes per page vs pages n:            b(n) = a + c ln n
  S2  recall of the exhaustive top 10 vs budget:  table per n
  S3  mean latency vs n:                          L(n) = a n^beta  (ns per page = L / n)
  S4  build pages/s vs n; bisection seconds per page vs n
Confidence intervals: 2,000 bootstrap resamples of the ladder points. Writes laws.json,
laws.md and PNG plots into LADDER_DIR.
"""
import argparse, json, math, re
from pathlib import Path

import numpy as np

RNG = np.random.default_rng(7)


def load(d: Path, name):
    """A JSON report, or None if missing or still being written."""
    p = d / f"{name}.json"
    try:
        return json.loads(p.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def peak_rss_gb(d: Path, name):
    p = d / f"{name}.log"
    if not p.exists():
        return None
    m = re.search(r"Maximum resident set size \(kbytes\): (\d+)", p.read_text(errors="ignore"))
    return int(m.group(1)) / 2**20 if m else None


def boot(x, y, fit, reps=2000):
    """Point estimate and 95% interval of each parameter of fit(x, y) -> tuple."""
    est = fit(x, y)
    samples = []
    n = len(x)
    for _ in range(reps):
        i = RNG.integers(0, n, n)
        if len(set(x[i])) < 2:
            continue
        samples.append(fit(x[i], y[i]))
    s = np.array(samples)
    lo, hi = np.percentile(s, 2.5, axis=0), np.percentile(s, 97.5, axis=0)
    return [(float(e), float(l), float(h)) for e, l, h in zip(est, lo, hi)]


def fit_log(x, y):  # y = a + c ln x
    c, a = np.polyfit(np.log(x), y, 1)
    return a, c


def fit_power(x, y):  # y = a x^b
    b, la = np.polyfit(np.log(x), np.log(y), 1)
    return math.exp(la), b


def main(d: Path, extrapolate, min_pages=300_000):
    sizes = sorted(int(m.group(1)) for p in d.glob("lad-*-index.json")
                   if (m := re.fullmatch(r"lad-(\d+)-index\.json", p.name)))
    rows = []
    for n in sizes:
        bi, bd = load(d, f"lad-{n}-index"), load(d, f"lad-{n}-dev")
        fi, fd = load(d, f"lad-{n}-final-index"), load(d, f"lad-{n}-final-dev")
        if not (bi and bd):
            continue
        if not (fi and fd):  # above FINAL_MAX only the built index is measured
            fi = fd = None
        ov = load(d, f"lad-{n}-overlap") or {}
        hy = load(d, f"lad-{n}-hybrid-index")
        any_ = {b: load(d, f"lad-{n}-any-b{b}") for b in (1, 2, 4, 8, 16, 0)}
        rw = (fi or {}).get("rewrite") or {}
        g = lambda m, f: f(m) if m else None
        rows.append({
            "pages": n,
            "base_bytes": bi["bytes_per_doc"], "final_bytes": g(fi, lambda m: m["bytes_per_doc"]),
            "hybrid_bytes": g(hy, lambda m: m["bytes_per_doc"]),
            "base_components": {k: v / n for k, v in bi["bytes"].items()},
            "final_components": g(fi, lambda m: {k: v / n for k, v in m["bytes"].items()}),
            "base_postings_per_page": bi["postings"] / n, "final_postings_per_page": g(fi, lambda m: m["postings"] / n),
            "final_doc_id_bits": g(fi, lambda m: 8 * m["bytes"]["doc_ids"] / m["postings"]),
            "final_interpolative_bits": g(fi, lambda m: 8 * (rw.get("interpolative_doc_id_bytes") or 0) / m["postings"]),
            "base_ms": bd["mean_ms"], "base_p99_ms": bd["p99_ms"],
            "final_ms": g(fd, lambda m: m["mean_ms"]), "final_p99_ms": g(fd, lambda m: m["p99_ms"]),
            "base_ns_per_page": bd["ns_per_doc"], "final_ns_per_page": g(fd, lambda m: m["ns_per_doc"]),
            "build_pages_per_s": bi["build"]["docs_per_second"],
            "bisection_s_per_mpage": sum(rw.get("order_seconds", [0])) / n * 1e6 if fi else None,
            "build_peak_gb": peak_rss_gb(d, f"lad-{n}-index"), "rewrite_peak_gb": peak_rss_gb(d, f"lad-{n}-final-index"),
            "budget": {str(b): {"ms": a["mean_ms"], "ranges": a["mean_ranges"], "budget_hit": a["budget_hit_share"],
                                "recall_top10": ov.get(f"lad-{n}-any-b{b}", {}).get("recall_of_top10")}
                       for b, a in any_.items() if a},
            "pruned_recall_top10": ov.get(f"lad-{n}-final", {}).get("recall_of_top10"),
        })
    if len(rows) < 3:
        raise SystemExit(f"need at least 3 ladder points, have {len(rows)}")
    x = np.array([r["pages"] for r in rows], float)
    laws = {"points": rows, "S3_fit_min_pages": min_pages}

    def series(key):
        sel = [r for r in rows if r[key] is not None]
        return np.array([r["pages"] for r in sel], float), np.array([r[key] for r in sel], float)

    xmax = {}
    for which in ("base", "final"):
        xs, ys = series(f"{which}_bytes")
        laws[f"S1_{which}_bytes"] = dict(zip(("a", "c"), boot(xs, ys, fit_log)))
        xs, ys = series(f"{which}_ms")
        big3 = xs >= min_pages  # small shards are dominated by fixed per-query costs
        if big3.sum() < 3:
            big3 = xs >= np.sort(xs)[-3]
        laws[f"S3_{which}_latency"] = dict(zip(("a_ms", "beta"), boot(xs[big3], ys[big3], fit_power)))
        laws[f"S3_{which}_local_beta"] = {f"{int(xs[i])}-{int(xs[i + 1])}": float(np.log(ys[i + 1] / ys[i]) / np.log(xs[i + 1] / xs[i]))
                                          for i in range(len(xs) - 1)}
        xmax[which] = xs.max()
    xs, ys = series("hybrid_bytes")
    if len(xs) >= 3:
        laws["S1_hybrid_bytes"] = dict(zip(("a", "c"), boot(xs, ys, fit_log)))
    for key, name in (("build_pages_per_s", "S4_build_pages_per_s"), ("bisection_s_per_mpage", "S4_bisection_s_per_mpage")):
        xs, ys = series(key)
        big = xs >= 1e5  # build throughput and bisection cost settle above ~100K pages
        if big.sum() >= 3:
            laws[name] = dict(zip(("a", "c"), boot(xs[big], ys[big], fit_log)))
    pred = {}
    for n in extrapolate:
        p = {}
        for which in ("base", "final"):
            (a, alo, ahi), (b, blo, bhi) = laws[f"S3_{which}_latency"]["a_ms"], laws[f"S3_{which}_latency"]["beta"]
            ns = a * n ** b / n * 1e6
            # interval from the beta interval at the point estimate of a, pivoting at the largest measured size
            n0 = xmax[which]
            l0 = a * n0 ** b
            p[f"{which}_ns_per_page"] = (ns, l0 * (n / n0) ** blo / n * 1e6, l0 * (n / n0) ** bhi / n * 1e6)
            (ca, _, _), (cc, clo, chi) = laws[f"S1_{which}_bytes"]["a"], laws[f"S1_{which}_bytes"]["c"]
            p[f"{which}_bytes"] = (ca + cc * math.log(n), ca + clo * math.log(n), ca + chi * math.log(n))
        pred[f"{n:g}"] = p
    laws["extrapolated"] = pred
    (d / "laws.json").write_text(json.dumps(laws, indent=1))

    md = ["| Pages | Bytes/page (built → final; hybrid) | Postings/page (→ final) | Doc-id bits (interp.) | Mean ms (→ final) | ns/page (→ final) | Build pages/s | Bisection s per M pages |",
          "|---:|---|---|---|---|---|---:|---:|"]
    f = lambda v, spec: format(v, spec) if v is not None else "-"
    for r in rows:
        hyb = f"; {r['hybrid_bytes']:.0f}" if r["hybrid_bytes"] else ""
        md.append(f"| {r['pages']:,} | {r['base_bytes']:.0f} → {f(r['final_bytes'], '.0f')}{hyb} | "
                  f"{r['base_postings_per_page']:.0f} → {f(r['final_postings_per_page'], '.0f')} | "
                  f"{f(r['final_doc_id_bits'], '.2f')} ({f(r['final_interpolative_bits'], '.2f')}) | {r['base_ms']:.2f} → {f(r['final_ms'], '.2f')} | "
                  f"{r['base_ns_per_page']:.3f} → {f(r['final_ns_per_page'], '.3f')} | {r['build_pages_per_s']:,.0f} | {f(r['bisection_s_per_mpage'], '.0f')} |")
    md.append("")
    md.append("| Pages | Pruned: recall of top 10 | " + " | ".join(f"budget {b}/64" for b in ("1", "2", "4", "8", "16", "0")) + " |")
    md.append("|---:|---:|" + "---:|" * 6)
    for r in rows:
        if r["final_ms"] is None:
            continue
        cells = []
        for b in ("1", "2", "4", "8", "16", "0"):
            v = r["budget"].get(b)
            cells.append(f"{v['recall_top10']:.3f} / {v['ms']:.2f} ms" if v and v["recall_top10"] is not None else "-")
        md.append(f"| {r['pages']:,} | {r['pruned_recall_top10'] or 0:.3f} | " + " | ".join(cells) + " |")
    md.append("")
    for k, v in laws.items():
        if k.startswith("S") and isinstance(v, dict) and "local" not in k:
            md.append(f"- **{k}**: " + ", ".join(f"{p} = {e:.4g} [{lo:.4g}, {hi:.4g}]" for p, (e, lo, hi) in v.items()))
        elif "local" in k:
            md.append(f"- **{k}**: " + ", ".join(f"{p}: {e:.2f}" for p, e in v.items()))
    md.append(f"- S3 fitted on shards of at least {min_pages:,} pages.")
    for n, p in pred.items():
        md.append(f"- **Extrapolated to {float(n):,.0f} pages**: " + ", ".join(f"{k} {e:.3f} [{lo:.3f}, {hi:.3f}]" for k, (e, lo, hi) in p.items()))
    (d / "laws.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    for which, style in (("base", "o-"), ("final", "s-")):
        xs_, ys_ = series(f"{which}_ms")
        ax[0].loglog(xs_, ys_, style, label=f"{which} mean latency")
        xs_, ys_ = series(f"{which}_bytes")
        ax[1].semilogx(xs_, ys_, style, label=f"{which} bytes/page")
    xs = np.logspace(np.log10(x.min()), np.log10(max(extrapolate + [x.max()])), 50)
    for which in ("base", "final"):
        a, b = laws[f"S3_{which}_latency"]["a_ms"][0], laws[f"S3_{which}_latency"]["beta"][0]
        ax[0].loglog(xs, a * xs ** b, ":", alpha=0.6)
    ax[0].set(xlabel="pages in shard", ylabel="ms per query (top 10, 1 core)", title="S3 latency")
    ax[1].set(xlabel="pages in shard", ylabel="index bytes per page", title="S1 size")
    for r in rows:
        bs = [b for b in ("1", "2", "4", "8", "16") if r["budget"].get(b) and r["budget"][b]["recall_top10"] is not None]
        ax[2].plot([int(b) / 64 for b in bs], [r["budget"][b]["recall_top10"] for b in bs], "o-", label=f"{r['pages']:,}")
    ax[2].set(xlabel="share of ranges visited (budget)", ylabel="recall of exhaustive top 10", title="S2 quality vs work budget", xscale="log")
    for a in ax:
        a.grid(alpha=0.3)
        a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(d / "laws.png", dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--extrapolate", type=float, nargs="*", default=[1e8, 1e9])
    ap.add_argument("--min-pages", type=int, default=300_000, help="smallest shard used to fit S3")
    a = ap.parse_args()
    main(a.dir, a.extrapolate, a.min_pages)
