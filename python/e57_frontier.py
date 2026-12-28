"""E57 (27C, REGISTRY-27C.md): conditional frontier accounting for the routes that passed their prices. Historical SKUs
and price vintage; no live price or service claim; monthly savings stay zero when fleet counts stay unchanged.

  e57_frontier.py OUT.json [E54_A.json] [E54_B.json]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT))
N, PAGES = 953, 104_938_071
SIDECAR_BYTES = 74_967_680           # 26A reference shard, before the manifest
U3_ARM_MS, UQ_ARM_MS, POL_AN_MS = 8.1875, 5.5576, 0.264   # 25B trace means (arm), policy + analysis per shard
EVID_MB = 3.3273695320745866 / 1000


def prices():
    import e49_replay as E
    import test_e45 as P
    p = P.prices()
    rows = {"50 Q+3 46+8": E.bill(50, 46, 8), "46+9": E.bill(75, 46, 9), "stress 50+10": E.bill(50, 50, 10), "100 Q 60+12": E.bill(100, 60, 12)}
    per_m = {"46+8 at 50": round(rows["50 Q+3 46+8"] / (2.592 * 50), 2), "46+8 at 58 (conditional on spread)": round(rows["50 Q+3 46+8"] / (2.592 * 58), 2)}
    ok = abs(rows["50 Q+3 46+8"] - 26998.11) < .005 and abs(rows["46+9"] - 27299.19) < .005 and abs(rows["stress 50+10"] - 29068.59) < .005 \
        and abs(rows["100 Q 60+12"] - 33341.55) < .005 and per_m["46+8 at 50"] == 208.32 and per_m["46+8 at 58 (conditional on spread)"] == 179.59
    return {"anchors": rows, "per_million": per_m, "reproduce": ok, "marginal": {"AX102": p["ax102_marginal"], "GEX45": p["judge_gpu_marginal"]}}


def storage():
    import e24_place as P24
    sc = SIDECAR_BYTES / PAGES
    out = {"sidecar_bytes_per_page": sc, "sidecar_2_copies_100B_GB": 2 * N * SIDECAR_BYTES / 1e9,
           "model_bytes": (ROOT / "runs/phase27c/models/I-full.txt").stat().st_size, "rows": {}}
    for H in (46, 48, 50, 60, 62):
        for label, L in (("without sidecar", P24.L0), ("sidecar on each lexical copy", P24.L0 + int(round(sc * PAGES)))):
            rows, free = P24.plan(H, 0, [L] * N, [P24.V0] * N)
            used = [P24.HOST - P24.RESERVE - f for f in free[:H]]
            out["rows"][f"{H} | {label}"] = {"feasible": rows is not None, "max_used_TB": max(used) / 1e12,
                                              "max_fill_of_usable": max(used) / (P24.HOST - P24.RESERVE), "min_free_TB": min(free[:H]) / 1e12}
    return out


def cpu(ratios):
    """Static hottest-owner first-wave CPU utilization: lambda x a x first-wave ms per shard / (16 cores x 1000 x SMT)."""
    import e49_capacity as C
    out = {}
    for q, pol, cache in ((50, "Q3", .40), (58, "Q3", .40), (60, "Q3", .40), (75, "Q", .40), (50, "Q3", .30)):
        lam = 2 * q * (1 - cache)
        cap = json.loads((ROOT / "runs/phase27b/e49-capacity-z.json").read_text())["rows"]
        key = next(k for k in cap if k.startswith(f"{q} {'Q+3' if pol == 'Q3' else 'Q'} 46 {int(cache * 100)}%") and k.endswith("served"))
        for state, sk in (("C0 healthy", "C0 | lost None"), ("C0 lost 0", "C0 | lost 0"), ("spread lost 0 (conditional)", "spread | lost 0")):
            a = cap[key][sk]["a_first"]
            arm = U3_ARM_MS if pol == "Q3" else UQ_ARM_MS
            row = {"a_first": a}
            for view, smt, mf in (("historical", 1.31, 1.0), ("matched", 1.0, 0.6864301388087396 if pol == "Q3" else 0.7224529097724414)):
                base = lam * a * (mf * arm + POL_AN_MS * mf) / (16 * 1000 * smt)
                row[f"{view}_R"] = base
                for name, r in ratios.items():
                    if r is None:
                        continue
                    row[f"{view}_{name}"] = lam * a * (mf * arm * r + POL_AN_MS * mf) / (16 * 1000 * smt)
                    row[f"{view}_{name}_adverse10"] = lam * a * (mf * arm * r * 1.1 + POL_AN_MS * mf) / (16 * 1000 * smt)
            out[f"{q} {pol} {int(cache * 100)}% | {state}"] = row
    return out


def disk(reads):
    """Hottest-owner GB/s with the served first-wave bytes scaled by a measured direct read ratio (E49 owner model)."""
    import e49_capacity as C
    out = {}
    for name, (pol, f) in reads.items():
        if f is None:
            continue
        old = C.F[pol]["served"]
        try:
            C.F[pol]["served"] = f
            for q, cache in ((50, .40), (58, .40), (60, .40), (75, .40), (50, .30)):
                if (pol == "Q3") != (q != 75):
                    continue
                r = C.rows_for(q, pol, 46, cache, schedules=("C0", "spread"), f_kind="served", z_mb=EVID_MB)
                for adverse in (1.0, 1.1):
                    pass
                out[f"{name} | {q} q/s {int(cache * 100)}%"] = {k: {x: r[k][x] for x in ("need_GB_s", "need_GB_s_upper", "headroom_MB_upper")}
                                                               for k in ("C0 | lost None", "C0 | worst", "spread | worst")}
        finally:
            C.F[pol]["served"] = old
    return out


def main(out, a_path=None, b_path=None):
    A = json.loads(Path(a_path).read_text()) if a_path and Path(a_path).exists() else None
    B = json.loads(Path(b_path).read_text()) if b_path and Path(b_path).exists() else None
    agg = lambda S, g, k: S["aggregate"][g][k] if S and S.get("aggregate", {}).get(g) else None
    res = {"prices": prices(), "storage": storage()}
    ratios = {"I3": agg(A, "measure", "rust"), "I0": agg(B, "measure", "rust")}
    res["cpu_static"] = cpu(ratios)
    rI3, rI0 = agg(A, "measure", "io"), agg(B, "measure", "io")
    native = None
    if B and B.get("native_diag"):
        d = [r["io"] for r in B["native_diag"]["measure"] if r.get("valid")]
        native = sum(d) / len(d) if len(d) == 2 else None
    reads = {"I3 (R3 served x I3/R3)": ("Q3", 3.89 * rI3 if rI3 else None), "I0 (R3 served x I0/R3)": ("Q3", 3.89 * rI0 if rI0 else None),
             "I0 (R0 served x I0/R0)": ("Q", 3.06 * native if native else None),
             "I0 adverse +10% (R3 served x I0/R3 x 1.1)": ("Q3", 3.89 * rI0 * 1.1 if rI0 else None)}
    res["read_estimates_MB"] = {k: v[1] for k, v in reads.items()}
    res["forecast_27C-F34"] = res["read_estimates_MB"]["I0 (R3 served x I0/R3)"]
    res["disk_static"] = disk(reads)
    res["note"] = ("conditional projections: historical SKUs and prices, E49 owner model with E51's evidence proxy, measured Rust "
                   "ratios inserted apart from policy and analysis; no fleet count changes, so monthly savings are zero")
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"prices_reproduce": res["prices"]["reproduce"], "F34": res["forecast_27C-F34"],
                      "storage_46": {k: v for k, v in res["storage"]["rows"].items() if k.startswith("46")}}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
