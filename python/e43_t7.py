"""E43 T7 (27A): routing headroom before champions, on the training 1,600 (descriptive diagnostic).

- H-membership oracle: per shard, the original budget's number of ranges chosen by the count of whole-domain (H) docs,
  ties by the router's original position, then range ID. F21 = Σ(overlap_oracle − overlap_R) / Σ(len(H) − overlap_R).
- Positive-count analogue (sees judgments; labelled): ranges by the count of known H positives, then by H count.
- Certification: omitted ranges whose stored upper key (weighted range maxima, the router's U bounds) could beat the
  exact global 160th key, and against the actually known threshold T0; per query, the fraction of visited-range count.
  e43_t7.py OUT
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e43_waterfall as W  # noqa: E402

HOME = Path.home()


def main(out):
    O = Path(out)
    units, ndocs, cut = W.meta()
    rl = [-(-n // 64) for n in ndocs]
    ub = [{} for _ in range(W.NSH)]
    for s in range(W.NSH):
        for l in open(O / f"w4-{s}.jsonl"):
            o = json.loads(l)
            ub[s][o["qid"]] = o["ub"]
    routes = []
    for s in range(W.NSH):
        m = {}
        for l in open(HOME / f"se-runs/e27/t2ktrain/w/{s}/q.route"):
            q, rs = l.rstrip("\n").split("\t")
            m[q] = [int(x) for x in rs.split(",") if x]
        routes.append(m)
    pos = W.qrels()
    num = den = 0
    pnum = pden = 0
    cert_vs_h160 = cert_vs_t0 = visited = 0
    heavy = 0
    nq = 0
    for q, recs in W.records():
        nq += 1
        R, H, T0, C, rej, head = W.lexical(recs, units)
        ext = {}
        for s, r in enumerate(recs):
            for sc, d, e in r["h"]:
                ext[(s, d)] = str(e)
        P = pos.get(q, set())
        ovR = len(set(R) & set(H))
        ovO = 0
        posO = posR = 0
        extra_q = 0
        vis_q = 0
        for s, r in enumerate(recs):
            dom = set(r["domain"])
            b = len(dom)
            hs = [x for x in H if x[1] == s]
            cnt, pcnt = {}, {}
            for x in hs:
                rr = x[2] // rl[s]
                cnt[rr] = cnt.get(rr, 0) + 1
                if ext[(s, x[2])] in P:
                    pcnt[rr] = pcnt.get(rr, 0) + 1
            order = {rg: i for i, rg in enumerate(routes[s].get(q, []))}
            pref = lambda rg: (order.get(rg, 10 ** 6), rg)
            nr = -(-ndocs[s] // rl[s])
            oracle = sorted(range(nr), key=lambda rg: (-cnt.get(rg, 0), *pref(rg)))[:b]
            ovO += sum(cnt.get(rg, 0) for rg in oracle)
            poracle = sorted(range(nr), key=lambda rg: (-pcnt.get(rg, 0), -cnt.get(rg, 0), *pref(rg)))[:b]
            posO += sum(pcnt.get(rg, 0) for rg in poracle)
            posR += sum(pcnt.get(rg, 0) for rg in dom)
            u = ub[s][q]
            for rg in range(nr):
                if rg in dom or rg >= len(u):
                    continue
                k = (-u[rg] * units[s], s, rg * rl[s])
                if len(H) >= W.K and k < H[W.K - 1]:
                    cert_vs_h160 += 1
                    extra_q += 1
                if T0 is not None and k < T0:
                    cert_vs_t0 += 1
            vis_q += b
        visited += vis_q
        num += ovO - ovR
        den += len(H) - ovR
        pnum += posO - posR
        heavy += extra_q > 0.05 * vis_q
    res = {"queries": nq, "F21_overlap_recovered": num / den if den else None, "oracle_overlap_gain": num, "missing_H": den,
           "positive_oracle_sees_judgments": {"positives_gained_over_R_domain": pnum},
           "certification": {"omitted_ranges_beating_true_h160": cert_vs_h160, "omitted_ranges_beating_T0": cert_vs_t0,
                             "visited_ranges": visited, "queries_needing_more_than_5pct_extra": heavy,
                             "fraction_queries_heavy": heavy / nq}}
    (O / "t7.json").write_text(json.dumps(res, indent=1), newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
