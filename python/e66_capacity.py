"""28D E66 (REGISTRY-28D.md): the fleet calculation for pure R3 at 50 / 58 / 75 / 100 q/s, separate from E65.

Static stage (this file): bills, placements, every single index-host loss, hottest-owner disk at the upper tick
(E49 owner model: C0 turns, 40 keyed repairs at the Q3 E44 rate, E51 evidence for 160 documents per miss), the exact
break-even first-wave MB per shard-query at 6 GB/s (affine per owner and state, verified by re-evaluation), and static
first-wave CPU. Inputs: the larger of the two cohorts' absolute median MB/request; the measured process ratio applies
to the U first-wave arm term only. A row whose static disk or CPU check fails is a failure without a queue band.

  e66_capacity.py OUT.json [E65.json] [MODE]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e34_replay as E  # noqa: E402
import e49_capacity as C  # noqa: E402
import e49_replay as R  # noqa: E402
import e57_frontier as F  # noqa: E402

ROWS = [("reference", 50, 46, 8), ("bridge", 58, 46, 8), ("milestone", 75, 48, 10), ("primary", 100, 50, 12)]
EXPECT_BILL = {"reference": 26998.11, "bridge": 26998.11, "milestone": 28334.43, "primary": 29670.75}
CACHE, LIMIT = .40, 6.0
REPAIR_Q3 = 0.9843580491          # E44 keyed MB per contact at Q3 (28A frontier R3 repair_MB)
CORES, SMT = 16, 1.31


def need(c, msg):
    if not c:
        raise ValueError(msg)


def states(H, f, r, z=F.EVID_MB, repairs=40):
    """Hottest-owner MB per parent for no loss and each single loss (C0, exact E49 placement)."""
    pl = C.placement(H)
    need(pl is not None and len(pl) == 953, f"placement {H}")
    out = []
    for lost in [None] + list(range(H)):
        plan = E.schedules(H, lost)["C0"]
        C.check_plan(plan, pl, lost, H)
        load = C.owner_load(plan, pl, lost, f, r, z, repairs, 160)
        out.append((lost, load))
    return out


def disk(H, q, f, r, gbps=LIMIT, cache=CACHE, repairs=40):
    up = round(2 * q * (1 - cache) + 1, 4)
    st = states(H, f, r, repairs=repairs)
    rows = []
    for lost, load in st:
        h = max(load, key=load.get)
        rows.append({"loss": lost, "owner": h, "MB_per_parent": load[h], "upper_GB_s": load[h] * up / 1000})
    worst = max(rows[1:], key=lambda x: x["upper_GB_s"])
    return {"upper_rate": up, "healthy_GB_s": rows[0]["upper_GB_s"], "worst_GB_s": worst["upper_GB_s"], "worst_loss": worst["loss"],
            "worst_owner": worst["owner"], "fits": max(x["upper_GB_s"] for x in rows) <= gbps, "states": len(rows)}


def break_even(H, q, r, gbps=LIMIT, cache=CACHE, repairs=40):
    """Largest first-wave MB per shard-query keeping every owner in every state <= gbps at the upper tick (affine solve)."""
    up = round(2 * q * (1 - cache) + 1, 4)
    cap = gbps * 1000 / up                       # MB per parent
    s0, s1 = states(H, 0.0, r, repairs=repairs), states(H, 1.0, r, repairs=repairs)
    best, arg = float("inf"), None
    for (lost, l0), (_, l1) in zip(s0, s1):
        for h in set(l0) | set(l1):
            a, b = l1.get(h, 0.0) - l0.get(h, 0.0), l0.get(h, 0.0)
            if b > cap:
                return {"break_even_MB": None, "infeasible_fixed": {"loss": lost, "owner": h, "fixed_MB": b, "cap_MB": cap}}
            if a > 0 and (cap - b) / a < best:
                best, arg = (cap - b) / a, (lost, h)
    chk = disk(H, q, best, r, gbps, cache, repairs)
    need(abs(chk["worst_GB_s"] - gbps) < 1e-6 or abs(chk["healthy_GB_s"] - gbps) < 1e-6 or chk["worst_GB_s"] <= gbps + 1e-6, "solver check")
    return {"break_even_MB": best, "binding": {"loss": arg[0], "owner": arg[1]}, "recheck_worst_GB_s": chk["worst_GB_s"], "recheck_fits": chk["fits"]}


def cpu(H, q, ratio, cache=CACHE):
    """Static hottest-owner first-wave CPU utilization (historical SMT 1.31 and matched views), arm term x ratio."""
    lam = 2 * q * (1 - cache)
    out = {}
    rows = C.rows_for(q, "Q3", H, cache, schedules=("C0",), f_kind="served", z_mb=F.EVID_MB)
    for state, key in (("healthy", "C0 | lost None"), ("worst_loss", "C0 | worst")):
        a = rows[key]["a_first"]
        for view, smt, mf in (("historical", SMT, 1.0), ("matched", 1.0, 0.6864301388087396), ("conservative", 1.0, None)):
            arm = F.U3_ARM_MS * ratio * (mf if mf else 0.6864301388087396)
            rest = F.POL_AN_MS * (mf if mf else 1.0)
            for tick, l in (("center", lam), ("upper", lam + 1)):
                out[f"{state} {view} {tick}"] = l * a * (arm + rest) / (CORES * 1000 * smt)
    return out


def main(out, e65=None, mode=None):
    a = json.loads((ROOT / "runs/phase28a/frontier.json").read_text())["disk"]["58"]
    meas, load = a["R3"]["first_MB"], a["R3_load"]["first_MB"]
    # reproduce the archived 28A rows exactly
    rep = {"R3_measure": disk(46, 58, meas, REPAIR_Q3)["worst_GB_s"], "R3_load": disk(46, 58, load, REPAIR_Q3)["worst_GB_s"]}
    need(abs(rep["R3_measure"] - a["R3"]["worst"]) < 1e-9 and abs(rep["R3_load"] - a["R3_load"]["worst"]) < 1e-9, f"28A reproduction {rep}")
    bills = {name: R.bill(q, H, G) for name, q, H, G in ROWS}
    for k, v in bills.items():
        need(abs(v - EXPECT_BILL[k]) < .005, f"bill {k} {v}")
    inputs = {"B": {"MB": max(meas, load), "process_ratio": 1.0, "source": "E58 R3, larger cohort median (load 3.98501)"}}
    if e65:
        E65 = json.loads(Path(e65).read_text())
        for m in ("B", "C", "R", "D", "F"):
            co = E65["cohorts"]
            mb = max(co[c][m]["absolute"]["read"] for c in ("measure", "load"))
            pr = 1.0 if m == "B" else max(co[c][m]["ratio"]["process"] for c in ("measure", "load"))
            inputs[f"E65-{m}"] = {"MB": mb, "process_ratio": pr, "source": "E65 absolute median MB (larger cohort), higher process ratio"}
    res = {"reproduction_28A": rep, "bills": bills, "per_million": {k: v / (2.592 * q) for (k, q, _, _), v in zip(ROWS, bills.values())},
           "qps_per_1000": {k: q / (v / 1000) for (k, q, _, _), v in zip(ROWS, bills.values())}, "rows": {}}
    for name, q, H, G in ROWS:
        row = {"q": q, "hosts": H, "billed_judges": G, "bill": bills[name], "placement_ok": C.placement(H) is not None,
               "break_even": break_even(H, q, REPAIR_Q3), "inputs": {}}
        for k, v in inputs.items():
            d = disk(H, q, v["MB"], REPAIR_Q3)
            c = cpu(H, q, v["process_ratio"])
            row["inputs"][k] = {"MB": v["MB"], "disk": d, "cpu": c, "cpu_max": max(c.values()),
                                "static_pass": d["fits"] and max(c.values()) < 1}
        res["rows"][name] = row
    p, m = res["rows"]["primary"], res["rows"]["milestone"]
    res["forecasts"] = {"D16": p["break_even"]["break_even_MB"], "D17": m["break_even"]["break_even_MB"],
                        "D18": p["inputs"]["B"]["disk"]["worst_GB_s"]}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"reproduction": rep, "forecasts": res["forecasts"],
                      "static": {n: {k: (round(v["disk"]["worst_GB_s"], 3), round(v["cpu_max"], 3), v["static_pass"]) for k, v in r["inputs"].items()}
                                 for n, r in res["rows"].items()},
                      "break_even": {n: r["break_even"].get("break_even_MB") for n, r in res["rows"].items()}}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
