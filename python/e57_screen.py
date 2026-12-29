"""27C E57 optional center screen (REGISTRY-27C.md F35/F36): the old five-seed 46+8 center cells at 50 and 58 q/s, C0, the
original 27B loss IDs, with only the declared first-wave input changed: the U3 arm trace times x the measured I0/R3 Rust
ratio (job B, median of five measure pairs). Policy, analysis, repairs (original matched Q+3 policy), judge and coordinator
inputs are the 27B ones. A conditional simulation, not a supported capacity.

  e57_screen.py OUTDIR [--views historical,matched]   (WSL; E31_POOL workers)
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e49_replay as R  # noqa: E402



def cells(ratio, views, TRACES):
    import e31_replay as ER
    nl = ER.named_losses(46)
    losses = sorted({nl["hot_bank0"], nl["hot_bank1"], nl["light"], 0, 23, 10})
    out = []
    for conv in views:
        for q in (50, 58):
            b = R.base(TRACES, "Q3", q, .40, 8, conv) | {"hosts": 46, "arm_ratio": ratio}
            for sd in R.SCREEN:
                out.append(b | {"seed": sd, "label": f"{conv} I0 {q} 46+8 healthy C0"})
                for lost in losses:
                    out.append(b | {"seed": sd, "lost": lost, "schedule": "C0", "label": f"{conv} I0 {q} 46+8 lost {lost} C0"})
    return out, losses


def band_cells(ratio, views, TRACES, q=58, bl=8):
    """The 27B guard band (e49_replay.guard_cells: centre +- 1 misses/s in 0.05 steps x the CONFIRM seeds = 205 cells per
    state) for the highest passing centre row: C0 healthy and lost 0/10/23 (primary), spread lost 0/10/23 (conditional)."""
    out = []
    for conv in views:
        b = R.base(TRACES, "Q3", q, .40, bl, conv) | {"hosts": 46, "arm_ratio": ratio}
        for lost, sch in [(None, "C0")] + [(l, "C0") for l in (0, 10, 23)] + [(l, "spread") for l in (0, 10, 23)]:
            bb = b | ({"lost": lost, "schedule": sch} if lost is not None else {})
            out += R.guard_cells(bb, f"band {conv} I0 {q} 46+{bl} {'healthy C0' if lost is None else f'lost {lost} {sch}'}", b["rate"])
    return out


def main(outdir, views=("historical",), band=False):
    import gzip
    B = json.loads((ROOT / "runs/phase27c/e54-B.json").read_text())
    ratio = B["aggregate"]["measure"]["rust"]
    Path(outdir).mkdir(parents=True, exist_ok=True)
    TRACES = str(Path(outdir) / "traces.json")      # the frozen 25B traces, gunzipped first (as reproduce_27b does)
    if not Path(TRACES).exists():
        Path(TRACES).write_bytes(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    cs, losses = (band_cells(ratio, views, TRACES), [0, 10, 23]) if band else cells(ratio, views, TRACES)
    cfg = json.dumps([{k: v for k, v in c.items() if k != "traces"} for c in cs], sort_keys=True).encode()
    import hashlib as _h
    tr = _h.sha256(Path(TRACES).read_bytes()).hexdigest()
    h = hashlib.sha256(cfg).hexdigest()
    stage = "e57band" if band else "e57screen"
    Path(outdir, f"{stage}-config.sha256").write_text(h + "\n" + tr + "  traces.json\n")
    print("config sha256", h, "cells", len(cs), flush=True)
    res = R.run_cells(cs)
    s = R.save(outdir, stage, res, {"arm_ratio": ratio, "losses": losses, "config_sha256": h, "traces_sha256": tr, "views": list(views)})
    if band:
        return
    f35 = s[f"historical I0 50 46+8 healthy C0"]["pass"] if "historical" in views else None
    f36 = s[f"historical I0 58 46+8 lost 0 C0"]["pass"] if "historical" in views else None
    doc = json.loads(Path(outdir, "e49-e57screen.json").read_text()) | {"forecast_27C-F35": f35, "forecast_27C-F36": f36}
    Path(outdir, "e49-e57screen.json").write_text(json.dumps(doc, indent=1) + "\n", newline="\n")
    print(json.dumps({"F35": f35, "F36": f36}))


if __name__ == "__main__":
    if "--e58" in sys.argv:
        if "--band" not in sys.argv:
            raise SystemExit("E60 requires --band")
        from e60_replay import run
        run(Path(sys.argv[1]), Path(sys.argv[sys.argv.index("--e58") + 1]))
        sys.exit(0)
    v = ("historical",)
    if "--views" in sys.argv:
        v = tuple(sys.argv[sys.argv.index("--views") + 1].split(","))
    main(sys.argv[1], v, "--band" in sys.argv)
