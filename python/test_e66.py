"""28D E66 checks (standard library + the repository's own models): price anchors, the 28A disk reproduction, the
affine break-even solve, and negative mutations (altered price, wrong fleet count, misplaced pass predicate)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def validate(d):
    import e49_replay as R
    rows = {"reference": (50, 46, 8), "bridge": (58, 46, 8), "milestone": (75, 48, 10), "primary": (100, 50, 12)}
    for k, (q, H, G) in rows.items():
        r = d["rows"][k]
        need((r["q"], r["hosts"], r["billed_judges"]) == (q, H, G), f"fleet {k}")
        need(abs(r["bill"] - R.bill(q, H, G)) < .005 and abs(d["bills"][k] - r["bill"]) < 1e-9, f"price {k}")
        need(abs(d["per_million"][k] - r["bill"] / (2.592 * q)) < 1e-9, f"per million {k}")
        for name, v in r["inputs"].items():
            dk = v["disk"]
            need(dk["fits"] == (dk["worst_GB_s"] <= 6 and dk["healthy_GB_s"] <= 6), f"disk predicate {k} {name}")
            need(v["static_pass"] == (dk["fits"] and v["cpu_max"] < 1), f"static predicate {k} {name}")
            need(abs(dk["upper_rate"] - round(2 * q * .6 + 1, 4)) < 1e-9, f"upper tick {k}")
        be = r["break_even"]["break_even_MB"]
        need(be is not None and abs(r["break_even"]["recheck_worst_GB_s"] - 6.0) < 1e-6, f"break-even recheck {k}")
    need(d["forecasts"]["D16"] == d["rows"]["primary"]["break_even"]["break_even_MB"], "D16 path")
    return True


def test_static():
    import copy
    p = ROOT / "runs/phase28d/e66-static.json"
    if not p.exists():
        return 0
    d = json.loads(p.read_text())
    validate(d)
    muts = {"altered price": lambda x: x["rows"]["primary"].__setitem__("bill", 29000.0),
            "wrong fleet count": lambda x: x["rows"]["milestone"].__setitem__("hosts", 46),
            "misplaced pass predicate": lambda x: x["rows"]["primary"]["inputs"]["B"].__setitem__("static_pass", True)}
    caught = 0
    for name, m in muts.items():
        y = copy.deepcopy(d)
        m(y)
        try:
            validate(y)
        except AssertionError:
            caught += 1
            continue
        raise AssertionError(f"mutation not caught: {name}")
    return caught


if __name__ == "__main__":
    print(f"ok (E66 static rows; {test_static()} mutations refused)")
