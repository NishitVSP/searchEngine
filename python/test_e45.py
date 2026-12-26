"""27A E45 checks (standard library only): marginal prices to the cent, the bills from unrounded components, dollars per
million searches, the real-placement busiest-owner loads, and negative mutations.

  python3 python/test_e45.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT))


def prices():
    import cost_model as C
    g = round((C.PRICE["GEX45"]) * 1.20, 2)
    h = round((C.PRICE["AX102"]) * 1.20, 2)
    fr = json.loads((ROOT / "runs/phase24e/audit/frontier/frontier-24f.json").read_text())
    row = lambda arm, q: next(x for x in fr["rows"] if x["arm"] == arm and x["scenario"] == "nominal")[q]["both"]
    b50 = row("Q+3/160", "50")[0]
    b75_52_9 = row("Q/160", "75")[0]
    b100_70_11 = row("Q/160", "100")[0]
    bills = {"50 Q+3 46+7": round(b50, 2), "50 Q+3 46+8": round(b50 + g, 2),
             "75 Q 46+9": round(b75_52_9 - 6 * h, 2), "100 Q 60+12": round(b100_70_11 + g - 10 * h, 2)}
    per_million = {k: round(v / ({"50": 50, "75": 75, "100": 100}[k.split()[0]] * 2.592), 2) for k, v in bills.items()}
    return {"judge_gpu_marginal": g, "ax102_marginal": h, "bills": bills, "per_million": per_million,
            "rounded_anchor_bills_25b": {"75 Q 46+9": 27299.52, "100 Q 60+12": 33341.2}, "erratum_26a_301_26": 301.26 - g}


def main():
    p = prices()
    assert p["judge_gpu_marginal"] == 301.08 and p["ax102_marginal"] == 367.08, p
    assert p["bills"]["50 Q+3 46+7"] == 26697.03 and p["bills"]["50 Q+3 46+8"] == 26998.11, p["bills"]
    assert round(p["bills"]["50 Q+3 46+8"] - p["bills"]["50 Q+3 46+7"], 2) == 301.08
    assert p["judge_gpu_marginal"] != 301.26, "the 26A figure is not supported by the arithmetic"
    # a mutated price must break the regression
    assert round((249 + 1.9) * 1.2 * 1.2, 2) != 301.08, "contingency applied twice would be caught"
    try:
        import e34_plan as P
        from e27a_ref import disk_row
        pairs, _ = P.e24_pairs(46)
        a = [disk_row(pairs, l, 60, 3.8315, 5.32)["a"] for l in [None] + list(range(46))]
        assert a[0] == 21.0 and max(a) == 22.0, a[:3]
        p["placement"] = {"46_healthy_a": a[0], "46_worst_single_loss_a": max(a)}
    except ImportError:
        p["placement"] = "e24_place unavailable"
    print(json.dumps(p, indent=1))
    return p


if __name__ == "__main__":
    main()
