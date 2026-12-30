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


if __name__ == "__main__":
    which = sys.argv[1:] or ["fig1", "fig2"]
    for w in which:
        globals()[w]()
