"""E38 (26A §1.3-1.4): the priced rows replayed on 25C's C0 schedule (actual E24 placement) from the frozen 25B traces.

Screening seeds 38201-38205, confirmation 38301-38305, common random numbers across policies, 1,800 s burst arrivals,
the first 10% excluded from percentiles, 40 repairs (REP proxy), C0 = alternating banks with redirection for a lost host.
Gates: judge-stage and integrated p99 < 250 ms, through-judge p99 <= 1 s, utilizations < 1, no growth (e34_replay.cell).

  e38_replay.py run TRACES OUT PLAN       PLAN: panel | gpu | guard:NAME
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREEN, CONFIRM = (38201, 38202, 38203, 38204, 38205), (38301, 38302, 38303, 38304, 38305)
A_W = 16.056426476302406


def specs(traces, plan):
    import e31_replay as ER
    T = ER._traces(traces)
    mA = A_W / T["joined_mean_1000"]["R"]
    b3 = {"traces": traces, "arm": "U", "rep": "Q3", "rate": 60.0, "billed": 7, "cache": 0.40, "smt": 1.31, "schedule": "C0",
          "transfer": "full", "scenario": "C"}
    bq = b3 | {"arm": "UQ", "rep": "Q"}
    out = []
    if plan == "panel":
        for sd in SCREEN:
            out += [b3 | {"hosts": 46, "seed": sd, "label": "46+7 healthy g1"},                                # A05
                    b3 | {"hosts": 46, "seed": sd, "g": 1.24, "label": "46+7 healthy g1.24"},
                    b3 | {"hosts": 48, "seed": sd, "mult": mA, "scenario": "A", "label": "48+7 healthy A"}]
            for billed in (7, 8):
                for lost in (0, 23, 10):                     # hottest of bank 0, hottest of bank 1, a light host (25B naming)
                    out.append(b3 | {"hosts": 46, "seed": sd, "billed": billed, "lost": lost, "label": f"46+{billed} lost {lost}"})
            out += [bq | {"hosts": 46, "seed": sd, "rate": 90.0, "billed": 9, "label": "75 Q 46+9"},
                    bq | {"hosts": 60, "seed": sd, "rate": 120.0, "billed": 12, "label": "100 Q 60+12"}]
            # center-only sensitivities on healthy 46+7: cache 30% / 0% (more misses), repairs 0 / 80
            out += [b3 | {"hosts": 46, "seed": sd, "rate": 70.0, "cache": 0.30, "label": "46+7 cache30"},
                    b3 | {"hosts": 46, "seed": sd, "rate": 100.0, "cache": 0.0, "label": "46+7 cache0"},
                    b3 | {"hosts": 46, "seed": sd, "r": 0, "label": "46+7 repairs0"},
                    b3 | {"hosts": 46, "seed": sd, "r": 80, "label": "46+7 repairs80"},
                    b3 | {"hosts": 46, "seed": sd, "smt": 1.0, "label": "46+7 smt1.0"},
                    b3 | {"hosts": 46, "seed": sd, "smt": 1.15, "label": "46+7 smt1.15"}]
    elif plan == "gpu":
        for gf in (0.60, 0.70, 0.80, 0.90, 1.00, 1.10, 1.20):
            for sd in SCREEN:
                for tr in ("full", "none"):
                    for billed in (6, 7, 8):
                        out.append(b3 | {"hosts": 46, "seed": sd, "billed": billed, "gpu_factor": gf, "transfer": tr,
                                         "label": f"50 {tr} gf{gf} b{billed}"})
                    out.append(bq | {"hosts": 46, "seed": sd, "rate": 90.0, "billed": 9, "gpu_factor": gf, "transfer": tr, "label": f"75 {tr} gf{gf} b9"})
                    out.append(bq | {"hosts": 60, "seed": sd, "rate": 120.0, "billed": 12, "gpu_factor": gf, "transfer": tr, "label": f"100 {tr} gf{gf} b12"})
    elif plan == "gsweep":                      # g break-even on healthy 46+7 at SMT 1.31 and 1.15, and 46+8 hottest lost
        for g in (1.24, 1.27, 1.30, 1.33, 1.36, 1.40, 1.45):
            for sd in SCREEN:
                out += [b3 | {"hosts": 46, "seed": sd, "g": g, "label": f"46+7 g{g} smt1.31"},
                        b3 | {"hosts": 46, "seed": sd, "g": g, "smt": 1.15, "label": f"46+7 g{g} smt1.15"},
                        b3 | {"hosts": 46, "seed": sd, "g": g, "billed": 8, "lost": 0, "label": f"46+8 lost0 g{g} smt1.31"}]
    elif plan == "gloss":                       # g break-even with the hottest first-bank owner lost (8 judges), SMT 1.31 / 1.15
        for g in (1.05, 1.10, 1.15, 1.20):
            for sd in SCREEN:
                out += [b3 | {"hosts": 46, "seed": sd, "g": g, "billed": 8, "lost": 0, "label": f"46+8 lost0 g{g} smt1.31"},
                        b3 | {"hosts": 46, "seed": sd, "g": g, "smt": 1.15, "label": f"46+7 g{g} smt1.15"}]
    elif plan == "e40load":                     # E40 completion contacts charged as full repairs: 40 + 8 (8x8) or 40 + 64 (64x1)
        for r in (48, 104):
            for sd in SCREEN:
                out += [b3 | {"hosts": 46, "seed": sd, "r": r, "label": f"46+7 repairs{r}"},
                        b3 | {"hosts": 46, "seed": sd, "r": r, "billed": 8, "lost": 0, "label": f"46+8 lost0 repairs{r}"},
                        b3 | {"hosts": 48, "seed": sd, "r": r, "label": f"48+7 repairs{r}"}]
    elif plan.startswith("guard:"):
        name = plan.split(":", 1)[1]
        base = {"46+7": b3 | {"hosts": 46}, "46+8-lost0": b3 | {"hosts": 46, "billed": 8, "lost": 0}}[name]
        for i in range(41):
            for sd in CONFIRM:
                out.append(base | {"seed": sd, "rate": round(59 + i * 0.05, 4), "label": f"guard {name}"})
    return out


def run(traces, out, plan):
    from multiprocessing import Pool
    import e34_replay as E
    todo = specs(traces, plan)
    with Pool(int(__import__("os").environ.get("E31_POOL", "4"))) as pool:
        res = pool.map(E.cell, todo, chunksize=1)
    Path(out).write_text(json.dumps({"plan": plan, "cells": res}, indent=1))
    from collections import defaultdict
    g = defaultdict(list)
    for c in res:
        g[c["label"]].append(c)
    for lab, cs in g.items():
        print(f"{lab:28s} pass {sum(c['passes'] for c in cs)}/{len(cs)} worst p99 {max(c['p99'] for c in cs):9.1f} judge {max(c['judge_p99'] for c in cs):7.1f} "
              f"util {max(c['max_host_util'] for c in cs):.4f} rhoG {max(c['rho_gpu'] for c in cs):.3f}", flush=True)


if __name__ == "__main__":
    {"run": run}[sys.argv[1]](*sys.argv[2:])
