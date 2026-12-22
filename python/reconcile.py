"""Cost reconciliation (overnight directive): every architecture row priced in view A (the frozen rules as registered)
and view B (current evidence: V7 fresh-query times with fleet, RAM per page, query time and disk bandwidth solved
together, python/v7_cost.py), at 50 and 100 average q/s, with the highest q/s under $30k and the binding resource.
  python -B python/reconcile.py  -> runs/phase13-e13/reconcile.json + table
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
import v7_cost  # noqa: E402

S5 = json.loads((ROOT / "runs/phase10-e10/stage5/cost.json").read_text())
econ = json.loads((ROOT / "runs/phase13-e13/econ.json").read_text())
RAM_FLOOR = math.ceil(26.50 * 2 * 100e9 / 128e9); RAM_FLOOR += RAM_FLOOR % 2
FIXED_ROUTER, HUFF_ROUTER, E13G_ROUTER = 2.00, 2.41, 2.41 + 2.64 + 2.91
gex = {int(L): r["gex45_pairs_s"] for L, r in econ.items()}


def a_base(q, ns):
    p = replace(cm.Inputs(), qps=q, ns_per_doc=ns)
    lines, _, _ = cm.bill(p)
    return {"total": round(cm.total(p)), "servers": lines[0][2], "hw": lines[0][1], "judge_gpus": 0,
            "limit": "storage" if "storage" in lines[0][0] else "compute"}


def a_w(q, extra, thr, router):
    saved = dict(cm.INDEX_HW); cm.INDEX_HW.clear(); cm.INDEX_HW["AX102"] = saved["AX102"]
    try:
        r = e10_cost.quote(q, 0.911, extra=extra, throughput=thr, router_ms=router, ns=0.322)
        store = e10_cost.quote(q, 0.911, extra=extra, throughput=thr, router_ms=router, ns=1e-12)["servers"]
    finally:
        cm.INDEX_HW.clear(); cm.INDEX_HW.update(saved)
    tot, S, lim = r["total"], r["servers"], "storage" if r["servers"] == store else "compute"
    if S < RAM_FLOOR:
        tot += (RAM_FLOOR - S) * cm.PRICE["AX102"] * 1.2; S, lim = RAM_FLOOR, "RAM (lowest measured)"
    return {"total": round(tot), "servers": S, "hw": "AX102", "judge_gpus": r["judge_gpus"], "limit": lim}


def max_q(f):
    if f(5.0)["total"] >= 30000:
        return 0.0
    lo, hi = 5.0, 200.0
    for _ in range(22):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid)["total"] < 30000 else (lo, mid)
    return round(lo, 1)


def add_b(name, cfg, extra, thr, router):
    v7_cost.DESIGNS[name] = (cfg, extra, thr, None, router, 0.0)
    return name


BASE_B, FINAL_B = list(v7_cost.DESIGNS)[0], list(v7_cost.DESIGNS)[1]
rows = [
    ("Historical BM25 base (ns 0.322, before Stage 5)", "superseded", lambda q: a_base(q, 0.322), BASE_B),
    ("BM25 base, Stage 5 rule (ns 0.4888)", "reference for routing", lambda q: a_base(q, cm.Inputs().ns_per_doc), BASE_B),
    ("FINAL (BM25 + 1-bit sketch)", "incumbent", None, FINAL_B),
    ("W96, fixed width (194 B)", "rejected (Test 1)", lambda q: a_w(q, 194, 4000, FIXED_ROUTER), add_b("W96 fixed", "W", 194, 4000, FIXED_ROUTER)),
    ("W192, fixed width (386 B)", "rejected on documents", lambda q: a_w(q, 386, gex[192], FIXED_ROUTER), add_b("W192 fixed", "W", 386, gex[192], FIXED_ROUTER)),
]
for L in (192, 208, 216, 224, 240, 256, 480):
    b = econ[str(L)]["bytes"]
    status = "control (the gate's reference)" if L == 480 else ("rejected on documents" if L == 192 else "fails DL20 gate")
    rows.append((f"W{L}, Huffman ({b:.2f} B)", status, (lambda q, b=b, L=L: a_w(q, b, gex[L], HUFF_ROUTER)),
                 add_b(f"W{L} Huffman", "W", b, gex[L], HUFF_ROUTER)))
rows += [
    ("E13b lead+evidence, 480 stored (453.17 B)", "passes (DL20 +0.017 vs W480)", lambda q: a_w(q, 453.17, gex[192], E13G_ROUTER),
     add_b("E13b 480", "W", 453.17, gex[192], E13G_ROUTER)),
    ("E13g lead+evidence, 240 stored, 255-context code (257.94 B)", "passes (DL20 margin +0.0019)",
     lambda q: a_w(q, 257.94, gex[192], E13G_ROUTER), add_b("E13g", "W", 257.94, gex[192], E13G_ROUTER)),
]

out = []
for name, status, fa, nb in rows:
    r = {"design": name, "quality": status}
    if fa is None:  # FINAL: its registered pricing is Stage 5's RAM-consistent table
        r["A50"] = {"total": round(S5["ram_consistent"]["FINAL@50"][0]), "servers": S5["ram_consistent"]["FINAL@50"][2], "judge_gpus": 0, "limit": "RAM-consistent (Stage 5)"}
        r["A100"] = {"total": round(S5["ram_consistent"]["FINAL@100"][0]), "servers": S5["ram_consistent"]["FINAL@100"][2], "judge_gpus": 0, "limit": ""}
        r["A_max_q"] = None
    else:
        r["A50"], r["A100"], r["A_max_q"] = fa(50), fa(100), max_q(fa)
    fb = lambda q, nb=nb: v7_cost.price(nb, q)
    r["B50"], r["B100"], r["B_max_q"] = fb(50), fb(100), max_q(fb)
    v7_cost.DISK_GBS = 12.0
    r["B50_disk12"] = v7_cost.price(nb, 50)
    v7_cost.DISK_GBS = 6.0
    out.append(r)
    print(name, r["A50"]["total"], r["B50"]["total"], flush=True)
(ROOT / "runs/phase13-e13/reconcile.json").write_text(json.dumps(out, indent=1, default=float))

money = lambda v: f"${v['total']:,}"
fleet = lambda v: f"{v['servers']} + {v['judge_gpus']}"
print("\n| Design | Quality | A: 50 q/s | A: 100 q/s | A: max q/s < $30k | A: binding | B: 50 q/s | fleet (servers + GPUs) | B: 100 q/s | B: max q/s < $30k | B: binding | B at 12 GB/s disk |")
print("|---|---|---:|---:|---:|---|---:|---|---:|---:|---|---:|")
for r in out:
    amq = "—" if r["A_max_q"] is None else ("none" if r["A_max_q"] == 0 else f"{r['A_max_q']}")
    bmq = "none" if r["B_max_q"] == 0 else f"{r['B_max_q']}"
    print(f"| {r['design']} | {r['quality']} | {money(r['A50'])} | {money(r['A100'])} | {amq} | {r['A50']['limit']} | {money(r['B50'])} | {fleet(r['B50'])} | "
          f"{money(r['B100'])} | {bmq} | {r['B50']['limit']} | {money(r['B50_disk12'])} |")
