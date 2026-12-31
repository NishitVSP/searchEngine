"""28H E71 (REGISTRY-28H.md): what can the purchased machines possibly carry? Analytical conservation bounds, the
price envelope, the minimum stable judge count, and the registered (q, H, G) grid screen on the job-4 32 KiB input.

  e71_grid.py analytic OUT.json        bounds, envelope, one-assumption sensitivities (regression arithmetic, no endpoint)
  e71_grid.py static OUT.json          the fixed grid: price, aggregate bound, judge minimum, placement, E66 disk, CPU
  e71_grid.py screen STATIC.json OUT BIN   the deterministic screen tree (bounds, standalone guard, E34 endpoints)
  e71_grid.py confirm Q H G OUTDIR         the complete 28E band for the frozen pair
  e71_grid.py test

Conditional capacity model: the unchanged all-shards architecture (every cache miss reaches all 953 logical shards),
40 keyed Q3 repairs and 160 evidence documents per miss, 40% result cache, 6 GB/s per host, one index host unavailable,
the 27A cost vintage, the upper tick lambda = 2 q (1 - c) + 1 misses/s. Decimal MB and GB. Not a statement about web
search in general.
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

N = 953
F_D32 = "2.937204736"                 # runs/phase28f/scenario-d32.json first_wave_MB (string: exact decimal)
R_Q3 = "0.9843580491"                 # E44 keyed MB per repair contact at Q3
Z_MB = "0.0033273695320745866"        # E51 evidence MB per document
CACHE = Fr(2, 5)
B_MBPS = 6000
QS = (75, 80, 85, 90, 95, 100)
HS = (46, 48, 50, 52, 54, 56, 58, 60)
GS = tuple(range(8, 14))
PRICE_CENTS = 3_000_000
PRICE75_CENTS = 2_850_000
SCENARIOS = {"treatment_d32": F_D32, "historical_jobs12": "3.597444096", "calibrated_d128": "3.834343424",
             "adverse_job3": "7.219605504"}


def lam(q, c=CACHE, upper=True):
    return 2 * Fr(q) * (1 - c) + (1 if upper else 0)


def W(f, r=R_Q3, z=Z_MB, repairs=40, docs=160):
    return N * Fr(f) + repairs * Fr(r) + docs * Fr(z)


def bill_cents(H, G):
    """27A vintage, integer cents: 770379 + 36708 H + 30108 G (checked against e49_replay.bill at every q breakpoint)."""
    return 770379 + 36708 * H + 30108 * G


def h_min(q, f, upper=True, first_only=False):
    w = N * Fr(f) if first_only else W(f)
    return 1 + math.ceil(lam(q, upper=upper) * w / B_MBPS)


def f_max(H, q):
    return ((H - 1) * Fr(B_MBPS) / lam(q) - 40 * Fr(R_Q3) - 160 * Fr(Z_MB)) / N


def gpu_means():
    """Mean per-parent judge GPU seconds: the 25B replay trace (E34 bands) and the standalone 25A guard cohort."""
    import e31_replay as ER
    import queue25a as QA
    import gzip
    T = json.loads(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    tr = [sum(p) / 1e3 for p in T["gpu_ms"]]
    co = [sum(c[2]) / 1e3 for c in QA.cohort(160, "full")]
    return {"trace": sum(tr) / len(tr), "trace_n": len(tr), "cohort": sum(co) / len(co), "cohort_n": len(co)}


def g_min(q, mean_s, upper=True):
    """Smallest billed judges with one unavailable and strict stability: active A > lambda E[s], billed = A + 1."""
    x = lam(q, upper=upper) * Fr(mean_s)
    a = math.floor(x) + 1                 # strict: A = lambda E[s] exactly is unstable
    return a + 1


def bill_check():
    import e49_replay as R
    out = []
    for q in (50, 60, 61, 75, 76, 80, 100):
        for H in (46, 50, 60):
            for G in (8, 12, 13):
                a, b = R.bill(q, H, G), bill_cents(H, G) / 100
                if abs(a - b) > .005:
                    raise ValueError(f"bill formula {q} {H} {G} {a} {b}")
                out.append([q, H, G, a])
    return out


def analytic(out):
    import e10_cost
    g = gpu_means()
    f = Fr(F_D32)
    res = {"inputs": {"f_MB": F_D32, "r_MB": R_Q3, "z_MB": Z_MB, "cache": "0.4", "B_MB_s": B_MBPS},
           "bill_checks": len(bill_check()), "routers": {q: e10_cost.quote(q, 0.911, cache=.4)["routers"] for q in (50, 58, 60, 65) + QS}}
    w = W(f)
    res["q100"] = {"W_MB": float(w), "lambda": float(lam(100)), "lambdaW_GB_s": float(lam(100) * w / 1000),
                   "H_min_one_loss": h_min(100, f), "H_min_two_equal_banks": h_min(100, f) + h_min(100, f) % 2,
                   "first_wave_only_GB_s": float(lam(100) * N * f / 1000), "H_min_first_only": h_min(100, f, first_only=True),
                   "f_max_50": float(f_max(50, 100)), "bill_60_2": bill_cents(60, 2) / 100, "bill_58_4": bill_cents(58, 4) / 100}
    res["gpu_mean_s"] = g
    res["g_min"] = {q: {"trace": g_min(q, g["trace"]), "cohort": g_min(q, g["cohort"]),
                        "lambda_E_trace": float(lam(q) * Fr(g["trace"])), "lambda_E_cohort": float(lam(q) * Fr(g["cohort"]))} for q in (50, 58, 60, 65) + QS}
    gm = max(res["g_min"][100]["trace"], res["g_min"][100]["cohort"])
    hm = h_min(100, f, first_only=True)
    res["q100"]["relaxed_cheapest"] = {"H": hm, "G": gm, "bill": bill_cents(hm, gm) / 100, "under_30k": bill_cents(hm, gm) < PRICE_CENTS}
    # one assumption at a time, at 100 q/s on 50+12 (all other inputs fixed)
    H, G, q = 50, 12, 100
    need_W = (H - 1) * Fr(B_MBPS) / lam(q)
    res["q100_50_12_one_at_a_time"] = {
        "f_needed_MB_perfect_balance": float(f_max(H, q)), "byte_reduction_first_wave": float(1 - f_max(H, q) / f),
        "bandwidth_needed_MB_s_perfect": float(lam(q) * w / (H - 1)),
        "hosts_needed_perfect": h_min(q, f),
        "cache_needed": float(1 - ((H - 1) * Fr(B_MBPS) / w - 1) / (2 * q)),
        "identical_fraction_removable_needed": float(1 - (need_W - 40 * Fr(R_Q3) - 160 * Fr(Z_MB)) / (N * f)),
        "contact_equivalent_note": "fraction of identical first-wave shard requests that would have to be removed under perfect balancing; no routing method is claimed to achieve it"}
    # price envelope: every (H, G) below $30k and the largest q its aggregate bound permits
    env = []
    for H in range(40, 70):
        for G in range(2, 20):
            c = bill_cents(H, G)
            if c >= PRICE_CENTS:
                continue
            qa = ((H - 1) * Fr(B_MBPS) / w - 1) / (2 * (1 - CACHE))        # aggregate bound at the upper tick
            qg = max(Fr(0), ((G - 1) / Fr(max(g["trace"], g["cohort"])) - 1) / (2 * (1 - CACHE)))
            env.append({"H": H, "G": G, "bill": c / 100, "q_disk_bound": float(qa), "q_gpu_bound": float(qg), "q_bound": float(min(qa, qg))})
    best = max(env, key=lambda x: (x["q_bound"], -x["bill"]))
    res["envelope"] = {"pairs": len(env), "best": best, "note": "relaxed: perfect balancing, strict mean stability; not a feasibility claim"}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("q100", "q100_50_12_one_at_a_time")} | {"envelope_best": best, "gmin100": res["g_min"][100]}, indent=1))
    return res


def static_row(q, H, G, f, ratio, gm, disk_memo, cpu_memo):
    import e66_capacity as C
    import e49_capacity as P
    row = {"q": q, "H": H, "G": G, "bill_cents": bill_cents(H, G)}
    cap = PRICE75_CENTS if q == 75 else PRICE_CENTS
    row["price_ok"] = row["bill_cents"] < cap
    row["aggregate_ok"] = lam(q) * W(f) / (H - 1) <= B_MBPS
    row["aggregate_GB_s"] = float(lam(q) * W(f) / (H - 1) / 1000)
    row["gpu_ok"] = G >= gm
    row["placement_ok"] = P.placement(H) is not None
    row["cheap_ok"] = row["price_ok"] and row["aggregate_ok"] and row["gpu_ok"] and row["placement_ok"]
    if row["price_ok"] and row["placement_ok"]:          # static disk and CPU are G-independent; memoized by (H, q)
        if (H, q) not in disk_memo:
            disk_memo[(H, q)] = C.disk(H, q, float(f), C.REPAIR_Q3)
            cpu_memo[(H, q)] = max(C.cpu(H, q, ratio).values())
        d = disk_memo[(H, q)]
        row |= {"disk_worst_GB_s": d["worst_GB_s"], "disk_healthy_GB_s": d["healthy_GB_s"], "worst_loss": d["worst_loss"],
                "disk_ok": d["fits"], "states": d["states"], "cpu_max": cpu_memo[(H, q)], "cpu_ok": cpu_memo[(H, q)] < 1}
        row["static_ok"] = row["price_ok"] and row["placement_ok"] and row["disk_ok"] and row["cpu_ok"]
        row["eligible"] = row["cheap_ok"] and row["static_ok"]
    else:
        row |= {"static_ok": False, "eligible": False}
    return row


def static(out, scenario="treatment_d32"):
    f = Fr(SCENARIOS[scenario])
    ratio = 0.8371938116641807
    g = gpu_means()
    rows, dm, cm = [], {}, {}
    for q in QS:
        gm = max(g_min(q, g["trace"]), g_min(q, g["cohort"]))
        for H in HS:
            for G in GS:
                rows.append(static_row(q, H, G, f, ratio, gm, dm, cm) | {"g_min": gm})
    st = [r for r in rows if r["static_ok"]]
    res = {"scenario": scenario, "f_MB": SCENARIOS[scenario], "rows": rows, "disk_evaluations": len(dm),
           "static_highest_q": max((r["q"] for r in st), default=0),
           "eligible_highest_q": max((r["q"] for r in rows if r["eligible"]), default=0)}
    r80 = next(r for r in rows if (r["q"], r["H"], r["G"]) == (80, 50, 12))
    res["q80_50_12_worst_GB_s"] = r80.get("disk_worst_GB_s")
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"static_highest_q": res["static_highest_q"], "eligible_highest_q": res["eligible_highest_q"],
                      "q80_50_12": r80.get("disk_worst_GB_s"),
                      "eligible": [(r["q"], r["H"], r["G"], r["bill_cents"] / 100) for r in rows if r["eligible"]]}, indent=0))
    return res


# ----------------------------------------------------------------------------- the screen tree (WSL)
def bound_screen(H, q, f, binpath, scratch, worst):
    """Archived float E56 (all arrivals) and E72 (scored suffix), centre and upper tick, healthy and named losses."""
    import e72_bound as X
    states = [None] + sorted({0, 10, 23, worst})
    rows, ok = [], True
    for up in (False, True):
        for lost in states:
            for sd in X.SEEDS:
                r = X.state(q, H, lost, sd, f, up, binpath, scratch, f"e71 {q} {H} lost {lost} {up}", variants=("suffix",), first_only=False)
                s = r["suffix"]
                rec = {"tick": "upper" if up else "center", "lost": lost, "seed": sd, "e72": s["e72"], "allowed": s["allowed"],
                       "e72_excludes": s["excludes"], "e56_matched": s["e56_matched"], "archived_e56": r["archived_e56"]["bound"],
                       "archived_limit": r["archived_e56"]["limit"], "archived_excludes": r["archived_e56"]["excludes"], "witness_ok": s["witness_ok"]}
                rows.append(rec)
                if rec["e72_excludes"] or rec["archived_excludes"] or not rec["witness_ok"]:
                    ok = False
                    return {"pass": False, "rows": rows, "first_fail": rec}
    return {"pass": ok, "rows": rows}


def e34_endpoints(q, H, G, worst, traces):
    import e49_replay as R
    lam = round(2 * q * .6, 4)
    cells = []
    for active in (G, G - 1):
        for view in ("historical", "matched"):
            b = R.base(traces, "Q3", q, .40, G, view) | {"hosts": H, "arm_ratio": 0.8371938116641807, "active": active}
            for lost in [None] + sorted({0, 10, 23, worst}):
                bb = b | ({"lost": lost, "schedule": "C0"} if lost is not None else {})
                for i in (-1, 0, 1):
                    for sd in (49101, 49102, 49103, 49104, 49105):
                        cells.append(bb | {"seed": sd, "rate": round(lam + i, 4), "label": f"e71 {q} {H}+{G} {view} active {active} lost {lost}"})
    res = R.run_cells(cells)
    for c, sp in zip(res, cells):
        c["active"] = sp["active"]
        if not isinstance(c["active"], int) or c["active"] not in (G, G - 1):
            raise ValueError("active judge field")
    fails = [c for c in res if not c["passes"]]
    return {"pass": not fails, "cells": len(res), "fails": len(fails), "worst_p99_ms": max(c["p99"] for c in res),
            "worst_judge_ms": max(c["judge_p99"] for c in res), "max_util": max(c["max_host_util"] for c in res),
            "first_fail": ({k: fails[0].get(k) for k in ("label", "seed", "rate", "active", "p99", "judge_p99", "max_host_util", "rho_gpu")} if fails else None)}


def screen(static_json, out, binpath):
    import gzip
    import hashlib
    import os
    from multiprocessing import Pool
    import queue25a as QA
    scratch = os.environ.get("E72_SCRATCH", "/tmp")
    tr = Path(scratch) / "traces.json"
    if not tr.exists():
        tr.write_bytes(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    st = json.loads(Path(static_json).read_text())
    f = st["f_MB"]
    rows = st["rows"]
    p = Path(out)
    res = json.loads(p.read_text()) if p.exists() else {"static": static_json, "pairs": {}, "bound_memo": {}, "guard_memo": {}, "unscreened": []}

    def save():
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, indent=1) + "\n", newline="\n")
        tmp.replace(p)

    plan = []
    for q in (100, 95, 90, 85, 80):
        el = order([r for r in rows if r["q"] == q and r["eligible"]])
        plan += [(q, r) for r in el[:3]]
        res["unscreened"] += [[q, r["H"], r["G"]] for r in el[3:] if [q, r["H"], r["G"]] not in res["unscreened"]]
    anchor = next(r for r in rows if (r["q"], r["H"], r["G"]) == (75, 48, 10))
    cheaper = [r for r in order([r for r in rows if r["q"] == 75 and r["eligible"]]) if r["bill_cents"] < anchor["bill_cents"]][:3]
    plan += [(75, r) for r in cheaper] + [(75, anchor)]
    r5210 = next(r for r in rows if (r["q"], r["H"], r["G"]) == (80, 52, 10))
    with Pool(2) as pool:
        memo = QA.Memo(pool)

        def guard(q, G):
            k = f"{q} {G}"
            if k not in res["guard_memo"]:
                ok, fail, cells = QA.guard(memo, 160, "full", round(2 * q * .6, 4), G, 0.40)
                res["guard_memo"][k] = {"pass": ok, "first_fail": fail, "cells": len(cells), "max_p99_ms": max(c[2] for c in cells)}
                save()
            return res["guard_memo"][k]

        if r5210["cheap_ok"] and r5210["static_ok"]:
            res["h04"] = {"triggered": True} | guard(80, 10)
        else:
            res["h04"] = {"triggered": False, "cheap_ok": r5210["cheap_ok"], "static_ok": r5210["static_ok"]}
        save()
        for q, r in plan:
            key = f"{q} {r['H']}+{r['G']}"
            if key in res["pairs"] and res["pairs"][key].get("done"):
                continue
            pr = {"q": q, "H": r["H"], "G": r["G"], "bill": r["bill_cents"] / 100, "eligible": r["eligible"], "stages": {}}
            if not r["eligible"]:
                pr |= {"pass": False, "failed_at": "static", "done": True}
                res["pairs"][key] = pr
                save()
                continue
            bk = f"{r['H']} {q}"
            if bk not in res["bound_memo"]:
                res["bound_memo"][bk] = bound_screen(r["H"], q, f, binpath, scratch, r["worst_loss"])
                save()
            b = res["bound_memo"][bk]
            pr["stages"]["bounds"] = {"pass": b["pass"], "first_fail": b.get("first_fail")}
            if not b["pass"]:
                pr |= {"pass": False, "failed_at": "bounds", "done": True}
            else:
                g = guard(q, r["G"])
                pr["stages"]["guard"] = g
                if not g["pass"]:
                    pr |= {"pass": False, "failed_at": "guard", "done": True}
                else:
                    e = e34_endpoints(q, r["H"], r["G"], r["worst_loss"], str(tr))
                    pr["stages"]["e34"] = e
                    pr |= {"pass": e["pass"], "failed_at": None if e["pass"] else "e34", "done": True}
            res["pairs"][key] = pr
            save()
            print(key, pr["pass"], pr.get("failed_at"), flush=True)
    passing = [v for v in res["pairs"].values() if v.get("pass")]
    res["screen_highest_q"] = max((v["q"] for v in passing), default=0)
    if passing:
        top = res["screen_highest_q"]
        at_top = sorted([v for v in passing if v["q"] == top], key=lambda v: (v["bill"], v["H"]))
        res["frozen"] = [at_top[0]["q"], at_top[0]["H"], at_top[0]["G"]]
        alt = at_top[1:2]
        if not alt:
            lower = sorted({v["q"] for v in passing if v["q"] < top}, reverse=True)
            if lower:
                alt = sorted([v for v in passing if v["q"] == lower[0]], key=lambda v: (v["bill"], v["H"]))[:1]
        res["alternate"] = [alt[0]["q"], alt[0]["H"], alt[0]["G"]] if alt else None
    res["complete"] = all(v.get("done") for v in res["pairs"].values())
    save()
    man = p.with_name(p.stem + "-manifest.sha256")
    if man.exists():
        raise SystemExit("screen manifest already written (write-once)")
    man.write_text(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n", newline="\n")
    print(json.dumps({k: res.get(k) for k in ("screen_highest_q", "frozen", "alternate", "h04", "complete")}))


def confirm(q, H, G, outdir):
    """The complete 28E band on treatment_d32 with typed active fields (e28e_coverage protocol)."""
    import hashlib
    import gzip
    import e28e_coverage as V
    import e49_replay as R
    q, H, G = int(q), int(H), int(G)
    Path(outdir).mkdir(parents=True, exist_ok=True)
    tr = Path(outdir) / "traces.json"
    if not tr.exists():
        tr.write_bytes(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    inp = json.loads((ROOT / "runs/phase28f/scenario-d32.json").read_text())["frontier_inputs"]
    cells, losses, worst = V.cells_for(inp["process_ratio"], inp["first_wave_MB"], q, H, G, str(tr))
    states = 2 * 2 * (1 + len(losses))
    assert len(cells) == 205 * states
    cfg = hashlib.sha256(json.dumps([{k: v for k, v in c.items() if k != "traces"} for c in cells], sort_keys=True).encode()).hexdigest()
    res = R.run_cells(cells)
    for c, sp in zip(res, cells):
        c["active"] = sp["active"]
        c["requested_rate"] = sp["rate"]
        if not isinstance(c["active"], int) or c["active"] not in (G, G - 1) or c["seed"] != sp["seed"] or c["rate"] != sp["rate"]:
            raise ValueError("cell identity")
    uniq = len({(c["label"], c["seed"], c["rate"]) for c in res}) == len(res)
    s = R.save(outdir, f"e71-{q}-{H}-{G}", res, {"q": q, "hosts": H, "billed": G, "losses": losses, "static_worst_loss": worst, "config_sha256": cfg,
                                                 "traces_sha256": hashlib.sha256(tr.read_bytes()).hexdigest(), "inputs": inp, "seed_tick_unique": uniq})
    ok = all(v["pass"] == v["cells"] for v in s.values()) and uniq and len(res) == 205 * states
    print(json.dumps({"pass_all": ok, "states": len(s), "cells": len(res), "worst_total_s": max(v["worst_p99"] for v in s.values()) / 1e3,
                      "worst_judge_s": max(v["worst_judge_p99"] for v in s.values()) / 1e3}))
    return ok


def order(rows):
    """Deterministic screening order at one q: lower bill, then smaller worst owner load, then smaller H."""
    return sorted(rows, key=lambda r: (r["bill_cents"], r.get("disk_worst_GB_s", 9e9), r["H"]))


def test():
    assert bill_cents(46, 8) == 2699811 and bill_cents(48, 10) == 2833443 and bill_cents(50, 12) == 2967075
    assert bill_cents(52, 10) == 2980275 and bill_cents(60, 2) == 3033075 and bill_cents(58, 4) == 3019875
    f = Fr(F_D32)
    assert abs(float(W(f)) - 2839.063) < 5e-4 and abs(float(lam(100) * W(f)) / 1000 - 343.527) < 5e-4
    assert h_min(100, f) == 59 and h_min(100, f, first_only=True) == 58
    assert abs(float(N * f * lam(100)) / 1000 - 338.698) < 5e-4
    assert abs(float(f_max(50, 100)) - 2.508) < 5e-4
    assert g_min(1, Fr(1)) == 4 and g_min(1, Fr(1, 2)) == 3        # lambda 2.2 x 1 -> A 3; lambda 2.2 x .5 = 1.1 -> A 2
    assert g_min(Fr(5, 6), Fr(1)) == 4                             # lambda = 2 exactly: A = 2 unstable, need 3
    rows = [{"bill_cents": 2, "disk_worst_GB_s": 1, "H": 50}, {"bill_cents": 1, "disk_worst_GB_s": 5, "H": 52},
            {"bill_cents": 2, "disk_worst_GB_s": 1, "H": 48}]
    assert [r["H"] for r in order(rows)] == [52, 48, 50]
    print("e71 tests ok")


if __name__ == "__main__":
    {"analytic": analytic, "static": static, "test": test, "screen": screen, "confirm": confirm}[sys.argv[1]](*sys.argv[2:])
