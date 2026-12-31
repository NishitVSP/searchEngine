"""28H summary (REGISTRY-28H.md, docs/registry-28h.json): reads the committed aggregate outputs of E71, E72 and E73,
derives every forecast endpoint, scores H01-H20 and writes runs/phase28h/summary.json.

  e28h_summary.py [--check]     --check: recompute and compare with the committed summary (no write)
"""
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28h"


def load(name):
    p = P / name
    return json.loads(p.read_text()) if p.exists() else None


def e72_primary(panel):
    rows = [v for k, v in panel["states"].items() if k.startswith("primary | ")]
    if len(rows) != 5:
        raise ValueError("primary seeds")
    return rows


def derive():
    reg = json.loads((ROOT / "docs/registry-28h.json").read_text())
    stat, scr = load("e71-static.json"), load("e71-screen.json")
    tests, panel = load("e72-tests.json"), load("e72-panel.json")
    reg73, prim, prim_bw, scr73 = load("e73-regression.json"), load("e73-primary.json"), load("e73-primary-bw.json"), load("e73-screens.json")
    v = {}
    v["grid.static_highest_q"] = stat["static_highest_q"]
    v["grid.q80_50_12.worst_gbps"] = stat["q80_50_12_worst_GB_s"]
    if scr and scr.get("complete"):
        v["grid.screen_highest_q"] = scr["screen_highest_q"]
        h = scr.get("h04", {})
        v["grid.q80_52_10.judge_pass"] = (1 if h.get("pass") else 0) if h.get("triggered") else "untriggered"
    v["bound.ref_errors"] = tests["ref_errors"]
    pr = e72_primary(panel)
    s = [r["suffix"] for r in pr]
    v["bound.primary.max_levels"] = max(x["max_levels"] for x in s)
    v["bound.primary.median_gain_parents"] = st.median(x["e72"] - x["e56_matched"] for x in s)
    v["bound.primary.excluding_seeds"] = sum(x["excludes"] for x in s)
    v["bound.primary.longest_s"] = max(x["longest_s"] for x in s)
    c100 = [r["suffix"] for k, r in panel["states"].items() if k.startswith("control100 | ")]
    v["bound.control100.excluding_seeds"] = sum(x["excludes"] for x in c100)
    v["coupled.regression_errors"] = reg73["regression_errors"]
    seeds = prim["seeds"]
    cp = [seeds[k]["coupled"] for k in sorted(seeds)]
    cpu = [seeds[k]["cpu_only"] for k in sorted(seeds)]
    v["coupled.primary.median_p99_s"] = st.median(x["p99"] for x in cp) / 1e3
    v["coupled.primary.median_delta_s"] = st.median(a["p99"] - b["p99"] for a, b in zip(cp, cpu)) / 1e3
    v["coupled.primary.max_judge_s"] = max(x["judge_p99"] for x in cp) / 1e3
    v["coupled.primary.failed_seeds"] = sum(not x["passes"] for x in cp)
    v["coupled.primary.positive_corr_delta_s"] = st.median(seeds[k]["corr_positive"]["p99"] - seeds[k]["coupled"]["p99"] for k in seeds) / 1e3
    v["coupled.primary.random_ev_delta_s"] = st.median(seeds[k]["sampled_ev"]["p99"] - seeds[k]["coupled"]["p99"] for k in seeds) / 1e3
    v["coupled.primary.at4500_failed"] = sum(not seeds[k]["bw4500"]["passes"] for k in seeds)
    if scr73:
        o = [c for c in scr73["cells"] if c["point"] == "orig50_hist" and c["coupled"]]
        if len(o) == 120:
            v["coupled.orig50.screen_worst_s"] = max(c["p99"] for c in o) / 1e3
            v["coupled.orig50.screen_pass"] = int(all(c["passes"] for c in o))
    rows, tally = [], {"evaluated": 0, "held": 0, "missed": 0, "untriggered": 0, "blocked": 0}
    for f in reg["forecasts"]:
        x = v.get(f["path"])
        if x is None:
            rows.append(f | {"value": None, "status": "blocked"})
            tally["blocked"] += 1
        elif x == "untriggered":
            rows.append(f | {"value": None, "status": "untriggered"})
            tally["untriggered"] += 1
        else:
            ok = f["lo"] <= x <= f["hi"]
            rows.append(f | {"value": x, "status": "held" if ok else "missed"})
            tally["evaluated"] += 1
            tally["held" if ok else "missed"] += 1
    out = {"round": "28H", "values": v, "forecasts": rows, "tally": tally}
    # E72 claims and checks
    out["e72"] = {"verification": tests["pass"] and all(x["witness_ok"] and x["checksum_ok"] and x.get("dominates", True)
                                                         for r in panel["states"].values() for x in [r["suffix"], r["all"]]),
                  "dominance_violations": sum(not x["dominates"] for r in panel["states"].values() for x in (r["suffix"], r["all"])),
                  "tightening": (v["bound.primary.median_gain_parents"] >= max(10, .1 * st.median(x["e56_matched"] for x in s))
                                 and sum(x["e72"] > x["e56_matched"] for x in s) >= 4),
                  "new_exclusions": sum(x.get("new_exclusion", False) for r in panel["states"].values() for x in (r["suffix"],)),
                  "archived_vs_matched_all_differences": sum(r["all"]["e56_matched"] != r["archived_e56"]["bound"] for r in panel["states"].values()),
                  "primary": [{"seed": r["seed"], "N": x["N"], "allowed": x["allowed"], "e56_matched": x["e56_matched"], "e72": x["e72"],
                               "witnesses": x["witnesses"], "longest_s": x["longest_s"], "kernel_ms": x["kernel_ms"], "e56_ms": x["e56_ms"],
                               "e72_all": r["all"]["e72"], "e72_first_only": r["first_only_suffix"]["e72"],
                               "e72_aggregate": r["aggregate_suffix"]["e72_aggregate"]} for r, x in zip(pr, s)]}
    out["e72"]["bound_le_coupled_late"] = all(
        panel["states"][f"primary | 75 48 lost 0 seed {k} upper"]["suffix"]["e72"] <= seeds[k]["coupled"]["late_scored"] for k in seeds)
    if scr:
        ex = [{"pair_state": k, **r} for k, b in scr["bound_memo"].items() for r in b["rows"]
              if r["e56_matched"] <= r["allowed"] < r["e72"]]
        out["e72"]["screen_new_exclusions"] = [{"H_q": e["pair_state"], "tick": e["tick"], "lost": e["lost"], "seed": e["seed"], "e72": e["e72"],
                                                "allowed": e["allowed"], "e56_matched": e["e56_matched"], "archived_e56": e["archived_e56"],
                                                "archived_limit": e["archived_limit"]} for e in ex]
        out["e71"] = {"frozen": scr.get("frozen"), "alternate": scr.get("alternate"), "h04": scr.get("h04"), "unscreened": scr["unscreened"],
                      "pairs": {k: {"bill": v["bill"], "pass": v["pass"], "failed_at": v.get("failed_at")} for k, v in scr["pairs"].items()}}
        conf = P / "e71-confirm-80-50-10.json"
        if conf.exists():
            c = json.loads(conf.read_text())
            out["e71"]["confirm"] = {k: c[k] for k in ("pass_all", "cells", "states", "worst_total_s", "worst_judge_s", "max_util", "complete")}
    if scr73:
        out["e73"] = {"screens": {k: v for k, v in scr73["summary"].items()},
                      "bands": "untriggered: no point passed its 120 mandatory coupled screen cells (the registered band condition)"}
        ev = load("e73-primary-evomit.json")
        if ev:
            out["e73"]["evidence_omitted_p99_s"] = {k: v["p99"] / 1e3 for k, v in ev["seeds"].items()}
            out["e73"]["evidence_omitted_judge_s"] = {k: v["judge_p99"] / 1e3 for k, v in ev["seeds"].items()}
    if prim_bw:
        out["e73_bandwidth"] = {bw: sum(prim_bw["seeds"][k][bw]["passes"] for k in prim_bw["seeds"]) for bw in ("bw4500", "coupled", "bw7500", "bw9000")}
        out["e73_bandwidth_smallest_passing_MB_s"] = next((b for k, b in (("bw4500", 4500), ("coupled", 6000), ("bw7500", 7500), ("bw9000", 9000))
                                                           if out["e73_bandwidth"][k] == 5), None)
    return out


def main(check=False):
    out = derive()
    p = P / "summary.json"
    if check:
        old = json.loads(p.read_text())
        same = json.dumps(old["values"], sort_keys=True) == json.dumps(out["values"], sort_keys=True) and old["tally"] == out["tally"]
        print("summary check", "ok" if same else "DIFFERS")
        return same
    old = json.loads(p.read_text()) if p.exists() else {}
    out = old | out
    p.write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps(out["tally"]), json.dumps({r["id"]: (r["value"], r["status"]) for r in out["forecasts"]}))
    return True


if __name__ == "__main__":
    sys.exit(0 if main("--check" in sys.argv) else 1)
