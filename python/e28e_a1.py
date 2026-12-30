"""28E: the registered A1 replication predicate for D (docs/registry-28d-a1.json), keyed by each job's arm manifest, and
the conservative frontier inputs over both complete jobs. Never fills an absent arm with an old observation.

  e28e_a1.py A1_E65.json OUT.json       (job 1 = runs/phase28d/e65/e65.json)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = {"paid": .85, "read": 1.00, "p99": 1.10}


def need(c, msg):
    if not c:
        raise ValueError(msg)


def job_checks(r, arms, design, name):
    """Gates of one job for D vs B, from its own cohorts; the arm manifest must match the design."""
    need(sorted(arms) == sorted({m for row in design["measure"] for m in row}), f"{name}: arm manifest vs design")
    need("D" in arms and "B" in arms, f"{name}: D and B required")
    out = {"invalid": r["invalid"], "violations": r["correctness"]["violations"], "cohorts": {}}
    for co in ("measure", "load"):
        g = r["cohorts"][co]
        need("D" in g and "ratio" in g["D"], f"{name}: no D ratio in {co}")
        blocks = g["blocks"]
        need(len(blocks) == len(design[co]), f"{name}: {co} block count")
        lower = sum(b["ratios"]["D"]["paid"] < 1 for b in blocks)
        rt = g["D"]["ratio"]
        out["cohorts"][co] = {"ratio": rt, "blocks": len(blocks), "lower_paid_blocks": lower,
                              "abs_D_MB": g["D"]["absolute"]["read"], "abs_B_MB": g["B"]["absolute"]["read"],
                              "checks": {f"{k}_le_{v}": rt[k] <= v for k, v in GATE.items()},
                              "block_ratios": [{k: b["ratios"]["D"][k] for k in ("paid", "process", "read", "p99")} for b in blocks]}
    return out


def main(a1_path, out):
    reg = json.loads((ROOT / "docs/registry-28d-a1.json").read_text())
    j1 = json.loads((ROOT / "runs/phase28d/e65/e65.json").read_text())
    j2 = json.loads(Path(a1_path).read_text())
    d1 = json.loads((ROOT / "docs/registry-28d.json").read_text())["E65"]
    c1 = job_checks(j1, d1["arms"], d1["design"], "job 1")
    c2 = job_checks(j2, reg["E65"]["arms"], reg["E65"]["design"], "job 2 (A1)")
    need(sum(len(reg["E65"]["design"][co]) * 2 for co in ("measure", "load")) == 14, "A1 cell count")
    need(j2["correctness"]["responses"] == 18000, f"A1 responses {j2['correctness']['responses']}")
    gates_both = all(all(c["cohorts"][co]["checks"].values()) and c["violations"] == 0 and not c["invalid"] for c in (c1, c2) for co in ("measure", "load"))
    blocks_ok = c2["cohorts"]["measure"]["lower_paid_blocks"] >= reg["gates"]["blocks_lower_cpu_min"]["measure"] and \
        c2["cohorts"]["load"]["lower_paid_blocks"] >= reg["gates"]["blocks_lower_cpu_min"]["load"]
    # job 1's original ten-block rule for the CPU-only survivor (no block-count condition was registered for it)
    orig = j1["gates"]["D"]["cpu_survivor"]
    mb = {f"{j} {co}": c["cohorts"][co]["abs_D_MB"] for j, c in (("job1", c1), ("job2", c2)) for co in ("measure", "load")}
    pr = {f"{j} {co}": c["cohorts"][co]["ratio"]["process"] for j, c in (("job1", c1), ("job2", c2)) for co in ("measure", "load")}
    res = {"job1": c1, "job2": c2, "job1_original_cpu_survivor": orig, "gates_both_jobs": gates_both, "replication_blocks_ok": blocks_ok,
           "replicated": bool(gates_both and blocks_ok and orig),
           "frontier_inputs": {"first_wave_MB": max(mb.values()), "MB_source": max(mb, key=mb.get), "process_ratio": max(pr.values()),
                               "ratio_source": max(pr, key=pr.get), "all_MB": mb, "all_process_ratios": pr,
                               "note": "process ratio applies to the U first-wave arm term only (not policy, analysis, judge or repairs)"}}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("gates_both_jobs", "replication_blocks_ok", "replicated", "frontier_inputs")}, indent=1))
    for j, c in (("job1", c1), ("job2", c2)):
        for co, v in c["cohorts"].items():
            print(j, co, {k: round(x, 9) for k, x in v["ratio"].items() if k in ("paid", "process", "read", "p99")}, "lower paid blocks", v["lower_paid_blocks"], "/", v["blocks"])
    return res


if __name__ == "__main__":
    main(*sys.argv[1:3])
