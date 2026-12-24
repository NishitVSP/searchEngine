"""E26c (E26.md, directive 24E §6.2): parent-request queue for judge depths above one 160-row frame.

A parent of depth d becomes child chunks [160, d - 160] (d > 160) or [d]. Per parent: coordinator preparation (E20's
measured decode + select + encode, scaled by d / 160, labelled), one-way transfer per child (E20 measured), GPU service
per child, reply transfer; latency = final reply - original parent arrival. GPU dispatch: central FIFO (each ready child
to the first free device; earliest ready time, then parent ordinal, then chunk index) or the serial control (both
children as one job on one device). Arrivals H2 (c^2 = 4) at 2 x avg_qps x (1 - cache), 1,800 s, seeds 7-11, one
billed GPU down; pass: every seed stable, offered utilization < 1, judge-stage p99 < 250 ms.

Service per child comes from SERVICE.json: {"source": ..., "keys": {transfer key: {chunk size: [ms, ...]}}} with the
lists of one key index-aligned by parent (the same request's chunks, so lengths and demands stay correlated).
  e26_queue.py table SERVICE.json SEQ.jsonl OUT.json DEPTH [MAX_BILLED]
"""
import json
import sys
from heapq import heapify, heappop, heappush
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e20_queue as Q  # noqa: E402
from e16_queue import P99, SEEDS, arrivals, summarize  # noqa: E402


def fifo_parents(ready_ms, service_ms, active_gpus, serial=False):
    """Directive 24E §6.2 reference (simultaneous-ready siblings after coordinator preparation)."""
    if active_gpus < 1 or len(ready_ms) != len(service_ms):
        raise ValueError("invalid workload")
    free = [(0.0, g) for g in range(active_gpus)]
    heapify(free)
    done = [0.0] * len(ready_ms)
    for i in sorted(range(len(ready_ms)), key=lambda j: (ready_ms[j], j)):
        parts = service_ms[i]
        if not parts or any(x <= 0 for x in parts):
            raise ValueError("invalid service trace")
        for work in ([sum(parts)] if serial else parts):
            t, g = heappop(free)
            finish = max(t, ready_ms[i]) + work
            heappush(free, (finish, g))
            done[i] = max(done[i], finish)
    return done


def chunks(depth):
    return [160, depth - 160] if depth > 160 else [depth]


def child_lists(svc, depth):
    """Service lists for each child, index-aligned by parent: the second 160 uses its own measured list ("160b")."""
    cs = chunks(depth)
    if len(cs) == 2:
        return [svc[160], svc["160b"] if cs[1] == 160 and "160b" in svc else svc[cs[1]]]
    return [svc[cs[0]]]


def simulate(rows, svc, depth, rate, coord_workers, active, seed, serial, pair=None, coord_scale=True):
    """As e20_queue.simulate (the same arrival and tuple streams first), with parent requests split into children.
    pair (AUDIT-24F §5): service index per coordinator row (the same qid), so a whole request is drawn; the random
    streams are drawn as before, so arrivals and coordinator rows are identical to the independent draw."""
    rng = np.random.default_rng(seed)
    t = arrivals(rate, True, rng)                                    # s
    k = rng.integers(0, len(rows), len(t))
    j = rng.integers(0, len(next(iter(svc.values()))), len(t))
    if pair is not None:
        j = pair[k]
    # E20's 160-row coordinator cost scaled by depth / 160; a per-parent capture at this depth (AUDIT-24F §5a) is not
    coord = np.array([rows[i]["coord"] for i in k]) * ((depth / 160) if coord_scale else 1.0) / 1e3
    oneway = np.array([rows[i]["oneway"] for i in k]) / 1e3
    c_start, c_done = Q.dispatch_fifo(t, coord, coord_workers)
    ready = c_done + oneway
    lists = child_lists(svc, depth)
    parts = [[lst[jj] / 1e3 for lst in lists] for jj in j]
    done = np.array(fifo_parents(list(ready), parts, active, serial))
    final = done + oneway
    busy = float(sum(sum(p) for p in parts))
    r = summarize(t, final, busy, active)
    r["rho_coord"] = float(rate * coord.mean() / coord_workers)
    r["rho_gpu_offered"] = float(rate * busy / len(t) / active)
    r["dropped"] = int(r["backlog_max"] > Q.MAX_BACKLOG)
    return r


def passes(r):
    return r["stable"] and r["rho_coord"] < 1 and r["rho_gpu_offered"] < 1 and r["p99"] < P99 and not r["dropped"]


def _cap(args):
    rows, svc, depth, w, billed, serial, pair = (args + (None,))[:7]
    def ok(rate):
        return all(passes(simulate(rows, svc, depth, rate, w, billed - 1, s, serial, pair)) for s in SEEDS)
    if not ok(1.0):
        return billed, 0.0
    lo, hi = 0.0, 300.0
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return billed, round(lo, 2)


def pairing(S, rows):
    """Service index per coordinator row by qid (AUDIT-24F §5); every row must be matched."""
    at = {q: i for i, q in enumerate(S["qids"])}
    missing = [r["qid"] for r in rows if r["qid"] not in at]
    if missing:
        raise ValueError(f"{len(missing)} coordinator rows have no service request")
    return np.array([at[r["qid"]] for r in rows])


def table(service, seq, out, depth, max_billed=24, min_billed=4, sampling="independent"):
    """{billed GPUs: highest peak parent-miss rate passing every check on all five seeds}, per key and schedule.
    sampling "paired" (AUDIT-24F §5) draws the coordinator row and the service lists of the same request."""
    from multiprocessing import Pool
    depth, max_billed, min_billed = int(depth), int(max_billed), int(min_billed)
    S = json.loads(Path(service).read_text())
    rows = Q.tuples(seq)
    pair = pairing(S, rows) if sampling == "paired" else None
    _, w = Q.coord_workers(50, 0.40)
    res = {"source": S.get("source"), "depth": depth, "chunks": chunks(depth), "sampling": sampling, "keys": {}}
    with Pool(6) as pool:
        for key, svc in S["keys"].items():
            svc = {(int(c) if str(c).isdigit() else c): v for c, v in svc.items()}
            if any(c not in svc for c in chunks(depth)):
                continue
            kr = {}
            for serial in (False, True):
                got = pool.map(_cap, [(rows, svc, depth, w, b, serial, pair) for b in range(min_billed, max_billed + 1)])
                kr["serial" if serial else "fifo"] = {b: v for b, v in got}
            res["keys"][key] = kr
            print(key, depth, json.dumps({n: {b: v for b, v in t.items() if b in (6, 7, 8, 10, 12, 14, 16)} for n, t in kr.items()}), flush=True)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1))


def seeds(service, seq, depth, key, rate, billed, serial=False):
    """Every seed's judge-stage p99 at one cell."""
    S = json.loads(Path(service).read_text())
    svc = {(int(c) if str(c).isdigit() else c): v for c, v in S["keys"][key].items()}
    rows = Q.tuples(seq)
    _, w = Q.coord_workers(50, 0.40)
    out = [simulate(rows, svc, int(depth), float(rate), w, int(billed) - 1, s, serial == "serial") for s in SEEDS]
    print(json.dumps([{"seed": s, **r} for s, r in zip(SEEDS, out)], indent=1))


if __name__ == "__main__":
    {"table": table, "seeds": seeds}[sys.argv[1]](*sys.argv[2:])
