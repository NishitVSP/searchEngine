"""27C checks (standard library only): the committed aggregates recomputed, and negative mutations that must fail.

  python3 python/test_e27c.py
"""
import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase27c"
sys.path.insert(0, str(ROOT / "python"))


def need(c, msg):
    if not c:
        raise ValueError(msg)


def v_gates(d):
    for b in ("Q3", "Q"):
        x = d["budgets"][b]
        for a, g in x["G"].items():
            need(abs(g - x["net_hits"][a] / x["denominator"]) < 1e-12, f"G {b} {a}")
        need(all(v == 0 for v in x["size_changes"].values()), "size change")
        cov = x["coverage_global_rank"]
        g1 = {"G_I_ge_.300": x["G"]["I"] >= .300, "p5_gt_0": x["bootstrap"]["I"][1] > 0, "folds_positive_ge_4": sum(f > 0 for f in x["folds"]["I"]) >= 4,
              "fallback_le_1pct": True, "top10_loss_le_.002": cov["I"]["10"] - cov["R"]["10"] >= -.002,
              "local1_loss_le_.002": x["local_rank1"]["I"] - x["local_rank1"]["R"] >= -.002}
        need(g1 == x["screen"]["checks"] and x["screen"]["pass"] == all(g1.values()), f"screen {b}")
        c = x["contrasts"]
        g2 = {"I-M_ge_.030": c["I-M"]["point"] >= .030 and c["I-M"]["ci"][1] > 0, "I-W_ge_.015": c["I-W"]["point"] >= .015 and c["I-W"]["ci"][1] > 0}
        need(g2 == x["mechanism"]["checks"], f"mechanism {b}")
        need(abs(c["I-W"]["point"] - (x["G"]["I"] - x["G"]["W"])) < 1e-12, "contrast")
    need(d["budgets"]["Q3"]["denominator"] == 47252 and d["budgets"]["Q"]["denominator"] == 64034, "denominators")
    need(d["budgets"]["Q3"]["visits"] == 322971 and d["budgets"]["Q"]["visits"] == 255792, "visits")
    i0 = d["I0_vs_R3_coverage"]
    need(i0["gate_ge_.010_p5_gt_0"] == (i0["point"] >= .010 and i0["ci"][1] > 0), "I0 coverage gate")
    need(abs(d["forecasts"]["27C-F01"] - d["budgets"]["Q3"]["G"]["I"]) < 1e-15, "F01")
    return True


def v_train(d):
    D, pb = d["diffs"], d["positive_bearing"]
    g = {"I3": {"net_pos_ge_10": pb["I3"] - pb["R3"] >= 10, "ge_C_count": pb["I3"] >= pb["C"],
                "mrr_ge_.006_p5_gt_0": D["I3-R3"]["mean"] >= .006 and D["I3-R3"]["pct"][1] > 0,
                "vs_C_ge_.001_p5_ge_-.001": D["I3-C"]["mean"] >= .001 and D["I3-C"]["pct"][1] >= -.001},
         "I0": {"pos_ge_R3": pb["I0"] >= pb["R3"], "mrr_vs_R3_ge_-.003": D["I0-R3"]["mean"] >= -.003}}
    for k, v in g.items():
        need(v == d["gates"][k]["checks"] and d["gates"][k]["pass"] == all(v.values()), f"training gate {k}")
    m = d["mean"]
    need(abs(D["I3-R3"]["mean"] - (m["I3"] - m["R3"])) < 1e-12, "delta")
    need(abs(m["R3"] - 0.3356145833333333) < 1e-12 and abs(m["C"] - 0.34169692460317463) < 1e-12, "training controls")
    return True


def v_disk(d):
    for k, v in d["rows"].items():
        n = 0
        for s in v["seeds"]:
            lim = s["parents"] - math.ceil(.99 * s["parents"])
            need(s["p99_limit"] == lim and s["rules_out_p99_le_1s"] == (s["late_lower_bound"] > lim), f"certificate {k}")
            need(sum(w["late"] for w in s["selected"]) <= s["late_lower_bound"], "selected windows exceed the bound")
            n += s["rules_out_p99_le_1s"]
        need(n == v["seeds_ruling_out"], f"seed count {k}")
    import e56_disk as E
    need(E.cover_bound(4, [(0, 2, [3, 3]), (1, 3, [4, 1]), (2, 4, [1, 2])]) == 5, "disjoint cover")
    return True


def v_parity(d):
    for b in ("Q3", "Q"):
        x = d[b]
        need(x["same_keys"] and not x["mismatch_cells_by_column"] and x["max_ulp"] == 0, f"parity {b}")
        need(x["rust"]["fast_summary_mismatch"] == x["rust"]["fast_count_mismatch"] == x["rust"]["fast_row_mismatch"] == 0, "fast")
    for k, v in d.items():
        if k.startswith("predict"):
            need(all(m["max_abs"] <= 1e-10 and m["same_permutation"] for m in v.values()), k)
    return True


def v_e54(d):
    import e54_account as A
    need(A.cost27c(d["arm"], d["groups"]) == d["price_gate"], "price gate recomputation")
    for g, rows in d["groups"].items():
        for r in rows:
            if r["valid"]:
                need(abs(r["io"] - r["I"]["read_mb"] / r["ref"]["read_mb"]) < 1e-12 and r["ref"]["read_mb"] > 0, "read ratio")
    return True


VALIDATORS = {"e53-gates.json": v_gates, "e53-train-judge.json": v_train, "e56-disk.json": v_disk, "e53-parity.json": v_parity,
              "e54-A.json": v_e54, "e54-B.json": v_e54}


def mutations():
    out = {}
    cases = [("G tampered", "e53-gates.json", lambda d: d["budgets"]["Q"]["G"].__setitem__("I", .5)),
             ("suppressed failed screen", "e53-gates.json", lambda d: d["budgets"]["Q3"]["screen"]["checks"].__setitem__("p5_gt_0", False)),
             ("wrong budget denominators", "e53-gates.json", lambda d: d["budgets"].__setitem__("Q", d["budgets"]["Q3"])),
             ("training control changed", "e53-train-judge.json", lambda d: d["mean"].__setitem__("R3", .34)),
             ("gate flag flipped", "e53-train-judge.json", lambda d: d["gates"]["I0"].__setitem__("pass", not d["gates"]["I0"]["pass"])),
             ("certificate flag flipped", "e56-disk.json", lambda d: d["rows"]["75 Q | C0 lost 0"]["seeds"][2].__setitem__("rules_out_p99_le_1s", False)),
             ("double-counted windows", "e56-disk.json", lambda d: d["rows"]["58 Q+3 | spread lost 0"]["seeds"][0]["selected"].append({"late": 10 ** 6})),
             ("parity mismatch hidden", "e53-parity.json", lambda d: d["Q"].__setitem__("max_ulp", 1))]
    for name, f, mut in cases:
        if not (P / f).exists():
            continue
        d = copy.deepcopy(json.loads((P / f).read_text()))
        mut(d)
        try:
            VALIDATORS[f](d)
            out[name] = False
        except (ValueError, KeyError):
            out[name] = True
    import e54_account as A
    z = {s: [dict(id=i + 1, valid=True, paid=.85, rust=.85, io=.9, p99=1.0) for i in range(n)] for s, n in (("measure", 5), ("load", 2))}
    zz = copy.deepcopy(z)
    zz["load"][0]["io"] = 0.0
    out["false zero disk reads"] = not A.cost27c("I0", zz)
    zz = copy.deepcopy(z)
    zz["measure"].pop()
    out["missing timing cell"] = not A.cost27c("I0", zz)
    zz = copy.deepcopy(z)
    for r in zz["measure"]:
        r["paid"] = 1 / r["paid"]
    out["swapped numerator and denominator"] = not A.cost27c("I0", zz)
    return out


def main():
    res = {}
    for f, v in VALIDATORS.items():
        if (P / f).exists():
            res[f] = v(json.loads((P / f).read_text()))
    m = mutations()
    ok = all(res.values()) and all(m.values())
    print(json.dumps({"validators": res, "mutations_caught": m, "ok": ok}))
    if not ok:
        sys.exit(1)
    return ok


if __name__ == "__main__":
    main()
