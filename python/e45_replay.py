"""E45 (27A, REGISTRY-27A.md): queue audit on the C0 replay from the frozen 25B traces.

  e45_replay.py repro TRACES OUT        the 26A panel rows re-run (seeds 38201-38205): decisions and p99 within 0.1 ms
  e45_replay.py screen TRACES OUT CONV  new screens at seeds 45101-45105; CONV = historical | matched:MF:MR (per-component
                                        multipliers from runner B, smt 1, g 1)
  e45_replay.py guard TRACES OUT CONV   fixed-worker 46+8 loss-0 guard, 59-61 by .05, seeds 45201-45205 (205 cells)
Fixed fleet: coordinator workers are held at the center provisioning of each row (workers_at(center, cache)).
"""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREEN = (45101, 45102, 45103, 45104, 45105)
GUARD = (45201, 45202, 45203, 45204, 45205)
A_W = 16.056426476302406


def base(traces, conv):
    import queue25a as QA
    b3 = {"traces": traces, "arm": "U", "rep": "Q3", "rate": 60.0, "billed": 7, "cache": 0.40, "smt": 1.31, "schedule": "C0",
          "transfer": "full", "scenario": "C", "workers_fixed": QA.workers_at(60.0, 0.40)}
    bq75 = b3 | {"arm": "UQ", "rep": "Q", "rate": 90.0, "billed": 9, "workers_fixed": QA.workers_at(90.0, 0.40)}
    bq100 = b3 | {"arm": "UQ", "rep": "Q", "rate": 120.0, "billed": 12, "workers_fixed": QA.workers_at(120.0, 0.40)}
    if conv.startswith("matched:"):
        _, mf, mr = conv.split(":")
        extra = {"smt": 1.0, "mult_first": float(mf), "mult_rep": float(mr)}
        b3, bq75, bq100 = (x | extra for x in (b3, bq75, bq100))
    return b3, bq75, bq100


def run_cells(cells, out):
    from multiprocessing import Pool
    import e34_replay as E
    with Pool(int(os.environ.get("E31_POOL", "10"))) as pool:
        res = pool.map(E.cell, cells, chunksize=1)
    Path(out).write_text(json.dumps(res), newline="\n")
    g = defaultdict(list)
    for c in res:
        g[c["label"]].append(c)
    summ = {lab: {"pass": sum(c["passes"] for c in v), "cells": len(v), "worst_p99": max(c["p99"] for c in v),
                  "worst_judge_p99": max(c["judge_p99"] for c in v), "max_util": max(c["max_host_util"] for c in v),
                  "p99_by_seed": {c["seed"]: c["p99"] for c in v}} for lab, v in g.items()}
    for lab, v in summ.items():
        print(f"{lab:30s} pass {v['pass']}/{v['cells']} worst p99 {v['worst_p99']:9.1f} judge {v['worst_judge_p99']:7.1f} util {v['max_util']:.4f}", flush=True)
    return summ


def repro(traces, out):
    old = json.load(open("runs/phase26a/e38-replay-panel.json"))
    import e38_replay as R
    specs = R.specs(traces, "panel")
    for sp, o in zip(specs, old):
        assert sp["label"] == o["label"] and sp["seed"] == o["seed"], "panel order"
    from multiprocessing import Pool
    import e34_replay as E
    with Pool(int(os.environ.get("E31_POOL", "10"))) as pool:
        new = pool.map(E.cell, specs, chunksize=1)
    worst = max(abs(a["p99"] - b["p99"]) for a, b in zip(new, old))
    same = all(a["passes"] == b["passes"] for a, b in zip(new, old))
    g205 = {}
    for name in ("guard-46+7", "guard-46+8-lost0"):
        cells = json.load(open(f"runs/phase26a/e38-replay-{name}.json"))
        keys = {(c["rate"], c["seed"]) for c in cells}
        g205[name] = {"cells": len(cells), "unique": len(keys), "pass": sum(c["passes"] for c in cells)}
    res = {"cells": len(new), "decisions_identical": same, "max_abs_p99_diff_ms": worst, "reproduces": same and worst <= 0.1,
           "guards": g205}
    Path(out).write_text(json.dumps(res, indent=1), newline="\n")
    print(json.dumps(res))


def screen(traces, out, conv="historical"):
    b3, bq75, bq100 = base(traces, conv)
    cells = []
    for sd in SCREEN:
        cells.append(b3 | {"hosts": 46, "seed": sd, "label": f"{conv} 46+7 healthy"})
        for lost in (0, 23, 10):
            cells.append(b3 | {"hosts": 46, "seed": sd, "lost": lost, "label": f"{conv} 46+7 lost {lost}"})
        cells.append(b3 | {"hosts": 46, "seed": sd, "billed": 8, "label": f"{conv} 46+8 healthy"})
        for lost in (0, 23, 10):
            cells.append(b3 | {"hosts": 46, "seed": sd, "billed": 8, "lost": lost, "label": f"{conv} 46+8 lost {lost}"})
        cells.append(bq75 | {"hosts": 46, "seed": sd, "label": f"{conv} 75 Q 46+9"})
        cells.append(bq100 | {"hosts": 60, "seed": sd, "label": f"{conv} 100 Q 60+12"})
    run_cells(cells, out)


def guard(traces, out, conv="historical", lost="0"):
    b3, _, _ = base(traces, conv)
    lo = None if lost == "healthy" else int(lost)
    cells = [b3 | {"hosts": 46, "billed": 8, "lost": lo, "seed": sd, "rate": round(59 + i * 0.05, 4), "label": f"{conv} guard 46+8 {lost}"}
             for i in range(41) for sd in GUARD]
    assert len({(c["rate"], c["seed"]) for c in cells}) == 205
    run_cells(cells, out)


def sens(traces, out, conv="historical"):
    """One factor at a time at center (seeds 45101-45105): g, SMT, 30% cache, no judge transfer, 80 repairs, and the
    combined stress (30% cache, SMT 1.15, no transfer, 9 billed); rows 46+7 healthy and 46+8 hottest-owner loss."""
    b3, _, _ = base(traces, conv)
    import queue25a as QA
    cells = []
    for sd in SCREEN:
        for row, extra in (("46+7 healthy", {"hosts": 46}), ("46+8 lost 0", {"hosts": 46, "billed": 8, "lost": 0})):
            for g in (0.9, 1.0, 1.1, 1.2, 1.24, 1.27, 1.30, 1.40):
                cells.append(b3 | extra | {"seed": sd, "g": g, "label": f"{row} g{g}"})
            for smt in (1.0, 1.15):
                cells.append(b3 | extra | {"seed": sd, "smt": smt, "label": f"{row} smt{smt}"})
            cells.append(b3 | extra | {"seed": sd, "rate": 70.0, "cache": 0.30, "workers_fixed": QA.workers_at(70.0, 0.30), "label": f"{row} cache30"})
            cells.append(b3 | extra | {"seed": sd, "transfer": "none", "label": f"{row} no-transfer"})
            cells.append(b3 | extra | {"seed": sd, "r": 80, "label": f"{row} repairs80"})
        for hosts, billed in ((46, 9), (48, 9), (50, 9)):
            cells.append(b3 | {"hosts": hosts, "billed": billed, "lost": 0, "seed": sd, "rate": 70.0, "cache": 0.30, "smt": 1.15,
                               "transfer": "none", "workers_fixed": QA.workers_at(70.0, 0.30), "label": f"combined {hosts}+{billed} lost 0"})
    run_cells(cells, out)


def gsweep(traces, out, conv):
    b3, _, _ = base(traces, conv)
    cells = []
    for sd in SCREEN:
        for g in (1.1, 1.2, 1.3, 1.4, 1.5, 1.6):
            cells.append(b3 | {"hosts": 46, "seed": sd, "g": g, "label": f"46+7 healthy g{g}"})
            cells.append(b3 | {"hosts": 46, "billed": 8, "lost": 0, "seed": sd, "g": g, "label": f"46+8 lost 0 g{g}"})
    run_cells(cells, out)


if __name__ == "__main__":
    {"repro": repro, "screen": screen, "guard": guard, "sens": sens, "gsweep": gsweep}[sys.argv[1]](*sys.argv[2:])
