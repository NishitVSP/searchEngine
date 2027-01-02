"""Round 29 E84 (REGISTRY-29.md): operating margin by one-at-a-time sensitivities on the primary five cells
(upper tick, historical CPU, worst fixed loss, one judge down, seeds 49101-49105), the recalibration variant, the
optional circular block bootstrap, and the 100 q/s necessary-condition decomposition. A sensitivity is a panel,
not a confirmed fleet point.

  e84_margin.py panel BIN E84BIN BRANCHJSON OUT.json     fixed-dispatch and recalibration panels for one branch
  e84_margin.py q100 OUT.json                             analytic decomposition (integer price search)
"""
import json
import math
import os
import random
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e83_grid as G  # noqa: E402
import e83_replay as E  # noqa: E402

SEEDS = (49101, 49102, 49103, 49104, 49105)


def blocks_sorted(pairs, size=128):
    bl = [pairs[i:i + size] for i in range(0, len(pairs), size)]
    order = sorted(range(len(bl)), key=lambda i: (-sum(o + h for o, h in bl[i]) / len(bl[i]), i))
    return [x for i in order for x in bl[i]]


def bootstrap(pairs, draws=20, size=128, seed=84021):
    rng = random.Random(seed)
    n = len(pairs)
    out = []
    for _ in range(draws):
        s = []
        while len(s) < n:
            st = rng.randrange(n)
            s += [pairs[(st + k) % n] for k in range(size)]
        out.append(s[:n])
    return out


def variants():
    v = [{"name": "base"}]
    v += [{"name": f"disk_{bw}", "disk": {"bw": float(bw)}} for bw in (4500, 5000, 5250, 5500, 5750, 6000, 6250)]
    v += [{"name": f"f_x{x}", "disk": {"f_scale": x}} for x in (.95, 1.0, 1.05, 1.10, 1.20)]
    v += [{"name": f"cache_{int(c * 100)}", "cache": c} for c in (.30, .35, .40)]
    v += [{"name": "corr_matched", "disk": {"corr": "positive"}}, {"name": "corr_permuted", "disk": {"corr": "permuted"}}]
    v += [{"name": f"scv_{k}", "scv": k} for k in (1, 4, 7)]
    v += [{"name": f"timing_seed_{i}", "single": i} for i in range(3)]
    v += [{"name": "timing_rotate_997", "rotate": 997}, {"name": "timing_blocks128_desc", "blocks": True}]
    v += [{"name": f"timing_plus_{ms}ms", "add_ns": int(ms * 1e6)} for ms in (.25, 1, 3)]
    v += [{"name": "service_sampled_evidence", "disk": {"mode": 2}}, {"name": "service_repair_x2", "disk": {"r_scale": 2.0}},
          {"name": "service_no_judge_transfer", "transfer": "none"}, {"name": "service_overlap_loss_25pct", "overlap_loss": True}]
    v += [{"name": "combined", "cache": .35, "disk": {"f_scale": 1.05, "bw": 5500.0}, "add_ns": 250_000}]
    v += [{"name": "receipt_residual", "resid": True}]
    v += [{"name": "coordinator_all_additive", "coord_extra": True}]
    return v


def panel_jobs(br, var, binp, binp84, pairs_override=None):
    import queue25a as QA
    r = G.row_of(br["row"])
    H, Gp, q = r["H"], br["G"], r["q"]
    streams = G.timing_streams(br.get("timing_row", br["row"]), br["plan"], br.get("timing_policy", br["policy"]), br["S"], br["source"])
    pairs, label = G.pick_stream(streams, br["worst"], br["policy"], br["S"])
    if pairs_override is not None:
        pairs = pairs_override
    if "single" in var:
        L = len(pairs) // 3
        pairs = pairs[var["single"] * L:(var["single"] + 1) * L]
    if var.get("blocks"):
        pairs = blocks_sorted(pairs)
    resid = None
    if var.get("resid"):
        rk = label.split()[0] + ":residual"
        resid = streams.get(rk)
        if resid is None:
            raise ValueError("no residual stream for this timing source")
    plan = E.make_plan(br["plan"], H, br["worst"])
    S = var.get("S", br["S"])
    B = S // 3
    jobs = []
    for sd in SEEDS:
        spec = E.spec_for(br["row"], "historical", br["worst"], 1, sd) if br["row"] in E.ROWS else G._spec_extra(br["row"], "historical", br["worst"], 1, sd)
        cache = var.get("cache", .40)
        if cache != .40:
            rate = round(2 * q * (1 - cache) + 1, 4)
            spec |= {"rate": rate, "cache": cache, "workers_fixed": QA.workers_at(rate, cache)}
        if "disk" in var:
            spec["disk"] = dict(spec["disk"]) | var["disk"]
        for k in ("transfer", "scv", "overlap_loss"):
            if k in var:
                spec[k] = var[k]
        if var.get("coord_extra"):
            cost = json.loads((ROOT / "runs/phase29/e82-cost.json").read_text())["rows"]
            key = {"D75b": "D75b-" + br["plan"], "D50_467": "D50_467"}.get(br["row"], br["row"])
            c = cost[key]
            spec["coord_extra_ms"] = (c["fanout_process_cpu_us_per_miss"] + c["issuer_cpu_us_per_miss"]) / 1000.0
        off = E.offset_for(sd, len(pairs)) + var.get("rotate", 0)
        jobs.append({"binp": binp84 if var.get("overlap_loss") else binp, "spec": spec, "plan": plan, "policy": br["policy"], "S": S, "B": B, "pairs": pairs,
                     "offset": off % len(pairs), "actives": (Gp - 1,), "scratch": os.environ["E73_SCRATCH"], "label": var["name"], "add_ns": var.get("add_ns", 0), "resid": resid})
    return jobs, label


def excluded(br, var):
    """Aggregate conservation and gate stability before any replay (the failed inequality is reported)."""
    import e71_grid as E71
    import e83_capacity as C
    r = G.row_of(br["row"])
    q, H = r["q"], r["H"]
    cache = Fr(str(var.get("cache", .40)))
    lam = 2 * Fr(q) * (1 - cache) + 1
    dk = var.get("disk") or {}
    bw = Fr(str(dk.get("bw", 6000.0)))
    rr = C.R_MB * Fr(str(dk.get("r_scale", 1.0)))
    f = C.F_MB[r["input"]] * Fr(str(dk.get("f_scale", 1.0)))
    W = 953 * f + 40 * rr + 160 * C.Z_MB
    agg = lam * W / (H - 1)
    if agg > bw:
        return f"conservation: lambda W / (H - 1) = {float(agg):.1f} MB/s > {float(bw):.0f} MB/s"
    return None


def run_panel(binp, binp84, br, out):
    t0 = time.time()
    res = {"branch": br, "fixed": {}, "recalibration": {}}
    for var in variants():
        why = excluded(br, var)
        if why:
            res["fixed"][var["name"]] = {"excluded": why, "pass": 0, "of": 5, "kind": "aggregate necessary condition"}
            continue
        jobs, label = panel_jobs(br, var, binp, binp84)
        cells = E.run_pool(jobs)
        res["fixed"][var["name"]] = {"pass": sum(c["passes_e76"] for c in cells), "of": len(cells), "p99_s": [c["p99"] / 1e3 for c in cells],
                                     "median_p99_s": sorted(c["p99"] for c in cells)[2] / 1e3, "judge_s": max(c["judge_p99"] for c in cells) / 1e3,
                                     "gate_util": max(c["gate_util"] for c in cells), "kind": "queue simulation", "timing": label}
        print(br["name"], var["name"], res["fixed"][var["name"]]["pass"], round(res["fixed"][var["name"]]["median_p99_s"], 3), flush=True)
    import e83_capacity as C
    r = G.row_of(br["row"])
    for name, bw, fx in (("recal_5000", 5000.0, 1.0), ("recal_5500", 5500.0, 1.0), ("recal_6000", 6000.0, 1.0), ("recal_f110", 6000.0, 1.10)):
        f = C.F_MB[r["input"]] * Fr(str(fx))
        w = C.s_plan(br["plan"], r["H"], f)["w_max_MB"]
        S = math.ceil(Fr(10**9) * Fr(102, 100) * Fr(str(w)) / Fr(str(bw)))
        var = {"name": name, "disk": {"bw": bw, "f_scale": fx}, "S": S}
        why = excluded(br, var)
        streams = G.timing_streams(br.get("timing_row", br["row"]), br["plan"], br.get("timing_policy", br["policy"]), br["S"], br["source"])
        pairs, _ = G.pick_stream(streams, br["worst"], br["policy"], br["S"])
        util = r["upper_miss"] * E.interval_ns(br["policy"], S, S // 3, pairs) / 1e9
        if why or util >= 1:
            res["recalibration"][name] = {"excluded": why or f"gate load {util:.4f} >= 1", "S_ns": S}
            continue
        jobs, _ = panel_jobs(br, var, binp, binp84)
        cells = E.run_pool(jobs)
        res["recalibration"][name] = {"S_ns": S, "gate_load": util, "pass": sum(c["passes_e76"] for c in cells), "of": 5,
                                      "median_p99_s": sorted(c["p99"] for c in cells)[2] / 1e3, "transfer": "transport deltas held from the 6 GB/s capture"}
    fixed = res["fixed"]
    bws = [4500, 5000, 5250, 5500, 5750, 6000, 6250]
    ok = [fixed[f"disk_{b}"]["pass"] == 5 for b in bws]
    res["bandwidth"] = {"first_all_pass_GB_s": next((b / 1000 for b, o in zip(bws, ok) if o), None),
                        "preceding_failure_GB_s": next((bws[i - 1] / 1000 for i, o in enumerate(ok) if o and i > 0 and not ok[i - 1]), None),
                        "reversals": sum(1 for i in range(1, len(ok)) if ok[i - 1] and not ok[i])}
    res["elapsed_s"] = time.time() - t0
    E.atomic_write(out, res)


def q100(out):
    """W(f) = 953 f + 40 r + 160 z; lambda W <= (H-1) R; f_max; integer search over (H, G) under $30,000."""
    import e83_capacity as C
    import e71_grid as E71
    r, z = C.R_MB, C.Z_MB
    R = Fr(6000)
    lam = Fr(121)          # 100 q/s, cache 40%, upper tick
    f = C.F_MB["D32"]
    W = 953 * f + 40 * r + 160 * z
    gm = json.loads((ROOT / "runs/phase28h/e71-analytic.json").read_text())["gpu_mean_s"]
    gmin = E71.g_min(100, max(gm["trace"], gm["cohort"]))
    rows = []
    for H in range(40, 80, 2):
        for Gp in range(gmin, 16):
            cents = C.bill_cents(H, Gp)
            if cents >= 3_000_000:
                continue
            need = lam * W / (H - 1)
            fmax = ((H - 1) * R / lam - 40 * r - 160 * z) / 953
            rows.append({"H": H, "G": Gp, "cents": cents, "need_MB_s_per_survivor": float(need), "f_max_MB": float(fmax), "byte_cut_needed": float(1 - fmax / f),
                         "bandwidth_needed_MB_s": float(need), "conservation_ok": need <= R})
    best = max(rows, key=lambda x: (x["H"], -x["cents"])) if rows else None
    res = {"W_MB_per_parent": float(W), "lambda_upper": 121, "gpu_min": gmin, "H52": next((x for x in rows if x["H"] == 52 and x["G"] == max(y["G"] for y in rows if y["H"] == 52)), None),
           "largest_H_under_30k": best, "any_feasible": any(x["conservation_ok"] for x in rows), "rows": rows,
           "note": "aggregate necessary condition under perfect balancing; no tail margin, guard, judge or CPU constraint included"}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("W_MB_per_parent", "gpu_min", "H52", "largest_H_under_30k", "any_feasible")}))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "panel":
        run_panel(sys.argv[2], sys.argv[3], json.loads(Path(sys.argv[4]).read_text()), sys.argv[5])
    elif c == "q100":
        q100(sys.argv[2])
    else:
        raise SystemExit(__doc__)
