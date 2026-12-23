"""E16 report (E16.md, section 6): queue inputs from the WEB measurements, the queue grid, and prices.

  e16_report.py spec   -> runs/phase16-e16/queue-spec.json   (service distributions at laptop and projected GEX45 speeds)
  e16_report.py price  -> runs/phase16-e16/price.json + tables (after e16_queue.py wrote runs/phase16-e16/queue.json)

Inputs: runs/phase16-e16/web-bench.json (base, opt; per-request service, rep 0 kept), web-profile.json (CUDA-event
breakdown of base and opt), mb-bench.json (architecture 2: 40-candidate microbatches of the same WEB requests, opt).
GEX45 projection: the GPU part of a request (copy in + model + copy out) of base is 160 / 2,143 s (74.7 ms), the
historical projection; opt's GPU part is that / f, f = 1 (no transfer), 1 + (s - 1) / 2 (half) or s (full), where
s = base's GPU part / opt's GPU part, measured on WEB. Host assembly (CPU, not scaled) stays as measured on the laptop.
The shape of each distribution is the laptop's, scaled to the projected mean.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
R = ROOT / "runs/phase16-e16"
GEX_BASE, DEC_SEL, DISPATCH = 2143.0, 2.64 + 2.91, 1.0


def gpu_part(p):
    return p["h2d"]["mean"] + p["model"]["mean"] + p["d2h"]["mean"]


def spec():
    bench = json.loads((R / "web-bench.json").read_text())
    prof = json.loads((R / "web-profile.json").read_text())
    mb = json.loads((R / "mb-bench.json").read_text())
    cfgs = list(bench["summary"])
    base, opt = cfgs[0], cfgs[1]
    gb, go = gpu_part(prof[base]), gpu_part(prof[opt])
    s = gb / go
    svc = np.array(bench["service_ms"][opt])
    asm_o = prof[opt]["assembly"]["mean"] + prof[opt]["sort"]["mean"]
    shape = (svc - asm_o) / (svc - asm_o).mean()                       # GPU-part shape, mean 1
    mbs = np.array(mb["service_ms"][list(mb["summary"])[0]])
    mb_shape = mbs / mbs.mean()
    mb_frac = mbs.mean() / svc.mean()                                   # a microbatch's share of a request's service
    out = {"avg_qps": 50, "decode_select_ms": DEC_SEL, "dispatch_ms": DISPATCH, "speedup_gpu_part": s,
           "laptop": {"base_gpu_ms": gb, "opt_gpu_ms": go, "opt_assembly_sort_ms": asm_o, "opt_service_mean_ms": float(svc.mean())},
           "dists": {}, "full_grid": ["GEX45, full transfer"]}
    # historical model (E13g robustness): deterministic 74.7 ms + 1.71 ms assembly in series
    hist = 160 / GEX_BASE * 1e3
    out["dists"]["historical (2,143, 1.71 ms assembly)"] = {"request_ms": [hist + 1.71], "host_series_ms": 0.0}
    out["dists"]["laptop, opt measured"] = {"request_ms": svc.tolist(), "microbatch_ms": mbs.tolist(), "microbatches": 4}
    for lab, f in (("none", 1.0), ("half", 1 + (s - 1) / 2), ("full", s)):
        m = hist / f
        d = {"request_ms": (shape * m + asm_o).tolist(), "gex_pairs_s": GEX_BASE * f,
             "microbatch_ms": (mb_shape * (m + asm_o) * mb_frac).tolist(), "microbatches": 4}
        out["dists"][f"GEX45, {lab} transfer"] = d
    for d in out["dists"].values():
        d.setdefault("host_series_ms", 0.0)
    out["host_series_ms"] = 0.0
    (R / "queue-spec.json").write_text(json.dumps(out))
    print(json.dumps({k: v for k, v in out.items() if k != "dists"}, indent=1))
    print({k: (round(float(np.mean(v["request_ms"])), 2), v.get("gex_pairs_s")) for k, v in out["dists"].items()})


def price():
    import e10_cost
    import v7_cost
    import cost_model as cm
    q = json.loads((R / "queue.json").read_text())
    sp = json.loads((R / "queue-spec.json").read_text())
    gpu = cm.PRICE["GEX45"] * 1.2
    rows = []
    for m in q["min_robust"]:
        d = sp["dists"].get(m["dist"], {})
        thr = d.get("gex_pairs_s")
        if not thr:
            continue
        for view in ("A", "B"):
            if view == "A":
                r = e10_cost.quote(50, 0.911, extra=257.94, throughput=thr, router_ms=2.41 + 2.64 + 2.91, ns=0.322, cache=m["cache"])
            else:
                r = v7_cost.price("E13g: W + lead/evidence in 240 tokens, 255-context code (257.94 B)", 50, cache=m["cache"], judge_thr=thr)
            billed = r["judge_gpus"]
            need = m["min_billed_gpus"]
            extra = max(0, (need or 99) - billed)
            rows.append({**m, "view": view, "gex_pairs_s": thr, "rule_gpus": billed, "total_rule": r["total"],
                         "total_robust_judge": round(r["total"] + extra * gpu) if need else None, "servers": r["servers"]})
    (R / "price.json").write_text(json.dumps(rows, indent=1))
    print("| Projection | Arch | Host reading | Cache | View | GEX45 pairs/s | GPUs by rule | Smallest robust | Servers | Bill (robust judge) |")
    print("|---|---:|---|---:|---|---:|---:|---:|---:|---:|")
    for r in rows:
        print(f"| {r['dist']} | {r['arch']} | {r['host']} | {r['cache']:.0%} | {r['view']} | {r['gex_pairs_s']:,.0f} | {r['rule_gpus']} | "
              f"{r['min_billed_gpus']} | {r['servers']} | {('$' + format(r['total_robust_judge'], ',')) if r['total_robust_judge'] else 'n/a'} |")


if __name__ == "__main__":
    {"spec": spec, "price": price}[sys.argv[1]]()
