"""28K figures (static PNG and SVG, light surface) from aggregate files only; palette and style of e28h_figures.

  fig7  M0-M4 (upper tick, static worst loss, one judge down, historical CPU; five seeds each): total p99 under
        immediate dispatch F and the frozen challenger S, per seed (dots) and median (bar), 1 s gate line, log seconds.
  fig8  M0 and M4, the exact worst 1% of scored parents: mean milliseconds in each stage (admission, first wave,
        repairs, evidence, post-index), F against S (median over five seeds).
  e28j_figures.py data | plot
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from e28h_figures import GRID, NEUTRAL, S1, S2, S3, S4, SURF, TEXT, TEXT2, style  # noqa: E402

OUT = ROOT / "runs/phase28j"
LABEL = {"M0": "50 q/s 46+8 A1", "M1": "50 q/s 46+8 D32", "M2": "50 q/s 46+8 D128", "M3": "60 q/s 48+10 D32", "M4": "75 q/s 48+10 D32"}
STAGES = ("admit", "first", "repair", "evidence", "post_index")
STAGE_LABEL = {"admit": "admission", "first": "first wave", "repair": "repairs", "evidence": "evidence", "post_index": "post-index"}


def data():
    pan = json.loads((OUT / "e76-panel.json").read_text())["summary"]
    rows = []
    for m in LABEL:
        for a in ("F", "S"):
            for sd, p, jd in zip((49101, 49102, 49103, 49104, 49105), pan[m][a]["p99_s"], pan[m][a]["judge_s"]):
                rows.append({"row": m, "label": LABEL[m], "arm": a, "seed": sd, "p99_s": p, "judge_p99_s": jd})
    (OUT / "fig7-data.json").write_text(json.dumps({"cells": "upper tick, static worst loss, one judge down, historical CPU", "rows": rows}, indent=1) + "\n", newline="\n")
    (OUT / "fig7-data.csv").write_text("row,label,arm,seed,p99_s,judge_p99_s\n" + "".join(
        f"{r['row']},{r['label']},{r['arm']},{r['seed']},{r['p99_s']:.6f},{r['judge_p99_s']:.6f}\n" for r in rows), newline="\n")
    f8 = [{"row": m, "label": LABEL[m], "arm": a, **{s: pan[m][a]["tail_mean_ms"][s] for s in STAGES}, "sum": pan[m][a]["tail_mean_ms"]["sum"]}
          for m in ("M0", "M4") for a in ("F", "S")]
    (OUT / "fig8-data.json").write_text(json.dumps({"tail": "exact worst 1% of scored parents, median over five seeds", "rows": f8}, indent=1) + "\n", newline="\n")
    (OUT / "fig8-data.csv").write_text("row,label,arm," + ",".join(STAGES) + ",sum\n" + "".join(
        f"{r['row']},{r['label']},{r['arm']}," + ",".join(f"{r[s]:.3f}" for s in STAGES) + f",{r['sum']:.3f}\n" for r in f8), newline="\n")
    print("data written")


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, NullFormatter
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
    d7 = json.loads((OUT / "fig7-data.json").read_text())["rows"]
    fig, ax = plt.subplots(figsize=(8.4, 4.2), dpi=150)
    fig.patch.set_facecolor(SURF)
    style(ax)
    ms = list(LABEL)
    for i, m in enumerate(ms):
        for k, (a, col) in enumerate((("F", S2), ("S", S1))):
            v = sorted(r["p99_s"] for r in d7 if r["row"] == m and r["arm"] == a)
            x = i + (-.17 if a == "F" else .17)
            med = v[2]
            ax.bar(x, med, width=.3, color=col, alpha=.28, zorder=2, edgecolor=SURF, linewidth=2)
            ax.scatter([x] * 5, v, s=22, color=col, zorder=3, edgecolor=SURF, linewidth=1)
    ax.axhline(1.0, color=TEXT2, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
    ax.text(len(ms) - .45, 1.04, "1 s gate", color=TEXT2, fontsize=8.5, ha="right", va="bottom")
    ax.set_yscale("log")
    ax.set_ylim(.2, 8)
    ax.yaxis.set_major_locator(FixedLocator([.25, .5, 1, 2, 4, 8]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_yticklabels(["0.25", "0.5", "1", "2", "4", "8"])
    ax.set_xticks(range(len(ms)))
    ax.set_xticklabels([f"{m}\n{LABEL[m]}" for m in ms], fontsize=8.5, color=TEXT)
    ax.set_ylabel("total p99 (s, log)", color=TEXT2, fontsize=9)
    ax.scatter([], [], s=22, color=S2, label="F: dispatch at arrival")
    ax.scatter([], [], s=22, color=S1, label="S: uniform spacing ⌈G/2⌉")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)
    ax.set_title("Simulated paired p99: five seeds per row (dots), median (bar); upper tick, worst loss, one judge down", fontsize=9.5, color=TEXT, loc="left")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig7-paired-p99.{ext}", facecolor=SURF)
    plt.close(fig)
    d8 = json.loads((OUT / "fig8-data.json").read_text())["rows"]
    fig, ax = plt.subplots(figsize=(8.4, 3.4), dpi=150)
    fig.patch.set_facecolor(SURF)
    style(ax)
    cols = {"admit": S1, "first": S2, "repair": S3, "evidence": S4, "post_index": NEUTRAL}
    ys = []
    for k, r in enumerate(d8):
        y = len(d8) - 1 - k
        ys.append((y, f"{r['row']} {r['arm']}  ({r['label']})"))
        left = 0.0
        for s in STAGES:
            w = max(r[s], 0.0)
            ax.barh(y, w, left=left, color=cols[s], height=.62, edgecolor=SURF, linewidth=2, zorder=2)
            left += w
        ax.text(left + 40, y, f"{r['sum'] / 1e3:.2f} s", va="center", fontsize=8.5, color=TEXT)
    ax.set_yticks([y for y, _ in ys])
    ax.set_yticklabels([t for _, t in ys], fontsize=8.5, color=TEXT)
    ax.set_xlabel("mean ms in the worst 1% of parents (median of five seeds)", color=TEXT2, fontsize=9)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=cols[s], label=STAGE_LABEL[s]) for s in STAGES], frameon=False, fontsize=8.5, loc="lower right", ncol=5, bbox_to_anchor=(1, 1.0))
    ax.grid(True, axis="y", color=SURF)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig8-tail-stages.{ext}", facecolor=SURF)
    plt.close(fig)
    print("figures written")


if __name__ == "__main__":
    {"data": data, "plot": plot}[sys.argv[1]]()
