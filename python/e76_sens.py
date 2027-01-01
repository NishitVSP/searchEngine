"""28J §8 (REGISTRY-28J.md): bounded paired sensitivities, F vs the frozen challenger, never promoted to primary rows.

  e76_sens.py run BIN GATE ROWKEY OUT.json      one row (e.g. "50 46+8 D32"): timing, spatial, demand, burstiness
  e76_sens.py counterfactual BIN GATE OUT.json  M0 and M4: repair disk zero; evidence disk omitted (unpriced)
  e76_sens.py scvcheck                          the SCV generator at v = 4 equals queue25a.common_parents exactly
Cells: historical CPU, static worst loss, one judge unavailable, upper tick, seeds 49101-49105. Simulated.
"""
import json
import os
import sys
import time
from math import log1p, sqrt
from multiprocessing import Pool
from pathlib import Path
from random import Random

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402
import e75_gate as EG  # noqa: E402
import e76_replay as R  # noqa: E402


def common_parents_v(seed, v, max_rate=170.0, seconds=1800):
    """queue25a.common_parents with SCV v: p = (1 + sqrt((v-1)/(v+1)))/2, the same three streams by purpose."""
    mix, exp, req = Random(4 * seed), Random(4 * seed + 1), Random(4 * seed + 2)
    p = (1 + sqrt((v - 1) / (v + 1))) / 2
    elapsed, rows = 0.0, []
    while True:
        z = p if mix.random() < p else 1 - p
        elapsed += -log1p(-exp.random()) / (2 * z)
        if elapsed >= seconds * max_rate:
            return rows
        rows.append((elapsed, req.random()))


def scvcheck():
    import queue25a as QA
    a = QA.common_parents(49101, 170.0)
    b = common_parents_v(49101, 4)
    ok = a == b
    print(json.dumps({"v4_equal": ok, "n": len(a)}))
    return ok


def with_scv(spec, fn):
    """Run fn() with queue25a.master replaced by the SCV-v generator for this spec (restored afterwards)."""
    import queue25a as QA
    v = spec.get("scv")
    if v in (None, 4):
        return fn()
    old = QA.master
    cache = {}
    QA.master = lambda s: cache.setdefault(s, common_parents_v(s, v, QA.MAX_RATE))
    try:
        return fn()
    finally:
        QA.master = old


def perturbed(arm, G, d, elig, oversleep=False, pause=False):
    """Gate with actual shifted history: +1 ms on every tenth grant and/or one 100 ms pause at t = 900 s."""
    u, paused = [], False
    for j, e in enumerate(elig):
        v = e
        if arm == "S" and j:
            v = max(v, u[j - 1] + -(-G // 2))
        elif arm == "K":
            if j:
                v = max(v, u[j - 1])
            if j >= 2:
                v = max(v, u[j - 2] + G)
        elif arm == "T":
            if j:
                v = max(v, u[j - 1] + d)
            if j >= 2:
                v = max(v, u[j - 2] + G)
        if oversleep and j % 10 == 9:
            v += 1_000_000
        if pause and not paused and v >= 900 * EG.NS:
            v += 100_000_000
            paused = True
        u.append(v)
    return u


def jitter(u, seed):
    """Bounded endpoint delivery perturbation (0-1 ms) keeping per-stream order."""
    rng = np.random.default_rng(seed)
    out, prev = [], 0
    for x, j in zip(u, rng.integers(0, 1_000_001, len(u))):
        prev = max(prev, x + int(j))
        out.append(prev)
    return out


def _cell(args):
    binp, gate, spec, arm, G, d, var, scratch, active = args

    def go():
        times = X.inputs(spec)[1]
        if arm == "F" and not var.get("jitter"):
            rel = None
        else:
            a = [EG.to_ns(t) for t in times]
            if arm == "F":
                u = a
            else:
                elig = EG.issuer(a, var.get("svc", EG.ISSUER_NS), var.get("hop", EG.HOP_NS))
                u = perturbed(arm, G, d, elig, var.get("oversleep", False), var.get("pause", False))
            if var.get("jitter"):
                u = jitter(u, spec["seed"])
            rel = [x / EG.NS for x in u]
        T, times2, ids, r = R.index_with(binp, spec, scratch, rel)
        m = R.metrics(spec, T, times2, ids, r, rel, active, R.spacing(arm, G, d))
        m.pop("_lat", None)
        return {"seed": spec["seed"], "arm": arm, "variant": var["name"], "parents": m["parents"]} | {k: m[k] for k in (
            "p50", "p99", "judge_p99", "max_disk_util", "max_host_util", "admit_p99_ms", "passes", "passes_e76", "growing", "admit_growing")}
    return with_scv(spec, go)


VARIANTS = [
    {"name": "base"},
    {"name": "timing_hop_plus_2ms", "hop": EG.HOP_NS + 2_000_000},
    {"name": "timing_issuer_measured_floor50us", "svc": max(EG.ISSUER_NS, 300000)},   # E77: max issuer process CPU per grant (spin included)
    {"name": "timing_one_fewer_coordinator_worker", "workers_delta": -1},
    {"name": "timing_oversleep_1ms_every_10th", "oversleep": True},
    {"name": "timing_pause_100ms_at_900s", "pause": True},
    {"name": "timing_endpoint_jitter_0_1ms", "jitter": True},
    {"name": "spatial_sampled_evidence", "disk": {"mode": 2}},
    {"name": "spatial_corr_positive", "disk": {"corr": "positive"}},
    {"name": "spatial_corr_permuted", "disk": {"corr": "permuted"}},
    {"name": "spatial_f_plus_10pct", "disk": {"f_scale": 1.1}},
    {"name": "demand_cache_30", "cache": .30},
    {"name": "demand_bw_4500", "disk": {"bw": 4500.0}},
    {"name": "demand_repair_x2", "disk": {"r_scale": 2.0}},
    {"name": "demand_no_judge_transfer", "transfer": "none"},
    {"name": "demand_combined", "cache": .30, "disk": {"bw": 4500.0, "r_scale": 2.0}, "transfer": "none"},
    {"name": "burst_scv1", "scv": 1},
    {"name": "burst_scv4", "scv": 4},
    {"name": "burst_scv7", "scv": 7},
]


def spec_variant(tr, q, H, G, scn, sd, var):
    import queue25a as QA
    cache = var.get("cache", .40)
    b = X.base_spec(tr, q, H, G, "historical", R.SC[scn]) | {"seed": sd, "scenario": R.SC[scn]}
    rate = round(2 * q * (1 - cache) + 1, 4)
    b |= {"rate": rate, "cache": cache, "workers_fixed": QA.workers_at(rate, cache) + var.get("workers_delta", 0)}
    wl = X.worst_loss(q, H, R.SC[scn])
    b["lost"] = wl
    if "disk" in var:
        b["disk"] = dict(b["disk"]) | var["disk"]
    if "transfer" in var:
        b["transfer"] = var["transfer"]
    if "scv" in var:
        b["scv"] = var["scv"]
    return b


def excluded(q, H, scn, var):
    """Conservation and stability before any long replay (the failed inequality is reported, the replay skipped)."""
    from fractions import Fraction as Fr
    import e71_grid as E71
    cache = Fr(var.get("cache", .40)).limit_denominator(100)
    lam = 2 * Fr(q) * (1 - cache) + 1
    bw = Fr(int((var.get("disk") or {}).get("bw", 6000.0)))
    r = Fr(E71.R_Q3) * Fr((var.get("disk") or {}).get("r_scale", 1.0)).limit_denominator(10)
    f = Fr(EG.F_MB[scn]) * Fr((var.get("disk") or {}).get("f_scale", 1.0)).limit_denominator(100)
    W = 953 * f + 40 * r + 160 * Fr(E71.Z_MB)
    agg = lam * W / (H - 1)
    if agg > bw:
        return f"conservation: lambda W / (H - 1) = {float(agg):.1f} MB/s > {float(bw):.0f} MB/s"
    Gp, d = R.plan_for(H, scn)
    if lam * (-(-Gp // 2)) >= EG.NS:
        return f"S stability: lambda_upper * ceil(G/2) = {float(lam * (-(-Gp // 2)) / EG.NS):.4f} >= 1"
    return None


def run(binp, gate, rowkey, out, variants=None, arms=("F", "S"), name_filter=None):
    q = int(rowkey.split()[0])
    H, G = (int(x) for x in rowkey.split()[1].split("+"))
    scn = rowkey.split()[2]
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    Gp, d = R.plan_for(H, scn)
    res = {"row": rowkey, "arms": list(arms), "variants": {}}
    jobs = []
    for var in (variants or VARIANTS):
        if name_filter and not any(var["name"].startswith(x) for x in name_filter):
            continue
        ex = excluded(q, H, scn, var)
        if ex:
            res["variants"][var["name"]] = {"excluded": ex}
            continue
        for sd in X.SEEDS:
            for a in arms:
                jobs.append((binp, gate, spec_variant(tr, q, H, G, scn, sd, var), a, Gp, d, var, scratch, G - 1))
    t0 = time.time()
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        cells = pool.map(_cell, jobs, chunksize=1)
    for v in {c["variant"] for c in cells}:
        cs = [c for c in cells if c["variant"] == v]
        row = {}
        for a in arms:
            ca = sorted([c for c in cs if c["arm"] == a], key=lambda c: c["seed"])
            row[a] = {"p99_s": [c["p99"] / 1e3 for c in ca], "judge_s": [c["judge_p99"] / 1e3 for c in ca], "pass": sum(c["passes_e76"] for c in ca),
                      "median_p99_s": float(np.median([c["p99"] for c in ca])) / 1e3, "parents": [c["parents"] for c in ca]}
        if "F" in arms and len(arms) > 1:
            ch = arms[1]
            row[f"{ch}_over_F"] = float(np.median([x / y for x, y in zip(row[ch]["p99_s"], row["F"]["p99_s"])]))
        res["variants"][v] = row
        print(v, {a: (round(row[a]["median_p99_s"], 3), row[a]["pass"]) for a in arms}, flush=True)
    b4, b7 = res["variants"].get("burst_scv4"), res["variants"].get("burst_scv7")
    if b4 and b7 and "S" in b4:
        res["scv7_over_scv4_S"] = float(np.median([x / y for x, y in zip(b7["S"]["p99_s"], b4["S"]["p99_s"])]))
    res["elapsed_s"] = time.time() - t0
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: v for k, v in res.items() if k != "variants"}))


def counterfactual(binp, gate, out):
    scratch = os.environ["E73_SCRATCH"]
    res = {}
    for name in ("M0", "M4"):
        q, H, G, scn = R.ROWS[name]
        vs = [{"name": "base"}, {"name": "cf_repair_disk_zero", "disk": {"r_scale": 0.0}}, {"name": "cf_evidence_disk_omitted", "disk": {"mode": 0}}]
        tmp = Path(scratch) / f"cf-{name}.json"
        run(binp, gate, f"{q} {H}+{G} {scn}", str(tmp), vs)
        res[name] = json.loads(tmp.read_text())
        tmp.unlink()
    res["note"] = "intentionally unrealistic diagnostic controls (repair computation and return barriers kept); never priced rows"
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "scvcheck":
        sys.exit(0 if scvcheck() else 1)
    elif c == "run":
        run(*sys.argv[2:6], name_filter=sys.argv[6].split(",") if len(sys.argv) > 6 else None)
    elif c == "counterfactual":
        counterfactual(*sys.argv[2:5])
    else:
        raise SystemExit(__doc__)
