"""E20b screen (E20B.md, directive 24 Dec §8): does request splitting or cross-request packing save a judge GPU at 70 misses/s?

Two-stage queue as python/e20_queue.py (coordinator stage, transfer, judge GPUs), the same arrivals (common random
streams: the arrival trace depends only on rate and seed), the same per-request correlated tuples.
  C0  E20: a request on the GPU with the least queued work.
  C1  E16 architecture 2: four pieces of 40, each a measured microbatch time (E16 microbatch_ms, GEX45 projection),
      dispatched in arrival order to the GPU free first; completion at the last piece + 1 ms barrier.
  J2* optimistic packing/splitting bound: each request's GPU time split exactly into four quarters (no per-piece
      overhead, no barrier), pieces dispatched oldest-first to the GPU free first, and a further 2.7% of GPU time
      removed (all of E16's measured len8 padding waste). No real scheduler can beat it on these service times.
Seeds 7-11 (final), 1,800 s, H2 c^2 = 4, one billed GPU down, p99 < 250 ms, stable, both utilizations < 1.
  e20b.py screen SEQ.jsonl OUT.json
"""
import heapq
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e20_queue as Q  # noqa: E402
from e16_queue import P99, SEEDS, arrivals, summarize  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PAD = 0.027435517742383397        # E16: len8 padding waste on WEB


def pieces_dispatch(ready, piece_ms, gpus, barrier_ms):
    """Pieces in request ready order, each to the GPU free first. piece_ms: (n, 4) seconds. Returns completion times."""
    heap = [(0.0, g) for g in range(gpus)]
    heapq.heapify(heap)
    done = np.empty(len(ready))
    for j in np.argsort(ready, kind="stable"):
        fin = 0.0
        for s in piece_ms[j]:
            f, g = heapq.heappop(heap)
            st = max(ready[j], f)
            heapq.heappush(heap, (st + s, g))
            fin = max(fin, st + s)
        done[j] = fin + barrier_ms / 1e3
    return done


def simulate(arm, rows, key, mb, rate, coord_workers, active, seed):
    rng = np.random.default_rng(seed)
    t = arrivals(rate, True, rng)                     # common random numbers: same arrivals for every arm
    k = rng.integers(0, len(rows), len(t))
    coord = np.array([rows[i]["coord"] for i in k]) / 1e3
    oneway = np.array([rows[i]["oneway"] for i in k]) / 1e3
    gpu = np.array([rows[i][key] for i in k]) / 1e3
    _, c_done = Q.dispatch_fifo(t, coord, coord_workers)
    ready = c_done + oneway
    if arm == "C0":
        _, g_done = Q.dispatch_least_work(ready, gpu, active)
        busy = float(gpu.sum())
    elif arm == "C1":
        prng = np.random.default_rng(seed + 1000)
        pm = prng.choice(mb, size=(len(t), 4)) / 1e3
        g_done = pieces_dispatch(ready, pm, active, 1.0)
        busy = float(pm.sum())
    else:  # J2*
        pm = np.repeat((gpu * (1 - PAD) / 4)[:, None], 4, axis=1)
        g_done = pieces_dispatch(ready, pm, active, 0.0)
        busy = float(pm.sum())
    final = g_done + oneway
    r = summarize(t, final, busy, active)
    r["rho_gpu_offered"] = busy / (active * 1800.0)
    return r


def cell(arm, rows, key, mb, rate, workers, billed):
    rs = [simulate(arm, rows, key, mb, rate, workers, billed - 1, s) for s in SEEDS]
    ok = all(r["stable"] and r["rho_gpu_offered"] < 1 and r["p99"] < P99 for r in rs)
    return {"arm": arm, "key": key, "rate": rate, "billed": billed, "p99_per_seed": [round(r["p99"], 1) for r in rs],
            "p99_worst": round(max(r["p99"] for r in rs), 1), "rho": round(rs[0]["rho_gpu_offered"], 3), "passes": ok}


def screen(seq, out):
    from multiprocessing import Pool
    rows = Q.tuples(seq)
    spec = json.loads((ROOT / "runs/phase16-e16/queue-spec.json").read_text())
    _, w = Q.coord_workers(50, 0.40)
    jobs = []
    for key in ("GEX45, full transfer", "GEX45, none transfer"):
        mb = np.asarray(spec["dists"][key]["microbatch_ms"])
        for rate in (60, 70):
            for billed in (7, 8, 9):
                for arm in ("C0", "C1", "J2*"):
                    jobs.append((arm, rows, key, mb, rate, w, billed))
    with Pool(8) as pool:
        res = pool.starmap(cell, jobs)
    Path(out).write_text(json.dumps(res, indent=1))
    for r in res:
        print(f"{r['key']:22s} {r['rate']}/s billed {r['billed']} {r['arm']:4s} worst p99 {r['p99_worst']:7.1f} per seed {r['p99_per_seed']} "
              f"rho {r['rho']} {'PASS' if r['passes'] else 'fail'}")


if __name__ == "__main__" and sys.argv[1] == "screen":
    screen(*sys.argv[2:])


def rate_of(args):
    arm, rows, key, mb, workers, billed = args
    lo, hi = 30.0, 120.0
    for _ in range(8):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cell(arm, rows, key, mb, mid, workers, billed)["passes"] else (lo, mid)
    return arm, billed, lo


def rates(seq, out):
    from multiprocessing import Pool
    rows = Q.tuples(seq)
    spec = json.loads((ROOT / "runs/phase16-e16/queue-spec.json").read_text())
    _, w = Q.coord_workers(50, 0.40)
    key = "GEX45, full transfer"
    mb = np.asarray(spec["dists"][key]["microbatch_ms"])
    jobs = [(arm, rows, key, mb, w, b) for b in (7, 8) for arm in ("C0", "C1", "J2*")]
    with Pool(6) as pool:
        res = pool.map(rate_of, jobs)
    tab = {f"{a} billed {b}": round(r, 2) for a, b, r in res}
    Path(out).write_text(json.dumps(tab, indent=1))
    print(json.dumps(tab, indent=1))


if __name__ == "__main__" and sys.argv[1] == "rates":
    rates(*sys.argv[2:])
