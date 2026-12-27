"""E47 (27B, REGISTRY-27B.md): audit of the two 27A measurements that move the frontier. Read-only on the 27A artifacts.

  e47_audit.py OUT.json

1. Capacity rows (runs/phase27a/e44-capacity.json) joined by structured key (policy row, loss, repair method, C mode),
   recomputed from runs/phase27a/e44-summary.json with e27a_ref.disk_row, and matched to the values the 27A report
   quotes.
2. Matched CPU multipliers: which first-wave and repair factors each saved E45 screen and guard used, their
   denominators in the frozen 25B traces, and what the replay scales with them (e34_replay.cell: arm + policy +
   analysis together).
3. The 25B trace path: magic bytes against the loader.
4. Strict reproduction checks on every saved guard panel (exact rate grid x seeds, unique keys, one arm, one worker
   count, finite timings), with mutation tests that must fail.
"""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
A27 = ROOT / "runs/phase27a"

QUOTED = {  # value quoted in DECISION-REPORT-27A.md / MORNING-27A.md -> (row, loss)
    ("75 Q 46+9", "healthy"): 5.767, ("75 Q 46+9", "worst single loss"): 6.042,
    ("100 Q 60+12", "healthy"): 5.859, ("100 Q 60+12", "worst single loss"): 6.225,
    ("50 Q+3 46+8", "healthy"): 4.889, ("50 Q+3 46+8", "worst single loss"): 5.121,
}


def capacity():
    rows = json.loads((A27 / "e44-capacity.json").read_text())
    table = {}
    for k, v in rows.items():
        parts = tuple(x.strip() for x in k.split("|"))
        if len(parts) != 4 or parts in table:
            raise ValueError(f"key {k}")
        table[parts] = v
    # recompute every row from the raw summary (structured, no substring match)
    import e34_plan as P
    from e27a_ref import disk_row
    S = json.loads((A27 / "e44-summary.json").read_text())
    r = lambda key: S[key]["median_mb_per_nonempty"]
    spec = {"50 Q+3 46+8": (50, 46, 3.8315, "Q3"), "75 Q 46+9": (75, 46, 3.0148, "Q"), "100 Q 60+12": (100, 60, 3.0148, "Q")}
    rep = {"keyed probe": "probe", "true local": "local", "old proxy": "proxy"}
    worst_diff = 0.0
    for (row, loss, rname, cname), v in table.items():
        q, H, f, rk = spec[row]
        pairs, _ = P.e24_pairs(H)
        lam = 2 * q * 0.6
        rv = r(f"{rep[rname]}_{rk}")
        losses = [None] if loss == "healthy" else list(range(H))
        best = max((disk_row(pairs, l, lam, f, rv, 40, 0.0) for l in losses), key=lambda o: o["a"])
        a = best["a"]
        other = {"no C": 0.0, "C 8x8": a * 8 / len(pairs) * r("complete8_Q3"), "C 64x1": a * 64 / len(pairs) * r("complete1_Q3")}[cname]
        lost = None if loss == "healthy" else next(l for l in losses if disk_row(pairs, l, lam, f, rv)["a"] == a)
        need = disk_row(pairs, lost, lam, f, rv, 40, other)["need"]
        worst_diff = max(worst_diff, abs(need - v["need_GB_s"]))
    match = {}
    for (row, loss), val in QUOTED.items():
        hits = [c for (r_, l_, rn, c), v in table.items() if r_ == row and l_ == loss and rn == "keyed probe"
                and round(v["need_GB_s"], 3) == val]
        match[f"{row} | {loss}"] = {"quoted": val, "matches_C_mode": hits,
                                    "no_C": table[(row, loss, "keyed probe", "no C")]["need_GB_s"],
                                    "C_8x8": table[(row, loss, "keyed probe", "C 8x8")]["need_GB_s"]}
    status = {f"{row} | {loss}": {"fits6_no_C": table[(row, loss, "keyed probe", "no C")]["fits_6"],
                                  "fits6_C8x8": table[(row, loss, "keyed probe", "C 8x8")]["fits_6"]}
              for row, loss in QUOTED}
    changed = [k for k, v in status.items() if v["fits6_no_C"] != v["fits6_C8x8"]]
    return {"rows": len(table), "recompute_max_abs_diff_GB_s": worst_diff, "quoted_values": match,
            "pass_status_at_6": status, "pass_status_changed_by_label": changed,
            "note": "the C completion bytes are the Q+3 measurement in every row; on the Q rows they are a sensitivity"}


def multipliers():
    T = json.loads(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    mean = lambda v: sum(v) / len(v)
    w1 = json.loads((A27 / "summary.json").read_text())["w1"] if "w1" in json.loads((A27 / "summary.json").read_text()) else None
    den = {"U": mean(T["arms"]["U"]), "UQ": mean(T["arms"]["UQ"]), "rep_Q3": mean(T["repair"]["Q3"]), "rep_Q": mean(T["repair"]["Q"])}
    pa = mean(T["policy_ms"]) + T["analysis_ms_per_shard"]
    files = {}
    for p in sorted(A27.glob("e45-*.json")):
        d = json.loads(p.read_text())
        if not isinstance(d, list):
            continue
        used = sorted({(c.get("mult_first", 1.0), c.get("mult_rep", 1.0), c.get("smt"), c.get("arm"), c.get("rep")) for c in d})
        files[p.name] = [{"mult_first": a, "mult_rep": b, "smt": s, "arm": arm, "rep": rp} for a, b, s, arm, rp in used]
    mf = {"Q3": 0.6864301388087396, "Q": 0.7224529097724414, "rep": 0.6108895337181456}
    implied = {"Q3_first_den": 5.62014176558335 / mf["Q3"], "Q_first_den": 4.01509773273368 / mf["Q"],
               "rep_den": 17.838719060435213 / mf["rep"]}
    # what the replay scales: first = mult * mf * (arm + policy + analysis)
    scaled_pa = {"U": mf["Q3"] * (den["U"] + pa), "U_conservative_pa_unscaled": mf["Q3"] * den["U"] + pa,
                 "UQ": mf["Q"] * (den["UQ"] + pa), "UQ_conservative_pa_unscaled": mf["Q"] * den["UQ"] + pa}
    report_rows = {"Q+3 rows quoted (e.g. 46+7 healthy 395.7 ms)": "e45-screen-matched-q3.json (0.686 on every row)",
                   "75 Q / 100 Q rows quoted '(Q multipliers)'": "e45-screen-matched-q.json (0.722 on every row)",
                   "46+8 guards": "e45-guard-matched-*.json (0.686 / 0.611)"}
    return {"trace_means_ms": den, "policy_plus_analysis_ms": pa, "implied_denominators": implied,
            "denominators_match": {"Q3": abs(implied["Q3_first_den"] - den["U"]) < 1e-3,
                                   "Q": abs(implied["Q_first_den"] - den["UQ"]) < 1e-2,
                                   "repair_Q3": abs(implied["rep_den"] - den["rep_Q3"]) < 1e-2},
            "files": files, "report_rows_from": report_rows,
            "first_wave_ms_per_shard": scaled_pa,
            "findings": [
                "first-wave factors are per route (0.686 Q+3 on U, 0.722 Q on UQ) with matching arm-only denominators",
                "each matched screen file applies one factor to all its rows; the report takes Q+3 rows from the 0.686 "
                "file and the 75/100 Q rows from the 0.722 file, so the Q rows were recomposed separately as reported",
                "the replay multiplies arm + policy + analysis by the arm's factor; policy and analysis have no W1 of "
                "their own (conservative sensitivity: leave them unscaled, +%.3f ms/shard on U, +%.3f on UQ)" % (
                    scaled_pa["U_conservative_pa_unscaled"] - scaled_pa["U"],
                    scaled_pa["UQ_conservative_pa_unscaled"] - scaled_pa["UQ"]),
                "the repair factor 0.611 is the Q+3 paired W1; on Q rows it is a proxy (no Q-specific repair W1)"]}


def traces():
    p = ROOT / "runs/phase25b/replay/traces.json.gz"
    magic = p.read_bytes()[:2].hex()
    import e31_replay as ER
    try:
        ER._traces(str(p))
        loads = True
    except UnicodeDecodeError:
        loads = False
    raw = gzip.open(p).read()
    return {"path": "runs/phase25b/replay/traces.json.gz", "magic": magic, "is_gzip": magic == "1f8b",
            "loader_reads_it": loads, "gunzipped_bytes": len(raw), "gunzipped_sha256": hashlib.sha256(raw).hexdigest(),
            "finding": "e31_replay._traces reads plain JSON text; the committed trace is gzip, so the reproduce_27a "
                       "command with this path fails as written and needs a gunzipped copy (the 27A runs used one; "
                       "their 85-cell reproduction is exact)"}


GUARD_RATES = [round(59 + i * 0.05, 4) for i in range(41)]


def strict_guard(cells, seeds, rates=GUARD_RATES, arm=None):
    """Exact grid, unique keys, one arm / worker count / billed / lost, finite timings. Raises on any violation."""
    keys = [(c["rate"], c["seed"]) for c in cells]
    want = {(r, s) for r in rates for s in seeds}
    if len(cells) != len(want) or len(set(keys)) != len(keys) or set(keys) != want:
        raise ValueError("grid")
    for f in ("arm", "workers_fixed", "billed", "lost", "hosts", "schedule"):
        if len({json.dumps(c.get(f)) for c in cells}) != 1:
            raise ValueError(f"mixed {f}")
    if arm is not None and cells[0]["arm"] != arm:
        raise ValueError("arm")
    for c in cells:
        for f in ("p99", "judge_p99", "max_host_util"):
            if not isinstance(c[f], (int, float)) or not math.isfinite(c[f]):
                raise ValueError("nonfinite")
    return sum(c["passes"] for c in cells)


def strict():
    out = {}
    for p in sorted(list(A27.glob("e45-guard-*.json")) + list((ROOT / "runs/phase26a").glob("e38-replay-guard-*.json"))):
        cells = json.loads(p.read_text())
        seeds = sorted({c["seed"] for c in cells})
        try:
            out[p.name] = {"pass": strict_guard(cells, seeds, arm="U"), "cells": len(cells), "seeds": seeds}
        except ValueError as e:
            out[p.name] = {"error": str(e)}
    base = json.loads((A27 / "e45-guard-matched-0.json").read_text())
    seeds = sorted({c["seed"] for c in base})
    muts = {
        "missing_seed": [c for c in base if c["seed"] != seeds[0]],
        "shifted_rate": [c | {"rate": c["rate"] + 0.01} if i == 0 else c for i, c in enumerate(base)],
        "wrong_arm": [c | {"arm": "UQ"} if i == 3 else c for i, c in enumerate(base)],
        "wrong_workers": [c | {"workers_fixed": c["workers_fixed"] + 1} if i == 5 else c for i, c in enumerate(base)],
        "extra_row": base + [base[0]],
        "nonfinite": [c | {"p99": float("nan")} if i == 7 else c for i, c in enumerate(base)],
    }
    caught = {}
    for name, cells in muts.items():
        try:
            strict_guard(cells, seeds, arm="U")
            caught[name] = False
        except ValueError:
            caught[name] = True
    return {"panels": out, "mutations_caught": caught, "all_caught": all(caught.values())}


def main(out):
    res = {"capacity": capacity(), "multipliers": multipliers(), "traces": traces(), "strict": strict()}
    res["errata"] = [
        "27A quoted the C 8x8 disk rows (75 Q worst 6.042, 100 Q worst 6.225, 50 Q+3 worst 5.121; healthy 5.767, "
        "5.859, 4.889) beside a priced frontier that excludes C. The no-C rows are 6.027717, 6.210375 and 5.112117 "
        "(healthy 5.753, 5.845, 4.880). No pass status at 6 GB/s changes; neither includes final evidence reads.",
        "The reproduce_27a.py E45 command names the gzip trace that e31_replay._traces cannot read; gunzip first."]
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: (v if k != "strict" else {"all_caught": v["all_caught"]}) for k, v in res.items()
                      if k in ("errata", "strict")}, indent=1))
    print(json.dumps(res["capacity"]["quoted_values"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
