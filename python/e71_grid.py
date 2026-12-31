"""28H E71 (REGISTRY-28H.md): what can the purchased machines possibly carry? Analytical conservation bounds, the
price envelope, the minimum stable judge count, and the registered (q, H, G) grid screen on the job-4 32 KiB input.

  e71_grid.py analytic OUT.json        bounds, envelope, one-assumption sensitivities (regression arithmetic, no endpoint)
  e71_grid.py static OUT.json          the fixed grid: price, aggregate bound, judge minimum, placement, E66 disk, CPU
  e71_grid.py screen STATIC.json OUT   the deterministic screen tree (bounds, standalone guard, E34 endpoints)
  e71_grid.py test

Conditional capacity model: the unchanged all-shards architecture (every cache miss reaches all 953 logical shards),
40 keyed Q3 repairs and 160 evidence documents per miss, 40% result cache, 6 GB/s per host, one index host unavailable,
the 27A cost vintage, the upper tick lambda = 2 q (1 - c) + 1 misses/s. Decimal MB and GB. Not a statement about web
search in general.
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

N = 953
F_D32 = "2.937204736"                 # runs/phase28f/scenario-d32.json first_wave_MB (string: exact decimal)
R_Q3 = "0.9843580491"                 # E44 keyed MB per repair contact at Q3
Z_MB = "0.0033273695320745866"        # E51 evidence MB per document
CACHE = Fr(2, 5)
B_MBPS = 6000
QS = (75, 80, 85, 90, 95, 100)
HS = (46, 48, 50, 52, 54, 56, 58, 60)
GS = tuple(range(8, 14))
PRICE_CENTS = 3_000_000
PRICE75_CENTS = 2_850_000
SCENARIOS = {"treatment_d32": F_D32, "historical_jobs12": "3.597444096", "calibrated_d128": "3.834343424",
             "adverse_job3": "7.219605504"}


def lam(q, c=CACHE, upper=True):
    return 2 * Fr(q) * (1 - c) + (1 if upper else 0)


def W(f, r=R_Q3, z=Z_MB, repairs=40, docs=160):
    return N * Fr(f) + repairs * Fr(r) + docs * Fr(z)


def bill_cents(H, G):
    """27A vintage, integer cents: 770379 + 36708 H + 30108 G (checked against e49_replay.bill at every q breakpoint)."""
    return 770379 + 36708 * H + 30108 * G


def h_min(q, f, upper=True, first_only=False):
    w = N * Fr(f) if first_only else W(f)
    return 1 + math.ceil(lam(q, upper=upper) * w / B_MBPS)


def f_max(H, q):
    return ((H - 1) * Fr(B_MBPS) / lam(q) - 40 * Fr(R_Q3) - 160 * Fr(Z_MB)) / N


def gpu_means():
    """Mean per-parent judge GPU seconds: the 25B replay trace (E34 bands) and the standalone 25A guard cohort."""
    import e31_replay as ER
    import queue25a as QA
    import gzip
    T = json.loads(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    tr = [sum(p) / 1e3 for p in T["gpu_ms"]]
    co = [sum(c[2]) / 1e3 for c in QA.cohort(160, "full")]
    return {"trace": sum(tr) / len(tr), "trace_n": len(tr), "cohort": sum(co) / len(co), "cohort_n": len(co)}


def g_min(q, mean_s, upper=True):
    """Smallest billed judges with one unavailable and strict stability: active A > lambda E[s], billed = A + 1."""
    x = lam(q, upper=upper) * Fr(mean_s)
    a = math.floor(x) + 1                 # strict: A = lambda E[s] exactly is unstable
    return a + 1


def bill_check():
    import e49_replay as R
    out = []
    for q in (50, 60, 61, 75, 76, 80, 100):
        for H in (46, 50, 60):
            for G in (8, 12, 13):
                a, b = R.bill(q, H, G), bill_cents(H, G) / 100
                if abs(a - b) > .005:
                    raise ValueError(f"bill formula {q} {H} {G} {a} {b}")
                out.append([q, H, G, a])
    return out


def analytic(out):
    import e10_cost
    g = gpu_means()
    f = Fr(F_D32)
    res = {"inputs": {"f_MB": F_D32, "r_MB": R_Q3, "z_MB": Z_MB, "cache": "0.4", "B_MB_s": B_MBPS},
           "bill_checks": len(bill_check()), "routers": {q: e10_cost.quote(q, 0.911, cache=.4)["routers"] for q in (50, 58, 60, 65) + QS}}
    w = W(f)
    res["q100"] = {"W_MB": float(w), "lambda": float(lam(100)), "lambdaW_GB_s": float(lam(100) * w / 1000),
                   "H_min_one_loss": h_min(100, f), "H_min_two_equal_banks": h_min(100, f) + h_min(100, f) % 2,
                   "first_wave_only_GB_s": float(lam(100) * N * f / 1000), "H_min_first_only": h_min(100, f, first_only=True),
                   "f_max_50": float(f_max(50, 100)), "bill_60_2": bill_cents(60, 2) / 100, "bill_58_4": bill_cents(58, 4) / 100}
    res["gpu_mean_s"] = g
    res["g_min"] = {q: {"trace": g_min(q, g["trace"]), "cohort": g_min(q, g["cohort"]),
                        "lambda_E_trace": float(lam(q) * Fr(g["trace"])), "lambda_E_cohort": float(lam(q) * Fr(g["cohort"]))} for q in (50, 58, 60, 65) + QS}
    gm = max(res["g_min"][100]["trace"], res["g_min"][100]["cohort"])
    hm = h_min(100, f, first_only=True)
    res["q100"]["relaxed_cheapest"] = {"H": hm, "G": gm, "bill": bill_cents(hm, gm) / 100, "under_30k": bill_cents(hm, gm) < PRICE_CENTS}
    # one assumption at a time, at 100 q/s on 50+12 (all other inputs fixed)
    H, G, q = 50, 12, 100
    need_W = (H - 1) * Fr(B_MBPS) / lam(q)
    res["q100_50_12_one_at_a_time"] = {
        "f_needed_MB_perfect_balance": float(f_max(H, q)), "byte_reduction_first_wave": float(1 - f_max(H, q) / f),
        "bandwidth_needed_MB_s_perfect": float(lam(q) * w / (H - 1)),
        "hosts_needed_perfect": h_min(q, f),
        "cache_needed": float(1 - ((H - 1) * Fr(B_MBPS) / w - 1) / (2 * q)),
        "identical_fraction_removable_needed": float(1 - (need_W - 40 * Fr(R_Q3) - 160 * Fr(Z_MB)) / (N * f)),
        "contact_equivalent_note": "fraction of identical first-wave shard requests that would have to be removed under perfect balancing; no routing method is claimed to achieve it"}
    # price envelope: every (H, G) below $30k and the largest q its aggregate bound permits
    env = []
    for H in range(40, 70):
        for G in range(2, 20):
            c = bill_cents(H, G)
            if c >= PRICE_CENTS:
                continue
            qa = ((H - 1) * Fr(B_MBPS) / w - 1) / (2 * (1 - CACHE))        # aggregate bound at the upper tick
            qg = max(Fr(0), ((G - 1) / Fr(max(g["trace"], g["cohort"])) - 1) / (2 * (1 - CACHE)))
            env.append({"H": H, "G": G, "bill": c / 100, "q_disk_bound": float(qa), "q_gpu_bound": float(qg), "q_bound": float(min(qa, qg))})
    best = max(env, key=lambda x: (x["q_bound"], -x["bill"]))
    res["envelope"] = {"pairs": len(env), "best": best, "note": "relaxed: perfect balancing, strict mean stability; not a feasibility claim"}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("q100", "q100_50_12_one_at_a_time")} | {"envelope_best": best, "gmin100": res["g_min"][100]}, indent=1))
    return res


def static_row(q, H, G, f, ratio, gm, disk_memo, cpu_memo):
    import e66_capacity as C
    import e49_capacity as P
    row = {"q": q, "H": H, "G": G, "bill_cents": bill_cents(H, G)}
    cap = PRICE75_CENTS if q == 75 else PRICE_CENTS
    row["price_ok"] = row["bill_cents"] < cap
    row["aggregate_ok"] = lam(q) * W(f) / (H - 1) <= B_MBPS
    row["aggregate_GB_s"] = float(lam(q) * W(f) / (H - 1) / 1000)
    row["gpu_ok"] = G >= gm
    row["placement_ok"] = P.placement(H) is not None
    row["cheap_ok"] = row["price_ok"] and row["aggregate_ok"] and row["gpu_ok"] and row["placement_ok"]
    if row["price_ok"] and row["placement_ok"]:          # static disk and CPU are G-independent; memoized by (H, q)
        if (H, q) not in disk_memo:
            disk_memo[(H, q)] = C.disk(H, q, float(f), C.REPAIR_Q3)
            cpu_memo[(H, q)] = max(C.cpu(H, q, ratio).values())
        d = disk_memo[(H, q)]
        row |= {"disk_worst_GB_s": d["worst_GB_s"], "disk_healthy_GB_s": d["healthy_GB_s"], "worst_loss": d["worst_loss"],
                "disk_ok": d["fits"], "states": d["states"], "cpu_max": cpu_memo[(H, q)], "cpu_ok": cpu_memo[(H, q)] < 1}
        row["static_ok"] = row["price_ok"] and row["placement_ok"] and row["disk_ok"] and row["cpu_ok"]
        row["eligible"] = row["cheap_ok"] and row["static_ok"]
    else:
        row |= {"static_ok": False, "eligible": False}
    return row


def static(out, scenario="treatment_d32"):
    f = Fr(SCENARIOS[scenario])
    ratio = 0.8371938116641807
    g = gpu_means()
    rows, dm, cm = [], {}, {}
    for q in QS:
        gm = max(g_min(q, g["trace"]), g_min(q, g["cohort"]))
        for H in HS:
            for G in GS:
                rows.append(static_row(q, H, G, f, ratio, gm, dm, cm) | {"g_min": gm})
    st = [r for r in rows if r["static_ok"]]
    res = {"scenario": scenario, "f_MB": SCENARIOS[scenario], "rows": rows, "disk_evaluations": len(dm),
           "static_highest_q": max((r["q"] for r in st), default=0),
           "eligible_highest_q": max((r["q"] for r in rows if r["eligible"]), default=0)}
    r80 = next(r for r in rows if (r["q"], r["H"], r["G"]) == (80, 50, 12))
    res["q80_50_12_worst_GB_s"] = r80.get("disk_worst_GB_s")
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({"static_highest_q": res["static_highest_q"], "eligible_highest_q": res["eligible_highest_q"],
                      "q80_50_12": r80.get("disk_worst_GB_s"),
                      "eligible": [(r["q"], r["H"], r["G"], r["bill_cents"] / 100) for r in rows if r["eligible"]]}, indent=0))
    return res


def order(rows):
    """Deterministic screening order at one q: lower bill, then smaller worst owner load, then smaller H."""
    return sorted(rows, key=lambda r: (r["bill_cents"], r.get("disk_worst_GB_s", 9e9), r["H"]))


def test():
    assert bill_cents(46, 8) == 2699811 and bill_cents(48, 10) == 2833443 and bill_cents(50, 12) == 2967075
    assert bill_cents(52, 10) == 2980275 and bill_cents(60, 2) == 3033075 and bill_cents(58, 4) == 3019875
    f = Fr(F_D32)
    assert abs(float(W(f)) - 2839.063) < 5e-4 and abs(float(lam(100) * W(f)) / 1000 - 343.527) < 5e-4
    assert h_min(100, f) == 59 and h_min(100, f, first_only=True) == 58
    assert abs(float(N * f * lam(100)) / 1000 - 338.698) < 5e-4
    assert abs(float(f_max(50, 100)) - 2.508) < 5e-4
    assert g_min(1, Fr(1)) == 4 and g_min(1, Fr(1, 2)) == 3        # lambda 2.2 x 1 -> A 3; lambda 2.2 x .5 = 1.1 -> A 2
    assert g_min(Fr(5, 6), Fr(1)) == 4                             # lambda = 2 exactly: A = 2 unstable, need 3
    rows = [{"bill_cents": 2, "disk_worst_GB_s": 1, "H": 50}, {"bill_cents": 1, "disk_worst_GB_s": 5, "H": 52},
            {"bill_cents": 2, "disk_worst_GB_s": 1, "H": 48}]
    assert [r["H"] for r in order(rows)] == [52, 48, 50]
    print("e71 tests ok")


if __name__ == "__main__":
    {"analytic": analytic, "static": static, "test": test}[sys.argv[1]](*sys.argv[2:])
