"""28J E76 (REGISTRY-28J.md): the coupled E73 replay with a first-wave release schedule.

Only the kernel's arrival array changes: parent j enters its first wave at its release u_j >= a_j. Every other input
(trace ids, CPU arms, keyed repairs, C0 turn by original ordinal, evidence, multipliers, seeds) is the E73 cell's, and
e73_replay.finish is called with the ORIGINAL offered times, so admission wait is part of every latency. Arm F passes
the offered binary64 times unchanged (byte-identical to E73). Simulated; the 6 GB/s device is an assumption.

  e76_replay.py cell BIN SPEC.json ARM            one cell (debug)
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402

NS = 10**9


def nr(x, p):
    return float(x[max(0, int(np.ceil(len(x) * p)) - 1)])


def index_with(binp, spec, scratch, release_s=None):
    """e73_replay.index_run with the kernel's arrival times replaced by release_s (None: offered times)."""
    T, times, ids, first, rms, rows = X.inputs(spec)
    n, H = len(times), spec["hosts"]
    dk = spec.get("disk") or {}
    f = dk.get("f", 0.0)
    if dk.get("corr"):
        u = X.corr_u(first, ids, T, spec, permute=73031 if dk["corr"] == "permuted" else None)
        f_mb = f * u * dk.get("f_scale", 1.0)
    else:
        f_mb = np.full(n, f * dk.get("f_scale", 1.0))
    mode = dk.get("mode", 1 if f > 0 else 0)
    ev, owner = X.evidence_maps(H, spec.get("lost"))
    r_mb = dk.get("r", X.R_MB if f > 0 else 0.0) * dk.get("r_scale", 1.0)
    z_mb = X.Z_MB if mode else 0.0
    if mode != 1:
        ev = [0.0] * H
    rids = X.repairs_np(spec["seed"], n)
    at = times if release_s is None else release_s
    if len(at) != n:
        raise ValueError("release length")
    tag = f"{os.getpid()}-{time.time_ns()}"
    tmp = os.environ.get("E76_TMP") or scratch
    pin, pout = Path(tmp) / f"e76-{tag}.in", Path(tmp) / f"e76-{tag}.out"
    X.write_in(pin, at, first, rms, f_mb, rows, rids, ev, owner, mode, 160 if mode == 2 else 0, X.ev_key(spec["seed"]),
               spec.get("smt", 1.31), dk.get("bw", 6000.0) if f > 0 else float("inf"), r_mb, z_mb, spec.get("outside_ms", 0.0) / 1000.0)
    t0 = time.time()
    try:
        r = X.run_kernel(binp, str(pin), str(pout))
    finally:
        pin.unlink(missing_ok=True)
        pout.unlink(missing_ok=True)
    r["kernel_s"] = time.time() - t0
    r["f_mb_sum"] = float(np.sum(f_mb))
    return T, times, ids, r


def join_parts(spec, T, ids, done, active):
    """e29_fleet.e2e_join split open: (final, gpu_ready) exactly as e73_replay.finish computes final."""
    import e20_queue as Q
    import e26_queue as E
    import queue25a as QA
    coord = np.array([T["coord_ms"][i] for i in ids]) / 1e3
    oneway = np.array([T["oneway_ms"][i] for i in ids]) / 1e3
    gpu = T["gpu_ms"] if spec.get("transfer", "full") == "full" else T["gpu_ms_none"]
    gf = spec.get("gpu_factor", 1.0)
    parts = [[gf * x / 1e3 for x in gpu[i]] for i in ids]
    workers = spec.get("workers_fixed") or QA.workers_at(spec["rate"], spec.get("cache", 0.40))
    first = list(done)
    order = sorted(range(len(first)), key=lambda j: (first[j], j))
    cs, cd = Q.dispatch_fifo(np.array([first[j] for j in order]), coord[order], workers)
    ready = np.empty(len(first))
    ready[order] = cd + oneway[order]
    fin = np.array(E.fifo_parents(list(ready), parts, active))
    return fin + oneway, ready


def growth(x_ms):
    third = len(x_ms) // 3
    m1, m2 = float(x_ms[third:2 * third].mean()), float(x_ms[2 * third:].mean())
    return m2 > 2 * max(m1, 1e-9) and m2 > 50, m1, m2


def burst(t, w):
    """Largest number of events inside any window of length w (sorted copy of t)."""
    s = np.sort(np.asarray(t))
    j = np.searchsorted(s, s + w, side="left")
    return int((j - np.arange(len(s))).max()) if len(s) else 0


def hist20(x):
    x = np.asarray(x)
    hi = float(x.max()) if len(x) else 1.0
    c, e = np.histogram(x, bins=20, range=(0.0, hi if hi > 0 else 1.0))
    return {"edges_ms": [round(float(v), 4) for v in e], "counts": [int(v) for v in c]}


def diag(times, release, r, final, ready):
    """Parent-level stage decomposition on scored parents (first 10% by original order are warm-up)."""
    a = np.asarray(times)
    u = a if release is None else np.asarray(release)
    b, c, d = r["first_end"], r["rep_end"], r["done"]
    e = final
    cut = len(a) // 10
    sl = slice(cut, None)
    terms = {"admit": (u - a)[sl], "first": (b - u)[sl], "repair": (c - b)[sl], "evidence": (d - c)[sl], "post_index": (e - d)[sl]}
    tot = (e - a)[sl]
    resid = float(np.abs(sum(terms.values()) - tot).max())
    k = max(1, math.ceil(.01 * len(tot)))
    idx = np.lexsort((np.arange(len(tot)), -tot))[:k]
    out = {"scored": int(len(tot)), "tail_n": int(k), "identity_max_abs_s": resid,
           "tail_mean_ms": {n: float(v[idx].mean() * 1e3) for n, v in terms.items()} | {"sum": float(tot[idx].mean() * 1e3)},
           "quantiles_ms": {n: {p: nr(np.sort(v) * 1e3, q) for p, q in (("p50", .5), ("p95", .95), ("p99", .99), ("max", 1.0))}
                            for n, v in list(terms.items()) + [("total", tot)]},
           "late_1s": {n: int(((x - a)[sl] > 1.0).sum()) for n, x in (("admit", u), ("first", b), ("repair", c), ("evidence", d), ("final", e))},
           "bursts": {n: {"max_10ms": burst(x[sl], .010), "max_50ms": burst(x[sl], .050)} for n, x in
                      (("arrival", a), ("dispatch", u), ("index_done", d), ("gpu_submit", ready))},
           "tail_hist": hist20(tot[idx] * 1e3), "tail_idx_sha": None}
    out["_tail_idx"] = idx + cut
    return out


def metrics(spec, T, times, ids, r, release, active, gate_ns=None, with_diag=False):
    """E73 finish (authoritative gates) + admission metrics + the registered E76 pass rule."""
    m = X.finish(spec, T, times, ids, r["done"], r["cpu_busy"], r["io_busy"] if (spec.get("disk") or {}).get("f", 0) > 0 else None, active, keep_lat=True)
    lat = m.pop("_lat")
    a = np.asarray(times)
    cut = len(a) // 10
    if release is None:
        w = np.zeros(len(a))
        first_grant, last_grant = float(a[0]), float(a[-1])
    else:
        w = np.asarray(release) - a
        first_grant, last_grant = float(release[0]), float(release[-1])
    ws = np.sort(w[cut:] * 1e3)
    g_grow, g1, g2 = growth(w[cut:] * 1e3)
    if release is None:
        backlog = 1
    else:
        rel = np.asarray(release)
        arrived = np.searchsorted(a, rel, side="right")
        backlog = int((arrived - np.arange(len(a))).max())
    gate_util = None if gate_ns is None else spec["rate"] * gate_ns / NS
    out = m | {"admit_p50_ms": nr(ws, .5), "admit_p99_ms": nr(ws, .99), "admit_max_ms": float(ws[-1]), "admit_growing": bool(g_grow),
               "admit_m1": g1, "admit_m2": g2, "gate_backlog_max": backlog, "gate_util": gate_util, "first_grant_s": first_grant,
               "last_grant_s": last_grant, "p95": nr(np.sort(lat), .95), "p999": nr(np.sort(lat), .999), "max_ms": float(lat.max()),
               "mean_ms": float(lat.mean())}
    out["passes_e76"] = bool(m["passes"] and not g_grow and (gate_util is None or gate_util < 1))
    if with_diag:
        final, ready = join_parts(spec, T, ids, r["done"], active)
        out["diag"] = diag(times, release, r, final, ready)
        out["_lat"] = lat
    return out


def work(r, spec):
    bw = (spec.get("disk") or {}).get("bw", 6000.0)
    io = np.asarray(r["io_busy"], dtype=float)
    return {"disk_MB_executed": float(io.sum() * bw), "cpu_busy_s": float(np.sum(r["cpu_busy"])), "io_busy": [float(x) for x in io],
            "cpu_busy": [float(x) for x in r["cpu_busy"]], "f_mb_sum": r["f_mb_sum"]}


# ----------------------------------------------------------------------------- native kernel (scripts/e76_kernel.rs)
def native(bin76, spec, scratch, release_s, actives):
    """Same inputs as index_with plus the join section; returns kernel arrays, finals per active and instrumentation."""
    import struct
    T, times, ids, first, rms, rows = X.inputs(spec)
    n, H = len(times), spec["hosts"]
    dk = spec.get("disk") or {}
    f = dk.get("f", 0.0)
    f_mb = np.full(n, f * dk.get("f_scale", 1.0))
    mode = dk.get("mode", 1 if f > 0 else 0)
    ev, owner = X.evidence_maps(H, spec.get("lost"))
    r_mb = dk.get("r", X.R_MB if f > 0 else 0.0) * dk.get("r_scale", 1.0)
    z_mb = X.Z_MB if mode else 0.0
    if mode != 1:
        ev = [0.0] * H
    rids = X.repairs_np(spec["seed"], n)
    at = times if release_s is None else release_s
    tag = f"{os.getpid()}-{time.time_ns()}"
    tmp = os.environ.get("E76_TMP") or scratch
    pin, pout = Path(tmp) / f"n76-{tag}.in", Path(tmp) / f"n76-{tag}.out"
    X.write_in(pin, at, first, rms, f_mb, rows, rids, ev, owner, mode, 160 if mode == 2 else 0, X.ev_key(spec["seed"]),
               spec.get("smt", 1.31), dk.get("bw", 6000.0) if f > 0 else float("inf"), r_mb, z_mb, spec.get("outside_ms", 0.0) / 1000.0)
    body = pin.read_bytes()
    coord = np.array([T["coord_ms"][i] for i in ids]) / 1e3
    oneway = np.array([T["oneway_ms"][i] for i in ids]) / 1e3
    gpu = T["gpu_ms"] if spec.get("transfer", "full") == "full" else T["gpu_ms_none"]
    gf = spec.get("gpu_factor", 1.0)
    parts = [[gf * x / 1e3 for x in gpu[i]] for i in ids]
    offs = np.cumsum([0] + [len(p) for p in parts]).astype("<u4")
    import queue25a as QA
    workers = spec.get("workers_fixed") or QA.workers_at(spec["rate"], spec.get("cache", 0.40))
    join = b"".join([coord.astype("<f8").tobytes(), oneway.astype("<f8").tobytes(), offs.tobytes(),
                     np.array([x for p in parts for x in p], dtype="<f8").tobytes(), struct.pack("<II", workers, len(actives)),
                     np.asarray(actives, dtype="<u4").tobytes()])
    pin.write_bytes(b"E76K" + body[4:] + join)
    t0 = time.time()
    try:
        import subprocess
        meta = json.loads(subprocess.run([bin76, str(pin), str(pout)], check=True, capture_output=True, text=True).stdout)
        raw = np.fromfile(pout, "<f8")
    finally:
        pin.unlink(missing_ok=True)
        pout.unlink(missing_ok=True)
    k = len(actives)
    out = {"meta": meta, "kernel_s": time.time() - t0, "done": raw[:n], "first_end": raw[n:2 * n], "rep_end": raw[2 * n:3 * n], "ready": raw[3 * n:4 * n],
           "final": {a: raw[(4 + i) * n:(5 + i) * n] for i, a in enumerate(actives)}}
    ins = raw[(4 + k) * n:].reshape(n, 10)
    out["crit"] = ins[:, [0, 3]]
    out["over"] = ins[:, [1, 4]]
    out["cwait"] = ins[:, [2, 5]]
    out["dwait"] = ins[:, [6, 8]]
    out["dserv"] = ins[:, [7, 9]]
    return T, times, ids, out


def overtaken_tail(times, final, over):
    a = np.asarray(times)
    cut = len(a) // 10
    tot = (final - a)[cut:]
    k = max(1, math.ceil(.01 * len(tot)))
    idx = np.lexsort((np.arange(len(tot)), -tot))[:k] + cut
    o = over[idx]
    return {"tail_n": int(k), "fraction_any": float((o.max(axis=1) > 0).mean()), "repair": float((o[:, 0] > 0).mean()), "evidence": float((o[:, 1] > 0).mean()),
            "all_scored_any": float((over[cut:].max(axis=1) > 0).mean())}


# ----------------------------------------------------------------------------- paced arms
SC = {"A1": "historical_jobs12", "D128": "calibrated_d128", "D32": "treatment_d32"}
ROWS = {"M0": (50, 46, 8, "A1"), "M1": (50, 46, 8, "D32"), "M2": (50, 46, 8, "D128"), "M3": (60, 48, 10, "D32"), "M4": (75, 48, 10, "D32")}


def plan_for(H, scn):
    p = json.loads((ROOT / "runs/phase28j/e75-plans.json").read_text())[f"{H} {scn}"]
    return p["pair_ns"], p["adjacent_ns"]


def spacing(arm, G, d):
    import e75_gate as EG
    return {"F": None, "O": EG.ISSUER_NS, "S": -(-G // 2), "K": max(-(-G // 2), d), "T": max(-(-G // 2), d)}[arm]


def grants(gate_bin, times, arm, G, d, scratch, svc=None, hop=None, rust=True):
    """Integer grants (ns) for one stream: Python reference, and the Rust core bitwise when rust=True."""
    import e75_gate as EG
    svc = EG.ISSUER_NS if svc is None else svc
    hop = EG.HOP_NS if hop is None else hop
    a = [EG.to_ns(t) for t in times]
    elig = EG.issuer(a, svc, hop)
    u = EG.release(arm, G, d, elig)
    same = None
    if rust:
        import subprocess
        tag = f"{os.getpid()}-{time.time_ns()}"
        tmp = os.environ.get("E76_TMP") or scratch
        pi, po = Path(tmp) / f"g-{tag}.in", Path(tmp) / f"g-{tag}.out"
        pi.write_bytes(np.asarray(a, dtype="<u8").tobytes())
        subprocess.run([gate_bin, "stream", arm, str(G), str(d), str(svc), str(hop), str(pi), str(po)], check=True)
        ur = np.fromfile(po, dtype="<u8")
        pi.unlink(); po.unlink()
        same = bool(len(ur) == len(u) and np.array_equal(ur, np.asarray(u, dtype=np.uint64)))
    rel = [x / NS for x in u]
    if any(r < t for r, t in zip(rel, times)) or any(rel[j] < rel[j - 1] for j in range(1, len(rel))):
        raise ValueError("release before arrival or out of order")
    return rel, same


def arm_cell(binp, gate_bin, spec, arm, G, d, scratch, active, with_diag=True, svc=None, hop=None):
    rel, same = (None, None) if arm == "F" else grants(gate_bin, X.inputs(spec)[1], arm, G, d, scratch, svc, hop)
    T, times, ids, r = index_with(binp, spec, scratch, rel)
    m = metrics(spec, T, times, ids, r, rel, active, spacing(arm, G, d), with_diag)
    m.pop("_lat", None)
    if "diag" in m:
        m["diag"] = {k: v for k, v in m["diag"].items() if not k.startswith("_")}
    return m | {"arm": arm, "rust_bitwise": same, "work": work(r, spec), "kernel_s": r["kernel_s"]}


def _panel_unit(args):
    binp, gate_bin, spec, arms, G, d, scratch, active = args
    return [{"row": spec["row"], "seed": spec["seed"]} | arm_cell(binp, gate_bin, spec, a, G, d, scratch, active) for a in arms]


def row_spec(tr, name, seed, tick=1, view="historical", lost="worst"):
    q, H, G, scn = ROWS[name] if name in ROWS else name
    wl = X.worst_loss(q, H, SC[scn]) if lost == "worst" else lost
    b = X.base_spec(tr, q, H, G, view, SC[scn]) | {"seed": seed, "rate": round(2 * q * .6 + tick, 4), "scenario": SC[scn], "row": name if name in ROWS else f"{q}/{H}+{G} {scn}"}
    if wl is not None:
        b["lost"] = wl
    return b, (q, H, G, scn)


def paired(cells, arm, base, key="p99"):
    by = {c["seed"]: c for c in cells if c["arm"] == arm}
    bb = {c["seed"]: c for c in cells if c["arm"] == base}
    seeds = sorted(set(by) & set(bb))
    rat = [by[s][key] / bb[s][key] for s in seeds]
    return {"seeds": seeds, "ratios": rat, "median": float(np.median(rat)) if rat else None, "wins": sum(by[s][key] < bb[s][key] for s in seeds),
            "p50_increase_ms": [by[s]["p50"] - bb[s]["p50"] for s in seeds]}


def work_equal(cells):
    F = {c["seed"]: c["work"] for c in cells if c["arm"] == "F"}
    bad = 0
    for c in cells:
        w, f = c["work"], F[c["seed"]]
        for k in ("io_busy", "cpu_busy"):
            bad += any(abs(x - y) > 1e-8 * max(1.0, abs(y)) for x, y in zip(w[k], f[k]))
        bad += abs(w["disk_MB_executed"] - f["disk_MB_executed"]) > 1e-8 * f["disk_MB_executed"]
    return bad


def panel(binp, gate_bin, out):
    from multiprocessing import Pool
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    jobs = []
    for name, (q, H, G, scn) in ROWS.items():
        Gp, d = plan_for(H, scn)
        arms = ("F", "O", "S", "K", "T") if name in ("M0", "M1") else ("F", "S", "K", "T")
        import e75_gate as EG
        arms = tuple(a for a in arms if EG.stable(a, 2 * q * .6 + 1, Gp, d))
        for sd in X.SEEDS:
            b, _ = row_spec(tr, name, sd)
            jobs.append((binp, gate_bin, b, arms, Gp, d, scratch, G - 1))
    t0 = time.time()
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        cells = [c for r in pool.map(_panel_unit, jobs, chunksize=1) for c in r]
    res = {"rows": {k: list(v) for k, v in ROWS.items()}, "cells": cells, "elapsed_s": time.time() - t0, "summary": {}}
    for name in ROWS:
        v = [c for c in cells if c["row"] == name]
        arms = sorted({c["arm"] for c in v}, key="FOSKT".index)
        s = {"arms": arms, "work_mismatches": work_equal(v), "rust_bitwise_all": all(c["rust_bitwise"] in (None, True) for c in v)}
        for a in arms:
            va = sorted([c for c in v if c["arm"] == a], key=lambda c: c["seed"])
            s[a] = {"p99_s": [c["p99"] / 1e3 for c in va], "judge_s": [c["judge_p99"] / 1e3 for c in va], "p50_ms": [c["p50"] for c in va],
                    "median_p99_s": float(np.median([c["p99"] for c in va])) / 1e3, "median_judge_s": float(np.median([c["judge_p99"] for c in va])) / 1e3,
                    "admit_p99_ms": [c["admit_p99_ms"] for c in va], "backlog_max": max(c["gate_backlog_max"] for c in va), "passes_e76": sum(c["passes_e76"] for c in va),
                    "tail_gates_all": all(c["p99"] <= 1000 and c["judge_p99"] < 250 for c in va),
                    "tail_mean_ms": {k: float(np.median([c["diag"]["tail_mean_ms"][k] for c in va])) for k in va[0]["diag"]["tail_mean_ms"]},
                    "bursts_index_10ms": [c["diag"]["bursts"]["index_done"]["max_10ms"] for c in va],
                    "bursts_gpu_10ms": [c["diag"]["bursts"]["gpu_submit"]["max_10ms"] for c in va]}
            if a != "F":
                s[a]["vs_F"] = paired(v, a, "F")
                s[a]["judge_vs_F"] = paired(v, a, "F", "judge_p99")
        for x, y in (("T", "S"), ("T", "K")):
            if x in arms and y in arms:
                s[f"{x}_vs_{y}"] = paired(v, x, y)
                s[f"{x}_vs_{y}_judge"] = paired(v, x, y, "judge_p99")
        res["summary"][name] = s
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    for name, s in res["summary"].items():
        print(name, {a: (round(s[a]["median_p99_s"], 3), round(s[a]["median_judge_s"], 3), s[a]["passes_e76"], round(s[a]["vs_F"]["median"], 3) if "vs_F" in s[a] else None)
                     for a in s["arms"]}, "work", s["work_mismatches"], "rust", s["rust_bitwise_all"], flush=True)


# ----------------------------------------------------------------------------- native parity (J11) and J06
def _syn_native(bin73, bin76, c, rng, scratch):
    """One synthetic E73 case through both kernels; join checked against e29_fleet.e2e_join."""
    import struct
    import e29_fleet as F
    n = len(c["at"])
    tag = f"{os.getpid()}-{time.time_ns()}"
    p73, o73 = Path(scratch) / f"s73-{tag}.in", Path(scratch) / f"s73-{tag}.out"
    rr = len(c["rids"][0]) if c["rids"] and c["rids"][0] else 0
    X.write_in(p73, c["at"], c["first_ms"], c["rep_ms"], c["f_mb"], c["plan"], c["rids"] if rr else [], c["ev_mb"], c["ev_owner"], c["mode"], c["ne"],
               c["key"], c["smt"], c["bw"], c["r_mb"], c["z_mb"], c["dt"])
    k73 = X.run_kernel(bin73, str(p73), str(o73))
    coord = [rng.choice((0.0, .001, .01, .05)) for _ in range(n)]
    oneway = [rng.choice((0.0, .0005, .002)) for _ in range(n)]
    parts = [[rng.choice((.01, .02, .1)) for _ in range(rng.choice((1, 1, 2)))] for _ in range(n)]
    workers, actives = rng.randrange(1, 4), sorted({rng.randrange(1, 4), rng.randrange(1, 4)})
    offs = np.cumsum([0] + [len(p) for p in parts]).astype("<u4")
    join = b"".join([np.asarray(coord, "<f8").tobytes(), np.asarray(oneway, "<f8").tobytes(), offs.tobytes(),
                     np.array([x for p in parts for x in p], "<f8").tobytes(), struct.pack("<II", workers, len(actives)), np.asarray(actives, "<u4").tobytes()])
    p76, o76 = Path(scratch) / f"s76-{tag}.in", Path(scratch) / f"s76-{tag}.out"
    p76.write_bytes(b"E76K" + p73.read_bytes()[4:] + join)
    import subprocess
    meta = json.loads(subprocess.run([bin76, str(p76), str(o76)], check=True, capture_output=True, text=True).stdout)
    raw = np.fromfile(o76, "<f8")
    for q in (p73, o73, p76, o76):
        q.unlink(missing_ok=True)
    bit = all(np.array_equal(raw[i * n:(i + 1) * n], k73[nm]) for i, nm in enumerate(("done", "first_end", "rep_end")))
    busy = meta["cpu_busy"] == [float(f"{x:.17e}") for x in k73["cpu_busy"]] or np.allclose(meta["cpu_busy"], k73["cpu_busy"], rtol=0, atol=1e-12)
    err = 0.0
    for i, a in enumerate(actives):
        ref = F.e2e_join(list(k73["done"]), coord, oneway, parts, workers, a)
        err = max(err, float(np.abs(raw[(4 + i) * n:(5 + i) * n] - ref).max()))
    return bit, busy, err


def parity(bin73, bin76, gate, out):
    from random import Random
    scratch = os.environ["E73_SCRATCH"]
    rng = Random(76021)
    kinds = ["random", "burst", "banks", "lost", "saturated", "empty"]
    syn = {"cases": 0, "bitwise_fail": 0, "busy_fail": 0, "join_max_abs_s": 0.0}
    for c in range(300):
        cs = X.synth_case(rng, kinds[c % len(kinds)])
        b, bz, e = _syn_native(bin73, bin76, cs, rng, scratch)
        syn["cases"] += 1
        syn["bitwise_fail"] += not b
        syn["busy_fail"] += not bz
        syn["join_max_abs_s"] = max(syn["join_max_abs_s"], e)
    tr = X.traces_path(scratch)
    real = []
    plan = [("M0", "F", "historical", 1), ("M0", "S", "historical", 1), ("M0", "T", "matched", 0), ("M0", "K", "historical", -1),
            ("M1", "F", "matched", 1), ("M1", "S", "historical", 0), ("M1", "T", "historical", 1), ("M1", "K", "matched", -1),
            ("M4", "F", "historical", 1), ("M4", "S", "matched", 1), ("M4", "T", "historical", 0), ("M4", "K", "historical", 1)]
    for name, arm, view, tick in plan:
        for sd, lost in ((49101, "worst"), (49104, None)):
            b, (q, H, G, scn) = row_spec(tr, name, sd, tick, view, lost)
            Gp, d = plan_for(H, scn)
            rel = None if arm == "F" else grants(gate, X.inputs(b)[1], arm, Gp, d, scratch)[0]
            T, times, ids, r = index_with(bin73, b, scratch, rel)
            T2, t2, i2, nv = native(bin76, b, scratch, rel, (G, G - 1))
            row = {"row": name, "arm": arm, "view": view, "tick": tick, "seed": sd, "lost": b.get("lost")}
            row["bitwise_done"] = bool(np.array_equal(nv["done"], r["done"]) and np.array_equal(nv["first_end"], r["first_end"]) and np.array_equal(nv["rep_end"], r["rep_end"]))
            errs = []
            for a in (G, G - 1):
                fin, ready = join_parts(b, T, ids, r["done"], a)
                m = X.finish(b, T, times, ids, r["done"], r["cpu_busy"], r["io_busy"], a)
                lat = np.sort((nv["final"][a] - np.asarray(times))[len(times) // 10:] * 1e3)
                errs += [float(np.abs(nv["final"][a] - fin).max()), float(np.abs(nv["ready"] - ready).max()), abs(nr(lat, .99) - m["p99"]) / 1e3]
            row["max_abs_s"] = max(errs)
            row["busy_equal"] = bool(np.allclose(nv["meta"]["io_busy"], r["io_busy"], rtol=1e-12, atol=0) and np.allclose(nv["meta"]["cpu_busy"], r["cpu_busy"], rtol=1e-12, atol=0))
            n = len(times)
            row["counts"] = {"first": nv["meta"]["first_contacts"], "first_expected": n * 953, "repairs": nv["meta"]["repair_contacts"], "repairs_expected": n * 40,
                             "evidence": nv["meta"]["evidence_stages"], "parents": n}
            row["counts_ok"] = row["counts"]["first"] == n * 953 and row["counts"]["repairs"] == n * 40 and row["counts"]["evidence"] == n
            row["native_s"], row["python_kernel_s"] = nv["kernel_s"], r["kernel_s"]
            real.append(row)
            print(name, arm, view, tick, sd, row["bitwise_done"], row["max_abs_s"], row["busy_equal"], row["counts_ok"], flush=True)
    res = {"synthetic": syn, "real": real, "real_cells": len(real) * 2, "max_abs_s": max([r["max_abs_s"] for r in real] + [syn["join_max_abs_s"]]),
           "bitwise_all": syn["bitwise_fail"] == 0 and all(r["bitwise_done"] for r in real), "counts_all": all(r["counts_ok"] for r in real),
           "busy_all": syn["busy_fail"] == 0 and all(r["busy_equal"] for r in real)}
    res["pass"] = res["bitwise_all"] and res["counts_all"] and res["busy_all"] and res["max_abs_s"] <= 1e-8
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: v for k, v in res.items() if k != "real"}))


def overtaken_m0(bin76, gate, out):
    """J06: F on M0 (the panel cells), the top-1% fraction whose repair or evidence found a later unfinished first wave."""
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    rows = {}
    for name in ("M0", "M1", "M4"):
        per = []
        for sd in X.SEEDS:
            b, (q, H, G, scn) = row_spec(tr, name, sd)
            Gp, d = plan_for(H, scn)
            for arm in ("F", "S"):
                rel = None if arm == "F" else grants(gate, X.inputs(b)[1], arm, Gp, d, scratch)[0]
                T, times, ids, nv = native(bin76, b, scratch, rel, (G - 1,))
                o = overtaken_tail(times, nv["final"][G - 1], nv["over"])
                cut = len(times) // 10
                tot = (nv["final"][G - 1] - np.asarray(times))[cut:]
                k = o["tail_n"]
                idx = np.lexsort((np.arange(len(tot)), -tot))[:k] + cut
                o |= {"arm": arm, "seed": sd, "tail_disk_wait_ms": {"repair": float(nv["dwait"][idx, 0].mean() * 1e3), "evidence": float(nv["dwait"][idx, 1].mean() * 1e3)},
                      "tail_disk_service_ms": {"repair": float(nv["dserv"][idx, 0].mean() * 1e3), "evidence": float(nv["dserv"][idx, 1].mean() * 1e3)},
                      "tail_cpu_wait_ms_repair": float(nv["cwait"][idx, 0].mean() * 1e3)}
                per.append(o)
        rows[name] = {"per_seed": per, "F_median_fraction": float(np.median([x["fraction_any"] for x in per if x["arm"] == "F"])),
                      "S_median_fraction": float(np.median([x["fraction_any"] for x in per if x["arm"] == "S"]))}
        print(name, rows[name]["F_median_fraction"], rows[name]["S_median_fraction"], flush=True)
    Path(out).write_text(json.dumps(rows, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    if sys.argv[1] == "parity":
        parity(*sys.argv[2:6])
    elif sys.argv[1] == "overtaken":
        overtaken_m0(*sys.argv[2:5])
    elif sys.argv[1] == "panel":
        panel(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit(__doc__)
