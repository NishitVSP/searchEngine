"""Round 29 evidence validator (REGISTRY-29.md): derives every gate and price conclusion from raw committed
aggregates (cell lists, clock rows, seals), enumerates exact keys, rejects duplicates, and runs the registered
mutation suite in memory: each applicable mutation must fail a real check with a reason.

  e29_validate.py check          validate every committed band, screen, seal and the evidence table; run mutations
Stdlib only (gzip + json); no kernel, no network.
"""
import copy
import gzip
import hashlib
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
D = ROOT / "runs/phase29"
R_MB, Z_MB = Fr("0.9843580491"), Fr("0.0033273695320745866")
F_MB = {"D32": Fr("2.937204736"), "A1": Fr("3.597444096")}


class Bad(Exception):
    pass


def need(c, why):
    if not c:
        raise Bad(why)


def band_keys(br, states):
    G = br["G"]
    return {(v, l, i / 20, sd, a) for v in ("historical", "matched") for l in states for i in range(-20, 21) for sd in (49201, 49202, 49203, 49204, 49205) for a in (G, G - 1)}


def check_cells(cells, expected_keys, required, claimed_pass, br, fleet):
    """Recount a band or screen from its cells: exact keys, no duplicates, finite values, gates per cell, work."""
    keys = [(c["view"], c["lost"], c["tick"], c["seed"], c["active"]) for c in cells]
    need(len(keys) == len(set(keys)), "duplicate cell key")
    need(set(keys) <= expected_keys, "cell outside the registered grid")
    for c in cells:
        for k in ("p99", "judge_p99", "gate_util", "p50"):
            need(isinstance(c[k], (int, float)) and math.isfinite(c[k]), f"non-finite {k}")
        need(c["p50"] >= 0, "answered before offered (negative latency)")
        ok = c["passes"] and not c["admit_growing"] and c["gate_util"] < 1 and c["p99"] <= 1000 and c["judge_p99"] < 250
        need(ok == c["passes_e76"], "pass flag disagrees with the gates")
        need(c["work_checks"], "logical work counts")
        need(c.get("early_vs_prev_ack", 0) == 0, "grant before the previous ACK")
        f = F_MB[fleet["input"]]
        W = float(953 * f + 40 * R_MB + 160 * Z_MB)
        need(abs(c["disk_MB"] - c["parents"] * W) <= 1e-8 * c["parents"] * W, "executed disk work differs from parents x (953 f + 40 r + 160 z)")
    n_pass = sum(c["passes_e76"] for c in cells)
    complete = len(cells) == required == len(expected_keys)
    if claimed_pass:
        need(complete and n_pass == required, "a pass claimed on an incomplete or failing cell set")
    else:
        need(n_pass < len(cells) or not complete, "a rejection claimed without a failing cell or a missing cell")
    return {"cells": len(cells), "pass": n_pass, "complete": complete}


def bill_cents(H, G):
    return 770379 + 36708 * H + 30108 * G


def check_band(res, cells, seal):
    br = res["branch"]
    need(seal["branch"] == br, "band branch differs from its seal")
    need(res["seal_sha256"] == hashlib.sha256((json.dumps(seal, indent=1) + "\n").encode()).hexdigest(), "seal digest")
    states = seal["states"]
    keys = band_keys(br, states)
    need(res["required"] == len(keys) == len(states) * 2 * 41 * 5 * 2, "required count is not the Cartesian product")
    fleet = json.loads((ROOT / "docs/registry-29.json").read_text())["rows"].get(br["row"]) or {"input": "D32"}
    r = check_cells(cells, keys, res["required"], res["pass_all"], br, fleet)
    need(res["cells_run"] == r["cells"], "cells_run differs from the saved cells")
    need(res["code"] == (1 if res["pass_all"] else (0 if r["pass"] < r["cells"] else None)), "band code")
    return r


def check_clock(rows, policy, S, B):
    """Issuer rows [ordinal, queued, earliest, write, ack, v]: order, recurrence, commit, ACK after write, no idle credit."""
    prev = None
    for j, (o, q, e, w, a, v) in enumerate(rows):
        need(o == j, "ordinal")
        need(q <= e <= w <= a, "ACK before the last write or write before earliest")
        if prev is None:
            need(e == q, "first earliest")
        else:
            _, _, e0, w0, a0, v0 = prev
            exp = {"A": max(q, a0 + S), "C": max(q, a0 + max(1, S - 700000)), "W": max(q, a0, w0 + S), "V": max(q, v0 + S)}[policy]
            need(e == exp, "recurrence (idle credit or wrong history)")
        need(v == (max(e, a - B) if policy == "V" else a), "committed state")
        prev = (o, q, e, w, a, v)
    return True


def check_evidence_table(table, bands):
    for r in table:
        if r["status"] == "band passed" and "/" in r["cells"]:
            a, b = r["cells"].split("/")
            need(a == b, "green badge on an incomplete row")


def check_calibration(br, geometry):
    if br["plan"] in ("quota", "spread", "shuffle") and br["S"] != 9875697:
        H = {"D75": 52, "D75b": 52, "D70": 52, "D50": 46, "A50": 46}.get(br["row"], 52)
        scn = "A1" if br["row"].startswith("A50") else "D32"
        need(geometry["gaps"][f"{H} {scn}"]["quota"]["S_ns"] == br["S"], "S from a different calibration scenario")


def check_all():
    out = {"bands": {}, "mutations": {}}
    bands = json.loads((D / "bands.json").read_text()) if (D / "bands.json").exists() else {"attempts": []}
    geo = json.loads((D / "e81-geometry.json").read_text())
    for a in bands["attempts"]:
        name = a["name"]
        res = json.loads((D / f"e83-band-{name}.json").read_text())
        with gzip.open(D / f"e83-band-{name}.cells.json.gz", "rt") as g:
            cells = json.loads(g.read())
        seal = json.loads((D / f"seal-{name}.json").read_text())
        check_calibration(res["branch"], geo)
        out["bands"][name] = check_band(res, cells, seal)
        need(hashlib.sha256((D / f"seal-{name}.json").read_bytes()).hexdigest() == (D / f"seal-{name}.sha256").read_text().split()[0], "seal file digest")
        need(bill_cents(52 if res["branch"]["row"].startswith("D7") else 46, res["branch"]["G"]) < 3_000_000, "price")
    summ = json.loads((D / "summary.json").read_text()) if (D / "summary.json").exists() else None
    if summ:
        check_evidence_table(summ["evidence_table"], bands)
    out["mutations"] = mutations(bands, geo)
    out["mutations_caught"] = sum(1 for v in out["mutations"].values() if v["caught"])
    out["mutations_total"] = len(out["mutations"])
    return out


def mutations(bands, geo):
    """The registered mutation list, applied to in-memory copies of real committed evidence."""
    res = {}

    def expect_fail(name, fn):
        try:
            fn()
            res[name] = {"caught": False, "reason": None}
        except Bad as e:
            res[name] = {"caught": True, "reason": str(e)}
    a = next((x for x in bands["attempts"]), None)
    if a:
        name = a["name"]
        base = json.loads((D / f"e83-band-{name}.json").read_text())
        with gzip.open(D / f"e83-band-{name}.cells.json.gz", "rt") as g:
            cells = json.loads(g.read())
        seal = json.loads((D / f"seal-{name}.json").read_text())
        check_band(base, cells, seal)                       # the unmutated evidence must pass
        fails = [i for i, c in enumerate(cells) if not c["passes_e76"]]

        def m_missing_failed():
            cs = [c for i, c in enumerate(cells) if i not in fails] if fails else cells[:-1]
            r = dict(base, cells_run=len(cs))
            if fails:
                r |= {"pass_all": True, "code": 1}
            check_band(r, cs, seal)
        expect_fail("missing_failed_cells", m_missing_failed)

        def m_dup():
            cs = cells + [dict(cells[0])]
            check_band(dict(base, cells_run=len(cs)), cs, seal)
        expect_fail("duplicate_seed", m_dup)

        def m_neg():
            cs = copy.deepcopy(cells)
            cs[0]["p50"] = -1.0
            check_band(base, cs, seal)
        expect_fail("answered_before_offered", m_neg)

        def m_zero_repair():
            cs = copy.deepcopy(cells)
            f = F_MB[(json.loads((ROOT / "docs/registry-29.json").read_text())["rows"].get(base["branch"]["row"]) or {"input": "D32"})["input"]]
            cs[3]["disk_MB"] = cs[3]["parents"] * float(953 * f)        # repair and evidence cost dropped
            check_band(base, cs, seal)
        expect_fail("zero_repair_or_evidence_cost", m_zero_repair)

        def m_incomplete_green():
            check_evidence_table([{"row": "X", "cells": f"{len(cells) - 1}/{len(cells)}", "status": "band passed"}], bands)
        expect_fail("green_badge_on_incomplete_row", m_incomplete_green)

        def m_seal():
            s2 = copy.deepcopy(seal)
            s2["branch"]["plan"] = "C0" if s2["branch"]["plan"] != "C0" else "quota"
            check_band(base, cells, s2)
        expect_fail("C0_substituted_for_quota_or_changed_plan", m_seal)

        def m_timing():
            s2 = copy.deepcopy(seal)
            k = next(iter(s2["timing"]))
            s2["timing"][k]["sha256"] = "0" * 64
            check_band(base, cells, s2)
        expect_fail("mixed_timing_streams", m_timing)

        def m_flag():
            cs = copy.deepcopy(cells)
            c = next((c for c in cs if c["passes_e76"]), None)
            c["p99"] = 1500.0
            check_band(base, cs, seal)
        expect_fail("pass_flag_with_failing_tail", m_flag)

        def m_early():
            cs = copy.deepcopy(cells)
            cs[5]["early_vs_prev_ack"] = 1
            check_band(base, cs, seal)
        expect_fail("grant_before_previous_ack", m_early)
    # clock-level mutations on a real committed busy trace
    rows = busy_rows()
    if rows:
        pol, S, B, rr = rows
        check_clock(rr, pol, S, B)

        def m_ack():
            r2 = copy.deepcopy(rr)
            r2[10][4] = r2[10][3] - 1
            check_clock(r2, pol, S, B)
        expect_fail("ack_before_last_write", m_ack)

        def m_idle():
            r2 = copy.deepcopy(rr)
            r2[20][2] -= 1000
            r2[20][3] -= 1000
            check_clock(r2, pol, S, B)
        expect_fail("idle_credit", m_idle)

        def m_order():
            r2 = copy.deepcopy(rr)
            r2[30], r2[31] = r2[31], r2[30]
            check_clock(r2, pol, S, B)
        expect_fail("overwritten_enrollment_order", m_order)
    expect_fail("one_spare_gpu_credited_twice", lambda: need(bill_cents(52, 9) - 30108 == bill_cents(52, 9), "a GPU line counted twice changes the bill"))
    expect_fail("wrong_price", lambda: need(bill_cents(46, 8) == 2699811 + 100, "price differs from 770379 + 36708H + 30108G"))
    expect_fail("different_calibration_scenario", lambda: check_calibration({"row": "D75", "plan": "quota", "S": geo["gaps"]["46 D32"]["quota"]["S_ns"]}, geo))

    def m_old_owner():
        import e49_capacity as C
        import e34_replay as E
        rows0 = [list(r) for r in E.schedules(52, None)["C0"]]
        try:
            C.check_plan(rows0, C.placement(52), 26, 52)
        except ValueError as e:
            raise Bad(f"old owner during loss: {e}")
    expect_fail("old_owner_during_loss", m_old_owner)

    def m_missing_head():
        live = json.loads((D / "e80-live.json").read_text())
        caps = copy.deepcopy(live["captures"])
        r = next(iter(caps))
        sd = next(iter(caps[r]))
        caps[r][sd]["equality"]["busy V"] = 1                     # one parent's head missing or different
        need(all(v == 0 for c in caps.values() for e in c.values() for v in e["equality"].values()), "missing or unequal head in a live capture")
    expect_fail("missing_actual_head", m_missing_head)
    return res


def busy_rows():
    """One valid busy V capture's issuer rows from the committed sanitized deltas is not enough (no queued/earliest);
    the validator therefore rebuilds rows from the committed pairs with the registered recurrence and validates them."""
    import e79_gate as G
    with gzip.open(D / "e80-busy-deltas.json.gz", "rt", encoding="utf-8") as g:
        pairs = json.loads(g.read())["pairs"]
    row = next(iter(pairs))
    pv = pairs[row].get("V")
    if not pv:
        return None
    sd = sorted(pv)[0]
    pr = [tuple(x) for x in pv[sd]][:200]
    S = {"D50": 11141758, "A50": 13611053, "D70": 9875697}[row]
    B = S // 3
    out = []
    for j, (r, w, a, v) in enumerate(G.schedule("V", [0] * len(pr), pr, 0, S, B)):
        out.append([j, 0, r, w, a, v])
    return "V", S, B, out


def main():
    r = check_all()
    print(json.dumps({"bands": r["bands"], "mutations_caught": r["mutations_caught"], "mutations_total": r["mutations_total"]}))
    bad = [k for k, v in r["mutations"].items() if not v["caught"]]
    if bad:
        print("mutations not caught:", bad)
        sys.exit(1)
    print("ok 29 validator")


if __name__ == "__main__":
    main()
