"""28A. The same E57 owner and CPU models driven by E58 observations.

E44 keyed coefficients are a proxy, not reads measured by the served first wave.
All static rows use the same 953-shard layout and the same 46+8 bill.
"""
from pathlib import Path

from e58_account import collect, dump, read, require

ROOT = Path(__file__).resolve().parents[1]
POLICY = {"I0": "Q", "R3": "Q3"}


def repairs(root):
    old = read(ROOT / "runs/phase27a/e44-summary.json")
    cost = {a: old["probe_" + p]["median_mb_per_nonempty"] for a, p in POLICY.items()}
    result = {"MB_per_nonempty": cost, "stress_contacts": 40, "shards": 953,
              "stress_MB_per_parent": {a: 40*x for a, x in cost.items()},
              "interpretation": "One served shard per parent. Local probe contacts measured, MB modeled from E44. "
                                "Global contact count is unobserved. Charge forty for the 953-shard scenario."}
    for co, n in (("measure", 1000), ("load", 2000)):
        g = {}
        for arm in POLICY:
            au = read(root / f"audit-{co}-{arm}.json")
            strata = au["probe_strata"]
            require(au["requests"] == n and len(strata) == 4 and all(
                total == n//4 and 0 <= count <= total and count <= ranges <= 64*count
                for total, count, ranges in strata), "repair strata")
            require([sum(x[k] for x in strata) for k in (1, 2)] == [au["contacts"][0], au["ranges"][0]], "probe sums")
            row = {"local_retries": au["retries"], "probe_strata_1_4_16_open": strata}
            for i, name in enumerate(("probe", "local160")):
                nc, nr = au["contacts"][i], au["ranges"][i]
                require(0 <= nc <= n and nc <= nr <= 64*nc, "repair counts")
                row[name+"_contacts"] = nc/n
                row[name+"_ranges"] = nr/n
                coeff = cost[arm] if i == 0 else old["local_"+POLICY[arm]]["median_mb_per_nonempty"]
                row[name+"_MB"] = (nc/n)*coeff
            g[arm] = row
        g["probe_delta"] = g["I0"]["probe_contacts"] - g["R3"]["probe_contacts"]
        result[co] = g
    return result


def disk_rows(costs, rep):
    """Exact E49 placement. Enumerate all possible single losses, regardless of queue panel."""
    import e49_capacity as C
    import e57_frontier as F
    import e34_replay as E
    pl = C.placement(46)
    require(len(pl) == 953, "placement")
    out = {"limit_GB_s": 6.0, "cache": .4, "owners": 46, "evidence_MB": F.EVID_MB}
    for q in (50, 58):
        upper = round(2*q*.60+1, 4)
        rows = {}
        for case, arm, key, co in (("R3", "R3", "R3", "measure"), ("I0", "I0", "I0", "measure"),
                                    ("I0_Q3_repair", "I0", "R3", "measure"), ("I0_load", "I0", "I0", "load"),
                                    ("R3_load", "R3", "R3", "load")):
            f = costs[co][arm+"_MB"]
            r = rep["MB_per_nonempty"][key]
            states = []
            for lost in [None] + list(range(46)):
                plan = E.schedules(46, lost)["C0"]
                C.check_plan(plan, pl, lost, 46)
                load = C.owner_load(plan, pl, lost, f, r, F.EVID_MB, 40, 160)
                h = max(load, key=load.get)
                states.append({"loss": lost, "host": h, "MB": load[h], "upper": load[h]*upper/1000})
            worst = max(states[1:], key=lambda x: x["upper"])
            rows[case] = {"first_MB": f, "repair_MB": r, "upper_rate": upper, "healthy": states[0]["upper"],
                          "worst": worst["upper"], "worst_loss": worst["loss"], "worst_owner": worst["host"],
                          "worst_center": worst["MB"]*(upper-1)/1000, "fits": max(x["upper"] for x in states) <= 6,
                          "nominal_states": [states[i+1] for i in (0, 10, 23)], "all_states": len(states)}
        out[str(q)] = rows
    return out


def frontier(output, root):
    import e57_frontier as F
    costs = collect(root)
    require(costs["correctness"]["pass"] and not costs["invalid"], "served inputs invalid")
    rep = repairs(root)
    storage = F.storage()
    price = F.prices()
    require(price["reproduce"], "price anchor")
    cpu = {k: v for k, v in F.cpu({"I0":costs["measure"]["process"]}).items()
           if k.startswith(("50 Q3 40%", "58 Q3 40%")) and "C0" in k}
    require(len(cpu) == 6, "static CPU coverage")
    result = {"e59": rep, "prices":price, "storage":storage, "cpu_static":cpu, "disk":disk_rows(costs, rep),
              "e58_pass":costs["pass"], "fleet_change":False, "dollars_saved":0,
              "status":"Analytical placement using observed served bytes. E44 coefficients and disk capacity assumed. "
                       "Run e57_screen.py --band separately for the queue gates."}
    dump(output, result)
    print("wrote", output, flush=True)
