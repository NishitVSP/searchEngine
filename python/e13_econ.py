"""E13 economics, fixed before any E13 quality result: for each plain prefix length, its measured compressed bytes/page
(E12a method), judge throughput (python/judge_bench.py, median of 5 interleaved repetitions; GEX45 = 4,000 x laptop /
2,987) and the monthly bill under the frozen reading (A: 0.911 x 0.526 x 0.322 ns) and the current measured reading
(C: W at 29.44 B/page with fresh queries, V6: 12.47 ms incl. routing). RAM floor: 26.50 B/page (lowest measured, V6).
  python -B python/e13_econ.py  -> runs/phase13-e13/econ.json and a markdown table"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402

DOCS = 104_938_071
W_MS_V6 = 12.47                     # model ms incl. routing at 29.44 B/page, fresh queries (V6)
RAM_FLOOR_BPP = 26.50               # lowest RAM per page with W measured (V6)
ROUTER_MS = 2.00 + 0.41             # gather + merge (Stage 5) + Huffman decode of 160 prefixes (E12b)
bench = json.loads((ROOT / "runs/phase13-e13/judge-bench.json").read_text())["summary"]
sizes = {192: 237.70}
for L in (208, 216, 224, 240, 256, 320, 480):
    f = ROOT / f"runs/phase12-e12a/lengths/summary-{L}.json"
    if f.exists():
        sizes[L] = json.loads(f.read_text())["B"]["bytes_per_page"]


def bill(L, interp, thr, q=50, ram_floor=RAM_FLOOR_BPP):
    ratio, ns = (0.911, 0.322) if interp == "A" else (1.0, W_MS_V6 * 1e6 / (0.526 * DOCS))
    saved = dict(cm.INDEX_HW)
    cm.INDEX_HW.clear(); cm.INDEX_HW["AX102"] = saved["AX102"]   # AX162 fleets fall outside the measured RAM range
    try:
        r = e10_cost.quote(q, ratio, extra=sizes[L], throughput=thr, router_ms=ROUTER_MS, ns=ns)
    finally:
        cm.INDEX_HW.clear(); cm.INDEX_HW.update(saved)
    need = math.ceil(ram_floor * 2 * 100e9 / 128e9); need += need % 2
    tot, S = r["total"], r["servers"]
    if S < need:
        tot += (need - S) * cm.PRICE["AX102"] * 1.2; S = need
    return round(tot), S, r["judge_gpus"]


rows = {}
for L in sorted(sizes):
    lap = bench.get(str(L), {}).get("median")
    if lap is None:
        continue
    gex = 4000 * lap / 2987
    rows[L] = {"bytes": sizes[L], "laptop_pairs_s": lap, "gex45_pairs_s": gex,
               "A50": bill(L, "A", gex), "C50": bill(L, "C", gex), "C100": bill(L, "C", gex, 100), "A100": bill(L, "A", gex, 100),
               "C50_laptop_speed": bill(L, "C", lap)}
    rows[L]["eligible"] = rows[L]["A50"][0] < 30000 and rows[L]["C50"][0] < 30000
(ROOT / "runs/phase13-e13/econ.json").write_text(json.dumps(rows, indent=1))
print("| Prefix | Huffman B/page | Laptop pairs/s | GEX45 projected | 50 q/s, A | 50 q/s, C | servers, GPUs (C) | 50 q/s at laptop speed (C) | 100 q/s (C) | Economically eligible |")
print("|---:|---:|---:|---:|---:|---:|---|---:|---:|---|")
for L, r in rows.items():
    print(f"| {L} | {r['bytes']:.2f} | {r['laptop_pairs_s']:,.0f} | {r['gex45_pairs_s']:,.0f} | ${r['A50'][0]:,} | ${r['C50'][0]:,} | {r['C50'][1]}, {r['C50'][2]} | "
          f"${r['C50_laptop_speed'][0]:,} | ${r['C100'][0]:,} | {'yes' if r['eligible'] else 'no'} |")
el = [L for L, r in rows.items() if r["eligible"]]
print(f"\nLongest economically eligible plain prefix: {max(el) if el else 'none'}")
