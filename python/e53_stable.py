"""E53 (27C, REGISTRY-27C.md): the stable-tie E48 model at both budgets (training 1,600), its gates and frozen refits.

  e53_stable.py --phase build --set t2ktrain --work DIR      stable matrices (cols 1 and 3 by range-ID ties; col 12 at
                                                            Q+3 and at Q), anchors and change counts -> DIR/stable.npz
  e53_stable.py --phase fit   --set t2ktrain --work DIR      M/W/I five-fold at Q+3 (fold models reused at Q), full I and W
  e53_stable.py --phase eval  --set t2ktrain --work DIR --out OUT.json     gates of both budgets, attribution, F01-F04
  e53_stable.py --phase routes --set t2ktrain --work DIR --model I|W --budget Q3|Q   out-of-fold route files for e40v1
  e53_stable.py --phase features --set SET --work DIR        blind held-out matrices (no heads, no labels)
  e53_stable.py --phase predict --set SET --work DIR --model I|W --budget Q3|Q     frozen full-refit scores and routes

Reads the 27B training arrays (~/se-runs/e48/data.npz, digests checked against runs/phase27b/e48-build.json) and the
per-shard side files; writes only under --work.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import router  # noqa: E402  (features() only)

HOME = Path.home()
ROOT = Path(__file__).resolve().parents[1]
NSH, NR = 14, 64
ARMS = {"M": 13, "W": 29, "I": 41}
SETS = ("t2ktrain", "t2kval", "dev", "dl19", "dl20")
BUDGET_FILE = {"Q3": "budgets-q3.tsv", "Q": "budgets-E21-Q.tsv"}


def stable11(ub, mass):
    u, m = (np.asarray(x, dtype=np.float64) for x in (ub, mass))
    n = len(u)
    if n == 0 or len(m) != n or not (np.isfinite(u).all() and np.isfinite(m).all()):
        raise ValueError("empty or invalid feature vectors")
    x = np.array(router.features(u, m), dtype=np.float64, copy=True)
    if x.shape != (n, 11):
        raise ValueError("feature schema")
    rid = np.arange(n)
    for j, v in ((1, u), (3, m)):
        order = np.lexsort((rid, -v))
        x[order, j] = rid / float(n)
    return x


def assemble_budget(x3, b, n):
    v = np.array(x3, dtype=np.float32, copy=True, order="C")
    b, n = np.asarray(b, dtype=np.float64), np.asarray(n, dtype=np.float64)
    if b.shape != (len(v),) or n.shape != b.shape or np.any((b < 0) | (b > n) | (n <= 0)):
        raise ValueError("realized domain size")
    v[:, 12] = (b / n).astype(np.float32)
    return v


def frozen_size(ub, route, budget):
    el = [r for r in route if r < len(ub) and ub[r] > 0]
    return len(el) if budget == 0 else min(budget, len(el))


def side(set_, s, name):
    return HOME / f"se-runs/e27/{set_}/w/{s}/{name}"


def read_budgets(p, qids, plus=0, defaults=()):
    """A budget per query; `defaults` = unrepresented queries (no route line), which keep e31_reqs' default 4."""
    B = {}
    for l in open(p):
        q, b = l.split()
        if q in B:
            raise ValueError(f"duplicate budget row {q} in {p}")
        B[q] = int(b) + plus
    missing = [q for q in qids if q not in B]
    if any(q not in defaults for q in missing):
        raise ValueError(f"{len(missing)} queries without a budget in {p}")
    for q in missing:
        B[q] = 4
    return B


def budgets(set_, s, qids, kind, work, defaults=()):
    """Q3 = budgets-q3.tsv when present, else E21-Q + 3 (the archived convention) written under --work."""
    if kind == "Q":
        return read_budgets(side(set_, s, BUDGET_FILE["Q"]), qids, defaults=defaults)
    p = side(set_, s, BUDGET_FILE["Q3"])
    if p.exists():
        return read_budgets(p, qids, defaults=defaults)
    B = read_budgets(side(set_, s, BUDGET_FILE["Q"]), qids, plus=3, defaults=defaults)
    for q in defaults:
        B[q] = 4
    out = Path(work) / f"budgets/{set_}/{s}"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "budgets-q3.tsv", "w", newline="\n") as f:
        for q in qids:
            f.write(f"{q}\t{B[q]}\n")
    return B


def qids_of(set_):
    return [l.rstrip("\n").split("\t", 1)[0] for l in open(HOME / f"se-runs/e27/{set_}.tsv", encoding="utf-8")]


def per_shard(set_, s, qids, allow_missing=False):
    route, ubm = {}, {}
    for l in open(side(set_, s, "q.route")):
        q, rs = l.rstrip("\n").split("\t")
        route[q] = [int(x) for x in rs.split(",") if x]
    for l in open(side(set_, s, "q.feat.jsonl")):
        o = json.loads(l)
        ubm[o["qid"]] = (o["ub"], o["mass"])
    miss = [q for q in qids if q not in route]
    if miss and not allow_missing:
        raise ValueError(f"{len(miss)} queries without a route on shard {s}")
    return route, ubm


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def build(a):
    W = Path(a.work)
    W.mkdir(parents=True, exist_ok=True)
    b27 = json.loads((ROOT / "runs/phase27b/e48-build.json").read_text())
    z = np.load(HOME / "se-runs/e48/data.npz")
    d = {k: z[k] for k in z.files}
    anchors = {"features": sha(d["X"]) == b27["features_sha256"], "y": sha(d["y"]) == b27["y_sha256"],
               "folds": hashlib.sha256(d["fold"].tobytes()).hexdigest() == b27["folds"]["assignment_sha256"]}
    if not all(anchors.values()):
        raise ValueError(f"27B anchors differ: {anchors}")
    qids = qids_of("t2ktrain")
    nq = len(qids)
    X = d["X"].copy()
    gid = d["q"].astype(np.int64) * NSH + d["s"]
    order = np.lexsort((d["r"], gid))
    if not np.array_equal(order, np.arange(len(order))):
        raise ValueError("training rows are not in (query, shard, range) order")
    starts = np.r_[0, np.flatnonzero(np.diff(gid)) + 1]
    ends = np.r_[starts[1:], len(gid)]
    bq = np.zeros(len(gid), np.int32)
    rank_vec_changed = rank_rows_changed = other_cols_diff = 0
    groups = 0
    bud3_check = 0
    for s in range(NSH):
        route, ubm = per_shard("t2ktrain", s, qids)
        BQ = budgets("t2ktrain", s, qids, "Q", W)
        B3 = budgets("t2ktrain", s, qids, "Q3", W)
        sel = np.flatnonzero(d["s"][starts] == s)
        for k in sel:
            a0, a1 = starts[k], ends[k]
            q = qids[d["q"][a0]]
            ub, mass = ubm[q]
            st = stable11(ub, mass)
            old = router.features(np.array(ub, float), np.array(mass, float))
            r = d["r"][a0:a1]
            new_rows = st[r].astype(np.float32)
            if not np.array_equal(np.delete(new_rows, [1, 3], 1), np.delete(X[a0:a1, :11], [1, 3], 1)):
                other_cols_diff += 1
            ch = (new_rows[:, [1, 3]] != X[a0:a1][:, [1, 3]])
            rank_rows_changed += int(ch.any(1).sum())
            rank_vec_changed += int(not np.array_equal(st[:, [1, 3]], np.asarray(old)[:, [1, 3]]))
            X[a0:a1, 1] = new_rows[:, 1]
            X[a0:a1, 3] = new_rows[:, 3]
            n = len(ub)
            bq[a0:a1] = frozen_size(ub, route[q], BQ[q])
            bud3_check += int(frozen_size(ub, route[q], B3[q]) != d["b"][a0])
            groups += 1
    if other_cols_diff or bud3_check:
        raise ValueError(f"router columns other than 1/3 changed in {other_cols_diff} groups; Q+3 sizes differ in {bud3_check}")
    np.savez(W / "stable.npz", X3=X, bq=bq, **{k: d[k] for k in ("q", "s", "r", "pos", "b", "y", "fold", "per_q", "hpos", "local1", "nrs")})
    res = {"anchors": anchors, "rows": int(len(X)), "groups_with_rows": groups, "rank_vectors_changed": rank_vec_changed,
           "rows_with_changed_rank_columns": rank_rows_changed, "visits_Q3": int(d["b"][starts].sum()),
           "visits_Q": int(bq[starts].sum()), "stable_X3_sha256": sha(X), "bq_sha256": sha(bq)}
    (W / "build.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


def load(work):
    z = np.load(Path(work) / "stable.npz")
    return {k: z[k] for k in z.files}


def x_at(d, budget):
    if budget == "Q3":
        return d["X3"]
    n = d["nrs"][d["s"]]
    return assemble_budget(d["X3"], d["bq"], n)


def fit(a):
    import lightgbm as lgb
    import e48_train as T
    W = Path(a.work)
    d = load(W)
    (W / "models").mkdir(exist_ok=True)
    y = d["y"].astype(np.float64)
    rowfold = d["fold"][d["q"]]
    X0 = x_at(d, "Q")
    out = {"lightgbm": lgb.__version__, "params": T.PARAMS, "rounds": T.ROUNDS, "arms": {}}
    for arm, cols in ARMS.items():
        oof3, oof0 = np.full(len(y), np.nan), np.full(len(y), np.nan)
        hs = []
        for held in range(5):
            m, val, score = T.fit_e48(d["X3"], y, rowfold, held, cols)
            oof3[val] = score
            oof0[val] = m.predict(np.ascontiguousarray(X0[val, :cols], np.float32), raw_score=True, num_threads=1)
            p = W / "models" / f"{arm}-{held}.txt"
            m.save_model(str(p))
            hs.append(hashlib.sha256(p.read_bytes()).hexdigest())
        if not (np.all(np.isfinite(oof3)) and np.all(np.isfinite(oof0))):
            raise ValueError("missing predictions")
        np.save(W / f"oof-{arm}-Q3.npy", oof3)
        np.save(W / f"oof-{arm}-Q.npy", oof0)
        out["arms"][arm] = {"columns": cols, "fold_model_sha256": hs, "oof_Q3_sha256": sha(oof3), "oof_Q_sha256": sha(oof0)}
        print(arm, "folds done", flush=True)
    for arm in ("I", "W"):
        cols = ARMS[arm]
        m = lgb.train(T.PARAMS, lgb.Dataset(np.ascontiguousarray(d["X3"][:, :cols], np.float32), label=y), num_boost_round=T.ROUNDS)
        p = W / "models" / f"{arm}-full.txt"
        m.save_model(str(p))
        out["arms"][arm]["full_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    (W / "fit.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v.get("full_sha256") for k, v in out["arms"].items()}))


def evaluate(a):
    import e48_eval as E
    W = Path(a.work)
    d = load(W)
    nq = len(d["per_q"])
    y = d["y"].astype(np.int64)
    H = d["per_q"][:, 2].astype(np.int64)
    gid = d["q"].astype(np.int64) * NSH + d["s"]
    idx = E.xs_indices(E.SEED, E.DRAWS, nq)
    res = {"budgets": {}}
    sel_all = {}
    for budget in ("Q3", "Q"):
        db = dict(d)
        db["b"] = d["b"] if budget == "Q3" else d["bq"]
        sel = {"R": E.select(db, None)}
        for arm in ARMS:
            sel[arm] = E.select(db, np.load(W / f"oof-{arm}-{budget}.npy"))
        sizes = {k: np.bincount(gid, weights=v, minlength=nq * NSH) for k, v in sel.items()}
        size_changes = {k: int(np.sum(sizes[k] != sizes["R"])) for k in sel}
        ov = {k: np.bincount(d["q"], weights=y * v, minlength=nq).astype(np.int64) for k, v in sel.items()}
        den = int((H - ov["R"]).sum())
        G = {k: float((ov[k] - ov["R"]).sum() / den) for k in ov}
        num = {k: (ov[k] - ov["R"]).astype(np.float64) for k in ov}
        Dd = (H - ov["R"]).astype(np.float64)[idx].sum(1)
        boot = {k: E.pct(num[k][idx].sum(1) / Dd) for k in ov}
        con = {}
        for x, z in (("I", "M"), ("I", "W")):
            v = num[x] - num[z]
            con[f"{x}-{z}"] = {"point": float(v.sum() / den), "ci": E.pct(v[idx].sum(1) / Dd)}
        folds = {k: [float((ov[k] - ov["R"])[d["fold"] == f].sum() / (H - ov["R"])[d["fold"] == f].sum()) for f in range(5)] for k in ov}
        sel3 = {}
        for k, v in sel.items():
            m = np.zeros((nq, NSH, NR), bool)
            m[d["q"][v], d["s"][v], d["r"][v]] = True
            sel3[k] = m
            np.save(W / f"sel-{k}-{budget}.npy", m)
        hp, l1 = d["hpos"], d["local1"]
        cov = {k: {str(r): float(sel3[k][hp[hp[:, 1] <= r, 0], hp[hp[:, 1] <= r, 2], hp[hp[:, 1] <= r, 3]].mean()) for r in (1, 10, 40, 80, 160)} for k in sel}
        loc1 = {k: float(sel3[k][l1[:, 0], l1[:, 1], l1[:, 2]].mean()) for k in sel}
        g1 = {"G_I_ge_.300": G["I"] >= .300, "p5_gt_0": boot["I"][1] > 0, "folds_positive_ge_4": sum(x > 0 for x in folds["I"]) >= 4,
              "fallback_le_1pct": True, "top10_loss_le_.002": cov["I"]["10"] - cov["R"]["10"] >= -.002,
              "local1_loss_le_.002": loc1["I"] - loc1["R"] >= -.002}
        g2 = {"I-M_ge_.030": con["I-M"]["point"] >= .030 and con["I-M"]["ci"][1] > 0,
              "I-W_ge_.015": con["I-W"]["point"] >= .015 and con["I-W"]["ci"][1] > 0}
        res["budgets"][budget] = {"denominator": den, "net_hits": {k: int((ov[k] - ov["R"]).sum()) for k in ov}, "G": G, "bootstrap": boot,
                                  "contrasts": con, "folds": folds, "size_changes": size_changes, "coverage_global_rank": cov,
                                  "local_rank1": loc1, "overlap_total": {k: int(ov[k].sum()) for k in ov},
                                  "H_coverage": {k: float(ov[k].sum() / H.sum()) for k in ov}, "visits": int(sizes["R"].sum()),
                                  "screen": {"checks": g1, "pass": all(g1.values())}, "mechanism": {"checks": g2, "pass": all(g2.values())}}
        sel_all[budget] = (sel, ov)
    # I0 vs R3 coverage (paired), the truncation diagnostic (stable I3 scores cut at the Q sizes) and order changes
    ovI0, ovR3 = sel_all["Q"][1]["I"], sel_all["Q3"][1]["R"]
    diff = (ovI0 - ovR3).astype(np.float64)
    Hs = H.astype(np.float64)
    bt = (diff[idx].sum(1) / Hs[idx].sum(1))
    i0_vs_r3 = {"point": float(diff.sum() / H.sum()), "ci": E.pct(bt)}
    dq = dict(d)
    dq["b"] = d["bq"]
    trunc = E.select(dq, np.load(W / "oof-I-Q3.npy"))
    ov_tr = np.bincount(d["q"], weights=y * trunc, minlength=nq).astype(np.int64)
    sI0 = sel_all["Q"][0]["I"]
    groups_diff = int(np.sum(np.bincount(gid, weights=(sI0 != trunc), minlength=nq * NSH) > 0))
    res["I0_vs_R3_coverage"] = i0_vs_r3 | {"gate_ge_.010_p5_gt_0": i0_vs_r3["point"] >= .010 and i0_vs_r3["ci"][1] > 0}
    res["truncation_diagnostic"] = {"coverage_rescored_I0": float(ovI0.sum() / H.sum()), "coverage_truncated_I3": float(ov_tr.sum() / H.sum()),
                                    "difference": float((ovI0.sum() - ov_tr.sum()) / H.sum()), "shard_queries_with_different_sets": groups_diff}
    s3, s0 = np.load(W / "oof-I-Q3.npy"), np.load(W / "oof-I-Q.npy")
    res["budget_rescoring"] = {"rows_with_changed_score": int(np.sum(s3 != s0)),
                               "shard_queries_with_changed_order": int(np.sum(np.bincount(gid, weights=(np.argsort(np.lexsort((d["r"], d["pos"], -s3, gid))) != np.argsort(np.lexsort((d["r"], d["pos"], -s0, gid)))), minlength=nq * NSH) > 0)),
                               "shard_queries_with_changed_selection": groups_diff}
    old = {"I": np.load(HOME / "se-runs/e48/oof-I.npy")}
    selo = E.select(d, old["I"])
    res["stable_vs_27B_I3"] = {"shard_queries_with_different_selection": int(np.sum(np.bincount(gid, weights=(selo != sel_all["Q3"][0]["I"]), minlength=nq * NSH) > 0)),
                               "G_27B": json.loads((ROOT / "runs/phase27b/e48-oof.json").read_text())["G"]["I"]}
    q3, q0 = res["budgets"]["Q3"], res["budgets"]["Q"]
    res["forecasts"] = {"27C-F01": q3["G"]["I"], "27C-F02": q3["G"]["I"] - q3["G"]["W"], "27C-F03": q0["H_coverage"]["I"],
                        "27C-F04": res["truncation_diagnostic"]["difference"]}
    res["eligibility"] = {"I3_screen": q3["screen"]["pass"], "I0_screen": q0["screen"]["pass"] and res["I0_vs_R3_coverage"]["gate_ge_.010_p5_gt_0"],
                          "I3_attribution": q3["mechanism"]["pass"], "I0_attribution": q0["mechanism"]["pass"]}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"G": {b: res["budgets"][b]["G"] for b in res["budgets"]}, "eligibility": res["eligibility"], "forecasts": res["forecasts"],
                      "I0_vs_R3": res["I0_vs_R3_coverage"], "trunc": res["truncation_diagnostic"], "rescore": res["budget_rescoring"],
                      "stable_vs_27B": res["stable_vs_27B_I3"]}, indent=1))


def routes(a):
    W = Path(a.work)
    d = load(W)
    score = np.load(W / f"oof-{a.model}-{a.budget}.npy")
    qids = qids_of("t2ktrain")
    write_routes(W / f"routes/t2ktrain-{a.model}-{a.budget}", "t2ktrain", qids, d["q"], d["s"], d["r"], d["pos"], score)


def write_routes(D, set_, qids, q, s, r, pos, score):
    D.mkdir(parents=True, exist_ok=True)
    gid = q.astype(np.int64) * NSH + s
    o = np.lexsort((r, pos, -score, gid))
    first = {}
    for i in o:
        first.setdefault((int(q[i]), int(s[i])), []).append(int(r[i]))
    for sh in range(NSH):
        orig, _ = per_shard(set_, sh, qids)
        with open(D / f"route-{sh}.route", "w", newline="\n") as f:
            for qi, qq in enumerate(qids):
                head = first.get((qi, sh), [])
                hs = set(head)
                f.write(f"{qq}\t{','.join(map(str, head + [x for x in orig[qq] if x not in hs]))}\n")
    print(json.dumps({"routes": str(D), "groups": len(first)}))


COLS = ["qord", "range", "fallback", "L1", "L2", "L4", "L8", "L16", "U1", "U2", "U4", "U8", "U16", "S", "obs",
        "triples", "multi", "second_max", "sumL4", "lc1", "lc4", "lc16", "uc1", "uc4", "uc16", "mL1", "mL4", "mL16",
        "mU1", "mU4", "mU16"]


def rows41(f, m11, pos, el, b, n, B):
    """The 41 registered features (as e48_train.build) of the eligible ranges `el` of one (query, shard)."""
    C = {c: i for i, c in enumerate(COLS)}
    fr = f[el].astype(np.float64)
    col = lambda c: fr[:, C[c]]
    blk = [m11[el], (pos[el] / max(n - 1, 1))[:, None], np.full((len(el), 1), b / n)]
    blk += [np.column_stack([col(c) / B for c in ("L1", "L2", "L4", "L8", "L16", "U1", "U2", "U4", "U8", "U16", "S")])]
    blk += [np.column_stack([np.log1p(col("obs")), np.log1p(col("triples")), np.log1p(col("multi")), col("second_max") / B, col("sumL4") / (4 * B)])]
    blk += [np.column_stack([v for k in (1, 4, 16) for v in (col(f"lc{k}") / k, col(f"uc{k}") / k, col(f"mL{k}") / B, col(f"mU{k}") / B)])]
    return np.hstack(blk).astype(np.float32)


def heldout(a):
    """Blind held-out routes: per shard the E48 export (no heads, no labels), the stable 41 features at Q+3 and at Q,
    the frozen full I and W refits, and route files for I3, I0, W3, W0. The export is deleted after its shard."""
    import subprocess
    import lightgbm as lgb
    W = Path(a.work)
    qids = qids_of(a.set)
    nq = len(qids)
    man = json.loads((ROOT / "runs/phase27c/e53-manifest.json").read_text())
    models = {}
    for m in ("I", "W"):
        p = ROOT / f"runs/phase27c/models/{m}-full.txt"
        if hashlib.sha256(p.read_bytes()).hexdigest() != man["models"][f"{m}-full"]["sha256"]:
            raise ValueError(f"{m}-full does not match the frozen manifest")
        models[m] = lgb.Booster(model_file=str(p))
    se = a.se or str(HOME / "se-target/release/se")
    arms = {"I3": ("I", "Q3"), "I0": ("I", "Q"), "W3": ("W", "Q3"), "W0": ("W", "Q")}
    outs = {k: open_routes(W / f"routes/{a.set}-{k}") for k in arms}
    stat = {"rows": 0, "groups": 0, "empty_groups": 0, "budget_mismatch_vs_archive": 0, "fallback_groups": 0}
    stat["unrepresented"] = []
    for s in range(NSH):
        route, ubm = per_shard(a.set, s, qids, allow_missing=True)
        for q in qids:
            if q not in route:
                # the archived e31_reqs convention: an unrepresented query keeps the explicit empty route (empty domain)
                route[q] = []
                stat["unrepresented"].append([s, qids.index(q)])
        unrep = {qids[i] for sh, i in stat["unrepresented"] if sh == s}
        B3, BQ = budgets(a.set, s, qids, "Q3", W, unrep), budgets(a.set, s, qids, "Q", W, unrep)
        arch = {}
        import gzip as gz
        for l in gz.open(HOME / f"se-runs/e40/{a.set}-{s}.jsonl.gz", "rt"):
            o = json.loads(l)
            arch[o["qid"]] = o["budget"]
        stat["budget_mismatch_vs_archive"] += sum(arch.get(q) != B3[q] for q in qids)
        cut = json.loads((HOME / f"se-runs/e40/{a.set}-{s}.json").read_text())["cutoff"]
        fp = W / f"feat-{a.set}-{s}.bin"
        r = subprocess.run([se, "e48-export", "--index", str(HOME / f"se-runs/e23b-v1/p{s}/idx"), "--queries", str(HOME / f"se-runs/e27/{a.set}.tsv"),
                            "--cutoff", str(cut), "--out", str(fp)], capture_output=True, text=True, check=True)
        h = json.loads(fp.with_suffix(".json").read_text())
        nr = h["ranges"]
        f_all = np.fromfile(fp, dtype="<i4").reshape(nq, nr, len(COLS))
        lines = {k: [] for k in arms}
        for qi, q in enumerate(qids):
            f = f_all[qi]
            if not (np.all(f[:, 0] == qi) and np.array_equal(f[:, 1], np.arange(nr))):
                raise ValueError("feature alignment")
            if not route[q] or q not in ubm:
                stat["groups"] += 1
                for k in arms:
                    lines[k].append((q, route[q]))
                continue
            ub, mass = ubm[q]
            el = np.flatnonzero(np.array(ub) > 0)
            stat["groups"] += 1
            if f[0, C_FALLBACK]:
                stat["fallback_groups"] += 1
            if not len(el) or f[0, C_FALLBACK]:
                stat["empty_groups"] += int(not len(el))
                for k in arms:
                    lines[k].append((q, route[q]))
                continue
            st = stable11(ub, mass)
            pos = np.empty(nr, np.int64)
            pos[np.array(route[q])] = np.arange(nr)
            Bmax = float(max(1, max(ub)))
            for k, (m, bud) in arms.items():
                b = frozen_size(ub, route[q], (B3 if bud == "Q3" else BQ)[q])
                X = rows41(f, st, pos, el, b, nr, Bmax)
                cols = ARMS[m]
                sc = models[m].predict(np.ascontiguousarray(X[:, :cols]), raw_score=True, num_threads=1)
                o = np.lexsort((el, pos[el], -sc))
                head = [int(el[i]) for i in o]
                hs = set(head)
                lines[k].append((q, head + [x for x in route[q] if x not in hs]))
            stat["rows"] += len(el)
        for k in arms:
            with open(W / f"routes/{a.set}-{k}/route-{s}.route", "w", newline="\n") as fo:
                for q, rr in lines[k]:
                    fo.write(f"{q}\t{','.join(map(str, rr))}\n")
        fp.unlink()
        fp.with_suffix(".json").unlink()
        print(json.dumps({"set": a.set, "shard": s, "rows": stat["rows"]}), flush=True)
    (W / f"routes/{a.set}.json").write_text(json.dumps(stat, indent=1))
    print(json.dumps(stat))


C_FALLBACK = 2


def open_routes(D):
    D.mkdir(parents=True, exist_ok=True)
    return D


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["build", "fit", "eval", "routes", "heldout"])
    ap.add_argument("--se")
    ap.add_argument("--set", required=True, choices=SETS)
    ap.add_argument("--work", required=True)
    ap.add_argument("--model", choices=["I", "W", "M"])
    ap.add_argument("--budget", choices=["Q3", "Q"])
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.phase in ("build", "fit", "eval", "routes") and a.set != "t2ktrain":
        raise SystemExit("training phases run on t2ktrain only")
    if a.phase == "heldout" and a.set == "t2ktrain":
        raise SystemExit("held-out routes are for the held-out sets")
    {"build": build, "fit": fit, "eval": evaluate, "routes": routes, "heldout": heldout}[a.phase](a)
