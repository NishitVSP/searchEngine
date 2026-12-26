"""E40 / E39 (26A): merge the 14 v1 shards' oracle output per query and compute the registered training quantities.

  e40_eval.py merge SET OUTDIR        ~/se-runs/e40/SET-{0..13}.jsonl.gz -> OUTDIR/SET-merge.json (+ lists for judging)

Keys are the global canonical key (-score x unit, shard, internal doc). R, P, H: B0 on the routed (Q+3), one-wider
(Q+4) and whole domains, merged to the global top 160. T0: the 160th accepted shallow key before repairs (open (0,0,0)
when fewer). N / C: the eight-per-shard proposals that can still beat T0, ordered by (need, -L, -U, shard, doc) or
(-L, -U, shard, doc), the first 64 completed exactly and merged with R. B: the matched unguided backfill (the same
number of completions, canonical (shard, doc) order among the same survivors). The certified prefix counts final keys
before the best upper key of everything unprobed (discarded proposals, survivors not chosen, unseen range ceilings).
"""
import gzip
import json
import sys
from pathlib import Path

HOME = Path.home()
NSH = 14
K, PROBES = 160, 64


def positives(qrels, min_grade=1):
    pos = {}
    for l in open(qrels):
        q, _, d, g = l.split()[:4]
        if int(g) >= min_grade:
            pos.setdefault(q, set()).add(int(d))
    return pos


M = HOME / "se-data/msmarco"
# positive labels on passage train/dev; grade >= 2 for DL recovery counts
QRELS = {"t2ktrain": (M / "train2k.qrels", 1), "t2kval": (M / "train2k.qrels", 1), "dev": (M / "dev.qrels", 1),
         "dl19": (M / "dl19.qrels", 2), "dl20": (M / "dl20.qrels", 2)}


def merge(set_, outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    src = HOME / "se-runs/e40"
    units = [json.loads((src / f"{set_}-{s}.json").read_text())["score_unit"] for s in range(NSH)]
    ndocs = [json.loads((src / f"{set_}-{s}.json").read_text())["docs"] for s in range(NSH)]
    files = [gzip.open(src / f"{set_}-{s}.jsonl.gz", "rt") for s in range(NSH)]
    pos = positives(*QRELS[set_])
    lists = {}
    agg = {"queries": 0, "fallback_shard_queries": 0, "retried_shard_queries": 0, "rescuable_A10": 0, "r_negative": 0,
           "missing_targets": 0, "queries_with_missing": 0, "net_pools_N": 0, "net_pools_C": 0, "net_pools_P": 0, "net_pools_B": 0,
           "new_hits_N": 0, "new_hits_C": 0, "overlap_violation_N": 0, "overlap_violation_C": 0, "survivors": 0, "completions_N": 0,
           "cert_N": 0, "cert_full_N": 0, "need_hist": {}, "A08_sum": 0, "R_pos": 0, "N_pos": 0, "C_pos": 0, "P_pos": 0, "B_pos": 0, "H_pos": 0,
           "new_pos_in_H": 0, "new_pos_beyond_H": 0}
    for lines in zip(*files):
        rows = [json.loads(l) for l in lines]
        qid = rows[0]["qid"]
        assert all(r["qid"] == qid for r in rows)
        P = pos.get(qid, set())
        key = lambda sc, s, d: (-sc * units[s], s, d)
        R, Pp, H, Sh = [], [], [], []
        ext = {}
        props, unseen = [], []
        for s, r in enumerate(rows):
            for sc, d, e in r["b0"]:
                R.append(key(sc, s, d)); ext[(s, d)] = e
            for sc, d, e in r["p4"]:
                Pp.append(key(sc, s, d)); ext[(s, d)] = e
            for sc, d, e in r["h"]:
                H.append(key(sc, s, d)); ext[(s, d)] = e
            for sc, d, e in r["shallow"]:
                Sh.append(key(sc, s, d))
            c = r["champ"]
            agg["fallback_shard_queries"] += int(c["fallback"])
            agg["retried_shard_queries"] += int(r["retried"])
            for p in c["proposals"]:
                props.append((s, p["doc"], units[s], p["lo"], p["hi"], p["caps"], p["exact"], p["ext"]))
                ext[(s, p["doc"])] = p["ext"]
            if c["unseen_best"]:
                b, d = c["unseen_best"]
                unseen.append(key(b, s, d))
        R, Pp, H = sorted(R)[:K], sorted(Pp)[:K], sorted(H)[:K]
        # every H-only result must lie outside its shard's routed domain (else a domain, tie or scoring defect)
        rl = [-(-ndocs[s] // 64) for s in range(NSH)]
        doms = [set(r["domain"]) for r in rows]
        Rset = set(R)
        bad = [x for x in H if x not in Rset and (x[2] // rl[x[1]]) in doms[x[1]]]
        agg["h_minus_r_inside_domain"] = agg.get("h_minus_r_inside_domain", 0) + len(bad)
        Sh.sort()
        T0 = Sh[K - 1] if len(Sh) >= K else (0, 0, 0)
        tiles = list(unseen)
        surv = []
        for s, d, u, lo, hi, caps, ex, e in props:
            if (-hi * u, s, d) >= T0:
                tiles.append((-hi * u, s, d))
                continue
            need, part = 0, lo
            for v in caps:
                if (-part * u, s, d) < T0:
                    break
                need += 1
                part += v
            surv.append((need, s, d, u, lo, hi, ex))
        agg["survivors"] += len(surv)
        N = sorted(surv, key=lambda z: (z[0], -z[4] * z[3], -z[5] * z[3], z[1], z[2]))
        C = sorted(surv, key=lambda z: (-z[4] * z[3], -z[5] * z[3], z[1], z[2]))
        Bf = sorted(surv, key=lambda z: (z[1], z[2]))
        tilesN = tiles + [(-z[5] * z[3], z[1], z[2]) for z in N[PROBES:]]
        for z in N[:PROBES]:
            agg["need_hist"][str(z[0])] = agg["need_hist"].get(str(z[0]), 0) + 1
        agg["completions_N"] += min(PROBES, len(N))

        def final(sel):
            add = [(-z[6] * z[3], z[1], z[2]) for z in sel[:PROBES]]
            return sorted(R + add)[:K]
        FN, FC, FB = final(N), final(C), final(Bf)
        M = min(tilesN, default=(0, 0, 0))
        cert = sum(x < M for x in FN)
        agg["cert_N"] += cert
        agg["cert_full_N"] += int(cert >= K)
        Hs, Rs = set(H), set(R)
        for name, F in (("N", FN), ("C", FC)):
            if len(set(F) & Hs) < len(Rs & Hs):
                agg[f"overlap_violation_{name}"] += 1
            agg[f"new_hits_{name}"] += sum(x not in Rs for x in F)
        E = lambda L: {ext[(x[1], x[2])] for x in L}
        has = lambda L: bool(E(L) & P)
        pr, pn, pc, pp, pb, ph = has(R), has(FN), has(FC), has(Pp), has(FB), has(H)
        for nm, v in (("R", pr), ("N", pn), ("C", pc), ("P", pp), ("B", pb), ("H", ph)):
            agg[f"{nm}_pos"] += int(v)
        agg["net_pools_N"] += int(pn) - int(pr)
        agg["net_pools_C"] += int(pc) - int(pr)
        agg["net_pools_P"] += int(pp) - int(pr)
        agg["net_pools_B"] += int(pb) - int(pr)
        if not pr:
            agg["r_negative"] += 1
            if {p[7] for p in props} & P:
                agg["rescuable_A10"] += 1
        miss = (E(H) - E(R)) & P
        agg["missing_targets"] += len(miss)
        agg["queries_with_missing"] += int(bool(miss))
        agg["A08_sum"] += int(bool((E(H) | E(R)) & P)) - int(pr)
        newpos = (E(FN) - E(R)) & P
        agg["new_pos_in_H"] += len(newpos & E(H))
        agg["new_pos_beyond_H"] += len(newpos - E(H))
        agg["queries"] += 1
        lists[qid] = {"R": [ext[(x[1], x[2])] for x in R], "R_owner": [x[1] for x in R], "H": [ext[(x[1], x[2])] for x in H],
                      "H_owner": [x[1] for x in H], "N": [ext[(x[1], x[2])] for x in FN], "C": [ext[(x[1], x[2])] for x in FC],
                      "P": [ext[(x[1], x[2])] for x in Pp], "B": [ext[(x[1], x[2])] for x in FB], "cert": cert}
    n = agg["queries"]
    agg["A08"] = agg["A08_sum"] / n
    agg["A12_mean_new_hits_N"] = agg["new_hits_N"] / n
    agg["fallback_fraction"] = agg["fallback_shard_queries"] / (n * NSH)
    agg["mean_cert_N"] = agg["cert_N"] / n
    (out / f"{set_}-merge.json").write_text(json.dumps(agg, indent=1))
    with gzip.open(out / f"{set_}-lists.json.gz", "wt") as f:
        json.dump(lists, f)
    print(json.dumps({k: v for k, v in agg.items() if k != "need_hist"}, indent=1))


if __name__ == "__main__":
    {"merge": merge}[sys.argv[1]](*sys.argv[2:])
