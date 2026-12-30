"""28D E67 Tall (amendment E67-A1 family; training 1,600): every balanced vector with at most one +-1 change per shard.

  e67_tall.py seal  --w28c W28C --work W67T --out SEAL.json         score-safe unions hashed before scoring or labels
  e67_tall.py score --w28c W28C --work W67T --x-work W67X            missing pairs of the union
  e67_tall.py count --w28c W28C --work W67T --x-work W67X --out OUT.json   labels opened: exact histograms (dense DP),
                    T1 subset checked against direct enumeration on every query, full enumeration on two queries
"""
import argparse
import gzip
import hashlib
import itertools
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e63_routes as RT  # noqa: E402
import e67_dp as DP  # noqa: E402
import e67_t as TT  # noqa: E402

NSH, K, J = 14, 160, 10


def query(t, qi, V=None, P=frozenset()):
    """Actions per shard: stay (0, 0), donate (-1, 0), receive (+1, 1 edit); rows (L, ext)."""
    acts = t.actions(qi)
    sh = []
    keys = {}
    for s in range(NSH):
        out = []
        for lab, x in acts[s]:
            rows = sorted((x.keys[i], e) for e, i in x.ext.items())
            for L, e in rows:
                keys[e] = L
            out.append({"rows": rows, "delta": {"stay": 0, "donate": -1, "receive": 1}[lab], "edit": int(lab == "receive"), "label": lab})
        sh.append(out)
    if V is None:
        V = {e: (0, L) for e, L in keys.items()}
    return {"shards": sh, "V": V, "P": set(P) & set(keys), "K": K, "J": J}, acts


def seal(a):
    t = TT.T(a)
    h, n, union, sizes = hashlib.sha256(), 0, {}, []
    for qi, q in enumerate(t.qids):
        qq, _ = query(t, qi)
        pr = DP.Prepared(qq)
        u, lo, hi = pr.bounds()
        RT.need(hi < len(u), f"no feasible cutoff on query {qi}")
        keep = u[:hi + 1]
        union[q] = keep
        sizes.append(len(keep))
        h.update(json.dumps([q, [str(e) for e in keep]], separators=(",", ":")).encode())
        n += len(keep)
    RT.need(t.bad == 0, "domain or key mismatches")
    (Path(a.work) / "tall-union.json").write_text(json.dumps({q: [str(e) for e in u] for q, u in union.items()}))
    res = {"queries": len(t.qids), "union_docs": n, "max_union": max(sizes), "ordered_union_sha256": h.hexdigest(),
           "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "dp_sha256": hashlib.sha256((Path(__file__).parent / "e67_dp.py").read_bytes()).hexdigest()}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


def scores(a):
    import e67_x as X
    z = X.load_scores(argparse.Namespace(w28c=a.w28c, work=a.x_work))
    for name in ("t2ktrain-e67t.tsv", "t2ktrain-e67tall.tsv"):
        p = Path(a.work) / "score" / name
        if p.exists():
            for l in open(p):
                s, q, d, v = l.split()
                v = float(v)
                if (q, d) in z:
                    RT.need(abs(z[(q, d)] - v) <= 1e-4, f"{name} conflicts")
                else:
                    z[(q, d)] = v
    return z


def score(a):
    import e55_score as S
    W = Path(a.work)
    union = json.loads((W / "tall-union.json").read_text())
    z = scores(a)
    inc = W / "score/inc-e67tall"
    if inc.exists():
        shutil.rmtree(inc)
    (inc / "heads").mkdir(parents=True)
    with gzip.open(inc / "heads/t2ktrain-U67A.json.gz", "wt") as f:
        json.dump(union, f)
    ns = argparse.Namespace(work=str(inc), set="t2ktrain", arms="U67A")
    S.prep(ns)
    J_ = inc / "judge-t2ktrain"
    todo = [l for l in open(J_ / "pairs.tsv") if tuple(l.split()[1:3]) not in z]
    (J_ / "pairs.tsv").write_text("".join(sorted(todo, key=lambda l: (l.split()[1], int(l.split()[2])))), newline="\n")
    print(json.dumps({"missing": len(todo)}), flush=True)
    if todo:
        S.tokens(ns)
        S.score_new(ns)
        shutil.copy(J_ / "judge.tsv", W / "score/t2ktrain-e67tall.tsv")
    shutil.rmtree(inc)


def enumerate_all(qq, cap=2):
    """Reference: every balanced vector by direct merge (edits capped like the DP)."""
    out = {}
    sh = qq["shards"]
    for ch in itertools.product(*[range(len(x)) for x in sh]):
        acts = [sh[s][i] for s, i in enumerate(ch)]
        if sum(x["delta"] for x in acts) != 0:
            continue
        m = min(cap, sum(x["edit"] for x in acts))
        head = sorted(r for x in acts for r in x["rows"])[:K]
        RT.need(len(head) == K, "short head")
        order = sorted((e for _, e in head), key=lambda e: qq["V"][e])
        r = next((i + 1 for i, e in enumerate(order) if e in qq["P"]), None)
        b = "none" if r is None else (r if r <= J else "below")
        out[(m, b)] = out.get((m, b), 0) + 1
    return out


def count(a):
    import numpy as np
    import e48_eval as E
    t = TT.T(a)
    z = scores(a)
    P = RT.positives("t2ktrain", t.qids)
    union = json.loads((Path(a.work) / "tall-union.json").read_text())
    rr = lambda b: 2520 // b if isinstance(b, int) else 0
    rows, t1_mismatch, full_checks = [], 0, []
    for qi, q in enumerate(t.qids):
        keep = {int(e) for e in union[q]}
        V0, _ = query(t, qi)
        V = {}
        for acts in V0["shards"]:
            for x in acts:
                for L, e in x["rows"]:
                    V[e] = (-z[(q, str(e))], L) if e in keep else (float("inf"), L)   # beyond every legal head: never ranked
        qq, acts = query(t, qi, V, P[q])
        h = DP.histogram(qq, edit_cap=2)
        tot = sum(h.values())
        b = next(rr(bb) for (m, bb), w in h.items() if m == 0 and w)        # the single no-move vector is B
        num = sum(w * rr(bb) for (m, bb), w in h.items())
        best = max(rr(bb) for (m, bb), w in h.items() if w)
        t1 = {k: w for k, w in h.items() if k[0] <= 1}
        # T1 subset against the direct enumeration of every T1 vector
        direct = {}
        for v in t.vectors(acts):
            hd = t.head(acts, v)
            order = sorted(hd, key=lambda e: V[e])
            r = next((i + 1 for i, e in enumerate(order) if e in P[q]), None)
            m = int(any(acts[s][v[s]][0] == "receive" for s in range(NSH)))
            bb = "none" if r is None else (r if r <= J else "below")
            direct[(m, bb)] = direct.get((m, bb), 0) + 1
        t1_mismatch += int(t1 != direct)
        anyp = any(w for (m, bb), w in h.items() if bb != "none")
        hb = t.head(acts, [0] * NSH)
        rows.append({"B": b, "B_pos": int(bool(set(hb) & P[q])), "best": best, "uniform": num / tot, "vectors": tot, "any_pos": int(anyp),
                     "beat": sum(w for (m, bb), w in h.items() if rr(bb) > b), "lose": sum(w for (m, bb), w in h.items() if rr(bb) < b)})
        if len(full_checks) < 2 and all(len(x) == 3 for x in qq["shards"]):
            ref = enumerate_all(qq)
            full_checks.append({"query_ordinal": qi, "vectors": sum(ref.values()), "equal": ref == h})
        if qi % 200 == 0:
            print("query", qi, flush=True)
    qs = sorted(range(len(rows)), key=lambda i: t.qids[i])
    f = lambda k: np.array([rows[i][k] for i in qs], float)
    B, best, uni = f("B") / 2520, f("best") / 2520, f("uniform") / 2520
    idx = E.xs_indices(48051, 20000, len(qs)).reshape(20000, len(qs))
    out = {"queries": len(rows), "vectors": int(f("vectors").sum()), "max_vectors_per_query": int(f("vectors").max()),
           "B_mrr": float(B.mean()), "Tall_best_mrr": float(best.mean()), "Tall_uniform_mrr": float(uni.mean()),
           "Tall_best_minus_B": {"mean": float((best - B).mean()), "pct": E.pct((best - B)[idx].mean(1))},
           "Tall_uniform_minus_B": {"mean": float((uni - B).mean()), "pct": E.pct((uni - B)[idx].mean(1))},
           "queries_Tall_oracle_beats_B": int((best > B).sum()),
           "Tall_additional_positive_bearing": int(((f("any_pos") == 1) & (f("B_pos") == 0)).sum()),
           "share_of_oracle_gain_from_B_positive": float((best - B)[f("B_pos") == 1].sum() / max(1e-12, (best - B).sum())),
           "vector_shares": {"beat": float(f("beat").sum() / f("vectors").sum()), "lose": float(f("lose").sum() / f("vectors").sum())},
           "T1_subset_vs_direct_mismatch_queries": t1_mismatch, "full_enumeration_checks": full_checks,
           "reference_histogram_differences": t1_mismatch + sum(not c["equal"] for c in full_checks)}
    out["forecasts"] = {"E67-F05": out["Tall_best_minus_B"]["mean"], "E67-F06": out["Tall_uniform_minus_B"]["mean"],
                        "E67-F08": out["queries_Tall_oracle_beats_B"], "E67-F10": out["reference_histogram_differences"]}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["seal", "score", "count"])
    ap.add_argument("--w28c", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--x-work", dest="x_work")
    ap.add_argument("--out")
    a = ap.parse_args()
    {"seal": seal, "score": score, "count": count}[a.phase](a)
