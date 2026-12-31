"""28H checks with negative mutations (stdlib; reads committed aggregates): each validator accepts the committed value
and refuses a corrupted price anchor, a missing outage, the wrong population, an omitted repair, wrong units, a dropped
failing cell, a malformed active-judge field, a pass claimed on an incomplete band and a doubled attribution count; the
summary is recomputed from the committed outputs."""
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e28h_checks as K  # noqa: E402
import e71_grid as G  # noqa: E402

P = ROOT / "runs/phase28h"


def main():
    fails = []

    def expect(name, good, bad):
        if not good[0]:
            fails.append(f"{name}: committed value refused ({good[1]})")
        if bad[0]:
            fails.append(f"{name}: mutation accepted")

    G.test()
    expect("price", K.price(G.bill_cents), K.price(lambda H, Gg: G.bill_cents(H, Gg) + (100 if (H, Gg) == (50, 12) else 0)))
    st = json.loads((P / "e71-static.json").read_text())
    r = next(x for x in st["rows"] if (x["q"], x["H"], x["G"]) == (80, 50, 12))
    expect("outage", K.outages(50, r["states"]), K.outages(50, r["states"] - 1))
    pan = json.loads((P / "e72-panel.json").read_text())["states"]
    pr = pan["primary | 75 48 lost 0 seed 49101 upper"]
    expect("population", K.population(pr["n"], pr["suffix"]["N"], pr["suffix"]["allowed"]),
           K.population(pr["n"], pr["all"]["N"], pr["all"]["allowed"]))
    w = json.loads((P / "e73-primary.json").read_text())["seeds"]["49101"]["coupled"]["work"]
    expect("work", K.work_totals(w["parents"], w["first_MB"], w["repair_MB"], w["evidence_MB"]),
           K.work_totals(w["parents"], w["first_MB"], 0.0, w["evidence_MB"]))
    W = json.loads((P / "e71-analytic.json").read_text())["q100"]["W_MB"]
    expect("units", K.units(W), K.units(W / 1.048576))
    cells = [{"label": f"s{i % 4}", "active": 10 - (i // 4) % 2, "seed": 49201 + i % 5, "rate": 90 + i / 20, "passes": True} for i in range(40)]
    expect("band", K.band(cells, 40, 10), K.band(cells[:-1], 40, 10))                       # incomplete band claimed as a pass
    failing = copy.deepcopy(cells)
    failing[7]["passes"] = False
    expect("dropped failing cell", K.band(cells, 40, 10), K.band([c for i, c in enumerate(failing) if i != 7], 40, 10))
    bad = copy.deepcopy(cells)
    bad[3]["active"] = "9"
    expect("active field", K.band(cells, 40, 10), K.band(bad, 40, 10))
    rec = {"jobs13": 222000, "job4": 108000, "rescored13": 30000, "rescored4": 18000, "total": 330000, "rescored": 48000, "digest": 282000}
    expect("responses", K.responses(rec), K.responses(rec | {"job4": 216000, "total": 438000, "digest": 390000}))
    for name in ("e73-band-orig50_hist.json", "e73-band-q75_d32.json"):
        p = P / name
        if p.exists():
            b = json.loads(p.read_text())
            if b.get("pass_all") and not K.band(b["cells"], b["expected_cells"], b["billed"])[0]:
                fails.append(f"{name}: pass_all without a complete valid band")
    rc = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28h_summary.py"), "--check"], capture_output=True, text=True)
    if "summary check ok" not in rc.stdout:
        fails.append("summary: " + (rc.stdout + rc.stderr).strip()[-200:])
    print("ok 28H checks and 9 mutations refused" if not fails else "FAIL " + "; ".join(fails))
    return not fails


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
