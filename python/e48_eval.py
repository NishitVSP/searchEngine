"""E48 (27B): fixed out-of-fold evaluation of R, C, M, Witness (W) and I on the training 1,600 (exact overlap identity),
the registered gates 1-2, coverage at global ranks and local rank one, and the fixed no-training postmortem.
Run in WSL after e48_train.py build + fit.

  e48_eval.py OUT.json        aggregates (public); private selections -> ~/se-runs/e48/sel-{R,M,W,I}.npy
  e48_eval.py routes ARM      Gate 3 input: per shard a route file whose first eligible ranges are ARM's out-of-fold
                              order (then the remaining ranges in original route order) -> ~/se-runs/e48/g3/ARM/
  e48_eval.py gate3 ARM OUT   Gate 3: the Rust replay's routed heads against the offline identity, R and C
"""
import hashlib
import json
import sys
from math import ceil
from pathlib import Path

import numpy as np

HOME = Path.home()
O = HOME / "se-runs/e48"
NSH, NR = 14, 64
DRAWS, SEED = 20000, 48051
RANKS = (1, 10, 40, 80, 160)


def xs_indices(seed, draws, n):
    """The 27A xorshift32 index stream (e27a_ref.paired_delta): draws x n indices, row-major."""
    if not 0 < seed < (1 << 32):
        raise ValueError("seed")
    mask = (1 << 32) - 1
    out = np.empty(draws * n, np.uint16 if n < 65536 else np.uint32)
    for i in range(draws * n):
        seed ^= (seed << 13) & mask
        seed ^= seed >> 17
        seed ^= (seed << 5) & mask
        out[i] = (seed * n) >> 32
    return out.reshape(draws, n)


def pct(z):
    z = np.sort(z)
    return [float(z[ceil(len(z) * q) - 1]) for q in (.025, .05, .95, .975)]


def select(d, score):
    """Per (q, s): the first b eligible ranges by (score desc, route position, range ID). score None = route."""
    q, s, r, pos, b = d["q"], d["s"], d["r"], d["pos"], d["b"]
    key = np.zeros(len(q)) if score is None else -score
    o = np.lexsort((r, pos, key, s, q))
    g = q[o].astype(np.int64) * NSH + s[o]
    start = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
    rank = np.arange(len(o)) - np.repeat(start, np.diff(np.r_[start, len(o)]))
    sel = np.zeros(len(q), bool)
    sel[o] = rank < b[o]
    return sel


def main(out):
    d = {k: v for k, v in np.load(O / "data.npz").items()}
    pq = d["per_q"]
    nq = len(pq)
    missing, base, hsize, cov_c = pq[:, 0], pq[:, 1], pq[:, 2], pq[:, 3]
    y = d["y"].astype(np.int64)
    sel = {"R": select(d, None)}
    # R from the route must equal the archived domain (the overlap of R by identity = base)
    ovR = np.bincount(d["q"], weights=y * sel["R"], minlength=nq)
    if not np.array_equal(ovR.astype(np.int64), base.astype(np.int64)):
        raise ValueError("R does not reproduce")
    gb = d["q"].astype(np.int64) * NSH + d["s"]
    bsz = np.zeros(nq * NSH)
    bsz[gb] = d["b"]
    if not np.array_equal(np.bincount(gb, weights=sel["R"], minlength=nq * NSH), bsz):
        raise ValueError("R sizes differ from the realized budgets")
    oof = {a: np.load(O / f"oof-{a}.npy") for a in ("M", "W", "I")}
    for a, v in oof.items():
        if len(v) != len(y) or not np.all(np.isfinite(v)):
            raise ValueError(f"oof {a}")
        sel[a] = select(d, v)
    # every arm keeps every realized size
    gid = d["q"].astype(np.int64) * NSH + d["s"]
    sizes = {a: np.bincount(gid, weights=v, minlength=nq * NSH) for a, v in sel.items()}
    size_changes = {a: int(np.sum(sizes[a] != sizes["R"])) for a in sel}
    ov = {a: np.bincount(d["q"], weights=y * v, minlength=nq).astype(np.int64) for a, v in sel.items()}
    ov["C"] = cov_c.astype(np.int64)
    den = int(missing.sum())
    G = {a: float((ov[a] - ov["R"]).sum() / den) for a in ov}
    gross = {a: {"gained": int((y * (sel[a] & ~sel["R"])).sum()), "lost": int((y * (sel["R"] & ~sel[a])).sum())}
             for a in ("M", "W", "I")}
    fold = d["fold"]
    folds = {a: [float((ov[a] - ov["R"])[fold == f].sum() / missing[fold == f].sum()) for f in range(5)] for a in ov}
    net_hits = {a: int((ov[a] - ov["R"]).sum()) for a in ov}
    idx = xs_indices(SEED, DRAWS, nq)
    num = {a: (ov[a] - ov["R"]).astype(np.float64) for a in ov}
    dz = missing.astype(np.float64)
    Dd = dz[idx].sum(1)
    boot = {a: pct(num[a][idx].sum(1) / Dd) for a in ov}
    contrast = {}
    for a, b in (("I", "M"), ("I", "W"), ("I", "C"), ("W", "M")):
        v = num[a] - num[b]
        contrast[f"{a}-{b}"] = {"point": float(v.sum() / den), "ci": pct(v[idx].sum(1) / Dd)}
    # coverage of H at true global ranks, and of local rank one
    sel3 = {}
    for a, v in sel.items():
        m = np.zeros((nq, NSH, NR), bool)
        m[d["q"][v], d["s"][v], d["r"][v]] = True
        sel3[a] = m
        np.save(O / f"sel-{a}.npy", m)
    hp, l1 = d["hpos"], d["local1"]
    cov = {a: {str(k): float(sel3[a][hp[hp[:, 1] <= k, 0], hp[hp[:, 1] <= k, 2], hp[hp[:, 1] <= k, 3]].mean()) for k in RANKS}
           for a in sel}
    loc1 = {a: float(sel3[a][l1[:, 0], l1[:, 1], l1[:, 2]].mean()) for a in sel}
    top10 = {a: cov[a]["10"] - cov["R"]["10"] for a in sel}
    local_delta = {a: loc1[a] - loc1["R"] for a in sel}
    b = json.loads((O / "build.json").read_text())
    fallback = b["checks"]["fallback_groups"]
    g1 = {"G_I_ge_.300": G["I"] >= .300, "p5_gt_0": boot["I"][1] > 0,
          "folds_positive_ge_4": sum(x > 0 for x in folds["I"]) >= 4, "fallback_le_1pct": fallback <= .01 * nq * NSH,
          "top10_loss_le_.002": top10["I"] >= -.002, "local1_loss_le_.002": local_delta["I"] >= -.002}
    gate1 = all(g1.values())
    g2 = {"I-M_ge_.030": contrast["I-M"]["point"] >= .030 and contrast["I-M"]["ci"][1] > 0,
          "I-W_ge_.015": contrast["I-W"]["point"] >= .015 and contrast["I-W"]["ci"][1] > 0}
    res = {"queries": nq, "rows": int(len(y)), "denominator_missing_H": den, "net_hits": net_hits, "G": G,
           "bootstrap": {"draws": DRAWS, "seed": SEED, "percentiles": "2.5, 5, 95, 97.5 nearest rank", "G": boot},
           "contrasts": contrast, "folds": folds, "gross_vs_R": gross, "size_changes": size_changes,
           "coverage_global_rank": cov, "local_rank1_coverage": loc1, "top10_delta_vs_R": top10,
           "local1_delta_vs_R": local_delta, "fallback_groups": fallback,
           "gate1": {"checks": g1, "pass": gate1}, "gate2": {"checks": g2, "pass": gate1 and all(g2.values()),
                                                             "evaluated": gate1},
           "forecasts": {"27B-F01": G["M"], "27B-F02": G["W"], "27B-F03": G["I"], "27B-F04": G["I"] - G["W"],
                         "27B-F05": top10["I"], "27B-F06": local_delta["I"], "27B-F07": fallback},
           "selection_sha256": {a: hashlib.sha256(np.packbits(v).tobytes()).hexdigest() for a, v in sel.items()}}
    if not gate1 or not all(g2.values()):
        res["postmortem"] = postmortem(d, sel, oof["I"], y)
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("G", "net_hits", "folds", "gate1", "gate2", "forecasts")}, indent=1))


def postmortem(d, sel, score, y):
    """The fixed no-training postmortem of I's miss (same arrays; descriptive)."""
    X = d["X"]
    lc16, uc16 = X[:, 37] * 16, X[:, 38] * 16
    lc1, uc1 = X[:, 29], X[:, 30]
    multi = np.expm1(X[:, 26])
    nr = 64
    quart = np.minimum((d["pos"] * 4) // nr, 3)
    resc = sel["I"] & ~sel["R"]
    disp = sel["R"] & ~sel["I"]
    miss = ~sel["I"] & ~sel["R"]

    def buckets(mask_name, m):
        return {mask_name: {k: {"rescued_H": int((y * (resc & v)).sum()), "displaced_H": int((y * (disp & v)).sum()),
                                "missed_by_both_H": int((y * (miss & v)).sum()), "rows": int(v.sum())}
                            for k, v in m.items()}}
    out = {}
    out.update(buckets("lower_count16_positive", {"yes": lc16 > 0, "no": lc16 <= 0}))
    out.update(buckets("upper_count16_zero", {"yes": uc16 == 0, "no": uc16 > 0}))
    out.update(buckets("route_position_quartile", {str(i): quart == i for i in range(4)}))
    out.update(buckets("docs_with_2plus_terms", {"none": multi < .5, "some": multi >= .5}))
    gid = d["q"].astype(np.int64) * 14 + d["s"]
    o = np.lexsort((score, gid))
    same = (np.diff(gid[o]) == 0) & (np.diff(score[o]) == 0)
    out["ties"] = {"rows_with_equal_score_in_group": int(same.sum())}
    out["interval_width_mean"] = {"k1": float((uc1 - lc1).mean()), "k16": float((uc16 - lc16).mean())}
    out["exact_count_fraction"] = {"k1": float((uc1 == lc1).mean()), "k16": float((uc16 == lc16).mean())}
    out["corr_with_H_count"] = {"lc16": float(np.corrcoef(lc16, y)[0, 1]), "uc16": float(np.corrcoef(uc16, y)[0, 1]),
                                "I_score": float(np.corrcoef(score, y)[0, 1])}
    return out


def routes(arm):
    d = {k: v for k, v in np.load(O / "data.npz").items()}
    score = np.load(O / f"oof-{arm}.npy")
    qids = [l.split("\t", 1)[0] for l in open(HOME / "se-runs/e27/t2ktrain.tsv", encoding="utf-8")]
    o = np.lexsort((d["r"], d["pos"], -score, d["s"], d["q"]))
    first = {}
    for i in o:
        first.setdefault((int(d["q"][i]), int(d["s"][i])), []).append(int(d["r"][i]))
    D = O / "g3" / arm
    D.mkdir(parents=True, exist_ok=True)
    for s in range(NSH):
        orig = {}
        for l in open(HOME / f"se-runs/e27/t2ktrain/w/{s}/q.route"):
            q, rs = l.rstrip("\n").split("\t")
            orig[q] = [int(x) for x in rs.split(",") if x]
        with open(D / f"route-{s}.route", "w", newline="\n") as f:
            for qi, q in enumerate(qids):
                head = first.get((qi, s), [])
                hs = set(head)
                f.write(f"{q}\t{','.join(map(str, head + [r for r in orig[q] if r not in hs]))}\n")
    print(json.dumps({"arm": arm, "groups_with_eligible": len(first)}))


def gate3(arm, out):
    """Merge the replayed per-shard exact heads (b0 on the arm's frozen domain) exactly as e43_waterfall.lexical."""
    import gzip
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import e43_waterfall as W
    units, ndocs, cut = W.meta()
    sel = np.load(O / f"sel-{arm}.npy")
    rl = [-(-n // NR) for n in ndocs]
    D = O / "g3" / arm
    files = [gzip.open(D / f"t2ktrain-{s}.jsonl.gz", "rt") for s in range(NSH)]
    pos = W.qrels()
    stat = {"queries": 0, "domain_mismatch": 0, "identity_mismatch": 0, "offline_overlap": 0, "replay_overlap": 0,
            "retried": 0, "shallow_vs_exact_differ": 0, "budget_differs": 0}
    pb = {"R": 0, "C": 0, arm: 0}
    gainR = lossR = gainC = lossC = 0
    victims_R_only = victims_X_only = 0
    by_len = {}
    first_rel = {"R": [], arm: []}
    for qi, (q, recs) in enumerate(W.records()):
        new = [json.loads(f.readline()) for f in files]
        if any(r["qid"] != q for r in new):
            raise ValueError("order")
        R, H, T0, Cs, rej, head = W.lexical(recs, units)
        X, _, _, _, _, _ = W.lexical(new, units)
        Hs = set(H)
        for s, r in enumerate(new):
            if sorted(r["domain"]) != sorted(np.flatnonzero(sel[qi, s]).tolist()):
                stat["domain_mismatch"] += 1
            if r["budget"] != recs[s]["budget"]:
                stat["budget_differs"] += 1
            stat["retried"] += bool(r["retried"])
            sh = sorted((-x[0], x[1]) for x in r["shallow"])[:len(r["b0"])]
            if set(d for _, d in sh) != set(x[1] for x in r["b0"]):
                stat["shallow_vs_exact_differ"] += 1
        cnt = {}
        for x in H:
            cnt[(x[1], x[2] // rl[x[1]])] = cnt.get((x[1], x[2] // rl[x[1]]), 0) + 1
        off = sum(v for (s, r), v in cnt.items() if sel[qi, s, r])
        rep = len(set(X) & Hs)
        stat["offline_overlap"] += off
        stat["replay_overlap"] += rep
        stat["identity_mismatch"] += off != rep
        stat["queries"] += 1
        ext = {}
        for s, r in enumerate(new):
            for sc, d, e in r["b0"]:
                ext[(s, d)] = str(e)
        for s, r in enumerate(recs):
            for key in ("b0", "h"):
                for sc, d, e in r[key]:
                    ext[(s, d)] = str(e)
        for s, r in enumerate(recs):
            for p in r["champ"]["proposals"]:
                ext.setdefault((s, p["doc"]), None)
        P = pos.get(q, set())
        lists = {"R": [ext[(x[1], x[2])] for x in R], arm: [ext[(x[1], x[2])] for x in X]}
        cl = [ext.get((x[1], x[2])) for x in head]
        has = {k: bool(set(v) & P) for k, v in lists.items()}
        has["C"] = bool(set(cl) & P)
        for k in pb:
            pb[k] += has[k]
        gainR += has[arm] and not has["R"]
        lossR += has["R"] and not has[arm]
        gainC += has[arm] and not has["C"]
        lossC += has["C"] and not has[arm]
        victims_R_only += len((set(lists["R"]) - set(lists[arm])) & P)
        victims_X_only += len((set(lists[arm]) - set(lists["R"])) & P)
        for k in ("R", arm):
            fr = next((i + 1 for i, e in enumerate(lists[k]) if e in P), None)
            first_rel[k].append(fr)
        nt = len(recs[0].get("terms", [])) if False else None
    for f in files:
        f.close()
    net_R = pb[arm] - pb["R"]
    net_C = pb["C"] - pb["R"]
    g3 = {"net_pos_bearing_ge_10": net_R >= 10, "ge_C": net_R >= net_C, "identity": stat["identity_mismatch"] == 0
          and stat["domain_mismatch"] == 0, "overlap_not_below_offline": stat["replay_overlap"] >= stat["offline_overlap"]}
    res = {"arm": arm, "stat": stat, "positive_bearing_queries": pb, "net_vs_R": net_R, "C_net_vs_R": net_C,
           "gain_loss_vs_R": [gainR, lossR], "gain_loss_vs_C": [gainC, lossC],
           "positive_docs_R_only": victims_R_only, "positive_docs_arm_only": victims_X_only,
           "first_relevant_rank_mean_when_found": {k: float(np.mean([x for x in v if x])) for k, v in first_rel.items()},
           "found_queries": {k: sum(x is not None for x in v) for k, v in first_rel.items()},
           "gate3": {"checks": g3, "pass": all(g3.values())}, "forecast_27B-F08": net_R}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "routes":
        routes(sys.argv[2])
    elif sys.argv[1] == "gate3":
        gate3(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
