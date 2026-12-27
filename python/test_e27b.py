"""27B checks (standard library only): the committed aggregates recomputed and negative mutations that must fail.

  python3 python/test_e27b.py            validators on runs/phase27b + mutations; prints a JSON verdict
Validators raise ValueError on any inconsistency; each mutation copies a committed document, corrupts one field and
expects the validator to refuse it.
"""
import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase27b"
sys.path.insert(0, str(ROOT / "python"))


def need(c, msg):
    if not c:
        raise ValueError(msg)


def v_oof(d):
    den = d["denominator_missing_H"]
    need(den == 47252, "denominator")
    for a, g in d["G"].items():
        need(abs(g - d["net_hits"][a] / den) < 1e-12, f"G {a}")
    need(all(v == 0 for v in d["size_changes"].values()), "an arm changed a realized domain size")
    g1 = {"G_I_ge_.300": d["G"]["I"] >= .300, "p5_gt_0": d["bootstrap"]["G"]["I"][1] > 0,
          "folds_positive_ge_4": sum(x > 0 for x in d["folds"]["I"]) >= 4, "fallback_le_1pct": d["fallback_groups"] <= 224,
          "top10_loss_le_.002": d["top10_delta_vs_R"]["I"] >= -.002, "local1_loss_le_.002": d["local1_delta_vs_R"]["I"] >= -.002}
    need(g1 == d["gate1"]["checks"] and d["gate1"]["pass"] == all(g1.values()), "gate 1 recomputation")
    c = d["contrasts"]
    g2 = {"I-M_ge_.030": c["I-M"]["point"] >= .030 and c["I-M"]["ci"][1] > 0,
          "I-W_ge_.015": c["I-W"]["point"] >= .015 and c["I-W"]["ci"][1] > 0}
    need(g2 == d["gate2"]["checks"] and d["gate2"]["pass"] == (all(g1.values()) and all(g2.values())), "gate 2 recomputation")
    need(abs(c["I-W"]["point"] - (d["G"]["I"] - d["G"]["W"])) < 1e-12, "contrast I-W")
    for a in ("M", "W", "I"):
        gr = d["gross_vs_R"][a]
        need(gr["gained"] - gr["lost"] == d["net_hits"][a], f"gross {a}")
    return True


def v_gate3(d):
    s = d["stat"]
    need(s["offline_overlap"] == s["replay_overlap"] and s["identity_mismatch"] == 0 and s["domain_mismatch"] == 0, "identity")
    pb = d["positive_bearing_queries"]
    need(d["net_vs_R"] == pb["I"] - pb["R"] and d["C_net_vs_R"] == pb["C"] - pb["R"], "net counts")
    need(d["gain_loss_vs_R"][0] - d["gain_loss_vs_R"][1] == d["net_vs_R"], "gain - loss")
    g = {"net_pos_bearing_ge_10": d["net_vs_R"] >= 10, "ge_C": d["net_vs_R"] >= d["C_net_vs_R"],
         "identity": s["identity_mismatch"] == 0 and s["domain_mismatch"] == 0,
         "overlap_not_below_offline": s["replay_overlap"] >= s["offline_overlap"]}
    need(g == d["gate3"]["checks"] and d["gate3"]["pass"] == all(g.values()), "gate 3 recomputation")
    return True


def v_gate4(d):
    need(all(d["reproduces_26A"].values()), "R/C/H do not reproduce 26A")
    m = d["mrr10"]
    need(abs(d["I-R"]["mean"] - (m["I"] - m["R"])) < 1e-12 and abs(d["I-C"]["mean"] - (m["I"] - m["C"])) < 1e-12, "deltas")
    g = {"I-R_ge_.006_and_lower_gt_0": d["I-R"]["mean"] >= .006 and d["I-R"]["p5"] > 0,
         "I-C_ge_.001_and_lower_ge_-.001": d["I-C"]["mean"] >= .001 and d["I-C"]["p5"] >= -.001}
    need(g == d["gate4"]["checks"] and d["gate4"]["pass"] == all(g.values()), "gate 4 recomputation")
    return True


def v_e47(d):
    c = d["capacity"]
    need(c["recompute_max_abs_diff_GB_s"] == 0.0, "capacity recompute")
    need(all(v["matches_C_mode"] == ["C 8x8"] for v in c["quoted_values"].values()), "quoted mode")
    need(c["pass_status_changed_by_label"] == [], "status change")
    need(d["strict"]["all_caught"] and all("pass" in v and v["pass"] == 205 for v in d["strict"]["panels"].values()), "strict panels")
    need(d["traces"]["is_gzip"] and not d["traces"]["loader_reads_it"], "trace finding")
    return True


def slope(xs, ys):
    a = [math.log10(x) for x in xs]
    x0, y0 = sum(a) / len(a), sum(ys) / len(ys)
    return sum((x - x0) * (y - y0) for x, y in zip(a, ys)) / sum((x - x0) ** 2 for x in a)


def v_e52(d):
    xs = [d["mean_window_pages"][str(m)] for m in d["sizes"]]
    delta = [i - r for i, r in zip(d["coverage"]["I"], d["coverage"]["R"])]
    need(all(abs(a - b) < 1e-12 for a, b in zip(delta, d["delta_I_R"])), "delta")
    need(abs(slope(xs, delta) - d["slope_delta_per_decade"]) < 1e-12, "slope")
    for a in ("R", "I"):
        need(abs(slope(xs, d["coverage"][a]) - d["slope_per_decade"][a]) < 1e-12, f"slope {a}")
    st = delta[-1] > 0 and d["slope_delta_per_decade"] >= -.005
    want = "uncertain" if st and d["bootstrap"]["slope_delta_pct"][1] < -.005 else ("holds" if st else "fails")
    need(want == d["stability_screen"], "stability")
    return True


def v_cells(d):
    """An E49 stage file: unique cells, summary pass counts recomputed from the cells."""
    keys = [(c["label"], c["seed"], c["rate"]) for c in d["cells"]]
    need(len(keys) == len(set(keys)), "duplicate cells")
    for c in d["cells"]:
        need(all(isinstance(c[f], (int, float)) and math.isfinite(c[f]) for f in ("p99", "judge_p99", "max_host_util")), "nonfinite")
    for lab, s in d["summary"].items():
        v = [c for c in d["cells"] if c["label"] == lab]
        need(len(v) == s["cells"] and sum(c["passes"] for c in v) == s["pass"], f"summary {lab}")
    return True


def v_price():
    import e49_replay as E
    want = {(46, 8): 26998.11, (46, 9): 27299.19, (46, 10): 27600.27, (46, 11): 27901.35, (46, 12): 28202.43, (48, 8): 27732.27}
    for (h, b), v in want.items():
        need(abs(E.bill(50, h, b) - v) < 0.005, f"price {h}+{b}")
    need(abs(E.bill(75, 46, 9) - 27299.19) < .005 and abs(E.bill(100, 60, 12) - 33341.55) < .005, "anchors")
    return True


def load(name):
    return json.loads((P / name).read_text())


VALIDATORS = {"e48-oof.json": v_oof, "e48-gate3.json": v_gate3, "e48-gate4.json": v_gate4, "e47-audit.json": v_e47,
              "e52-scale.json": v_e52}


def mutations():
    out = {}
    cases = [
        ("G tampered", "e48-oof.json", lambda d: d["G"].__setitem__("I", d["G"]["I"] + .01)),
        ("suppressed failed gate", "e48-oof.json", lambda d: (d["gate1"]["checks"].__setitem__("G_I_ge_.300", False))),
        ("size change hidden", "e48-oof.json", lambda d: d["size_changes"].__setitem__("I", 3)),
        ("spoofed exactness count", "e48-gate3.json", lambda d: d["stat"].__setitem__("replay_overlap", d["stat"]["replay_overlap"] + 1)),
        ("net count tampered", "e48-gate3.json", lambda d: d.__setitem__("net_vs_R", d["net_vs_R"] + 5)),
        ("gate 4 flag flipped", "e48-gate4.json", lambda d: d["gate4"].__setitem__("pass", not d["gate4"]["pass"])),
        ("reproduction hidden", "e48-gate4.json", lambda d: d["reproduces_26A"].__setitem__("R", False)),
        ("capacity label", "e47-audit.json", lambda d: d["capacity"]["quoted_values"]["75 Q 46+9 | worst single loss"].__setitem__("matches_C_mode", ["no C"])),
        ("slope tampered", "e52-scale.json", lambda d: d.__setitem__("slope_delta_per_decade", d["slope_delta_per_decade"] + .01)),
    ]
    for name, f, mut in cases:
        d = copy.deepcopy(load(f))
        mut(d)
        try:
            VALIDATORS[f](d)
            out[name] = False
        except (ValueError, KeyError):
            out[name] = True
    if (P / "e49-screen75.json").exists():
        d = copy.deepcopy(load("e49-screen75.json"))
        d["cells"].append(dict(d["cells"][0]))
        try:
            v_cells(d)
            out["duplicate anonymous cell"] = False
        except ValueError:
            out["duplicate anonymous cell"] = True
    import e49_replay as E
    real = E.bill
    E.bill = lambda q, h, b: real(q, h, b) + 0.18
    try:
        v_price()
        out["wrong price"] = False
    except ValueError:
        out["wrong price"] = True
    finally:
        E.bill = real
    return out


def main():
    res = {}
    for f, v in VALIDATORS.items():
        if (P / f).exists():
            res[f] = v(load(f))
    for f in sorted(P.glob("e49-*.json")):
        d = json.loads(f.read_text())
        if "cells" in d and "summary" in d:
            res[f.name] = v_cells(d)
    res["price"] = v_price()
    m = mutations()
    ok = all(res.values()) and all(m.values())
    print(json.dumps({"validators": res, "mutations_caught": m, "ok": ok}))
    if not ok:
        sys.exit(1)
    return ok


if __name__ == "__main__":
    main()
