"""25A §3: common random numbers for queue provisioning and the +/-1 peak-miss/s guard.

Reference block from the directive, unchanged: common_parents, at_rate, check_common. The registered runs
(REGISTRY-25A.md §J):
  queue25a.py check                         the directive's coupling check
  queue25a.py guard OUT.json                J1 (160, full, 120/s, from 11 GPUs), J2 (224, none, 70/s, from 12), the
                                            legacy point replication, then J3 (160, 7 GPUs, full, centers 59-66 step .25)
Requests: the AUDIT-24F §5a whole-request captures (runs/phase24e/audit/admit, the trace's requests 20-999) paired by
qid with the same requests' GPU service lists (runs/phase24e/audit/service-24f.json); the cohort is that sorted qid
universe. Coordinator workers: the count the cost model buys at the offered load (e20_queue.coord_workers(q, cache)).
Pass rule per seed as e26_queue.passes: stable, coordinator and offered GPU utilization < 1, p99 < 250 ms, no drops;
1,800 s, first 10% of latencies excluded, one billed GPU down, FIFO fan-out.
"""
import json
import sys
from math import sqrt, log1p
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def common_parents(seed, max_rate=160.0, seconds=1800):
    # Three independent streams by purpose. Never use the rate as a seed.
    mix = Random(4*seed)
    exp = Random(4*seed+1)
    req = Random(4*seed+2)
    p = (1 + sqrt(3/5))/2
    elapsed = 0.0
    rows = []
    while True:
        z = p if mix.random() < p else 1-p
        elapsed += -log1p(-exp.random())/(2*z)
        if elapsed >= seconds*max_rate:
            return rows
        rows.append((elapsed, req.random()))

def at_rate(master, rate, cohort_size, seconds=1800):
    # Use a fixed sorted, common qid universe and a whole-request tuple per qid.
    if rate <= 0 or cohort_size <= 0:
        raise ValueError("invalid replay")
    for time1,u in master:
        if time1 >= rate*seconds:
            break
        yield time1/rate, int(u*cohort_size)

def check_common():
    x = common_parents(25001, 130, 60)
    y = common_parents(25001, 121, 60)
    assert x[:len(y)] == y
    lo = list(at_rate(x,119,1000,60))
    hi = list(at_rate(x,121,1000,60))
    assert len(hi) >= len(lo) > 0
    assert all(i == j and abs(t*119-s*121) < 1e-8
               for (t,i),(s,j) in zip(lo,hi))
    print("coupling OK", len(lo), len(hi))


# ----------------------------------------------------------------------------- registered runs
SEEDS, HELD = (7, 8, 9, 10, 11), (25001, 25002, 25003, 25004, 25005)
MAX_RATE = 170.0
KEYS = {"full": "GEX45, full transfer", "half": "GEX45, half transfer", "none": "GEX45, none transfer"}
_MASTER = {}


def master(seed):
    if seed not in _MASTER:
        _MASTER[seed] = common_parents(seed, MAX_RATE)
    return _MASTER[seed]


def cohort(depth, t):
    """Sorted qid universe with each request's captured coordinator cost, one-way transfer and service lists."""
    import audit24f as A
    S = json.loads((ROOT / "runs/phase24e/audit/service-24f.json").read_text())
    svc = S["keys"][KEYS[t]]
    at = {q: i for i, q in enumerate(S["qids"])}
    rows = {r["qid"]: r for r in A.captured_rows(depth)}
    qids = sorted(q for q in rows if q in at)
    from e26_queue import chunks
    cs = chunks(depth)
    lists = [svc["160"], svc["160b"] if cs[1] == 160 else svc[str(cs[1])]] if len(cs) == 2 else [svc[str(cs[0])]]
    return [(rows[q]["coord"], rows[q]["oneway"], [lst[at[q]] for lst in lists]) for q in qids]


def run(depth, t, rate, billed, workers, seed, serial=False):
    """One seed: CRN arrivals at this rate, the same requests at every rate (first parents identical)."""
    import numpy as np
    import e20_queue as Q
    import e26_queue as E
    from e16_queue import summarize
    if rate > MAX_RATE:
        raise ValueError("rate above the generated maximum")
    C = cohort(depth, t)
    arr = list(at_rate(master(seed), rate, len(C)))
    tt = np.array([a for a, _ in arr])
    coord = np.array([C[i][0] for _, i in arr]) / 1e3
    oneway = np.array([C[i][1] for _, i in arr]) / 1e3
    c_start, c_done = Q.dispatch_fifo(tt, coord, workers)
    ready = c_done + oneway
    parts = [[x / 1e3 for x in C[i][2]] for _, i in arr]
    done = np.array(E.fifo_parents(list(ready), parts, billed - 1, serial))
    final = done + oneway
    busy = float(sum(sum(p) for p in parts))
    r = summarize(tt, final, busy, billed - 1)
    r["rho_coord"] = float(rate * coord.mean() / workers)
    r["rho_gpu_offered"] = float(rate * busy / len(tt) / (billed - 1))
    r["dropped"] = int(r["backlog_max"] > Q.MAX_BACKLOG)
    r["passes"] = bool(E.passes(r))
    r["parents"] = len(tt)
    return r


def _run(args):
    return args, run(*args)


def workers_at(rate, cache):
    import e20_queue as Q
    return Q.coord_workers(rate / (2 * (1 - cache)), cache)[1]


class Memo:
    def __init__(self, pool):
        self.pool, self.cache = pool, {}

    def many(self, cells):
        todo = [c for c in dict.fromkeys(cells) if c not in self.cache]
        for args, r in self.pool.map(_run, todo):
            self.cache[args] = r
        return [self.cache[c] for c in cells]


def guard(memo, depth, t, center, billed, cache, early_stop=True):
    """Center and both endpoints on 7-11, then all 41 points on 7-11, then held-out 25001-25005 at the center and both
    endpoints. Returns (passes, first failing cell or None, cells run)."""
    w = workers_at(center, cache)
    pts = [round(center + i / 20, 4) for i in range(-20, 21)]
    stages = [[center - 1, center, center + 1], pts]
    out = []
    for stage in stages:
        cells = [(depth, t, round(r, 4), billed, w, s) for r in stage for s in SEEDS]
        for c, r in zip(cells, memo.many(cells)):
            out.append((c, r["passes"], r["p99"]))
            if not r["passes"] and early_stop:
                return False, c, out
    cells = [(depth, t, round(r, 4), billed, w, s) for r in (center - 1, center, center + 1) for s in HELD]
    for c, r in zip(cells, memo.many(cells)):
        out.append((c, r["passes"], r["p99"]))
        if not r["passes"]:
            return False, c, out
    return True, None, out


def guard_all(out):
    from multiprocessing import Pool
    res = {"J1": None, "J2": None, "J3": None, "legacy": []}
    with Pool(5) as pool:
        memo = Memo(pool)
        for name, depth, t, center, start, cache in (("J1", 160, "full", 120.0, 11, 0.40), ("J2", 224, "none", 70.0, 12, 0.30)):
            tried = []
            for billed in range(start, start + 4):          # stop at three additional GPUs beyond the start
                ok, fail, cells = guard(memo, depth, t, center, billed, cache)
                tried.append({"billed": billed, "passes": ok, "first_fail": fail, "cells": len(cells)})
                print(name, billed, ok, fail, flush=True)
                if ok:
                    break
            verified = next((x["billed"] for x in tried if x["passes"]), None)
            res[name] = {"depth": depth, "transfer": t, "center": center, "tried": tried, "smallest_verified": verified,
                         "unresolved": verified is None}
            Path(out).write_text(json.dumps(res, indent=1))
        # J3: 7 billed, full transfer, centers 59-66 at .25; highest guarded center with no lower tested hole
        centers = [59 + 0.25 * i for i in range(29)]
        rows = []
        for c in centers:
            ok, fail, cells = guard(memo, 160, "full", c, 7, 0.40)
            rows.append({"center": c, "passes": ok, "first_fail": fail})
            print("J3", c, ok, fail, flush=True)
        best = None
        for r in rows:
            if r["passes"]:
                best = r["center"]
            else:
                break
        res["J3"] = {"centers": rows, "highest_guarded_no_hole": best, "grid": 0.25,
                     "highest_guarded_any": max((r["center"] for r in rows if r["passes"]), default=None)}
        res["unique_runs"] = len(memo.cache)
    Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"check": check_common, "guard": guard_all}[sys.argv[1]](*sys.argv[2:])
