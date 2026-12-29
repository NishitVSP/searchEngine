"""28D E67 X family on the training 1,600 (REGISTRY-28D-E67.md): the score-safe union (every document that can sort
before the latest feasible K-th document of any legal vector) and the missing-pair preflight, with no label opened.

  e67_x.py preflight --w28c W28C --out OUT.json        counts only (no grades)
  e67_x.py seal      --w28c W28C --out SEAL.json       ordered union hashes, committed before any scoring or label
  e67_x.py score     --w28c W28C --work W               the missing pairs of the union (one batch file under W)
  e67_x.py hist      --w28c W28C --work W --out OUT.json   labels opened: exact X / X1 histograms, DP cross-checks
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e63_merge as M  # noqa: E402
import e63_routes as RT  # noqa: E402

NSH, K = 14, 160


def safe_union(L):
    """Union of local rows (sorted by L) up to the first position where even the minimum over legal vectors reaches K.
    Incremental per-action counts: each row raises the counts of the actions that hold it on its owner shard."""
    mem = {}
    for s in range(NSH):
        for a in (0, 1):
            for k, e in zip(L[s][a].keys, L[s][a].ext):
                mem.setdefault((k, e), []).append((s, a))
    rows = sorted(mem)
    cnt = [[0, 0] for _ in range(NSH)]
    mx = mn = 0
    lo = hi = None
    for i, r in enumerate(rows):
        for s, a in mem[r]:
            omx, omn = max(cnt[s]), min(cnt[s])
            cnt[s][a] += 1
            mx += max(cnt[s]) - omx
            mn += min(cnt[s]) - omn
        if lo is None and mx >= K:
            lo = i
        if mn >= K:
            hi = i
            break
    return rows[: (hi + 1 if hi is not None else len(rows))], lo, hi


def preflight(a):
    import e63_fit as F
    W = Path(a.w28c)
    D = F.Q(W)
    z = F.load_map(W, "t2ktrain")
    tot = miss = short = 0
    per = []
    for qi, q in enumerate(D.qids):
        L = D.local(qi)
        u, lo, hi = safe_union(L)
        if hi is None:
            short += 1
        m = sum(1 for _, e in u if (q, str(e)) not in z)
        tot += len(u)
        miss += m
        per.append(len(u))
    res = {"queries": len(D.qids), "union_docs": tot, "missing_pairs": miss, "queries_without_min_cutoff": short,
           "max_union": max(per), "mean_union": tot / len(per)}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


def unions(W28C):
    import e63_fit as F
    D = F.Q(Path(W28C))
    out = []
    for qi, q in enumerate(D.qids):
        L = D.local(qi)
        u, lo, hi = safe_union(L)
        RT.need(hi is not None, "no feasible cutoff")
        out.append((q, L, u))
    return D, out


def seal(a):
    import hashlib
    D, U = unions(a.w28c)
    h = hashlib.sha256()
    n = 0
    for q, _, u in U:
        h.update(json.dumps([q, [str(e) for _, e in u]], separators=(",", ":")).encode())
        n += len(u)
    res = {"queries": len(U), "union_docs": n, "ordered_union_sha256": h.hexdigest(), "order": "roster; union sorted by lexical key",
           "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "e63_merge_sha256": hashlib.sha256((Path(__file__).parent / "e63_merge.py").read_bytes()).hexdigest()}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


def score(a):
    import gzip
    import shutil
    import e55_score as S
    import e63_fit as F
    W = Path(a.work)
    D, U = unions(a.w28c)
    z = F.load_map(Path(a.w28c), "t2ktrain")
    inc = W / "score/inc-e67x"
    if inc.exists():
        shutil.rmtree(inc)
    (inc / "heads").mkdir(parents=True)
    with gzip.open(inc / "heads/t2ktrain-U67.json.gz", "wt") as f:
        json.dump({q: [str(e) for _, e in u] for q, _, u in U}, f)
    ns = argparse.Namespace(work=str(inc), set="t2ktrain", arms="U67")
    S.prep(ns)
    J = inc / "judge-t2ktrain"
    todo = [l for l in open(J / "pairs.tsv") if tuple(l.split()[1:3]) not in z]
    (J / "pairs.tsv").write_text("".join(sorted(todo, key=lambda l: (l.split()[1], int(l.split()[2])))), newline="\n")
    print(json.dumps({"missing": len(todo)}), flush=True)
    if todo:
        S.tokens(ns)
        S.score_new(ns)
        shutil.copy(J / "judge.tsv", W / "score/t2ktrain-e67x.tsv")
    shutil.rmtree(inc)


def load_scores(a):
    import e63_fit as F
    z = F.load_map(Path(a.w28c), "t2ktrain")
    p = Path(a.work) / "score/t2ktrain-e67x.tsv"
    if p.exists():
        for l in open(p):
            s, q, d, v = l.split()
            v = float(v)
            if (q, d) in z:
                RT.need(abs(z[(q, d)] - v) <= 1e-4, "e67 batch conflicts")
            else:
                z[(q, d)] = v
    return z


def enumerate_x(L, u, logit, P, real):
    """All 2^14 masks by vectorized prefix selection: (edits, bin) histogram, per-mask first-positive rank (0 = none),
    real-edit counts and dummy flags. Independent of the pivot/target DP."""
    import numpy as np
    n = len(u)
    idx = {r: i for i, r in enumerate(u)}
    hold = np.zeros((NSH, 2, n), bool)
    for s in range(NSH):
        for a in (0, 1):
            for k, e in zip(L[s][a].keys, L[s][a].ext):
                i = idx.get((k, e))
                if i is not None:
                    hold[s, a, i] = True
    cnt = hold.cumsum(2).astype(np.int32)
    masks = np.arange(1 << NSH, dtype=np.int64)
    bits = ((masks[:, None] >> np.arange(NSH)) & 1).astype(np.int8)          # bit s = action of shard s
    tot = np.zeros((1 << NSH, n), np.int32)
    for s in range(NSH):
        tot += np.where(bits[:, s:s + 1] == 1, cnt[s, 1][None, :], cnt[s, 0][None, :])
    RT.need(bool((tot[:, -1] >= K).all()), "short head")
    p = (tot >= K).argmax(1)
    owner = np.array([r[0][1] for r in u])
    held = np.where(bits[:, owner] == 1, hold[owner, 1, np.arange(n)][None, :], hold[owner, 0, np.arange(n)][None, :])
    inh = held & (np.arange(n)[None, :] <= p[:, None])
    RT.need(bool((inh.sum(1) == K).all()), "head size")
    V = [(-logit[e], r[0]) for r in u for e in [r[1]]]
    order = sorted(range(n), key=lambda i: V[i])
    rankpos = np.empty(n, np.int64)
    rankpos[order] = np.arange(n)
    pos = [i for i in order if u[i][1] in P]
    rank = np.zeros(1 << NSH, np.int64)
    done = np.zeros(1 << NSH, bool)
    for i in pos:
        hit = inh[:, i] & ~done
        if hit.any():
            better = rankpos < rankpos[i]
            rank[hit] = 1 + inh[hit][:, better].sum(1)
            done |= hit
    edits = (bits * real[None, :]).sum(1)
    dummy = (bits * (1 - real)[None, :]).sum(1)
    return rank, edits, dummy


def hist(a):
    import numpy as np
    import e67_count as C
    D, U = unions(a.w28c)
    z = load_scores(a)
    P = RT.positives("t2ktrain", D.qids)
    G = RT.train_groups()
    rows, dp_checks = [], []
    rr = lambda r: np.where((r >= 1) & (r <= 10), 2520 // np.maximum(r, 1), 0)
    for qi, (q, L, u) in enumerate(U):
        logit = {e: z[(q, str(e))] for _, e in u}
        real = np.array([int(G[(qi, s)]["prop"] is not None) for s in range(NSH)], np.int8)
        rank, edits, dummy = enumerate_x(L, u, logit, P[q], real)
        num = rr(rank)
        x1 = (dummy == 0) & (edits <= 1)
        b = int(num[0])
        rows.append({"B": b, "B_pos": int(rank[0] > 0), "X_best": int(num.max()), "X_uniform": float(num.mean()),
                     "X1_best": int(num[x1].max()), "X1_uniform": float(num[x1].mean()), "X_any_pos": int((rank > 0).any()),
                     "beat": int((num > b).sum()), "tie": int((num == b).sum()), "lose": int((num < b).sum())})
        if len(dp_checks) < 4 and (qi < 2 or (rank[0] > 0 and sum(1 for c in dp_checks if c["kind"] == "Bpos") < 2)):
            kind = "roster" if qi < 2 else "Bpos"
            q67 = {"shards": [[{"rows": [(k, e) for k, e in zip(L[s][a].keys, L[s][a].ext)], "delta": 0, "edit": int(a == 1 and real[s])}
                               for a in (0, 1)] for s in range(NSH)],
                   "V": {e: (-logit[e], k) for k, e in u}, "P": {e for _, e in u if e in P[q]}, "K": K, "J": 10}
            keep = {e for _, e in u}
            for acts in q67["shards"]:
                for x in acts:
                    x["rows"] = [r for r in x["rows"] if r[1] in keep]
            h = C.histogram(q67)
            ref = {}
            for m in range(1 << NSH):
                r = int(rank[m])
                key = (int(edits[m]), "none" if r == 0 else (r if r <= 10 else "below"))
                ref[key] = ref.get(key, 0) + 1
            dp_checks.append({"query_ordinal": qi, "kind": kind, "equal": h == ref, "vectors": sum(ref.values())})
    import e48_eval as E
    qs = sorted(range(len(U)), key=lambda i: U[i][0])
    arr = {k: np.array([rows[i][k] for i in qs], float) / (2520 if k != "B_pos" and "any" not in k and k not in ("beat", "tie", "lose") else 1)
           for k in rows[0]}
    idx = E.xs_indices(48051, 20000, len(qs)).reshape(20000, len(qs))
    out = {"queries": len(rows), "dp_checks": dp_checks, "mrr": {k: float(arr[k].mean()) for k in ("B", "X_best", "X_uniform", "X1_best", "X1_uniform")}}
    for k in ("X_best", "X_uniform", "X1_best", "X1_uniform"):
        d = arr[k] - arr["B"]
        out[f"{k}_minus_B"] = {"mean": float(d.mean()), "pct": E.pct(d[idx].mean(1))}
    gain = arr["X_best"] - arr["B"]
    tot = float(gain.sum())
    out["X_share_of_oracle_gain_from_B_positive"] = float(gain[arr["B_pos"] == 1].sum() / tot) if tot > 0 else None
    out["X_new_positive_bearing"] = int(((arr["X_any_pos"] == 1) & (arr["B_pos"] == 0)).sum())
    out["queries_X_oracle_beats_B"] = int((gain > 0).sum())
    out["vector_shares"] = {k: float(arr[k].sum() / (len(qs) * (1 << NSH))) for k in ("beat", "tie", "lose")}
    out["forecasts"] = {"E67-F02": out["X_best_minus_B"]["mean"], "E67-F03": out["X_uniform_minus_B"]["mean"],
                        "E67-F07": out["X_share_of_oracle_gain_from_B_positive"]}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["preflight", "seal", "score", "hist"])
    ap.add_argument("--w28c", required=True)
    ap.add_argument("--out")
    ap.add_argument("--work")
    a = ap.parse_args()
    {"preflight": preflight, "seal": seal, "score": score, "hist": hist}[a.phase](a)
