"""Scaling laws (SCALING.md; docs/astra-directive-2026-12-23b.md, sections 15 and 18), with held-out checks.

1. Within-shard storage, S1: bytes/page b(n) = a + c ln n on the Phase 2 FineWeb ladder (10k-14M). Fitted on the rungs up
   to 3M, then used to predict 6M and 14M (and Phase 3's 5.25M runner shards); errors reported. Retrospective: the
   law's form was chosen before these checks, on the same ladder.
2. Within-shard latency, S3: L(n) = a n^beta (one thread, top 10), fitted on 300k-3M, predicting 6M and 14M.
3. Depth law (E17a): T(k) / T(160) = (k / 160)^gamma per shard (20 real 5.25M partitions).
4. Budget law (E15): T(b) / T(4) = (b / 4)^delta (8.8M v1, single thread).
5. Fleet and cost against collection size N, at 50 q/s, view B inputs (V7's W time per 104.9M shard, measured store and
   index bytes per page, fixed shard size), with whole-shard placement and the frozen judge queue rule.
  python fit_scaling.py  -> runs/scaling/scaling.json + tables
"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402


def fit_log(ns, ys):
    X = np.column_stack([np.ones(len(ns)), np.log(ns)])
    (a, c), *_ = np.linalg.lstsq(X, np.array(ys), rcond=None)
    return float(a), float(c)


def fit_pow(xs, ys):
    X = np.column_stack([np.ones(len(xs)), np.log(xs)])
    (la, b), *_ = np.linalg.lstsq(X, np.log(np.array(ys)), rcond=None)
    return float(math.exp(la)), float(b)


def main():
    out = {}
    L = json.loads((ROOT / "runs/phase2-ladder/laws.json").read_text())["points"]
    # 1. storage, held out
    st = {}
    for key in ("base_bytes", "final_bytes", "hybrid_bytes"):
        pts = [(p["pages"], p[key]) for p in L if p.get(key)]
        tr = [(n, y) for n, y in pts if n <= 3_000_000]
        a, c = fit_log(*zip(*tr))
        held = [{"pages": n, "measured": y, "predicted": a + c * math.log(n), "rel_error": (a + c * math.log(n)) / y - 1} for n, y in pts if n > 3_000_000]
        st[key] = {"fit_on": [n for n, _ in tr], "a": a, "c": c, "held_out": held}
    # Phase 3: 20 runner shards of 5.25M pages, built -> final -> hybrid 398 / 320 / 287 (RESULTS.md, Phase 3)
    for key, meas in (("base_bytes", 398), ("final_bytes", 320), ("hybrid_bytes", 287)):
        a, c = st[key]["a"], st[key]["c"]
        pred = a + c * math.log(5.25e6)
        st[key]["phase3_5.25M"] = {"measured": meas, "predicted": pred, "rel_error": pred / meas - 1}
    out["storage_within_shard"] = st
    # 2. latency, held out
    lat = {}
    for key in ("base_ms", "final_ms"):
        pts = [(p["pages"], p[key]) for p in L if p.get(key)]
        tr = [(n, y) for n, y in pts if 300_000 <= n <= 3_000_000]
        a, b = fit_pow(*zip(*tr))
        held = [{"pages": n, "measured": y, "predicted": a * n ** b, "rel_error": a * n ** b / y - 1} for n, y in pts if n > 3_000_000]
        lat[key] = {"fit_on": [n for n, _ in tr], "a_ms": a, "beta": b, "held_out": held}
    out["latency_within_shard"] = lat
    # 3. depth law (E17a)
    op = json.loads((ROOT / "runs/phase17-e17/opportunity.json").read_text())["depth_ratio"]
    ks = [int(k) for k in op if int(k) < 160]
    g, gam = fit_pow([k / 160 for k in ks], [op[str(k)]["total_cpu_ratio"] for k in ks])
    out["depth_law"] = {"form": "T(k)/T(160) = c (k/160)^gamma", "c": g, "gamma": gam,
                        "points": {k: op[str(k)]["total_cpu_ratio"] for k in ks}}
    # 4. budget law (E15)
    T = json.loads((ROOT / "runs/phase15-e15/eval-exact.json").read_text())["devfull"]
    bs = [2, 4, 6, 8, 12]
    cb, dl = fit_pow([b / 4 for b in bs], [T[f"fixed{b}"]["ms"] / T["fixed4"]["ms"] for b in bs])
    qa, qb = fit_log(bs, [T[f"fixed{b}"]["quality"] for b in bs])
    out["budget_law"] = {"cpu": {"form": "T(b)/T(4) = c (b/4)^delta", "c": cb, "delta": dl},
                         "quality": {"form": "MRR@10(b) = a + c ln b (dev, 6,980 queries)", "a": qa, "c": qb},
                         "points": {b: (T[f"fixed{b}"]["ms"], T[f"fixed{b}"]["quality"]) for b in bs}}
    # 5. fleet and cost against N (view B per-shard inputs)
    sys.path.insert(0, str(ROOT / "python"))
    import capacity_frontier as cf
    import v7_cost
    SH = 104_938_071
    bpp = 345.12 + 22 + 10 + 258.344
    t_ms = v7_cost.V7["W-bpp2944"]["model"]               # W per 104.9M-page shard-query at 29.44 B/page RAM (V7)
    ns = t_ms * 1e6 / (0.526 * v7_cost.DOCS)
    rows = []
    for N in (3e5, 1e6, 3e6, 8.8e6, 1e7, SH, 1.384e8, 1e9, 1e10, 1e11):
        p = replace(cm.Inputs(), pages=N, qps=50, ns_per_doc=ns, index_bytes=345.12 + 258.344, head_pages=min(5e9, N * 0.05))
        lines, total, info = cm.bill(p)
        servers = lines[0][2]
        nsh = max(1, math.ceil(N / SH))
        shard_pages = N / nsh
        S = 2
        while math.ceil(2 * nsh / S) * shard_pages * bpp > cf.USABLE:
            S += 2
        add = max(0, S - servers) * cf.SERVER
        servers = max(servers, S)
        misses = 50 * 0.6
        judge = math.ceil(misses * 160 / (0.5 * 2143)) + 1
        total += add + judge * cf.GPU
        rows.append({"pages": N, "logical_shards": nsh, "index_tb": info["index_tb"], "index_servers": servers,
                     "placement_min": S, "judge_gpus_by_rule": judge, "monthly_total": round(total),
                     "measured": N <= 1.384e8, "lines": [(l[0], l[1], l[2], round(l[3])) for l in lines]})
    out["fleet_vs_N"] = rows
    (ROOT / "runs/scaling").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/scaling/scaling.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "fleet_vs_N"}, indent=1, default=str)[:6000])
    print("| Pages | Logical shards | Index TB (2 copies) | Index servers | Judge GPUs (rule) | Monthly | Collection measured? |")
    print("|---:|---:|---:|---:|---:|---:|---|")
    for r in rows:
        print(f"| {r['pages']:,.0f} | {r['logical_shards']} | {r['index_tb']:.2f} | {r['index_servers']} | {r['judge_gpus_by_rule']} | ${r['monthly_total']:,} | {'yes' if r['measured'] else 'projected'} |")


if __name__ == "__main__":
    main()
