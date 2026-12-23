"""E16 targets (docs/astra-directive-2026-12-23.md, section 4): the per-GPU judge throughput each fleet needs at the
design peak under E13g's frozen queue rule (E13-RESULTS.md, check 3: bursty arrivals c^2 = 4, one billed GPU down,
rho < 1 and p99 under 250 ms), computed with the existing simulator (python/e10_queue.py: query-level scheduling,
deterministic service = 160 / pairs-per-s + host work in series).
Host work in series per query: 7.26 ms (the frozen rule: 1.71 assembly + 2.64 decode + 2.91 selection) and, beside
it, 5.55 ms (decode + selection only, for an implementation whose tensor assembly overlaps the GPU) and 0 (all host
work overlapped).  usage: python e16_targets.py OUT.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e10_queue  # noqa: E402

AVG, DEPTH, P99_MS = 50, 160, 250.0


def ok(rate, thr, g, host_ms, seeds=(7, 8, 9)):
    svc = DEPTH / thr + host_ms / 1000
    rs = [e10_queue.sim(rate, svc, g, True, seed=s) for s in seeds]
    return all(r["stable"] and r["rho"] < 1 and r["total_ms"][2] < P99_MS for r in rs), rs


def need(rate, g, host_ms):
    lo, hi = 300.0, 20000.0
    if not ok(rate, hi, g, host_ms)[0]:
        return None
    for _ in range(22):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(rate, mid, g, host_ms)[0] else (mid, hi)
    return hi


out = []
for cache in (0.40, 0.30):
    peak = 2 * AVG * (1 - cache)
    for host in (7.26, 5.55, 0.0):
        for up in range(4, 9):           # GPUs serving; billed = up + 1 (one down)
            t = need(peak, up, host)
            stab = peak * DEPTH / up       # pairs/s per serving GPU at which rho = 1 with no host work
            out.append({"cache": cache, "peak_misses_s": peak, "host_ms_in_series": host, "billed": up + 1, "serving": up,
                        "stability_limit_pairs_s": round(stab, 1), "needed_pairs_s_p99_250": round(t, 0) if t else None})
            print(json.dumps(out[-1]), flush=True)
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
