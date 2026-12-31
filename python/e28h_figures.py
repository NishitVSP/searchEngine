"""28H figures (static PNG and SVG, light surface) from aggregate files only.

  fig5  host disk demand (GB/s, upper tick) against average q/s per index fleet: the ideal perfect-balance requirement
        lambda W / (H - 1) and the static hottest C0 owner over healthy and every single loss, with the 6 GB/s assumption
        (treatment_d32 input). Data: runs/phase28h/fig5-data.json (+ .csv).
  fig6  75 q/s on 48+10, treatment_d32, historical CPU, lost 0, 9 active judges, upper tick, five seeds: left, total p99
        in the CPU-only E34 replay and in the coupled CPU + disk replay (log seconds, 1 s reference); right, certified
        late parents (matched E56, E72) against the allowance (counts). Data: runs/phase28h/fig6-data.json (+ .csv).

  e28h_figures.py data | plot        (data: WSL, the E66 disk model; plot: matplotlib)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
OUT = ROOT / "runs/phase28h"
TEXT, TEXT2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
S1, S2, S3, S4, NEUTRAL = "#257de0", "#f47230", "#00b894", "#9b59b6", "#8c8c8c"
FLEETS = (46, 48, 50, 52)
QS = (50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100)


def data():
    from fractions import Fraction as Fr
    import e66_capacity as C
    import e71_grid as G
    f = G.F_D32
    rows = []
    for H in FLEETS:
        for q in QS:
            ideal = float(G.lam(q) * G.W(Fr(f)) / (H - 1) / 1000)
            d = C.disk(H, q, float(f), C.REPAIR_Q3)
            rows.append({"H": H, "q": q, "ideal_GB_s": ideal, "static_GB_s": d["worst_GB_s"], "worst_loss": d["worst_loss"]})
    (OUT / "fig5-data.json").write_text(json.dumps({"input_MB": f, "limit_GB_s": 6.0, "rows": rows}, indent=1) + "\n", newline="\n")
    (OUT / "fig5-data.csv").write_text("H,q,ideal_GB_s,static_GB_s,worst_loss\n" + "".join(
        f"{r['H']},{r['q']},{r['ideal_GB_s']:.6f},{r['static_GB_s']:.6f},{r['worst_loss']}\n" for r in rows), newline="\n")
    pr = json.loads((OUT / "e73-primary.json").read_text())["seeds"]
    e72 = json.loads((OUT / "e72-panel.json").read_text())["states"]
    f6 = []
    for sd, v in pr.items():
        s = e72[f"primary | 75 48 lost 0 seed {sd} upper"]["suffix"]
        f6.append({"seed": int(sd), "cpu_only_p99_s": v["cpu_only"]["p99"] / 1e3, "coupled_p99_s": v["coupled"]["p99"] / 1e3,
                   "coupled_judge_p99_s": v["coupled"]["judge_p99"] / 1e3, "allowed": s["allowed"], "e56_matched": s["e56_matched"], "e72": s["e72"],
                   "coupled_late": v["coupled"]["late_scored"], "cpu_only_late": v["cpu_only"]["late_scored"]})
    (OUT / "fig6-data.json").write_text(json.dumps({"point": "75 q/s, 48+10, treatment_d32, historical, lost 0, 9 active, lambda 91", "rows": f6}, indent=1) + "\n", newline="\n")
    keys = list(f6[0])
    (OUT / "fig6-data.csv").write_text(",".join(keys) + "\n" + "".join(",".join(str(r[k]) for k in keys) + "\n" for r in f6), newline="\n")
    print("data written")


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.grid(True, color=GRID, linewidth=.6)
    ax.set_axisbelow(True)


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.loads((OUT / "fig5-data.json").read_text())
    fig, ax = plt.subplots(figsize=(7.4, 4.6), dpi=150)
    fig.patch.set_facecolor(SURF)
    style(ax)
    cols = dict(zip(FLEETS, (S1, S2, S3, S4)))
    for H in FLEETS:
        r = [x for x in d["rows"] if x["H"] == H]
        ax.plot([x["q"] for x in r], [x["static_GB_s"] for x in r], color=cols[H], linewidth=2, label=f"{H} index hosts: static hottest owner")
        ax.plot([x["q"] for x in r], [x["ideal_GB_s"] for x in r], color=cols[H], linewidth=1, linestyle="--")
        last = r[-1]
        ax.text(last["q"] + .6, last["static_GB_s"], f"{H}", color=TEXT, fontsize=8, va="center")
    ax.axhline(6.0, color=TEXT2, linewidth=1, linestyle=":")
    ax.text(50.5, 6.08, "6 GB/s per host (assumed)", color=TEXT2, fontsize=7.5)
    ax.set_xlim(48, 104)
    ax.set_xlabel("average queries per second (peak = 2 x average, 40% cache, upper tick)", color=TEXT, fontsize=9)
    ax.set_ylabel("disk demand per index host, GB/s", color=TEXT, fontsize=9)
    ax.set_title("Where each index fleet crosses the 6 GB/s assumption (job-4 32 KiB input, 2.937 MB)", color=TEXT, fontsize=10, loc="left")
    leg = ax.legend(loc="upper left", fontsize=7.5, frameon=False)
    for t in leg.get_texts():
        t.set_color(TEXT)
    fig.text(.01, .045, "solid: hottest C0 owner over healthy and every single loss (E66); dashed: perfect balancing over H - 1 hosts",
             color=TEXT2, fontsize=6.8)
    fig.text(.01, .01, "bills with 8 judges: 46 hosts $26,998.11, 48 $27,732.27, 50 $28,466.43, 52 $29,200.59 (+$301.08 per judge)", color=TEXT2, fontsize=6.8)
    fig.tight_layout(rect=(0, .07, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig5-disk-limits.{ext}", facecolor=SURF)
    d = json.loads((OUT / "fig6-data.json").read_text())["rows"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(8.6, 4.0), dpi=150, gridspec_kw={"width_ratios": [1, 1.2]})
    fig.patch.set_facecolor(SURF)
    for ax in (a, b):
        style(ax)
    xs = list(range(len(d)))
    for i, r in enumerate(d):
        a.plot([0, 1], [r["cpu_only_p99_s"], r["coupled_p99_s"]], color=NEUTRAL, linewidth=1)
    a.scatter([0] * len(d), [r["cpu_only_p99_s"] for r in d], color=S1, s=36, zorder=3, label="CPU-only replay (E34)")
    a.scatter([1] * len(d), [r["coupled_p99_s"] for r in d], color=S2, s=36, zorder=3, label="CPU + disk queue (E73)")
    a.axhline(1.0, color=TEXT2, linewidth=1, linestyle=":")
    a.text(.02, 1.06, "p99 limit 1 s", color=TEXT2, fontsize=7.5)
    a.set_yscale("log")
    from matplotlib.ticker import FixedLocator, NullFormatter
    a.yaxis.set_major_locator(FixedLocator([.5, 1, 2, 4, 6]))
    a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g} s"))
    a.yaxis.set_minor_formatter(NullFormatter())
    a.set_ylim(.5, 8)
    a.set_xticks([0, 1], ["CPU-only", "coupled"])
    a.set_xlim(-.4, 1.4)
    a.set_ylabel("end-to-end p99, seconds (log)", color=TEXT, fontsize=9)
    a.set_title("Same parents, five seeds", color=TEXT, fontsize=9.5, loc="left")
    leg = a.legend(loc="upper left", fontsize=7, frameon=False)
    for t in leg.get_texts():
        t.set_color(TEXT)
    w = .27
    b.bar([x - w for x in xs], [r["e56_matched"] for r in d], w, color=S1, label="matched E56 (half-second bins)")
    b.bar(xs, [r["e72"] for r in d], w, color=S2, label="E72 (every interval)")
    b.bar([x + w for x in xs], [r["allowed"] for r in d], w, color=NEUTRAL, label="allowed late at p99 <= 1 s")
    b.set_xticks(xs, [str(r["seed"]) for r in d], fontsize=8)
    b.set_ylabel("parents (scored suffix)", color=TEXT, fontsize=9)
    b.set_ylim(0, 2100)
    b.set_title("Certified late parents vs allowance", color=TEXT, fontsize=9.5, loc="left")
    leg = b.legend(loc="upper left", fontsize=7, frameon=False, ncol=2)
    for t in leg.get_texts():
        t.set_color(TEXT)
    fig.text(.01, .01, "75 q/s on 48+10, job-4 32 KiB input, historical CPU, host 0 lost, 9 of 10 judges, 91 misses/s; simulated, 6 GB/s fluid disk assumed",
             color=TEXT2, fontsize=6.5)
    fig.tight_layout(rect=(0, .04, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig6-coupled-p99.{ext}", facecolor=SURF)
    print("plots written")


if __name__ == "__main__":
    {"data": data, "plot": plot}[sys.argv[1]]()
