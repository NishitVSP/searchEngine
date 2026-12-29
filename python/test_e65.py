"""28D E65 accounting fixtures (standard library): the frozen design, within-block ratios, the gates, and negative
mutations (wrong resolved mode, fake zero reads, missing cell, swapped modes, a mismatched capture)."""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e65_account as A  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def synth(read_ratio=None, cpu_ratio=None):
    des = A.design()
    meta = {"design": des, "common": {"measure": {"common_ms": .4}, "load": {"common_ms": .4}}}
    read_ratio = read_ratio or {"B": 1, "C": .95, "R": .8, "D": .85, "F": .7}
    cpu_ratio = cpu_ratio or {"B": 1, "C": 1, "R": 1.02, "D": .9, "F": .92}
    cells, audits = {}, {}
    for co in ("measure", "load"):
        n = A.SIZE[co]
        for j, row in enumerate(des[co], 1):
            for m in row:
                cells[f"{co}-{j}-{m}"] = {"cohort": co, "arm": m, "block": j, "requests": n, "finished": True, "marks": 1,
                                          "cap": A.MAXMEM, "rc": 0, "unproven": 0, "bypass": 0, "errors": 0, "missing": 0, "oom": 0,
                                          "swap": 0, "ready": {"reuse": True, "engine": "u", "ready": True, "route_model": None, "generation": "g"},
                                          "generation": "g", "fallback": 0, "plan_ok": True, "plan": {"mode": m},
                                          "read_bytes": 3.8e6 * n * read_ratio[m] * (1 + .01 * (j % 3)), "cpu_ns": 9e6 * n * cpu_ratio[m],
                                          "p99_ms": 150.0, "server_p99_ms": 140.0, "req_per_s": 100.0, "retried": 5, "wire_sha256": "a" * 64}
        for m in A.MODES:
            audits[f"audit-{co}-{m}"] = {"requests": n, "hits": 150 * n, "prefix": 10, "mismatches": 0, "retries": 5, "fallback": 0}
    return meta, cells, audits


def test_design_and_gates():
    des = A.design()
    need(len(des["measure"]) == 10 and all(sorted(r) == sorted("BCRDF") for r in des["measure"] + des["load"]), "design rows")
    need(des["load"] == [list(reversed(r)) for r in reversed(des["measure"])], "load = reversed rows, reversed sequences")
    need(des["cells"] == 100, "cell count")
    r = A.evaluate(*synth())
    need(r["correctness"]["violations"] == 0 and not r["invalid"], "clean synthetic run")
    need(abs(r["cohorts"]["measure"]["F"]["ratio"]["read"] - .7) < 1e-9, "paired read ratio")
    need(r["gates"]["F"]["systems_survivor"] and r["gates"]["R"]["systems_survivor"] and not r["gates"]["C"]["systems_survivor"], "systems gates")
    need(r["gates"]["D"]["systems_survivor"] and not r["gates"]["D"]["cpu_survivor"], "cpu gate")
    need(r["blocks_needed"] == 7, "two-thirds rule")


def test_mutations():
    caught = 0
    muts = {
        "wrong resolved mode": lambda m, c, a: c["measure-3-D"].__setitem__("plan_ok", False),
        "fake zero reads": lambda m, c, a: c["load-2-F"].__setitem__("read_bytes", 0),
        "mismatched capture": lambda m, c, a: c["measure-5-C"].__setitem__("wire_sha256", "b" * 64),
        "audit mismatch": lambda m, c, a: a["audit-load-R"].__setitem__("mismatches", 1),
        "retry drift": lambda m, c, a: c["load-7-D"].__setitem__("retried", 6),
        "swapped modes": lambda m, c, a: c["measure-1-F"].__setitem__("arm", "D"),
    }
    for name, mut in muts.items():
        meta, cells, audits = synth()
        mut(meta, cells, audits)
        r = A.evaluate(meta, cells, audits)
        bad = r["invalid"] or r["correctness"]["violations"]
        need(bad and not any(g["systems_survivor"] for g in r["gates"].values()), f"mutation not caught: {name}")
        caught += 1
    meta, cells, audits = synth()
    del cells["load-10-B"]
    try:
        A.evaluate(meta, cells, audits)
        raise AssertionError("missing cell accepted")
    except (ValueError, KeyError):
        caught += 1
    return caught


if __name__ == "__main__":
    test_design_and_gates()
    print(f"ok (design, ratios, gates; {test_mutations()} mutations refused)")
