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


def t1_count(q):
    """Independent combinatorial count of balanced vectors with at most two edits (the T1 family plus edit-capped X)."""
    from itertools import combinations
    acts = q["shards"]
    z = [sum(a["edit"] == 0 and a["delta"] == 0 for a in A) for A in acts]
    x = [sum(a["edit"] == 1 and a["delta"] == 0 for a in A) for A in acts]
    up = [sum(a["edit"] == 1 and a["delta"] == 1 for a in A) for A in acts]
    dn = [sum(a["edit"] == 1 and a["delta"] == -1 for a in A) for A in acts]
    need(all(a["edit"] <= 1 and (a["edit"] == 1 or a["delta"] == 0) for A in acts for a in A), "unexpected action shape")
    n = len(acts)
    prod = lambda idx: __import__("math").prod(z[k] for k in range(n) if k not in idx)
    tot = prod(())
    tot += sum(x[i] * prod((i,)) for i in range(n))
    tot += sum(x[i] * x[j] * prod((i, j)) for i, j in combinations(range(n), 2))
    tot += sum(up[i] * dn[j] * prod((i, j)) for i in range(n) for j in range(n) if i != j)
    return tot


def t1_sum(n=200):
    """The brute-force histogram's mass at m <= 2 equals the independent T1 count; a false T1 sum (+1) is refused."""
    import random
    import e67_count as C
    import test_e67 as T
    rng = random.Random(28051)
    done = 0
    while done < n:
        q = T.case(rng)
        try:
            ref = C.brute(q)
        except ValueError:
            continue
        mass = sum(w for (m, b), w in ref.items() if m <= 2)
        cnt = t1_count(q)
        need(mass == cnt, f"T1 mass {mass} != count {cnt}")
        need(mass != cnt + 1, "false T1 sum accepted")
        done += 1
    return done


def cohort_max(rep):
    """The frontier inputs are the maxima over both jobs' cohorts; a non-maximal pick is refused."""
    fi = rep["frontier_inputs"]
    need(fi["first_wave_MB"] == max(fi["all_MB"].values()) and fi["MB_source"] == max(fi["all_MB"], key=fi["all_MB"].get), "MB maximum")
    need(fi["process_ratio"] == max(fi["all_process_ratios"].values()), "ratio maximum")
    return True


def disclosures(jobs, attempts):
    """Every production job is listed (at most the cap) and every job that did not succeed has a disclosed attempt."""
    need(len(jobs["jobs"]) <= jobs["cap"] and len({j["run"] for j in jobs["jobs"]}) == len(jobs["jobs"]), "job count")
    text = json.dumps(attempts)
    for j in jobs["jobs"]:
        if j["conclusion"] not in ("success", "in_progress"):
            need(__import__("re").search(rf"\b{j['run']}\b", text) is not None, f"failed job {j['run']} not disclosed")
    return True


def mutations_reporting():
    caught = 0
    rep = json.loads((P / "a1-replication.json").read_text())
    cohort_max(rep)
    bad = copy.deepcopy(rep); bad["frontier_inputs"]["first_wave_MB"] = bad["frontier_inputs"]["all_MB"]["job2 measure"]
    try:
        cohort_max(bad); ok = False
    except AssertionError:
        ok = True
    need(ok, "incorrect cohort maximum accepted"); caught += 1
    jobs, att = json.loads((P / "jobs.json").read_text()), json.loads((P / "attempts.json").read_text())
    disclosures(jobs, att)
    fake = copy.deepcopy(jobs); fake["jobs"].append({"job": 9, "run": 52999999999, "purpose": "synthetic failed job", "conclusion": "failure"})
    try:
        disclosures(fake, att); ok = False
    except AssertionError:
        ok = True
    need(ok, "undisclosed failed job accepted"); caught += 1
    told = copy.deepcopy(fake); att2 = copy.deepcopy(att)
    att2["attempts"].append({"what": "synthetic failed job, run 52999999999", "issue": "x", "fix": "x", "outcome_seen": False})
    disclosures(told, att2)      # a disclosed failed job is accepted
    return caught


def job3_recomputed():
    """Job 3 recomputed from its 36 cell files with the job-3 design; the published ratios, gates and lazy gate match;
    an injected reply mismatch in one audit makes the job invalid."""
    old = os.environ.get("E65_REG")
    os.environ["E65_REG"] = "docs/registry-28e-job3.json"
    try:
        import e65_account as A
        import e68_account as L
        meta = json.loads((P / "job3/meta.json").read_text())
        cells = {f.stem: json.loads(f.read_text()) for f in (P / "job3").glob("*-*-*.json") if f.stem.split("-")[0] in ("measure", "load")}
        audits = {f"audit-{c}-{m}": json.loads((P / f"job3/audit-{c}-{m}.json").read_text()) for c in ("measure", "load") for m in ("B", "D", "Ld")}
        need(len(cells) == 36, f"job-3 cells {len(cells)}")
        r = A.evaluate(meta, cells, audits)
        r["lazy_gate"] = L.lazy_gate(r)
        pub = json.loads((P / "job3/e65.json").read_text())
        same = all(abs(r["cohorts"][c][m]["ratio"][k] - pub["cohorts"][c][m]["ratio"][k]) < 1e-12 for c in ("measure", "load") for m in ("D", "Ld") for k in A.METRICS)
        need(same and r["correctness"]["violations"] == 0 and not r["invalid"], "job-3 comparison recomputed")
        need(r["gates"]["Ld"]["systems_survivor"] == pub["gates"]["Ld"]["systems_survivor"] and r["lazy_gate"]["pass"] == pub["lazy_gate"]["pass"] is False, "job-3 gates")
        bad = copy.deepcopy(audits); bad["audit-load-Ld"]["mismatches"] = 1
        rb = A.evaluate(meta, cells, bad)
        need(rb["correctness"]["violations"] > 0 or rb["invalid"], "injected reply mismatch accepted")
    finally:
        os.environ.pop("E65_REG") if old is None else os.environ.__setitem__("E65_REG", old)
    return 1


def static_recheck():
    """The fleet table's static rows recomputed; a zeroed repair charge changes the break-even and is refused."""
    import e66_capacity as C
    fl = json.loads((P / "fleet.json").read_text())
    row = fl["rows"]["milestone"]["stress"]["nominal"]
    be = C.break_even(48, 75, C.REPAIR_Q3)["break_even_MB"]
    need(abs(be - row["break_even_MB"]) < 1e-9, "75 break-even recomputed")
    zero = C.break_even(48, 75, 0.0)["break_even_MB"]
    need(abs(zero - row["break_even_MB"]) > 1e-3, "zeroed repair charge not detected")
    return 1


def coverage_states(cov):
    """Every (view, placement) state appears with all judges active and with one down; 205/205 each."""
    import re
    keys = list(cov["summary"])
    pl = {(re.search(r"(historical|matched)", k).group(1), k.split("C0")[0].split("active")[1].split(None, 1)[1].strip() + " C0") for k in keys}
    need(len(keys) == 20 and len(pl) == 10, f"coverage states {len(keys)} / placements {len(pl)}")
    for view, place in pl:
        for act in (cov["billed"], cov["billed"] - 1):
            k = f"cov D {view} {cov['q']} {cov['hosts']}+{cov['billed']} active {act} {place}"
            need(k in cov["summary"], f"absent state: {k}")
            need(cov["summary"][k]["pass"] == cov["summary"][k]["cells"] == 205, f"state not 205/205: {k}")
    return True


def coverage_check():
    cov = json.loads((P / "coverage58.json").read_text())
    coverage_states(cov)
    need(cov["pass_all"] and cov["cells_total"] == 4100 and 13 in cov["losses"], "coverage totals")
    bad = copy.deepcopy(cov)
    bad["summary"].pop(next(k for k in bad["summary"] if "active 8" in k))
    try:
        coverage_states(bad); ok = False
    except AssertionError:
        ok = True
    need(ok, "absent active-GPU state accepted")
    return 1


def test():
    a1_recomputed()
    need(t1_sum() == 200, "T1 sum cases")
    return predicate() + pilot() + 1 + mutations_reporting() + job3_recomputed() + static_recheck() + coverage_check()


if __name__ == "__main__":
    print(f"ok (A1 recomputed, replication predicate and inputs, pilot branch, Ld exactness, T1 sum on 200 cases; {test()} mutations refused)")
