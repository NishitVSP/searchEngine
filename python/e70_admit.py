"""28F E70 (REGISTRY-28F.md): exact admission probabilities of the E67 all-stay head under balanced Tall moves, and a
frozen test of whether they reorder the head better than simpler controls. Training 1,600 only; no new judgments.

For a query and a document d of the all-stay lexical head H (K = 160), over Omega = all balanced Tall vectors (equal
weight): Z = |Omega|, M(d) = vectors whose owner action contains d, A(d) = vectors with d in the global lexical top K
(earlier hits counted with bisect_left on the exact key L). 1 <= A <= M <= Z on H.

  e70_admit.py test                                   synthetic exhaustive checks (seed 70029) and mutants
  e70_admit.py phase1 --w28c W --work W67T --x-work W67X --out SEALED.json.gz --log LOG.json   labels blocked
  e70_admit.py phase2 --w28c W --work W67T --x-work W67X --sealed SEALED.json.gz --log LOG.json --out RESULT.json
"""
import argparse
import gzip
import hashlib
import itertools
import json
import math
import random
import sys
from bisect import bisect_left, bisect_right
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
K_DEFAULT, J = 160, 10
ARMS = ("J", "Rank", "Local", "Global")


class Bad(ValueError):
    pass


def need(c, msg):
    if not c:
        raise Bad(msg)


# ---------------------------------------------------------------- exact counts

def _poly(deltas, S):
    p = np.zeros(2 * S + 1, np.int64)
    for d in deltas:
        p[S + d] += 1
    return p


def _conv(a, b, S):
    full = np.convolve(a, b)            # length 4S+1, centre at 2S
    return full[S:3 * S + 1]           # balances -S..S (|balance| <= S always)


def counts(qq, docs=None, K=K_DEFAULT, mutant=None):
    """{doc: (A, M)} and Z for a query {"shards": [[{"rows": [(L, ext)], "delta"}...]...]}. Exact int64."""
    sh = qq["shards"]
    S = len(sh)
    acts = sh
    if mutant == "merge":               # mutant: actions with identical rows merged (multiplicity lost)
        acts = []
        for x in sh:
            seen, out = set(), []
            for a in x:
                k = tuple(a["rows"])          # identical rows merged whatever their delta
                if k not in seen:
                    seen.add(k)
                    out.append(a)
            acts.append(out)
    keys = [[[r[0] for r in a["rows"]] for a in x] for x in acts]
    has = [[{r[1] for r in a["rows"]} for a in x] for x in acts]
    owner, L = {}, {}
    for s, x in enumerate(acts):
        for a in x:
            for Lk, e in a["rows"]:
                need(owner.setdefault(e, s) == s, "a document in two shards")
                need(L.setdefault(e, Lk) == Lk, "a document with two keys")
    polys = [_poly([a["delta"] for a in x], S) for x in acts]
    one = np.zeros(2 * S + 1, np.int64); one[S] = 1
    pre, suf = [one], [one] * (S + 1)
    for s in range(S):
        pre.append(_conv(pre[-1], polys[s], S))
    for s in range(S - 1, -1, -1):
        suf[s] = _conv(polys[s], suf[s + 1], S)
    Z = int(pre[S][S]) if mutant != "nobalance" else int(pre[S].sum())
    out = {}
    for d in (docs if docs is not None else sorted(owner, key=lambda e: L[e])):
        o = owner[d]
        allowed = [[(i, a) for i, a in enumerate(acts[s]) if s != o or (d in has[s][i] or mutant == "noowner")] for s in range(S)]
        others = _conv(pre[o], suf[o + 1], S)
        if mutant == "nobalance":
            M = int(sum(others.sum() for _ in allowed[o]))
        else:
            M = int(sum(others[S - a["delta"]] for _, a in allowed[o] if abs(a["delta"]) <= S))
        cut = bisect_right if mutant == "le" else bisect_left
        n = [[(a["delta"], cut(keys[s][i], L[d])) for i, a in allowed[s]] for s in range(S)]
        if sum(max((j for _, j in x), default=0) for x in n) < K and mutant != "nobalance":
            A = M
        else:
            dp = np.zeros((2 * S + 1, K), np.int64)
            dp[S, 0] = 1
            for x in n:
                nxt = np.zeros_like(dp)
                for dl, j in x:
                    if j >= K:
                        continue
                    if dl >= 0:
                        nxt[dl:, j:] += dp[:2 * S + 1 - dl, :K - j]
                    else:
                        nxt[:dl, j:] += dp[-dl:, :K - j]
                dp = nxt
            A = int(dp.sum()) if mutant == "nobalance" else int(dp[S].sum())
        out[d] = (A, M)
    return out, Z


def reference(qq, K=K_DEFAULT):
    """Exhaustive enumeration of every balanced vector (small cases only)."""
    sh = qq["shards"]
    owner = {}
    for s, x in enumerate(sh):
        for a in x:
            for _, e in a["rows"]:
                owner[e] = s
    Z, A, M = 0, {}, {}
    for ch in itertools.product(*[range(len(x)) for x in sh]):
        acts = [sh[s][i] for s, i in enumerate(ch)]
        if sum(a["delta"] for a in acts) != 0:
            continue
        Z += 1
        rows = sorted(r for a in acts for r in a["rows"])
        head = {e for _, e in rows[:K]}
        for s, a in enumerate(acts):
            for _, e in a["rows"]:
                M[e] = M.get(e, 0) + 1
                A[e] = A.get(e, 0) + (e in head)
    return {e: (A.get(e, 0), M[e]) for e in M}, Z


def streamed(qq, K=K_DEFAULT, chunk=60000):
    """Vectorized enumeration of every balanced vector for the two real validation queries (e67_tall.enumerate_all's
    lexical-membership path): local-presence and global-inclusion numerators for every union document."""
    sh = qq["shards"]
    rows = sorted({r for x in sh for a in x for r in a["rows"]})
    idx = {r: i for i, r in enumerate(rows)}
    n, S = len(rows), len(sh)
    Amax = max(len(x) for x in sh)
    hold = np.zeros((S, Amax, n), bool)
    dl = np.zeros((S, Amax), np.int64)
    for s, x in enumerate(sh):
        for i, a in enumerate(x):
            dl[s, i] = a["delta"]
            for r in a["rows"]:
                hold[s, i, idx[r]] = True
    cnt = hold.cumsum(2).astype(np.int32)
    ch = np.zeros((1, 0), np.int8)
    for s in range(S):
        k = len(sh[s])
        ch = np.concatenate([np.repeat(ch, k, 0), np.tile(np.arange(k, dtype=np.int8), len(ch))[:, None]], 1)
    ch = ch[dl[np.arange(S)[None, :], ch].sum(1) == 0]
    owner = np.array([r[0][1] for r in rows])
    A = np.zeros(n, np.int64)
    M = np.zeros(n, np.int64)
    for c0 in range(0, len(ch), chunk):
        c = ch[c0:c0 + chunk].astype(np.int64)
        tot = np.zeros((len(c), n), np.int32)
        for s in range(S):
            tot += cnt[s][c[:, s]]
        p = np.where((tot >= K).any(1), (tot >= K).argmax(1), n - 1)
        present = hold[owner, c[:, owner], np.arange(n)[None, :]]
        M += present.sum(0)
        A += (present & (np.arange(n)[None, :] <= p[:, None])).sum(0)
    return {r[1]: (int(A[i]), int(M[i])) for i, r in enumerate(rows)}, len(ch)


# ---------------------------------------------------------------- synthetic validation

def synth(rng):
    S = rng.randint(1, 5)
    K = rng.choice([1, 2, 3, 4, 6])
    sh, ext = [], 0
    for s in range(S):
        pool = []
        for i in range(rng.randint(0, 3 * K + 3)):              # zero rows possible (absent worker)
            sc = rng.randint(0, 5)                              # many equal first components: ties broken by (s, i)
            pool.append(((-sc, s, i), ext)); ext += 1
        def pick():
            return sorted(rng.sample(pool, k=min(len(pool), rng.randint(0, len(pool)))))[:K + rng.randint(0, 2)]
        stay = pick()
        acts = [{"rows": stay, "delta": 0}]
        r = rng.random()
        if r < .2:
            pass                                                # missing actions: stay only
        elif r < .35:
            acts += [{"rows": list(stay), "delta": -1}, {"rows": list(stay), "delta": 1}]   # no-op multiplicity
        else:
            if rng.random() < .8:
                acts.append({"rows": pick(), "delta": -1})
            if rng.random() < .8:
                acts.append({"rows": pick(), "delta": 1})
        sh.append(acts)
    return {"shards": sh}, K


def test(n=500):
    rng = random.Random(70029)
    done, kinds = 0, {"k1": 0, "single": 0, "multi": 0, "absent": 0}
    caught = {m: False for m in ("le", "noowner", "nobalance", "merge")}
    while done < n:
        qq, K = synth(rng)
        ref, Z = reference(qq, K)
        if not ref:
            continue
        got, Z2 = counts(qq, None, K)
        need(Z == Z2, f"Z {Z} != {Z2} on case {done}")
        st, Z3 = streamed(qq, K)
        need(Z3 == Z and all(st[d] == v for d, v in ref.items() if v[1] > 0), f"streamed reference differs on case {done}")
        for d, (A, M) in ref.items():
            if M == 0:
                continue
            need(got[d] == (A, M), f"case {done} doc {d}: {got[d]} != {(A, M)}")
            need(1 <= M <= Z and 0 <= A <= M, "bounds")
        for m in caught:
            if not caught[m]:
                try:
                    bad, Zb = counts(qq, None, K, mutant=m)
                    caught[m] = Zb != Z or any(bad.get(d) != v for d, v in ref.items() if v[1] > 0)
                except Bad:
                    caught[m] = True
        kinds["k1"] += K == 1
        kinds["single"] += len(qq["shards"]) == 1
        kinds["multi"] += any(len(x) == 3 and x[1]["rows"] == x[0]["rows"] for x in qq["shards"])
        kinds["absent"] += any(not x[0]["rows"] for x in qq["shards"])
        done += 1
    need(all(caught.values()), f"mutants not caught: {caught}")
    need(all(v > 0 for v in kinds.values()), f"case kinds {kinds}")
    return done, kinds, caught


# ---------------------------------------------------------------- real data: phase 1 (labels blocked) and phase 2

def _block_labels():
    import builtins
    import e63_routes as RT
    real_open = builtins.open

    def guarded(f, *a, **k):
        if "qrels" in str(f).lower():
            raise Bad("labels are blocked in phase 1")
        return real_open(f, *a, **k)
    builtins.open = guarded
    RT.positives = lambda *a, **k: (_ for _ in ()).throw(Bad("labels are blocked in phase 1"))


def _load(a):
    import e67_t as TT
    import e67_tall as TA
    t = TT.T(a)
    z = TA.scores(a)
    union = json.loads((Path(a.work) / "tall-union.json").read_text())
    return t, z, union, TA


def phase1(a):
    _block_labels()
    t, z, union, TA = _load(a)
    roster = hashlib.sha256(json.dumps(list(t.qids)).encode()).hexdigest()
    need(len(t.qids) == 1600 and set(union) == set(t.qids), "roster")
    h = hashlib.sha256()
    for q in t.qids:
        h.update(json.dumps([q, union[q]], separators=(",", ":")).encode())
    seals = json.loads((Path(a.repo) / "runs/phase28d/e67-tall-seal.json").read_text())
    need(h.hexdigest() == seals["ordered_union_sha256"], "Tall union hash")
    need(sum(len(union[q]) for q in t.qids) == 278599, "union entries")
    n_t1, n_tall, out, checks = 0, 0, {}, []
    for qi, q in enumerate(t.qids):
        qq, acts = TA.query(t, qi)
        need(all(x[0]["label"] == "stay" for x in qq["shards"]), "action 0 is stay")
        n_t1 += sum(1 for _ in t.vectors(acts))
        stay = sorted(r for x in qq["shards"] for r in x[0]["rows"])
        H = [e for _, e in stay[:K_DEFAULT]]
        need(len(H) == K_DEFAULT, "short head")
        c, Z = counts(qq, H)
        n_tall += Z
        Lof = {e: Lk for x in qq["shards"] for a_ in x for Lk, e in a_["rows"]}
        rec = []
        for r, e in enumerate(H, 1):
            A, M = c[e]
            need(1 <= A <= M <= Z, "1 <= A <= M <= Z")
            zz = z[(q, str(e))]
            need(math.isfinite(zz), "finite logit")
            rec.append([str(e), r, zz, A, M])
        sc = {"J": [x[2] for x in rec], "Rank": [x[2] - .25 * (x[1] - 1) / 159 for x in rec],
              "Local": [x[2] + .75 * math.log(x[4] / Z) for x in rec], "Global": [x[2] + .75 * math.log(x[3] / Z) for x in rec]}
        order = {k: [rec[i][0] for i in sorted(range(len(rec)), key=lambda i: (-v[i], Lof[H[i]]))] for k, v in sc.items()}
        out[q] = {"Z": Z, "head": rec, "order": order}
        if len(checks) < 2 and qi in (0, 1):
            full, Zf = counts(qq, None)
            ref, Zr = streamed(qq)
            need(Zr == Z == Zf, "Z in streamed check")
            diff = sum(full[e] != ref[e] for e in ref)
            mass = sum(v[0] for v in full.values())
            checks.append({"query_ordinal": qi, "vectors": Z, "docs": len(ref), "numerator_differences": diff, "mass_identity": mass == K_DEFAULT * Z})
            need(diff == 0 and mass == K_DEFAULT * Z, f"exhaustive check failed on query {qi}")
        if qi % 200 == 0:
            print("query", qi, flush=True)
    need(n_t1 == 292761 and n_tall == 985518750, f"vector counts {n_t1} {n_tall}")
    digests = {k: hashlib.sha256(json.dumps([out[q]["order"][k] for q in t.qids]).encode()).hexdigest() for k in ARMS}
    shares = sum(1 for q in out for x in out[q]["head"] if x[3] < x[4])
    feat = {"share_displaced": shares / (1600 * K_DEFAULT), "A_eq_M": 1600 * K_DEFAULT - shares,
            "min_log_A_over_Z": min(math.log(x[3] / out[q]["Z"]) for q in out for x in out[q]["head"])}
    with gzip.open(a.out, "wt") as f:
        json.dump(out, f)
    sealed = hashlib.sha256(Path(a.out).read_bytes()).hexdigest()
    import datetime
    log = {"phase": 1, "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "labels": "blocked",
           "program_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "roster_sha256": roster,
           "tall_union_sha256": seals["ordered_union_sha256"], "t1_vectors": n_t1, "tall_vectors": n_tall, "union_entries": 278599,
           "sealed_file_sha256": sealed, "arm_order_digests": digests, "features": feat, "exhaustive_checks": checks,
           "config": {"K": K_DEFAULT, "rank_w": .25, "log_w": .75}}
    Path(a.log).write_text(json.dumps(log, indent=1) + "\n", newline="\n")
    print(json.dumps(log, indent=1))


def phase2(a):
    import e48_eval as E
    import e63_routes as RT
    log = json.loads(Path(a.log).read_text())
    need(hashlib.sha256(Path(a.sealed).read_bytes()).hexdigest() == log["sealed_file_sha256"], "sealed file changed")
    out = json.loads(gzip.open(a.sealed, "rt").read())
    qids = sorted(out)
    P = RT.positives("t2ktrain", qids)
    rr = lambda order, q: next((2520 // i for i, e in enumerate(order[:J], 1) if int(e) in P[q]), 0)
    R = {k: np.array([rr(out[q]["order"][k], q) for q in qids], np.int64) for k in ARMS}
    e67 = json.loads((Path(a.repo) / "runs/phase28d/e67-tall.json").read_text())
    need(abs(R["J"].mean() / 2520 - e67["B_mrr"]) < 1e-12, f"J does not reproduce the E67 all-stay control: {R['J'].mean() / 2520} vs {e67['B_mrr']}")
    idx = E.xs_indices(48051, 20000, len(qids)).reshape(20000, len(qids))
    first = lambda order, q: next((i for i, e in enumerate(order, 1) if int(e) in P[q]), None)
    res = {"queries": len(qids), "mrr": {k: float(v.mean() / 2520) for k, v in R.items()}, "diffs": {}}
    for k in ("J", "Local", "Rank"):
        d = (R["Global"] - R[k]) / 2520
        res["diffs"][f"Global-{k}"] = {"mean": float(d.mean()), "pct": E.pct(d[idx].mean(1)), "wins": int((d > 0).sum()),
                                       "ties": int((d == 0).sum()), "losses": int((d < 0).sum())}
    res["changed_top10_global_local"] = sum(out[q]["order"]["Global"][:J] != out[q]["order"]["Local"][:J] for q in qids)
    res["changed_top10_global_J"] = sum(out[q]["order"]["Global"][:J] != out[q]["order"]["J"][:J] for q in qids)
    res["changed_first_positive_global_J"] = sum(first(out[q]["order"]["Global"], q) != first(out[q]["order"]["J"], q) for q in qids)
    res["share_displaced"] = log["features"]["share_displaced"]
    g = res["diffs"]
    res["continue"] = (g["Global-J"]["mean"] >= .0010 and g["Global-J"]["pct"][1] > 0 and g["Global-Local"]["mean"] >= .0005
                       and g["Global-Rank"]["mean"] >= .0005 and res["changed_top10_global_local"] >= 20)
    res["forecasts"] = {"Q01": 0, "Q02": res["share_displaced"], "Q03": res["changed_top10_global_local"],
                        "Q04": g["Global-J"]["mean"], "Q05": g["Global-Local"]["mean"], "Q06": g["Global-Rank"]["mean"], "Q07": g["Global-J"]["wins"]}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["test", "phase1", "phase2"])
    ap.add_argument("--w28c"); ap.add_argument("--work"); ap.add_argument("--x-work", dest="x_work")
    ap.add_argument("--out"); ap.add_argument("--log"); ap.add_argument("--sealed")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    a = ap.parse_args()
    if a.phase == "test":
        d, k, c = test()
        print(json.dumps({"cases": d, "kinds": k, "mutants_caught": c}))
    else:
        {"phase1": phase1, "phase2": phase2}[a.phase](a)
