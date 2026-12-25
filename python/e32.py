"""E32 (25B §5, REGISTRY-25B.md): the conditional burst rule against equal-work controls.

Runs only if Q+3 at 46 hosts fails the 1 s gate in scenario C or A (e31_replay screen) and both Q and Q+3 traces are
valid. The controller is the directive's `policy="age"` inside e31_replay.wave_replay (the oracle itself: global
oldest-admitted age with a feedback delay, Q+3 -> Q at age >= 200 ms, back at <= 75 ms). Controls: static Q..Q+3,
`age1`, the age arm's exact post-warm-up count of Q choices shuffled (Random(seed + 321000 + 100 rep), reps 0-4) and
evenly spaced. All arms share arrivals, qids, repair draws and service. Quality: the mixture (1-p) Q3 + p Q on dev,
DL19-22, and the per-parent replay on the joined dev subset.

  e32.py run TRACES OUT [HOSTS] [SCENARIO]     confirmation seeds 31001-31005, 60/s, feedback 10 ms (+ 0 / 50 ms)
"""
import gzip
import json
import sys
from math import floor
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))

SEEDS = (31001, 31002, 31003, 31004, 31005)


def modes_ms(T, mult, path="R"):
    """ms[mode][cohort index] = (first-wave per-shard ms incl. policy, repair ms); mode 0 = Q, 1 = Q+1, 2 = Q+2, 3 = Q+3.
    Repairs: REP-Q for Q, REP-Q3 for Q+1..Q+3 (Q+1 / Q+2 have no own repair proxy; labelled)."""
    pol, an = T["policy_ms"], T["analysis_ms_per_shard"]
    p = path
    src = {0: (f"{p}Q", "Q"), 1: (f"{p}Q1", "Q3"), 2: (f"{p}Q2", "Q3"), 3: (p, "Q3")}
    out = {}
    for m, (a, r) in src.items():
        A, Rp = T["arms"].get(a), T["repair"].get(r)
        if A is None or Rp is None:
            continue
        out[m] = {i: (mult * (A[i] + pol[i] + an), mult * Rp[i]) for i in range(len(pol))}
    return out


def one(args):
    import numpy as np
    import e29_fleet as F
    import e31_replay as ER
    import queue25a as QA
    traces, hosts, seed, policy, fb, mult, label, path = args
    T = ER._traces(traces)
    ms = modes_ms(T, mult, path)
    n980 = len(T["policy_ms"])
    arr = list(QA.at_rate(QA.master(seed), 60.0, n980))
    times = [a for a, _ in arr]; ids = [i for _, i in arr]
    _, plan = ER._plan(hosts)
    rr = ER.repairs(seed, len(ids), 953, 40)
    done, effort, diag = ER.wave_replay(times, ids, plan, ms, rr, 1.31, 0.0, policy, fb)
    coord = np.array([T["coord_ms"][i] for i in ids]) / 1e3
    oneway = np.array([T["oneway_ms"][i] for i in ids]) / 1e3
    parts = [[x / 1e3 for x in T["gpu_ms"][i]] for i in ids]
    final = F.e2e_join(done, coord, oneway, parts, QA.workers_at(60.0, 0.40), 6)
    tt = np.array(times); cut = len(tt) // 10
    lat = np.sort((final - tt)[cut:] * 1e3)
    judge = np.sort((final - np.array(done))[cut:] * 1e3)
    nr = lambda x, p: float(x[max(0, int(np.ceil(len(x) * p)) - 1)])
    modes = [m for m, _ in diag]
    post = modes[cut:]
    work = [(953 * ms[m][i][0] + 40 * ms[m][i][1]) / 1000 for m, i in zip(modes, ids)]
    util = max(effort) / 1800.0
    lat_u = (final - tt)[cut:] * 1e3
    third = len(lat_u) // 3
    m1, m2 = float(lat_u[third:2 * third].mean()), float(lat_u[2 * third:].mean())
    p99 = nr(lat, .99)
    ok = util < 1 and not (m2 > 2 * max(m1, 1e-9) and m2 > 50) and nr(judge, .99) < 250 and p99 <= 1000
    return {"label": label, "hosts": hosts, "seed": seed, "feedback_ms": fb, "p99": p99, "p50": nr(lat, .5), "judge_p99": nr(judge, .99),
            "max_host_util": util, "passes": bool(ok), "share_Q": post.count(0) / len(post), "count_Q_post": post.count(0),
            "mean_work_core_s": sum(work) / len(work), "modes_post": None if label != "age" else post,
            "qids_post": None if label != "age" else ids[cut:], "parents": len(ids), "cut": cut}


def matched(age_modes_full, cut, seed, rep=None):
    """The age arm's exact post-warm-up count of Q choices: shuffled (rep) or evenly spaced (rep None). Warm-up fixed."""
    post = age_modes_full[cut:]
    count, n = post.count(0), len(post)
    if rep is None:
        lab = [0 if floor((i + 1) * count / n) > floor(i * count / n) else 3 for i in range(n)]
    else:
        lab = [0] * count + [3] * (n - count)
        Random(seed + 321000 + 100 * rep).shuffle(lab)
    return list(age_modes_full[:cut]) + lab


def quality(p):
    """Mixture (1-p) Q3/160 + p Q/160 on dev (MRR@10), DL19-DL22 (nDCG@10), from the 24E per-query files."""
    out = {}
    for s, f in (("dev", "v1/perquery-dev.json.gz"), ("dl19", "v1/perquery-dl19.json.gz"), ("dl20", "v1/perquery-dl20.json.gz"),
                 ("dl21", "v2/perquery-dl21.json.gz"), ("dl22", "v2/perquery-dl22.json.gz")):
        d = json.load(gzip.open(ROOT / "runs/phase24e" / f))
        q3 = sum(d["scores"]["Q3/160"]) / len(d["qids"]); q0 = sum(d["scores"]["Q/160"]) / len(d["qids"])
        out[s] = {"Q3": q3, "Q": q0, "mixture": (1 - p) * q3 + p * q0, "loss": p * (q3 - q0)}
    return out


def run(traces, out, hosts="46", scenario="A", path="U"):
    from multiprocessing import Pool
    import e31_replay as ER
    T = ER._traces(traces)
    mult = ER.scen_mult(T, scenario)
    h = int(hosts)
    base = [(traces, h, s, "age", 0.010, mult, "age", path) for s in SEEDS]
    with Pool(int(__import__("os").environ.get("E31_POOL", "4"))) as pool:
        ages = pool.map(one, base)
        todo = []
        for s, a in zip(SEEDS, ages):
            full = a["modes_post"]
            # rebuild the full mode list: warm-up modes are those the age arm chose (fixed), post as recorded
            todo += [(traces, h, s, "age1", 0.010, mult, "age1", path), (traces, h, s, "age", 0.0, mult, "age-fb0", path),
                     (traces, h, s, "age", 0.050, mult, "age-fb50", path)]
            todo += [(traces, h, s, f"fixed{m}", 0.010, mult, f"fixed{m}", path) for m in (0, 1, 2, 3)]
        rest = pool.map(one, todo)
        # matched controls need the age arm's full action vector: rerun the age arm's diag (deterministic) per seed
        ctrl = []
        for s, a in zip(SEEDS, ages):
            full = full_modes(traces, h, s, mult, path)
            for rep in range(5):
                ctrl.append((traces, h, s, matched(full, a["cut"], s, rep), 0.010, mult, f"shuffle{rep}", path))
            ctrl.append((traces, h, s, matched(full, a["cut"], s, None), 0.010, mult, "even", path))
        ctl = pool.map(one, ctrl)
    for a in ages:
        a.pop("modes_post", None); a.pop("qids_post", None)
    cells = ages + rest + ctl
    for c in cells:
        c.pop("modes_post", None); c.pop("qids_post", None)
    p = sum(a["share_Q"] for a in ages) / len(ages)
    res = {"hosts": h, "scenario": scenario, "path": path, "mult": mult, "cells": cells, "B17_share_Q_mean": p, "quality_mixture": quality(p)}
    mean = lambda lab: sum(c["p99"] for c in cells if c["label"] == lab) / sum(1 for c in cells if c["label"] == lab)
    shuf = sorted(mean(f"shuffle{r}") for r in range(5))[2]
    res["mean_p99"] = {lab: mean(lab) for lab in sorted({c["label"] for c in cells})}
    res["better_matched_control_p99"] = min(shuf, mean("even"))
    res["B18_ratio"] = mean("age") / res["better_matched_control_p99"]
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "cells"}, indent=1))


def full_modes(traces, h, seed, mult, path="U"):
    import e31_replay as ER
    import queue25a as QA
    T = ER._traces(traces)
    ms = modes_ms(T, mult, path)
    arr = list(QA.at_rate(QA.master(seed), 60.0, len(T["policy_ms"])))
    _, plan = ER._plan(h)
    rr = ER.repairs(seed, len(arr), 953, 40)
    _, _, diag = ER.wave_replay([a for a, _ in arr], [i for _, i in arr], plan, ms, rr, 1.31, 0.0, "age", 0.010)
    return [m for m, _ in diag]


if __name__ == "__main__":
    {"run": run}[sys.argv[1]](*sys.argv[2:])
