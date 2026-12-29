"""28C E63 review (REGISTRY-28C.md): registered-order bootstrap, rescue/loss counts, proxy agreement, exposure checks,
anonymized per-query arrays and runs/phase28c/summary.json. WSL, numpy; reads the private work directory read-only.

  e63_review.py --work W
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e48_eval as E  # noqa: E402
import e48_train as T  # noqa: E402
import e63_routes as RT  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
P28 = ROOT / "runs/phase28c"
ARMS = ["B", "A", "L", "M", "R3", "H"]
PAIRS = [("A", "B"), ("L", "B"), ("M", "B"), ("M", "A"), ("M", "L"), ("M", "R3"), ("B", "R3"), ("H", "B")]


def texts(set_):
    return [l.rstrip("\n").split("\t", 1)[1] for l in open(RT.HOME / f"se-runs/e27/{set_}.tsv", encoding="utf-8")]


def main(a):
    W = Path(a.work)
    qids = RT.qids_of("t2ktrain")
    order = sorted(range(len(qids)), key=lambda i: qids[i])            # E55: canonical query-ID strings, sorted
    z = np.load(W / "per-query-train.npz")
    st = np.load(RT.X27C / "e53/stable.npz")
    fold = st["fold"][order]
    mrr = {x: z[f"mrr_{x}"][order] for x in ARMS}
    hit = {x: z[f"hit_{x}"][order].astype(np.int64) for x in ARMS}
    U = {x: z[f"U_{x}"][order] for x in ARMS}
    n = len(qids)
    cache = W / "xs48051.npy"
    idx = np.load(cache)
    need_shape = idx.shape == (20000, n)
    RT.need(need_shape, "index stream shape")
    diffs = {}
    for x, y in PAIRS:
        d = mrr[x] - mrr[y]
        diffs[f"{x}-{y}"] = {"mean": float(d.mean()), "pct": E.pct(d[idx].mean(1)), "wins": int((d > 0).sum()), "ties": int((d == 0).sum()),
                             "losses": int((d < 0).sum()), "net_hits": int(hit[x].sum() - hit[y].sum()),
                             "folds": [float(d[fold == f].mean()) for f in range(5)]}
    first = json.loads((P28 / "e63b.json").read_text())
    rescue = {x: {"gained": int(((hit[x] == 1) & (hit["B"] == 0)).sum()), "lost": int(((hit[x] == 0) & (hit["B"] == 1)).sum())} for x in ("A", "L", "M")}
    # does the survival proxy agree with judged MRR on the queries where the policy changed anything?
    agree = {}
    for x in ("A", "L", "M"):
        dm, du = mrr[x] - mrr["B"], U[x] - U["B"]
        ch = (np.abs(dm) > 0) | (np.abs(du) > 1e-12)
        both = (np.abs(dm) > 0) & (np.abs(du) > 1e-12)
        agree[x] = {"changed_queries": int(ch.sum()), "mrr_changed": int((np.abs(dm) > 0).sum()), "proxy_changed": int((np.abs(du) > 1e-12).sum()),
                    "both_changed": int(both.sum()), "same_sign": int((np.sign(dm[both]) == np.sign(du[both])).sum()),
                    "proxy_up_mrr_down": int(((du > 1e-12) & (dm < 0)).sum()), "proxy_down_mrr_up": int(((du < -1e-12) & (dm > 0)).sum()),
                    "mean_dU": float(du.mean()), "mean_dMRR": float(dm.mean())}
    # exposure: duplicate normalized texts inside the training split and across the two splits (texts only, no labels)
    tr = [T.norm(t) for t in texts("t2ktrain")]
    va = {T.norm(t) for t in texts("t2kval")}
    dup = len(tr) - len(set(tr))
    cross = sum(1 for t in set(tr) if t in va)
    sens = None
    if dup:
        groups = {}
        for i in order:
            groups.setdefault(tr[i], []).append(order.index(i))
        gl = list(groups.values())
        rng = np.random.Generator(np.random.PCG64(63031))
        gi = rng.integers(0, len(gl), size=(2000, len(gl)))
        d = mrr["M"] - mrr["B"]
        gsum = np.array([d[g].sum() for g in gl]); gcnt = np.array([len(g) for g in gl])
        sens = {"groups": len(gl), "draws": 2000, "seed": 63031, "M-B_pct": E.pct(gsum[gi].sum(1) / gcnt[gi].sum(1))}
    tA = json.loads((P28 / "e63a.json").read_text())
    fit = json.loads((W / "fit.json").read_text())
    tg = json.loads((W / "targets.json").read_text())
    elig = first["eligible"]
    train = {"eligible_fraction": tA["eligible_fraction"], "new_reachable": tA["new_reachable"], "A_minus_B_hits": int(hit["A"].sum() - hit["B"].sum()),
             "lexical_top10_changes": tA["lexical_top10_changes"], "A_minus_B_mrr": diffs["A-B"]["mean"], "M_swap_fraction": first["accepted"]["M"] / elig,
             "M_minus_B_hits": diffs["M-B"]["net_hits"], "M_minus_B_mrr": diffs["M-B"]["mean"], "M_minus_L_mrr": diffs["M-L"]["mean"],
             "M_minus_A_mrr": diffs["M-A"]["mean"]}
    reg = json.loads((ROOT / "docs/registry-28c.json").read_text())
    val = {f["path"]: f for f in reg["forecasts"]}
    out_f = {}
    for f in reg["forecasts"]:
        grp, key = f["path"].split(".")
        v = train.get(key) if grp == "train" else None
        if v is None:
            out_f[f["id"]] = {"status": "not_triggered", "reason": "Decision B failed (M - B MRR@10 +.00053 < +.0010); the 400 and E64 stay closed"}
        else:
            out_f[f["id"]] = {"value": v, "status": "held" if f["lo"] <= v <= f["hi"] else "missed"}
    dB = diffs["M-B"]
    gate = {"M-B_mrr_ge_.0010": dB["mean"] >= .0010, "M-B_net_hits_ge_0": dB["net_hits"] >= 0,
            "folds_nonneg_ge_3": sum(f >= 0 for f in dB["folds"]) >= 3, "M-B_p5_ge_-.0015": dB["pct"][1] >= -.0015,
            "M-A_mrr_ge_.0005": diffs["M-A"]["mean"] >= .0005, "M-L_mrr_ge_.0005": diffs["M-L"]["mean"] >= .0005,
            "M-L_proxy_gt_0": float(U["M"].mean() - U["L"].mean()) > 0, "swap_fraction_in_[.02,.60]": .02 <= train["M_swap_fraction"] <= .60,
            "controls_ok": first["controls"]["ok"]}
    S = {"round": "28C", "registration": "4c65cb85f1a56a051daf7b242ec660262e591bc3", "start": "71e18721d24b05e999dd899f82cd0482c47af29d",
         "deployed": "R3 (unchanged)",
         "gate_A": tA["gate_A"], "opportunity": {k: tA[k] for k in ("reachable", "new_reachable", "avoidable_losses", "rescue_owner_only",
                                                                  "rescue_competition_only", "rescue_both", "pos_bearing_B", "pos_bearing_A",
                                                                  "pos_bearing_R3", "witness_checks", "witness_fail")},
         "controls": {**first["controls"], "visits_B": tA["visits_B"], "visits_A": tA["visits_A"], "domain_mismatch": tA["domain_mismatch"],
                      "B_head_vs_27C": tA["B_head_vs_27C"], "R3_head_vs_27C": tA["R3_head_vs_27C"]},
         "dp_validation": tg, "fit": {k: v for k, v in fit.items() if k != "folds"},
         "train": train, "arms": {x: {"mrr10": float(mrr[x].mean()), "positive_bearing": int(hit[x].sum()), "macro_recall160": first["macro_recall160"][x],
                                      "proxy_U": float(U[x].mean()), "H_overlap": first["H_overlap"][x]} for x in ARMS},
         "diffs": diffs, "diffs_roster_order_first_attempt": first["diffs"], "rescue_vs_B": rescue, "proxy_agreement": agree,
         "decision_B": {"checks": gate, "pass": all(gate.values()), "first_failed": next((k for k, v in gate.items() if not v), None)},
         "decision_C": {"status": "not_opened"}, "E64": {"status": "not_triggered"},
         "exposure": {"train_duplicate_normalized_texts": dup, "train_val_normalized_overlap": cross, "group_bootstrap": sens,
                      "validation": "the 400 were not opened (no list, score or label of t2kval was read this round)"},
         "forecasts": out_f}
    S["forecast_tally"] = {"held": sum(v["status"] == "held" for v in out_f.values()), "missed": sum(v["status"] == "missed" for v in out_f.values()),
                           "not_triggered": sum(v["status"] == "not_triggered" for v in out_f.values())}
    (P28 / "summary.json").write_text(json.dumps(S, indent=1) + "\n", newline="\n")
    rows = {"order": "sorted canonical training query-ID strings (ordinal only; no IDs)", "fold": fold.tolist(),
            **{f"mrr_{x}": [round(float(v), 12) for v in mrr[x]] for x in ARMS}, **{f"hit_{x}": hit[x].tolist() for x in ARMS},
            **{f"U_{x}": [round(float(v), 12) for v in U[x]] for x in ARMS}}
    with gzip.open(P28 / "e63-per-query-train.json.gz", "wt", newline="\n") as f:
        json.dump(rows, f)
    print(json.dumps({k: S[k] for k in ("train", "rescue_vs_B", "decision_B", "forecast_tally", "exposure")}, indent=1))
    print(json.dumps(agree, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    main(ap.parse_args())
