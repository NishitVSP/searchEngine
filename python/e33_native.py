"""E33 step 4 (25B §6): the native feature helper (crates/e33-native, one ctypes call per request) with one-thread
LightGBM prediction and the unchanged choose(), against the Python reference on every request.

  e33_native.py check OUT LIB             every request: native vs Python f32 features (max |d| <= 1e-6), identical
                                          leaf indices, identical admitted list in order; the first mismatch is printed
  e33_native.py measure OUT LIB ROUND     one fresh single-thread process (limits set before imports): warm 50, then the
                                          1,000 requests one at a time; per phase perf_counter / process / thread ns
Inputs are flattened to the helper's layout (u32 tokens, n + 1 boundaries, f64 scores) outside timing, as an evidence
store would hold them.
"""
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
os.environ["OMP_WAIT_POLICY"] = "PASSIVE"

import ctypes  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
HASH = "b5476b10aa05a66d"


def flat(req):
    q, docs, bm = req
    toks = np.ascontiguousarray(np.concatenate([np.asarray(d, dtype=np.uint32) for d in docs]) if docs else np.zeros(0, np.uint32))
    b = np.zeros(len(docs) + 1, dtype=np.uint32)
    b[1:] = np.cumsum([len(d) for d in docs]) if docs else []
    return (np.ascontiguousarray(np.asarray(q, dtype=np.uint32)), toks, b, np.ascontiguousarray(np.asarray(bm, dtype=np.float64)))


def load(out, lib):
    import lightgbm as lgb
    s = (Path(out) / "ranker.txt").read_text()
    assert hashlib.sha256(s.encode()).hexdigest()[:16] == HASH
    L = ctypes.CDLL(lib)
    L.e33_features.restype = ctypes.c_int32
    P = ctypes.c_void_p
    L.e33_features.argtypes = [P, ctypes.c_size_t, P, ctypes.c_size_t, P, P, ctypes.c_size_t, ctypes.c_size_t, P, ctypes.c_size_t]
    inp = pickle.load(open(Path(out) / "inputs.pkl", "rb"))
    return lgb.Booster(model_str=s), L, inp


def native(L, f, buf):
    q, toks, b, bm = f
    n = len(bm)
    rows = max(0, n - 48)
    rc = L.e33_features(q.ctypes.data, len(q), toks.ctypes.data, len(toks), b.ctypes.data, bm.ctypes.data, n, 48,
                        buf.ctypes.data, len(buf))
    if rc != 0:
        raise ValueError(f"native features rc {rc}")
    return buf[:rows * 22].reshape(rows, 22)


def check(out, lib):
    from e27_features import features
    from e27_pool import choose
    bst, L, inp = load(out, lib)
    buf = np.zeros(320 * 22, dtype=np.float32)
    worst, bad_leaf, bad_sel, n_ok = 0.0, 0, 0, 0
    for i, req in enumerate(inp["web"] + inp["warm"]):
        F = features(*req)
        Xp = np.asarray(F[48:], dtype=np.float32).reshape(-1, 22)
        Xn = native(L, flat(req), buf).copy()
        d = float(np.max(np.abs(Xp - Xn))) if len(Xp) else 0.0
        worst = max(worst, d)
        if len(Xp):
            lp = bst.predict(Xp, pred_leaf=True, num_threads=1); ln = bst.predict(Xn, pred_leaf=True, num_threads=1)
            pp = bst.predict(Xp, num_threads=1); pn = bst.predict(Xn, num_threads=1)
        else:
            lp = ln = pp = pn = np.zeros(0)
        sp = choose(list(range(len(req[1]))), list(map(float, pp))); sn = choose(list(range(len(req[1]))), list(map(float, pn)))
        if not np.array_equal(lp, ln):
            bad_leaf += 1
        if sp != sn:
            bad_sel += 1
        if d > 1e-6 or not np.array_equal(lp, ln) or sp != sn:
            print(json.dumps({"first_mismatch": i, "max_abs": d, "leaf_equal": bool(np.array_equal(lp, ln)), "selection_equal": sp == sn}))
            break
        n_ok += 1
    res = {"requests_checked": n_ok, "max_abs_feature_diff": worst, "leaf_mismatches": bad_leaf, "selection_mismatches": bad_sel}
    (Path(out) / "native-check.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def measure(out, lib, rnd):
    from e27_pool import choose
    bst, L, inp = load(out, lib)
    buf = np.zeros(320 * 22, dtype=np.float32)
    web = [flat(r) for r in inp["web"]]
    warm = [flat(r) for r in inp["warm"]]
    clocks = (time.perf_counter_ns, time.process_time_ns, time.thread_time_ns)

    def one(f):
        t0 = [c() for c in clocks]
        X = native(L, f, buf)
        t1 = [c() for c in clocks]
        pred = bst.predict(X, num_threads=1) if len(X) else np.zeros(0)
        t2 = [c() for c in clocks]
        sel = choose(list(range(len(f[3]))), list(map(float, pred)))
        t3 = [c() for c in clocks]
        return [[b - a for a, b in zip(x, y)] for x, y in ((t0, t1), (t1, t2), (t2, t3))], sel
    for f in warm:
        one(f)
    order = list(range(len(web)))
    if int(rnd) % 2:
        order.reverse()
    rows = {}
    for i in order:
        ph, sel = one(web[i])
        rows[i] = (ph, hashlib.sha256(json.dumps(sel).encode()).hexdigest()[:16])
    tot = lambda c: [sum(rows[i][0][k][c] for k in range(3)) / 1e6 for i in sorted(rows)]
    wall, proc, thr = tot(0), tot(1), tot(2)
    res = {"round": int(rnd), "requests": len(rows), "wall_ms": {"p50": float(np.median(wall)), "p95": float(np.percentile(wall, 95)), "mean": float(np.mean(wall))},
           "process_ms": {"p50": float(np.median(proc)), "mean": float(np.mean(proc))}, "thread_ms": {"p50": float(np.median(thr)), "mean": float(np.mean(thr))},
           "phases_wall_ms_p50": {n: float(np.median([rows[i][0][k][0] / 1e6 for i in rows])) for k, n in enumerate(("native_features", "predict", "choose"))},
           "selection_sha256": hashlib.sha256("".join(rows[i][1] for i in sorted(rows)).encode()).hexdigest()[:16]}
    (Path(out) / f"native-{rnd}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    {"check": check, "measure": measure}[sys.argv[1]](*sys.argv[2:])
