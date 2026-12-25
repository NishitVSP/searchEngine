"""25B deliverable 3: two plots with their source data (no interpolated points).

  e31_plots.py SCREEN.json FRONTIER.json OUTDIR
    1. guarded through-judge p99 against index host count, scenarios A / B / C, the 1 s line (worst seed per point;
       a point with any incomplete or unstable seed is drawn hollow and labelled)
    2. quality (dev MRR@10) against monthly cost, with tested 50 q/s points and unavailable rows marked
"""
import json
import sys
from pathlib import Path


def main(screen, frontier, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    S = json.loads(Path(screen).read_text())["cells"]
    arm = json.loads(Path(frontier).read_text()).get("selected_arm", "R")
    data = {}
    for sc in ("A", "B", "C"):
        pts = []
        for h in sorted({c["hosts"] for c in S}):
            cs = [c for c in S if c["scenario"] == sc and c["arm"] == arm and c["hosts"] == h and c["rate"] == 60.0]
            if not cs:
                continue
            pts.append({"hosts": h, "worst_p99_ms": max(c["p99"] for c in cs), "all_pass": all(c["passes"] for c in cs),
                        "stable": all(c["max_host_util"] < 1 and not c["growing"] for c in cs)})
        data[sc] = pts
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    for sc, col in (("A", "#b2182b"), ("B", "#2166ac"), ("C", "#1b7837")):
        p = data.get(sc, [])
        if not p:
            continue
        ax.plot([x["hosts"] for x in p], [x["worst_p99_ms"] for x in p], color=col, label=f"scenario {sc}")
        for x in p:
            ax.plot(x["hosts"], x["worst_p99_ms"], "o", color=col, mfc=col if x["stable"] else "white")
    ax.axhline(1000, color="k", lw=0.8, ls="--"); ax.text(46.2, 1050, "1 s", fontsize=8)
    ax.set_yscale("log"); ax.set_xlabel("index hosts (AX102)"); ax.set_ylabel("worst-seed through-judge p99 (ms)")
    ax.set_title(f"60 peak misses/s, arm {arm}, seeds 7-11 (hollow: unstable)", fontsize=9); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "p99-vs-hosts.png", dpi=130); fig.savefig(out / "p99-vs-hosts.svg")
    (out / "p99-vs-hosts.json").write_text(json.dumps({"arm": arm, "points": data}, indent=1))
    F = json.loads(Path(frontier).read_text())
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    for r in F["rows"]:
        m = "o" if r.get("tested") else "s"
        ax.plot(r["cost"], r["dev"], m, color="#333" if r.get("tested") else "#999", mfc="#333" if r.get("tested") else "white")
        ax.annotate(r["label"], (r["cost"], r["dev"]), fontsize=7, xytext=(4, 2), textcoords="offset points")
    for r in F.get("unavailable", []):
        ax.annotate(f"{r} (unavailable)", (0.02, 0.02 + 0.05 * F["unavailable"].index(r)), xycoords="axes fraction", fontsize=7, color="#b2182b")
    ax.set_xlabel("monthly bill ($, fixed profile)"); ax.set_ylabel("dev MRR@10 (14-shard v1)")
    ax.set_title("quality vs bill; filled = tested in the replay at its own load", fontsize=9)
    fig.tight_layout(); fig.savefig(out / "quality-vs-cost.png", dpi=130); fig.savefig(out / "quality-vs-cost.svg")
    (out / "quality-vs-cost.json").write_text(json.dumps(F, indent=1))
    print("wrote", sorted(p.name for p in out.iterdir()))


if __name__ == "__main__":
    main(*sys.argv[1:4])
