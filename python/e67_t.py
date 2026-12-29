"""28D E67 T family (amendment E67-A1): conserved-budget donor/receiver replays and the T1 panel (training 1,600).

  e67_t.py budgets --w28c W28C --work W      per-query budget files (b - 1, b + 1, fillers never used) and route copies
  e67_t.py seal    --w28c W28C --work W --out SEAL.json   T1 heads and their union, hashed before scoring or labels
  e67_t.py score   --w28c W28C --work W      missing pairs of the T1 union (after the seal is committed)
  e67_t.py t1      --w28c W28C --work W --out OUT.json    labels opened: every T1 vector by direct merge
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e63_merge as M  # noqa: E402
import e63_routes as RT  # noqa: E402

NSH, K = 14, 160


def raw_budgets(s, qids):
    B = {}
    for l in open(RT.HOME / f"se-runs/e27/t2ktrain/w/{s}/budgets-E21-Q.tsv"):
        q, b = l.split()
        B[q] = int(b)
    return [B.get(q, 4) for q in qids]


def moves(G, qids):
    """Per (qi, s): (b, n, can_donate, can_receive, I) from the I0 order at Q."""
    out = {}
    raws = [raw_budgets(s, qids) for s in range(NSH)]
    for (qi, s), g in G.items():
        b, n, raw = len(g["B"]), len(g["I"]), raws[s][qi]
        stay_only = raw == 0 or b == 0
        out[(qi, s)] = {"b": b, "n": n, "donate": (not stay_only) and b >= 2, "receive": (not stay_only) and 1 <= b < n, "I": g["I"], "raw": raw}
    return out


def budgets(a):
    W = Path(a.work)
    qids = RT.qids_of("t2ktrain")
    G = RT.train_groups()
    mv = moves(G, qids)
    for arm, key, d in (("Tm", "donate", -1), ("Tp", "receive", 1)):
        bd = W / f"budgets-{arm}"
        bd.mkdir(parents=True, exist_ok=True)
        rd = W / f"routes/t2ktrain-{arm}"
        rd.mkdir(parents=True, exist_ok=True)
        for s in range(NSH):
            with open(bd / f"budgets-{s}.tsv", "w", newline="\n") as f:
                for qi, q in enumerate(qids):
                    m = mv[(qi, s)]
                    f.write(f"{q}\t{m['b'] + d if m[key] else m['raw']}\n")
            shutil.copy(Path(a.w28c) / f"routes/t2ktrain-B/route-{s}.route", rd / f"route-{s}.route")
    st = {k: sum(int(m[k]) for m in mv.values()) for k in ("donate", "receive")}
    print(json.dumps(st))


class T:
    def __init__(self, a):
        import e63_fit as F
        self.D = F.Q(Path(a.w28c))
        self.qids = self.D.qids
        self.LTm, self.LTp = RT.Lists(Path(a.work), "t2ktrain", "Tm"), RT.Lists(Path(a.work), "t2ktrain", "Tp")
        RT.need(self.LTm.units == self.D.units == self.LTp.units, "units")
        G = RT.train_groups()
        self.mv = moves(G, self.qids)
        self.bad = 0

    def actions(self, qi):
        """Per shard: [stay, donate?, receive?] as (label, Local); realized domains checked against b - 1 / b + 1."""
        D, out = self.D, []
        L = D.local(qi)
        for s in range(NSH):
            m = self.mv[(qi, s)]
            acts = [("stay", L[s][0])]
            B = m["I"][:m["b"]]
            for lab, Lx, ok, want in (("donate", self.LTm, m["donate"], B[:-1]), ("receive", self.LTp, m["receive"], B + m["I"][m["b"]:m["b"] + 1])):
                if not ok:
                    continue
                exp = 0
                for r in want:
                    exp |= 1 << r
                self.bad += int(Lx.domain(s, qi) != exp)
                x = M.Local(Lx.rows(s, qi), s, D.units[s])
                for e, i in x.ext.items():                         # same document, same key across actions
                    for y in (L[s][0],):
                        if e in y.ext:
                            self.bad += int(y.keys[y.ext[e]] != x.keys[i])
                acts.append((lab, x))
            out.append(acts)
        return out

    def vectors(self, acts):
        """T1: no move, or one donor and one different receiver."""
        yield [0] * NSH
        don = [(s, i) for s in range(NSH) for i, (lab, _) in enumerate(acts[s]) if lab == "donate"]
        rec = [(s, i) for s in range(NSH) for i, (lab, _) in enumerate(acts[s]) if lab == "receive"]
        for sd, idd in don:
            for sr, ir in rec:
                if sd != sr:
                    v = [0] * NSH
                    v[sd], v[sr] = idd, ir
                    yield v

    def head(self, acts, v):
        L = [[acts[s][v[s]][1], acts[s][v[s]][1]] for s in range(NSH)]
        return M.head_ext(L, [0] * NSH)


def seal(a):
    t = T(a)
    h, n, nv, union = hashlib.sha256(), 0, 0, {}
    for qi, q in enumerate(t.qids):
        acts = t.actions(qi)
        u = set()
        for v in t.vectors(acts):
            hd = t.head(acts, v)
            RT.need(len(hd) == K, "short T1 head")
            u |= set(hd)
            nv += 1
        union[q] = sorted(u)
        h.update(json.dumps([q, [str(e) for e in union[q]]], separators=(",", ":")).encode())
        n += len(u)
    RT.need(t.bad == 0, f"{t.bad} domain or key mismatches")
    (Path(a.work) / "t1-union.json").write_text(json.dumps({q: [str(e) for e in u] for q, u in union.items()}))
    res = {"queries": len(t.qids), "vectors": nv, "union_docs": n, "ordered_union_sha256": h.hexdigest(), "domain_key_mismatches": t.bad,
           "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


def score(a):
    import gzip
    import e55_score as S
    import e67_x as X
    W = Path(a.work)
    union = json.loads((W / "t1-union.json").read_text())
    z = X.load_scores(argparse.Namespace(w28c=a.w28c, work=a.x_work))
    inc = W / "score/inc-e67t"
    if inc.exists():
        shutil.rmtree(inc)
    (inc / "heads").mkdir(parents=True)
    with gzip.open(inc / "heads/t2ktrain-U67T.json.gz", "wt") as f:
        json.dump(union, f)
    ns = argparse.Namespace(work=str(inc), set="t2ktrain", arms="U67T")
    S.prep(ns)
    J = inc / "judge-t2ktrain"
    todo = [l for l in open(J / "pairs.tsv") if tuple(l.split()[1:3]) not in z]
    (J / "pairs.tsv").write_text("".join(sorted(todo, key=lambda l: (l.split()[1], int(l.split()[2])))), newline="\n")
    print(json.dumps({"missing": len(todo)}), flush=True)
    if todo:
        S.tokens(ns)
        S.score_new(ns)
        shutil.copy(J / "judge.tsv", W / "score/t2ktrain-e67t.tsv")
    shutil.rmtree(inc)


def t1(a):
    import numpy as np
    import e48_eval as E
    import e67_x as X
    W = Path(a.work)
    t = T(a)
    z = X.load_scores(argparse.Namespace(w28c=a.w28c, work=a.x_work))
    p = W / "score/t2ktrain-e67t.tsv"
    if p.exists():
        for l in open(p):
            s, q, d, v = l.split()
            v = float(v)
            if (q, d) in z:
                RT.need(abs(z[(q, d)] - v) <= 1e-4, "T batch conflicts")
            else:
                z[(q, d)] = v
    P = RT.positives("t2ktrain", t.qids)
    rows = []
    for qi, q in enumerate(t.qids):
        acts = t.actions(qi)
        rr = []
        anyp = 0
        for v in t.vectors(acts):
            hd = t.head(acts, v)
            order = [e for _, _, e in sorted((-z[(q, str(e))], i, e) for i, e in enumerate(hd))]
            r = next((i + 1 for i, e in enumerate(order) if e in P[q]), None)
            anyp |= int(r is not None)
            rr.append(2520 // r if r and r <= 10 else 0)
        b = rr[0]
        hb = t.head(acts, [0] * NSH)
        rows.append({"B": b, "B_pos": int(bool(set(hb) & P[q])), "best": max(rr), "uniform": sum(rr) / len(rr), "any_pos": anyp,
                     "vectors": len(rr), "beat": sum(x > b for x in rr), "lose": sum(x < b for x in rr)})
    RT.need(t.bad == 0, "domain or key mismatches")
    qs = sorted(range(len(rows)), key=lambda i: t.qids[i])
    f = lambda k: np.array([rows[i][k] for i in qs], float)
    B, best, uni = f("B") / 2520, f("best") / 2520, f("uniform") / 2520
    idx = E.xs_indices(48051, 20000, len(qs)).reshape(20000, len(qs))
    out = {"queries": len(rows), "vectors": int(f("vectors").sum()), "B_mrr": float(B.mean()), "T1_best_mrr": float(best.mean()),
           "T1_uniform_mrr": float(uni.mean()),
           "T1_best_minus_B": {"mean": float((best - B).mean()), "pct": E.pct((best - B)[idx].mean(1))},
           "T1_uniform_minus_B": {"mean": float((uni - B).mean()), "pct": E.pct((uni - B)[idx].mean(1))},
           "T1_additional_positive_bearing": int(((f("any_pos") == 1) & (f("B_pos") == 0)).sum()),
           "queries_T1_oracle_beats_B": int((best > B).sum()),
           "share_of_oracle_gain_from_B_positive": float(((best - B)[f("B_pos") == 1]).sum() / max(1e-12, (best - B).sum())),
           "vector_shares": {"beat": float(f("beat").sum() / f("vectors").sum()), "lose": float(f("lose").sum() / f("vectors").sum())}}
    out["forecasts"] = {"E67-F04": out["T1_additional_positive_bearing"]}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["budgets", "seal", "score", "t1"])
    ap.add_argument("--w28c", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--x-work", dest="x_work")
    ap.add_argument("--out")
    a = ap.parse_args()
    {"budgets": budgets, "seal": seal, "score": score, "t1": t1}[a.phase](a)
