"""E48 (27B, REGISTRY-27B.md): build the private per-range dataset of the training 1,600, run the integrity checks of
Gate 0 that need no model, and fit the three registered arms (M, Witness, I) out of fold. Run in WSL.

  e48_train.py build      -> ~/se-runs/e48/data.npz (+ build.json aggregates)
  e48_train.py fit        -> ~/se-runs/e48/oof-{M,W,I}.npy, models/ (+ fit.json)
  e48_train.py refit      all-1,600 fit of I for timing only (no overlap is published from it)

Inputs: t2ktrain.tsv, the archived E40 training records, q.route and q.feat.jsonl of each shard, and the e48-export
feature files. Labels (H counts) are derived here from the archived local heads and never enter the export.
"""
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e43_waterfall as W  # noqa: E402
import router  # noqa: E402  (features() only; router.load is never called)

HOME = Path.home()
R, O = HOME / "se-runs", HOME / "se-runs/e48"
NSH, K, NR = 14, 160, 64
KS = (1, 4, 16)
ARMS = {"M": 13, "W": 29, "I": 41}
PARAMS = dict(objective="poisson", metric="None", learning_rate=.075, num_leaves=15, max_depth=5,
              min_data_in_leaf=160, min_sum_hessian_in_leaf=.01, lambda_l2=2., max_bin=63, feature_fraction=1.,
              bagging_fraction=1., bagging_freq=0, seed=48011, deterministic=True, force_col_wise=True,
              num_threads=2, verbosity=-1)
ROUNDS = 48
COLS = ["qord", "range", "fallback", "L1", "L2", "L4", "L8", "L16", "U1", "U2", "U4", "U8", "U16", "S", "obs",
        "triples", "multi", "second_max", "sumL4", "lc1", "lc4", "lc16", "uc1", "uc4", "uc16", "mL1", "mL4", "mL16",
        "mU1", "mU4", "mU16"]
C = {c: i for i, c in enumerate(COLS)}


def norm(t):
    return " ".join(re.findall(r"[0-9a-z]+", t.casefold()))


def folds(qids, texts, n=5):
    """Duplicate groups (E38 normalization; equal query IDs together), ordered by SHA-256 of the salted normalized
    text (ties: smallest ordinal), each to the fold with the smallest current query count (ties: lowest fold)."""
    parent = list(range(len(qids)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    first = {}
    for i, (q, t) in enumerate(zip(qids, texts)):
        for key in (("q", q), ("t", norm(t))):
            if key in first:
                a, b = find(i), find(first[key])
                parent[max(a, b)] = min(a, b)
            else:
                first[key] = i
    groups = {}
    for i in range(len(qids)):
        groups.setdefault(find(i), []).append(i)
    order = sorted(groups.values(), key=lambda g: (hashlib.sha256(("27B-E48/" + norm(texts[min(g)])).encode()).hexdigest(), min(g)))
    fold, size = [None] * len(qids), [0] * n
    for g in order:
        f = min(range(n), key=lambda j: (size[j], j))
        for i in g:
            fold[i] = f
        size[f] += len(g)
    return np.array(fold, np.int8), sizes(groups), size


def sizes(groups):
    c = {}
    for g in groups.values():
        c[len(g)] = c.get(len(g), 0) + 1
    return c


def frozen_domain(ub, route, budget):
    out = [r for r in route if r < len(ub) and ub[r] > 0]
    return out if budget == 0 else out[:budget]


def build():
    units, ndocs, cut = W.meta()
    lines = [l.rstrip("\n").split("\t", 1) for l in open(R / "e27/t2ktrain.tsv", encoding="utf-8")]
    qids, texts = [x[0] for x in lines], [x[1] for x in lines]
    nq = len(qids)
    rl = [-(-n // NR) for n in ndocs]
    nrs = [-(-n // r) for n, r in zip(ndocs, rl)]
    feat = []
    for s in range(NSH):
        h = json.loads((O / f"feat-{s}.json").read_text())
        if h["columns"] != COLS or h["queries"] != nq or h["ranges"] != nrs[s] or h["cutoff"] != cut[s]:
            raise ValueError(f"feature header {s}")
        a = np.fromfile(O / f"feat-{s}.bin", dtype="<i4").reshape(nq, nrs[s], len(COLS))
        if not (np.array_equal(a[:, :, 0], np.repeat(np.arange(nq)[:, None], nrs[s], 1))
                and np.array_equal(a[:, :, 1], np.repeat(np.arange(nrs[s])[None, :], nq, 0))):
            raise ValueError(f"feature alignment {s}")
        feat.append(a)
    routes, ubm = [], []
    for s in range(NSH):
        m = {}
        for l in open(R / f"e27/t2ktrain/w/{s}/q.route"):
            q, rs = l.rstrip("\n").split("\t")
            m[q] = [int(x) for x in rs.split(",") if x]
        routes.append(m)
        u = {}
        for l in open(R / f"e27/t2ktrain/w/{s}/q.feat.jsonl"):
            o = json.loads(l)
            u[o["qid"]] = (o["ub"], o["mass"])
        ubm.append(u)
    rows = {k: [] for k in ("q", "s", "r", "pos", "b", "y")}
    X = []
    per_q = []  # (missing, base overlap, H size, C overlap, H ranks info)
    hpos = []   # per query: list of (global rank, shard, range) of H
    local1 = []  # per query: list of (shard, range of local top 1)
    checks = {"identity_fail": 0, "domain_mismatch": 0, "local_count_violations": 0, "local_count_checks": 0,
              "route_not_permutation": 0, "fallback_groups": 0, "h_short_queries": 0, "visited": 0}
    oracle_gain = 0
    for qi, (q, recs) in enumerate(W.records()):
        if q != qids[qi]:
            raise ValueError("query order")
        Rk, Hk, T0, Cs, rej, head = W.lexical(recs, units)
        Hs = set(Hk)
        ovR = len(set(Rk) & Hs)
        ovC = len(set(head) & Hs)
        if len(Hk) < K:
            checks["h_short_queries"] += 1
        cnt = [dict() for _ in range(NSH)]
        hp = []
        for g, x in enumerate(Hk):
            rr = x[2] // rl[x[1]]
            cnt[x[1]][rr] = cnt[x[1]].get(rr, 0) + 1
            hp.append((g + 1, x[1], rr))
        hpos.append(hp)
        l1 = []
        ident = 0
        for s, rec in enumerate(recs):
            ub, mass = ubm[s][q]
            route = routes[s][q]
            nr = nrs[s]
            if sorted(route) != list(range(nr)) or len(ub) != nr:
                checks["route_not_permutation"] += 1
                raise ValueError("route/ub geometry")
            dom = rec["domain"]
            b = len(dom)
            checks["visited"] += b
            if frozen_domain(ub, route, b) != dom:
                checks["domain_mismatch"] += 1
            ident += sum(cnt[s].get(r, 0) for r in dom)
            # T7 oracle, exactly as e43_t7 (all ranges, ties by route position then range)
            order = {rg: i for i, rg in enumerate(route)}
            orc = sorted(range(nr), key=lambda rg: (-cnt[s].get(rg, 0), order.get(rg, 10 ** 6), rg))[:b]
            oracle_gain += sum(cnt[s].get(rg, 0) for rg in orc)
            f = feat[s][qi]
            if f[0, C["fallback"]]:
                checks["fallback_groups"] += 1
            # Gate 0: local top-k counts of the archived local head inside both endpoints
            hl = sorted((-sc, d) for sc, d, e in rec["h"])
            if hl:
                l1.append((s, hl[0][1] // rl[s]))
                for i, k in enumerate(KS):
                    c = {}
                    for _, d in hl[:k]:
                        c[d // rl[s]] = c.get(d // rl[s], 0) + 1
                    for r in range(nr):
                        z = c.get(r, 0)
                        checks["local_count_checks"] += 1
                        if not f[r, C[f"lc{k}"]] <= z <= f[r, C[f"uc{k}"]]:
                            checks["local_count_violations"] += 1
            M11 = router.features(np.array(ub, float), np.array(mass, float))
            B = float(max(1, max(ub)))
            el = np.flatnonzero(np.array(ub) > 0)
            if not len(el):
                continue
            pos = np.empty(nr, np.int64)
            pos[np.array(route)] = np.arange(nr)
            fr = f[el].astype(np.float64)
            col = lambda c: fr[:, C[c]]
            blk = [M11[el], (pos[el] / max(nr - 1, 1))[:, None], np.full((len(el), 1), b / nr)]
            blk += [np.column_stack([col(c) / B for c in ("L1", "L2", "L4", "L8", "L16", "U1", "U2", "U4", "U8", "U16", "S")])]
            blk += [np.column_stack([np.log1p(col("obs")), np.log1p(col("triples")), np.log1p(col("multi")),
                                     col("second_max") / B, col("sumL4") / (4 * B)])]
            blk += [np.column_stack([v for k in KS for v in (col(f"lc{k}") / k, col(f"uc{k}") / k,
                                                              col(f"mL{k}") / B, col(f"mU{k}") / B)])]
            X.append(np.hstack(blk).astype(np.float32))
            rows["q"].append(np.full(len(el), qi))
            rows["s"].append(np.full(len(el), s))
            rows["r"].append(el)
            rows["pos"].append(pos[el])
            rows["b"].append(np.full(len(el), b))
            rows["y"].append(np.array([cnt[s].get(int(r), 0) for r in el]))
        if ident != ovR:
            checks["identity_fail"] += 1
        local1.append(l1)
        per_q.append((len(Hk) - ovR, ovR, len(Hk), ovC))
    X = np.vstack(X)
    rows = {k: np.concatenate(v).astype(np.int32) for k, v in rows.items()}
    if X.shape[1] != 41 or not np.all(np.isfinite(X)):
        raise ValueError("features")
    fold, gsz, fsz = folds(qids, texts)
    pq = np.array(per_q, np.int32)
    hp = np.array([(qi, g, s, r) for qi, h in enumerate(hpos) for g, s, r in h], np.int32)
    l1 = np.array([(qi, s, r) for qi, l in enumerate(local1) for s, r in l], np.int32)
    np.savez(O / "data.npz", X=X, **rows, fold=fold, per_q=pq, hpos=hp,
             local1=l1, nrs=np.array(nrs, np.int32))
    res = {"queries": len(per_q), "rows": int(X.shape[0]), "eligible_rows": int(X.shape[0]),
           "missing_H": int(pq[:, 0].sum()), "base_overlap": int(pq[:, 1].sum()), "H_total": int(pq[:, 2].sum()),
           "C_overlap": int(pq[:, 3].sum()), "C_recovered": int(pq[:, 3].sum() - pq[:, 1].sum()),
           "oracle_gain": oracle_gain - int(pq[:, 1].sum()), "checks": checks,
           "folds": {"queries": fsz, "group_sizes": {str(k): v for k, v in sorted(gsz.items())},
                     "assignment_sha256": hashlib.sha256(fold.tobytes()).hexdigest()},
           "features_sha256": hashlib.sha256(X.tobytes()).hexdigest(),
           "y_sha256": hashlib.sha256(rows["y"].tobytes()).hexdigest()}
    (O / "build.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


def load():
    z = np.load(O / "data.npz")
    return {k: z[k] for k in z.files}


def fit_e48(X, y, fold, held, columns):
    import lightgbm as lgb
    idx = np.flatnonzero(fold != held)
    val = np.flatnonzero(fold == held)
    if not len(idx) or not len(val) or np.min(y) < 0 or not np.sum(y[idx]):
        raise ValueError("fold")
    train = lgb.Dataset(np.ascontiguousarray(X[idx, :columns], dtype=np.float32), label=y[idx], free_raw_data=True)
    m = lgb.train(PARAMS, train, num_boost_round=ROUNDS)
    score = m.predict(np.ascontiguousarray(X[val, :columns], dtype=np.float32), raw_score=True, num_threads=1)
    if not np.all(np.isfinite(score)):
        raise ValueError("score")
    return m, val, score


def fit():
    import lightgbm as lgb
    d = load()
    rowfold = d["fold"][d["q"]]
    (O / "models").mkdir(exist_ok=True)
    out = {"lightgbm": lgb.__version__, "numpy": np.__version__, "params": PARAMS, "rounds": ROUNDS, "arms": {}}
    y = d["y"].astype(np.float64)
    for arm, cols in ARMS.items():
        oof = np.full(len(y), np.nan)
        hs = []
        for held in range(5):
            m, val, score = fit_e48(d["X"], y, rowfold, held, cols)
            oof[val] = score
            p = O / "models" / f"{arm}-{held}.txt"
            m.save_model(str(p))
            hs.append(hashlib.sha256(p.read_bytes()).hexdigest())
        if not np.all(np.isfinite(oof)):
            raise ValueError("missing predictions")
        np.save(O / f"oof-{arm}.npy", oof)
        out["arms"][arm] = {"columns": cols, "model_sha256": hs, "oof_sha256": hashlib.sha256(oof.tobytes()).hexdigest()}
        print(arm, "done", flush=True)
    (O / "fit.json").write_text(json.dumps(out, indent=1) + "\n")


def refit():
    import lightgbm as lgb
    d = load()
    train = lgb.Dataset(np.ascontiguousarray(d["X"], np.float32), label=d["y"].astype(np.float64))
    m = lgb.train(PARAMS, train, num_boost_round=ROUNDS)
    m.save_model(str(O / "models/I-all.txt"))
    print(hashlib.sha256((O / "models/I-all.txt").read_bytes()).hexdigest())


if __name__ == "__main__":
    {"build": build, "fit": fit, "refit": refit}[sys.argv[1]]()
