"""27B: monthly bill vs supported q/s for the rows of DECISION-REPORT-27B.md (static PNG, light surface).
Filled = replay-guarded (205/205 per state) with the modeled disk fitting; hollow = conditional (disk fits only as a
mean-rate model, a failed side gate, or a five-seed screen); cross = fails the served-byte disk model.
  e27b_chart.py OUT.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
ROWS = [  # q/s, bill, policy, state, label
    (50, 26998.11, "Q+3/160", "filled", "46+8, 27A guards"),
    (58, 26998.11, "Q+3/160", "hollow", "46+8, spread, guarded;\nmean-rate disk, +21% fan-out"),
    (50, 29068.59, "Q+3/160 stress", "filled", "stress 50+10, guarded"),
    (75, 27299.19, "Q/160", "hollow", "46+9, spread, guarded;\nremedy gate fails (fan-out)"),
    (100, 34075.71, "Q/160", "hollow", "62+12, screen only"),
    (100, 33341.55, "Q/160", "cross", "60+12: served disk fails"),
]


def main(out):
    fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=150)
    for q, b, pol, st, lab in ROWS:
        c = BLUE if pol.startswith("Q+3") else ORANGE
        m = "s" if "stress" in pol else "o"
        if st == "cross":
            ax.scatter([q], [b / 1000], marker="x", s=70, color=c, linewidths=2, zorder=3)
        else:
            ax.scatter([q], [b / 1000], marker=m, s=80, facecolor=c if st == "filled" else "white", edgecolor=c,
                       linewidths=2, zorder=3)
        dx, dy, ha = 1.6, 0.0, "left"
        if q == 100:
            dx, ha = -1.6, "right"
        if q == 50 and "stress" in pol:
            dy = 0.25
        if q == 50 and st == "filled" and "stress" not in pol:
            dx, dy, ha = -1.6, -0.45, "right"
        if q == 58:
            dy = 0.3
        ax.annotate(f"{q} q/s · ${b:,.0f}\n{lab}", (q, b / 1000), xytext=(q + dx, b / 1000 + dy), fontsize=7.5,
                    color=INK, ha=ha, va="center")
    ax.axhline(30, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(35.0, 30.12, "$30k comparison point", fontsize=7.5, color=INK2)
    ax.set_xlim(34, 112)
    ax.set_ylim(25.5, 35.5)
    ax.set_xlabel("supported average queries per second (100B pages, one judge charged as unavailable)", fontsize=8.5, color=INK)
    ax.set_ylabel("monthly bill, $ thousands (comparison anchors)", fontsize=8.5, color=INK)
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color=BLUE, markersize=7, label="Q+3/160 (reference quality)"),
         Line2D([], [], marker="o", ls="", color=ORANGE, markersize=7, label="Q/160 (throughput policy)"),
         Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=INK2, markersize=7, label="conditional (hollow)"),
         Line2D([], [], marker="s", ls="", color=BLUE, markersize=7, label="combined stress (square)"),
         Line2D([], [], marker="x", ls="", color=INK2, markersize=7, label="fails served-byte disk")]
    ax.legend(handles=h, fontsize=7.5, frameon=False, loc="upper left")
    ax.set_title("27B: bill vs supported q/s (trace replay + owner model; not a measured service)", fontsize=9.5, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(out)


if __name__ == "__main__":
    main(sys.argv[1])
