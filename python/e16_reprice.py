"""E13g re-priced with this round's measurements (docs/astra-directive-2026-12-23.md, section 14), in both cost views.

Architectures: A existing E13g (store 257.94 B/page from the 100k sample); C store as measured over all 104.9M pages
(E13h: 217.02 B/page with one context model per 105M shard); C+ the same plus the index as measured at the
production shard size (Stage 5: 345.12 instead of the cost model's 367.2 B/page); B and D add E16's judge (pairs/s and
the smallest robust GPU count from runs/phase16-e16/price inputs) when given.
  python -B python/e16_reprice.py [JUDGE_PAIRS_S ROBUST_GPUS_CACHE40 ROBUST_GPUS_CACHE30]  -> runs/phase16-e16/reprice.json
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402
import v7_cost  # noqa: E402

COORD = 2.41 + 2.64 + 2.91
GPU = cm.PRICE["GEX45"] * 1.2
# E13h re-run at 240 tokens (run 51286933606): 258.344 B/page with one context model per 105M shard
STORE_SAMPLE, STORE_105M, INDEX_DELTA = 257.94, 258.344, 367.2 - 345.12
RAM_FLOOR = math.ceil(26.50 * 2 * 100e9 / 128e9); RAM_FLOOR += RAM_FLOOR % 2


def view_a(extra, q=50, cache=0.40, smt=1.31, thr=2143):
    r = e10_cost.quote(q, 0.911, extra=extra, throughput=thr, router_ms=COORD, ns=0.322, cache=cache, smt=smt)
    s, tot = r["servers"], r["total"]
    if s < RAM_FLOOR:
        tot += (RAM_FLOOR - s) * cm.PRICE["AX102"] * 1.2; s = RAM_FLOOR
    return {"total": round(tot), "servers": s, "judge_gpus": r["judge_gpus"]}


def view_b(extra, q=50, cache=0.40, smt=1.31, thr=2143):
    name = f"E13g variant {extra:.2f}"
    v7_cost.DESIGNS[name] = ("W", extra, 2143, None, COORD, 0.0)
    r = v7_cost.price(name, q, cache=cache, smt=smt, judge_thr=thr)
    return {"total": r["total"], "servers": r["servers"], "judge_gpus": r["judge_gpus"], "limit": r["limit"], "ram_bpp": round(r["ram_bpp"], 2)}


def with_gpus(v, need):
    if need and need > v["judge_gpus"]:
        return {**v, "total": round(v["total"] + (need - v["judge_gpus"]) * GPU), "judge_gpus": need}
    return v


def max_qps(f):
    lo, hi = 5.0, 200.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 30000 else (lo, mid)
    return round(lo, 1)


def main():
    thr = float(sys.argv[1]) if len(sys.argv) > 1 else 2143.0
    rob = {0.40: int(sys.argv[2]) if len(sys.argv) > 2 else None, 0.30: int(sys.argv[3]) if len(sys.argv) > 3 else None}
    archs = {"A: E13g as frozen (store 257.94)": (STORE_SAMPLE, 2143.0, False),
             "C: store as measured at 105M (258.34)": (STORE_105M, 2143.0, False),
             "C+: and index as measured at 105M (-22.08)": (STORE_105M - INDEX_DELTA, 2143.0, False)}
    if len(sys.argv) > 1:
        archs["B: A + E16 judge"] = (STORE_SAMPLE, thr, True)
        archs["B+C: measured store + E16 judge"] = (STORE_105M, thr, True)
        archs["B+C+: measured store and index + E16 judge"] = (STORE_105M - INDEX_DELTA, thr, True)
    scen = [("nominal", {}), ("cache 30%", {"cache": 0.30}), ("SMT 1.15", {"smt": 1.15})]
    out = {}
    for name, (extra, t, robust) in archs.items():
        rec = {}
        for lab, kw in scen:
            need = rob.get(kw.get("cache", 0.40)) if robust else None
            a = with_gpus(view_a(extra, thr=t, **kw), need)
            b = with_gpus(view_b(extra, thr=t, **kw), need)
            rec[lab] = {"A": a, "B": b}
        rec["q100"] = {"A": with_gpus(view_a(extra, q=100, thr=t), None), "B": with_gpus(view_b(extra, q=100, thr=t), None)}
        rec["max_qps_A"] = max_qps(lambda q: view_a(extra, q=q, thr=t)["total"])
        rec["max_qps_B"] = max_qps(lambda q: view_b(extra, q=q, thr=t)["total"])
        out[name] = rec
    (ROOT / "runs/phase16-e16/reprice.json").write_text(json.dumps(out, indent=1))
    print("| Architecture | Case | View A | View B (binding) |")
    print("|---|---|---|---|")
    for name, rec in out.items():
        for lab, _ in scen:
            a, b = rec[lab]["A"], rec[lab]["B"]
            print(f"| {name} | {lab} | ${a['total']:,} ({a['servers']} + {a['judge_gpus']}) | ${b['total']:,} ({b['servers']} + {b['judge_gpus']}, {b['limit']}) |")
        print(f"| {name} | 100 q/s | ${rec['q100']['A']['total']:,} | ${rec['q100']['B']['total']:,} |")
        print(f"| {name} | max q/s under $30k | {rec['max_qps_A']} | {rec['max_qps_B']} |")


if __name__ == "__main__":
    main()
