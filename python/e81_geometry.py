"""Round 29 E81 geometry summary (REGISTRY-29.md): build (e81_quota), independent check (e81_check), tiny exhaustive
comparison, calibrated gaps for C0 / Quota / Spread, contact ratios, copy fairness, owner_load cross-check.

  e81_geometry.py TABLEDIR OUT.json
"""
import json
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def main(tabledir, out):
    import os
    os.environ["R29_TABLES"] = tabledir
    import e81_quota as Q
    import e81_check as K
    import e83_capacity as C
    import e83_replay as E
    t0 = time.time()
    b = Q.build(tabledir)
    chk = K.check_all(tabledir, str(Path(tabledir) / "check.json"))
    tiny = K.tiny(str(Path(tabledir) / "tiny.json"))
    res = {"build": {"feasible": sum(1 for v in b["states"].values() if v["feasible"]), "expected": b["expected_states"],
                     "fallback_turns": sum(len(v.get("fallback_turns", [])) for v in b["states"].values() if v["feasible"]),
                     "infeasible": {k: v["info"] for k, v in b["states"].items() if not v["feasible"]}},
           "check": {"valid_states": chk["valid_states"], "expected_states": chk["expected_states"], "max_window_excess_calls": chk["max_window_excess_calls"],
                     "failures": {k: v["why"] for k, v in chk["states"].items() if not v["ok"]},
                     "shuffle_rows_legal": all(v["shuffle_rows_legal"] for v in chk["states"].values() if v["ok"]),
                     "shuffle_keeps_all_window": sum(1 for v in chk["states"].values() if v.get("shuffle_all_window"))},
           "tiny": {k: tiny[k] for k in ("cases", "turns_compared", "disagreements", "infeasible_turns", "cuts_verified", "mutations_caught", "baseline_accepted")} | {"mutations": tiny["mutations"]},
           "digests": {k: v.get("table_sha256") for k, v in b["states"].items()}}
    gaps = {}
    for H, scn in ((46, "D32"), (46, "A1"), (48, "D32"), (48, "A1"), (52, "D32")):
        f = C.F_MB[scn]
        g = {}
        for kind in ("C0", "quota", "spread", "shuffle"):
            sp = C.s_plan(kind, H, f, tabledir)
            g[kind] = sp | {"ms": sp["S_ns"] / 1e6}
        g["owner_load_max_rel_diff"] = {k: C.check_owner_load(k, H, f, tabledir) for k in ("C0", "quota")}
        import json as _j
        plans = _j.loads((ROOT / "runs/phase28j/e75-plans.json").read_text())
        g["C0_registered_S_ns"] = -(-plans[f"{H} {scn}"]["pair_ns"] // 2)
        g["C0_calibrated_minus_registered_ns"] = g["C0"]["S_ns"] - g["C0_registered_S_ns"]
        gaps[f"{H} {scn}"] = g
    res["gaps"] = gaps
    contacts = {}
    for H in (46, 48, 52):
        c0 = E.make_plan("C0", H, None)
        qu = E.make_plan("quota", H, None, tabledir)
        sp = E.make_plan("spread", H, None)
        mean = lambda p: sum(len(set(r)) for r in p.rows) / p.L  # noqa: E731
        contacts[H] = {"C0": mean(c0), "quota": mean(qu), "spread": mean(sp), "quota_over_C0": mean(qu) / mean(c0), "spread_over_C0": mean(sp) / mean(c0)}
    res["contacts_healthy"] = contacts
    fair = [v["fairness"] for v in b["states"].values() if v["feasible"]]
    res["fairness"] = {"hot_share_max": max(f["hot_share_max"] for f in fair), "hot_share_median_max": max(f["hot_share_median"] for f in fair),
                       "never_sent_to_one_copy_max": max(f["never_sent_to_one_copy"] for f in fair), "longest_single_copy_run_max": max(f["longest_single_copy_run"] for f in fair),
                       "per_state_sample": {k: v["fairness"] for k, v in list(b["states"].items())[:3]}}
    res["summary"] = {"valid_states": chk["valid_states"], "max_window_excess_calls": chk["max_window_excess_calls"], "H52_gap_ms": gaps["52 D32"]["quota"]["ms"],
                      "H46_gap_ms": gaps["46 A1"]["quota"]["ms"], "H52_healthy_contact_ratio": contacts[52]["quota_over_C0"]}
    res["elapsed_s"] = time.time() - t0
    Path(out).write_text(json.dumps(res, indent=1, default=str) + "\n", newline="\n")
    print(json.dumps(res["summary"]), json.dumps(res["build"]["infeasible"])[:300])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
