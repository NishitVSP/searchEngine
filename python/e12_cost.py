"""Compressed W192 (E12) at 100B pages: nominal price, 6 vs 7 judge GPUs, and one-at-a-time sensitivities
(third review, sections 11-12). Uses e10_cost.py / cost_model.py; nothing here is measured.

usage: e12_cost.py STAGE5_SUMMARY_JSON E12A_SUMMARY_JSON [W_MS_AT_46]
  W_MS_AT_46  W's model ms per 105M-page shard at 29.44 B/page (V5); default: Stage 5's 5% value
"""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402

s = json.loads(Path(sys.argv[1]).read_text())
e = json.loads(Path(sys.argv[2]).read_text())
docs = s["docs"]
X = e["B"]["bytes_per_page"]
route = s["route_model_ms"]["r5"]
w_ms = float(sys.argv[3]) if len(sys.argv) > 3 else s["model_ms"]["W-r5"]
GPU, AX = cm.PRICE["GEX45"] * 1.2, cm.PRICE["AX102"] * 1.2   # with the 20% contingency
RAM_GB, PAGES = 128, 100e9
REF = 0.526 * 0.322  # the frozen calibration reference (Stage 5 W rule)


def price(q=50, interp="A", thr=2254, gpus=None, ram_frac=1.0, ram_floor_bpp=29.44, **kw):
    if interp == "A":
        ratio, ns = 0.911, 0.322
    else:  # C: measured
        ratio, ns = 1.0, (w_ms + route) * 1e6 / (0.526 * docs)
    r = e10_cost.quote(q, ratio, extra=X, throughput=thr, router_ms=kw.pop("router_ms", s["router_ms_per_miss"]), ns=ns, **kw)
    tot, S, g = r["total"], r["servers"], r["judge_gpus"]
    if r["index_hw"] == "AX102":
        need = math.ceil(ram_floor_bpp * 2 * PAGES / (ram_frac * RAM_GB * 1e9))
        need += need % 2
        if need > S:
            tot += (need - S) * AX
            S = need
    if gpus is not None:
        tot += (gpus - g) * GPU
        g = gpus
    return round(tot), S, r["index_hw"], g


rows = []
def add(label, **kw):
    a, c = price(interp="A", **kw), price(interp="C", **kw)
    rows.append((label, a, c))

add("Nominal: 6 judge GPUs at 2,254 pairs/s (cost model's count)")
add("7 judge GPUs (conservative)", gpus=7)
add("8 judge GPUs", gpus=8)
add("Judge at 1,683 pairs/s (laptop measured)", thr=1683)
add("95% of RAM usable (OS and services)", ram_frac=0.95)
add("90% of RAM usable", ram_frac=0.90)
add("SMT gain 1.15 (not 1.31)", smt=1.15)
add("Result cache 30% (not 40%)", cache=0.30)
add("Coordinator 10x (20 ms per miss)", router_ms=20.0)
add("Cold prefix gather: + 160 reads x 0.272 ms per miss", router_ms=s["router_ms_per_miss"] + 160 * 0.272)
add("Index builders at half speed (6,000 pages/s)", builder=6000)
add("100 q/s, nominal", q=100)

print(f"Compressed W192: {X:.1f} B/page; W at {w_ms:.2f} model ms + {route:.3f} routing per shard (C); A = 0.911 x frozen reference.\n")
print("| Scenario | A: $/month | A: servers, GPUs | C: $/month | C: servers, GPUs | under $30k? (A / C) |")
print("|---|---:|---|---:|---|---|")
for label, a, c in rows:
    ok = lambda v: "yes" if v[0] < 30000 else "**no**"
    print(f"| {label} | {a[0]:,} | {a[1]} {a[2]}, {a[3]} | {c[0]:,} | {c[1]} {c[2]}, {c[3]} | {ok(a)} / {ok(c)} |")
