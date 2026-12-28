"""27C: runs/phase27c/summary.json from the committed component files (no new measurement).

  python3 python/e27c_summary.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase27c"


def j(name):
    p = P / name
    return json.loads(p.read_text()) if p.exists() else None


def main():
    A, B = j("e54-A.json"), j("e54-B.json")
    H, T, E, F = j("e55-heldout.json"), j("e55-t2kval.json"), j("eligibility.json"), j("e57-frontier.json")
    G, D, S, BAND = j("e53-gates.json"), j("e56-disk.json"), j("e57-screen.json"), j("e57-band.json")
    out = {
        "round": "27C", "registration": "00e7740", "measured_code": "b7f2ed6",
        "runner": {"run": 52233019733, "A": {"job": A["job_id"], "cpu": A["cpu_model"], "minutes": 86.8},
                   "B": {"job": B["job_id"], "cpu": B["cpu_model"], "minutes": 107.2}},
        "e53": {"G_Q3": G["budgets"]["Q3"]["G"], "G_Q": G["budgets"]["Q"]["G"], "stable_vs_27B_selection_changes": 958,
                "budget_rescoring": G["budget_rescoring"], "I0_vs_R3_coverage": G["I0_vs_R3_coverage"]["point"]},
        "e54": {"I3": {"aggregate": A["aggregate"], "price_gate": A["price_gate"], "route_wall_ms": A["check"]["fast_wall_ms_mean"], "check_clean": A["check"]["clean"]},
                "I0": {"aggregate": B["aggregate"], "price_gate": B["price_gate"], "route_wall_ms": B["check"]["fast_wall_ms_mean"], "check_clean": B["check"]["clean"],
                       "native_I0_over_R0_paid": sum(r["paid"] for r in B["native_diag"]["measure"]) / 2}},
        "eligible": E["eligible"],
        "e55": {"t2kval": {"mean": T["mean"], "allowed_forward": T["allowed_forward"]},
                "heldout": {st: {"mean": v["mean"], "I0-R3": v["diffs"]["I0-R3"], "I0-R0": v["diffs"]["I0-R0"], "I0-H": v["diffs"]["I0-H"]}
                            for st, v in H["sets"].items()},
                "I0_qualifies": H["qualification_I0"]["pass"], "descriptive": {k: v["holds"] for k, v in H["descriptive"].items()}},
        "e56": {k: v["seeds_ruling_out"] for k, v in D["rows"].items()} | {"fifo_75Q_spread_lost0_median_p99_s": D["forecasts"]["27C-F33"]},
        "e57": {"bill_46_8": F["prices"]["anchors"]["50 Q+3 46+8"], "fleet_change": F["fleet_change"],
                "I0_worse_read_MB": F["read_estimates_MB"]["I0 worse estimate"],
                "C0_worst_upper_GB_s_58": {"R3": F["disk_static"]["R3 served (reference) | 58 q/s 40%"]["repair x1"]["C0 | worst"]["need_GB_s_upper"],
                                           "I0_worse": F["disk_static"]["I0 worse estimate | 58 q/s 40%"]["repair x1"]["C0 | worst"]["need_GB_s_upper"]},
                "center_screen": {k: v["pass"] for k, v in S["summary"].items()} if S else None,
                "band": ({k: f"{v['pass']}/{v['cells']}" for k, v in BAND["summary"].items()} if BAND else "not run")},
        "ledger": {"evaluated": 467, "held": 350, "missed": 117},
        "serving_default": "unchanged (R3, E21-Q+3)",
        "spend_usd": 0,
        "files": sorted(p.name for p in P.iterdir() if p.is_file() or p.is_dir()),
    }
    (P / "summary.json").write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps({"eligible": out["eligible"], "I0_qualifies": out["e55"]["I0_qualifies"], "band": out["e57"]["band"]})[:600])


if __name__ == "__main__":
    main()
