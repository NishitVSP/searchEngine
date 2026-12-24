"""Directive 24E §6.3: the frontier on measured per-(policy, K) shallow cost and per-parent judge queues.

Inputs (all measured unless labelled):
  K sweep summary (e26-depth): per config CPU ms and physical read MB per shard-query on the merged 104.9M shard at the
    2,946 MiB cap, m4 + C2; paired median across repetitions; the paired fixed4-B0/160 of the same run is the unit
  routing: 0.512 ms per shard-query (route features 0.34 + policy 0.172, Tier A), charged once per invocation; view B
    nets out V7's bundled 0.126 ms
  repairs: the m4 count-bound scenario ceil(K/4) of 953 shards at B0 cost (labelled; 40/56/80 at 160/224/320)
  judge: per-parent queue tables for depth 160/224/320 (e26_queue.py on measured chunk service), when present;
    otherwise the depth/160 arrival proxy, labelled
  builders: three in the fixed profile; sensitivity rows at 2x / 3x / 4x the 1,472 pages/s runner control
Tables: fixed 46+7 maximum average q/s; economical fleets at 50/75/100 q/s; expandable maximum below $30k; both views,
the same fleet for both, nominal and combined stress, cost per million, binding resource.
  python frontier_24e.py SWEEP_SUMMARY.json OUT_DIR [PARENT_TABLES.json ...]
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
os.environ.update({"FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131"})

ROUTER_MS = 0.34 + 0.172
SCEN = {"nominal": {}, "combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143)": {"cache": 0.30, "smt": 1.15, "ram_use": 0.90, "thr": 2143.0}}
LOADS = (50, 75, 100)


def measured(summary):
    """{(policy, K): (cpu_ms, read_mb)} as paired medians over repetitions; the B0/160 unit (median over its reps)."""
    S = json.loads(Path(summary).read_text())["configs"]
    by, b0 = {}, []
    for k, c in S.items():
        base = k.split("#")[0].split("~")[0]
        rd = c.get("cgroup_read_MB_per_query") or c["read_MB_per_query"]
        if base == "fixed4-b0":
            b0.append((c["cpu_ms_per_query"], rd)); continue
        if "@" not in base:
            continue
        pol = base.split("-m4")[0]
        K = int(base.split("%")[1]) if "%" in base else 160
        by.setdefault((pol, K), []).append((c["cpu_ms_per_query"], rd))
    unit = (st.median(x for x, _ in b0), st.median(y for _, y in b0))
    return {k: (st.median(x for x, _ in v), st.median(y for _, y in v), len(v)) for k, v in by.items()}, unit


def archs(meas, unit, parent):
    qt = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())["E21-Q, E17 m=16, E20 measured queue"]["queue_tables"]
    out = {}
    for (pol, K), (cpu, rd, n) in sorted(meas.items()):
        for depth in sorted({160, K} | ({224} if K >= 320 else set())):   # 224 judged from a K320 shard pass (its CPU >= K224's)
            if depth > K:
                continue
            rep = math.ceil(depth / 4) / 953                        # count-bound scenario at B0 cost (labelled)
            a = {"store": 258.344, "index": 345.12, "thr": 2552.6,
                 "cpu_mult": (cpu + ROUTER_MS) / unit[0] + rep, "cpu_mult_b": cpu / unit[0] + rep, "router_ms": ROUTER_MS,
                 "read_mb": rd + rep * unit[1], "queue_tables": qt, "depth": depth, "reps": n}
            if depth > 160:
                if str(depth) in parent:
                    a["parent_tables"] = parent[str(depth)]
                else:
                    a["proxy"] = True
            out[f"{pol} K{K} judge{depth}"] = a
    return out


def fixed_fleet_max(cf, a, view, sc, servers=46, gpus=7):
    """The highest average q/s the fixed fleet carries: the bill at that load needs no more servers or GPUs."""
    lo, hi = 0.0, 200.0
    for _ in range(30):
        mid = (lo + hi) / 2
        b = cf.bill(a, view, mid, sc, {})
        lo, hi = (mid, hi) if b and b["servers"] <= servers and b["gpus"] <= gpus else (lo, mid)
    return round(lo, 2)


def main(summary, out, *parent_files):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    parent = {}
    for f in parent_files:
        P = json.loads(Path(f).read_text())
        best = {}
        for key, kr in P["keys"].items():                       # the better of FIFO fan-out and serial per billed count
            tab = {b: max(kr["fifo"].get(b, 0), kr["serial"].get(b, 0)) for b in kr["fifo"]}
            best[{"GEX45, full transfer": "2552.6", "GEX45, half transfer": "2347.8", "GEX45, none transfer": "2143.0"}[key]] = tab
        best["default"] = best.get("2552.6")
        parent[str(P["depth"])] = best
    meas, unit = measured(summary)
    rows = []
    for prof in ("fixed", "legacy"):
        os.environ["FRONTIER_PROFILE"] = prof
        import capacity_frontier as cf
        cf = importlib.reload(cf)
        for name, a in archs(meas, unit, parent).items():
            for sn, sc in SCEN.items():
                rec = {"profile": prof, "arch": name, "scenario": sn, "proxy_depth": bool(a.get("proxy")),
                       "fixed_46_7_max_qps": {v: fixed_fleet_max(cf, a, v, sc) for v in ("A", "B")}}
                for q in LOADS:
                    bA, bB = cf.bill(a, "A", q, sc, {}), cf.bill(a, "B", q, sc, {})
                    if bA and bB:
                        S, G = max(bA["servers"], bB["servers"]), max(bA["gpus"], bB["gpus"])
                        tot = max(bA["total_exact"] + (S - bA["servers"]) * cf.SERVER + (G - bA["gpus"]) * cf.GPU,
                                  bB["total_exact"] + (S - bB["servers"]) * cf.SERVER + (G - bB["gpus"]) * cf.GPU)
                        rec[str(q)] = {"A": [bA["total_exact"], bA["servers"], bA["gpus"]], "B": [bB["total_exact"], bB["servers"], bB["gpus"]],
                                       "both": [tot, S, G], "per_million": tot / (q * 86400 * 30 / 1e6)}
                    else:
                        rec[str(q)] = None
                rec["max_qps_under_30k"] = {v: cf.max_qps(a, v, sc, {})[0] for v in ("A", "B")}
                rows.append(rec)
    os.environ["FRONTIER_PROFILE"] = "legacy"
    res = {"unit_b0_160": unit, "measured": {f"{p} K{k}": v for (p, k), v in meas.items()}, "router_ms": ROUTER_MS,
           "parent_depths": sorted(parent), "rows": rows}
    (out / "frontier-24e.json").write_text(json.dumps(res, indent=1))
    lines = ["| Profile | Config | Scenario | Fixed 46+7 max q/s (A / B) | 50 q/s, same fleet | 75 q/s | 100 q/s | Max q/s < $30k (A / B) |",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    f = lambda r: f"${r['both'][0]:,.0f} ({r['both'][1]}+{r['both'][2]})" if r else "n/a"
    for r in rows:
        lines.append(f"| {r['profile']} | {r['arch']}{' (depth proxy)' if r['proxy_depth'] else ''} | {r['scenario'].split(' (')[0]} | "
                     f"{r['fixed_46_7_max_qps']['A']} / {r['fixed_46_7_max_qps']['B']} | {f(r['50'])} | {f(r['75'])} | {f(r['100'])} | "
                     f"{r['max_qps_under_30k']['A']} / {r['max_qps_under_30k']['B']} |")
    (out / "frontier-24e.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
