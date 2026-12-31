"""28H E73 (REGISTRY-28H.md): disk work on the critical path, a modeled sensitivity next to the CPU-only E34 replay.

The E34 cell inputs (queue25a stream, trace ids, first-wave and repair process CPU in the historical or matched view,
keyed repairs, C0 turns) go through scripts/e73_kernel.rs, where every live index host has a CPU FIFO and a fluid disk
FIFO; the index completion of each parent then goes through e29_fleet.e2e_join exactly as in e34_replay.cell. With
zero disk work the kernel is e31_replay.waves (regression below). Simulated; the 6 GB/s device is an assumption.

  e73_replay.py test BIN OUT.json                     synthetic suite vs the slow reference, mutants, hand cases
  e73_replay.py regress BIN OUT.json                  zero-disk agreement with e34_replay.cell (48 cells)
  e73_replay.py run BIN PLAN OUT.json                 a registered plan (screens | primary | band:NAME)
"""
import gzip
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
N_SHARDS = 953
R_MB = 0.9843580491
Z_MB = 3.3273695320745866 / 1000.0
SEEDS, CONFIRM = (49101, 49102, 49103, 49104, 49105), (49201, 49202, 49203, 49204, 49205)
SCEN = {"historical_jobs12": 3.597444096, "calibrated_d128": 3.834343424, "treatment_d32": 2.937204736}
RATIO = 0.8371938116641807
EV_KEY = 73073
MASK = 2**64 - 1


# ----------------------------------------------------------------------------- keyed sampling (mirrors the kernel)
def splitmix(x):
    x = (x + 0x9e3779b97f4a7c15) & MASK
    z = x
    z = ((z ^ (z >> 30)) * 0xbf58476d1ce4e5b9) & MASK
    z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & MASK
    return x, z ^ (z >> 31)


def below(x, n):
    thr = ((-n) & MASK) % n
    while True:
        x, v = splitmix(x)
        m = v * n
        if (m & MASK) >= thr:
            return x, m >> 64


def ev_key(seed):
    return ((EV_KEY << 32) ^ seed) & MASK


def sample_evidence(key, i, ne, s):
    x = (key ^ ((i * 0xd1342543de82ef95) & MASK)) & MASK
    x, _ = splitmix(x)
    out = []
    for _ in range(ne):
        x, v = below(x, s)
        out.append(v)
    return out


# ----------------------------------------------------------------------------- kernel I/O
def write_in(path, at, first_ms, rep_ms, f_mb, plan, rids, ev_mb, ev_owner, mode, ne, key, smt, bw, r_mb, z_mb, dt, mutant=0):
    import numpy as np
    n, L, S = len(at), len(plan), len(plan[0])
    rr = len(rids[0]) if len(rids) else 0
    H = len(ev_mb)
    hdr = b"E73K" + struct.pack("<IQIIIIIIIQ", 1, n, H, L, S, rr, ne, mode, mutant, key)
    hdr += struct.pack("<5d", smt, bw, r_mb, z_mb, dt)
    body = b"".join([np.asarray(at, "<f8").tobytes(), np.asarray(first_ms, "<f8").tobytes(), np.asarray(rep_ms, "<f8").tobytes(),
                     np.asarray(f_mb, "<f8").tobytes(), np.asarray(plan, "<u2").tobytes(),
                     np.asarray(rids, "<u2").reshape(-1).tobytes() if rr else b"", np.asarray(ev_mb, "<f8").tobytes(),
                     np.asarray(ev_owner, "<u2").tobytes()])
    Path(path).write_bytes(hdr + body)


def run_kernel(binp, inp, outp):
    import numpy as np
    r = json.loads(subprocess.run([binp, inp, outp], check=True, capture_output=True, text=True).stdout)
    a = np.fromfile(outp, "<f8")
    n = r["n"]
    r["done"], r["first_end"], r["rep_end"] = a[:n], a[n:2 * n], a[2 * n:]
    return r


# ----------------------------------------------------------------------------- slow independent reference
def slow(at, first_ms, rep_ms, f_mb, plan, rids, ev_mb, ev_owner, mode, ne, key, smt, bw, r_mb, z_mb, dt):
    """Linear-scan event simulation written independently of the kernel (dicts, no heap)."""
    n, L, H = len(at), len(plan), len(ev_mb)
    cpu = {h: 0.0 for h in range(H)}
    io = {h: 0.0 for h in range(H)}
    cb = {h: 0.0 for h in range(H)}
    ib = {h: 0.0 for h in range(H)}
    step = 1.0 / (16000.0 * smt)
    done, fe, re_ = [0.0] * n, [0.0] * n, [0.0] * n
    pend = []
    nxt = 0

    def put(t, h, c, mb, use_cpu=True):
        fin = [t]
        if use_cpu:
            cpu[h] = max(cpu[h], t) + c
            cb[h] += c
            fin.append(cpu[h])
        if mb > 0:
            d = mb / bw
            io[h] = max(io[h], t) + d
            ib[h] += d
            fin.append(io[h])
        return max(fin)

    while nxt < n or pend:
        ev = min(pend) if pend else None
        if nxt < n and (ev is None or (at[nxt], 2, nxt) < ev):
            j, t = nxt, at[nxt]
            nxt += 1
            c = first_ms[j] * step
            ends = [t] + [put(t, h, c * k * 1.0, k * f_mb[j]) for h, k in sorted(Counter(plan[j % L]).items())]
            fe[j] = max(ends)
            pend.append((fe[j] + dt, 0, j))
            continue
        pend.remove(ev)
        t, kind, i = ev
        if kind == 0:
            row = plan[i % L]
            cnt = Counter(row[x] for x in rids[i])
            ends = [t] + [put(t, h, rep_ms[i] * k * step * 1.0, k * r_mb) for h, k in cnt.items()]
            re_[i] = max(ends)
            pend.append((re_[i] + (dt if cnt else 0.0), 1, i))
        else:
            ends = [t]
            if mode == 1:
                ends += [put(t, h, 0.0, ev_mb[h], False) for h in range(H) if ev_mb[h] > 0]
            elif mode == 2:
                cnt = Counter(ev_owner[s] for s in sample_evidence(key, i, ne, len(ev_owner)))
                ends += [put(t, h, 0.0, k * z_mb, False) for h, k in cnt.items()]
            done[i] = max(ends)
    return done, fe, re_, [cb[h] for h in range(H)], [ib[h] for h in range(H)]


# ----------------------------------------------------------------------------- E34 inputs, exactly as e34_replay.cell
_REP = {}


def repairs_np(seed, n):
    import numpy as np
    import e31_replay as ER
    if seed not in _REP or len(_REP[seed]) < n:
        if len(_REP) > 1:
            _REP.clear()
        _REP[seed] = np.array(ER.repairs(seed, max(n, 230000), N_SHARDS, 40), dtype=np.uint16)
    return _REP[seed][:n]


def inputs(spec):
    import e31_replay as ER
    import e34_replay as E
    import queue25a as QA
    T = ER._traces(spec["traces"])
    seed, rate = spec["seed"], spec["rate"]
    pol, an = T["policy_ms"], T["analysis_ms_per_shard"]
    A = T["arms"][spec.get("arm", "UQ")]
    rep = T["repair"][spec.get("rep", "Q")]
    arr = list(QA.at_rate(QA.master(seed), rate, len(pol)))
    times = [a for a, _ in arr]
    ids = [i for _, i in arr]
    mult = spec.get("mult", 1.0) * spec.get("g", 1.0)
    mf, mr = spec.get("mult_first", 1.0), spec.get("mult_rep", 1.0)
    ar = spec.get("arm_ratio", 1.0)
    if spec.get("mf_arm_only"):
        first = [mult * (mf * ar * A[i] + pol[i] + an) for i in ids]
    else:
        first = [mult * mf * (ar * A[i] + pol[i] + an) for i in ids]
    rms = [mult * mr * rep[i] for i in ids]
    rows = E.schedules(spec["hosts"], spec.get("lost"))[spec.get("schedule", "C0")]
    return T, times, ids, first, rms, rows


def evidence_maps(H, lost):
    import e49_capacity as C
    pl = C.placement(H)
    owner = [0] * N_SHARDS
    seen = set()
    for s_, a, b, u, v in pl:
        owner[s_] = v if u == lost else u
        seen.add(s_)
    if seen != set(range(N_SHARDS)):
        raise ValueError("placement shard ids")
    cnt = Counter(owner)
    ev = [160 / N_SHARDS * Z_MB * cnt.get(h, 0) for h in range(H)]
    return ev, owner


def corr_u(first, ids, T, spec, permute=None):
    """u_j = .5 + .5 x_j / mean(x), x = the first-wave CPU term clipped to the cohort's 10th-90th percentiles; mean 1."""
    import numpy as np
    A = T["arms"][spec.get("arm", "UQ")]
    pol, an = T["policy_ms"], T["analysis_ms_per_shard"]
    ar, mf = spec.get("arm_ratio", 1.0), spec.get("mult_first", 1.0)
    cohort = np.array([mf * (ar * A[i] + pol[i] + an) for i in range(len(pol))])
    lo, hi = np.percentile(cohort, [10, 90])
    x = np.clip(np.array(first), lo, hi)
    u = .5 + .5 * x / x.mean()
    u = u / u.mean()
    if permute is not None:
        u = u[np.random.default_rng(permute).permutation(len(u))]
    return u


def index_run(binp, spec, scratch, T=None):
    """Index completion for one stream under spec['disk'] = {f, bw, mode, corr}; returns arrays and stats."""
    import numpy as np
    T, times, ids, first, rms, rows = inputs(spec)
    n, H = len(times), spec["hosts"]
    dk = spec.get("disk") or {}
    f = dk.get("f", 0.0)
    if dk.get("corr"):
        u = corr_u(first, ids, T, spec, permute=73031 if dk["corr"] == "permuted" else None)
        f_mb = f * u
    else:
        f_mb = np.full(n, f)
    mode = dk.get("mode", 1 if f > 0 else 0)
    ev, owner = evidence_maps(H, spec.get("lost"))
    r_mb = dk.get("r", R_MB if f > 0 else 0.0)
    z_mb = Z_MB if mode else 0.0
    if mode != 1:
        ev = [0.0] * H
    rids = repairs_np(spec["seed"], n)
    tag = f"{os.getpid()}-{time.time_ns()}"
    pin, pout = Path(scratch) / f"e73-{tag}.in", Path(scratch) / f"e73-{tag}.out"
    write_in(pin, times, first, rms, f_mb, rows, rids, ev, owner, mode, 160 if mode == 2 else 0, ev_key(spec["seed"]),
             spec.get("smt", 1.31), dk.get("bw", 6000.0) if f > 0 else float("inf"), r_mb, z_mb, spec.get("outside_ms", 0.0) / 1000.0)
    t0 = time.time()
    r = run_kernel(binp, str(pin), str(pout))
    r["kernel_s"] = time.time() - t0
    pin.unlink()
    pout.unlink()
    lost = spec.get("lost")
    r["work"] = {"first_MB": float(sum(f_mb) * N_SHARDS), "repair_MB": n * 40 * r_mb, "evidence_MB": n * 160 * z_mb, "parents": n}
    r["lost_busy"] = None if lost is None else (r["cpu_busy"][lost], r["io_busy"][lost])
    return T, times, ids, r


def finish(spec, T, times, ids, done, busy, io_busy=None, active=None, keep_lat=False):
    """The e34_replay.cell metrics after waves, verbatim, plus the disk gate."""
    import numpy as np
    import e29_fleet as F
    import queue25a as QA
    coord = np.array([T["coord_ms"][i] for i in ids]) / 1e3
    oneway = np.array([T["oneway_ms"][i] for i in ids]) / 1e3
    gpu = T["gpu_ms"] if spec.get("transfer", "full") == "full" else T["gpu_ms_none"]
    gf = spec.get("gpu_factor", 1.0)
    parts = [[gf * x / 1e3 for x in gpu[i]] for i in ids]
    cache = spec.get("cache", 0.40)
    rate = spec["rate"]
    workers = spec.get("workers_fixed") or QA.workers_at(rate, cache)
    billed = spec.get("billed", 12)
    active = active if active is not None else spec["active"]
    if not 1 <= active <= billed:
        raise ValueError("active judges out of range")
    final = F.e2e_join(list(done), coord, oneway, parts, workers, active)
    tt = np.array(times)
    cut = len(tt) // 10
    lat = (final - tt)[cut:] * 1e3
    s = np.sort(lat)
    judge = np.sort((final - np.array(done))[cut:] * 1e3)
    nr = lambda x, p: float(x[max(0, int(np.ceil(len(x) * p)) - 1)])
    third = len(lat) // 3
    m1, m2 = float(lat[third:2 * third].mean()), float(lat[2 * third:].mean())
    growing = m2 > 2 * max(m1, 1e-9) and m2 > 50
    util = max(b for b in busy) / 1800.0
    rho_c = float(rate * coord.mean() / workers)
    rho_g = float(rate * sum(sum(p) for p in parts) / len(parts) / active)
    p99, jp99 = nr(s, .99), nr(judge, .99)
    ok = bool(np.all(np.isfinite(final))) and util < 1 and rho_c < 1 and rho_g < 1 and not growing and jp99 < 250 and p99 <= 1000
    dutil = (max(io_busy) / 1800.0) if io_busy is not None else 0.0
    late = int((lat > 1000.0).sum())
    out = {"parents": len(ids), "scored": len(lat), "p50": nr(s, .5), "p99": p99, "judge_p99": jp99, "max_host_util": util,
           "max_disk_util": dutil, "rho_coord": rho_c, "rho_gpu": rho_g, "growing": growing, "passes_cpu_gates": ok,
           "passes": ok and dutil < 1, "late_scored": late, "allowed_late": len(lat) - math.ceil(.99 * len(lat)), "active": active,
           "billed": billed, "workers": workers, "m1": m1, "m2": m2}
    if keep_lat:
        out["_lat"] = lat
    return out


def unit(args):
    """One index stream (spec without 'active'), joined for every active count in spec['actives']."""
    binp, spec, scratch = args
    T, times, ids, r = index_run(binp, spec, scratch)
    res = []
    for a in spec["actives"]:
        m = finish(spec, T, times, ids, r["done"], r["cpu_busy"], r["io_busy"] if (spec.get("disk") or {}).get("f", 0) > 0 else None, a)
        res.append({k: spec.get(k) for k in ("label", "seed", "rate", "lost", "hosts", "billed", "smt", "view", "scenario")}
                   | {"disk": spec.get("disk")} | m | {"kernel_s": r["kernel_s"], "work": r["work"], "lost_busy": r["lost_busy"],
                                                         "waits": r["waits"], "max_io_free_at": max(r["free_at"])})
    return res


# ----------------------------------------------------------------------------- specs
def base_spec(traces, q, H, billed, view, f_scn=None, bw=6000.0, mode=1, corr=None):
    import e49_replay as R
    b = R.base(traces, "Q3", q, .40, billed, view) | {"hosts": H, "arm_ratio": RATIO, "view": view}
    if f_scn:
        b["disk"] = {"f": SCEN[f_scn], "bw": bw, "mode": mode, "corr": corr}
        b["scenario"] = f_scn
    return b


def traces_path(scratch):
    p = Path(scratch) / "traces.json"
    if not p.exists():
        raw = gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read()
        import e56_disk as D
        if hashlib.sha256(raw).hexdigest() != D.TRACE_SHA_GUNZIPPED:
            raise ValueError("trace digest")
        p.write_bytes(raw)
    return str(p)


# ----------------------------------------------------------------------------- tests
def synth_case(rng, kind):
    n = rng.randrange(1, 41)
    H = rng.randrange(2, 7)
    S = rng.randrange(2, 13)
    L = 2 if kind in ("banks", "lost") else rng.randrange(1, 4)
    if kind == "saturated":
        plan = [[0 if rng.random() < .7 else rng.randrange(H) for _ in range(S)] for _ in range(L)]
    elif kind == "lost":                                        # host H-1 lost: its shards redirected, never used
        plan = [[rng.randrange(H - 1) for _ in range(S)] for _ in range(L)]
    else:
        plan = [[rng.randrange(H) for _ in range(S)] for _ in range(L)]
    rr = 0 if kind == "empty" else rng.randrange(0, min(S, 5) + 1)
    at, t = [], 0.0
    for _ in range(n):
        t += 0.0 if (kind == "burst" and rng.random() < .6) or rng.random() < .2 else rng.choice((.05, .1, .25, .5, 1.0))
        at.append(t)
    first = [rng.choice((0.0, 2.0, 5.0, 40.0, 160.0)) for _ in range(n)]
    rep = [rng.choice((0.0, 1.0, 8.0, 80.0)) for _ in range(n)]
    f_mb = [rng.choice((0.0, .1, .5, 2.0)) for _ in range(n)]
    rids = [rng.sample(range(S), rr) for _ in range(n)]
    owner = [rng.randrange(H - (1 if kind == "lost" else 0)) for _ in range(S)]
    ev = [0.0] * H
    for o in owner:
        ev[o] += .05
    mode = rng.randrange(3)
    ne = rng.randrange(0, 6) if mode == 2 else 0
    return dict(at=at, first_ms=first, rep_ms=rep, f_mb=f_mb, plan=plan, rids=rids if rr else [[] for _ in range(n)], ev_mb=ev if mode == 1 else [0.0] * H,
                ev_owner=owner, mode=mode, ne=ne, key=rng.getrandbits(64), smt=rng.choice((1.0, 1.31)), bw=rng.choice((.5, 2.0, 20.0)),
                r_mb=rng.choice((.0, .2, 1.0)), z_mb=.03, dt=rng.choice((0.0, 0.0, .01)))


def kernel_on(binp, c, mutant=0):
    d = tempfile.mkdtemp(prefix="e73t-")
    pin, pout = os.path.join(d, "a.in"), os.path.join(d, "a.out")
    rr = len(c["rids"][0]) if c["rids"] and c["rids"][0] else 0
    write_in(pin, c["at"], c["first_ms"], c["rep_ms"], c["f_mb"], c["plan"], c["rids"] if rr else [], c["ev_mb"], c["ev_owner"], c["mode"], c["ne"],
             c["key"], c["smt"], c["bw"], c["r_mb"], c["z_mb"], c["dt"], mutant)
    r = run_kernel(binp, pin, pout)
    os.remove(pin); os.remove(pout); os.rmdir(d)
    return r


def close(a, b, tol=1e-9):
    return len(a) == len(b) and all(abs(x - y) <= tol * max(1.0, abs(y)) for x, y in zip(a, b))


def test(binp, out):
    rng = Random(73030)
    kinds = ["random", "burst", "banks", "lost", "saturated", "empty"]
    errs, mut = 0, {1: 0, 2: 0}
    examples = []
    for c in range(300):
        cs = synth_case(rng, kinds[c % len(kinds)])
        ref = slow(**cs)
        k = kernel_on(binp, cs)
        ok = close(list(k["done"]), ref[0]) and close(list(k["first_end"]), ref[1]) and close(list(k["rep_end"]), ref[2]) \
            and close(k["cpu_busy"], ref[3]) and close(k["io_busy"], ref[4])
        if kinds[c % len(kinds)] == "lost":
            ok = ok and k["cpu_busy"][-1] == 0 and k["io_busy"][-1] == 0
        if not ok:
            errs += 1
            examples.append(c)
        for m in (1, 2):
            km = kernel_on(binp, cs, m)
            mut[m] += not (close(list(km["done"]), ref[0]) and close(list(km["first_end"]), ref[1]))
    hand = {}
    fifo = dict(at=[0.0, .1, .2], first_ms=[0.0] * 3, rep_ms=[0.0] * 3, f_mb=[1.0] * 3, plan=[[0]], rids=[[], [], []], ev_mb=[0.0],
                ev_owner=[0], mode=0, ne=0, key=1, smt=1.0, bw=5.0, r_mb=0.0, z_mb=0.0, dt=0.0)
    hand["fifo"] = close(list(kernel_on(binp, fifo)["done"]), [.2, .4, .6], 1e-12)
    late = dict(at=[0.0, .5], first_ms=[0.0, 0.0], rep_ms=[0.0, 0.0], f_mb=[1.0, 1.0], plan=[[0]], rids=[[0], [0]], ev_mb=[0.0],
                ev_owner=[0], mode=0, ne=0, key=1, smt=1.0, bw=1.0, r_mb=.5, z_mb=0.0, dt=0.0)
    hand["late_repair"] = close(list(kernel_on(binp, late)["done"]), [2.5, 3.0], 1e-12)
    hand["late_repair_mutant_refuted"] = not close(list(kernel_on(binp, late, 2)["done"]), [2.5, 3.0], 1e-12)
    ovl = dict(at=[0.0], first_ms=[16000.0], rep_ms=[0.0], f_mb=[1.0], plan=[[0]], rids=[[]], ev_mb=[0.0], ev_owner=[0], mode=0, ne=0, key=1,
               smt=1.0, bw=1.0, r_mb=0.0, z_mb=0.0, dt=0.0)                       # 1 s CPU and 1 s disk: overlap gives 1 s
    hand["overlap"] = close(list(kernel_on(binp, ovl)["done"]), [1.0], 1e-12)
    hand["overlap_mutant_refuted"] = not close(list(kernel_on(binp, ovl, 1)["done"]), [1.0], 1e-12)
    xs = sample_evidence(ev_key(49101), 7, 160, N_SHARDS)
    hand["sampler_range"] = min(xs) >= 0 and max(xs) < N_SHARDS and len(xs) == 160
    res = {"cases": 300, "seed": 73030, "errors": errs, "examples": examples[:5], "mutant_mismatches": mut, "hand": hand,
           "pass": errs == 0 and all(v > 0 for v in mut.values()) and all(hand.values())}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))
    return res["pass"]


def _regress_one(args):
    binp, b, G, scratch = args
    import numpy as np
    import e31_replay as ER
    import e34_replay as E
    T, times, ids, r = index_run(binp, b, scratch)
    _, _, _, first, rms, rows = inputs(b)
    done_w, busy_w = ER.waves(times, first, rms, rows, ER.repairs(b["seed"], len(ids), N_SHARDS, 40), b["smt"], b.get("outside_ms", 0.0))
    dd = float(np.abs(np.array(done_w) - r["done"]).max())
    order = bool(np.array_equal(np.argsort(np.array(done_w), kind="stable"), np.argsort(r["done"], kind="stable")))
    ub = float(np.abs(np.array(busy_w) - np.array(r["cpu_busy"])).max())
    rows_out = []
    for a in (G, G - 1):
        mine = finish(b, T, times, ids, r["done"], r["cpu_busy"], None, a)
        ref = E.cell(b | {"active": a})
        d = {"p99_s": abs(mine["p99"] - ref["p99"]) / 1e3, "judge_s": abs(mine["judge_p99"] - ref["judge_p99"]) / 1e3,
             "util": abs(mine["max_host_util"] - ref["max_host_util"]), "rho_c": abs(mine["rho_coord"] - ref["rho_coord"]),
             "rho_g": abs(mine["rho_gpu"] - ref["rho_gpu"])}
        bad = [k for k, v in d.items() if v > 1e-8] + ([] if mine["passes_cpu_gates"] == ref["passes"] else ["passes"])
        bad += [] if dd <= 1e-8 else ["done"]
        bad += [] if order else ["order"]
        bad += [] if ub <= 1e-8 else ["busy"]
        rows_out.append({"label": b["label"], "active": a, "diff": d, "done_max_s": dd, "order_equal": order, "busy_max": ub,
                         "p99_ms": ref["p99"], "passes": ref["passes"], "errors": bad})
    return rows_out


def regress(binp, out):
    from multiprocessing import Pool
    import e66_capacity as C
    scratch = os.environ.get("E73_SCRATCH", "/tmp")
    tr = traces_path(scratch)
    jobs = []
    for q, H, G, scn in ((50, 46, 8, "historical_jobs12"), (75, 48, 10, "treatment_d32")):
        lam = 2 * q * .6
        for tick in (lam - 1, lam, lam + 1):
            for view in ("historical", "matched"):
                for lost in (None, 0):
                    b = base_spec(tr, q, H, G, view) | {"seed": 49101, "rate": round(tick, 4), "label": f"{q} {H}+{G} {view} {tick} lost {lost}"}
                    if lost is not None:
                        b["lost"] = lost
                    jobs.append((binp, b, G, scratch))
    with Pool(2) as pool:
        rows = [x for r in pool.map(_regress_one, jobs, chunksize=1) for x in r]
    errs = sum(len(r["errors"]) > 0 for r in rows)
    res = {"cells": len(rows), "regression_errors": errs, "rows": rows,
           "max_diff": {k: max(r["diff"][k] for r in rows) for k in rows[0]["diff"]}, "max_done_s": max(r["done_max_s"] for r in rows)}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("cells", "regression_errors", "max_diff", "max_done_s")}))
    return errs == 0


# ----------------------------------------------------------------------------- registered plans
POINTS = {"orig50_hist": (50, 46, 8, "historical_jobs12"), "orig50_d128": (50, 46, 8, "calibrated_d128"),
          "q65_hist": (65, 50, 12, "historical_jobs12"), "q75_d32": (75, 48, 10, "treatment_d32")}


def worst_loss(q, H, scn):
    import e66_capacity as C
    return C.disk(H, q, SCEN[scn], C.REPAIR_Q3)["worst_loss"]


def _strip(cells):
    return [{k: v for k, v in c.items() if k not in ("waits",)} for c in cells]


def screens(binp, out, extra=None):
    from multiprocessing import Pool
    scratch = os.environ.get("E73_SCRATCH", "/tmp")
    tr = traces_path(scratch)
    pts = dict(POINTS)
    if extra:
        q, H, G = (int(x) for x in extra.split(":"))
        pts[f"winner_{q}_{H}_{G}"] = (q, H, G, "treatment_d32")
    jobs = []
    for name, (q, H, G, scn) in pts.items():
        lam = 2 * q * .6
        wl = worst_loss(q, H, scn)
        for tick in (lam - 1, lam, lam + 1):
            for lost in (None, wl):
                for view in ("historical", "matched"):
                    for sd in SEEDS:
                        for coupled in (True, False):
                            b = base_spec(tr, q, H, G, view, scn if coupled else None) | {"seed": sd, "rate": round(tick, 4),
                                "actives": (G, G - 1), "label": f"{name} {view} {'coupled' if coupled else 'cpu'} tick {round(tick - lam)} {'healthy' if lost is None else f'lost {lost}'}"}
                            if lost is not None:
                                b["lost"] = lost
                            b["scenario"] = scn
                            b["point"], b["coupled"] = name, coupled
                            jobs.append((binp, b, scratch))
    t0 = time.time()
    with Pool(2) as pool:
        cells = [dict(c, point=j[1]["point"], coupled=j[1]["coupled"]) for j, r in zip(jobs, pool.map(unit, jobs, chunksize=1)) for c in r]
    summ = {}
    for name in pts:
        for cp in (True, False):
            v = [c for c in cells if c["point"] == name and c["coupled"] == cp]
            summ[f"{name} {'coupled' if cp else 'cpu'}"] = {"cells": len(v), "pass": sum(c["passes"] for c in v), "worst_p99_s": max(c["p99"] for c in v) / 1e3,
                                                             "worst_judge_s": max(c["judge_p99"] for c in v) / 1e3, "max_disk_util": max(c["max_disk_util"] for c in v),
                                                             "max_cpu_util": max(c["max_host_util"] for c in v)}
        # a new disk-driven tail failure: same case passes CPU-only and fails coupled
        key = lambda c: (c["seed"], c["rate"], c["lost"], c["view"], c["active"])
        cpu = {key(c): c for c in cells if c["point"] == name and not c["coupled"]}
        summ[f"{name} new_disk_failures"] = sum(1 for c in cells if c["point"] == name and c["coupled"] and not c["passes"] and cpu[key(c)]["passes"])
    res = {"points": {k: list(v) for k, v in pts.items()}, "summary": summ, "cells": _strip(cells), "elapsed_s": time.time() - t0}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(summ, indent=0))


def _primary_seed(args):
    import numpy as np
    binp, tr, sd, scratch, extra_bw = args
    q, H, G, scn = POINTS["q75_d32"]
    b = base_spec(tr, q, H, G, "historical") | {"seed": sd, "rate": 91.0, "lost": 0, "scenario": scn}
    variants = {"cpu_only": None, "coupled": {"f": SCEN[scn], "bw": 6000.0, "mode": 1}, "sampled_ev": {"f": SCEN[scn], "bw": 6000.0, "mode": 2},
                "corr_positive": {"f": SCEN[scn], "bw": 6000.0, "mode": 1, "corr": "positive"},
                "corr_permuted": {"f": SCEN[scn], "bw": 6000.0, "mode": 1, "corr": "permuted"},
                "bw4500": {"f": SCEN[scn], "bw": 4500.0, "mode": 1}}
    for bw in extra_bw:
        variants[f"bw{int(bw)}"] = {"f": SCEN[scn], "bw": float(bw), "mode": 1}
    out, lats = {}, {}
    for name, dk in variants.items():
        spec = b | {"disk": dk}
        T, times, ids, r = index_run(binp, spec, scratch)
        m = finish(spec, T, times, ids, r["done"], r["cpu_busy"], r["io_busy"] if dk else None, 9, keep_lat=True)
        lats[name] = m.pop("_lat")
        out[name] = m | {"kernel_s": r["kernel_s"], "work": r["work"], "waits": r["waits"], "busiest_disk_owner": int(np.argmax(r["io_busy"])),
                         "busiest_disk_util": float(max(r["io_busy"]) / 1800), "busiest_cpu_owner": int(np.argmax(r["cpu_busy"])),
                         "lost_busy": r["lost_busy"]}
    for name in variants:
        if name != "cpu_only":
            d = lats[name] - lats["cpu_only"]
            out[name]["paired_vs_cpu"] = {"mean_ms": float(d.mean()), "p99_ms": float(np.percentile(d, 99)), "max_ms": float(d.max()),
                                          "min_ms": float(d.min()), "later_10ms": int((d > 10).sum())}
    return sd, out


def primary(binp, out, extra_bw=()):
    from multiprocessing import Pool
    scratch = os.environ.get("E73_SCRATCH", "/tmp")
    tr = traces_path(scratch)
    with Pool(2) as pool:
        rows = dict(pool.map(_primary_seed, [(binp, tr, sd, scratch, extra_bw) for sd in SEEDS], chunksize=1))
    res = {"point": "75 q/s, 48+10, treatment_d32, historical CPU, lost 0, 9 active, lambda 91", "seeds": {str(k): v for k, v in rows.items()}}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    for sd, v in rows.items():
        print(sd, {k: (round(x["p99"] / 1e3, 4), round(x["judge_p99"] / 1e3, 4), x["passes"], round(x["max_disk_util"], 3)) for k, x in v.items()})


def band(binp, name, out, chunk=40):
    """Full coupled band (205 cells per state), units in a fixed order, checkpointed; stops at the first failing cell."""
    from multiprocessing import Pool
    scratch = os.environ.get("E73_SCRATCH", "/tmp")
    tr = traces_path(scratch)
    if name in POINTS:
        q, H, G, scn = POINTS[name]
    else:
        q, H, G = (int(x) for x in name.split("_")[1:4])
        scn = "treatment_d32"
    lam = 2 * q * .6
    wl = worst_loss(q, H, scn)
    losses = [0, 10, 23] + ([wl] if wl not in (0, 10, 23) else [])
    jobs = []
    for view in ("historical", "matched"):
        for lost in [None] + losses:
            for i in range(-20, 21):
                for sd in CONFIRM:
                    b = base_spec(tr, q, H, G, view, scn) | {"seed": sd, "rate": round(lam + i / 20, 4), "actives": (G, G - 1),
                                                           "label": f"e73 {name} {view} {'healthy' if lost is None else f'lost {lost}'}"}
                    if lost is not None:
                        b["lost"] = lost
                    jobs.append((binp, b, scratch))
    p = Path(out)
    st = json.loads(p.read_text()) if p.exists() else {"name": name, "q": q, "hosts": H, "billed": G, "scenario": scn, "losses": losses,
                                                         "static_worst_loss": wl, "units": len(jobs), "cells": []}
    have = {(c["label"], c["seed"], c["rate"]) for c in st["cells"]}
    todo = [j for j in jobs if (j[1]["label"], j[1]["seed"], j[1]["rate"]) not in have]
    t0 = time.time()
    with Pool(2) as pool:
        for k in range(0, len(todo), chunk):
            part = [c for r in pool.map(unit, todo[k:k + chunk], chunksize=1) for c in r]
            st["cells"] += _strip(part)
            fails = [c for c in st["cells"] if not c["passes"]]
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(st) + "\n", newline="\n")
            tmp.replace(p)
            print(name, len(st["cells"]), "cells", len(fails), "fail", round(time.time() - t0), "s", flush=True)
            if fails:
                st["first_fail"] = fails[0]
                break
    cells = st["cells"]
    keys = sorted({(c["label"], c["active"]) for c in cells})
    st["summary"] = {f"{a} active {b}": {"cells": len(v), "pass": sum(c["passes"] for c in v), "worst_p99_s": max(c["p99"] for c in v) / 1e3,
                                         "worst_judge_s": max(c["judge_p99"] for c in v) / 1e3, "max_disk_util": max(c["max_disk_util"] for c in v)}
                     for a, b in keys for v in [[c for c in cells if c["label"] == a and c["active"] == b]]}
    st["expected_cells"] = 2 * len(jobs)
    st["complete"] = len(cells) == 2 * len(jobs)
    st["pass_all"] = st["complete"] and all(c["passes"] for c in cells)
    st["seed_tick_unique"] = len({(c["label"], c["active"], c["seed"], c["rate"]) for c in cells}) == len(cells)
    p.write_text(json.dumps(st, indent=1) + "\n", newline="\n")
    print(json.dumps({k: st[k] for k in ("complete", "pass_all", "expected_cells", "seed_tick_unique")} | {"cells": len(cells)}))


def run(binp, plan, out):
    if plan == "screens":
        screens(binp, out, os.environ.get("E73_WINNER"))
    elif plan == "primary":
        primary(binp, out, tuple(float(x) for x in os.environ.get("E73_EXTRA_BW", "").split(",") if x))
    elif plan.startswith("band:"):
        band(binp, plan[5:], out)
    else:
        raise SystemExit("unknown plan")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "test":
        sys.exit(0 if test(sys.argv[2], sys.argv[3]) else 1)
    elif cmd == "regress":
        sys.exit(0 if regress(sys.argv[2], sys.argv[3]) else 1)
    elif cmd == "run":
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit(__doc__)
