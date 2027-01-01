"""28J E74 (REGISTRY-28J.md): the FIFO comparisons 28H did not run, on the unchanged E73 kernel.

  e74_fifo.py repro BIN OUT.json        archived E73 cells rerun (registered 24 + disclosed 10-cell supplement)
  e74_fifo.py fifo50 BIN OUT.json       50 q/s, 46+8, D32, 120 coupled cells, stage decomposition per cell
  e74_fifo.py controls BIN OUT.json     58/46+8 A1 and 60/48+10 A1: upper tick, static worst loss, historical, one down
Simulated; 6 GB/s per host is an assumption.
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402
import e76_replay as R  # noqa: E402

SC = {"A1": "historical_jobs12", "D128": "calibrated_d128", "D32": "treatment_d32"}


def _clean(m):
    m = dict(m)
    m.pop("_lat", None)
    if "diag" in m:
        m["diag"] = {k: v for k, v in m["diag"].items() if not k.startswith("_")}
    return m


def _unit(args):
    """One index stream (FIFO), joined for each active count."""
    binp, spec, actives, scratch, with_diag = args
    T, times, ids, r = R.index_with(binp, spec, scratch)
    keys = ("label", "seed", "rate", "lost", "hosts", "billed", "view", "scenario", "point", "tick", "coupled")
    out = []
    for a in actives:
        m = R.metrics(spec, T, times, ids, r, None, a, with_diag=with_diag)
        out.append({k: spec.get(k) for k in keys} | {"active": a} | _clean(m) | {"work": R.work(r, spec), "kernel_s": r["kernel_s"]})
    return out


def spec_for(tr, q, H, G, scn_key, view, seed, rate, lost, coupled=True, **kw):
    scn = SC.get(scn_key, scn_key)
    b = X.base_spec(tr, q, H, G, view, scn if coupled else None) | {"seed": seed, "rate": round(rate, 4), "scenario": scn}
    if lost is not None:
        b["lost"] = lost
    return b | kw


def run_units(jobs):
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        return [c for r in pool.map(_unit, jobs, chunksize=1) for c in r]


# ----------------------------------------------------------------------------- archived reproduction
def repro_select(cells):
    st = lambda c: (c["point"], c["coupled"], c["view"], "healthy" if c["lost"] is None else "lost", c["active"])
    strata = sorted({st(c) for c in cells})
    by = {s: sorted([c for c in cells if st(c) == s], key=lambda c: (c["seed"], c["rate"])) for s in strata}
    reg = [by[s][0] for s in strata[:24]]                      # the registered rule (one per stratum, sorted)
    sup = []
    for p in sorted({c["point"] for c in cells}):               # disclosed supplement: every old point, coupled
        G = next(c["billed"] for c in cells if c["point"] == p)
        for s in ((p, True, "historical", "lost", G - 1), (p, True, "matched", "healthy", G)):
            if s in by and by[s][0] not in reg:
                sup.append(by[s][0])
    return reg, sup


def repro(binp, out):
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    old = json.loads((ROOT / "runs/phase28h/e73-screens.json").read_text())
    pts = old["points"]
    reg, sup = repro_select(old["cells"])
    jobs = []
    for grp, sel in (("registered", reg), ("supplement", sup)):
        for c in sel:
            q, H, G, scn = pts[c["point"]]
            b = X.base_spec(tr, q, H, G, c["view"], scn if c["coupled"] else None) | {"seed": c["seed"], "rate": c["rate"], "scenario": scn,
                                                                                     "label": c["label"], "point": c["point"], "coupled": c["coupled"], "group": grp}
            if c["lost"] is not None:
                b["lost"] = c["lost"]
            jobs.append((binp, b, (c["active"],), scratch, False))
    t0 = time.time()
    got = run_units(jobs)
    rows = []
    for (j, c) in zip(jobs, reg + sup):
        g = next(x for x in got if x["label"] == c["label"] and x["seed"] == c["seed"] and x["rate"] == c["rate"] and x["active"] == c["active"])
        d = {k: abs(g[k] - c[k]) / (1e3 if k in ("p99", "judge_p99", "p50") else 1.0) for k in ("p99", "judge_p99", "p50", "max_host_util", "max_disk_util", "rho_coord", "rho_gpu")}
        bad = [k for k, v in d.items() if v > 1e-8] + ([] if g["passes"] == c["passes"] else ["passes"]) + ([] if g["growing"] == c["growing"] else ["growing"])
        rows.append({"group": j[1]["group"], "point": c["point"], "coupled": c["coupled"], "view": c["view"], "lost": c["lost"], "active": c["active"],
                     "seed": c["seed"], "rate": c["rate"], "passes": c["passes"], "p99_ms": c["p99"], "diff": d, "errors": bad})
    order = lambda r: (r["point"] != "orig50_hist", r["point"] != "q75_d32", r["point"])
    rows.sort(key=order)
    res = {"registered": len(reg), "supplement": len(sup), "points_covered": sorted({r["point"] for r in rows}),
           "errors": sum(bool(r["errors"]) for r in rows), "max_diff": {k: max(r["diff"][k] for r in rows) for k in rows[0]["diff"]},
           "registered_points": sorted({r["point"] for r in rows if r["group"] == "registered"}), "rows": rows, "elapsed_s": time.time() - t0}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("registered", "supplement", "points_covered", "registered_points", "errors", "max_diff", "elapsed_s")}))


# ----------------------------------------------------------------------------- 50 q/s 46+8 D32, FIFO
def grid120(tr, q, H, G, scn_key, scratch, binp, name, seeds=X.SEEDS, with_diag=True):
    lam = 2 * q * .6
    wl = X.worst_loss(q, H, SC[scn_key])
    jobs = []
    for tick in (-1, 0, 1):
        for lost in (None, wl):
            for view in ("historical", "matched"):
                for sd in seeds:
                    b = spec_for(tr, q, H, G, scn_key, view, sd, lam + tick, lost, point=name, tick=tick,
                                 label=f"{name} {view} tick {tick} {'healthy' if lost is None else f'lost {lost}'}")
                    jobs.append((binp, b, (G, G - 1), scratch, with_diag))
    return jobs, wl


def summarize(cells):
    return {"cells": len(cells), "pass": sum(c["passes"] for c in cells), "pass_e76": sum(c["passes_e76"] for c in cells),
            "worst_total_s": max(c["p99"] for c in cells) / 1e3, "worst_judge_s": max(c["judge_p99"] for c in cells) / 1e3,
            "max_disk_util": max(c["max_disk_util"] for c in cells), "max_cpu_util": max(c["max_host_util"] for c in cells),
            "growing": sum(c["growing"] for c in cells),
            "fail_reasons": {k: sum(1 for c in cells if not c["passes"] and f(c)) for k, f in (
                ("p99_gt_1s", lambda c: c["p99"] > 1000), ("judge_ge_250", lambda c: c["judge_p99"] >= 250), ("growing", lambda c: c["growing"]),
                ("cpu_util", lambda c: c["max_host_util"] >= 1), ("disk_util", lambda c: c["max_disk_util"] >= 1))}}


def fifo50(binp, out):
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    jobs, wl = grid120(tr, 50, 46, 8, "D32", scratch, binp, "fifo50_d32")
    t0 = time.time()
    cells = run_units(jobs)
    keyf = lambda c: (c["view"], c["lost"] is None, c["tick"], c["active"], c["seed"])
    cells.sort(key=keyf)
    res = {"row": [50, 46, 8, "D32"], "f_MB": X.SCEN["treatment_d32"], "static_worst_loss": wl, "summary": summarize(cells),
           "by_state": {f"{v} {'healthy' if h else 'lost'} active {a}": summarize([c for c in cells if c["view"] == v and (c["lost"] is None) == h and c["active"] == a])
                        for v in ("historical", "matched") for h in (True, False) for a in (8, 7)},
           "first_fail_key": next(({k: c[k] for k in ("view", "lost", "tick", "rate", "seed", "active")} for c in cells if not c["passes"]), None),
           "cells": cells, "elapsed_s": time.time() - t0}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res["summary"]), res["first_fail_key"], round(res["elapsed_s"]))


def controls(binp, out):
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    res = {}
    t0 = time.time()
    for name, (q, H, G) in (("a1_58", (58, 46, 8)), ("a1_60", (60, 48, 10))):
        wl = X.worst_loss(q, H, SC["A1"])
        jobs = [(binp, spec_for(tr, q, H, G, "A1", "historical", sd, 2 * q * .6 + 1, wl, point=name, tick=1, label=f"{name} historical upper lost {wl}"),
                 (G - 1,), scratch, False) for sd in X.SEEDS]
        cells = run_units(jobs)
        res[name] = {"row": [q, H, G, "A1"], "static_worst_loss": wl, "upper_rate": round(2 * q * .6 + 1, 4), "upper_fail_count": sum(not c["passes"] for c in cells),
                     "summary": summarize(cells), "cells": cells}
        print(name, res[name]["upper_fail_count"], json.dumps(res[name]["summary"]))
    res["elapsed_s"] = time.time() - t0
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"repro": repro, "fifo50": fifo50, "controls": controls}[cmd](sys.argv[2], sys.argv[3])
