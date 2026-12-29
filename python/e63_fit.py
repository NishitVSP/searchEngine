"""28C E63b/E63c (REGISTRY-28C.md), training split only: frozen score map, exact survival targets, L/M models, the
training screen (Decision B). WSL, numpy, LightGBM 4.7.0, the MiniLM judge only for missing pairs.

  e63_fit.py score   --work W --arms B,A,R3,H [--inc N]   score missing pairs of these global heads (one batch file)
  e63_fit.py targets --work W                             targets, DP validation on real queries, 126-column rows
  e63_fit.py fit     --work W                             five-fold L and M, accepted swaps, mixed heads (L, M)
  e63_fit.py screen  --work W --out runs/phase28c/e63b.json    anchors, arms, paired bootstrap, Decision B
"""
import argparse
import gzip
import json
import shutil
import sys
from math import log2
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e63_merge as M  # noqa: E402
import e63_routes as RT  # noqa: E402

NSH, K, SET = 14, 160, "t2ktrain"
TOL = 1e-4
PARAMS = dict(objective="regression", learning_rate=.06, max_depth=3, num_leaves=7, min_data_in_leaf=128, lambda_l2=8.0,
              max_bin=63, feature_fraction=1.0, bagging_fraction=1.0, bagging_freq=0, deterministic=True, force_col_wise=True,
              num_threads=2, seed=63017, verbose=-1)
ROUNDS, ACCEPT = 48, .10
need = RT.need


# ---------------------------------------------------------------- shared views

class Q:
    """All local lists of one split, the archived R3 and H rows and units."""

    def __init__(self, W, set_=SET):
        self.W, self.set = Path(W), set_
        self.qids = RT.qids_of(set_)
        self.LB, self.LA = RT.Lists(self.W, set_, "B"), RT.Lists(self.W, set_, "A")
        self.units = self.LB.units
        self.r3, u3 = RT.archived(set_, self.qids, "b0")
        self.h, uh = RT.archived(set_, self.qids, "h")
        need(u3 == self.units == uh, "units")

    def local(self, qi):
        return [[M.Local(self.LB.rows(s, qi), s, self.units[s]), M.Local(self.LA.rows(s, qi), s, self.units[s])] for s in range(NSH)]

    def heads(self, qi, L=None):
        L = L or self.local(qi)
        out = {"B": M.head_ext(L, [0] * NSH), "A": M.head_ext(L, [1] * NSH)}
        for arm, rows in (("R3", self.r3), ("H", self.h)):
            out[arm] = [e for _, e in M.mixed_head([[rows[qi][s], rows[qi][s]] for s in range(NSH)], self.units, [0] * NSH, K)]
        return out, L

    def lexkeys(self, qi, L):
        """External id -> lexical key from every list available for this query (B/A local, archived R3 and H rows)."""
        kk = {}
        for s in range(NSH):
            for x in L[s]:
                for e, i in x.ext.items():
                    kk.setdefault(e, x.keys[i])
            for rows in (self.r3[qi][s], self.h[qi][s]):
                for r in rows:
                    k = M.key(r, s, self.units[s])
                    need(kk.setdefault(int(r[2]), k) == k, "lexical key conflict")
        return kk


# ---------------------------------------------------------------- score map

def base_map(set_):
    """E40 semantics (e55_score.cached: judge.tsv wins, 1e-4) plus the 27C new pairs of this split, conflict-checked."""
    import e55_score as S
    z = S.cached(set_)
    p = RT.X27C / f"e55/judge-{set_}/judge.tsv"
    for l in open(p):
        s, q, d, v = l.split()
        need(s == set_, "cross-set row")
        v = float(v)
        if (q, d) in z:
            need(abs(z[(q, d)] - v) <= TOL, "27C pair conflicts with the cache")
        else:
            z[(q, d)] = v
    return z


def load_map(W, set_):
    z = base_map(set_)
    for p in sorted((Path(W) / "score").glob(f"{set_}-inc*.tsv")):
        for l in open(p):
            s, q, d, v = l.split()
            v = float(v)
            if (q, d) in z:
                need(abs(z[(q, d)] - v) <= TOL, f"batch {p.name} conflicts")
            else:
                z[(q, d)] = v
    return z


def score(a):
    """Score the missing pairs of the given global heads through e55_score's prep/tokens/score_new in a fresh directory."""
    import e55_score as S
    W = Path(a.work)
    D = Q(W)
    arms = a.arms.split(",")
    heads = {x: {} for x in arms}
    extra = json.loads((W / "mixed-heads.json").read_text()) if any(x in ("L", "M") for x in arms) else {}
    for qi, q in enumerate(D.qids):
        h, _ = D.heads(qi)
        for x in arms:
            heads[x][q] = [str(e) for e in (h[x] if x in h else extra[x][q])]
    z = load_map(W, SET)
    inc = W / f"score/inc{a.inc}"
    if inc.exists():
        shutil.rmtree(inc)
    (inc / "heads").mkdir(parents=True)
    for x in arms:
        with gzip.open(inc / "heads" / f"{SET}-{x}.json.gz", "wt") as f:
            json.dump(heads[x], f)
    ns = argparse.Namespace(work=str(inc), set=SET, arms=",".join(arms))
    S.prep(ns)
    J = inc / f"judge-{SET}"
    todo = [l for l in open(J / "pairs.tsv") if tuple(l.split()[1:3]) not in z]
    (J / "pairs.tsv").write_text("".join(sorted(todo, key=lambda l: (l.split()[1], int(l.split()[2])))), newline="\n")
    print(json.dumps({"inc": a.inc, "arms": arms, "missing": len(todo)}), flush=True)
    if todo:
        S.tokens(ns)
        S.score_new(ns)
        shutil.copy(J / "judge.tsv", W / f"score/{SET}-inc{a.inc}.tsv")
    else:
        (W / f"score/{SET}-inc{a.inc}.tsv").write_text("")
    shutil.rmtree(inc)
    z = load_map(W, SET)
    miss = sum(1 for x in arms for q, ids in heads[x].items() for e in ids if (q, e) not in z)
    need(miss == 0, f"{miss} pairs still missing")


# ---------------------------------------------------------------- targets

def marginal_np(c, k=K):
    """Vectorized marginal (same contract as e63_merge.marginal); integer arithmetic in int64 (max count 2^14)."""
    S = len(c)
    before = np.zeros((S + 1, k), np.int64)
    after = np.zeros((S + 1, k), np.int64)
    before[0, 0] = 1
    after[S, :] = 1
    for i in range(S):
        for h in c[i]:
            if h < k:
                before[i + 1, h:] += before[i, :k - h]
    for i in reversed(range(S)):
        for h in c[i]:
            if h < k:
                after[i, h:] += after[i + 1, :k - h]
    out = []
    for i in range(S):
        def ways(h):
            return 0 if h >= k else int(np.dot(before[i, :k - h], after[i + 1, :k - h][::-1]))
        out.append((ways(c[i][0]), ways(c[i][1])))
    return out


def weights(P, T):
    disc = [1 / log2(1 + j) for j in range(1, len(T) + 1)]
    Z = sum(disc)
    w = {}
    for d in P:
        w[d] = w.get(d, 0.0) + .6 / max(1, len(P))
    for j, d in enumerate(T):
        w[d] = w.get(d, 0.0) + .4 * disc[j] / Z
    return w


def targets(a):
    W = Path(a.work)
    D = Q(W)
    z = load_map(W, SET)
    P = RT.positives(SET, D.qids)
    G = RT.train_groups()
    st = np.load(RT.X27C / "e53/stable.npz")
    import e53_stable as E
    X = E.x_at({k: st[k] for k in ("X3", "bq", "nrs", "s")}, "Q")
    oof = np.load(RT.X27C / "e53/oof-I-Q.npy")
    rows, meta, U = [], [], []
    val = {"queries_checked": 0, "masks": 0, "mismatch": 0, "spot_merges": 0, "spot_mismatch": 0, "sign_changes": 0, "labels": 0}
    checked = 0
    for qi, q in enumerate(D.qids):
        h, L = D.heads(qi)
        kk = D.lexkeys(qi, L)
        union = sorted({e for x in ("B", "A", "R3", "H") for e in h[x]}, key=lambda e: (-z[(q, str(e))], kk[e], e))
        T = union[:10]
        w = weights(P[q], T)
        yM, yL = np.zeros(NSH), np.zeros(NSH)
        cs = {}
        for d, wd in w.items():
            c = M.survival_counts(L, d)
            if c is None:
                continue
            cs[d] = c
            ways = marginal_np(c)
            o, _ = M.owner_of(L, d)
            for s in range(NSH):
                yM[s] += 1000.0 * wd * (ways[s][1] - ways[s][0]) / 2 ** (NSH - 1)
            yL[o] += 1000.0 * wd * (int(L[o][1].has(d)) - int(L[o][0].has(d)))
        props = [s for s in range(NSH) if G[(qi, s)]["prop"] is not None]
        if props and checked < 2 and any(v > 0 for d, v in w.items() if d in cs):
            checked += 1
            val["queries_checked"] += 1
            for d, c in cs.items():
                ways = marginal_np(c)
                cnt = [[0, 0] for _ in range(NSH)]
                for m in range(1 << NSH):
                    bits = [(m >> s) & 1 for s in range(NSH)]
                    if M.survives(c, bits):
                        for s in range(NSH):
                            cnt[s][bits[s]] += 1
                    val["masks"] += 1
                val["mismatch"] += sum(int(tuple(cnt[s]) != tuple(ways[s])) for s in range(NSH))
            for j in range(64):
                m = 257 * j
                bits = [(m >> s) & 1 for s in range(NSH)]
                head = set(M.head_ext(L, bits))
                for d, c in cs.items():
                    val["spot_merges"] += 1
                    val["spot_mismatch"] += int((d in head) != M.survives(c, bits))
        for s in props:
            g = G[(qi, s)]
            drop, add = g["prop"]
            ia, idr = g["rows"][add], g["rows"][drop]
            za, zd = float(oof[ia]), float(oof[idr])
            r = np.concatenate([X[ia], X[idr], X[ia] - X[idr], np.array([za, zd, za - zd], np.float64).astype(np.float32)]).astype(np.float32)
            need(r.shape == (126,) and np.isfinite(r).all(), "nonfinite feature row")
            rows.append(r)
            meta.append((qi, s, add, drop))
            val["labels"] += 1
            val["sign_changes"] += int((yM[s] > 1e-10 and yL[s] < -1e-10) or (yM[s] < -1e-10 and yL[s] > 1e-10))
            U.append((yM[s], yL[s]))
    need(val["mismatch"] == 0 and val["spot_mismatch"] == 0, f"DP validation failed: {val}")
    Y = np.array(U)
    np.savez(W / "targets.npz", X=np.array(rows, np.float32), meta=np.array(meta, np.int64), yM=Y[:, 0], yL=Y[:, 1])
    (W / "targets.json").write_text(json.dumps(val, indent=1))
    print(json.dumps(val))


# ---------------------------------------------------------------- fit and mixed heads

def fit(a):
    import lightgbm as lgb
    W = Path(a.work)
    D = Q(W)
    t = np.load(W / "targets.npz")
    X, meta = t["X"], t["meta"]
    st = np.load(RT.X27C / "e53/stable.npz")
    fold = st["fold"][meta[:, 0]]
    n_per_q = np.bincount(meta[:, 0], minlength=len(D.qids))
    wt = 1.0 / n_per_q[meta[:, 0]]
    wt = wt / wt.mean()
    pred = {"M": np.zeros(len(X)), "L": np.zeros(len(X))}
    info = {"lightgbm": lgb.__version__, "params": PARAMS, "rounds": ROUNDS, "folds": {}}
    for arm, y in (("M", t["yM"]), ("L", t["yL"])):
        for f in range(5):
            tr, te = fold != f, fold == f
            ds = lgb.Dataset(X[tr], y[tr], weight=wt[tr], params={"max_bin": 63}, free_raw_data=False)
            b = lgb.train(PARAMS, ds, num_boost_round=ROUNDS)
            pred[arm][te] = b.predict(X[te], raw_score=True, num_threads=2)
            info["folds"][f"{arm}{f}"] = {"train_rows": int(tr.sum()), "test_rows": int(te.sum()), "trees": b.num_trees(),
                                          "constant": bool(np.ptp(pred[arm][te]) == 0) if te.any() else None}
    acc = {k: v > ACCEPT for k, v in pred.items()}
    mixed = {"L": {}, "M": {}}
    for arm in ("L", "M"):
        bits = np.zeros((len(D.qids), NSH), np.int8)
        sel = meta[acc[arm]]
        bits[sel[:, 0], sel[:, 1]] = 1
        np.save(W / f"bits-{arm}.npy", bits)
        for qi, q in enumerate(D.qids):
            L = D.local(qi)
            mixed[arm][q] = [str(e) for e in M.head_ext(L, bits[qi].tolist())]
        info[f"accepted_{arm}"] = int(acc[arm].sum())
    info["eligible"] = int(len(X))
    np.savez(W / "pred.npz", M=pred["M"], L=pred["L"], fold=fold)
    (W / "mixed-heads.json").write_text(json.dumps(mixed))
    (W / "fit.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: v for k, v in info.items() if k != "folds"}))


# ---------------------------------------------------------------- screen

def screen(a):
    import e48_eval as E
    import e55_score as S
    W = Path(a.work)
    D = Q(W)
    z = load_map(W, SET)
    P = RT.positives(SET, D.qids)
    mixed = json.loads((W / "mixed-heads.json").read_text())
    t = np.load(W / "targets.npz")
    st = np.load(RT.X27C / "e53/stable.npz")
    fold_q = st["fold"]
    arms = ["B", "A", "L", "M", "R3", "H"]
    per = {x: [] for x in arms}
    hit = {x: [] for x in arms}
    rec = {x: [] for x in arms}
    ideal = {x: [] for x in arms}
    Uq = {x: [] for x in arms}
    bits = {"B": None, "A": None, "L": np.load(W / "bits-L.npy"), "M": np.load(W / "bits-M.npy")}
    Hov = {x: [] for x in arms}
    for qi, q in enumerate(D.qids):
        h, L = D.heads(qi)
        h = {x: [str(e) for e in v] for x, v in h.items()}
        h["L"], h["M"] = mixed["L"][q], mixed["M"][q]
        kk = D.lexkeys(qi, L)
        union = sorted({int(e) for x in ("B", "A", "R3", "H") for e in h[x]}, key=lambda e: (-z[(q, str(e))], kk[e], e))
        w = weights(P[q], union[:10])
        Hs = set(h["H"])
        for x in arms:
            ids = h[x]
            need(len(ids) == K and len(set(ids)) == K, f"{x} head size")
            miss = [e for e in ids if (q, e) not in z]
            need(not miss, f"{x}: {len(miss)} missing logits")
            order = [int(e) for _, _, e in sorted((-z[(q, e)], i, int(e)) for i, e in enumerate(ids))]
            per[x].append(S.mrr10(order, P[q]))
            s = {int(e) for e in ids}
            hit[x].append(float(bool(s & P[q])))
            rec[x].append(len(s & P[q]) / len(P[q]) if P[q] else 0.0)
            ideal[x].append(float(bool(s & P[q])))
            Uq[x].append(sum(v for d, v in w.items() if d in s))
            Hov[x].append(len(set(ids) & Hs) / K)
    n = len(D.qids)
    anchors = {"B": (float(np.mean(per["B"])), int(sum(hit["B"]))), "R3": (float(np.mean(per["R3"])), int(sum(hit["R3"])))}
    ctrl = {"B_mrr_drift": abs(anchors["B"][0] - .3414176587301587), "R3_mrr_drift": abs(anchors["R3"][0] - .3356145833333333),
            "B_hits": anchors["B"][1], "R3_hits": anchors["R3"][1]}
    ctrl["ok"] = ctrl["B_mrr_drift"] <= .0005 and ctrl["R3_mrr_drift"] <= .0005 and ctrl["B_hits"] == 1090 and ctrl["R3_hits"] == 1060
    cache = W / "xs48051.npy"
    if not cache.exists():
        np.save(cache, E.xs_indices(48051, 20000, n).reshape(20000, n))
    idx = np.load(cache)
    arr = {x: np.array(v) for x, v in per.items()}
    diffs = {}
    for x, y in (("A", "B"), ("L", "B"), ("M", "B"), ("M", "A"), ("M", "L"), ("M", "R3"), ("B", "R3"), ("H", "B")):
        d = arr[x] - arr[y]
        diffs[f"{x}-{y}"] = {"mean": float(d.mean()), "pct": E.pct(d[idx].mean(1)), "wins": int((d > 0).sum()), "ties": int((d == 0).sum()),
                             "losses": int((d < 0).sum()), "net_hits": int(sum(hit[x]) - sum(hit[y])),
                             "folds": [float(d[fold_q == f].mean()) for f in range(5)]}
    eligible = len(t["meta"])
    acc = {x: int(bits[x].sum()) for x in ("L", "M")}
    Um = {x: float(np.mean(Uq[x])) for x in arms}
    dB = diffs["M-B"]
    gate = {"M-B_mrr_ge_.0010": dB["mean"] >= .0010, "M-B_net_hits_ge_0": dB["net_hits"] >= 0,
            "folds_nonneg_ge_3": sum(f >= 0 for f in dB["folds"]) >= 3, "M-B_p5_ge_-.0015": dB["pct"][1] >= -.0015,
            "M-A_mrr_ge_.0005": diffs["M-A"]["mean"] >= .0005, "M-L_mrr_ge_.0005": diffs["M-L"]["mean"] >= .0005,
            "M-L_proxy_gt_0": Um["M"] - Um["L"] > 0, "swap_fraction_in_[.02,.60]": .02 <= acc["M"] / eligible <= .60,
            "controls_ok": ctrl["ok"]}
    res = {"queries": n, "controls": ctrl, "mean": {x: float(arr[x].mean()) for x in arms}, "positive_bearing": {x: int(sum(hit[x])) for x in arms},
           "macro_recall160": {x: float(np.mean(rec[x])) for x in arms}, "ideal_binary_mrr10": {x: float(np.mean(ideal[x])) for x in arms},
           "H_overlap": {x: float(np.mean(Hov[x])) for x in arms}, "proxy_U": Um, "accepted": acc, "eligible": eligible,
           "swap_fraction": {x: acc[x] / eligible for x in acc}, "diffs": diffs, "decision_B": {"checks": gate, "pass": all(gate.values())}}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    np.savez(W / "per-query-train.npz", **{f"mrr_{x}": arr[x] for x in arms}, **{f"hit_{x}": np.array(hit[x]) for x in arms},
             **{f"U_{x}": np.array(Uq[x]) for x in arms})
    print(json.dumps({k: res[k] for k in ("controls", "mean", "positive_bearing", "swap_fraction", "decision_B")}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["score", "targets", "fit", "screen"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--arms")
    ap.add_argument("--inc", type=int, default=1)
    ap.add_argument("--out")
    a = ap.parse_args()
    {"score": score, "targets": targets, "fit": fit, "screen": screen}[a.phase](a)
