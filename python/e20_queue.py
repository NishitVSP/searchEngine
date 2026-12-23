"""E20 (E20.md section 4): the two-stage serving queue with measured, per-request correlated service times.

Stage 1, the coordinator: C workers (FIFO, the earliest free worker), service = measured gather + decode + selection +
framing of the same request. Then the outbound transfer (half the measured round trip less the worker's own time).
Stage 2, the judge GPUs: the request goes to the active GPU with the least queued work (E16's architecture 1), service =
E16's per-request GPU distribution for that request (a GEX45 projection), less the 0.79 ms of assembly inside it,
plus the worker's measured parse + assembly. Then the reply transfer. A request is one correlated tuple, drawn by
trace index. E16's frozen check: bursty arrivals (H2, c^2 = 4) at the design peak (2 x average misses), one billed GPU
down, 1,800 s per cell, seeds 7-11; every seed's p99 < 250 ms, stable, offered utilization < 1 at both stages.

  e20_queue.py SEQ.jsonl OUT.json [LIVE_DIR]
SEQ.jsonl: se e20-coord's sequential records (runner). LIVE_DIR: live load tests (load-*.jsonl) to compare with the
simulation of the same cells.
"""
import heapq
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e16_queue import P99, SECONDS, SEEDS, arrivals, summarize  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY_IN_SERVICE_MS = 0.7926984800121772
KEYS = ("GEX45, full transfer", "GEX45, half transfer", "GEX45, none transfer")
MAX_BACKLOG = 5000          # a bounded queue: a cell whose backlog exceeds this fails (drops)


def tuples(seq_path):
    """Per request: coordinator ms, one-way transfer ms, and the GPU-stage ms for each GEX45 projection."""
    spec = json.loads((ROOT / "runs/phase16-e16/queue-spec.json").read_text())
    web = [l.strip() for l in open(ROOT / "runs/phase20-e20/web-qids.txt")]
    first = len(web) - len(spec["dists"][KEYS[0]]["request_ms"])          # E16's warm-up requests come first
    seq = {}
    for l in open(seq_path):
        r = json.loads(l)
        seq[r["qid"]] = r
    rows = []
    for i, q in enumerate(web[first:]):
        r = seq.get(q)
        if r is None:
            continue
        worker_ms = (r["worker_parse_us"] + r["worker_assemble_us"]) / 1e3
        rows.append({"qid": q, "coord": r["decode_ms"] + r["select_ms"] + r["encode_ms"],
                     "oneway": max(0.0, r["rtt_ms"] - worker_ms) / 2,
                     **{k: spec["dists"][k]["request_ms"][i] - ASSEMBLY_IN_SERVICE_MS + worker_ms for k in KEYS}})
    return rows


def dispatch_fifo(t, svc, workers):
    free = [(0.0, i) for i in range(workers)]
    heapq.heapify(free)
    start, done = np.empty(len(t)), np.empty(len(t))
    for j in np.argsort(t, kind="stable"):
        f, w = heapq.heappop(free)
        s = max(t[j], f)
        start[j], done[j] = s, s + svc[j]
        heapq.heappush(free, (done[j], w))
    return start, done


def dispatch_least_work(t, svc, gpus):
    """E16 architecture 1: each request to the GPU whose queue empties first (least queued work), in ready order."""
    free = np.zeros(gpus)
    start, done = np.empty(len(t)), np.empty(len(t))
    for j in np.argsort(t, kind="stable"):
        g = int(np.argmin(free))
        s = max(t[j], free[g])
        start[j], done[j] = s, s + svc[j]
        free[g] = done[j]
    return start, done


def simulate(rows, key, rate, coord_workers, active_gpus, seed, bursty=True):
    rng = np.random.default_rng(seed)
    t = arrivals(rate, bursty, rng)
    k = rng.integers(0, len(rows), len(t))
    coord = np.array([rows[i]["coord"] for i in k]) / 1e3
    oneway = np.array([rows[i]["oneway"] for i in k]) / 1e3
    gpu = np.array([rows[i][key] for i in k]) / 1e3
    c_start, c_done = dispatch_fifo(t, coord, coord_workers)
    ready = c_done + oneway
    g_start, g_done = dispatch_least_work(ready, gpu, active_gpus)
    final = g_done + oneway
    r = summarize(t, final, float(gpu.sum()), active_gpus)
    r["rho_coord"] = float(rate * coord.mean() / coord_workers)
    r["rho_gpu_offered"] = float(rate * gpu.mean() / active_gpus)
    r["coord_wait_p99_ms"] = float(np.percentile((c_start - t) * 1e3, 99))
    r["gpu_wait_p99_ms"] = float(np.percentile((g_start - ready) * 1e3, 99))
    r["dropped"] = int(r["backlog_max"] > MAX_BACKLOG)
    return r


def cell(rows, key, rate, coord_workers, billed):
    rs = [simulate(rows, key, rate, coord_workers, billed - 1, s) for s in SEEDS]
    ok = all(r["stable"] and r["rho_gpu_offered"] < 1 and r["rho_coord"] < 1 and r["p99"] < P99 and not r["dropped"] for r in rs)
    return {"key": key, "rate": rate, "billed": billed, "coord_workers": coord_workers, "passes": ok,
            "p99_per_seed": [round(r["p99"], 2) for r in rs], "p99_worst_seed": max(r["p99"] for r in rs),
            "p50_median": float(np.median([r["p50"] for r in rs])), "rho_gpu_offered": rs[0]["rho_gpu_offered"],
            "rho_coord": rs[0]["rho_coord"], "coord_wait_p99_ms": max(r["coord_wait_p99_ms"] for r in rs),
            "gpu_wait_p99_ms": max(r["gpu_wait_p99_ms"] for r in rs), "stable": all(r["stable"] for r in rs),
            "backlog_max": max(r["backlog_max"] for r in rs), "dropped": sum(r["dropped"] for r in rs)}


def coord_workers(avg_qps, cache):
    """Coordinator cores free for judge preparation at the design peak: the cost model's coordinator servers
    (e10_cost.quote: ceil((20 q + 7.96 ms x misses) / (1000 x 16 x util)) + 2 at the average load) x 16 cores,
    less the cores their other work takes at the peak (20 ms per query and 2.41 ms of routing per miss)."""
    import e10_cost
    q = e10_cost.quote(avg_qps, 0.911, cache=cache)
    peak, misses = 2 * avg_qps, 2 * avg_qps * (1 - cache)
    background = (20 * peak + 2.41 * misses) / 1000
    return q["routers"], int(16 * q["routers"] - math.ceil(background))


def rate_max(args):
    rows, key, workers, billed = args
    lo, hi = 0.0, 200.0
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cell(rows, key, mid, workers, billed)["passes"] else (lo, mid)
    return billed, lo


def main():
    from multiprocessing import Pool
    rows = tuples(sys.argv[1])
    out = {"requests": len(rows), "service_ms": {}, "cells": [], "tables": {}}
    for k in ("coord", "oneway") + KEYS:
        v = np.array([r[k] for r in rows])
        out["service_ms"][k] = {"mean": float(v.mean()), "p50": float(np.percentile(v, 50)), "p99": float(np.percentile(v, 99))}
    jobs = []
    for cache in (0.40, 0.30):
        routers, w = coord_workers(50, cache)
        out[f"coordinator at 50 q/s, cache {cache:.0%}"] = {"servers": routers, "free_cores_at_peak": w}
        for key in KEYS:
            for billed in (7, 8, 9):
                for workers in (w, 4):
                    jobs.append((rows, key, 2 * 50 * (1 - cache), workers, billed, cache))
    with Pool(8) as pool:
        res = pool.starmap(cell, [(r, k, rate, w, b) for r, k, rate, w, b, _ in jobs])
    for (_, _, _, _, _, cache), c in zip(jobs, res):
        out["cells"].append({"cache": cache, **c})
    # minimum billed GPUs per (key, cache) at 50 q/s with the cost model's coordinator
    out["min_billed"] = {}
    for cache in (0.40, 0.30):
        w = out[f"coordinator at 50 q/s, cache {cache:.0%}"]["free_cores_at_peak"]
        for key in KEYS:
            ok = [c["billed"] for c in out["cells"] if c["cache"] == cache and c["key"] == key and c["coord_workers"] == w and c["passes"]]
            out["min_billed"][f"{key} | cache {cache:.0%}"] = min(ok) if ok else None
    # rate tables for pricing (highest peak miss rate passing, per billed count), with the cost model's coordinator
    _, w40 = coord_workers(50, 0.40)
    with Pool(8) as pool:
        for key in KEYS:
            tab = dict(pool.map(rate_max, [(rows, key, w40, b) for b in range(4, 17)]))
            out["tables"][key] = {str(b): r for b, r in tab.items()}
    if len(sys.argv) > 3:
        out["live"] = live(Path(sys.argv[3]), rows)
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
    for c in out["cells"]:
        print(f"{c['key']:22s} cache {c['cache']:.0%} billed {c['billed']} coord {c['coord_workers']:2d}: p99 worst {c['p99_worst_seed']:7.1f} "
              f"rho_gpu {c['rho_gpu_offered']:.3f} {'PASS' if c['passes'] else 'fail'}")
    print(json.dumps(out["min_billed"], indent=1))


def live(d, rows):
    """Live load tests (se e20-coord --mode load against sleeping workers) against the simulation of the same cell."""
    res = {}
    for p in sorted(d.glob("load-*.jsonl")):
        meta = json.loads((d / (p.stem + ".json")).read_text())
        r = [json.loads(l) for l in open(p)]
        lat = np.array([x["latency_ms"] for x in r])
        w = lat[len(lat) // 10:]
        sim = [simulate(rows, meta["key"], meta["rate"], meta["threads"], meta["workers"], s) for s in SEEDS[:1]]
        res[p.stem] = {**meta, "requests": len(r), "live_p50": float(np.percentile(w, 50)), "live_p99": float(np.percentile(w, 99)),
                       "live_coord_wait_p99": float(np.percentile([x["coord_wait_ms"] for x in r], 99)),
                       "live_prep_ms_mean": float(np.mean([x["decode_ms"] + x["select_ms"] + x["encode_ms"] for x in r])),
                       "sim_p50": sim[0]["p50"], "sim_p99": sim[0]["p99"]}
    return res


if __name__ == "__main__":
    main()
