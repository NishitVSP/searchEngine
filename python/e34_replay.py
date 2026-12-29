"""E34 (25C, cover §3 "Conditional trace branch"): C0 (alternating banks, immediate redirection), the same-flow spread
control and flow-pack on the actual placement, replayed with 25B's per-request Q/160 traces (U-Q, the promoted exact
path) through e31_replay.waves and E29's e2e_join. Paired common random numbers: one arrival stream, qid draw and
repair draw per seed, shared by the three schedules.

  e34_replay.py run TRACES OUT PLAN      PLAN: primary | screen | sens | loads | guard
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))

SCREEN, CONFIRM = (34101, 34102, 34103), (34201, 34202, 34203, 34204, 34205)
N = 953
_SCHED = {}


def schedules(H, lost):
    """{"C0": rows, "spread": rows, "packed": rows} on the actual E24 pairs (ring when E24 matches it)."""
    key = (H, lost)
    if key not in _SCHED:
        import e34_plan as P
        pairs, _ = P.e24_pairs(H)
        h = H // 2
        orig, packed, _ = P.survivor_plan(pairs, h, lost, True)
        _, spread, _ = P.survivor_plan(pairs, h, lost, False)
        _SCHED[key] = {"C0": [orig[0], orig[1]], "spread": spread, "packed": packed}
        if N >= h * h:                                  # E29's rotation, a fourth control where legal
            import e29_fleet as F
            copies, plan = F.make_plan(N, h, rotate=True)
            _SCHED[key]["rotation"] = plan if lost is None else F.lost_host_plan(plan, copies, lost)
    return _SCHED[key]


def cell(spec):
    import numpy as np
    import e29_fleet as F
    import e31_replay as ER
    import queue25a as QA
    T = ER._traces(spec["traces"])
    H, seed, rate, sched = spec["hosts"], spec["seed"], spec["rate"], spec["schedule"]
    mult = spec.get("mult", 1.0)
    smt = spec.get("smt", 1.31)
    pol, an = T["policy_ms"], T["analysis_ms_per_shard"]
    A = T["arms"][spec.get("arm", "UQ")]; rep = T["repair"][spec.get("rep", "Q")]
    arr = list(QA.at_rate(QA.master(seed), rate, len(pol)))
    times = [a for a, _ in arr]; ids = [i for _, i in arr]
    mult = mult * spec.get("g", 1.0)
    mf, mr = spec.get("mult_first", 1.0), spec.get("mult_rep", 1.0)   # 27A matched reference: per-component scaling
    ar = spec.get("arm_ratio", 1.0)    # 27C E57: a measured Rust ratio on the arm term only (policy, analysis unchanged)
    if spec.get("mf_arm_only"):        # 27B E47 conservative sensitivity: policy and analysis keep their trace time
        first = [mult * (mf * ar * A[i] + pol[i] + an) for i in ids]
    else:
        first = [mult * mf * (ar * A[i] + pol[i] + an) for i in ids]
    rms = [mult * mr * rep[i] for i in ids]
    rows = schedules(H, spec.get("lost"))[sched]
    rids = ER.repairs(seed, len(ids), N, spec.get("r", 40))
    done, busy = ER.waves(times, first, rms, rows, rids, smt, spec.get("outside_ms", 0.0))
    coord = np.array([T["coord_ms"][i] for i in ids]) / 1e3
    oneway = np.array([T["oneway_ms"][i] for i in ids]) / 1e3
    gpu = T["gpu_ms"] if spec.get("transfer", "full") == "full" else T["gpu_ms_none"]
    gf = spec.get("gpu_factor", 1.0)            # 26A: synchronized judge device service factor (host side fixed)
    parts = [[gf * x / 1e3 for x in gpu[i]] for i in ids]
    cache = spec.get("cache", 0.40)
    workers = spec.get("workers_fixed") or QA.workers_at(rate, cache)   # 27A: fixed purchased coordinator capacity when given
    billed = spec.get("billed", 12)
    active = spec.get("active", billed - 1)
    if not 1 <= active <= billed:
        raise ValueError("active judges out of range")
    final = F.e2e_join(done, coord, oneway, parts, workers, active)
    tt = np.array(times); cut = len(tt) // 10
    lat = (final - tt)[cut:] * 1e3; s = np.sort(lat)
    judge = np.sort((final - np.array(done))[cut:] * 1e3)
    fs = np.sort((np.array(done) - tt)[cut:] * 1e3)
    nr = lambda x, p: float(x[max(0, int(np.ceil(len(x) * p)) - 1)])
    third = len(lat) // 3
    m1, m2 = float(lat[third:2 * third].mean()), float(lat[2 * third:].mean())
    growing = m2 > 2 * max(m1, 1e-9) and m2 > 50
    L = len(rows)
    first_contacts = [len(set(rows[j % L])) for j in range(len(ids))]
    rep_contacts = [len({rows[j % L][x] for x in rids[j]}) for j in range(len(ids))]
    fc = sorted(first_contacts)
    util = max(b for b in busy) / 1800.0
    rho_c = float(rate * coord.mean() / workers); rho_g = float(rate * sum(sum(p) for p in parts) / len(parts) / active)
    p99, jp99 = nr(s, .99), nr(judge, .99)
    ok = bool(np.all(np.isfinite(final))) and util < 1 and rho_c < 1 and rho_g < 1 and not growing and jp99 < 250 and p99 <= 1000
    return {k: spec.get(k) for k in ("hosts", "seed", "rate", "schedule", "lost", "mult", "smt", "outside_ms", "billed", "scenario", "arm",
                                     "transfer", "cache", "gpu_factor", "r", "g", "label", "workers_fixed", "mult_first", "mult_rep", "mf_arm_only", "arm_ratio")} | {
        "parents": len(ids), "p50": nr(s, .5), "p95": nr(s, .95), "p99": p99, "first_p50": nr(fs, .5), "first_p95": nr(fs, .95),
        "first_p99": nr(fs, .99), "judge_p99": jp99, "max_host_util": util, "mean_busy_s": sum(busy) / len([b for b in busy if b > 0]),
        "rho_coord": rho_c, "rho_gpu": rho_g, "growing": growing, "passes": bool(ok),
        "first_contacts_mean": sum(first_contacts) / len(first_contacts), "first_contacts_p99": fc[max(0, -(-len(fc) * 99 // 100) - 1)],
        "repair_contacts_mean": sum(rep_contacts) / len(rep_contacts), "workers": workers, "period": L}


def plan_cells(traces, plan, primary_loss, sens_loss):
    import e31_replay as ER
    T = ER._traces(traces)
    mA = ER.A_W / T["joined_mean_1000"]["R"]
    base = {"traces": traces, "arm": "UQ", "rep": "Q", "hosts": 70, "rate": 120.0, "billed": 12, "cache": 0.40, "smt": 1.31, "scenario": "C"}
    cells = []
    S3 = ("C0", "spread", "packed")
    if plan == "primary":                     # 70 hosts, healthy and the primary loss, confirmation seeds, g = 1
        for lost in (None, primary_loss):
            for sd in CONFIRM:
                for sc in S3:
                    cells.append(base | {"seed": sd, "schedule": sc, "lost": lost})
    elif plan == "screen":                    # screening seeds; + the A-anchored Q reference and the sensitivity loss
        for sd in SCREEN:
            for sc in S3:
                cells.append(base | {"seed": sd, "schedule": sc})
                cells.append(base | {"seed": sd, "schedule": sc, "mult": mA, "scenario": "A"})
                cells.append(base | {"seed": sd, "schedule": sc, "lost": sens_loss})
    elif plan == "loads":                     # nominal 52 hosts at 90 misses/s (9 billed); stress 92 at 140 (15 billed)
        for H, rate, billed, extra in ((52, 90.0, 9, {}), (92, 140.0, 15, {"cache": 0.30, "smt": 1.15, "transfer": "none"})):
            for lost in (None, 0):
                for sd in CONFIRM:
                    for sc in S3 + (("rotation",) if N >= (H // 2) ** 2 else ()):
                        cells.append(base | {"hosts": H, "rate": rate, "billed": billed, "seed": sd, "schedule": sc, "lost": lost} | extra)
    elif plan == "sens":                      # paired 5 and 20 ms outside delay; SMT 1.0 on the nominal 70-host row
        for sd in CONFIRM:
            for sc in S3:
                for kw in ({"outside_ms": 5.0}, {"outside_ms": 20.0}, {"smt": 1.0}):
                    cells.append(base | {"seed": sd, "schedule": sc} | kw)
    return cells


def run(traces, out, plan, primary_loss="0", sens_loss="35"):
    from multiprocessing import Pool
    todo = plan_cells(traces, plan, int(primary_loss), int(sens_loss))
    with Pool(int(__import__("os").environ.get("E31_POOL", "4"))) as pool:
        res = pool.map(cell, todo, chunksize=1)
    Path(out).write_text(json.dumps({"plan": plan, "cells": res}, indent=1))
    for c in res:
        print(c["schedule"], c["lost"], c["seed"], c["scenario"], c.get("outside_ms"), round(c["p99"], 1), round(c["judge_p99"], 1),
              round(c["max_host_util"], 4), round(c["first_contacts_mean"], 3), round(c["repair_contacts_mean"], 3), c["passes"], flush=True)


if __name__ == "__main__":
    {"run": run}[sys.argv[1]](*sys.argv[2:])
