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
import os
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
HOST_FROZEN = 1.71 + 2.64 + 2.91          # judge host work in series, frozen reading
HOST_E16 = 0.79 + 2.64 + 2.91             # with E16's measured assembly (0.79 ms on WEB)
GRID = (5, 10, 15, 20, 25, 35, 40, 50, 60, 65, 70, 75, 80, 90, 100, 110, 120, 135, 150)   # from 5 (directive 23c section 3.2)
# directive 23c section 3.3 / 11 corrections (AUDIT-23C.md): FRONTIER_CORRECTED=1 reads time and disk at the effective
# RAM per page, uses the exact lowest measured RAM cap (FLOOR_BPP, FLOOR_MODEL, FLOOR_READS from V8 if it lowered it),
# applies each architecture's own read volume, and checks disk bandwidth in view A too
CORRECTED = os.environ.get("FRONTIER_CORRECTED") == "1"
FLOOR_BPP = float(os.environ.get("FLOOR_BPP", "26.4996"))
FLOOR_MODEL = float(os.environ["FLOOR_MODEL"]) if "FLOOR_MODEL" in os.environ else None
FLOOR_READS = float(os.environ["FLOOR_READS"]) if "FLOOR_READS" in os.environ else None
DISK_GBS = 6.0
PROFILE = cm.PROFILES[os.environ.get("FRONTIER_PROFILE", "legacy")]   # E22: billing profile for both views


def placement_min(bpp, shard_pages=SHARD):
    n = math.ceil(PAGES / shard_pages)
    for S in range(2, 400, 2):
        if math.ceil(2 * n / S) * shard_pages * bpp <= USABLE:
            return S
    return None


def _passes(args):
    import e10_queue
    rate, svc, billed, p99 = args
    return all(r["stable"] and r["rho"] < 1 and r["total_ms"][2] < p99
               for r in (e10_queue.sim(rate, svc, billed - 1, True, seed=s) for s in (7, 8, 9)))


def _rate_max(args):
    """Highest peak miss rate (per s) that `billed` GPUs (one down) carry under the frozen check 3."""
    svc, billed, p99 = args
    lo, hi = 0.0, 0.95 * (billed - 1) / svc
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _passes((mid, svc, billed, p99)) else (lo, mid)
    return billed, lo


def queue_table(thr, host_ms=1.71 + 2.64 + 2.91, max_billed=32, latency_ms=0.0):
    """{billed GPUs: highest peak miss rate passing the frozen check 3}, simulated (e10_queue.py), in parallel.
    latency_ms: work before the GPU that adds latency but does not occupy it (the coordinator reading): the p99 bound
    is lowered by it."""
    from multiprocessing import Pool
    svc = 160 / thr + host_ms / 1000
    with Pool(8) as pool:
        return dict(pool.map(_rate_max, [(svc, b, 250.0 - latency_ms) for b in range(2, max_billed + 1)]))


def robust_gpus(table, peak_misses):
    for b in sorted(table):
        if table[b] >= peak_misses:
            return b
    return None


def bill(arch, view, q, sc, tables):
    extra = arch["store"] + (arch["index"] - cm.Inputs().index_bytes)
    diag = {}
    cache, smt = sc.get("cache", 0.40), sc.get("smt", 1.31)
    thr = sc.get("thr", arch["thr"])
    disk = sc.get("disk", DISK_GBS)
    depth = arch.get("depth", 160)                      # E26: judged candidates per miss (pairs per miss = depth)
    jm = depth / 160 if "depth" in arch else arch.get("judge_mult", 1.0)
    # AUDIT-24F §4: decode and selection run over the gathered rows, which can exceed the judged rows (24F); 24E arms
    # carry no "gather" and keep depth
    coord_ms = arch.get("coord_ms", 2.41 + (2.64 + 2.91) * arch.get("gather", depth) / 160 if "depth" in arch else COORD)
    ram_floor = 26.50 / sc.get("ram_use", 1.0)
    if view == "A":
        # AX102 only, as view B: the measured RAM per page (V6/V7) is for 128 GB AX102 servers. The cost model's
        # storage-dense AX162-4 option would otherwise win once compute stops binding, with no RAM measurement behind it.
        saved = dict(cm.INDEX_HW); cm.INDEX_HW.clear(); cm.INDEX_HW["AX102"] = saved["AX102"]
        try:
            r = e10_cost.quote(q, 0.911 * arch["cpu_mult"], extra=extra, throughput=thr / jm, router_ms=coord_ms, ns=0.322, cache=cache, smt=smt,
                               profile=PROFILE, offload_tb=arch.get("offload_tb", 0.0))
        finally:
            cm.INDEX_HW.clear(); cm.INDEX_HW.update(saved)
        if CORRECTED:
            floor = math.ceil(FLOOR_BPP / sc.get("ram_use", 1.0) * 2 * PAGES / 128e9 - 1e-9)
        else:
            floor = math.ceil(ram_floor * 2 * PAGES / 128e9)
        floor += floor % 2
        servers, total, gpus = r["servers"], r["total"], r["judge_gpus"]
        diag.update({"quote_servers": servers, "ram_floor": floor, "routers": r["routers"]})
        if servers < floor:
            total += (floor - servers) * SERVER; servers = floor
        if CORRECTED:   # the same physical disk limit as view B, with this architecture's own reads
            rd = arch.get("read_mb") or v7_cost.V7["W-bpp2944"]["read_mb"] * arch.get("read_mult", 1.0)
            dneed = math.ceil(NSH * rd * 1e6 * 2 * q * (1 - cache) / 1e9 / disk); dneed += dneed % 2
            diag["disk_need"] = dneed
            if servers < dneed:
                total += (dneed - servers) * SERVER; servers = dneed
    else:
        name = f"arch {arch['store']:.2f}/{arch['index']:.2f}"
        v7_cost.DESIGNS[name] = ("W", extra, 2143, None, coord_ms, 0.0)
        cmb = arch.get("cpu_mult_b", arch["cpu_mult"])
        add_ms = None if "router_ms" not in arch else arch["router_ms"] - 0.126 * cmb   # routing once, net of V7's own
        if CORRECTED:
            r = v7_cost.price(name, q, cache=cache, smt=smt, judge_thr=thr / jm, cpu_mult=cmb, ram_use=sc.get("ram_use", 1.0),
                              read_mult=arch.get("read_mult", 1.0), measured_read_mb=arch.get("read_mb"), floor_bpp=FLOOR_BPP,
                              floor_model=FLOOR_MODEL, floor_reads=FLOOR_READS, profile=PROFILE, offload_tb=arch.get("offload_tb", 0.0),
                              disk_gbs=disk, add_ms=add_ms)
        else:
            r = v7_cost.price(name, q, cache=cache, smt=smt, judge_thr=thr, cpu_mult=arch["cpu_mult"], ram_floor_bpp=ram_floor,
                              profile=PROFILE)
        if r is None:
            return None
        servers, total, gpus = r["servers"], r.get("total_exact", r["total"]), r["judge_gpus"]
        diag.update({k: r[k] for k in ("binding", "cpu_servers", "ram_servers", "disk_servers", "limit") if k in r})
    pmin = placement_min(arch["index"] + 22 + 10 + arch["store"], arch.get("shard_pages", SHARD))
    if arch.get("placement_hosts"):          # E24: independent evidence placement (backups on the coordinators)
        pmin = arch["placement_hosts"]
    diag["servers_before_placement"] = servers
    if pmin and servers < pmin:
        total += (pmin - servers) * SERVER; servers = pmin
    if arch.get("parent_tables"):     # E26: per-parent tables measured for this depth (no arrival scaling)
        pt = arch["parent_tables"].get(str(thr))
        if pt is None and arch.get("strict"):   # AUDIT-24F §3: a transfer missing from the evidence fails closed
            raise KeyError(f"no parent table for transfer {thr} at judge depth {depth}")
        pt = pt or arch["parent_tables"].get("default")
        peak = 2 * q * (1 - cache)
        exact = arch.get("exact_counts", {}).get(f"{thr}|{round(peak, 6)}")   # AUDIT-24F: a direct all-seed test at this rate
        need = exact if exact else (robust_gpus({int(k): v for k, v in pt.items()}, peak) if pt else None)
        diag["queue_source"] = "direct test" if exact else "table"
    else:
        qt = arch.get("queue_tables", {}).get(str(thr)) if arch.get("queue_tables") else None   # E20: measured two-stage tables
        table = {int(k): v for k, v in qt.items()} if qt else tables[(thr, arch.get("host_ms", HOST_FROZEN), arch.get("latency_ms", 0.0))]
        need = robust_gpus(table, 2 * q * (1 - cache) * jm)   # the proxy: independent 160-row arrivals
    if need is None:
        return None
    diag["gpus_billed_by_model"], diag["gpus_queue_need"] = gpus, need
    if need > gpus:
        total += (need - gpus) * GPU; gpus = need
    return {"total": round(total), "total_exact": total, "servers": servers, "gpus": gpus, "placement_min": pmin, **diag}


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
    s_gpu = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0          # E16's measured GPU-part speedup on WEB
    e17 = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0            # E17's measured first-stage CPU ratio
    e15 = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0            # E15's pooled first-stage CPU ratio
    e19 = float(sys.argv[4]) if len(sys.argv) > 4 else None           # E19's pooled first-stage CPU vs fixed 4 B0 (E17 included)
    full = round(2143.0 * s_gpu, 1)
    base = {"store": 258.344, "index": 345.12}
    archs = {
        "A: E13g (index and store measured at 105M), judge 2,143": {**base, "thr": 2143.0, "host_ms": HOST_FROZEN, "cpu_mult": 1.0},
        "A': E13g, cost-model index (367.2), half-size shards": {"store": 258.344, "index": 367.2, "thr": 2143.0, "host_ms": HOST_FROZEN,
                                                                "cpu_mult": 1.0, "shard_pages": SHARD / 2},
        f"B: A + E16 judge ({full:,.0f} pairs/s, full transfer)": {**base, "thr": full, "host_ms": HOST_E16, "cpu_mult": 1.0},
        f"C: A + E17 (first stage x{e17})": {**base, "thr": 2143.0, "host_ms": HOST_FROZEN, "cpu_mult": e17},
        f"D: A + E16 + E17 + E15 (x{e17 * e15:.3f})": {**base, "thr": full, "host_ms": HOST_E16, "cpu_mult": e17 * e15},
        "D': D with decode + selection on the coordinator (secondary queue reading)": {**base, "thr": full, "host_ms": 0.79,
                                                                                         "latency_ms": 2.64 + 2.91, "cpu_mult": e17 * e15},
    }
    if e19 is not None:     # E19: D with the routing budget reinvested (only E and E' are computed, into runs/phase19-e19)
        archs = {f"E: A + E16 + E17 + E19 routing (x{e19:.3f})": {**base, "thr": full, "host_ms": HOST_E16, "cpu_mult": e19},
                 "E': E with decode + selection on the coordinator (secondary queue reading)": {**base, "thr": full, "host_ms": 0.79,
                                                                                                 "latency_ms": 2.64 + 2.91, "cpu_mult": e19}}
    if os.environ.get("FRONTIER_ARCHS"):   # architectures from a JSON file: name -> overrides of `base` (+ full judge speed)
        spec = json.loads(Path(os.environ["FRONTIER_ARCHS"]).read_text())
        archs = {}
        for n, a in spec.items():
            a = {**base, "thr": full, "host_ms": HOST_E16, **a}
            if a.get("thr") == "full":
                a["thr"] = full
            archs[n] = a
    keys = {(a["thr"], a["host_ms"], a.get("latency_ms", 0.0)) for a in archs.values() if not a.get("queue_tables")}
    keys |= {(2143.0, a["host_ms"], a.get("latency_ms", 0.0)) for a in archs.values() if not a.get("queue_tables")}
    tables = {k: queue_table(k[0], host_ms=k[1], latency_ms=k[2]) for k in sorted(keys)}
    scen = {"nominal": {}, "cache 30%": {"cache": 0.30}, "SMT 1.15": {"smt": 1.15}, "90% usable RAM": {"ram_use": 0.90},
            "judge at 2,143 (no E16 transfer)": {"thr": 2143.0},
            "combined (cache 30%, SMT 1.15, 90% RAM, 2,143)": {"cache": 0.30, "smt": 1.15, "ram_use": 0.90, "thr": 2143.0}}
    out = {"inputs": {"e16_gpu_speedup": s_gpu, "e17_cpu": e17, "e15_cpu": e15}, "queue_tables": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in tables.items()}, "archs": {}}
    for an, a in archs.items():
        rec = {}
        for view in ("A", "B"):
            for sn, sc in scen.items():
                a2 = dict(a)
                if "thr" in sc and sc["thr"] != a["thr"] and not a.get("queue_tables"):
                    k = (sc["thr"], a["host_ms"], a.get("latency_ms", 0.0))
                    if k not in tables:
                        tables[k] = queue_table(k[0], host_ms=k[1], latency_ms=k[2])
                m, mono, rows = max_qps(a2, view, sc, tables)
                at50 = bill(a2, view, 50, sc, tables)
                at100 = bill(a2, view, 100, sc, tables)
                rec[f"{view} | {sn}"] = {"max_qps": m, "monotone": mono, "at50": at50, "at100": at100}
        for sn in scen:   # one physical fleet satisfying both views (directive 23c section 3)
            for at in ("at50", "at100"):
                xa, xb = rec[f"A | {sn}"][at], rec[f"B | {sn}"][at]
                if xa and xb:
                    S, G = max(xa["servers"], xb["servers"]), max(xa["gpus"], xb["gpus"])
                    tot = max(xa["total"] + (S - xa["servers"]) * SERVER + (G - xa["gpus"]) * GPU,
                              xb["total"] + (S - xb["servers"]) * SERVER + (G - xb["gpus"]) * GPU)
                    rec.setdefault(f"both | {sn}", {})[at] = {"total": round(tot), "servers": S, "gpus": G}
            rec.setdefault(f"both | {sn}", {})["max_qps"] = min(rec[f"A | {sn}"]["max_qps"], rec[f"B | {sn}"]["max_qps"])
        rec["conservative_max_qps_A"] = min(v["max_qps"] for k, v in rec.items() if k.startswith("A |"))
        rec["conservative_max_qps_B"] = min(v["max_qps"] for k, v in rec.items() if k.startswith("B |"))
        rec["nominal_max_qps_both"] = min(rec["A | nominal"]["max_qps"], rec["B | nominal"]["max_qps"])
        out["archs"][an] = rec
    od = ROOT / os.environ.get("FRONTIER_OUT", "runs/phase19-e19" if e19 is not None else "runs/phase16-e16")
    od.mkdir(parents=True, exist_ok=True)
    (od / "frontier.json").write_text(json.dumps(out, indent=1))
    for an, rec in out["archs"].items():
        print(f"\n### {an}")
        print("| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |")
        print("|---|---|---|---|---:|")
        for k, v in rec.items():
            if " | " not in k:
                continue
            view, sn = k.split(" | ")
            f = lambda b: f"${b['total']:,} ({b['servers']} + {b['gpus']})" if b else "n/a"
            m = v["max_qps"] if v["max_qps"] > 0 else f"< {GRID[0]}"
            print(f"| {view} | {sn} | {f(v.get('at50'))} | {f(v.get('at100'))} | {m} |")
        print(f"conservative max q/s: A {rec['conservative_max_qps_A']}, B {rec['conservative_max_qps_B']}; nominal (both views) {rec['nominal_max_qps_both']}")


if __name__ == "__main__":
    main()
