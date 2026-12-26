"""E43 (27A, REGISTRY-27A.md): where the training 1,600's routed-out relevant pages are lost, the branch, and the
branch's lexical screen and scoring. Training queries only. Run in WSL.

  e43_waterfall.py prep OUT          per shard: frozen domains and every H-only page (no labels involved)
  e43_waterfall.py classify OUT      join traces to qrels: per-target first blocking event, the 107-query branch counts
  e43_waterfall.py screen OUT ARM    lexical screen of a variant (w5 | coord | send16 | c96) against C
  e43_waterfall.py score OUT ARMS    MRR@10 of C and the variants with cached / fresh logits, paired bootstrap (270043)
"""
import gzip
import json
import sys
from pathlib import Path

HOME = Path.home()
E40, E27 = HOME / "se-runs/e40", HOME / "se-runs/e27"
NSH, K, PROBES = 14, 160, 64
sys.path.insert(0, str(Path(__file__).resolve().parent))


def meta():
    m = [json.loads((E40 / f"t2ktrain-{s}.json").read_text()) for s in range(NSH)]
    units = [x["score_unit"] for x in m]
    ndocs = [x["docs"] for x in m]
    cut = [x["cutoff"] for x in m]
    return units, ndocs, cut


def records():
    files = [gzip.open(E40 / f"t2ktrain-{s}.jsonl.gz", "rt") for s in range(NSH)]
    from itertools import zip_longest
    absent = object()
    qids = [l.split("\t", 1)[0] for l in open(E27 / "t2ktrain.tsv", encoding="utf-8")]
    for row in zip_longest(qids, *files, fillvalue=absent):
        if any(x is absent for x in row):
            raise ValueError("truncated")
        recs = [json.loads(l) for l in row[1:]]
        if any(r["qid"] != row[0] for r in recs):
            raise ValueError("order")
        yield row[0], recs


def lexical(recs, units, props_by_shard=None, send=8, probes=PROBES):
    """R, H, T0, C survivors and C's head from the archived records (optionally replacing each shard's proposals by a
    variant: list of (doc, lo, hi, exact) plus its unseen key)."""
    key = lambda sc, s, d: (-sc * units[s], s, d)
    R, H, Sh, props, unseen = [], [], [], [], []
    for s, r in enumerate(recs):
        R += [key(sc, s, d) for sc, d, e in r["b0"]]
        H += [key(sc, s, d) for sc, d, e in r["h"]]
        Sh += [key(sc, s, d) for sc, d, e in r["shallow"]]
        if props_by_shard is None:
            c = r["champ"]
            props += [(s, p["doc"], units[s], p["lo"], p["hi"], p["exact"]) for p in c["proposals"]]
            if c["unseen_best"]:
                unseen.append(key(c["unseen_best"][0], s, c["unseen_best"][1]))
        else:
            v = props_by_shard[s]
            props += [(s, d, units[s], lo, hi, ex) for d, lo, hi, ex, _ in v["top"][:send]]
            if v["unseen"]:
                unseen.append(key(v["unseen"][0], s, v["unseen"][1]))
    R, H = sorted(R)[:K], sorted(H)[:K]
    Sh.sort()
    T0 = Sh[K - 1] if len(Sh) >= K else None
    surv, rej = [], []
    for s, d, u, lo, hi, ex in props:
        if T0 is not None and (-hi * u, s, d) >= T0:
            rej.append((s, d))
        else:
            surv.append((s, d, u, lo, hi, ex))
    C = sorted(surv, key=lambda z: (-z[3] * z[2], -z[4] * z[2], z[0], z[1]))
    head = sorted(R + [(-z[5] * z[2], z[0], z[1]) for z in C[:probes]])[:K]
    return R, H, T0, C, rej, head


def prep(out):
    O = Path(out); O.mkdir(parents=True, exist_ok=True)
    units, ndocs, cut = meta()
    dom = [open(O / f"domains-{s}.tsv", "w") for s in range(NSH)]
    tg = [open(O / f"targets-{s}.tsv", "w") for s in range(NSH)]
    n = 0
    for q, recs in records():
        R, H, *_ = lexical(recs, units)
        Rs = set(R)
        per = [[] for _ in range(NSH)]
        for x in H:
            if x not in Rs:
                per[x[1]].append(x[2])
        for s, r in enumerate(recs):
            dom[s].write(f"{q}\t{','.join(map(str, r['domain']))}\n")
            tg[s].write(f"{q}\t{','.join(map(str, per[s]))}\n")
        n += 1
    for f in dom + tg:
        f.close()
    json.dump({"queries": n, "cutoffs": cut}, open(O / "prep.json", "w"))
    print(json.dumps({"queries": n, "cutoffs": sorted(set(cut))}))


def qrels():
    pos = {}
    for l in open(HOME / "se-data/msmarco/train2k.qrels"):
        q, _, d, g = l.split()
        if int(g) >= 1:
            pos.setdefault(q, set()).add(d)
    return pos


def logits():
    import e40_judge as J
    return J.logits(E40 / "judge-t2ktrain")


def mrr(order, P):
    for i, d in enumerate(order[:10]):
        if d in P:
            return 1 / (i + 1)
    return 0.0


def classify(out):
    O = Path(out)
    units, ndocs, cut = meta()
    rl = [-(-n // 64) for n in ndocs]
    traces = [{} for _ in range(NSH)]
    for s in range(NSH):
        for l in open(O / f"w4-{s}.jsonl"):
            o = json.loads(l)
            traces[s][o["qid"]] = o
    pos, z = qrels(), logits()
    published = json.loads(Path("runs/phase26a/e40-t2ktrain.json").read_text())["means"]
    rows, stats = [], {"queries": 0, "identity_mismatch": 0, "invalid": 0, "subtle": 0}
    means = {"R": 0.0, "C": 0.0, "H": 0.0}
    branch = {"recovered": 0, "K": 0, "S": 0, "W": 0, "uncovered": 0, "excluded_beyond_H_in_C": 0}
    q107 = 0
    allH = {"W": 0, "S": 0, "K": 0, "recovered": 0, "uncovered": 0, "rejected": 0}
    cmp = {"C_gain_queries": 0, "C_loss_queries": 0, "R_only_victims": 0, "wins": 0, "ties": 0, "losses": 0}
    targets_total = 0
    for q, recs in records():
        stats["queries"] += 1
        R, H, T0, C, rej, head = lexical(recs, units)
        ext = {}
        for s, r in enumerate(recs):
            for name in ("b0", "h", "shallow"):
                for sc, d, e in r[name]:
                    ext[(s, d)] = str(e)
            for p in r["champ"]["proposals"]:
                ext[(s, p["doc"])] = str(p["ext"])
        # identity: the re-run scorer (w4) equals the archived proposals and unseen key on every shard
        for s, r in enumerate(recs):
            t = traces[s][q]
            a = [(p["doc"], p["lo"], p["hi"], p["exact"]) for p in r["champ"]["proposals"]]
            b = [tuple(x[:4]) for x in t["top"]]
            if a != b or (r["champ"]["unseen_best"] or None) != (tuple(t["unseen"]) if t["unseen"] else None) and \
                    list(r["champ"]["unseen_best"] or []) != list(t["unseen"] or []):
                stats["identity_mismatch"] += 1
        P = pos.get(q, set())
        rank = lambda L: [d for _, _, d in sorted((-z[(q, d)], i, d) for i, d in enumerate(L))]
        E = lambda L: [ext[(x[1], x[2])] for x in L]
        Rl, Hl, Cl = E(R), E(H), E(head)
        mr, mc, mh = mrr(rank(Rl), P), mrr(rank(Cl), P), mrr(rank(Hl), P)
        means["R"] += mr; means["C"] += mc; means["H"] += mh
        cmp["wins"] += mc > mr; cmp["ties"] += mc == mr; cmp["losses"] += mc < mr
        cmp["C_gain_queries"] += bool(set(Cl) & P) and not bool(set(Rl) & P)
        cmp["C_loss_queries"] += bool(set(Rl) & P) and not bool(set(Cl) & P)
        cmp["R_only_victims"] += len((set(Rl) - set(Cl)) & P)
        csel = {(z[0], z[1]): i + 1 for i, z in enumerate(C)}
        rejs = set(rej)
        hpos = set(head)
        Rs = set(R)
        stage_of = {}
        for x in H:
            if x in Rs:
                continue
            s, d = x[1], x[2]
            t = traces[s][q]
            tr = t["targets"]
            j = tr["docs"].index(d)
            terms = tr["trace"][j]["terms"]
            observed = any((sh and imp > 0) or (not sh and 1 <= rk <= 4) for imp, rk, sh in terms)
            lr = tr["known_rank"][j]
            if t["fallback"]:
                st = "uncovered"
            elif not observed:
                st = "W"
            elif lr is None or lr > 8:
                st = "S"
            elif (s, d) in rejs:
                st = "rejected"
            elif csel.get((s, d), 10 ** 9) > PROBES:
                st = "K"
            else:
                st = "recovered"
                if x not in hpos:
                    stats["subtle"] += 1
            allH[st] += 1
            stage_of[ext[(s, d)]] = (st, s, d, j, terms, lr)
        missed_pos = [e for e in stage_of if e in P]
        targets_total += len(missed_pos)
        for e in missed_pos:
            st, s, d, j, terms, lr = stage_of[e]
            if st == "rejected":
                stats["invalid"] += 1
            jr = rank(Cl).index(e) + 1 if e in Cl else None
            rows.append({"stage": st, "shard": s, "range": d // rl[s], "local_rank": lr, "C_rank": csel.get((s, d)),
                         "judge_rank": jr, "terms_matched": sum(imp > 0 for imp, _, _ in terms),
                         "best_long_rank": min([rk for imp, rk, sh in terms if imp > 0 and not sh] or [0])})
        if (set(Hl) & P) and not (set(Rl) & P):
            q107 += 1
            if (set(Cl) - set(Hl)) & P:
                branch["excluded_beyond_H_in_C"] += 1
                continue
            order = ["recovered", "K", "S", "W", "uncovered"]
            sts = [stage_of[e][0] for e in (set(Hl) - set(Rl)) & P]
            best = min((order.index(x) for x in sts if x in order), default=4)
            branch[order[best]] += 1
    n = stats["queries"]
    means = {k: v / n for k, v in means.items()}
    stats["reproduces_means_1e-8"] = {k: abs(means[k] - published[k]) < 1e-8 for k in means}
    res = {"stats": stats, "means": means, "published": {k: published[k] for k in means}, "h_positive_r_negative": q107,
           "targets": targets_total, "branch": branch, "all_H_only_pages": allH, "C_vs_R": cmp,
           "stage_counts_targets": {st: sum(r["stage"] == st for r in rows) for st in ("W", "S", "K", "recovered", "uncovered", "rejected")},
           "recovered_judge_ranks": {"1": sum(r["stage"] == "recovered" and r["judge_rank"] == 1 for r in rows),
                                     "2-10": sum(r["stage"] == "recovered" and r["judge_rank"] and 2 <= r["judge_rank"] <= 10 for r in rows),
                                     ">10": sum(r["stage"] == "recovered" and (r["judge_rank"] or 99) > 10 for r in rows)}}
    cand = {k: branch[k] for k in ("W", "S", "K")}
    top = max(cand.values())
    res["chosen_branch"] = None if top < 8 else next(k for k in ("W", "S", "K") if cand[k] == top)
    (O / "waterfall.json").write_text(json.dumps(res, indent=1), newline="\n")
    (O / "waterfall-rows.json").write_text(json.dumps(rows), newline="\n")   # private: stays on the laptop
    print(json.dumps(res, indent=1))


def variant(O, arm):
    by = [{} for _ in range(NSH)]
    for s in range(NSH):
        for l in open(O / f"{arm}-{s}.jsonl"):
            o = json.loads(l)
            by[s][o["qid"]] = o
    return by


def screen(out, arm):
    O = Path(out)
    units, ndocs, cut = meta()
    pos = qrels()
    V = variant(O, arm)
    send = 16 if arm == "send16" else 8
    probes = 96 if arm == "c96" else PROBES
    r = {"queries": 0, "C_pos": 0, "V_pos": 0, "H_inter_C": 0, "H_inter_V": 0, "fallback_shard_queries": 0, "new_uncovered": 0,
         "proof_violation": 0}
    lists = {}
    for q, recs in records():
        P = pos.get(q, set())
        R, H, T0, C, rej, head = lexical(recs, units)
        src = V if arm not in ("send16", "c96") else variant(O, "w4") if False else None
        vv = [V[s][q] for s in range(NSH)] if arm not in ("c96",) else None
        if arm == "c96":
            vv = [variant_cache(O, "w4")[s][q] for s in range(NSH)]
        R2, H2, T02, C2, rej2, head2 = lexical(recs, units, vv, send=send, probes=probes)
        # local rank of each variant proposal on its shard; how many completed ones came from ranks > 8
        lrank = {(s, x[0]): i + 1 for s in range(NSH) for i, x in enumerate(vv[s]["top"][:send])}
        done = [(z[0], z[1]) for z in C2[:probes]]
        r["completed_from_rank_gt8"] = r.get("completed_from_rank_gt8", 0) + sum(lrank.get(k, 0) > 8 for k in done)
        r["sent_rank_gt8"] = r.get("sent_rank_gt8", 0) + sum(v > 8 for v in lrank.values())
        posdone = {k for k in done if lrank.get(k, 0) > 8}
        r["positive_completed_from_rank_gt8"] = r.get("positive_completed_from_rank_gt8", 0) + sum(
            1 for s2, d2 in posdone if str(next(x[4] for x in vv[s2]["top"] if x[0] == d2)) in P)
        ext = {}
        for s, rr in enumerate(recs):
            for name in ("b0", "h"):
                for sc, d, e in rr[name]:
                    ext[(s, d)] = str(e)
            for p in rr["champ"]["proposals"]:
                ext[(s, p["doc"])] = str(p["ext"])
            for x in vv[s]["top"]:
                ext[(s, x[0])] = str(x[4])
        E = lambda L: {ext[(x[1], x[2])] for x in L}
        r["queries"] += 1
        r["C_pos"] += bool(E(head) & P)
        r["V_pos"] += bool(E(head2) & P)
        r["H_inter_C"] += len(set(head) & set(H))
        r["H_inter_V"] += len(set(head2) & set(H))
        r["fallback_shard_queries"] += sum(v["fallback"] for v in vv)
        r["proof_violation"] += len(rej2 and [x for x in H if (x[1], x[2]) in set(rej2)])
        lists[q] = [ext[(x[1], x[2])] for x in head2]
    r["net_positive_queries"] = r["V_pos"] - r["C_pos"]
    r["fallback_fraction"] = r["fallback_shard_queries"] / (r["queries"] * NSH)
    r["passes"] = r["net_positive_queries"] >= 5 and r["H_inter_V"] >= r["H_inter_C"] and r["fallback_fraction"] <= 0.05 \
        and r["proof_violation"] == 0
    json.dump(lists, gzip.open(O / f"lists-{arm}.json.gz", "wt"))
    (O / f"screen-{arm}.json").write_text(json.dumps(r, indent=1), newline="\n")
    print(json.dumps(r))


_cache = {}


def variant_cache(O, arm):
    if arm not in _cache:
        _cache[arm] = variant(O, arm)
    return _cache[arm]


if __name__ == "__main__":
    {"prep": prep, "classify": classify, "screen": screen}[sys.argv[1]](*sys.argv[2:])
