"""E16 judge queues (E16.md, section 6): the frozen check 3 of E13g's robustness rule (design peak = 2 x average misses,
bursty arrivals c^2 = 4, one billed GPU down, rho < 1 and p99 under 250 ms) with measured service-time distributions.

Architecture 1: a whole request (160 pairs) on one GPU, sent to the GPU with the least queued work (e10_queue.py).
Architecture 2: a request split into m microbatches dispatched in arrival order to whichever GPU frees first; the
request completes when its last microbatch does, plus a dispatch/barrier overhead. Simulated; microbatch times measured.

Service per request on a GPU = the GPU part (a measured distribution, scaled to the projected mean) + the host work
counted in series on that GPU. Host readings: "frozen" puts decode + selection (5.55 ms) in series on the GPU worker,
as E13g's rule did; "coordinator" puts it on the coordinator (already billed there): it adds latency, not GPU time.
  e16_queue.py SPEC.json OUT.json      (SPEC: service distributions and projections, written by e16_report.py)
"""
import heapq
import json
import math
import sys

import numpy as np

SECONDS, SEEDS, P99 = 1800, (7, 8, 9, 10, 11), 250.0


def arrivals(rate, bursty, rng):
    n = int(rate * SECONDS * 1.3) + 10
    if bursty:  # balanced-means H2, c^2 = 4 (as e10_queue.py)
        c2 = 4.0
        p = 0.5 * (1 + math.sqrt((c2 - 1) / (c2 + 1)))
        fast = rng.random(n) < p
        gaps = np.where(fast, rng.exponential(1 / (2 * p * rate), n), rng.exponential(1 / (2 * (1 - p) * rate), n))
    else:
        gaps = rng.exponential(1 / rate, n)
    t = np.cumsum(gaps)
    return t[t < SECONDS]


def summarize(t_arr, done, busy, gpus):
    lat = (np.array(done) - t_arr) * 1e3
    w = lat[len(lat) // 10:]
    third = len(w) // 3
    growing = w[2 * third:].mean() > 2 * max(w[third:2 * third].mean(), 1e-9) and w[2 * third:].mean() > 50
    rho = busy / (gpus * SECONDS)
    # backlog: requests arrived and not finished, sampled at each arrival
    fin = np.sort(np.array(done))
    backlog = np.arange(1, len(t_arr) + 1) - np.searchsorted(fin, t_arr, side="right")
    pct = lambda p: float(np.percentile(w, p))
    return {"rho": float(rho), "p50": pct(50), "p95": pct(95), "p99": pct(99), "p999": pct(99.9), "max_ms": float(w.max()),
            "backlog_mean": float(backlog.mean()), "backlog_max": int(backlog.max()),
            "completed_in_horizon": float((np.array(done) <= SECONDS).mean()), "stable": bool(rho < 1 and not growing)}


def sim1(rate, gpu_ms, host_gpu_ms, host_lat_ms, gpus, bursty, seed):
    rng = np.random.default_rng(seed)
    t_arr = arrivals(rate, bursty, rng)
    svc = rng.choice(gpu_ms, size=len(t_arr)) / 1e3 + host_gpu_ms / 1e3
    free = [0.0] * gpus
    done, busy = [], 0.0
    for t, s in zip(t_arr, svc):
        ready = t + host_lat_ms / 1e3               # coordinator work before the GPU (latency only)
        g = min(range(gpus), key=free.__getitem__)
        start = max(ready, free[g])
        free[g] = start + s
        done.append(free[g]); busy += s
    return summarize(t_arr, done, busy, gpus)


def sim2(rate, mb_ms, m, overhead_ms, host_gpu_ms, host_lat_ms, gpus, bursty, seed):
    rng = np.random.default_rng(seed)
    t_arr = arrivals(rate, bursty, rng)
    heap = [(0.0, g) for g in range(gpus)]       # (time free, gpu)
    heapq.heapify(heap)
    done, busy = [], 0.0
    for t in t_arr:
        ready = t + host_lat_ms / 1e3
        fin = 0.0
        svc = rng.choice(mb_ms, size=m) / 1e3
        svc[0] += host_gpu_ms / 1e3                 # frozen reading: the host work occupies the first microbatch's GPU
        for s in svc:
            f, g = heapq.heappop(heap)
            start = max(ready, f)
            end = start + s
            busy += s
            heapq.heappush(heap, (end, g))
            fin = max(fin, end)
        done.append(fin + overhead_ms / 1e3)
    return summarize(t_arr, done, busy, gpus)


def run_cell(arch, rate, dist, gpus, bursty, host, cfg):
    host_gpu = cfg["host_series_ms"] + (cfg["decode_select_ms"] if host == "frozen" else 0.0)
    host_lat = 0.0 if host == "frozen" else cfg["decode_select_ms"]
    rs = []
    for seed in SEEDS:
        if arch == 1:
            rs.append(sim1(rate, dist["request_ms"], host_gpu, host_lat, gpus, bursty, seed))
        else:
            rs.append(sim2(rate, dist["microbatch_ms"], dist["microbatches"], cfg["dispatch_ms"], host_gpu, host_lat, gpus, bursty, seed))
    keys = rs[0].keys()
    med = {k: float(np.median([r[k] for r in rs])) for k in keys if k != "stable"}
    # offered load per serving GPU, as e10_queue.py computes rho (the frozen rule's rho)
    per_req = (np.mean(dist["request_ms"]) if arch == 1 else dist["microbatches"] * np.mean(dist["microbatch_ms"])) + host_gpu
    med["rho_offered"] = float(rate * per_req / 1e3 / gpus)
    med["p99_worst_seed"] = max(r["p99"] for r in rs)
    med["stable"] = all(r["stable"] for r in rs)
    med["passes"] = med["stable"] and med["rho_offered"] < 1 and all(r["p99"] < P99 for r in rs)
    return med


def main():
    spec = json.load(open(sys.argv[1]))
    out = {"spec": {k: v for k, v in spec.items() if k != "dists"}, "cells": [], "min_robust": []}
    for name, dist in spec["dists"].items():          # each: a service distribution at one projected speed
        for arch in (1, 2):
            if arch == 2 and "microbatch_ms" not in dist:
                continue
            for host in ("frozen", "coordinator"):
                for cache in (0.40, 0.30):
                    avg = spec["avg_qps"] * (1 - cache)
                    found = None
                    for billed in range(5, 13):
                        for load, rate in (("average", avg), ("peak", 2 * avg)):
                            for down in (False, True):
                                for bursty in (False, True):
                                    robust_cell = load == "peak" and down and bursty
                                    if not robust_cell and (billed > 9 or name not in spec.get("full_grid", [])):
                                        continue
                                    r = run_cell(arch, rate, dist, billed - down, bursty, host, spec)
                                    out["cells"].append({"dist": name, "arch": arch, "host": host, "cache": cache, "billed": billed,
                                                         "load": load, "one_down": down, "arrivals": "bursty" if bursty else "Poisson", **r})
                                    if load == "peak" and down and bursty and r["passes"] and found is None:
                                        found = billed
                        if found is not None and billed >= 9:
                            break
                    out["min_robust"].append({"dist": name, "arch": arch, "host": host, "cache": cache, "min_billed_gpus": found})
                    print(name, "arch", arch, host, f"cache {cache:.0%}", "->", found, flush=True)
    json.dump(out, open(sys.argv[2], "w"), indent=1)


if __name__ == "__main__":
    main()
