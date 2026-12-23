"""Maximum sustainable q/s under $30,000/month (docs/astra-directive-2026-12-23b.md, section 16): a discrete search
over fleets, with every constraint the cost views know plus two this round added.

For an architecture, a scenario and an average q/s:
- index servers = max(the cost view's own answer (storage, compute, RAM floor, disk bandwidth in view B),
  the whole-shard placement minimum: 2 x 953 copies of 104.9M-page shards, each server's fullest load
  = ceil(1906 / S) shard copies x shard bytes <= 3.84 TB x 75%), even;
- judge GPUs = max(the billing rule, the smallest fleet passing E13g's frozen queue check at that load: 2x peak,
  bursty arrivals, one billed GPU down, rho < 1, p99 under 250 ms), read from a table simulated once per judge speed;
- the bill = the cost view's bill + added servers + added GPUs (prices with 20% contingency).
The highest q/s under $30k is found on a grid (25-150 q/s), refined between the last passing and first failing point
after checking the bill rises with q/s on the grid.
  python capacity_frontier.py [JUDGE_PAIRS_S...]   -> runs/phase16-e16/frontier.json + tables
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

SHARD, PAGES = 104_938_071, 100e9
NSH = math.ceil(PAGES / SHARD)
USABLE = 3.84e12 * 0.75
SERVER, GPU = cm.PRICE["AX102"] * 1.2, cm.PRICE["GEX45"] * 1.2
COORD = 2.41 + 2.64 + 2.91
GRID = (25, 35, 40, 50, 60, 65, 70, 75, 80, 90, 100, 110, 120, 135, 150)


def placement_min(bpp, shard_pages=SHARD):
    n = math.ceil(PAGES / shard_pages)
    for S in range(2, 400, 2):
        if math.ceil(2 * n / S) * shard_pages * bpp <= USABLE:
            return S
    return None


def _passes(args):
    import e10_queue
    rate, svc, billed = args
    return all(r["stable"] and r["rho"] < 1 and r["total_ms"][2] < 250
               for r in (e10_queue.sim(rate, svc, billed - 1, True, seed=s) for s in (7, 8, 9)))


def _rate_max(args):
    """Highest peak miss rate (per s) that `billed` GPUs (one down) carry under the frozen check 3."""
    svc, billed = args
    lo, hi = 0.0, 0.95 * (billed - 1) / svc
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _passes((mid, svc, billed)) else (lo, mid)
    return billed, lo


def queue_table(thr, host_ms=1.71 + 2.64 + 2.91, max_billed=32):
    """{billed GPUs: highest peak miss rate passing the frozen check 3}, simulated (e10_queue.py), in parallel."""
    from multiprocessing import Pool
    svc = 160 / thr + host_ms / 1000
    with Pool(8) as pool:
        return dict(pool.map(_rate_max, [(svc, b) for b in range(2, max_billed + 1)]))


def robust_gpus(table, peak_misses):
    for b in sorted(table):
        if table[b] >= peak_misses:
            return b
    return None


def bill(arch, view, q, sc, tables):
    extra = arch["store"] + (arch["index"] - cm.Inputs().index_bytes)
    cache, smt = sc.get("cache", 0.40), sc.get("smt", 1.31)
    thr = sc.get("thr", arch["thr"])
    ram_floor = 26.50 / sc.get("ram_use", 1.0)
    if view == "A":
        r = e10_cost.quote(q, 0.911 * arch["cpu_mult"], extra=extra, throughput=thr, router_ms=COORD, ns=0.322, cache=cache, smt=smt)
        floor = math.ceil(ram_floor * 2 * PAGES / 128e9); floor += floor % 2
        servers, total, gpus = r["servers"], r["total"], r["judge_gpus"]
        if servers < floor:
            total += (floor - servers) * SERVER; servers = floor
    else:
        name = f"arch {arch['store']:.2f}/{arch['index']:.2f}"
        v7_cost.DESIGNS[name] = ("W", extra, 2143, None, COORD, 0.0)
        r = v7_cost.price(name, q, cache=cache, smt=smt, judge_thr=thr, cpu_mult=arch["cpu_mult"], ram_floor_bpp=ram_floor)
        if r is None:
            return None
        servers, total, gpus = r["servers"], r["total"], r["judge_gpus"]
    pmin = placement_min(arch["index"] + 22 + 10 + arch["store"], arch.get("shard_pages", SHARD))
    if pmin and servers < pmin:
        total += (pmin - servers) * SERVER; servers = pmin
    need = robust_gpus(tables[thr], 2 * q * (1 - cache))
    if need is None:
        return None
    if need > gpus:
        total += (need - gpus) * GPU; gpus = need
    return {"total": round(total), "servers": servers, "gpus": gpus, "placement_min": pmin}


def max_qps(arch, view, sc, tables):
    prev = None
    rows = []
    for q in GRID:
        b = bill(arch, view, q, sc, tables)
        rows.append((q, b))
        if b is None or b["total"] >= 30000:
            break
        prev = q
    mono = all(rows[i][1]["total"] <= rows[i + 1][1]["total"] for i in range(len(rows) - 1) if rows[i][1] and rows[i + 1][1])
    if prev is None:
        return 0.0, mono, rows
    hi = rows[-1][0] if rows[-1][0] != prev else prev
    lo = prev
    if hi > lo and mono:
        for _ in range(20):
            mid = (lo + hi) / 2
            b = bill(arch, view, mid, sc, tables)
            lo, hi = (mid, hi) if b and b["total"] < 30000 else (lo, mid)
    return round(lo, 1), mono, rows


def main():
    thrs = sorted({2143.0, *[float(x) for x in sys.argv[1:]]})
    tables = {t: queue_table(t) for t in thrs}
    archs = {
        "E13g, cost-model index, store 258.34 (measured at 105M)": {"store": 258.344, "index": 367.2, "thr": 2143.0, "cpu_mult": 1.0},
        "E13g, index and store measured at 105M": {"store": 258.344, "index": 345.12, "thr": 2143.0, "cpu_mult": 1.0},
        "E13g, half-size shards (cost-model index)": {"store": 258.344, "index": 367.2, "thr": 2143.0, "cpu_mult": 1.0, "shard_pages": SHARD / 2},
    }
    for t in thrs:
        if t != 2143.0:
            archs[f"E13g + E16 judge ({t:,.0f} pairs/s), measured index"] = {"store": 258.344, "index": 345.12, "thr": t, "cpu_mult": 1.0}
    scen = {"nominal": {}, "cache 30%": {"cache": 0.30}, "SMT 1.15": {"smt": 1.15}, "90% usable RAM": {"ram_use": 0.90},
            "judge at 2,143 (no E16 transfer)": {"thr": 2143.0},
            "combined (cache 30%, SMT 1.15, 90% RAM, 2,143)": {"cache": 0.30, "smt": 1.15, "ram_use": 0.90, "thr": 2143.0}}
    out = {"queue_tables": {str(t): v for t, v in tables.items()}, "archs": {}}
    for an, a in archs.items():
        rec = {}
        for view in ("A", "B"):
            for sn, sc in scen.items():
                m, mono, rows = max_qps(a, view, sc, tables)
                at50 = bill(a, view, 50, sc, tables)
                rec[f"{view} | {sn}"] = {"max_qps": m, "monotone": mono, "at50": at50}
        rec["conservative_max_qps_A"] = min(v["max_qps"] for k, v in rec.items() if k.startswith("A |"))
        rec["conservative_max_qps_B"] = min(v["max_qps"] for k, v in rec.items() if k.startswith("B |"))
        rec["nominal_max_qps_both"] = min(rec["A | nominal"]["max_qps"], rec["B | nominal"]["max_qps"])
        out["archs"][an] = rec
    (ROOT / "runs/phase16-e16").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase16-e16/frontier.json").write_text(json.dumps(out, indent=1))
    for an, rec in out["archs"].items():
        print(f"\n### {an}")
        print("| View | Scenario | Bill at 50 q/s (servers + GPUs) | Highest average q/s under $30k |")
        print("|---|---|---|---:|")
        for k, v in rec.items():
            if " | " not in k:
                continue
            view, sn = k.split(" | ")
            b = v["at50"]
            bs = f"${b['total']:,} ({b['servers']} + {b['gpus']})" if b else "n/a"
            print(f"| {view} | {sn} | {bs} | {v['max_qps']} |")
        print(f"conservative max q/s: A {rec['conservative_max_qps_A']}, B {rec['conservative_max_qps_B']}; nominal (both views) {rec['nominal_max_qps_both']}")


if __name__ == "__main__":
    main()
