"""28C E63 (REGISTRY-28C.md): B/A route files, compact exact local lists, and the E63a opportunity audit (training).

  e63_routes.py routes  --work W                    B = 27C out-of-fold I0 at Q; A = B with the one registered swap
  e63_routes.py compact --work W --set S --arm X --shard s --replay F.jsonl.gz   b0 rows -> W/lists/S-X-s.npz
  e63_routes.py audit   --work W --out runs/phase28c/e63a.json                  controls, exact bound, Gate A
WSL, numpy. Reads the 27C E53 scratch read-only (X27C); writes only under --work and --out.
"""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e63_merge as M  # noqa: E402

HOME = Path.home()
NSH, K = 14, 160
X27C = Path("/mnt/c/Users/LENOVO/AppData/Local/Temp/se-27c-9ec892e")
ANCHOR = {"stable.npz": "6b4e8a2bd93dd602cfed52d0704fe9eb5d26731d437398d04b48fe44e83e98c8",
          "oof-I-Q.npy": "12f960db24c649bb00b9ebd0a537bbd2024b0081dc89aa72df6068bbd5b0e6ae"}


def need(c, msg):
    if not c:
        raise ValueError(msg)


def fsha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def qids_of(set_):
    return [l.rstrip("\n").split("\t", 1)[0] for l in open(HOME / f"se-runs/e27/{set_}.tsv", encoding="utf-8")]


def native_routes(set_, s):
    out = {}
    for l in open(HOME / f"se-runs/e27/{set_}/w/{s}/q.route"):
        q, rs = l.rstrip("\n").split("\t")
        out[q] = [int(x) for x in rs.split(",") if x]
    return out


def proposal(B, R, fallback):
    if fallback or not B:
        return list(B), None
    inside = set(B)
    add = next((r for r in R if r not in inside), None)
    if add is None:
        return list(B), None
    drop = B[-1]
    return list(B[:-1]) + [add], (drop, add)


def train_groups():
    """Per (q, s): B (realized I0 at Q, I order), R (realized R3 at Q+3, native order), the proposal and row indices."""
    for n, h in ANCHOR.items():
        need(fsha(X27C / "e53" / n) == h, f"27C {n} changed")
    z = np.load(X27C / "e53/stable.npz")
    d = {k: z[k] for k in ("q", "s", "r", "pos", "b", "bq")}
    sc = np.load(X27C / "e53/oof-I-Q.npy")
    gid = d["q"].astype(np.int64) * NSH + d["s"]
    o = np.lexsort((d["r"], d["pos"], -sc, gid))
    st = np.r_[0, np.flatnonzero(np.diff(gid[o])) + 1]
    en = np.r_[st[1:], len(o)]
    G = {}
    for a, b in zip(st, en):
        idx = o[a:b]
        q, s = int(d["q"][idx[0]]), int(d["s"][idx[0]])
        bq, b3 = int(d["bq"][idx[0]]), int(d["b"][idx[0]])
        I = [int(d["r"][i]) for i in idx]
        Rn = [int(d["r"][i]) for i in sorted(idx, key=lambda i: (d["pos"][i], d["r"][i]))]
        B = I if bq == 0 else I[:bq]
        R = Rn if b3 == 0 else Rn[:b3]
        A, pr = proposal(B, R, False)
        row = {int(d["r"][i]): int(i) for i in idx}
        G[(q, s)] = {"I": I, "B": B, "R": R, "A": A, "prop": pr, "rows": row}
    return G


def routes(a):
    W = Path(a.work)
    G = train_groups()
    qids = qids_of("t2ktrain")
    need(len(G) == len(qids) * NSH, f"{len(G)} groups")
    st = {"groups": len(G), "eligible": 0, "visits_B": 0, "visits_R3": 0, "archived_route_mismatch": 0}
    props = []
    for arm in ("B", "A"):
        (W / f"routes/t2ktrain-{arm}").mkdir(parents=True, exist_ok=True)
    for s in range(NSH):
        nat = native_routes("t2ktrain", s)
        arch = native_routes_file(X27C / f"e53/routes/t2ktrain-I-Q/route-{s}.route")
        fb, fa = (open(W / f"routes/t2ktrain-{x}/route-{s}.route", "w", newline="\n") for x in ("B", "A"))
        for qi, q in enumerate(qids):
            g = G[(qi, s)]
            rest = [x for x in nat[q] if x not in set(g["I"])]
            rb = g["I"] + rest
            st["archived_route_mismatch"] += int(arch[q] != rb)
            ra = list(rb)
            if g["prop"]:
                drop, add = g["prop"]
                i, j = ra.index(drop), ra.index(add)
                ra[i], ra[j] = ra[j], ra[i]
                st["eligible"] += 1
                props.append((qi, s, drop, add))
            fb.write(f"{q}\t{','.join(map(str, rb))}\n")
            fa.write(f"{q}\t{','.join(map(str, ra))}\n")
            st["visits_B"] += len(g["B"])
            st["visits_R3"] += len(g["R"])
        fb.close()
        fa.close()
    st["eligible_fraction"] = st["eligible"] / st["groups"]
    np.save(W / "proposals.npy", np.array(props, np.int64))
    (W / "routes.json").write_text(json.dumps(st, indent=1))
    print(json.dumps(st))


def native_routes_file(p):
    out = {}
    for l in open(p):
        q, rs = l.rstrip("\n").split("\t")
        out[q] = [int(x) for x in rs.split(",") if x]
    return out


def compact(a):
    """One shard's e40v1 b0 rows -> offsets/score/doc/ext arrays, domain bitmaps, unit; checks order and membership."""
    W = Path(a.work)
    qids = qids_of(a.set)
    meta = json.loads(Path(str(a.replay).replace(".jsonl.gz", ".json")).read_text())
    nd = json.loads((HOME / f"se-runs/e23b-v1/p{a.shard}/idx/meta.json").read_text())["docs"]
    rl = -(-nd // 64)
    off, sc, dc, ex, dom, retried = [0], [], [], [], [], 0
    with gzip.open(a.replay, "rt") as f:
        for qi, l in enumerate(f):
            r = json.loads(l)
            need(r["qid"] == qids[qi], "query order")
            rows = r["b0"]
            need(len(rows) <= K, "b0 longer than K")
            dm = set(r["domain"])
            bits = 0
            for x in dm:
                bits |= 1 << int(x)
            prev = None
            for score, doc, ext in rows:
                need(int(doc) // rl in dm, "hit outside the realized domain")
                kk = (-int(score), int(doc))
                need(prev is None or kk > prev, "b0 not in (score desc, doc) order")
                prev = kk
                sc.append(int(score)); dc.append(int(doc)); ex.append(int(ext))
            off.append(len(sc))
            dom.append(bits)
            retried += int(bool(r.get("retried")))
        need(qi + 1 == len(qids), "query count")
    out = W / f"lists/{a.set}-{a.arm}-{a.shard}.npz"
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, off=np.array(off, np.int64), score=np.array(sc, np.int64), doc=np.array(dc, np.int64), ext=np.array(ex, np.uint64),
             dom=np.array(dom, np.uint64), unit=np.float64(meta["score_unit"]), retried=np.int64(retried))
    print(json.dumps({"set": a.set, "arm": a.arm, "shard": a.shard, "rows": len(sc), "unit": meta["score_unit"], "retried": retried}))


class Lists:
    def __init__(self, W, set_, arm):
        self.z = [np.load(W / f"lists/{set_}-{arm}-{s}.npz") for s in range(NSH)]
        self.units = [float(z["unit"]) for z in self.z]
        self.cache = [{k: z[k] for k in ("off", "score", "doc", "ext", "dom")} for z in self.z]

    def rows(self, s, qi):
        c = self.cache[s]
        a, b = c["off"][qi], c["off"][qi + 1]
        return list(zip(c["score"][a:b].tolist(), c["doc"][a:b].tolist(), c["ext"][a:b].tolist()))

    def domain(self, s, qi):
        return int(self.cache[s]["dom"][qi])


def archived(set_, qids, field):
    """Archived E40 records: per query, per shard rows of `field` ('b0' = R3 at Q+3, 'h' = whole domain), and units."""
    units = [json.loads((HOME / f"se-runs/e40/{set_}-{s}.json").read_text())["score_unit"] for s in range(NSH)]
    out = [[None] * NSH for _ in qids]
    for s in range(NSH):
        with gzip.open(HOME / f"se-runs/e40/{set_}-{s}.jsonl.gz", "rt") as f:
            for qi, l in enumerate(f):
                r = json.loads(l)
                need(r["qid"] == qids[qi], "archived order")
                rows = r[field]
                if field == "h":
                    rows = sorted(rows, key=lambda x: (-x[0], x[1]))
                out[qi][s] = [tuple(map(int, x)) for x in rows]
    return out, units


def positives(set_, qids):
    """Binary positives (grade >= 1) of exactly this split's queries: the allowlist filters before any ID is parsed."""
    allow = set(qids)
    P = {q: set() for q in qids}
    for l in open(HOME / "se-data/msmarco/train2k.qrels"):
        parts = l.split()
        if parts[0] not in allow:
            continue
        if int(parts[3]) >= 1:
            P[parts[0]].add(int(parts[2]))
    return P


def audit(a):
    W = Path(a.work)
    qids = qids_of("t2ktrain")
    vq = set(qids_of("t2kval"))
    need(not (set(qids) & vq), "train and validation query sets overlap")
    P = positives("t2ktrain", qids)
    LB, LA = Lists(W, "t2ktrain", "B"), Lists(W, "t2ktrain", "A")
    need(LB.units == LA.units, "units differ between arms")
    units = LB.units
    r3, u3 = archived("t2ktrain", qids, "b0")
    need(u3 == units, "archived units differ")
    G = train_groups()
    heads27 = {}
    for arm in ("I0", "R3"):
        heads27[arm] = json.load(gzip.open(X27C / f"e55/heads/t2ktrain-{arm}.json.gz", "rt"))
    st = {"queries": len(qids), "visits_B": 0, "visits_A": 0, "domain_mismatch": 0, "B_head_vs_27C": 0, "R3_head_vs_27C": 0,
          "ext_conflicts": 0, "short_heads_B": 0, "pos_bearing_B": 0, "pos_bearing_A": 0, "pos_bearing_R3": 0,
          "reachable": 0, "new_reachable": 0, "avoidable_losses": 0, "rescue_owner_only": 0, "rescue_competition_only": 0,
          "rescue_both": 0, "lexical_top10_changes": 0, "witness_checks": 0, "witness_fail": 0, "eligible": 0}
    per_q = []
    for qi, q in enumerate(qids):
        L = []
        for s in range(NSH):
            g = G[(qi, s)]
            st["eligible"] += int(g["prop"] is not None)
            for arm, Lx, want in (("B", LB, g["B"]), ("A", LA, g["A"])):
                dm = Lx.domain(s, qi)
                exp = 0
                for r in want:
                    exp |= 1 << r
                st["domain_mismatch"] += int(dm != exp)
                st[f"visits_{arm}"] += bin(dm).count("1")
            L.append([M.Local(LB.rows(s, qi), s, units[s]), M.Local(LA.rows(s, qi), s, units[s])])
        for s in range(NSH):
            for e in set(L[s][0].ext) & set(L[s][1].ext):
                if L[s][0].keys[L[s][0].ext[e]] != L[s][1].keys[L[s][1].ext[e]]:
                    st["ext_conflicts"] += 1
        hB = M.head_ext(L, [0] * NSH)
        hA = M.head_ext(L, [1] * NSH)
        h3 = [e for _, e in M.mixed_head([[r3[qi][s], r3[qi][s]] for s in range(NSH)], units, [0] * NSH)]
        st["B_head_vs_27C"] += int([str(x) for x in hB] != heads27["I0"][q])
        st["R3_head_vs_27C"] += int([str(x) for x in h3] != heads27["R3"][q])
        st["short_heads_B"] += int(len(hB) < K)
        pos = P[q]
        inB, inA, in3 = bool(pos & set(hB)), bool(pos & set(hA)), bool(pos & set(h3))
        st["pos_bearing_B"] += inB; st["pos_bearing_A"] += inA; st["pos_bearing_R3"] += in3
        st["avoidable_losses"] += int(inB and not inA)
        best = None
        for e in sorted(pos):
            br, wit = M.best_rank(L, e)
            if br is None or br > K:
                continue
            if best is None or br < best[0]:
                best = (br, e, wit)
        reach = best is not None
        st["reachable"] += reach
        if reach and not inB:
            st["new_reachable"] += 1
            br, e, wit = best
            o, _ = M.owner_of(L, e)
            ch = [s for s in range(NSH) if wit[s] == 1]
            own, oth = o in ch, any(s != o for s in ch)
            st["rescue_owner_only" if own and not oth else "rescue_competition_only" if oth and not own else "rescue_both"] += 1
        if reach:
            br, e, wit = best
            st["witness_checks"] += 1
            st["witness_fail"] += int(e not in M.head_ext(L, wit) or M.head_ext(L, wit).index(e) + 1 != br)
        st["lexical_top10_changes"] += int(hB[:10] != hA[:10])
        per_q.append([int(inB), int(inA), int(reach)])
    st["eligible_fraction"] = st["eligible"] / (len(qids) * NSH)
    st["controls_ok"] = (st["visits_B"] == 255792 and st["domain_mismatch"] == 0 and st["B_head_vs_27C"] == 0 and
                         st["R3_head_vs_27C"] == 0 and st["ext_conflicts"] == 0 and st["witness_fail"] == 0 and
                         st["pos_bearing_B"] == 1090 and st["pos_bearing_R3"] == 1060)
    st["gate_A"] = {"identity_and_exactness": st["controls_ok"], "new_reachable_ge_8": st["new_reachable"] >= 8,
                    "lexical_top10_changes_ge_40": st["lexical_top10_changes"] >= 40}
    st["gate_A"]["pass"] = all(st["gate_A"].values())
    Path(a.out).write_text(json.dumps(st, indent=1) + "\n", newline="\n")
    np.save(W / "e63a-per-query.npy", np.array(per_q, np.int8))
    print(json.dumps(st, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["routes", "compact", "audit"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--set", default="t2ktrain")
    ap.add_argument("--arm")
    ap.add_argument("--shard", type=int)
    ap.add_argument("--replay")
    ap.add_argument("--out")
    a = ap.parse_args()
    {"routes": routes, "compact": compact, "audit": audit}[a.phase](a)
