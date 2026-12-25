"""E31 (25B §3, §7; REGISTRY-25B.md): forecasts B01-B14, paired bootstrap intervals and the promotion rule from one
runner's ingest (python/e31_account.py ingest) and its exactness summaries.

  e31_analyze.py RESULTS INGEST.json OUT.json [LABEL]
"""
import json
import math
import sys
from pathlib import Path
from random import Random

FORE = {"B01": (8.5, 18.0), "B02": (0.92, 1.40), "B03": (1.65, 3.85), "B04": (0.0, 0.030), "B05": (0.76, 0.99),
        "B06": (0.60, 0.93), "B07": (0.73, 1.00), "B08": (0.70, 1.08), "B09": (0.65, 1.12), "B10": (0.60, 0.96),
        "B11": (9.0, 18.5), "B12": (7.0, 14.5), "B13": (0.66, 0.96), "B14": (0.97, 1.35)}


def pct(xs, p):
    s = sorted(xs)
    return s[max(0, math.ceil(len(s) * p) - 1)]


def boot(f, n_q, draws=10000, seed=31050):
    """Paired qid bootstrap of a statistic f(index list); 2.5 and 97.5 percentiles."""
    rng = Random(seed)
    v = sorted(f([rng.randrange(n_q) for _ in range(n_q)]) for _ in range(draws))
    return v[int(0.025 * draws)], v[int(0.975 * draws) - 1]


def main(results, ingest, out, label="primary"):
    R = Path(results)
    C = json.loads(Path(ingest).read_text())
    ok = lambda n: n in C and "error" not in C[n]
    get = lambda n: C[n] if ok(n) else None
    res = {"label": label, "cells_ok": sorted(n for n in C if ok(n)), "cells_error": sorted(n for n in C if not ok(n))}
    # exactness summaries (untimed)
    ex = {}
    for p in sorted(R.glob("check-*.json")):
        ex[p.stem] = json.loads(p.read_text())
    res["exactness"] = ex
    bad = {k: v["summary"] for k, v in ex.items()}
    mism = lambda keys: sum(v.get(k, 0) for v in bad.values() for k in keys)
    res["valid"] = {
        "R": mism(["single_shard_mismatch", "unproven_after_retry"]) == 0,
        "S": mism(["domain_mismatch", "first_mismatch", "accepted_mismatch", "feature_mismatch", "single_shard_mismatch", "unproven_after_retry"]) == 0,
        "U": mism(["domain_mismatch", "first_mismatch", "accepted_mismatch", "feature_mismatch", "bounds_mismatch", "single_shard_mismatch",
                   "unproven_after_retry", "u_bypass"]) == 0 and all(v.get("u_reuse_rejected") is None for v in ex.values()),
    }
    rounds = {a: [get(f"{a}-{i}") for i in (1, 2, 3)] for a in ("R", "S", "U")}
    have = {a: all(x is not None for x in v) for a, v in rounds.items()}
    res["rounds_complete"] = have
    # per-qid means over rounds (thread CPU scaled by each pass's process/thread ratio)
    per = {a: [sum(x) / 3 for x in zip(*[c["_per_ord_ms"] for c in rounds[a]])] for a in rounds if have[a]}
    n_q = len(next(iter(per.values()))) if per else 0
    val = {}
    if have["R"]:
        val["B01"] = sum(per["R"]) / n_q
        w1 = get("R-w1")
        if w1:
            val["B02"] = (sum(c["cpu_ms_per_req"] for c in rounds["R"]) / 3) / w1["cpu_ms_per_req"]
            val["B03"] = sorted(c["req_per_s"] for c in rounds["R"])[1] / w1["req_per_s"]
        rr = [c["_retried"] for c in rounds["R"]]
        val["B04"] = sum(rr[0]) / n_q
        res["retry_identical_across_rounds"] = all(r == rr[0] for r in rr)
    pair = lambda a, b: (lambda f: (f(list(range(n_q))), boot(f, n_q)))(lambda ix: sum(per[a][i] for i in ix) / sum(per[b][i] for i in ix))
    ci = {}
    for key, (a, b) in {"B05": ("S", "R"), "B06": ("U", "R"), "B07": ("U", "S")}.items():
        if have[a] and have[b]:
            val[key], ci[key] = pair(a, b)
    if have["U"] and have["R"]:
        val["B08"] = (sum(c["read_MB_per_req"] for c in rounds["U"]) / 3) / max(1e-12, sum(c["read_MB_per_req"] for c in rounds["R"]) / 3)
        val["B09"] = sorted(rounds["U"][i]["svc_ms"]["p99"] / rounds["R"][i]["svc_ms"]["p99"] for i in range(3))[1]
    # joined work (core-s per miss), g = 1
    try:
        pol = [int(l.split("\t")[1]) / 1e6 for l in (R / "policy-measure.tsv").read_text().splitlines()[1:]]
        tf = lambda p: (lambda f: float(f[1]) + float(f[2]))((R / p).read_text().split())
        an = max(0.0, (tf("time-analyze-measure.txt") - tf("time-analyze-empty.txt")) * 1e3 / 1000)
        rep = get("REP-Q3")
        res["policy_ms_mean"] = sum(pol) / len(pol); res["analysis_ms_per_shard"] = an
        if rep:
            rq = rep["_per_ord_ms"]
            res["repair_ms_mean"] = sum(rq) / len(rq)
            joined = {a: [(953 * (per[a][i] + pol[i] + an) + 40 * rq[i]) / 1000 for i in range(n_q)] for a in per}
            if "R" in joined:
                val["B11"] = sum(joined["R"]) / n_q
            if "U" in joined:
                val["B12"] = sum(joined["U"]) / n_q
            if "R" in joined and "U" in joined:
                f = lambda ix: sum(joined["U"][i] for i in ix) / sum(joined["R"][i] for i in ix)
                val["B13"] = f(list(range(n_q))); ci["B13"] = boot(f, n_q)
            res["joined_mean"] = {a: sum(v) / n_q for a, v in joined.items()}
            res["joined_components_R_ms_per_shard"] = {"shard": sum(per["R"]) / n_q if "R" in per else None, "policy": sum(pol) / len(pol), "analysis": an}
    except FileNotFoundError as e:
        res["joined_error"] = repr(e)
    if have["U"] and get("U-2615"):
        val["B14"] = get("U-2615")["read_MB_per_req"] / max(1e-12, sum(c["read_MB_per_req"] for c in rounds["U"]) / 3)
    # promotion inputs (this runner)
    prom = {}
    for a in ("S", "U"):
        if not (have[a] and have["R"]):
            continue
        rb = sum(c["read_MB_per_req"] for c in rounds[a]) / 3 / max(1e-12, sum(c["read_MB_per_req"] for c in rounds["R"]) / 3)
        p99 = sorted(rounds[a][i]["svc_ms"]["p99"] / rounds["R"][i]["svc_ms"]["p99"] for i in range(3))[1]
        thr = sorted(c["req_per_s"] for c in rounds[a])[1] / sorted(c["req_per_s"] for c in rounds["R"])[1]
        cap = {}
        if get(f"{a}-2615") and get("R-2615"):
            cap = {"read_ratio_2615": get(f"{a}-2615")["read_MB_per_req"] / max(1e-12, get("R-2615")["read_MB_per_req"]),
                   "p99_ratio_2615": get(f"{a}-2615")["svc_ms"]["p99"] / get("R-2615")["svc_ms"]["p99"],
                   "thr_ratio_2615": get(f"{a}-2615")["req_per_s"] / get("R-2615")["req_per_s"]}
        prom[a] = {"read_ratio": rb, "p99_ratio_median_round": p99, "throughput_ratio": thr, **cap}
    res["promotion_inputs"] = prom
    res["values"] = val
    res["intervals"] = ci
    res["forecasts"] = {k: {"value": v, "interval": FORE[k], "held": FORE[k][0] <= v <= FORE[k][1]} for k, v in val.items() if k in FORE}
    # validity of absolute pricing per cell
    res["cell_validity"] = {n: {"thread_vs_process": C[n]["valid_thread_vs_process"], "cgroup_vs_process": C[n]["valid_cgroup_vs_process"],
                                "throttled_frac": C[n]["throttled_frac"], "oom": C[n]["oom"] + C[n]["oom_kill"]}
                            for n in C if ok(n)}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({"values": val, "intervals": ci, "valid": res["valid"], "promotion_inputs": prom}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
