"""28E checks (REGISTRY-28E.md), stdlib only: the A1 comparison recomputed from its committed cell files, the registered
replication predicate and conservative inputs recomputed and compared with runs/phase28e/a1-replication.json, the E68
pilot branch rule recomputed from runs/phase28e/pilot.json, and negative mutations (a dropped block, a raised CPU
ratio, a non-zero pilot mismatch, a zero refill denominator treated as eligible)."""
import copy
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
P = ROOT / "runs/phase28e"


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def a1_recomputed():
    old = os.environ.get("E65_REG")
    os.environ["E65_REG"] = "docs/registry-28d-a1.json"
    import e65_account as A
    meta = json.loads((P / "a1/meta.json").read_text())
    cells = {f.stem: json.loads(f.read_text()) for f in (P / "a1").glob("*-*-[BD].json") if f.stem.split("-")[0] in ("measure", "load")}
    audits = {f"audit-{c}-{m}": json.loads((P / f"a1/audit-{c}-{m}.json").read_text()) for c in ("measure", "load") for m in "BD"}
    need(len(cells) == 14, f"A1 cells {len(cells)}")
    try:
        r = A.evaluate(meta, cells, audits)
    finally:
        os.environ.pop("E65_REG") if old is None else os.environ.__setitem__("E65_REG", old)
    pub = json.loads((P / "a1/e65.json").read_text())
    same = all(abs(r["cohorts"][c]["D"]["ratio"][k] - pub["cohorts"][c]["D"]["ratio"][k]) < 1e-12 for c in ("measure", "load") for k in A.METRICS)
    need(same and r["correctness"]["violations"] == 0 and not r["invalid"], "A1 comparison recomputed")
    return pub


def predicate():
    import e28e_a1 as Q
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "a1.json"
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            r = Q.main(str(P / "a1/e65.json"), str(out))
        pub = json.loads((P / "a1-replication.json").read_text())
        need(r["replicated"] and pub["replicated"] and r["frontier_inputs"] == pub["frontier_inputs"], "A1 predicate and inputs")
        caught = 0
        j2 = json.loads((P / "a1/e65.json").read_text())
        for name, mut in {"dropped load block": lambda d: d["cohorts"]["load"]["blocks"].pop(),
                          "raised paid ratio": lambda d: d["cohorts"]["measure"]["D"]["ratio"].__setitem__("paid", .86),
                          "one block not lower": lambda d: d["cohorts"]["load"]["blocks"][0]["ratios"]["D"].__setitem__("paid", 1.01)}.items():
            d = copy.deepcopy(j2)
            mut(d)
            f = Path(t) / "m.json"
            f.write_text(json.dumps(d))
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    rr = Q.main(str(f), str(Path(t) / "o.json"))
                ok = not rr["replicated"]
            except ValueError:
                ok = True
            need(ok, f"mutation not caught: {name}")
            caught += 1
    return caught


def pilot_rule(p):
    lazy = p["lazy"]["avoidable_fraction"] >= .15 and sum(p["semantic_mismatches"].values()) == 0 and p["unproven"] == 0
    nf = p["refill_F"]["near_fraction"]
    early = nf is not None and nf >= .30 and p["refill_F"]["requests_with_near_fraction"] >= .10
    arms = ["B", "D", "Ld"] if lazy and not early else (["B", "F", "W", "L"] if lazy and early else (["B", "F", "W"] if early else ["B", "D"]))
    return lazy, early, arms


def pilot():
    p = json.loads((P / "pilot.json").read_text())
    av = sum(p["lazy"]["avoidable"]) / sum(p["lazy"]["inits_multi"])
    need(abs(av - p["lazy"]["avoidable_fraction"]) < 1e-12, "avoidable fraction")
    lazy, early, arms = pilot_rule(p)
    need(lazy and not early and arms == p["branch"]["arms"] == ["B", "D", "Ld"], "branch rule")
    reg = json.loads((ROOT / "docs/registry-28e-job3.json").read_text())
    need(reg["E65"]["arms"] == arms, "job-3 arms equal the branch")
    caught = 0
    q = copy.deepcopy(p); q["semantic_mismatches"]["D-trace"] = 1
    need(not pilot_rule(q)[0], "mismatch must block lazy"); caught += 1
    q = copy.deepcopy(p); q["refill_F"]["near_fraction"] = 0.0
    need(not pilot_rule(q)[1], "zero refills must not be eligible"); caught += 1
    ld = json.loads((P / "ld-exactness.json").read_text())
    need(ld["mismatches"]["Ld-plain"] == 0 and ld["mismatches"]["Ld-trace"] == 0 and ld["mismatches"]["Ld-skip"] > 0
         and ld["mismatches"]["Ld-offbyone"] > 0, "Ld exactness and mutants")
    return caught


def test():
    a1_recomputed()
    return predicate() + pilot()


if __name__ == "__main__":
    print(f"ok (A1 recomputed, replication predicate and inputs, pilot branch, Ld exactness; {test()} mutations refused)")
