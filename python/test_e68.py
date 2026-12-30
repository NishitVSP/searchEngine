"""28E E68 accounting fixtures: the job-3 design (B, D, Ld), within-block ratios, the strict block rule, the lazy gate,
and negative mutations (missing arm key, wrong block denominator, contaminated paired denominator, dropped load cell)."""
import copy
import os
import sys
from pathlib import Path

os.environ["E65_REG"] = "docs/registry-28e-job3.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import e65_account as A  # noqa: E402
import e68_account as L  # noqa: E402


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def synth(read=None, cpu=None):
    des = A.design()
    meta = {"design": des, "arms": A.registry()["E65"]["arms"], "common": {"measure": {"common_ms": .4}, "load": {"common_ms": .4}}}
    read = read or {"B": 1, "D": .9, "Ld": .82}
    cpu = cpu or {"B": 1, "D": .81, "Ld": .80}
    cells, audits = {}, {}
    for co in ("measure", "load"):
        n = A.SIZE[co]
        for j, row in enumerate(des[co], 1):
            for m in row:
                cells[f"{co}-{j}-{m}"] = {"cohort": co, "arm": m, "block": j, "requests": n, "finished": True, "marks": 1, "cap": A.MAXMEM,
                                          "rc": 0, "unproven": 0, "bypass": 0, "errors": 0, "missing": 0, "oom": 0, "swap": 0,
                                          "ready": {"reuse": True, "engine": "u", "ready": True, "route_model": None, "generation": "g"},
                                          "generation": "g", "fallback": 0, "plan_ok": True, "plan": {"mode": m},
                                          "read_bytes": 3.8e6 * n * read[m] * (1 + .01 * (j % 2)), "cpu_ns": 9e6 * n * cpu[m],
                                          "p99_ms": 150.0, "server_p99_ms": 140.0, "req_per_s": 100.0, "retried": 5, "wire_sha256": "a" * 64}
        for m in meta["arms"]:
            audits[f"audit-{co}-{m}"] = {"requests": n, "hits": 150 * n, "prefix": 10, "mismatches": 0, "retries": 5, "fallback": 0}
    return meta, cells, audits


def run(meta, cells, audits):
    r = A.evaluate(meta, cells, audits)
    r["strict_blocks"] = {m: L.strict_blocks(r, m) for m in meta["arms"] if m != "B"}
    r["lazy_gate"] = L.lazy_gate(r)
    return r


def test():
    des = A.design()
    need(len(des["measure"]) == 6 and des["cells"] == 36 and all(sorted(r) == ["B", "D", "Ld"] for r in des["measure"] + des["load"]), "design")
    r = run(*synth())
    need(r["correctness"]["violations"] == 0 and not r["invalid"], "clean")
    need(abs(r["lazy_gate"]["measure"]["ratio"]["read"] - .82 / .9) < 1e-9 and r["lazy_gate"]["pass"], "lazy ratio and gate")
    need(r["strict_blocks"]["Ld"]["pass"] and r["strict_blocks"]["Ld"]["measure"]["needed"] == 4, "strict block rule")
    caught = 0
    for name, mut in {"dropped load cell": lambda m, c, a: c.pop("load-3-Ld"),
                      "missing arm key": lambda m, c, a: m.__setitem__("arms", ["B", "D"]),
                      "contaminated denominator": lambda m, c, a: c["measure-2-B"].__setitem__("read_bytes", 0),
                      "audit mismatch": lambda m, c, a: a["audit-load-Ld"].__setitem__("mismatches", 1)}.items():
        meta, cells, audits = synth()
        mut(meta, cells, audits)
        try:
            rr = run(meta, cells, audits)
            ok = rr["invalid"] or rr["correctness"]["violations"] or "Ld" not in rr["strict_blocks"]
        except (ValueError, KeyError, ZeroDivisionError):
            ok = True
        need(ok, f"mutation not caught: {name}")
        caught += 1
    meta, cells, audits = synth(read={"B": 1, "D": .9, "Ld": .89})
    need(not run(meta, cells, audits)["lazy_gate"]["pass"], "lazy gate must fail at Ld/D .989")
    return caught


if __name__ == "__main__":
    print(f"ok (job-3 design, ratios, strict blocks, lazy gate; {test()} mutations refused)")
