"""Current-evidence pricing (view B) from V7's fresh-query timings, with fleet size, RAM per page, query time and disk
bandwidth solved together; the frozen view (A) is reported beside it by the other scripts and is not changed here.

For each design and even AX102 count S: RAM per page = S x 128 GB / (2 x 100B); model ms per 105M-page shard
interpolated between V7's 29.44 and 43.52 B/page caps (held at the 43.52 value above it, conservative; below 29.44
only W has a measurement, V6's 26.50); disk read per shard-query interpolated the same way. S must cover compute
(the cost model), storage, the lowest measured RAM per page, and disk bandwidth: fleet read = 953 shards x read per
shard-query x misses/s, per server <= 6.0 GB/s at the 2x peak (2 x Micron 7450 at ~3.1 GB/s each, a third-party
mixed-workload measurement; vendor 6.8 GB/s each sequential).
  python -B python/v7_cost.py V7_SUMMARY_JSON  -> runs/phase13-e13/v7-cost.json + table
"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402

V7 = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else ROOT / "runs/phase10-e10/v7/v7-summary.json").read_text())
DOCS, SHARDS = 104_938_071, math.ceil(100e9 / 104_938_071)
DISK_GBS = 6.0
P_LO, P_HI = 29.44, 43.52
PRICE = cm.PRICE["AX102"] * 1.2


def interp(c, key, bpp):
    lo, hi = V7[f"{c}-bpp2944"][key], V7[f"{c}-bpp4352"][key]
    if bpp >= P_HI:
        return hi
    if bpp >= P_LO:
        return lo + (hi - lo) * (bpp - P_LO) / (P_HI - P_LO)
    return None


DESIGNS = {
    # name: (timing config, extra bytes/page, judge pairs/s or None, page-encoder GPU rate override, coordinator ms per miss, ms added per shard-query)
    # coordinator ms for lead/evidence: W's 2.41 + Rust decode 2.64 + Rust selection 2.91 per miss (slowest of 5 runs, runs/phase13-e13/rust)
    "Base (BM25, 20/64)": ("base", 0.0, None, None, 0.0, 0.0),
    "FINAL (BM25 + 1-bit sketch, 4/64)": ("FINAL", 48.0, None, 1 / (1 / 1500 + 1 / 1902), 0.0, 0.0),
    "W192, Huffman (237.70 B), not quality-valid on documents": ("W", 237.70, 2143, None, 2.41, 0.0),
    "E13g: W + lead/evidence in 240 tokens, 255-context code (257.94 B)": ("W", 257.94, 2143, None, 2.41 + 2.64 + 2.91, 0.0),
    "W + lead/evidence in 480 tokens, Huffman (453.17 B)": ("W", 453.17, 2143, None, 2.41 + 2.64 + 2.91, 0.0),
    "W480 plain, Huffman (453.17 B)": ("W", 453.17, 919, None, 2.41, 0.0),
}


# V6 (run 51090342315): exact memory groups over 104,938,071 pages and W's model ms + routing / disk reads per query there
V6_BPP = (29.4374, 27.9685, 26.4996)
V6_MODEL = (12.47, 12.71, 12.78)
V6_READS = (12.00, 12.88, 13.31)
RAM_FLOOR_EXACT = 26.4996          # the lowest measured memory group (V6), exact bytes / pages; V8 may lower it


def v6_ratio(vals, bpp):
    """W's value at `bpp` relative to its value at the top V6 cap, linear between V6's points (None below them)."""
    if bpp >= V6_BPP[0]:
        return 1.0
    for (b1, v1), (b2, v2) in zip(zip(V6_BPP, vals), zip(V6_BPP[1:], vals[1:])):
        if b2 <= bpp <= b1:
            return (v1 + (v2 - v1) * (b1 - bpp) / (b1 - b2)) / vals[0]
    return None


def price(name, q, cache=0.40, smt=1.31, judge_thr=None, coord_mult=1.0, cpu_mult=1.0, ram_floor_bpp=26.50,
          ram_use=None, read_mult=1.0, measured_read_mb=None, floor_bpp=None, floor_model=None, floor_reads=None,
          profile=None, offload_tb=0.0, disk_gbs=None, add_ms=None):
    """ram_use=None: the historical calculation (time and reads at the physical RAM per page; the floor divided by
    usable RAM). ram_use=f: directive 23c's correction: time and reads at the effective RAM per page (physical x f),
    W below V7's lowest cap scaled by V6's measured ratios, the floor at the lowest measured cap (`floor_bpp`, default
    V6's exact 26.4996; a lower measured floor may pass its ratios as floor_model / floor_reads). read_mult scales W's
    fixed-4 reads for another routing workload; measured_read_mb replaces them (MB per shard-query)."""
    c, extra, judge, gpu, coord, add = DESIGNS[name]
    if add_ms is not None:          # E26: ms per shard-query outside V7's model time (routing net of V7's 0.126 ms)
        add = add_ms
    disk_limit = DISK_GBS if disk_gbs is None else disk_gbs   # E26: one explicit disk parameter for both views
    judge = judge_thr if (judge and judge_thr) else judge
    coord *= coord_mult
    saved = dict(cm.INDEX_HW); cm.INDEX_HW.clear(); cm.INDEX_HW["AX102"] = saved["AX102"]
    best, prev = None, []
    try:
        for S in range(2, 800, 2):
            phys = S * 128e9 / (2 * 100e9)
            fails = []
            if ram_use is None:
                bpp = phys
                t = interp(c, "model", bpp)
                if t is None and c == "W" and bpp >= ram_floor_bpp:
                    t = V7["W-bpp2944"]["model"]  # V6 measured W flat down to 26.50 B/page
                rd = interp(c, "read_mb", max(bpp, P_LO))
            else:
                bpp = phys * ram_use
                fl = floor_bpp or RAM_FLOOR_EXACT
                t = interp(c, "model", bpp + (P_LO - V6_BPP[0]) if bpp >= V6_BPP[0] else bpp)
                rd = interp(c, "read_mb", max(bpp, P_LO))
                if t is None and c == "W" and bpp >= fl:
                    mr = v6_ratio(V6_MODEL, bpp) if bpp >= V6_BPP[-1] else floor_model
                    rr = v6_ratio(V6_READS, bpp) if bpp >= V6_BPP[-1] else floor_reads
                    if mr is not None and rr is not None:
                        t = V7["W-bpp2944"]["model"] * mr
                        rd = V7["W-bpp2944"]["read_mb"] * rr
            if t is None:
                fails.append("RAM (no measurement at less RAM per page)")
                t = V7[f"{c}-bpp2944"]["model"]  # placeholder for the other checks; this size is refused anyway
            rd = measured_read_mb if measured_read_mb is not None else rd * read_mult
            disk_peak = SHARDS * rd * 1e6 * 2 * q * (1 - cache) / S / 1e9
            if disk_peak > disk_limit:
                fails.append("disk bandwidth")
            ns = (t * cpu_mult + add) * 1e6 / (0.526 * DOCS)  # V7's model ms already includes routing (0.126 ms)
            if judge is None:
                p = replace(cm.Inputs(), qps=q, ns_per_doc=ns, index_bytes=cm.Inputs().index_bytes + extra, offload_tb=offload_tb,
                            gpu_docs_s=gpu or cm.Inputs().gpu_docs_s, cache_hit=cache, smt_gain=smt)
                if profile is not None:
                    p = profile.apply(p)
                lines, _, _ = cm.bill(p)
                need, tot, gpus = lines[0][2], cm.total(p), 0
                store = cm.bill(replace(p, ns_per_doc=1e-12))[0][0][2]
            else:
                r = e10_cost.quote(q, 1.0, extra=extra, throughput=judge, router_ms=coord, ns=ns, cache=cache, smt=smt, profile=profile, offload_tb=offload_tb)
                need, tot, gpus = r["servers"], r["total"], r["judge_gpus"]
                store = e10_cost.quote(q, 1.0, extra=extra, throughput=judge, router_ms=coord, ns=1e-12, cache=cache, smt=smt, profile=profile, offload_tb=offload_tb)["servers"]
            if S < store:
                fails.append("storage")
            if S < need and need > store:
                fails.append("compute")
            if not fails:
                tot += (S - need) * PRICE
                limit = prev if prev else ["compute" if need > store else "storage"]
                best = dict(total=round(tot), total_exact=tot, servers=S, ram_bpp=bpp, phys_bpp=phys, model_ms=t, read_mb=rd, disk_peak_gbs=disk_peak, judge_gpus=gpus,
                            limit=", ".join(limit))
                break
            prev = fails
    finally:
        cm.INDEX_HW.clear(); cm.INDEX_HW.update(saved)
    return best


def max_qps(name):
    lo, hi = 5.0, 200.0
    for _ in range(30):
        mid = (lo + hi) / 2
        b = price(name, mid)
        lo, hi = (mid, hi) if b and b["total"] < 30000 else (lo, mid)
    return lo


if __name__ == "__main__":
    out = {}
    print("| Design | 50 q/s | servers, GPUs | RAM/page | ms/shard | disk at 2x peak (GB/s/server) | 100 q/s | max q/s < $30k |")
    print("|---|---:|---|---:|---:|---:|---:|---:|")
    for name in DESIGNS:
        a, b = price(name, 50), price(name, 100)
        m = max_qps(name)
        out[name] = {"q50": a, "q100": b, "max_qps_under_30k": m}
        print(f"| {name} | ${a['total']:,} | {a['servers']}, {a['judge_gpus']} | {a['ram_bpp']:.1f} B | {a['model_ms']:.2f} | {a['disk_peak_gbs']:.2f} | ${b['total']:,} | {m:.1f} |")
    (ROOT / "runs/phase13-e13/v7-cost.json").write_text(json.dumps(out, indent=1))
