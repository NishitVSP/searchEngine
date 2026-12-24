"""Directive 24 Dec §10-11: the price / quality / throughput frontier with the audits applied.

Architectures use E23a Tier A's merged-shard measurements (run 51415028475; fixed4-B0 9.40 ms, 3.075 MB at 2,946 MiB) and
charge repair work explicitly, never twice (Astra §4 note):
  m16  E21-Q m16 default advice, + the measured 20-partition repair work (4.7% of shallow CPU; reads scaled alike)
  m4   E21-Q m4 + C2 (deployed), + the count-bound scenario: at most 40 of 953 shards repaired at B0 cost (4.2%)
  m4s  as m4, repairs from the 953-shard stress simulation (+0.01%, labelled stress scenario)
  m4@44  as m4 at the 44-host cap (2,774 MiB, measured), placement at 44 hosts with E24's independent evidence copy
       (backups on the coordinators): conditional, the E24 store path is unmeasured
All use E20's measured two-stage queue tables (runs/phase23c/frontier/archs.json) and the audit-23c corrections.
  python frontier_24d.py OUT_DIR
"""
import importlib
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
os.environ.update({"FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131"})

B0_MS, B0_MB = 9.40, 3.075
TA = {"m16": (7.98, 4.478), "m4c2": (6.35, 2.269), "m4c2@2774": (6.34, 2.314)}
REP16 = 0.0473           # E23a hybrid m16 repair CPU / shallow
BOUND4 = 40 / 953        # count bound, B0 cost per repaired shard
SIM4 = 0.0001
# R6: per-shard online routing work outside e17-shard's CPU, measured on the merged shard (Tier A): route features
# 0.34 ms per query (1 thread, 1,000 dev queries, user + sys including process start) + policy inference 0.172 ms (E19/E21
# LightGBM, policies.json); charged to every architecture
ROUTER_MS = 0.34 + 0.172
QUALITY = "E21-Q: dev 0.327 (MRR@10); gaps to exhaustive dev 0.047, DL19 0.032, DL20 0.071 (DECISION-REPORT-23C)"


def archs():
    base = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())["E21-Q, E17 m=16, E20 measured queue"]
    qt = base["queue_tables"]
    c16, r16 = TA["m16"]; c4, r4 = TA["m4c2"]; c44, r44 = TA["m4c2@2774"]
    c16, c4, c44 = c16 + ROUTER_MS, c4 + ROUTER_MS, c44 + ROUTER_MS
    return {
        "m16: E21-Q m16, measured repairs (+4.7%)": {"cpu_mult": c16 / B0_MS * (1 + REP16), "read_mb": r16 * (1 + REP16), "queue_tables": qt},
        "m4: E21-Q m4+C2, count-bound repairs (4.2% of shards at B0)": {"cpu_mult": c4 / B0_MS + BOUND4, "read_mb": r4 + BOUND4 * B0_MB, "queue_tables": qt},
        "m4s: E21-Q m4+C2, stress-sim repairs (labelled)": {"cpu_mult": c4 / B0_MS * (1 + SIM4), "read_mb": r4 * (1 + SIM4), "queue_tables": qt},
        "m4d320: m4+C2, judge depth 320 (D7; 2x judge pairs and coordinator evidence work; index CPU +20% labelled)":
            {"cpu_mult": (c4 / B0_MS + BOUND4) * 1.20, "read_mb": r4 + BOUND4 * B0_MB, "queue_tables": qt, "judge_mult": 2.0,
             "coord_ms": 2.41 + 2 * (2.64 + 2.91)},
        "m4b: m4+C2 with the larger routing budget Q+3 (v1: dev +0.0125, DL19 +0.016, DL20 +0.018; v2: DL21 +0.027, DL22 +0.002; measured on the merged shard: CPU x1.353, reads x1.280)":
            {"cpu_mult": (c4 / B0_MS) * 1.353 + BOUND4, "read_mb": r4 * 1.280 + BOUND4 * B0_MB, "queue_tables": qt},
        "m4b1: m4+C2 with Q+1 (v1: dev +0.0056, DL19 +0.005, DL20 +0.010; merged shard: CPU x1.132, reads x1.102)":
            {"cpu_mult": (c4 / B0_MS) * 1.132 + BOUND4, "read_mb": r4 * 1.102 + BOUND4 * B0_MB, "queue_tables": qt},
        "m4b2: m4+C2 with Q+2 (v1: dev +0.0113, DL19 +0.007, DL20 +0.016; merged shard: CPU x1.248, reads x1.185)":
            {"cpu_mult": (c4 / B0_MS) * 1.248 + BOUND4, "read_mb": r4 * 1.185 + BOUND4 * B0_MB, "queue_tables": qt},
        "m4b320: m4+C2, Q+3 + judge depth 320 (D8; Q+3 measured x1.353 CPU, x1.280 reads; K = 320 CPU +20% labelled; 2x judge and evidence)":
            {"cpu_mult": (c4 / B0_MS) * 1.353 * 1.20 + BOUND4, "read_mb": r4 * 1.280 + BOUND4 * B0_MB, "queue_tables": qt,
             "judge_mult": 2.0, "coord_ms": 2.41 + 2 * (2.64 + 2.91)},
        "m4@44: m4 at the 44-host cap, E24 placement (conditional)": {"cpu_mult": c44 / B0_MS + BOUND4, "read_mb": r44 + BOUND4 * B0_MB,
                                                                      "queue_tables": qt, "placement_hosts": 44,
                                                                      "offload_tb": 42 * 27_110_121_015 / 1e12},
    }


SCEN = {"nominal": {}, "cache 0%": {"cache": 0.0}, "cache 20%": {"cache": 0.20}, "cache 30%": {"cache": 0.30},
        "cache 50%": {"cache": 0.50}, "disk 2 GB/s": {"disk": 2.0}, "disk 3 GB/s": {"disk": 3.0}, "disk 4 GB/s": {"disk": 4.0},
        "combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143)": {"cache": 0.30, "smt": 1.15, "ram_use": 0.90, "thr": 2143.0}}
LOADS = (25, 50, 75, 100, 150, 200)


def binding(b, view):
    if b is None:
        return "infeasible"
    if view == "A":
        c = {"CPU/storage model": b.get("quote_servers", 0), "RAM floor": b.get("ram_floor", 0), "disk bandwidth": b.get("disk_need", 0),
             "placement": b.get("placement_min") or 0}
        top = max(c.values())
        srv = "/".join(k for k, v in c.items() if v == top)
    else:
        srv = "placement" if b.get("placement_min") and b["servers"] == b["placement_min"] and b.get("servers_before_placement", 0) < b["servers"] else "model (CPU/RAM/disk)"
    gpu = "queue (bursty peak, one GPU down)" if b.get("gpus_queue_need", 0) >= b.get("gpus_billed_by_model", 0) else "model"
    return f"servers: {srv}; GPUs: {gpu}"


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    res = {"quality": QUALITY, "inputs": {"tierA": TA, "b0": [B0_MS, B0_MB], "repair_m16": REP16, "bound_m4": BOUND4, "sim_m4": SIM4, "router_ms": ROUTER_MS}, "rows": []}
    for prof in ("legacy", "fixed", "reserve"):
        os.environ["FRONTIER_PROFILE"] = prof
        import capacity_frontier as cf
        cf = importlib.reload(cf)
        for an, a0 in archs().items():
            a = {"store": 258.344, "index": 345.12, "thr": 2552.6, "host_ms": cf.HOST_E16, **a0}
            for sn, sc in SCEN.items():
                cf.DISK_GBS = sc.get("disk", 6.0)
                for view in ("A", "B"):
                    for q in LOADS:
                        b = cf.bill(a, view, q, sc, {})
                        res["rows"].append({"profile": prof, "arch": an, "scenario": sn, "view": view, "q": q,
                                            "total": b and b["total_exact"], "servers": b and b["servers"], "gpus": b and b["gpus"],
                                            "per_million": b and b["total_exact"] / (q * 86400 * 30 / 1e6), "binding": binding(b, view),
                                            "routers": b and b.get("routers")})
                    m, mono, _ = cf.max_qps(a, view, sc, {})
                    res["rows"].append({"profile": prof, "arch": an, "scenario": sn, "view": view, "q": "max_under_30k", "max_qps": m, "monotone": mono})
                cf.DISK_GBS = 6.0
    os.environ["FRONTIER_PROFILE"] = "legacy"
    (out / "frontier-24d.json").write_text(json.dumps(res, indent=1))
    # the same physical fleet for both views
    rows = res["rows"]
    key = lambda r: (r["profile"], r["arch"], r["scenario"], r["q"])
    both = {}
    for r in rows:
        if r["q"] == "max_under_30k" or r["total"] is None:
            continue
        both.setdefault(key(r), {})[r["view"]] = r
    lines = ["| Profile | Architecture | Scenario | q/s | View A | View B | Same fleet, both views | $ per million queries (both) | Binding (view A) |",
             "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for k, v in both.items():
        if "A" not in v or "B" not in v:
            continue
        A, B = v["A"], v["B"]
        S, G = max(A["servers"], B["servers"]), max(A["gpus"], B["gpus"])
        import capacity_frontier as cf
        tot = max(A["total"] + (S - A["servers"]) * cf.SERVER + (G - A["gpus"]) * cf.GPU,
                  B["total"] + (S - B["servers"]) * cf.SERVER + (G - B["gpus"]) * cf.GPU)
        v["both"] = {"total": tot, "servers": S, "gpus": G}
        lines.append(f"| {k[0]} | {k[1].split(':')[0]} | {k[2]} | {k[3]} | ${A['total']:,.2f} ({A['servers']}+{A['gpus']}) | "
                     f"${B['total']:,.2f} ({B['servers']}+{B['gpus']}) | **${tot:,.2f}** ({S}+{G}) | ${tot / (k[3] * 86400 * 30 / 1e6):,.2f} | {A['binding']} |")
    (out / "frontier-24d.md").write_text("\n".join(lines) + "\n")
    caps = ["| Profile | Architecture | Scenario | Max avg q/s under $30k, view A | view B |", "|---|---|---|---:|---:|"]
    mx = {}
    for r in rows:
        if r["q"] == "max_under_30k":
            mx.setdefault((r["profile"], r["arch"], r["scenario"]), {})[r["view"]] = r["max_qps"]
    for k, v in mx.items():
        caps.append(f"| {k[0]} | {k[1].split(':')[0]} | {k[2]} | {v.get('A')} | {v.get('B')} |")
    (out / "capacity-24d.md").write_text("\n".join(caps) + "\n")
    print("\n".join(l for l in lines if "| nominal |" in l and "| 50 |" in l or l.startswith("| Profile")))
    print("\n".join(c for c in caps if "nominal" in c or "combined" in c or c.startswith("| Profile")))


if __name__ == "__main__":
    main(sys.argv[1])
