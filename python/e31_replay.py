"""E31d (25B §4, REGISTRY-25B.md §E31d): latency, throughput and cost from the measured per-request traces.

Reference blocks from the directive, unchanged: wave_replay, repairs, check_waves (25B §4), fixed_waves and
check_kernel (cover §2, the optional accelerator). `waves` is fixed_waves plus an optional per-host slowdown; it
must equal wave_replay on 2,048 real parents to 1e-8 s before any grid uses it (`oracle`).

  e31_replay.py checks                      directive checks, kernel fixtures, E29 reproduction (stored cells to 0.1 ms)
  e31_replay.py traces INGEST RESULTS OUT   per-qid joined traces (980-way join to the 25A cohort, digest logged)
  e31_replay.py run TRACES OUT PLAN         a registered grid (screen | band | g | sens | thr | lost | stress)
"""
import hashlib
import json
import math
import sys
from collections import Counter, deque
from heapq import heappop, heappush
from math import isfinite
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))

N_SHARDS = 953
A_W, B_W = 16.056426476302406, 10.213322316122065


# ----------------------------------------------------------------------------- directive reference code (unchanged)
def wave_replay(times, ids, plan, ms, repair_sets, smt=1.31,
                reply_ms=0., policy="fixed3", feedback_ms=0.):
    # ms[arm][qid] = (shallow incl routing and fallback, proxy per repair)
    # unit ms per shard. Seconds on the event timeline. reply_ms for each
    # submitted wave's outside-CPU overhead. Same hosts for both phases.
    assert len(times)==len(ids)==len(repair_sets) and times and plan
    assert all(0<=a<=b for a,b in zip(times,times[1:]))
    assert times[0]>=0 and reply_ms>=0 and feedback_ms>=0 and smt>0
    n=len(plan[0])
    assert n and all(len(p)==n for p in plan)
    counts=[tuple(Counter(p).items()) for p in plan]
    nh=1+max(max(p) for p in plan)
    ready=[0.]*nh
    effort=[0.]*nh
    diag=[None]*len(times)
    done=[None]*len(times)
    notices=[None]*len(times)
    live=deque()
    events=[]
    dt=reply_ms/1000
    scale=1/(16000*smt)
    def issue(t, jobs, cpu):
        assert isfinite(cpu) and cpu>=0
        end=t
        for h,njobs in jobs:
            assert h>=0 and njobs>0
            need=cpu*njobs*scale
            ready[h]=max(t,ready[h])+need
            effort[h]+=need
            end=max(end,ready[h])
        return end+dt
    def advance(t):
        while events and events[0][0]<=t:
            now,j,arm=heappop(events)
            rr=repair_sets[j]
            if rr:
                assert len(set(rr))==len(rr) and min(rr)>=0 and max(rr)<n
                row=plan[j%len(plan)]
                jobs=Counter(row[s] for s in rr)
                end=issue(now,jobs.items(),ms[arm][ids[j]][1])
            else:
                end=now
            done[j]=end
            notices[j]=end+feedback_ms/1000
    mode=3
    for j,t in enumerate(times):
        advance(t)  # ready repairs at t go before new parents at t
        while live and notices[live[0]] is not None and notices[live[0]]<=t:
            live.popleft()
        age=0 if not live else t-times[live[0]]
        if policy=="age":
            if age>=.200: mode=0
            elif age<=.075: mode=3
        elif policy=="age1":
            mode=0 if age>=.200 else 3
        elif isinstance(policy, str) and policy in {"fixed0","fixed1","fixed2","fixed3"}:
            mode=int(policy[-1])
        else:
            mode=policy[j]  # a predetermined matched control, no qid access
        assert mode in (0,1,2,3)
        diag[j]=(mode,age)
        live.append(j)
        end=issue(t,counts[j%len(plan)],ms[mode][ids[j]][0])
        heappush(events,(end,j,mode))
    advance(float("inf"))
    assert all(isfinite(x) and x>=t for x,t in zip(done,times))
    return done,effort,diag

def repairs(seed, count, n=953, r=40):
    rng=Random(3190000+seed)
    return [rng.sample(range(n),r) for _ in range(count)]

def check_waves():
    # First wave 0 arrives before parent 1. Its repair is ready after 1
    # already queued. Reserving future repairs early would reverse this.
    m={a:{"x":(160.,160.),"y":(320.,0.)} for a in range(4)}
    d,w,_=wave_replay([0.,.005],["x","y"],[(0,)],m,[[0],[]],smt=1.)
    assert all(abs(a-b)<1e-9 for a,b in zip(d,[.04,.03]))
    assert abs(sum(w)-.04)<1e-9
    # No repairs, simultaneous jobs, two hosts.
    d,w,_=wave_replay([0.,0.],["x","x"],[(0,1,0)],m,[[],[]],smt=1.)
    assert abs(d[1]-.04)<1e-9 and abs(sum(w)-.06)<1e-9
    # Causal controller cannot use a future completion. Force a burst.
    ids=["x"]*5
    t=[0.,.21,.38,.99,1.]
    m={a:{"x":(4800.,0.)} for a in range(4)}
    d,w,z=wave_replay(t,ids,[(0,)],m,[[]]*5,smt=1.,policy="age")
    assert [a for a,_ in z]==[3,0,0,3,3]
    # Changing current service leaves action at the current arrival intact.
    m2={a:{"x":(4800.,0.),"z":(16000.,0.)} for a in range(4)}
    _,_,z2=wave_replay(t,["x","x","z","x","x"],[(0,)],m2,[[]]*5,
                       smt=1.,policy="age")
    assert z[:3]==z2[:3] and z[3]!=z2[3]

def fixed_waves(at, first_ms, repair_ms, hosts, counts, repair_ids,
                smt, outside_ms, ready, busy, done, scratch, touched):
    # All arrays supplied by caller. Integer shard IDs and host IDs.
    # Each row in hosts maps all shard IDs to one host for one rotation turn.
    # counts is the matching [turn,host] table. Use a zero-width second
    # dimension for repair_ids if no second wave is requested.
    n=len(at)
    H=len(ready)
    step=1.0/(16000.0*smt)
    dt=outside_ms/1000.0
    events=[(0.0,0)]
    events.pop()
    for j in range(n+1):
        t=at[j] if j<n else float("inf")
        while len(events)>0 and events[0][0]<=t:
            r,i=heappop(events)
            k=i%len(hosts)
            z=0
            for s in repair_ids[i]:
                h=hosts[k][s]
                if scratch[h]==0:
                    touched[z]=h
                    z+=1
                scratch[h]+=1
            end=r
            for x in range(z):
                h=touched[x]
                cost=repair_ms[i]*scratch[h]*step
                scratch[h]=0
                ready[h]=max(ready[h],r)+cost
                busy[h]+=cost
                end=max(end,ready[h])
            done[i]=end+(dt if z>0 else 0.0)
        if j==n:
            break
        end=t
        k=j%len(hosts)
        for h in range(H):
            z=counts[k][h]
            if z==0:
                continue
            cost=first_ms[j]*z*step
            ready[h]=max(ready[h],t)+cost
            busy[h]+=cost
            end=max(end,ready[h])
        heappush(events,(end+dt,j))
    return n

def check_kernel():
    # Run in the same module as wave_replay and repairs from 25B.
    from random import Random
    rng=Random(340001)
    for k in range(120):
        n=1+k%23
        h=1+k%9
        plan=[tuple(rng.randrange(h) for _ in range(n)) for _ in range(6)]
        H=1+max(map(max,plan))
        counts=[[row.count(x) for x in range(H)] for row in plan]
        times=sorted(rng.randrange(200)/1000 for j in range(120))
        ids=[rng.randrange(13) for j in times]
        rr=repairs(k,len(times),n,k%(n+1))
        ms={3:{q:(rng.random()*100,rng.random()*60) for q in range(13)}}
        smt=[1.,1.15,1.31][k%3]
        dt=[0.,5.,20.,0.][k%4]
        gold,eff,_=wave_replay(times,ids,plan,ms,rr,smt,dt)
        d=[0.0]*len(times)
        b=[0.0]*H
        fixed_waves(times,[ms[3][q][0] for q in ids],
                    [ms[3][q][1] for q in ids],plan,counts,rr,smt,dt,
                    [0.0]*H,b,d,[0]*H,[0]*H)
        assert max(abs(x-y) for x,y in zip(gold,d))<1.e-10
        assert max(abs(x-y) for x,y in zip(eff,b))<1.e-10
    print("120 fixed-wave fixtures passed")


# ----------------------------------------------------------------------------- the grid kernel
def waves(at, first_ms, repair_ms, plan, repair_ids, smt, outside_ms, slow=None):
    """fixed_waves with sparse per-turn host counts and an optional per-host CPU multiplier (1.25x one host).
    Returns (done, busy). With slow=None it is the same arithmetic as fixed_waves (checked in `oracle`)."""
    H = 1 + max(max(r) for r in plan)
    sparse = [sorted(Counter(r).items()) for r in plan]
    f = [1.0] * H
    for h, x in (slow or {}).items():
        f[h] = x
    ready = [0.0] * H
    busy = [0.0] * H
    done = [0.0] * len(at)
    scratch = [0] * H
    touched = [0] * H
    step = 1.0 / (16000.0 * smt)
    dt = outside_ms / 1000.0
    events = []
    n = len(at)
    L = len(plan)
    for j in range(n + 1):
        t = at[j] if j < n else float("inf")
        while events and events[0][0] <= t:
            r, i = heappop(events)
            row = plan[i % L]
            z = 0
            for s in repair_ids[i]:
                h = row[s]
                if scratch[h] == 0:
                    touched[z] = h
                    z += 1
                scratch[h] += 1
            end = r
            for x in range(z):
                h = touched[x]
                cost = repair_ms[i] * scratch[h] * step * f[h]
                scratch[h] = 0
                rh = ready[h]
                rh = (rh if rh > r else r) + cost
                ready[h] = rh
                busy[h] += cost
                if rh > end:
                    end = rh
            done[i] = end + (dt if z > 0 else 0.0)
        if j == n:
            break
        end = t
        c = first_ms[j] * step
        for h, z in sparse[j % L]:
            cost = c * z * f[h]
            rh = ready[h]
            rh = (rh if rh > t else t) + cost
            ready[h] = rh
            busy[h] += cost
            if rh > end:
                end = rh
        heappush(events, (end + dt, j))
    return done, busy


# ----------------------------------------------------------------------------- the 25A cohort, joined by qid
def cohort_by_qid(t="full"):
    """queue25a.cohort before it strips the IDs: sorted qids and each request's coordinator cost, one-way transfer and
    GPU service list (160 rows)."""
    import audit24f as A
    import queue25a as QA
    from e26_queue import chunks
    S = json.loads((ROOT / "runs/phase24e/audit/service-24f.json").read_text())
    svc = S["keys"][QA.KEYS[t]]
    at = {q: i for i, q in enumerate(S["qids"])}
    rows = {r["qid"]: r for r in A.captured_rows(160)}
    qids = sorted(q for q in rows if q in at)
    cs = chunks(160)
    lst = [svc[str(cs[0])]]
    return qids, [(rows[q]["coord"], rows[q]["oneway"], [x[at[q]] for x in lst]) for q in qids]


def build_traces(ingest, results, out):
    """Per-qid traces for the replay: shard CPU (R/S/U at Q+3, mean of the three primary rounds; R/U at Q from the
    control cells), policy + stem analysis CPU (composed, per shard), repair proxies (REP-Q3, REP-Q), joined to the
    25A cohort's 980 qids one-to-one."""
    C = json.loads(Path(ingest).read_text())
    R = Path(results)
    qids = (R / "measure-qids.txt").read_text().split()
    assert len(qids) == 1000 and len(set(qids)) == 1000

    def per(name):
        c = C.get(name)
        return None if not c or "error" in c else c["_per_ord_ms"]

    def mean_rounds(arm):
        xs = [per(f"{arm}-{i}") for i in (1, 2, 3)]
        xs = [x for x in xs if x is not None]
        return [sum(v) / len(v) for v in zip(*xs)] if xs else None
    pol = [int(l.split("\t")[1]) / 1e6 for l in (R / "policy-measure.tsv").read_text().splitlines()[1:]]
    tf = lambda p: (lambda f: float(f[1]) + float(f[2]))((R / p).read_text().split())
    analysis = (tf("time-analyze-measure.txt") - tf("time-analyze-empty.txt")) * 1e3 / 1000   # ms per query
    analysis = max(analysis, 0.0)
    arms = {"R": mean_rounds("R"), "S": mean_rounds("S"), "U": mean_rounds("U"), "RQ": per("R-Q"), "UQ": per("U-Q"),
            "RQ1": per("R-Q1"), "UQ1": per("U-Q1"), "RQ2": per("R-Q2"), "UQ2": per("U-Q2"),
            "R2615": per("R-2615"), "S2615": per("S-2615"), "U2615": per("U-2615")}
    rep = {"Q3": per("REP-Q3"), "Q": per("REP-Q")}
    cq, rows = cohort_by_qid("full")
    _, rows_none = cohort_by_qid("none")
    pos = {q: i for i, q in enumerate(qids)}
    missing = [q for q in cq if q not in pos]
    out_d = {"qids_measure_sha256": hashlib.sha256("\n".join(qids).encode()).hexdigest(),
             "cohort": len(cq), "joined": len(cq) - len(missing), "missing": len(missing),
             "joined_sorted_sha256": hashlib.sha256("\n".join(sorted(q for q in cq if q in pos)).encode()).hexdigest(),
             "analysis_ms_per_shard": analysis, "policy_ms_mean": sum(pol) / len(pol)}
    assert not missing, f"{len(missing)} cohort qids are not in the measured 1,000"
    idx = [pos[q] for q in cq]
    pick = lambda v: None if v is None else [v[i] for i in idx]
    out_d["policy_ms"] = pick(pol)
    out_d["arms"] = {k: pick(v) for k, v in arms.items()}
    out_d["repair"] = {k: pick(v) for k, v in rep.items()}
    out_d["coord_ms"] = [r[0] for r in rows]
    out_d["oneway_ms"] = [r[1] for r in rows]
    out_d["gpu_ms"] = [r[2] for r in rows]
    out_d["gpu_ms_none"] = [r[2] for r in rows_none]
    # means over the full 1,000 for the registered forecasts and the anchors
    j1000 = lambda a, r: [(N_SHARDS * (a[i] + pol[i] + analysis) + 40 * r[i]) / 1000 for i in range(1000)]
    out_d["joined_mean_1000"] = {k: sum(j1000(v, rep["Q3"])) / 1000 for k, v in arms.items() if v is not None and k in ("R", "S", "U") and rep["Q3"]}
    if arms["RQ"] and rep["Q"]:
        out_d["joined_mean_1000"]["RQ"] = sum(j1000(arms["RQ"], rep["Q"])) / 1000
        if arms["UQ"]:
            out_d["joined_mean_1000"]["UQ"] = sum(j1000(arms["UQ"], rep["Q"])) / 1000
    Path(out).write_text(json.dumps(out_d))
    print(json.dumps({k: v for k, v in out_d.items() if not isinstance(v, (list, dict)) or k == "joined_mean_1000"}, indent=1))


# ----------------------------------------------------------------------------- one replay cell
_TR = {}
_PLAN = {}


def _traces(path):
    if path not in _TR:
        _TR[path] = json.loads(Path(path).read_text())
    return _TR[path]


def _plan(hosts):
    if hosts not in _PLAN:
        import e29_fleet as F
        _PLAN[hosts] = F.make_plan(N_SHARDS, hosts // 2, rotate=True)
    return _PLAN[hosts]


def named_losses(hosts):
    """Hottest host of each bank and one light host from placement counts (first-bank copies), lowest ID on ties."""
    copies, _ = _plan(hosts)
    half = hosts // 2
    own = Counter(h for c in copies for h in c)
    b0 = [h for h in range(half)]; b1 = [h for h in range(half, hosts)]
    hot0 = min(b0, key=lambda h: (-own[h], h)); hot1 = min(b1, key=lambda h: (-own[h], h))
    light = min(range(hosts), key=lambda h: (own[h], h))
    return {"hot_bank0": hot0, "hot_bank1": hot1, "light": light, "ownership": {str(h): own[h] for h in (hot0, hot1, light)}}


def cell(spec):
    """spec: dict(traces, arm, rep, hosts, seed, rate, mult, g, smt, r, rep_factor, outside_ms, lost, slow_host,
    transfer, billed, cache, busiest). Returns the pass test and its parts."""
    import numpy as np
    import e29_fleet as F
    import queue25a as QA
    T = _traces(spec["traces"])
    hosts, seed, rate = spec["hosts"], spec["seed"], spec["rate"]
    mult = spec.get("mult", 1.0) * spec.get("g", 1.0)
    smt = spec.get("smt", 1.31)
    r = spec.get("r", 40)
    arm = T["arms"][spec["arm"]]
    rep = T["repair"][spec.get("rep", "Q3")]
    pol = T["policy_ms"]
    an = T["analysis_ms_per_shard"]
    n980 = len(pol)
    arr = list(QA.at_rate(QA.master(seed), rate, n980))
    times = [a for a, _ in arr]
    ids = [i for _, i in arr]
    if spec.get("equal_work"):
        mf = sum(arm[i] + pol[i] + an for i in range(n980)) / n980
        mr = sum(rep) / n980
        first = [mult * mf] * len(ids)
        rms = [mult * mr * spec.get("rep_factor", 1.0)] * len(ids)
    else:
        first = [mult * (arm[i] + pol[i] + an) for i in ids]
        rms = [mult * rep[i] * spec.get("rep_factor", 1.0) for i in ids]
    copies, plan = _plan(hosts)
    lost = spec.get("lost")
    if lost is not None:
        plan = F.lost_host_plan(plan, copies, lost)
    if r == 0:
        rids = [()] * len(ids)
    elif spec.get("busiest"):
        rids = []
        for j in range(len(ids)):
            row = plan[j % len(plan)]
            hot = Counter(row).most_common(1)[0][0]
            rids.append(tuple([s for s, h in enumerate(row) if h == hot][:r]))
    else:
        rids = repairs(seed, len(ids), N_SHARDS, r)
    slow = {spec["slow_host"]: 1.25} if spec.get("slow_host") is not None else None
    done, busy = waves(times, first, rms, plan, rids, smt, spec.get("outside_ms", 0.0), slow)
    gpu = T["gpu_ms"] if spec.get("transfer", "full") == "full" else T["gpu_ms_none"]
    coord = np.array([T["coord_ms"][i] for i in ids]) / 1e3
    oneway = np.array([T["oneway_ms"][i] for i in ids]) / 1e3
    parts = [[x / 1e3 for x in gpu[i]] for i in ids]
    cache = spec.get("cache", 0.40)
    workers = QA.workers_at(rate, cache)
    billed = spec.get("billed", 7)
    final = F.e2e_join(done, coord, oneway, parts, workers, billed - 1)
    tt = np.array(times)
    cut = len(tt) // 10
    lat = (final - tt)[cut:] * 1e3
    judge = (final - np.array(done))[cut:] * 1e3
    fs = (np.array(done) - tt)[cut:] * 1e3
    s = np.sort(lat)
    nr = lambda x, p: float(x[max(0, int(np.ceil(len(x) * p)) - 1)])
    third = len(lat) // 3
    m1 = float(lat[third:2 * third].mean()); m2 = float(lat[2 * third:].mean())
    growing = m2 > 2 * max(m1, 1e-9) and m2 > 50
    util = max(busy) / 1800.0
    rho_c = float(rate * coord.mean() / workers)
    rho_g = float(rate * sum(sum(p) for p in parts) / len(parts) / (billed - 1))
    p99 = nr(s, .99); jp99 = nr(np.sort(judge), .99)
    complete = bool(np.all(np.isfinite(final)))
    ok = complete and util < 1 and rho_c < 1 and rho_g < 1 and not growing and jp99 < 250 and p99 <= 1000
    W = (N_SHARDS * sum(first) + r * sum(rms)) / 1000 / len(first)
    return {k: spec.get(k) for k in ("arm", "rep", "hosts", "seed", "rate", "mult", "g", "smt", "r", "rep_factor",
                                     "outside_ms", "lost", "slow_host", "transfer", "billed", "cache", "busiest",
                                     "equal_work", "scenario")} | {
        "parents": len(tt), "W_core_s": W, "p50": nr(s, .5), "p95": nr(s, .95), "p99": p99, "max": float(s[-1]),
        "late_500": float((lat > 500).mean()), "late_1000": float((lat > 1000).mean()), "first_p99": nr(np.sort(fs), .99),
        "judge_p99": jp99, "max_host_util": util, "rho_coord": rho_c, "rho_gpu": rho_g, "growing": growing,
        "complete": complete, "passes": bool(ok), "passes_500": bool(ok and p99 <= 500),
        "workers": workers, "drain_s": max(0.0, max(done) - 1800.0)}


# ----------------------------------------------------------------------------- checks and the oracle comparison
def reproduce_e29():
    """The stored 25A e2e cell (46 hosts, rotation, view A, seed 7) and lost-host first-stage cell (46, A, view A, seed 7,
    host 0) from E29's own functions, then the first through the two-wave kernel with no repairs (equal work)."""
    import e29_fleet as F
    W = F.work_per_miss()
    st = json.loads((ROOT / "runs/phase25a/e29/e2e/e2e.json").read_text())["cells"][0]
    got = F.e2e_cell((46, "B", "A", 7, W[("Q+3/160", "A")], 7, "full"))
    lo = json.loads((ROOT / "runs/phase25a/e29/lost/lost.json").read_text())["cells"][0]
    gl = F.lost_cell((46, "A", "A", 7, W[("Q+3/160", "A")], 0))
    # the kernel, zero repairs, constant work: identical first-stage completions to cpu_replay
    arr = F.arrivals_for(7)[:20000]
    copies, plan = F.make_plan(N_SHARDS, 23, rotate=True)
    w = W[("Q+3/160", "A")]
    a, _ = F.cpu_replay(arr, plan, [w] * len(arr))
    b, _ = waves(arr, [w * 1000 / N_SHARDS] * len(arr), [0.0] * len(arr), plan, [()] * len(arr), 1.31, 0.0)
    return {"e2e_p99_stored": st["e2e_p99"], "e2e_p99_now": got["e2e_p99"], "e2e_ok": abs(st["e2e_p99"] - got["e2e_p99"]) < 0.1,
            "lost_p99_stored": lo["p99"], "lost_p99_now": gl["p99"], "lost_ok": abs(lo["p99"] - gl["p99"]) < 0.1,
            "kernel_vs_cpu_replay_max_s": max(abs(x - y) for x, y in zip(a, b))}


def oracle(traces, arm="R", hosts=46, seed=7, n=2048):
    """waves (and fixed_waves) against the directive's wave_replay on the first 2,048 real parents, with 0 and 40
    repairs and 0 and 5 ms outside delay: every first-stage completion and busy time within 1e-8 s."""
    import queue25a as QA
    T = _traces(traces)
    pol, an = T["policy_ms"], T["analysis_ms_per_shard"]
    A, rep = T["arms"][arm], T["repair"]["Q3"]
    arr = list(QA.at_rate(QA.master(seed), 60.0, len(pol)))[:n]
    times = [a for a, _ in arr]; ids = [i for _, i in arr]
    _, plan = _plan(hosts)
    ms = {3: {i: (A[i] + pol[i] + an, rep[i]) for i in set(ids)}}
    worst = 0.0
    for r in (0, 40):
        rr = repairs(seed, len(ids), N_SHARDS, r) if r else [[] for _ in ids]
        for dt in (0.0, 5.0):
            gold, eff, _ = wave_replay(times, ids, plan, ms, rr, 1.31, dt)
            d, b = waves(times, [ms[3][i][0] for i in ids], [ms[3][i][1] for i in ids], plan, rr, 1.31, dt)
            H = len(b)
            counts = [[row.count(x) for x in range(H)] for row in plan]
            d2 = [0.0] * len(ids); b2 = [0.0] * H
            fixed_waves(times, [ms[3][i][0] for i in ids], [ms[3][i][1] for i in ids], plan, counts, rr, 1.31, dt,
                        [0.0] * H, b2, d2, [0] * H, [0] * H)
            worst = max(worst, max(abs(x - y) for x, y in zip(gold, d)), max(abs(x - y) for x, y in zip(eff, b)),
                        max(abs(x - y) for x, y in zip(gold, d2)))
    assert worst < 1e-8, worst
    return worst


def checks_stdlib():
    """The standard-library part (the reviewer path): directive checks, kernel fixtures, conservation, remap, and the
    stored E29 lost-host first-stage cell reproduced to 0.1 ms."""
    check_waves()
    print("directive wave checks passed")
    check_kernel()
    # waves == fixed_waves on the synthetic suite too
    rng = Random(340002)
    for k in range(60):
        n = 1 + k % 23; h = 1 + k % 9
        plan = [tuple(rng.randrange(h) for _ in range(n)) for _ in range(6)]
        H = 1 + max(map(max, plan))
        counts = [[row.count(x) for x in range(H)] for row in plan]
        times = sorted(rng.randrange(200) / 1000 for _ in range(120))
        rr = repairs(k, len(times), n, k % (n + 1))
        f = [rng.random() * 100 for _ in times]; g = [rng.random() * 60 for _ in times]
        d = [0.0] * len(times); b = [0.0] * H
        fixed_waves(times, f, g, plan, counts, rr, 1.15, 5.0, [0.0] * H, b, d, [0] * H, [0] * H)
        d2, b2 = waves(times, f, g, plan, rr, 1.15, 5.0)
        assert max(abs(x - y) for x, y in zip(d, d2)) < 1e-12 and max(abs(x - y) for x, y in zip(b, b2[:H])) < 1e-12
    print("60 waves-vs-fixed_waves fixtures passed")
    # CPU conservation: busy x 16 x smt / parents == mean (953 first + 40 repair) / 1000 for constant 40 repairs
    times = [i * 0.01 for i in range(500)]
    f = [5.0 + (i % 7) for i in range(500)]; g = [3.0 + (i % 5) for i in range(500)]
    import e29_fleet as F
    copies, plan = F.make_plan(N_SHARDS, 23, rotate=True)
    rr = repairs(3, 500)
    _, b = waves(times, f, g, plan, rr, 1.31, 0.0)
    lhs = sum(b) * 16 * 1.31 / 500
    rhs = sum(N_SHARDS * x + 40 * y for x, y in zip(f, g)) / 1000 / 500
    assert abs(lhs - rhs) < 1e-9, (lhs, rhs)
    # failed-host remap: no dead replica in either wave, repairs go to the surviving owner
    lp = F.lost_host_plan(plan, copies, 0)
    assert all(0 not in row for row in lp) and all(row[s] in copies[s] for row in lp for s in range(N_SHARDS))
    # no duplicate shard in a repair set, ready repairs before a simultaneous arrival (check_waves) already covered
    assert all(len(set(x)) == len(x) for x in rr)
    print("conservation and remap checks passed")
    W = F.work_per_miss()
    lo = json.loads((ROOT / "runs/phase25a/e29/lost/lost.json").read_text())["cells"][0]
    gl = F.lost_cell((46, "A", "A", 7, W[("Q+3/160", "A")], 0))
    assert abs(lo["p99"] - gl["p99"]) < 0.1, (lo["p99"], gl["p99"])
    print("stored E29 lost-host first-stage p99 reproduced", round(gl["p99"], 3))
    return True


def checks():
    checks_stdlib()
    r = reproduce_e29()
    print(json.dumps(r))
    assert r["e2e_ok"] and r["lost_ok"] and r["kernel_vs_cpu_replay_max_s"] < 1e-9, r
    print("e31_replay checks passed")


# ----------------------------------------------------------------------------- registered grids
def scen_mult(T, scen, arm_key="R"):
    m = T["joined_mean_1000"]["R" if arm_key in ("R", "S", "U") else "RQ"]
    return {"C": 1.0, "A": A_W / m, "B": B_W / m}[scen]


def grid(traces, plan):
    T = _traces(traces)
    base = {"traces": traces, "rate": 60.0, "smt": 1.31, "r": 40, "billed": 7, "cache": 0.40, "transfer": "full"}
    arms = [a for a in ("R", "S", "U") if T["arms"].get(a)]
    todo = []
    if plan == "screen":
        for scen in ("C", "A", "B"):
            for a in arms:
                for h in range(46, 61, 2):
                    for sd in (7, 8, 9, 10, 11):
                        todo.append(base | {"arm": a, "hosts": h, "seed": sd, "mult": scen_mult(T, scen), "scenario": scen})
    elif plan == "bridge":
        for sd in (7, 8, 9, 10, 11):
            for h in (46, 54):
                todo.append(base | {"arm": "R", "hosts": h, "seed": sd, "equal_work": True, "scenario": "C"})
                todo.append(base | {"arm": "R", "hosts": h, "seed": sd, "scenario": "C"})
    elif plan.startswith("g:"):
        _, a, h = plan.split(":")
        for g in [round(0.6 + 0.1 * i, 2) for i in range(13)]:
            for sd in (7, 8, 9, 10, 11):
                todo.append(base | {"arm": a, "hosts": int(h), "seed": sd, "g": g, "scenario": "C"})
    elif plan.startswith("gfine:"):                         # gfine:ARM:HOSTS:LO:HI  (by .02, seeds 7-11)
        _, a, h, lo, hi = plan.split(":")
        g = float(lo)
        while g <= float(hi) + 1e-9:
            for sd in (7, 8, 9, 10, 11):
                todo.append(base | {"arm": a, "hosts": int(h), "seed": sd, "g": round(g, 3), "scenario": "C"})
            g += 0.02
    elif plan.startswith("sens:"):                          # one factor at a time at the center, seeds 7-11
        _, a, h, scen = plan.split(":")
        m = scen_mult(T, scen)
        lo = named_losses(int(h))
        for sd in (7, 8, 9, 10, 11):
            b = base | {"arm": a, "hosts": int(h), "seed": sd, "mult": m, "scenario": scen}
            todo += [b | {"r": 0}, b | {"r": 10}, b | {"rep_factor": 2.0}, b | {"busiest": True},
                     b | {"slow_host": lo["hot_bank0"]}, b | {"outside_ms": 5.0}, b | {"outside_ms": 20.0}, b | {"smt": 1.0}, b | {"smt": 1.15}]
    elif plan.startswith("lost:"):                          # the named hosts lost (first-stage and through-judge), seeds 7-11
        _, a, h, scen = plan.split(":")
        lo = named_losses(int(h))
        for key in ("hot_bank0", "hot_bank1", "light"):
            for sd in (7, 8, 9, 10, 11):
                todo.append(base | {"arm": a, "hosts": int(h), "seed": sd, "mult": scen_mult(T, scen), "scenario": scen, "lost": lo[key]})
    elif plan.startswith("stress:"):                        # 30% cache -> 70/s, SMT 1.15, the 2,615 MiB trace, no transfer
        _, a, h, billed = plan.split(":")
        for sd in (7, 8, 9, 10, 11):
            todo.append(base | {"arm": f"{a}2615", "hosts": int(h), "seed": sd, "rate": 70.0, "smt": 1.15, "cache": 0.30,
                                "transfer": "none", "billed": int(billed), "scenario": "C"})
    elif plan.startswith("thr:"):                           # average q/s on a fixed fleet (40% cache: peak misses = 1.2 avg)
        _, a, h, scen, avgs = plan.split(":")
        for avg in [float(x) for x in avgs.split(",")]:
            for sd in (7, 8, 9, 10, 11):
                todo.append(base | {"arm": a, "hosts": int(h), "seed": sd, "rate": round(1.2 * avg, 4), "mult": scen_mult(T, scen),
                                    "scenario": scen})
    elif plan.startswith("screenq:"):                       # Q/160 at a higher load: screenq:ARM:RATE:BILLED:SCEN, hosts 46-60
        _, a, rate, billed, scen = plan.split(":")
        rep = "Q" if a.endswith("Q") else "Q3"
        for h in range(46, 61, 2):
            for sd in (7, 8, 9, 10, 11):
                todo.append(base | {"arm": a, "rep": rep, "hosts": h, "seed": sd, "rate": float(rate), "billed": int(billed),
                                    "mult": scen_mult(T, scen), "scenario": scen})
    elif plan.startswith("bandq:"):                         # bandq:ARM:HOSTS:CENTER:BILLED:SCEN, center +/- 1 by .05, seeds 31001-5
        _, a, h, center, billed, scen = plan.split(":")
        rep = "Q" if a.endswith("Q") else "Q3"
        for i in range(41):
            for sd in (31001, 31002, 31003, 31004, 31005):
                todo.append(base | {"arm": a, "rep": rep, "hosts": int(h), "seed": sd, "rate": round(float(center) - 1 + i * 0.05, 4),
                                    "billed": int(billed), "mult": scen_mult(T, scen), "scenario": scen})
    elif plan.startswith("band:"):
        _, a, h, scen = plan.split(":")
        for i in range(41):
            for sd in (31001, 31002, 31003, 31004, 31005):
                todo.append(base | {"arm": a, "hosts": int(h), "seed": sd, "rate": round(59 + i * 0.05, 4),
                                    "mult": scen_mult(T, scen), "scenario": scen})
    return todo


def run(traces, out, plan):
    from multiprocessing import Pool
    todo = grid(traces, plan) if not plan.startswith("[") else [json.loads(plan)]
    with Pool(int(__import__("os").environ.get("E31_POOL", "4"))) as pool:
        res = pool.map(cell, todo, chunksize=1)
    Path(out).write_text(json.dumps({"plan": plan, "cells": res}, indent=1))
    for c in res:
        print(c["scenario"], c["arm"], c["hosts"], c["seed"], c["rate"], c.get("g"), round(c["W_core_s"], 3), round(c["p99"], 1),
              round(c["judge_p99"], 1), round(c["max_host_util"], 4), c["passes"], flush=True)


if __name__ == "__main__":
    {"checks": checks, "traces": build_traces, "run": run, "oracle": lambda t: print(oracle(t))}[sys.argv[1]](*sys.argv[2:])
