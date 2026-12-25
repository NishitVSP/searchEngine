"""E31 (25B §3): the router and E21-Q policy's own CPU per query, inline, one query at a time, one thread.

Thread limits are set before numpy / LightGBM are imported. Models are loaded once. Per query, timed: the frozen 64-row
range model on the range features (router.features + predict), the stable route order, e15.features_of, the seven
e21.BUDGETS rows (e15.xrow), the frozen quality and CPU boosters, and e21.choose. Inputs not timed here: the range
features themselves (range_features, timed inside every priced Rust arm) and the stem document frequencies
(`se e10-analyze`, timed separately by the workflow as a composed component). Every route and budget is checked
against the offline files the Rust arms read.

  e31_policy.py WORK MEASURE.tsv OUT.tsv        writes ordinal, thread_ns, process_ns, wall_ns per query; summary JSON
"""
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
os.environ["OMP_WAIT_POLICY"] = "PASSIVE"

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def main(work, measure, out):
    import numpy as np
    import lightgbm as lgb
    import e15 as E15
    import e21
    import router as R
    W = Path(work)
    n_docs = int(json.loads((W / "meta.json").read_text())["docs"])
    rmodel = lgb.Booster(model_file=str(W / "router.lgb"))
    spec = json.loads((ROOT / "runs/phase21-e21/policies-e21.json").read_text())
    mq, mc = e21.models()
    p = spec["E21-Q"]
    prod_c = {int(b): v for b, v in spec["production_cpu_ms"].items()}
    prod_d = {int(b): v for b, v in spec["production_read_MB"].items()}
    mc_mean = np.array(spec["mc_mean_train"])
    ft, _ = R.load(W, "q", E15.NR)
    stems = {}
    for line in open(W / "q.qt.jsonl", encoding="utf-8"):
        r = json.loads(line)
        stems[r["qid"]] = [x["df"] for x in r["stems"]]
    offline_route = {}
    for line in open(W / "q.route"):
        q, rs = line.rstrip("\n").split("\t")
        offline_route[q] = [int(x) for x in rs.split(",") if x]
    offline_budget = dict(line.split() for line in open(W / "budgets-E21-Q.tsv"))
    qs = [line.rstrip("\n").split("\t", 1) for line in open(measure, encoding="utf-8")]
    rows, bad, empty = [], 0, 0
    # warm the code paths on the first 50 queries (not recorded)
    for i, (q, text) in enumerate(qs[:50] + qs):
        rec = i >= 50
        t0, c0, p0 = time.perf_counter_ns(), time.thread_time_ns(), time.process_time_ns()
        if q not in ft:
            empty += rec
            if rec:
                rows.append((i - 50, 0, 0, 0))
            continue
        ub, mass = ft[q]
        sc = rmodel.predict(R.features(ub, mass), num_threads=1)
        route = np.argsort(-np.asarray(sc), kind="stable")
        f = E15.features_of(sc, ub, mass, text, stems.get(q, []), n_docs=n_docs)
        X = np.array([E15.xrow(f, b) for b in e21.BUDGETS], dtype=np.float64)
        P = {q: (mq.predict(X, num_threads=1), mc.predict(X, num_threads=1))}
        ch = e21.choose(P, prod_c, prod_d, spec["fixed4_b0_cpu_ms"], mc_mean, p["lambda_cpu"], p["lambda_disk"])
        b = e21.BUDGETS[ch[q]]
        c1, p1, t1 = time.thread_time_ns(), time.process_time_ns(), time.perf_counter_ns()
        if rec:
            ok = list(map(int, route)) == offline_route.get(q) and str(b) == offline_budget.get(q)
            bad += not ok
            rows.append((i - 50, c1 - c0, p1 - p0, t1 - t0))
    with open(out, "w") as fo:
        fo.write("ord\tthread_ns\tprocess_ns\twall_ns\n")
        for r in rows:
            fo.write("\t".join(map(str, r)) + "\n")
    th = np.array([r[1] for r in rows], float)
    summ = {"queries": len(rows), "route_or_budget_mismatches": bad, "no_features": empty,
            "thread_ms_mean": float(th.mean() / 1e6), "thread_ms_p50": float(np.median(th) / 1e6),
            "process_ms_mean": float(np.mean([r[2] for r in rows]) / 1e6),
            "wall_ms_mean": float(np.mean([r[3] for r in rows]) / 1e6),
            "lightgbm": lgb.__version__, "numpy": np.__version__}
    print(json.dumps(summ))
    if bad:
        raise SystemExit(f"{bad} routes or budgets differ from the offline files")


if __name__ == "__main__":
    main(*sys.argv[1:4])
