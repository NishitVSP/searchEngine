"""28E figures (static PNG and SVG, light surface).

  fig1  per-cohort physical-read ratio to B against the paired client p99 ratio to B, every timed arm of jobs 1-3,
        with the systems acceptance region (reads <= .90, p99 <= 1.10) shaded; B is the control at (1, 1).
  fig2  E67: mean MRR@10 gain over B against the maximum number of moved ranges (receivers), with whole-query 95%
        bootstrap bands, and the uniform-mixture baseline (runs/phase28e/e67-t11-bands.json, if present).

  e28e_figures.py [fig1] [fig2]       (WSL venv: matplotlib)
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs/phase28e/plots"
TEXT, TEXT2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
S1, S2, S3, NEUTRAL = "#257de0", "#f47230", "#00b894", "#8c8c8c"


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.grid(True, color=GRID, linewidth=.6)
    ax.set_axisbelow(True)


def fig1():
    jobs = [("1", ROOT / "runs/phase28d/e65/e65.json"), ("2", ROOT / "runs/phase28e/a1/e65.json"), ("3", ROOT / "runs/phase28e/job3/e65.json")]
    pts = []
    for j, f in jobs:
        r = json.loads(f.read_text())
        for co in ("measure", "load"):
            for arm, v in r["cohorts"][co].items():
                if arm == "B" or not isinstance(v, dict) or "ratio" not in v:
                    continue
                pts.append({"job": j, "cohort": co, "arm": arm, "read": v["ratio"]["read"], "p99": v["ratio"]["p99"]})
    fig, ax = plt.subplots(figsize=(7.2, 4.8), dpi=150)
    fig.patch.set_facecolor(SURF)
    style(ax)
    ax.axvspan(.80, .90, ymin=0, ymax=1, color="none")
    ax.fill_between([.70, .90], .70, 1.10, color=S1, alpha=.08, linewidth=0, zorder=0)
    ax.plot([.90, .90], [.70, 1.10], color=S1, linewidth=1, alpha=.5)
    ax.plot([.70, .90], [1.10, 1.10], color=S1, linewidth=1, alpha=.5)
    ax.text(.703, .715, "systems acceptance\nreads ≤ .90, p99 ≤ 1.10", color=TEXT2, fontsize=8, va="bottom")
    ax.scatter([1.0], [1.0], s=70, color=NEUTRAL, edgecolor=SURF, linewidth=2, zorder=3)
    ax.annotate("B (control)", (1.0, 1.0), xytext=(-24, 9), textcoords="offset points", color=TEXT2, fontsize=8)
    groups = {"D (engineering reference), jobs 1-3": (lambda p: p["arm"] == "D", S1),
              "Ld (lazy opening), job 3": (lambda p: p["arm"] == "Ld", S2),
              "C, R, F (job 1 ablations)": (lambda p: p["arm"] in ("C", "R", "F"), S3)}
    marker = {"measure": "o", "load": "^"}
    for lab, (sel, col) in groups.items():
        first = True
        for p in pts:
            if not sel(p):
                continue
            ax.scatter([p["read"]], [p["p99"]], s=46, marker=marker[p["cohort"]], color=col, edgecolor=SURF, linewidth=1.5, zorder=4,
                       label=lab if first else None)
            first = False
            if p["arm"] in ("C", "R", "F", "Ld"):
                off = {("Ld", "measure"): (-30, -14), ("Ld", "load"): (-14, 9), ("C", "measure"): (-22, -14)}.get((p["arm"], p["cohort"]), (5, 3))
                ax.annotate(f"{p['arm']} {p['cohort']}", (p["read"], p["p99"]), xytext=off,
                            textcoords="offset points", color=TEXT, fontsize=7.5)
    ax.scatter([], [], marker="o", color=TEXT2, s=30, label="measure cohort")
    ax.scatter([], [], marker="^", color=TEXT2, s=30, label="load cohort")
    ax.set_xlim(.70, 1.03)
    top = max(p["p99"] for p in pts)
    ax.set_ylim(.70, max(1.2, top + .1))
    ax.set_xlabel("physical reads, within-block median ratio to B", color=TEXT, fontsize=9)
    ax.set_ylabel("client p99, within-block median ratio to B", color=TEXT, fontsize=9)
    ax.set_title("R3 posting-read arms: reads against tail, three standard runners (identical replies)", color=TEXT, fontsize=10, loc="left")
    leg = ax.legend(loc="upper right", fontsize=7.5, frameon=False)
    for t in leg.get_texts():
        t.set_color(TEXT)
    surv = "Ld is the only systems survivor (job 3, not replicated); D is a CPU-only survivor in all three jobs"
    fig.text(.01, .01, surv, color=TEXT2, fontsize=7.5)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, .03, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig1-read-vs-tail.{ext}", facecolor=SURF)
    json.dump(pts, open(OUT / "fig1-data.json", "w"), indent=1)
    print("fig1", len(pts), "points")


def fig2():
    f = ROOT / "runs/phase28e/e67-t11-bands.json"
    if not f.exists():
        print("fig2: no bands file")
        return
    d = json.loads(f.read_text())
    m = list(range(len(d["gain"])))
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
    fig.patch.set_facecolor(SURF)
    style(ax)
    lo, hi = [x[0] for x in d["band95"]], [x[1] for x in d["band95"]]
    ax.fill_between(m, lo, hi, color=S1, alpha=.15, linewidth=0)
    ax.plot(m, d["gain"], color=S1, linewidth=2, marker="o", markersize=5, markeredgecolor=SURF, label="oracle, at most m moved ranges")
    ax.axhline(d["uniform_minus_B"], color=S2, linewidth=2, linestyle="--", label="uniform mixture over Tall")
    ax.axhline(0, color=NEUTRAL, linewidth=1)
    ax.annotate(f"m = 1: {d['gain'][1]:+.4f} ({d['share_one']:.0%} of the m = 7 gain)", (1, d["gain"][1]), xytext=(10, -18), textcoords="offset points",
                color=TEXT, fontsize=8)
    ax.set_xlabel("maximum number of moved ranges (receivers) m", color=TEXT, fontsize=9)
    ax.set_ylabel("mean MRR@10 gain over B", color=TEXT, fontsize=9)
    ax.set_title("E67 Tall: attainable gain by number of transfers (training 1,600; offline oracle)", color=TEXT, fontsize=10, loc="left")
    leg = ax.legend(loc="center right", fontsize=8, frameon=False)
    for t in leg.get_texts():
        t.set_color(TEXT)
    fig.text(.01, .01, "band: 95% whole-query bootstrap (sorted ids, xorshift32 48051, 20,000 draws)", color=TEXT2, fontsize=7.5)
    fig.tight_layout(rect=(0, .03, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig2-e67-transfers.{ext}", facecolor=SURF)
    print("fig2 done")


def fig3():
    """28F: hottest index host's disk demand (GB/s, upper tick, worst single loss) against first-wave reads per shard
    request, per fleet row, with the 6 GB/s limit and the named input scenarios."""
    d = json.loads((ROOT / "runs/phase28f/fig3-data.json").read_text())
    sc = json.loads((ROOT / "runs/phase28f/fig3-scenarios.json").read_text()) if (ROOT / "runs/phase28f/fig3-scenarios.json").exists() else {}
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=150)
    fig.patch.set_facecolor(SURF)
    style(ax)
    cols = {"58 q/s on 46+8": S1, "75 q/s on 48+10": S2, "100 q/s on 50+12": S3}   # 65 on 50+12 runs just above 58
    for name, xy in d.items():
        if name not in cols:
            continue
        ax.plot([p[0] for p in xy], [p[1] for p in xy], color=cols[name], linewidth=2, label=name)
    ax.axhline(6.0, color=TEXT2, linewidth=1, linestyle="--")
    ax.text(.05, 6.1, "6 GB/s per host (assumed, not measured)", color=TEXT2, fontsize=7.5)
    for i, (lab, x) in enumerate(sc.items()):
        ax.axvline(x, color=NEUTRAL, linewidth=1, linestyle=":")
        ax.text(x + .05, 1.0 + .7 * i, lab, color=TEXT, fontsize=7.5, rotation=0)
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 20)
    ax.set_xlabel("first-wave reads per shard request (decimal MB)", color=TEXT, fontsize=9)
    ax.set_ylabel("hottest index host, GB/s (upper tick, worst single loss)", color=TEXT, fontsize=9)
    ax.set_title("Disk demand at the binding host: where each fleet row crosses its limit", color=TEXT, fontsize=10, loc="left")
    leg = ax.legend(loc="upper left", fontsize=8, frameon=False)
    for t in leg.get_texts():
        t.set_color(TEXT)
    fig.text(.01, .01, "analytical static stage (40% cache, 40 keyed repairs, E51 evidence); scenarios are measured inputs, not fleet observations",
             color=TEXT2, fontsize=7)
    fig.tight_layout(rect=(0, .03, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(ROOT / "runs/phase28f" / f"fig3-owner-load.{ext}", facecolor=SURF)
    print("fig3 done")


def fig4():
    """28F job 4: within-block median ratios per comparison (leaf reads, paid CPU, client p99), measure and load."""
    import os
    sys.path.insert(0, str(ROOT / "python"))
    os.environ.setdefault("E69_REG", "docs/registry-28f.json")
    import e28f_summary as FS
    e, cal, br = FS.e69_local()
    comps = [("D1/B1", "32 vs 128 KiB, 2,906 MiB"), ("F1/E", "32 vs 128 KiB, 2,615 MiB"), ("C/B1", "64 vs 128 KiB (dose)"),
             ("E/B1", "2,615 vs 2,906 MiB, 128 KiB"), ("F1/D1", "2,615 vs 2,906 MiB, 32 KiB"), ("B1/A", "D vs B, 128 KiB")]
    panels = [("leaf", "bottom-layer reads", .86), ("paid", "paid CPU", 1.03), ("p99", "client p99", 1.10)]
    fig, axes = plt.subplots(1, 3, figsize=(9.0, 4.2), dpi=150, sharey=True)
    fig.patch.set_facecolor(SURF)
    ys = list(range(len(comps)))[::-1]
    for ax, (k, title, gate) in zip(axes, panels):
        style(ax)
        ax.axvline(1.0, color=NEUTRAL, linewidth=1)
        ax.axvline(gate, color=S2, linewidth=1, linestyle="--")
        for y, (c, _) in zip(ys, comps):
            for co, mk in (("measure", "o"), ("load", "^")):
                v = e["cohorts"][co]["pairs"][c][k]
                ax.scatter([v], [y], marker=mk, s=40, color=S1, edgecolor=SURF, linewidth=1.2, zorder=3)
        ax.set_title(title, color=TEXT, fontsize=9, loc="left")
        ax.set_xlim(.6, 1.15)
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels([f"{c}  {d}" for c, d in comps], fontsize=7.5, color=TEXT)
    axes[1].scatter([], [], marker="o", color=S1, s=30, label="measure"); axes[1].scatter([], [], marker="^", color=S1, s=30, label="load")
    leg = axes[1].legend(loc="lower right", fontsize=7.5, frameon=False)
    for t in leg.get_texts():
        t.set_color(TEXT)
    fig.suptitle("Job 4 (one VM, plain stack): paired ratios, median of six blocks; dashed = primary gate (applies to the first two rows)", color=TEXT, fontsize=10, x=.01, ha="left")
    fig.text(.01, .01, "identical replies in all 108,000 timed responses; ratios < 1 favour the first arm", color=TEXT2, fontsize=7.5)
    fig.tight_layout(rect=(0, .04, 1, .95))
    for ext in ("png", "svg"):
        fig.savefig(ROOT / "runs/phase28f" / f"fig4-job4-ratios.{ext}", facecolor=SURF)
    print("fig4 done")


if __name__ == "__main__":
    which = sys.argv[1:] or ["fig1", "fig2"]
    for w in which:
        globals()[w]()
