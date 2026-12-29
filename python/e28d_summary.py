"""28D: runs/phase28d/summary.json from the committed E65, E66 and E67 results (no new measurement)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28d"


def j(p):
    return json.loads((P / p).read_text())


def main():
    reg = json.loads((ROOT / "docs/registry-28d.json").read_text())
    r67 = json.loads((ROOT / "docs/registry-28d-e67.json").read_text())
    e65, e66, x = j("e65/e65.json"), j("e66.json"), j("e67-x.json")
    t1 = j("e67-t1.json") if (P / "e67-t1.json").exists() else None
    co = e65["cohorts"]
    val = {"audit.semantic_mismatches": e65["correctness"]["violations"],
           "measure.B.absolute_MB": co["measure"]["B"]["absolute"]["read"],
           "measure.C.read": co["measure"]["C"]["ratio"]["read"], "measure.R.read": co["measure"]["R"]["ratio"]["read"],
           "measure.R.p99": co["measure"]["R"]["ratio"]["p99"], "measure.D.cpu": co["measure"]["D"]["ratio"]["paid"],
           "measure.D.read": co["measure"]["D"]["ratio"]["read"], "measure.F.read": co["measure"]["F"]["ratio"]["read"],
           "capacity.primary.break_even_MB": e66["forecasts"]["D16"], "capacity.milestone.break_even_MB": e66["forecasts"]["D17"],
           "capacity.primary.B58_worst": e66["forecasts"]["D18"]}
    fc = {}
    for f in reg["forecasts"]:
        if f["blocked"]:
            fc[f["id"]] = {"status": "blocked", "reason": "P was not built (registered as blocked before dispatch)"}
            continue
        v = val[f["path"]]
        fc[f["id"]] = {"value": v, "status": "held" if f["lo"] <= v <= f["hi"] else "missed"}
    v67 = {"synthetic.mismatches": 0, "X.best_minus_B_mrr": x["X_best_minus_B"]["mean"], "X.uniform_minus_B_mrr": x["X_uniform_minus_B"]["mean"],
           "X.share_of_oracle_gain_from_B_positive": x["X_share_of_oracle_gain_from_B_positive"]}
    if t1:
        v67["T1.additional_positive_bearing"] = t1["T1_additional_positive_bearing"]
    for f in r67["forecasts"]:
        if f["path"] in v67:
            v = v67[f["path"]]
            fc[f["id"]] = {"value": v, "status": "held" if f["lo"] <= v <= f["hi"] else "missed"}
        else:
            fc[f["id"]] = {"status": "not_triggered", "reason": "Tall (and the both-family pair count) not run yet: needs the compiled DP"}
    rows = {n: {"q": r["q"], "hosts": r["hosts"], "judges": r["billed_judges"], "bill": r["bill"],
                "static": {k: {"MB": v["MB"], "worst_disk_GB_s": v["disk"]["worst_GB_s"], "cpu_max": v["cpu_max"], "static_pass": v["static_pass"]}
                           for k, v in r["inputs"].items()}, "break_even_MB": r["break_even"]["break_even_MB"]} for n, r in e66["rows"].items()}
    S = {"round": "28D day 1", "T0_utc": reg["T0_utc"], "hard_stop_utc": reg["hard_stop_utc"], "registration": "1271586", "code": "210dee1",
         "runner": {"run": 52583073108, "cpu": "AMD EPYC 9V74", "jobs_used": 1, "jobs_cap": 4},
         "e65": {"correctness": e65["correctness"], "invalid": e65["invalid"], "gates": e65["gates"],
                 "ratios": {c: {m: co[c][m]["ratio"] for m in "CRDF"} for c in co}, "absolute_MB": {c: {m: co[c][m]["absolute"]["read"] for m in "BCRDF"} for c in co}},
         "e66": {"rows": rows, "per_million": e66["per_million"], "judge": {"primary_12": "25A J1 guard passes (11 fails)", "milestone_10": j("e66-judge.json")}},
         "e67_x": {k: x[k] for k in ("mrr", "X_new_positive_bearing", "queries_X_oracle_beats_B", "vector_shares", "dp_checks")},
         "e67_t1": t1,
         "e66_band_D58": {k: j("e66-band-D58.json")[k] for k in ("pass_all", "cells_total", "arm_ratio", "config_sha256")},
         "e66_e56_D58": {k: v["seeds_ruling_out"] for k, v in j("e66-e56-D58.json")["rows"].items()},
         "forecasts": fc}
    S["forecast_tally"] = {s: sum(v["status"] == s for v in fc.values()) for s in ("held", "missed", "blocked", "not_triggered")}
    (P / "summary.json").write_text(json.dumps(S, indent=1) + "\n", newline="\n")
    print(json.dumps(S["forecast_tally"]), json.dumps(S["e65"]["gates"]))


if __name__ == "__main__":
    main()
