"""E60, frozen C0 band. The full driver is e57_screen.py OUT --band --e58 DIR.

Small native numerical engine, with full Python cross-checks. No compilation or
trace replay needed for the offline aggregate verifier.
"""
import gzip
import hashlib
import json
import math
import struct
import subprocess
from pathlib import Path

from e58_account import collect, dump, require

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("p99", "judge_p99", "max_host_util", "rho_coord", "rho_gpu")
VIEWS = ("historical", "matched")
STATES = ("healthy", "lost0", "lost10", "lost23")
ACTIVE = {"down": 7, "all": 8}
SEEDS = range(49201, 49206)


def passes(r):
    return (all(math.isfinite(r[k]) and r[k] >= 0 for k in FIELDS)
            and max(r["max_host_util"], r["rho_coord"], r["rho_gpu"]) < 1
            and not r["growing"] and r["judge_p99"] < 250 and r["p99"] <= 1000)


def aggregate(rows):
    """Reject missing or repeated cells, even if the total count is correct."""
    panels = {}
    for r in rows:
        q, view, mode, state = r["q"], r["view"], r["mode"], r["state"]
        require(q in (50, 58) and view in VIEWS and mode in ACTIVE and state in STATES, "unknown state")
        require(r["seed"] in SEEDS and r["tick"] in range(-20, 21) and r["active"] == ACTIVE[mode], "band key")
        require(r["rate"] == round(1.2*q + r["tick"]/20, 4) and r["parents"] > 0, "rate or parents")
        require(r["passes"] is passes(r), "decision disagrees")
        panel = panels.setdefault((str(q), view, mode, state), {})
        k = r["tick"], r["seed"]
        require(k not in panel, "duplicate seed/tick")
        panel[k] = r
    require(len(panels) == 32, "incomplete state grid")
    ret = {}
    for (q, view, mode, state), panel in panels.items():
        require(len(panel) == 205, "incomplete band")
        p = list(panel.values())
        ret.setdefault(q, {}).setdefault(view, {}).setdefault(mode, {})[state] = {
            "passed": sum(x["passes"] for x in p), "cells": len(p),
            "mean_p99_ms": sum(x["p99"] for x in p)/len(p),
            "max_p99_ms": max(x["p99"] for x in p), "max_judge_ms": max(x["judge_p99"] for x in p),
            "max_host_util": max(x["max_host_util"] for x in p), "max_gpu_util": max(x["rho_gpu"] for x in p),
            "max_coord_util": max(x["rho_coord"] for x in p), "growing": sum(x["growing"] for x in p)}
    return ret


def generate(out, ratio):
    import e57_screen as S
    trace = gzip.decompress((ROOT / "runs/phase25b/replay/traces.json.gz").read_bytes())
    tr = out / "traces.json"
    tr.write_bytes(trace)
    cases = []
    for q in (50, 58):
        for view in VIEWS:
            for c in S.band_cells(ratio, [view], str(tr), q=q, bl=8):
                if c["schedule"] == "C0":
                    state = "healthy" if "lost" not in c else f'lost{c["lost"]}'
                    cases.append(c | {"q": q, "view": view, "state": state, "tick": round(20*(c["rate"]-1.2*q))})
    require(len(cases) == 3280, "E57 config")
    data = json.dumps([{k: v for k, v in c.items() if k != "traces"} for c in cases], sort_keys=True)
    cfg = {"config_sha256": hashlib.sha256(data.encode()).hexdigest(), "traces_sha256": hashlib.sha256(trace).hexdigest(),
           "process_ratio": ratio, "active": ACTIVE, "rows": len(cases)*2, "views": VIEWS,
           "cpu_repair": "E57 fixed Q3, 40", "engine": "C0, E31 waves and E29 join"}
    dump(out / "config.json", cfg)
    return cases


def streams(seed, path, ratio):
    """At every rate and host loss use the exact E49 prefix of the common random stream."""
    import numpy as np
    import e31_replay as ER
    import e34_replay as E
    import queue25a as QA
    t = ER._traces(path)
    p = t["policy_ms"]
    times, indices = zip(*((x, int(u*len(p))) for x, u in QA.master(seed) if x < 70.6*1800))
    inds = np.asarray(indices)
    gpu = t["gpu_ms"]
    require(all(len(g) == 1 and g[0] > 0 for g in gpu), "requires a single 160-pair task")
    data = [np.asarray(v, dtype="<f8")[inds] for v in (
        [ratio*x + y + t["analysis_ms_per_shard"] for x, y in zip(t["arms"]["U"], p)], t["repair"]["Q3"],
        [v/1e3 for v in t["coord_ms"]], [v/1e3 for v in t["oneway_ms"]], [g[0]/1e3 for g in gpu])]
    ids = np.asarray(ER.repairs(seed, len(times), 953, 40), dtype=np.int32)
    placement = {}
    for lost in (None, 0, 10, 23):
        plan = np.asarray(E.schedules(46, lost)["C0"], dtype=np.uint8)
        require(plan.shape == (2, 953) and plan.max() < 46, "E60 layout")
        counts = np.array([np.bincount(row, minlength=46) for row in plan])
        require(counts.max() <= 255, "overflow")
        owners = plan[np.arange(len(times))[:, None] % 2, ids]
        placement[lost] = counts.astype(np.uint8).tobytes(), owners
    return np.asarray(times), data, placement


def compute(proc, c, stream):
    import numpy as np
    times, (full, rep, co, hop, gpu), pl = stream
    rate = c["rate"]
    n = int(np.searchsorted(times, rate * 1800))
    at = times[:n] / rate
    workers = c["workers_fixed"]
    require(c["arm"] == "U" and c["rep"] == "Q3" and c["transfer"] == "full" and
            c.get("r", 40) == 40 and not any(c.get(k) for k in ("outside_ms", "mf_arm_only")), "unsupported cell")
    counts, owners = pl[c.get("lost")]
    proc.stdin.write(struct.pack("<3d", n, workers, c["smt"]))
    proc.stdin.write(counts)
    proc.stdin.write(owners[:n].tobytes())
    for x in (at, full[:n]*c.get("mult_first", 1.), rep[:n]*c.get("mult_rep", 1.), co[:n], hop[:n], gpu[:n]):
        proc.stdin.write(x.astype("<f8", copy=False).tobytes())
    proc.stdin.flush()
    raw = np.frombuffer(proc.stdout.read(8*(46 + 3*n)), dtype="<f8")
    require(len(raw) == 46 + 3*n and np.isfinite(raw).all(), "kernel output")
    util = float(raw[:46].max()/1800.)
    first, down, all_up = raw[46:].reshape(3, n)
    cut = n//10
    def p99(x):
        idx = math.ceil(.99*len(x))-1
        return float(np.partition(x, idx)[idx])
    rows = []
    for mode, last in (("down", down), ("all", all_up)):
        active = ACTIVE[mode]
        lat = (last-at)[cut:]*1e3
        z = len(lat)//3
        m1, m2 = float(lat[z:2*z].mean()), float(lat[2*z:].mean())
        r = {k: c[k] for k in ("q", "view", "state", "tick", "rate", "seed")}
        r.update(mode=mode, active=active, parents=n, max_host_util=util, growing=(m2 > 2*max(m1,1e-9) and m2>50),
                 p99=p99(lat), judge_p99=p99((last-first)[cut:]*1e3),
                 rho_coord=float(rate * co[:n].mean()/workers), rho_gpu=rate*float(np.cumsum(gpu[:n])[-1])/n/active)
        r["passes"] = passes(r)
        rows.append(r)
    return rows


def compare(c, r):
    import e34_replay
    old = e34_replay.cell(c | {"active": r["active"]})
    err = {k: abs(old[k]-r[k]) for k in FIELDS}
    require(max(err.values()) < 1e-8 and all(old[k] == r[k] for k in ("growing","passes","parents")),
            f"E34 oracle discrepancy {err}")
    return {k: r[k] for k in ("q", "view", "state", "mode", "tick", "seed")} | {"error":err}


def kernel(out):
    src = ROOT / "scripts/e60_kernel.rs"
    binary = out / "e60-kernel"
    subprocess.run(["rustc", "--edition=2021", "-O", "-Ccodegen-units=1", str(src), "-o", str(binary)], check=True)
    return subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def finish(proc):
    if proc.poll() is None:
        proc.stdin.write(bytes(24))
        proc.stdin.close()
    require(proc.wait(timeout=30) == 0, "kernel exit")

def run(out, e58):
    """Each first/repair wave replay is shared between the two judge availability cases."""
    out.mkdir(parents=True, exist_ok=True)
    report = collect(e58)
    require(report["correctness"]["pass"] and not report["invalid"], "no valid measured inputs")
    ratio = report["measure"]["process"]
    cases = generate(out, ratio)
    proc = kernel(out)
    records, checks = [], []
    try:
        for seed in SEEDS:
            stream = streams(seed, cases[0]["traces"], ratio)
            part = []
            for c in cases:
                if c["seed"] != seed:
                    continue
                rows = compute(proc, c, stream)
                # One full-length reference cell in every state, both active counts represented.
                if seed == 49201 and c["tick"] == 0:
                    check_idx = (STATES.index(c["state"]) + VIEWS.index(c["view"])) % 2
                    checks.append(compare(c, rows[check_idx]))
                part.extend(rows)
            del stream
            records.extend(part)
            dump(out / f"seed-{seed}.json", part)
            print("completed", seed, len(part), "cells", flush=True)
    finally:
        finish(proc)
    require(len(checks) == 16, "reference panel")
    dump(out / "reference.json", checks)
    dump(out / "band.json", aggregate(records))
    raw = (json.dumps(records, separators=(",",":"), allow_nan=False)+"\n").encode()
    (out / "cells.json.gz").write_bytes(gzip.compress(raw, mtime=0))


def check(out):
    # Preflight using the previous round's fixed ratio, never used as 28A results.
    out.mkdir(parents=True, exist_ok=True)
    ratio = .7129
    cases = generate(out, ratio)
    stream = streams(49201, cases[0]["traces"], ratio)
    proc = kernel(out)
    try:
        for c in (cases[0], next(c for c in cases if c["seed"] == 49201 and c["tick"] == 20
                                and c["view"] == "matched" and c["state"] == "lost23" and c["q"] == 58)):
            for r in compute(proc, c, stream):
                print(compare(c, r), flush=True)
    finally:
        finish(proc)


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "test":
        check(Path(sys.argv[2]))
