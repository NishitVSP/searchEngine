"""W192 judge queues (second review, section 5): simulated, not measured on a GEX45.

Model:
- Each uncached query (miss) needs 160 judge pairs. Query-level scheduling: one GPU takes all 160 pairs of a query
  as 5 batches of 32, with no cross-query batching and no wait for a batch to fill. A query goes to the GPU with the
  least work queued; each GPU serves its queries in order.
- Service time per query = 160 / pairs-per-s (GPU compute, as measured by e10_models.py bench: token ids already
  on the GPU) + 1.71 ms of host work (query tokenization, assembling 160 rows from stored ids, transfer to the GPU;
  measured on the laptop at 192 tokens, p99 2.25 ms), in series. Deterministic.
- Arrivals: Poisson, and a bursty sensitivity with hyperexponential gaps (squared coefficient of variation 4).
- Throughput scenarios (pairs/s at 192 tokens): 1,683 measured on the laptop RTX 3050 (a floor: a server GPU is not
  slower); 2,254 projected for a GEX45 (4,000 x 1,683 / 2,987, the second review's rescaling); 10,098 = 1,683 x 6, the
  spec factor the cost model already uses for the page encoder GPUs (optimistic, unverified).
- GPU counts from e10_cost.py's rule (misses x 160 / (0.5 x throughput), rounded up, + 1 spare), and one fewer.
  usage: e10_queue.py OUT.json
"""

import heapq
import json
import math
import sys

import numpy as np

DEPTH, HOST_MS, SECONDS = 160, 1.71, 1800


def gpus_for(misses, thr):
    return math.ceil(misses * DEPTH / (0.5 * thr)) + 1


def sim(rate, svc, gpus, bursty, seed=7):
    rng = np.random.default_rng(seed)
    n = int(rate * SECONDS * 1.2) + 10
    if bursty:  # balanced-means H2, c^2 = 4
        c2 = 4.0
        p = 0.5 * (1 + math.sqrt((c2 - 1) / (c2 + 1)))
        fast = rng.random(n) < p
        gaps = np.where(fast, rng.exponential(1 / (2 * p * rate), n), rng.exponential(1 / (2 * (1 - p) * rate), n))
    else:
        gaps = rng.exponential(1 / rate, n)
    t_arr = np.cumsum(gaps)
    t_arr = t_arr[t_arr < SECONDS]
    free = [0.0] * gpus
    starts = []  # min-heap of start times of queries not yet started
    waits, qlen = [], []
    for t in t_arr:
        while starts and starts[0] <= t:
            heapq.heappop(starts)
        qlen.append(len(starts))
        g = min(range(gpus), key=free.__getitem__)
        s = max(t, free[g])
        free[g] = s + svc
        waits.append(s - t)
        if s > t:
            heapq.heappush(starts, s)
    w = np.array(waits[len(waits) // 10:]) * 1e3
    q = np.array(qlen[len(qlen) // 10:])
    third = len(w) // 3
    growing = w[2 * third:].mean() > 2 * max(w[third:2 * third].mean(), 1e-9) and w[2 * third:].mean() > 50
    tot = w + svc * 1e3
    pct = lambda a, p: float(np.percentile(a, p))
    return {"rho": rate * svc / gpus, "wait_ms": [pct(w, 50), pct(w, 95), pct(w, 99)], "total_ms": [pct(tot, 50), pct(tot, 95), pct(tot, 99)],
            "queue_mean": float(q.mean()), "queue_p99": pct(q, 99), "queue_max": int(q.max()),
            "stable": bool(rate * svc / gpus < 1 and not growing)}


def main():
    res = []
    for thr, label in ((1683, "laptop measured"), (2254, "GEX45 projected"), (10098, "x6 spec, optimistic")):
        svc = DEPTH / thr + HOST_MS / 1000
        for avg in (50, 100):
            sustained, peak = avg * 0.6, 2 * avg * 0.6
            n = gpus_for(sustained, thr)
            for load, rate in (("average", sustained), ("design peak (2x)", peak)):
                for g in (n, n - 1):
                    if g < 1:
                        continue
                    for bursty in (False, True):
                        r = sim(rate, svc, g, bursty)
                        res.append({"pairs_s": thr, "label": label, "avg_qps": avg, "load": load, "misses_s": rate, "gpus": g,
                                    "one_down": g == n - 1, "arrivals": "bursty (c2=4)" if bursty else "Poisson", **r})
            need = next(g for g in range(1, 100) if peak * svc / g < 1)
            need250 = next(g for g in range(1, 100) if sim(peak, svc, g, True)["total_ms"][2] < 250)
            res.append({"pairs_s": thr, "label": label, "avg_qps": avg, "summary": True, "gpus_billed": n,
                        "min_gpus_stable_at_peak": need, "min_gpus_p99_under_250ms_bursty_peak": need250})
    json.dump(res, open(sys.argv[1], "w"), indent=1)
    print("| Judge pairs/s | Avg q/s | Load | GPUs | Arrivals | rho | wait p50/p95/p99 ms | total p50/p95/p99 ms | queue mean/p99/max | stable |")
    print("|---|---:|---|---|---|---:|---|---|---|---|")
    for r in res:
        if r.get("summary"):
            continue
        print(f"| {r['pairs_s']:,} ({r['label']}) | {r['avg_qps']} | {r['load']} | {r['gpus']}{' (one down)' if r['one_down'] else ''} | {r['arrivals']} | "
              f"{r['rho']:.2f} | {'/'.join(f'{x:.0f}' for x in r['wait_ms'])} | {'/'.join(f'{x:.0f}' for x in r['total_ms'])} | "
              f"{r['queue_mean']:.2f}/{r['queue_p99']:.0f}/{r['queue_max']} | {'yes' if r['stable'] else '**NO**'} |")
    print()
    for r in res:
        if r.get("summary"):
            print(f"- {r['pairs_s']:,} pairs/s, {r['avg_qps']} q/s average: billed {r['gpus_billed']} GPUs; stable at the 2x peak from "
                  f"{r['min_gpus_stable_at_peak']}; bursty-peak p99 under 250 ms from {r['min_gpus_p99_under_250ms_bursty_peak']}")


if __name__ == "__main__":
    main()
