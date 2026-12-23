"""Distributed first-stage tail latency (docs/astra-directive-2026-12-23b.md, section 17), simulated.

953 logical 104.9M-page shards on 46 AX102 (2 copies); a query uses one copy of each shard, so 23 serving servers each
run about 41 shard searches on 16 cores (32 threads at the SMT gain), and the first stage ends when the slowest server
ends. Per-shard times are drawn per query from the 20 real partitions' measured per-query times (E17a, local depth 160,
single thread), rescaled so their mean equals V7's 10.47 ms per 104.9M shard-query. A server's time for one query is
the makespan of its shard tasks on its cores (longest-processing-time first). No queueing between queries here: this is
the latency of one query on an otherwise idle fleet, plus each scenario's slowdowns; the queue at load is the judge
queue model's job.
Scenarios: independent shards; correlated slowdown (a per-query factor shared by all servers, lognormal sigma 0.25);
one slow server (x3); one server down (its shards served by their other copies, spread over the rest).
  python tail_latency.py E17A_DIR  -> runs/phase16-e16/tail.json + table
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SHARDS, SERVERS, CORES, SMT, V7_MS = 953, 46, 16, 1.31, 10.47


def makespan(tasks, workers):
    if len(tasks) <= workers:
        return float(max(tasks)) if len(tasks) else 0.0
    loads = np.zeros(workers)
    for t in sorted(tasks, reverse=True):
        loads[np.argmin(loads)] += t
    return float(loads.max())


def main():
    A = Path(sys.argv[1])
    times = []
    for d in sorted(A.glob("e17a-shard-*")):
        reps = [dict((a, float(t)) for a, t in (l.split() for l in open(p))) for p in sorted(d.glob("k160.r*.times"))]
        times.append({q: float(np.median([r[q] for r in reps])) for q in reps[0]})
    qs = sorted(times[0])
    M = np.array([[t[q] for t in times] for q in qs])          # queries x 20 partitions, ms
    M *= V7_MS / M.mean()                                      # rescale to the 104.9M shard mean
    rng = np.random.default_rng(1717)
    workers = int(CORES * SMT)
    serving = SERVERS // 2
    per = np.full(serving, SHARDS // serving); per[: SHARDS % serving] += 1
    res = {}
    for name in ("independent", "correlated slowdown", "one slow server (x3)", "one server down"):
        lat = []
        for qi in range(len(qs)):
            row = M[qi]
            fac = float(np.exp(rng.normal(0, 0.25))) if name == "correlated slowdown" else 1.0
            cnt = per.copy()
            if name == "one server down":
                lost = cnt[0]; cnt = cnt[1:]
                cnt[: lost % len(cnt)] += lost // len(cnt) + 1
                cnt[lost % len(cnt):] += lost // len(cnt)
            ends = []
            for s, c in enumerate(cnt):
                tasks = rng.choice(row, size=c) * fac
                if name == "one slow server (x3)" and s == 0:
                    tasks = tasks * 3
                ends.append(makespan(tasks, workers))
            lat.append(max(ends))
        lat = np.array(lat)
        res[name] = {"p50": float(np.percentile(lat, 50)), "p95": float(np.percentile(lat, 95)), "p99": float(np.percentile(lat, 99)),
                     "mean": float(lat.mean())}
    res["single_shard_ms"] = {"p50": float(np.percentile(M, 50)), "p99": float(np.percentile(M, 99)), "mean": float(M.mean())}
    (ROOT / "runs/phase16-e16").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase16-e16/tail.json").write_text(json.dumps(res, indent=1))
    print("| Scenario | First stage p50 / p95 / p99 ms |")
    print("|---|---|")
    for k, v in res.items():
        print(f"| {k} | {v['p50']:.1f} / {v.get('p95', float('nan')):.1f} / {v['p99']:.1f} |")


if __name__ == "__main__":
    main()
