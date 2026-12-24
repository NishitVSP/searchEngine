"""E29 (docs/astra-directive-2026-12-25a-overnight.md): does the index fleet keep up with bursts?

Reference blocks from the directive, unchanged: make_plan, check_plan, optimistic_deadlines, exhaustive_check,
cpu_replay, summary_ms, check_replay. The registered runs (REGISTRY-25A.md §E29):

  e29_fleet.py checks                       the directive's synthetic checks (plan balance, deadline greedy, toy replay)
  e29_fleet.py bound OUT.json               E29a: pooled optimistic deadline bound (N01-N03), FIFO without rejection,
                                            after-warm-up restart; 46..56 hosts; seeds 7-11 and 25001-25005
  e29_fleet.py replay OUT.json              E29c: per-host FIFO replay, schedules A (alternate banks), B (rotation),
                                            C (seeded per-shard coin) and a pooled control; N04-N06
Work per miss W (core-seconds over the fleet): View A, the cost model's own expression
  0.911 x cpu_mult x probe_frac (0.526) x 0.322 ns x 100e9 pages, cpu_mult = (shallow ms + router 0.512)/B0_160 + 40/953
from the K sweep (frontier_24f.arms); View B: V7's model ms at the billed 46-host point x cmb + routing, x 953 shards,
held fixed across host counts (labelled). Arrivals: queue25a.common_parents / at_rate (H2, c^2 = 4, 1,800 s).
"""
import json
import math
import sys
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))

N_SHARDS, SMT, CORES = 953, 1.31, 16
SEEDS, HELD_OUT = (7, 8, 9, 10, 11), (25001, 25002, 25003, 25004, 25005)


# ----------------------------------------------------------------------------- directive reference code (unchanged)
def make_plan(n=953, half=23, rotate=True):
    # E24-style two-bank lexical layout. Hosts have global IDs 0..2*half-1.
    if not (half > 0 and n >= half * half):
        raise ValueError("requires a shard for every cross-bank host pair")
    copies = []
    for s in range(n):
        a = s % half
        b = half + (a + s // half) % half
        copies.append((a, b))
    slots = []
    for bank in (0, 1):
        edges = defaultdict(list)
        hosts = Counter()
        for s, pair in enumerate(copies):
            src, dst = pair[bank], pair[1-bank]
            hosts[src] += 1
            edges[src, dst].append(s)
        other = Counter(p[1-bank] for p in copies)
        low, r = divmod(n, half)
        heavy = sorted(h for h,c in hosts.items() if c == low+1)
        light = sorted(h for h,c in other.items() if c == low)
        assert len(heavy) == r and len(light) == half - r
        bank_slots = []
        for step in range(half):
            row = [pair[bank] for pair in copies]
            if rotate and r and step < len(light):
                dst = light[step]
                for h in heavy:
                    row[edges[h, dst][0]] = dst
            bank_slots.append(tuple(row))
        slots.append(bank_slots)
    return copies, [row for pair in zip(*slots) for row in pair]

def check_plan(n=953, half=23):
    copies, plan = make_plan(n, half)
    load = Counter()
    for row in plan:
        assert len(row) == n
        assert all(h in copies[s] for s,h in enumerate(row))
        load.update(row)
    assert len(load) == 2*half and set(load.values()) == {n}
    r = n % half
    assert sum(len(set(row)) for row in plan) == 2*half**2 + (2*(half-r) if r else 0)
    return Counter(len(set(row)) for row in plan)

def optimistic_deadlines(arrivals, service, limit):
    # Same work per request, fully pooled CPU, free rejection of misses.
    # For a lower bound start empty at the beginning of the scored cohort.
    if service <= 0 or limit <= 0:
        raise ValueError("nonpositive time")
    last = 0.0
    done = 0.0
    count = misses = 0
    for t in arrivals:
        if t < last:
            raise ValueError("nonmonotone arrivals")
        last = t
        count += 1
        end = max(done, t) + service
        if end <= t + limit:
            done = end
        else:
            misses += 1
    return misses, count

def exhaustive_check():
    rng = Random(251002)
    for _ in range(1000):
        n = rng.randrange(1,10)
        t = sorted(rng.randrange(21) for _ in range(n))
        s, limit = rng.randrange(1,7), rng.randrange(1,15)
        best = 0
        for k in range(1,n+1):
            for ids in combinations(range(n), k):
                finish = 0
                for i in ids:
                    finish = max(finish,t[i]) + s
                    if finish > t[i]+limit:
                        break
                else:
                    best = k
                    break
        assert optimistic_deadlines(t,s,limit) == (n-best,n)
    print("1000 deadline checks passed")

def cpu_replay(arrivals, schedule, total_cpu_seconds, smt=1.31, extra_slow=None):
    """Parent-FIFO pooled CPU at each host. Inputs in seconds, CPU work in core-s.
    total_cpu_seconds is a per-parent sequence. Uniform shards within each parent.
    The output includes synchronized host completion before judging.
    """
    if len(arrivals) != len(total_cpu_seconds) or not schedule:
        raise ValueError("trace")
    extra_slow = extra_slow or {}
    jobs = [list(Counter(row).items()) for row in schedule]
    n = len(schedule[0])
    hosts = max(max(row) for row in schedule) + 1
    ready = [0.0]*hosts
    effort = [0.0]*hosts
    finished = []
    prior = 0.0
    for j,(a,work) in enumerate(zip(arrivals,total_cpu_seconds)):
        if a < prior or work <= 0:
            raise ValueError("sorted arrivals and positive work required")
        prior = a
        per_shard = work/(n*16*smt)
        end = a
        for h,count in jobs[j % len(jobs)]:
            need = per_shard * count * extra_slow.get(h,1.0)
            ready[h] = max(a, ready[h]) + need
            effort[h] += need
            end = max(end,ready[h])
        finished.append(end)
    return finished, effort

def summary_ms(arrivals, finished):
    if len(arrivals) != len(finished) or not arrivals:
        raise ValueError("empty or incomplete cohort")
    xs = sorted(1000*(b-a) for a,b in zip(arrivals,finished))
    return [xs[max(0,ceil(len(xs)*p)-1)] for p in (.50,.95,.99,1.0)]

def check_replay():
    # One heavy shard per host per wave in this fixture.
    row = [(0,1)]
    done, work = cpu_replay([0,.1,3],row,[32.0]*3,smt=1)
    assert done == [1.,2.,4.] and work == [3.,3.]
    done, work = cpu_replay([0,0],[(0,0),(1,1)],[16.,16.],smt=1)
    assert done == [1.,1.] and work == [1.,1.]
    assert summary_ms([0,0],done) == [1000.]*4
    print("toy timing checks passed")


# ----------------------------------------------------------------------------- registered runs
def checks():
    try:
        check_e2e()
    except ImportError:
        print("end-to-end timeline check skipped (numpy not installed)")
    print(check_plan())
    for half in range(2, 20):
        for r in range(half):
            check_plan(half * half + r, half)
    exhaustive_check()
    check_replay()


def work_per_miss():
    """{(arm, view): core-seconds per cache miss over the fleet} from the audited inputs (frontier_24f)."""
    import cost_model as cm
    import frontier_24e as F
    import frontier_24f as G
    import v7_cost
    sweep = ROOT / "runs/phase24e/depth/sweep/summary.json"
    meas, unit = F.measured(sweep)
    A, _ = G.arms(meas, unit, G.b0_at(sweep), {d: {"2552.6": {}} for d in (128, 160, 224, 320)}, {})
    probe, ns, pages = cm.Inputs().probe_frac, 0.322e-9, 100e9
    out = {}
    for arm in ("Q+3/160", "Q/160"):
        a = A[arm]
        out[(arm, "A")] = 0.911 * a["cpu_mult"] * probe * ns * pages
        name = f"arch {a['store']:.2f}/{a['index']:.2f}"
        extra = a["store"] + (a["index"] - cm.Inputs().index_bytes)
        v7_cost.DESIGNS[name] = ("W", extra, 2143, None, 2.41 + 5.55, 0.0)
        cmb = a["cpu_mult_b"]
        r = v7_cost.price(name, 50, cpu_mult=cmb, measured_read_mb=a["read_mb"], floor_bpp=24.9908, floor_model=1.030,
                          floor_reads=1.131, add_ms=a["router_ms"] - 0.126 * cmb)
        out[(arm, "B")] = (r["model_ms"] * cmb + a["router_ms"] - 0.126 * cmb) * 1e-3 * N_SHARDS
    return out


def arrivals_for(seed, rate=60.0, seconds=1800):
    from queue25a import at_rate, common_parents
    master = common_parents(seed, max_rate=max(rate, 160.0), seconds=seconds)
    return [t for t, _ in at_rate(master, rate, 1000, seconds)]


def multipliers(n, sigma, seed):
    """One shared lognormal factor per arrival, mean 1 (directive N05: stream random.Random(500000 + seed))."""
    if sigma == 0:
        return [1.0] * n
    rng = Random(500000 + seed)
    return [math.exp(sigma * rng.gauss(0.0, 1.0) - sigma * sigma / 2) for _ in range(n)]


def bound(out):
    W = work_per_miss()
    res = {"W_core_s": {f"{a}|{v}": w for (a, v), w in W.items()}, "cells": []}
    for hosts in (46, 48, 50, 52, 54, 56):
        for view in ("A", "B"):
            w = W[("Q+3/160", view)]
            service = w / (hosts * CORES * SMT)
            for seed in SEEDS + HELD_OUT:
                arr = arrivals_for(seed)
                cut = len(arr) // 10
                rec = {"hosts": hosts, "view": view, "seed": seed, "service_s": service, "rho": 60.0 * service}
                for limit in (0.5, 1.0):
                    m, n = optimistic_deadlines(arr, service, limit)
                    m2, n2 = optimistic_deadlines([t - arr[cut] for t in arr[cut:]], service, limit)   # restart empty
                    rec[f"miss_{int(limit*1000)}"] = m / n
                    rec[f"miss_after_warmup_{int(limit*1000)}"] = m2 / n2
                done, last = [], 0.0                                   # FIFO, no rejection
                for t in arr:
                    last = max(last, t) + service
                    done.append(last)
                lat = sorted(1000 * (d - t) for d, t in zip(done[cut:], arr[cut:]))
                rec["fifo_p99_ms"] = lat[max(0, ceil(len(lat) * .99) - 1)]
                rec["fifo_late_500"] = sum(x > 500 for x in lat) / len(lat)
                res["cells"].append(rec)
            print(hosts, view, {k: round(sum(c[k] for c in res["cells"] if c["hosts"] == hosts and c["view"] == view and c["seed"] in SEEDS) / 5, 4)
                                for k in ("miss_500", "miss_1000", "fifo_p99_ms")}, flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


def coin_replay(arrivals, copies, works, seed, smt=SMT):
    """Control C: per parent and shard, a balanced coin keyed by (seed, parent), independent of the arrival and work
    streams; the same per-host FIFO as cpu_replay, with the parent's host counts drawn on the fly (no stored plan)."""
    import numpy as np
    a = np.array([c[0] for c in copies]); b = np.array([c[1] for c in copies])
    hosts = int(max(a.max(), b.max())) + 1
    n = len(copies)
    ready = [0.0] * hosts
    effort = [0.0] * hosts
    finished, fan = [], 0
    for j, (t, work) in enumerate(zip(arrivals, works)):
        r = np.random.default_rng([seed, j, 2900])
        cnt = np.bincount(np.where(r.random(n) < 0.5, a, b), minlength=hosts)
        per_shard = work / (n * 16 * smt)
        end = t
        for h in np.nonzero(cnt)[0]:
            need = per_shard * int(cnt[h])
            ready[h] = max(t, ready[h]) + need
            effort[h] += need
            end = max(end, ready[h])
        fan += int(np.count_nonzero(cnt))
        finished.append(end)
    return finished, effort, fan / len(arrivals)


def replay_cell(args):
    hosts, sched, sigma, seed, view, W = args
    half = hosts // 2
    arr = arrivals_for(seed)
    work = [W * m for m in multipliers(len(arr), sigma, seed)]
    if sched == "pooled":                                   # all-host fractional pool (diagnostic)
        cap = hosts * CORES * SMT
        done, last = [], 0.0
        for t, w in zip(arr, work):
            last = max(last, t) + w / cap
            done.append(last)
        effort = [sum(work) / (hosts * CORES * SMT)] * hosts      # seconds of the pooled server's time per host share
        fan = hosts
    else:
        copies, plan = make_plan(N_SHARDS, half, rotate=(sched == "B"))
        if sched in ("A", "B"):
            done, effort = cpu_replay(arr, plan, work, smt=SMT)
            fan = sum(len(set(r)) for r in plan) / len(plan)
        else:
            done, effort, fan = coin_replay(arr, copies, work, seed)
    cut = len(arr) // 10
    lat = [1000 * (d - t) for d, t in zip(done[cut:], arr[cut:])]
    s = sorted(lat)
    third = len(lat) // 3
    m1 = sum(lat[third:2 * third]) / max(1, third)
    m2 = sum(lat[2 * third:]) / max(1, len(lat) - 2 * third)
    growing = m2 > 2 * max(m1, 1e-9) and m2 > 50
    util = max(effort) / 1800.0
    nr = lambda p: s[max(0, ceil(len(s) * p) - 1)]
    return {"hosts": hosts, "schedule": sched, "sigma": sigma, "seed": seed, "view": view, "parents": len(arr),
            "p50": nr(.5), "p95": nr(.95), "p99": nr(.99), "max": s[-1], "late_500": sum(x > 500 for x in lat) / len(lat),
            "late_1000": sum(x > 1000 for x in lat) / len(lat), "max_host_util": util, "growing": growing,
            "mean_fanout": fan, "drain_s": max(0.0, done[-1] - 1800.0)}


def replay(out, cells="registered"):
    """N04 (48 hosts, A vs B, sigma 0), N05 (48 hosts, sigma .75), N06 (rotation B, 46-56, sigma 0), then the wider
    A/B/C/pooled grid at 46/48 (pilot) with sigma .25; seeds 7-11; View A unless listed."""
    from multiprocessing import Pool
    W = work_per_miss()
    todo = []
    for seed in SEEDS:
        for sched in ("A", "B"):
            for sigma in (0.0, 0.75):
                todo.append((48, sched, sigma, seed, "A", W[("Q+3/160", "A")]))
        for hosts in (46, 50, 52, 54, 56):
            todo.append((hosts, "B", 0.0, seed, "A", W[("Q+3/160", "A")]))
    if cells != "registered":
        for seed in SEEDS:
            for hosts in (46, 48):
                for sched in ("A", "B", "C", "pooled"):
                    for sigma in (0.0, 0.25):
                        for view in ("A", "B"):
                            c = (hosts, sched, sigma, seed, view, W[("Q+3/160", view)])
                            if c not in todo:
                                todo.append(c)
    with Pool(5) as pool:
        res = pool.map(replay_cell, todo)
    Path(out).write_text(json.dumps({"W_core_s": {f"{a}|{v}": w for (a, v), w in W.items()}, "cells": res}, indent=1))
    for r in res:
        print(r["hosts"], r["schedule"], r["sigma"], r["seed"], r["view"], round(r["p99"], 1), round(r["max_host_util"], 4),
              r["growing"], round(r["mean_fanout"], 3), flush=True)




# ----------------------------------------------------------------------------- E29c.5 end-to-end (registered in 25A.3)
def e2e_join(first, coord, oneway, parts, workers, active):
    """Index completion -> coordinator FIFO in readiness order (ties by original ordinal) -> one-way -> GPU FIFO fan-out
    -> one-way; returns each parent's final time in the original order (the reply joined to its own parent)."""
    import numpy as np
    import e20_queue as Q
    import e26_queue as E
    coord, oneway = np.asarray(coord, dtype=float), np.asarray(oneway, dtype=float)
    order = sorted(range(len(first)), key=lambda j: (first[j], j))
    cs, cd = Q.dispatch_fifo(np.array([first[j] for j in order]), coord[order], workers)
    ready = np.empty(len(first)); ready[order] = cd + oneway[order]
    done = np.array(E.fifo_parents(list(ready), parts, active))
    return done + oneway


def check_e2e():
    """Out-of-order completions, a tie, a burst of simultaneous arrivals and a very slow parent; 1 worker, 1 GPU."""
    import numpy as np
    first = [0.5, 0.1, 0.1, 5.0]
    final = e2e_join(first, [0.1] * 4, [0.0] * 4, [[0.2]] * 4, 1, 1)
    want = [0.8, 0.4, 0.6, 5.3]
    assert np.allclose(final, want), final
    final = e2e_join(first, [0.1] * 4, [0.01] * 4, [[0.1, 0.1]] * 4, 1, 2)   # two children on two GPUs, transfer both ways
    assert np.allclose(final, [0.72, 0.32, 0.42, 5.22]), final
    print("end-to-end timeline checks passed")


def e2e_cell(args):
    """First-stage completion (per-host FIFO replay, equal work) -> coordinator (captured 160-row cost of the same request,
    paired by qid) -> one-way -> judge GPUs (FIFO, billed - 1 active, the same request's service list) -> one-way.
    The same arrival stream throughout (queue25a's master at seed); slow parents stay in the denominator."""
    import numpy as np
    import e20_queue as Q
    import e26_queue as E
    import queue25a as QA
    hosts, sched, view, seed, W, billed, t = args
    C = QA.cohort(160, t)
    arr = list(QA.at_rate(QA.master(seed), 60.0, len(C)))
    times = [a for a, _ in arr]
    work = [W] * len(arr)
    half = hosts // 2
    copies, plan = make_plan(N_SHARDS, half, rotate=(sched == "B"))
    if sched in ("A", "B"):
        first, effort = cpu_replay(times, plan, work, smt=SMT)
    else:
        first, effort, _ = coin_replay(times, copies, work, seed)
    coord = np.array([C[i][0] for _, i in arr]) / 1e3
    oneway = np.array([C[i][1] for _, i in arr]) / 1e3
    workers = Q.coord_workers(50, 0.40)[1]
    parts = [[x / 1e3 for x in C[i][2]] for _, i in arr]
    final = e2e_join(first, coord, oneway, parts, workers, billed - 1)
    tt = np.array(times)
    cut = len(tt) // 10
    lat = np.sort((final - tt)[cut:] * 1e3)
    fs = np.sort((np.array(first) - tt)[cut:] * 1e3)
    nr = lambda x, p: float(x[max(0, int(np.ceil(len(x) * p)) - 1)])
    return {"hosts": hosts, "schedule": sched, "view": view, "seed": seed, "billed": billed, "transfer": t, "parents": len(tt),
            "e2e_p50": nr(lat, .5), "e2e_p95": nr(lat, .95), "e2e_p99": nr(lat, .99), "e2e_max": float(lat[-1]),
            "first_p99": nr(fs, .99), "late_500": float((lat > 500).mean()), "late_1000": float((lat > 1000).mean()),
            "max_host_util": max(effort) / 1800.0, "gpu_rho": float(60.0 * sum(sum(p) for p in parts) / len(parts) / (billed - 1))}


def e2e(out, mode="screen"):
    from multiprocessing import Pool
    W = work_per_miss()
    todo = []
    if mode == "heldout":        # the chosen fleets of the screen, re-run on the held-out seeds
        for seed in HELD_OUT:
            todo.append((46, "B", "B", seed, W[("Q+3/160", "B")], 7, "full"))
            todo.append((54, "B", "A", seed, W[("Q+3/160", "A")], 7, "full"))
    for seed in (SEEDS if mode == "screen" else ()):
        for view in ("A", "B"):
            for hosts in (46, 48, 50, 52, 54, 56):
                todo.append((hosts, "B", view, seed, W[("Q+3/160", view)], 7, "full"))
            for sched in ("A", "C"):
                todo.append((46, sched, view, seed, W[("Q+3/160", view)], 7, "full"))
    with Pool(4) as pool:
        res = pool.map(e2e_cell, todo)
    Path(out).write_text(json.dumps({"W_core_s": {f"{a}|{v}": w for (a, v), w in W.items()}, "cells": res}, indent=1))
    for r in res:
        print(r["hosts"], r["schedule"], r["view"], r["seed"], round(r["first_p99"]), round(r["e2e_p99"]), round(r["late_500"], 4), flush=True)


# ----------------------------------------------------------------------------- E29c.4 one lost index host (25A.4)
def lost_host_plan(plan, copies, lost):
    """Every shard whose turn sends it to the lost host goes to its other replica (message sets recomputed)."""
    out = []
    for row in plan:
        out.append(tuple(c[1] if h == lost and c[0] == lost else c[0] if h == lost else h for h, c in zip(row, copies)))
    assert all(lost not in r for r in out)
    return out


def lost_cell(args):
    hosts, sched, view, seed, W, lost = args
    arr = arrivals_for(seed)
    copies, plan = make_plan(N_SHARDS, hosts // 2, rotate=(sched == "B"))
    lp = lost_host_plan(plan, copies, lost)
    done, effort = cpu_replay(arr, lp, [W] * len(arr), smt=SMT)
    cut = len(arr) // 10
    s = sorted(1000 * (d - t) for d, t in zip(done[cut:], arr[cut:]))
    return {"hosts": hosts, "schedule": sched, "view": view, "seed": seed, "lost": lost, "p99": s[max(0, ceil(len(s) * .99) - 1)],
            "max_host_util": max(effort) / 1800.0, "mean_fanout": sum(len(set(r)) for r in lp) / len(lp)}


def lost(out):
    """Host 0 (heavy, bank 0) and host 23 (bank 1) lost; rotation and alternating banks; 46/48/54 hosts; both views."""
    from multiprocessing import Pool
    W = work_per_miss()
    todo = [(h, sc, v, seed, W[("Q+3/160", v)], l) for seed in SEEDS for v in ("A", "B") for h in (46, 48, 54)
            for sc in ("A", "B") for l in (0, h // 2)]
    with Pool(4) as pool:
        res = pool.map(lost_cell, todo)
    Path(out).write_text(json.dumps({"cells": res}, indent=1))
    for r in res:
        print(r["hosts"], r["schedule"], r["view"], r["seed"], r["lost"], round(r["p99"]), round(r["max_host_util"], 3), flush=True)


if __name__ == "__main__":
    {"checks": checks, "bound": bound, "replay": replay, "e2e": e2e, "lost": lost}[sys.argv[1]](*sys.argv[2:])
