"""28E registered ladder (REGISTRY-28E.md, docs/registry-28e.json "ladder"): full verification of the highest
static-eligible grid point on each fleet, on the conservative replicated D inputs (no job-3 candidate qualified).

Stages per point, in order, stopping at the first failure (then the next lower static-eligible point is tried):
  screen  E56 one-second exclusion at the centre and upper tick, C0 healthy and lost 0/10/23 plus the fleet's static
          worst loss, seeds 49101-05 (python/e28e_burst.py, whose reproduction of the original E56 is in burst.json);
          standalone judge guard (25A J1, queue25a.guard at depth 160, full transfer, cache .40) for the billed judges
  band    the 205-cell guard band in every state (python/e28e_coverage.cells_for: judges all / one down, historical /
          matched, C0 healthy and the losses), pass = 205/205 in every state

  e28e_ladder.py screen OUT.json | band Q HOSTS BILLED OUTDIR      (WSL; E31_POOL workers)
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def screen(out):
    import e28e_burst as B
    import e66_capacity as C
    from multiprocessing import Pool
    import queue25a as QA
    fleet = json.loads((ROOT / "runs/phase28e/fleet.json").read_text())
    mb = fleet["inputs"]["first_wave_MB"]
    res = {"inputs": fleet["inputs"], "points": {}}
    t0 = time.time()
    for fl, H, G in (("48+10", 48, 10), ("50+12", 50, 12)):
        elig = sorted((int(q) for q, v in fleet["ladder"][fl].items() if v["static_pass"]), reverse=True)
        for q in elig:
            lam = 2 * q * .6
            worst = C.disk(H, q, mb, C.REPAIR_Q3)["worst_loss"]
            states = [("C0", None)] + [("C0", x) for x in sorted({0, 10, 23, worst})]
            e56 = {"center": B.state_rows(mb, round(lam, 4), H, states), "upper": B.state_rows(mb, round(lam + 1, 4), H, states)}
            e56_ok = all(v["excluding"] == 0 for t in e56.values() for v in t.values())
            with Pool(2) as pool:
                memo = QA.Memo(pool)
                ok, fail, cells = QA.guard(memo, 160, "full", lam, G, 0.40)
            pt = {"q": q, "fleet": fl, "static_worst_loss": worst, "e56_pass": e56_ok,
                  "e56": {t: {s: {"excluding": v["excluding"], "late_lower_bounds": [r["late_lower_bound"] for r in v["seeds"]],
                                  "p99_limit": v["seeds"][0]["p99_limit"]} for s, v in e56[t].items()} for t in e56},
                  "judge_guard": {"center": lam, "billed": G, "passes": ok, "first_fail": fail, "cells": len(cells),
                                  "max_p99_ms": max(c[2] for c in cells)}}
            pt["screen_pass"] = e56_ok and ok
            res["points"][f"{q} {fl}"] = pt
            print(q, fl, "E56", e56_ok, "judge", ok, round(pt["judge_guard"]["max_p99_ms"], 1), round(time.time() - t0), flush=True)
            if pt["screen_pass"]:
                break
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


def screen_point(q, H, G, out, inputs=None):
    """28F: the same necessary screens for one named point (the original-goal check at 50 q/s on 46+8)."""
    import e28e_burst as B
    import e66_capacity as C
    from multiprocessing import Pool
    import queue25a as QA
    q, H, G = int(q), int(H), int(G)
    a1 = json.loads(Path(inputs or ROOT / "runs/phase28e/a1-replication.json").read_text())["frontier_inputs"]
    mb = a1["first_wave_MB"]
    lam = 2 * q * .6
    worst = C.disk(H, q, mb, C.REPAIR_Q3)["worst_loss"]
    states = [("C0", None)] + [("C0", x) for x in sorted({0, 10, 23, worst})]
    e56 = {"center": B.state_rows(mb, round(lam, 4), H, states), "upper": B.state_rows(mb, round(lam + 1, 4), H, states)}
    with Pool(2) as pool:
        memo = QA.Memo(pool)
        ok, fail, cells = QA.guard(memo, 160, "full", lam, G, 0.40)
    pt = {"q": q, "fleet": f"{H}+{G}", "inputs": a1, "static_worst_loss": worst,
          "e56_pass": all(v["excluding"] == 0 for t in e56.values() for v in t.values()),
          "e56": {t: {s: {"excluding": v["excluding"], "late_lower_bounds": [r["late_lower_bound"] for r in v["seeds"]],
                          "p99_limit": v["seeds"][0]["p99_limit"]} for s, v in e56[t].items()} for t in e56},
          "judge_guard": {"center": lam, "billed": G, "passes": ok, "first_fail": fail, "cells": len(cells), "max_p99_ms": max(c[2] for c in cells)}}
    pt["screen_pass"] = pt["e56_pass"] and ok
    Path(out).write_text(json.dumps(pt, indent=1) + "\n", newline="\n")
    print(q, H, G, "E56", pt["e56_pass"], "judge", ok, round(pt["judge_guard"]["max_p99_ms"], 1), flush=True)
    return pt["screen_pass"]


def band(q, H, G, outdir, inputs=None):
    import e28e_coverage as V
    V.main(str(inputs or ROOT / "runs/phase28e/a1-replication.json"), outdir, q, H, G)


if __name__ == "__main__":
    if sys.argv[1] == "screen":
        screen(sys.argv[2])
    elif sys.argv[1] == "screen-point":
        sys.exit(0 if screen_point(*sys.argv[2:7]) else 3)
    elif sys.argv[1] == "band":
        band(*sys.argv[2:7])
    else:
        raise SystemExit(__doc__)
