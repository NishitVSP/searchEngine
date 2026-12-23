"""E17a analysis (E17.md, section 3): opportunity for certified shallow retrieval on 20 real partitions.

Per shard s and query q: measured single-thread time T_s(k, q) at local depths k (median of 3 interleaved repetitions)
and the exact local top-k lists. Scores are the engine's run-file scores (impact x the shard's score unit), so shards
compare on a common float scale (each shard's own statistics: an approximation of a global-statistics deployment).
For shallow depth m:
- T_lower = the 160th best of the union of every shard's local top m (or -inf if fewer than 160): a lower bound on the
  provisional threshold E17 would compute from its retained heaps;
- shard s may need repair only if its local m-th score >= T_lower (its skip certificates are bounded by its final
  shallow threshold, the local m-th score); shards with fewer than m local results never pruned and need none;
- projected CPU = sum_s T_s(m, q) + sum over shards needing repair T_s(160, q), against sum_s T_s(160, q).
Conservative: a real repair replays only unresolved ranges with the global floor, not the whole shard at 160.
  python e17_opportunity.py E17A_DIR  -> runs/phase17-e17/opportunity.json + table
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
K, DEPTHS = 160, (2, 4, 8, 16, 32, 160)


def runs(path):
    by = defaultdict(list)
    for l in open(path):
        q, _, d, r, s, *_ = l.split()
        by[q].append((-float(s), int(d)))
    return {q: sorted(v) for q, v in by.items()}          # best first: (-score, external id)


def main():
    A = Path(sys.argv[1])
    shards = sorted(int(p.name.split("-")[-1]) for p in A.glob("e17a-shard-*"))
    T, R = {}, {}
    for s in shards:
        d = A / f"e17a-shard-{s}"
        for k in DEPTHS:
            reps = [dict((a, float(t)) for a, t in (l.split() for l in open(p))) for p in sorted(d.glob(f"k{k}.r*.times"))]
            T[(s, k)] = {q: float(np.median([r[q] for r in reps])) for q in reps[0]}
            R[(s, k)] = runs(d / f"k{k}.trec") if (d / f"k{k}.trec").exists() else {}
    qs = sorted(T[(shards[0], 160)])
    res = {"shards": len(shards), "queries": len(qs), "depth_ratio": {}, "m": {}}
    for k in DEPTHS:
        rat = [np.median([T[(s, k)][q] for q in qs]) / np.median([T[(s, 160)][q] for q in qs]) for s in shards]
        tot = sum(T[(s, k)][q] for s in shards for q in qs) / sum(T[(s, 160)][q] for s in shards for q in qs)
        res["depth_ratio"][k] = {"median_over_shards_of_median_ratio": float(np.median(rat)), "total_cpu_ratio": float(tot),
                                 "ms_per_shard_query": float(np.mean([T[(s, k)][q] for s in shards for q in qs]))}
    # global top 160 from local top 160s
    glob = {}
    for q in qs:
        u = sorted(x for s in shards for x in R[(s, 160)].get(q, []))
        glob[q] = u[:K]
    winners = [sum(1 for s in shards if any(x in set(glob[q]) for x in R[(s, 160)].get(q, []))) for q in qs]
    res["shards_with_a_global_winner_mean"] = float(np.mean(winners))
    for m in DEPTHS[:-1]:
        rep_share, cpu_q, cpu_b = [], [], []
        for q in qs:
            tops = {s: R[(s, 160)].get(q, [])[:m] for s in shards}       # exact local top m (from the exact local top 160)
            u = sorted(x for v in tops.values() for x in v)
            t_low = u[K - 1] if len(u) >= K else None                    # (-score, id): larger tuple = lower rank
            need = []
            for s, v in tops.items():
                if len(v) < m:
                    continue                                             # never pruned
                if t_low is None or v[m - 1] <= t_low:                   # local m-th ranks at or above T_lower
                    need.append(s)
            rep_share.append(len(need) / len(shards))
            cpu_q.append(sum(T[(s, m)][q] for s in shards) + sum(T[(s, 160)][q] for s in need))
            cpu_b.append(sum(T[(s, 160)][q] for s in shards))
        res["m"][m] = {"repair_share_mean": float(np.mean(rep_share)), "repair_share_p95": float(np.percentile(rep_share, 95)),
                       "projected_cpu_ratio": float(np.sum(cpu_q) / np.sum(cpu_b)),
                       "projected_cpu_ratio_median_query": float(np.median(np.array(cpu_q) / np.maximum(np.array(cpu_b), 1e-9))),
                       "no_repair_lower_bound_ratio": res["depth_ratio"][m]["total_cpu_ratio"]}
    heur = max(4, math.ceil(2 * K / len(shards)))
    res["heuristic_m"] = heur
    (ROOT / "runs/phase17-e17").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase17-e17/opportunity.json").write_text(json.dumps(res, indent=1))
    print(f"{len(shards)} shards, {len(qs)} queries; shards holding a global top-160 winner: {res['shards_with_a_global_winner_mean']:.2f}")
    print("| Local depth k | ms per shard-query | T(k)/T(160): median shard / total |")
    print("|---:|---:|---|")
    for k, v in res["depth_ratio"].items():
        print(f"| {k} | {v['ms_per_shard_query']:.3f} | {v['median_over_shards_of_median_ratio']:.3f} / {v['total_cpu_ratio']:.3f} |")
    print()
    print("| m | Shards needing repair, mean / p95 (conservative) | Projected total CPU vs local 160 (conservative) | Per-query median | Lower bound (no repair) |")
    print("|---:|---|---:|---:|---:|")
    for m, v in res["m"].items():
        print(f"| {m}{' (heuristic)' if m == heur else ''} | {v['repair_share_mean']:.1%} / {v['repair_share_p95']:.1%} | {v['projected_cpu_ratio']:.3f} | "
              f"{v['projected_cpu_ratio_median_query']:.3f} | {v['no_repair_lower_bound_ratio']:.3f} |")


if __name__ == "__main__":
    main()
