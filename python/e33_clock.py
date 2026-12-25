"""E33 (25B §6, REGISTRY-25B.md): clocks of the frozen LambdaRank selector (the preselected C* "Ranker").

  e33_clock.py prepare OUT                    refit the frozen models from the original 1,600 (e27_v1.fit_models), require
                                              the Gate C hashes (ranker b5476b10aa05a66d, credit ad33fafb9580e6e1), save the
                                              model strings, 50 training warm-up requests and the 1,000-request web
                                              calibration trace (fixed4-B0 top 320, Gate D's input) locally
  e33_clock.py measure OUT MODEL THREADS ROUND  one fresh process: THREADS default|1 (the limits are set before numpy /
                                              LightGBM are imported), warm 50, then the 1,000 requests one at a time
                                              (forward order on even rounds, reverse on odd), per phase perf_counter_ns,
                                              process_time_ns and thread_time_ns; selections hashed per request
Nothing here is published except aggregate timings and digests.
"""
import os
import sys

if len(sys.argv) > 4 and sys.argv[1] == "measure" and sys.argv[4] == "1":
    for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[_k] = "1"
    os.environ["OMP_WAIT_POLICY"] = "PASSIVE"

import hashlib  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
HASH = {"ranker": "b5476b10aa05a66d", "credit": "ad33fafb9580e6e1"}
WEB = Path.home() / "se-runs/e26/svc/web320.jsonl"
IDS = Path(os.environ.get("E33_IDS", ""))


def prepare(out):
    import e27_bc as B
    import e27_v1 as V
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    root = Path.home() / "se-runs/e27"
    models = V.fit_models(root, root / "judge", "t2ktrain", root / "t2ktrain.qrels")
    mh = {k: hashlib.sha256(m.model_to_string().encode()).hexdigest()[:16] for k, m in models.items()}
    for k, h in HASH.items():
        if mh[k] != h:
            raise SystemExit(f"{k} model {mh[k]} differs from Gate C {h}")
        (out / f"{k}.txt").write_text(models[k].model_to_string())
    toks = pickle.load(open(root / "judge" / "tokens.pkl", "rb"))
    R = B.query_rows(root, root / "judge", "t2ktrain", root / "t2ktrain.qrels")
    warm = []
    for q, r in sorted(R.items())[-200:]:          # training requests not in the calibration trace
        if len(r["pool"]) > 128 and len(warm) < 50:
            docs = [toks[("t2ktrain", q, d)][1].tolist() for d in r["pool"]]
            qi = toks[("t2ktrain", q, r["pool"][0])][0].tolist()
            warm.append((qi, docs, [float(x) for x in r["bm"]]))
    score = {}
    for line in open(IDS):
        q, rest = line.rstrip("\n").split("\t", 1)
        score[q] = {x.split(":")[2]: int(x.split(":")[1]) for x in rest.split()}
    web = []
    for line in open(WEB):
        r = json.loads(line)
        web.append((r["q"], r["docs"], [float(score[r["qid"]][k]) for k in r["keys"]]))
    pickle.dump({"warm": warm, "web": web}, open(out / "inputs.pkl", "wb"))
    print(json.dumps({"hashes": mh, "warm": len(warm), "web": len(web), "rows_p50": sorted(len(w[1]) for w in web)[500]}))


def threads_now():
    for line in open("/proc/self/status"):
        if line.startswith("Threads:"):
            return int(line.split()[1])
    return -1


def measure(out, model, threads, rnd):
    import numpy as np
    import lightgbm as lgb
    from e27_features import features
    from e27_pool import choose
    out = Path(out)
    s = (out / f"{model}.txt").read_text()
    if hashlib.sha256(s.encode()).hexdigest()[:16] != HASH[model]:
        raise SystemExit("model hash")
    bst = lgb.Booster(model_str=s)
    inp = pickle.load(open(out / "inputs.pkl", "rb"))
    kw = {"num_threads": 1} if threads == "1" else {}
    clocks = (time.perf_counter_ns, time.process_time_ns, time.thread_time_ns)

    def one(q, docs, bm):
        t = [[c() for c in clocks]]
        F = features(q, docs, bm)
        t.append([c() for c in clocks])
        X = np.asarray(F[48:], dtype=np.float32)
        t.append([c() for c in clocks])
        pred = bst.predict(X, **kw) if len(X) else np.zeros(0)
        t.append([c() for c in clocks])
        sel = choose(list(range(len(docs))), list(map(float, pred)))
        t.append([c() for c in clocks])
        return t, sel
    for q, d, b in inp["warm"]:
        one(q, d, b)
    order = list(range(len(inp["web"])))
    if int(rnd) % 2:
        order.reverse()
    w0, p0 = time.perf_counter_ns(), time.process_time_ns()
    rows = {}
    th = threads_now()
    for i in order:
        t, sel = one(*inp["web"][i])
        ph = [[t[k + 1][c] - t[k][c] for c in range(3)] for k in range(4)]   # features, array, predict, choose
        rows[i] = (ph, hashlib.sha256(json.dumps(sel).encode()).hexdigest()[:16])
    w1, p1 = time.perf_counter_ns(), time.process_time_ns()
    th2 = threads_now()
    tot = lambda i, c: sum(rows[i][0][k][c] for k in range(4))
    wall = [tot(i, 0) / 1e6 for i in sorted(rows)]
    proc = [tot(i, 1) / 1e6 for i in sorted(rows)]
    thr = [tot(i, 2) / 1e6 for i in sorted(rows)]
    med = lambda v: float(np.median(v))
    res = {"model": model, "threads": threads, "round": int(rnd), "requests": len(rows), "process_threads": [th, th2],
           "wall_ms": {"p50": med(wall), "p95": float(np.percentile(wall, 95)), "mean": float(np.mean(wall))},
           "process_ms": {"p50": med(proc), "mean": float(np.mean(proc))}, "thread_ms": {"p50": med(thr), "mean": float(np.mean(thr))},
           "process_over_elapsed_p50": med(proc) / med(wall), "whole_run": {"wall_s": (w1 - w0) / 1e9, "process_s": (p1 - p0) / 1e9},
           "phases_wall_ms_p50": {n: med([rows[i][0][k][0] / 1e6 for i in rows]) for k, n in enumerate(("features", "array", "predict", "choose"))},
           "phases_process_ms_p50": {n: med([rows[i][0][k][1] / 1e6 for i in rows]) for k, n in enumerate(("features", "array", "predict", "choose"))},
           "selection_sha256": hashlib.sha256("".join(rows[i][1] for i in sorted(rows)).encode()).hexdigest()[:16],
           "lightgbm": lgb.__version__, "numpy": np.__version__}
    (out / f"clock-{model}-{threads}-{rnd}.json").write_text(json.dumps(res, indent=1))
    (out / f"clock-{model}-{threads}-{rnd}.sel").write_text("\n".join(rows[i][1] for i in sorted(rows)) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("phases_process_ms_p50",)}))


if __name__ == "__main__":
    {"prepare": prepare, "measure": measure}[sys.argv[1]](*sys.argv[2:])
