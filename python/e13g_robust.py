"""E13g robustness (E13-RESULTS.md, rule fixed before this ran): price sensitivities in views A and B, judge queues at
the design peak, and disk bandwidth; classifies E13g as robust or nominal.
  python -B python/e13g_robust.py  -> runs/phase13-e13/robust.json + tables
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402
import e10_queue  # noqa: E402
import v7_cost  # noqa: E402

EXTRA, COORD = 257.94, 2.41 + 2.64 + 2.91
HOST_MS = 1.71 + 2.64 + 2.91       # judge host work in series per query: tokenize/assemble/H2D + decode + selection
NAME = "E13g: W + lead/evidence in 240 tokens, 255-context code (257.94 B)"
RAM_FLOOR = math.ceil(26.50 * 2 * 100e9 / 128e9)  # lowest measured RAM per page (V6): 42 servers
RAM_FLOOR += RAM_FLOOR % 2


def view_a(q=50, cache=0.40, smt=1.31, thr=2143, coord=COORD):
    r = e10_cost.quote(q, 0.911, extra=EXTRA, throughput=thr, router_ms=coord, ns=0.322, cache=cache, smt=smt)
    s, tot = r["servers"], r["total"]
    if s < RAM_FLOOR:  # RAM per page above the lowest measured is not supported: add servers
        tot += (RAM_FLOOR - s) * cm.PRICE["AX102"] * 1.2
        s = RAM_FLOOR
    return {"total": round(tot), "servers": s, "judge_gpus": r["judge_gpus"]}


def view_b(q=50, cache=0.40, smt=1.31, thr=2143, coord_mult=1.0):
    r = v7_cost.price(NAME, q, cache=cache, smt=smt, judge_thr=thr, coord_mult=coord_mult)
    return {"total": r["total"], "servers": r["servers"], "judge_gpus": r["judge_gpus"], "disk_peak_gbs": round(r["disk_peak_gbs"], 2)}


cases = [("nominal", {}), ("cache 30%", {"cache": 0.30}), ("SMT 1.15", {"smt": 1.15}),
         ("judge at laptop speed (1,601 pairs/s)", {"thr": 1601}), ("coordinator x 2", {"coord": 2})]
rows = []
for label, kw in cases:
    ka = {k: (COORD * v if k == "coord" else v) for k, v in kw.items()}
    kb = {("coord_mult" if k == "coord" else k): v for k, v in kw.items()}
    a, b = view_a(**ka), view_b(**kb)
    rows.append({"case": label, "A": a, "B": b, "under_30k": a["total"] < 30000 and b["total"] < 30000})

# what each failing case needs: the highest average q/s under $30k in both views
for r, (label, kw) in zip(rows, cases):
    lo, hi = 5.0, 50.0
    for _ in range(25):
        mid = (lo + hi) / 2
        ka = {k: (COORD * v if k == "coord" else v) for k, v in kw.items()}
        kb = {("coord_mult" if k == "coord" else k): v for k, v in kw.items()}
        ok = view_a(q=mid, **ka)["total"] < 30000 and view_b(q=mid, **kb)["total"] < 30000
        lo, hi = (mid, hi) if ok else (lo, mid)
    r["max_qps_under_30k_both_views"] = round(lo, 1)

queues = []
for thr in (2143, 1601):
    svc = 160 / thr + HOST_MS / 1000
    for cache in (0.40, 0.30):
        avg = 50 * (1 - cache)
        billed = view_a(cache=cache, thr=thr)["judge_gpus"]
        for load, rate in (("average", avg), ("design peak (2x)", 2 * avg)):
            for g in (billed, billed - 1):
                for bursty in (False, True):
                    s = e10_queue.sim(rate, svc, g, bursty)
                    queues.append({"pairs_s": thr, "cache": cache, "load": load, "misses_s": rate, "gpus": g, "one_down": g < billed,
                                   "arrivals": "bursty" if bursty else "Poisson", "rho": round(s["rho"], 3),
                                   "total_ms_p99": round(s["total_ms"][2], 1), "stable": s["stable"]})

nom_q = [x for x in queues if x["pairs_s"] == 2143 and x["cache"] == 0.40 and x["load"].startswith("design") and x["one_down"] and x["arrivals"] == "bursty"][0]
disk30 = view_b(cache=0.30)["disk_peak_gbs"]
checks = {
    "1 nominal under $30k in both views": rows[0]["under_30k"],
    "2 every single sensitivity under $30k": all(r["under_30k"] for r in rows[1:]),
    "3 peak queue, bursty, one GPU down: rho < 1 and p99 < 250 ms": nom_q["rho"] < 1 and nom_q["total_ms_p99"] < 250 and nom_q["stable"],
    "4 disk at peak <= 6 GB/s with cache 30%": disk30 <= 6.0,
}
verdict = "robust" if all(checks.values()) else "nominal"
out = {"rows": rows, "queues": queues, "checks": checks, "disk_peak_gbs_cache30": disk30, "verdict": verdict, "host_ms": HOST_MS}
(ROOT / "runs/phase13-e13/robust.json").write_text(json.dumps(out, indent=1))

print("| Case | View A | View B | Under $30k in both | Highest q/s under $30k in both |")
print("|---|---|---|---|---:|")
for r in rows:
    f = lambda v: f"${v['total']:,} ({v['servers']} + {v['judge_gpus']} GPUs)"
    print(f"| {r['case']} | {f(r['A'])} | {f(r['B'])} | {'yes' if r['under_30k'] else '**no**'} | {r['max_qps_under_30k_both_views']} |")
print()
print("| Judge pairs/s | Cache | Load | Misses/s | GPUs | Arrivals | rho | p99 ms | Stable |")
print("|---:|---:|---|---:|---|---|---:|---:|---|")
for x in queues:
    print(f"| {x['pairs_s']:,} | {x['cache']:.0%} | {x['load']} | {x['misses_s']:.0f} | {x['gpus']}{' (one down)' if x['one_down'] else ''} | {x['arrivals']} | {x['rho']:.2f} | {x['total_ms_p99']:.0f} | {'yes' if x['stable'] else 'no'} |")
print()
print(json.dumps(checks, indent=1), "\ndisk at peak, cache 30%:", disk30, "GB/s per server\nverdict:", verdict)
