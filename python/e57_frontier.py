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


ROWS = ((50, .40), (58, .40), (60, .40), (75, .40), (50, .30))


def cpu(ratios):
    """Static hottest-owner first-wave CPU utilization at lambda and the upper tick lambda + 1:
    rate x a x first-wave ms per shard / (16 cores x 1000 x SMT). Views: historical (SMT 1.31, unscaled), matched (SMT 1,
    every first-wave component x MF) and conservative (SMT 1, only the arm x MF; policy and analysis keep their trace time).
    The measured Rust ratio multiplies the arm term only, never policy, analysis or the judge."""
    cap = json.loads((ROOT / "runs/phase27b/e49-capacity-z.json").read_text())["rows"]
    out = {}
    for q, cache in ROWS:
        pol = "Q" if q == 75 else "Q3"
        lam = 2 * q * (1 - cache)
        key = next(k for k in cap if k.startswith(f"{q} {'Q+3' if pol == 'Q3' else 'Q'} 46 {int(cache * 100)}%") and k.endswith("served"))
        arm = U3_ARM_MS if pol == "Q3" else UQ_ARM_MS
        mfv = 0.6864301388087396 if pol == "Q3" else 0.7224529097724414
        for state, sk in (("C0 healthy", "C0 | lost None"), ("C0 lost 0", "C0 | lost 0"), ("C0 worst loss", "C0 | worst"),
                          ("spread lost 0 (conditional)", "spread | lost 0")):
            a = cap[key][sk]["a_first"]
            row = {"a_first": a, "lambda": lam}
            for view, smt, m_arm, m_rest in (("historical", 1.31, 1.0, 1.0), ("matched", 1.0, mfv, mfv), ("conservative", 1.0, mfv, 1.0)):
                for name, r in (("R", 1.0),) + tuple(ratios.items()):
                    if r is None:
                        continue
                    for adv, f in (("", 1.0), ("_adverse10", 1.1)):
                        if name == "R" and adv:
                            continue
                        ms = m_arm * arm * r * f + POL_AN_MS * m_rest
                        row[f"{view}_{name}{adv}"] = lam * a * ms / (16 * 1000 * smt)
                        row[f"{view}_{name}{adv}_upper"] = (lam + 1) * a * ms / (16 * 1000 * smt)
            out[f"{q} {pol} {int(cache * 100)}% | {state}"] = row
    return out


def disk(reads):
    """Hottest-owner GB/s (E49 owner model, E51 evidence proxy) with the first-wave served bytes replaced by an estimate;
    repair volume held at the original matched policy, plus a 2x keyed-repair stress. Break-even = the largest
    first-wave MB/request (and its ratio to served R) that keeps the C0 worst owner at <= 6 GB/s at lambda + 1."""
    import e49_capacity as C
    out = {}
    for name, (pol, f) in reads.items():
        if f is None:
            continue
        for q, cache in ROWS:
            if (pol == "Q3") != (q != 75):
                continue
            old = C.F[pol]["served"]
            row = {}
            try:
                for rep, label in ((40, "repair x1"), (80, "keyed repair x2")):
                    C.F[pol]["served"] = f
                    r = C.rows_for(q, pol, 46, cache, schedules=("C0", "spread"), f_kind="served", z_mb=EVID_MB, repairs=rep)
                    row[label] = {k: {x: r[k][x] for x in ("need_GB_s", "need_GB_s_upper", "headroom_MB_upper", "lost")}
                                  for k in ("C0 | lost None", "C0 | lost 0", "C0 | worst", "spread | worst")}
                # break-even: load is affine in f on a fixed owner; take the C0 worst owner at two f values
                lam = 2 * q * (1 - cache)
                pts = []
                for fx in (1.0, 5.0):
                    C.F[pol]["served"] = fx
                    pts.append(C.rows_for(q, pol, 46, cache, schedules=("C0",), f_kind="served", z_mb=EVID_MB)["C0 | worst"]["MB_per_parent"])
                slope = (pts[1] - pts[0]) / 4.0
                fstar = 1.0 + (6000 / (lam + 1) - pts[0]) / slope
                row["break_even_MB"] = fstar
                row["break_even_ratio_to_served_R"] = fstar / old
            finally:
                C.F[pol]["served"] = old
            out[f"{name} | {q} q/s {int(cache * 100)}%"] = row
    return out


def retries(A, B):
    out = {}
    for tag, E in (("A", A), ("B", B)):
        if not E:
            continue
        for c in E["cells"]:
            k = f"{tag} {c['cohort']} {c['kind']}"
            out.setdefault(k, []).append(c["retried"])
    return {k: {"per_cell": v, "mean_per_1000": sum(v) / len(v) * (1000 / (1000 if 'measure' in k else 2000))} for k, v in out.items()}


def main(out, a_path=None, b_path=None):
    A = json.loads(Path(a_path).read_text()) if a_path and Path(a_path).exists() else None
    B = json.loads(Path(b_path).read_text()) if b_path and Path(b_path).exists() else None
    agg = lambda S, g, k: S["aggregate"][g][k] if S and S.get("aggregate", {}).get(g) else None
    qualified = {"I3": bool(A and A["price_gate"]), "I0": bool(B and B["price_gate"])}
    res = {"cost_qualified": qualified, "prices": prices(), "storage": storage()}
    sc = ROOT / "runs/phase27c/e54-sidecar.json"
    if sc.exists():
        res["storage"]["sidecar_measured"] = json.loads(sc.read_text())
    res["measured_ratios"] = {"I3/R3 (job A, AMD EPYC 9V74)": A["aggregate"] if A else None, "I0/R3 (job B, Intel Xeon 8573C)": B["aggregate"] if B else None}
    ratios = {k: agg(S, "measure", "rust") for k, S in (("I0", B),) if qualified[k]}
    res["cpu_static"] = cpu(ratios)
    rI0 = agg(B, "measure", "io") if qualified["I0"] else None
    native = None
    if B and B.get("native_diag"):
        d = [r["io"] for r in B["native_diag"]["measure"] if r.get("valid")]
        native = sum(d) / len(d) if len(d) == 2 else None
    est = {"I0 (R3 served x I0/R3)": ("Q3", 3.89 * rI0 if rI0 else None), "I0 (R0 served x I0/R0)": ("Q3", 3.06 * native if native else None)}
    worse = max((v[1] for v in est.values() if v[1]), default=None)
    reads = dict(est) | {"I0 worse estimate": ("Q3", worse), "I0 worse estimate +10% adverse": ("Q3", worse * 1.1 if worse else None),
                         "R3 served (reference)": ("Q3", 3.89), "R0 served at 75 Q (reference)": ("Q", 3.06),
                         "I0 at 75 Q (R0 served x I0/R0)": ("Q", 3.06 * native if native else None)}
    res["read_estimates_MB"] = {k: v[1] for k, v in reads.items()}
    res["forecast_27C-F34"] = res["read_estimates_MB"]["I0 (R3 served x I0/R3)"]
    res["disk_static"] = disk(reads)
    res["local_retries"] = retries(A, B)
    res["per_1000_dollars"] = {"46+8 at 50": 50 / (26998.11 / 1000), "46+8 at 58 (conditional spread)": 58 / (26998.11 / 1000),
                               "46+9 at 75 Q": 75 / (27299.19 / 1000), "60+12 at 100 Q": 100 / (33341.55 / 1000)}
    res["judge"] = ("unchanged: the route changes which shards are visited, not the 160 candidates per query the judge scores, so "
                    "the judge count (8 billed at 50, 7 serving with one unavailable) is not lowered; no judge row is re-derived")
    res["fleet_change"] = "none: monthly savings 0; no higher supported rate or lower default bill is announced"
    res["note"] = ("conditional static projections: historical SKUs and prices, E49 owner model with E51's evidence proxy, measured Rust "
                   "ratios inserted on the arm term apart from policy and analysis, served reads replaced by labeled estimates; "
                   "repair assumptions at the original matched policy; not a queue simulation")
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"prices_reproduce": res["prices"]["reproduce"], "F34": res["forecast_27C-F34"], "worse": worse}, indent=1))


if __name__ == "__main__":
    if "--e58" in sys.argv:
        from e60_account import frontier
        frontier(Path(sys.argv[1]), Path(sys.argv[sys.argv.index("--e58") + 1]))
    else:
        main(*sys.argv[1:])
