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


COUNTS = {"t2kval": 400, "dev": 6980, "dl19": 43, "dl20": 54}


def v_heldout(d):
    """Recompute the I0 qualification and descriptive screens from the published aggregates."""
    S = d["sets"]
    for st, n in COUNTS.items():
        if st in S:
            need(S[st]["queries"] == n, f"stale split or count {st}")
    D = lambda st, k: S[st]["diffs"][k]
    hit = S["dev"]["positive_hit_rate"]
    e = json.loads((P / "e54-B.json").read_text())
    import e54_account as A
    q = {"prices pass (E54 job B)": A.cost27c("I0", e["groups"]),
         "dev I0-R3 >= -.002": D("dev", "I0-R3")["mean"] >= -.002, "dev L(I0-R3) = p2.5 >= -.005": D("dev", "I0-R3")["pct"][0] >= -.005,
         "DL19 I0-R3 >= -.005": D("dl19", "I0-R3")["mean"] >= -.005, "DL20 I0-R3 >= -.005": D("dl20", "I0-R3")["mean"] >= -.005,
         "dev positive-hit loss vs R3 <= .005": hit["R3"] - hit["I0"] <= .005,
         "dev I0-R0 >= +.005": D("dev", "I0-R0")["mean"] >= .005, "dev L(I0-R0) > 0": D("dev", "I0-R0")["pct"][0] > 0}
    need(q == d["qualification_I0"]["checks"] and d["qualification_I0"]["pass"] == all(q.values()), "I0 qualification")
    for st in S:
        m = S[st]["mean"]
        for k, v in S[st]["diffs"].items():
            x, y = k.split("-")
            need(abs(v["mean"] - (m[x] - m[y])) < 1e-12, f"difference {st} {k}")
            need(v["wins"] + v["ties"] + v["losses"] == S[st]["queries"], f"w/t/l {st} {k}")
    par = d["descriptive"]["own-ranker parity |I0-H| <= .010"]["checks"]
    need(par == {"dev": abs(D("dev", "I0-H")["mean"]) <= .010, "DL19": abs(D("dl19", "I0-H")["mean"]) <= .010,
                 "DL20": abs(D("dl20", "I0-H")["mean"]) <= .010}, "parity screen")
    return True


def v_t2kval(d):
    D, h = d["diffs"], d["positive_hit_rate"]
    g = {"vs_R3_ge_-.010": D["I0-R3"]["mean"] >= -.010, "vs_R0_ge_0": D["I0-R0"]["mean"] >= 0,
         "pos_hit_loss_vs_R3_le_.010": h["R3"] - h["I0"] <= .010}
    need(g == d["gates"]["I0"]["checks"] and d["allowed_forward"] == (["I0"] if all(g.values()) else []), "t2kval gate")
    need(d["queries"] == 400 and all(v["reproduces"] for v in d["anchors_26A"].values()), "t2kval anchors")
    need(d["eligible_in"] == ["I0"], "t2kval arms")
    return True


def v_elig(d):
    import e54_account as A
    for b, arm, f in (("Q3", "I3", "e54-A.json"), ("Q", "I0", "e54-B.json")):
        e = json.loads((P / f).read_text())
        x = d["budgets"][b]
        need(x["items"][f"E54 job {'A' if arm == 'I3' else 'B'} price gate"] == A.cost27c(arm, e["groups"]), f"price {arm}")
        need(x["items"][f"E54 job {'A' if arm == 'I3' else 'B'} 104.9M correctness check"] == e["check"]["clean"], f"check {arm}")
        need(x["eligible"] == all(v is True for v in x["items"].values()) and x["eligible"] == (not x["blockers"]), f"eligible {arm}")
        need(e["meta"]["model_fnv64"] == d["models"]["I-full"]["fnv64"] == e["check"]["model_fnv64"], f"stale active-model hash {arm}")
    need(d["eligible"] == [a for b, a in (("Q3", "I3"), ("Q", "I0")) if d["budgets"][b]["eligible"]], "eligible list")
    return True


def v_freeze(d):
    for st, e in d["sets"].items():
        need(e["validate"]["pass"] and e["validate"]["max_abs_logit_delta"] <= 1e-4, f"cache validation {st}")
        need(e["validate"]["identical_top10_lists"] == e["validate"]["lists"], f"top tens {st}")
        need(all(v is True for k, v in e["natural_shortage"].items() if k.startswith("Q")), f"shortage {st}")
        for a, h in e["head_stats"].items():
            need(h["identity_fail"] == h["domain_mismatch"] == h["duplicate_ext"] == 0, f"heads {st} {a}")
        if e["route_stats"] is not None:
            need(e["route_stats"]["budget_mismatch_vs_archive"] == 0, f"mismatched actual budget {st}")
    return True


def v_frontier(d):
    st = d["storage"]["rows"]
    for H in (46, 48, 50, 60, 62):
        a, b = st.get(f"{H} | without sidecar"), st.get(f"{H} | sidecar on each lexical copy")
        need(a is not None and b is not None, f"price row missing the sidecar ({H})")
        need(b["max_used_TB"] > a["max_used_TB"], f"sidecar not charged ({H})")
    need(d["prices"]["reproduce"], "price anchors")
    need(d["fleet_change"].startswith("none"), "fleet change claimed")
    B = json.loads((P / "e54-B.json").read_text())
    need(abs(d["forecast_27C-F34"] - 3.89 * B["aggregate"]["measure"]["io"]) < 1e-12, "F34")
    for k, v in d["disk_static"].items():
        need(v["repair x1"]["C0 | worst"]["need_GB_s_upper"] > v["repair x1"]["C0 | worst"]["need_GB_s"], f"upper tick {k}")
        need(v["keyed repair x2"]["C0 | worst"]["need_GB_s_upper"] >= v["repair x1"]["C0 | worst"]["need_GB_s_upper"], f"repair stress {k}")
    return True


def v_inputs(path):
    lines = [l for l in Path(path).read_text().splitlines() if l.strip()]
    need(len(lines) > 0, "empty input manifest")
    for l in lines:
        if l.startswith("size-mtime "):          # the 1 GB passage store: size and mtime instead of a full hash
            need(len(l.split()) == 4, "malformed size-mtime line")
            continue
        h, _, name = l.partition("  ")
        need(len(h) == 64 and all(c in "0123456789abcdef" for c in h) and name, "malformed input manifest line")
    return True


VALIDATORS = {"e53-gates.json": v_gates, "e53-train-judge.json": v_train, "e56-disk.json": v_disk, "e53-parity.json": v_parity,
              "e54-A.json": v_e54, "e54-B.json": v_e54, "e55-heldout.json": v_heldout, "e55-t2kval.json": v_t2kval,
              "eligibility.json": v_elig, "e55-freeze.json": v_freeze, "e57-frontier.json": v_frontier}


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
    more = [("stale active-model hash", "eligibility.json", lambda d: d["models"]["I-full"].__setitem__("fnv64", "0" * 16)),
            ("suppressed failed price gate", "eligibility.json", lambda d: d["budgets"]["Q3"]["items"].__setitem__("E54 job A price gate", True)),
            ("corrupted served-hit check", "eligibility.json", lambda d: d["budgets"]["Q"]["items"].__setitem__("E54 job B 104.9M correctness check", False)),
            ("stale split", "e55-heldout.json", lambda d: d["sets"]["dev"].__setitem__("queries", 400)),
            ("qualification flipped", "e55-heldout.json", lambda d: d["qualification_I0"]["checks"].__setitem__("dev L(I0-R0) > 0", False)),
            ("changed held-out difference", "e55-heldout.json", lambda d: d["sets"]["dl19"]["diffs"]["I0-R3"].__setitem__("mean", .05)),
            ("mismatched actual budget", "e55-freeze.json", lambda d: d["sets"]["dev"]["route_stats"].__setitem__("budget_mismatch_vs_archive", 1)),
            ("failed cache validation", "e55-freeze.json", lambda d: d["sets"]["dl20"]["validate"].__setitem__("max_abs_logit_delta", 1e-3)),
            ("price row missing the sidecar", "e57-frontier.json", lambda d: d["storage"]["rows"].pop("46 | sidecar on each lexical copy")),
            ("t2kval anchor changed", "e55-t2kval.json", lambda d: d["anchors_26A"]["C"].__setitem__("reproduces", False))]
    for name, f, mut in more:
        if not (P / f).exists():
            continue
        d = copy.deepcopy(json.loads((P / f).read_text()))
        mut(d)
        try:
            VALIDATORS[f](d)
            out[name] = False
        except (ValueError, KeyError):
            out[name] = True
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        e = Path(t) / "inputs.sha"
        e.write_text("")
        try:
            v_inputs(e)
            out["empty input manifest"] = False
        except ValueError:
            out["empty input manifest"] = True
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
    zz = copy.deepcopy(z)
    zz["measure"][4] = dict(zz["measure"][3])
    out["duplicated timing cell"] = not A.cost27c("I0", zz)
    return out


def main():
    res = {}
    for f, v in VALIDATORS.items():
        if (P / f).exists():
            res[f] = v(json.loads((P / f).read_text()))
    res["inputs.sha"] = v_inputs(P / "inputs.sha")
    m = mutations()
    ok = all(res.values()) and all(m.values())
    print(json.dumps({"validators": res, "mutations_caught": m, "ok": ok}))
    if not ok:
        sys.exit(1)
    return ok


if __name__ == "__main__":
    main()
