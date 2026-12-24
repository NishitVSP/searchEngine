"""AUDIT-24F §3-§4 (docs/astra-directive-2026-12-24f-followup.md §2): the frontier on one queue definition at every
judge depth, with explicit retained, certified, gathered and judged rows.

Changes from frontier_24e.py (whose path stays as historical, reproduced byte for byte):
  queue     E26 per-parent tables at judge depths 128, 160, 224 and 320 from one service file (no E20 path at 160, no
            depth multiplier on arrivals); a transfer missing from the evidence fails closed; at the decision rates
            (nominal full transfer 60/90/120, combined no transfer 70/105/140 peak misses/s) the billed count is the
            direct all-seed test (python/audit24f.py decide), elsewhere the table
  repairs   the proven count bound ceil(certified K / 4) of 953 shards at K-specific B0 time and bytes (measured 160 and
            320; 128 and 224 linear, labelled), not judge depth; the old common-unit term is shown beside it
  rows      gather (decode + selection on the coordinator) and judge (GPU) are separate fields
Arms that need an unmeasured input (the 24F selector's cost) are listed with their fields and not priced.
  python frontier_24f.py SWEEP_SUMMARY.json OUT_DIR SERVICE_TABLES.json [DECISIONS.json] [BOUNDARY.json]
"""
import importlib
import json
import math
import os
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))
import frontier_24e as F  # noqa: E402  (sets the corrected-floor environment)

THR = {"full": "2552.6", "half": "2347.8", "none": "2143.0"}
SHARDS = 953

# arm: (routing policy key in the K sweep, CPU charged at K, retained K, certified K, gather, judge, note)
ARMS = {
    "Q/160": ("E21-Q", 160, 160, 160, 160, 160, ""),
    "Q+1/160": ("E21-Q1", 160, 160, 160, 160, 160, ""),
    "Q+2/160": ("E21-Q2", 160, 160, 160, 160, 160, ""),
    "Q+3/160": ("E21-Q3", 160, 160, 160, 160, 160, ""),
    "Q/224 (K320)": ("E21-Q", 320, 320, 320, 224, 224, ""),
    "Q+3/224 (K320)": ("E21-Q3", 320, 320, 320, 224, 224, ""),
    "Q/320": ("E21-Q", 320, 320, 320, 320, 320, ""),
    "Q+1/320": ("E21-Q1", 320, 320, 320, 320, 320, ""),
    "Q+3/320": ("E21-Q3", 320, 320, 320, 320, 320, ""),
    "Q/prefix128": ("E21-Q", 160, 128, 128, 128, 128, "K128 shallow CPU unmeasured: K160 charged (K320/K160 0.99-1.02)"),
    "Q+1/prefix128": ("E21-Q1", 160, 128, 128, 128, 128, "K128 shallow CPU unmeasured: K160 charged (K320/K160 0.99-1.02)"),
    "Q+3/prefix128": ("E21-Q3", 160, 128, 128, 128, 128, "K128 shallow CPU unmeasured: K160 charged (K320/K160 0.99-1.02)"),
}
UNPRICED = {   # follow-up §2B rows that need the 24F selector's whole input cost
    "24F packet reuse (Q+1)": (160, 160, 320, 128, "selector input cost unmeasured (original 24F directive missing)"),
    "24F exact-reserve comparison (Q+1)": (320, 320, 320, 128, "selector input cost unmeasured (original 24F directive missing)"),
    "24E H160 within one route": (160, 160, 160, 160, "H not measured on the 105M shard's K sweep"),
}


def repair_bound(certified_k, m=4):
    return math.ceil(certified_k / m)


def b0_at(summary):
    """Exact B0 time and read MB per shard-query by K: measured at 160 (median of repetitions) and 320; others linear."""
    S = json.loads(Path(summary).read_text())["configs"]
    by = {}
    for k, c in S.items():
        base = k.split("#")[0].split("~")[0]
        if base.startswith("fixed4-b0"):
            K = int(base.split("%")[1]) if "%" in base else 160
            by.setdefault(K, []).append((c["cpu_ms_per_query"], c.get("cgroup_read_MB_per_query") or c["read_MB_per_query"]))
    m = {K: (st.median(x for x, _ in v), st.median(y for _, y in v)) for K, v in by.items()}
    (t1, r1), (t2, r2) = m[160], m[320]
    def at(K):
        if K in m:
            return m[K][0], m[K][1], "measured"
        f = (K - 160) / 160
        return t1 + f * (t2 - t1), r1 + f * (r2 - r1), "linear between 160 and 320"
    return at


def load_tables(path):
    """{judge depth: {thr: {billed: rate}}}, the better of FIFO and serial per billed count, keyed as the service file."""
    T = json.loads(Path(path).read_text())
    out = {}
    for d, P in T["depths"].items():
        best = {}
        for key, kr in P["keys"].items():
            best[THR[key.split(", ")[1].split()[0]]] = {b: max(kr["fifo"].get(b, 0), kr["serial"].get(b, 0)) for b in kr["fifo"]}
        out[int(d)] = best
    return out, T.get("source")


def arms(meas, unit, at, tables, decisions):
    out, unpriced = {}, dict(UNPRICED)
    for name, (pol, kcpu, retained, certified, gather, judge, note) in ARMS.items():
        if (pol, kcpu) not in meas:
            unpriced[name] = (retained, certified, gather, judge, f"no K{kcpu} sweep measurement for {pol}"); continue
        if judge not in tables:
            unpriced[name] = (retained, certified, gather, judge, f"no parent table at judge depth {judge}"); continue
        cpu, rd, n = meas[(pol, kcpu)]
        bt, br, how = at(certified)
        bound = repair_bound(certified)
        rep = bound / SHARDS * bt / unit[0]                          # in B0/160 units, at K-specific B0 time
        rep_old = math.ceil(judge / 4) / SHARDS                       # 24E's common-unit term (judge depth, B0/160)
        ex = {f"{THR[t]}|{round(float(r), 6)}": c for (d, t, r), c in decisions.items() if d == judge}
        out[name] = {"store": 258.344, "index": 345.12, "thr": 2552.6, "depth": judge, "gather": gather, "strict": True,
                     "cpu_mult": (cpu + F.ROUTER_MS) / unit[0] + rep, "cpu_mult_b": cpu / unit[0] + rep, "router_ms": F.ROUTER_MS,
                     "read_mb": rd + bound / SHARDS * br, "parent_tables": tables[judge], "exact_counts": ex,
                     "fields": {"retained_K": retained, "certified_K": certified, "gather_max": gather, "judge_max": judge,
                                "repair_bound_m4": bound, "repair_b0_ms": round(bt, 3), "repair_b0_source": how,
                                "repair_term": rep, "repair_term_24e_common_unit": rep_old, "cpu_charged_at_K": kcpu,
                                "shallow_cpu_ms": cpu, "reps": n, "note": note}}
    return out, unpriced


def fixed_fleet(cf, a, view, sc, boundary, servers=46, gpus=7):
    """Highest average q/s on 46 + 7: the judge limit is the direct boundary of 7 billed GPUs at this depth and the
    scenario's transfer (last all-seed pass); the rest by bisection with the GPU count relaxed."""
    lo, hi = 0.0, 200.0
    for _ in range(30):
        mid = (lo + hi) / 2
        b = cf.bill({**a, "exact_counts": {}}, view, mid, sc, {})
        lo, hi = (mid, hi) if b and b["servers"] <= servers else (lo, mid)
    t = {v: k for k, v in THR.items()}[str(sc.get("thr", a["thr"]))]
    lp = boundary.get((a["depth"], t, gpus))
    cache = sc.get("cache", 0.40)
    judge = lp / (2 * (1 - cache)) if lp is not None else None
    if judge is None:
        return {"qps": None, "binding": f"no direct 7-GPU boundary at judge {a['depth']}, {t} transfer"}
    return {"qps": round(min(lo, judge), 2), "binding": "judge" if judge < lo else "servers (CPU/RAM/disk)",
            "servers_limit_qps": round(lo, 2), "judge_limit_qps": round(judge, 2)}


def main(summary, out, service_tables, decisions=None, boundary=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    meas, unit = F.measured(summary)
    at = b0_at(summary)
    tables, source = load_tables(service_tables)
    dec = {}
    if decisions:
        for r in json.loads(Path(decisions).read_text()):
            if r.get("count") is not None:
                dec[(r["depth"], r["transfer"], r["rate"])] = r["count"]
    bnd = {}
    if boundary:
        for r in json.loads(Path(boundary).read_text()):
            d, t, b, _ = r["cell"]
            bnd[(d, t, b)] = r["last_pass"]["rate"]
    os.environ["FRONTIER_PROFILE"] = "fixed"
    import capacity_frontier as cf
    cf = importlib.reload(cf)
    A, unpriced = arms(meas, unit, at, tables, dec)
    rows = []
    for name, a in A.items():
        for sn, sc in F.SCEN.items():
            rec = {"arm": name, "scenario": sn, "fields": a["fields"],
                   "fixed_46_7": {v: fixed_fleet(cf, a, v, sc, bnd) for v in ("A", "B")}}
            for q in F.LOADS:
                bA, bB = cf.bill(a, "A", q, sc, {}), cf.bill(a, "B", q, sc, {})
                if bA and bB:
                    S, G = max(bA["servers"], bB["servers"]), max(bA["gpus"], bB["gpus"])
                    tot = max(bA["total_exact"] + (S - bA["servers"]) * cf.SERVER + (G - bA["gpus"]) * cf.GPU,
                              bB["total_exact"] + (S - bB["servers"]) * cf.SERVER + (G - bB["gpus"]) * cf.GPU)
                    srv = {"CPU": bA.get("quote_servers", 0), "RAM": bA.get("ram_floor", 0), "disk": bA.get("disk_need", 0),
                           "placement": bA.get("placement_min") or 0}
                    rec[str(q)] = {"both": [tot, S, G], "per_million": tot / (q * 86400 * 30 / 1e6),
                                   "servers_by_limit_A": srv, "server_binding_A": max(srv, key=srv.get),
                                   "queue_source": bA.get("queue_source"), "binding_B": bB.get("binding"),
                                   "gpus_model_min": bA["gpus_billed_by_model"], "gpus_queue_min": bA["gpus_queue_need"]}
                else:
                    rec[str(q)] = None
            rec["max_qps_under_30k_table"] = {v: cf.max_qps({**a, "exact_counts": {}}, v, sc, {})[0] for v in ("A", "B")}
            rows.append(rec)
    os.environ["FRONTIER_PROFILE"] = "legacy"
    res = {"source": source, "unit_b0_160": unit, "router_ms": F.ROUTER_MS, "decisions_used": len(dec),
           "boundaries_used": len(bnd), "unpriced": {k: dict(zip(("retained_K", "certified_K", "gather_max", "judge_max", "why"), v))
                                                      for k, v in unpriced.items()}, "rows": rows}
    (out / "frontier-24f.json").write_text(json.dumps(res, indent=1))
    f = lambda r: f"${r['both'][0]:,.0f} ({r['both'][1]}+{r['both'][2]})" if r else "n/a"
    lines = ["| Arm | Scenario | retained / certified / gather / judge | repair bound (24E term) | Fixed 46+7 q/s A / B (binding) | 50 q/s | 75 q/s | 100 q/s | max q/s < $30k A / B (table) |",
             "|---|---|---|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        fl = r["fields"]; fx = r["fixed_46_7"]
        lines.append(f"| {r['arm']} | {r['scenario'].split(' (')[0]} | {fl['retained_K']} / {fl['certified_K']} / {fl['gather_max']} / {fl['judge_max']} | "
                     f"{fl['repair_bound_m4']} at {fl['repair_b0_ms']} ms ({math.ceil(fl['judge_max'] / 4)} at B0/160) | "
                     f"{fx['A']['qps']} / {fx['B']['qps']} ({fx['A'].get('binding', '')}) | {f(r['50'])} | {f(r['75'])} | {f(r['100'])} | "
                     f"{r['max_qps_under_30k_table']['A']} / {r['max_qps_under_30k_table']['B']} |")
    lines += ["", "Not priced:"] + [f"- {k}: retained {v[0]}, certified {v[1]}, gather ≤{v[2]}, judge {v[3]}; {v[4]}" for k, v in unpriced.items()]
    (out / "frontier-24f.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
