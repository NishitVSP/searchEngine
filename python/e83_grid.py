"""Round 29 grids (REGISTRY-29.md): E79 frozen-pair pilot, screens, seals and bands on python/e83_replay.py.

  e83_grid.py pilot BIN OUT.json        E79 pilot: reproduce the 240 28L ACK cells with A, then C, W, V (+ F, I) per row
  e83_grid.py static ROW KIND           plan-aware static screen (price, E71, disk, CPU), guard, E72/E56 bounds (cached)
  e83_grid.py screen BIN SPECJSON OUT   one registered screen (pilot5, anchor80, extended, allloss, replication) for a branch
  e83_grid.py seal BRANCH SPECJSON      write-once selection seal (before any confirmation seed is read)
  e83_grid.py band BIN BRANCH OUT       the sealed branch's confirmation band (stops at the first failing cell)
A branch spec names: row, plan kind, policy, S, timing source ("e78", "e80:V", "e82:V"), G.
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e83_replay as E  # noqa: E402
import e79_gate as G79  # noqa: E402

SEEDS = (49101, 49102, 49103, 49104, 49105)
PILOT_ROWS = ("D50", "A50", "D70")


def e78_pairs(row):
    import e78_ack as A
    return A.load_pairs(E.ROWS[row]["e78"])


def grid80(row, plan_kind, policy, S, B, pairs, binp, lost_worst, actives, label, svc=None, add_ns=0):
    jobs = []
    plans = {}
    for view in ("historical", "matched"):
        for lost in (None, lost_worst):
            if lost not in plans:
                plans[lost] = E.make_plan(plan_kind, E.ROWS[row]["H"], lost)
            for tick in (0, 1):
                for sd in SEEDS:
                    spec = E.spec_for(row, view, lost, tick, sd)
                    jobs.append({"binp": binp, "spec": spec, "plan": plans[lost], "policy": policy, "S": S, "B": B, "pairs": pairs,
                                 "offset": E.offset_for(sd, len(pairs)), "actives": actives, "scratch": os.environ["E73_SCRATCH"], "label": label, "svc": svc, "add_ns": add_ns})
    return jobs


def primary(cells, row):
    G = E.ROWS[row]["G"]
    wl = E.ROWS[row]["worst_loss_c0"]
    return {c["seed"]: c for c in cells if c["tick"] == 1 and c["view"] == "historical" and c["lost"] == wl and c["active"] == G - 1}


def ratio(a, b):
    pa, pb = primary(a["cells"], a["row"]), primary(b["cells"], b["row"])
    r = sorted((pa[s]["p99"] / pb[s]["p99"], s) for s in pa)
    return {"median": r[2][0], "ratios": {str(s): x for x, s in r}, "wins": sum(pa[s]["p99"] < pb[s]["p99"] for s in pa)}


def pilot(binp, out):
    t0 = time.time()
    res = {"rows": {}, "reproduction": {}, "order": "A first on all rows (reproduction), then C, W, V, I, F"}
    arms = {}
    for row in PILOT_ROWS:
        G, S = E.ROWS[row]["G"], E.ROWS[row]["S_C0_ns"]
        B = S // 3
        pairs = e78_pairs(row)
        wl = E.ROWS[row]["worst_loss_c0"]
        cells = E.run_pool(grid80(row, "C0", "A", S, B, pairs, binp, wl, (G, G - 1), f"pilot {row} A"))
        old = json.loads((ROOT / f"runs/phase28l/e78-screen-{E.ROWS[row]['e78']}.json").read_text())["cells"]["ack"]
        ok = {E.ckey(c): c for c in old}
        mism = [k for k in (E.ckey(c) for c in cells) if k not in ok]
        diffs = [abs(c["p99"] - ok[E.ckey(c)]["p99"]) / 1e3 for c in cells if E.ckey(c) in ok]
        flags = sum(c["passes_e76"] != ok[E.ckey(c)]["passes_e76"] for c in cells if E.ckey(c) in ok)
        res["reproduction"][row] = {"cells": len(cells), "archived": len(old), "missing_keys": len(mism), "max_p99_err_s": max(diffs), "flag_differences": flags,
                                    "archived_failures": sum(not c["passes_e76"] for c in old), "pass": len(cells) == 80 and not mism and flags == 0 and max(diffs) <= 1e-8}
        arms[(row, "A")] = {"row": row, "cells": cells}
        print("repro", row, res["reproduction"][row], flush=True)
    if not all(v["pass"] for v in res["reproduction"].values()):
        res["stopped"] = "reproduction failed; no new arm read"
        E.atomic_write(out, res)
        return res
    for row in PILOT_ROWS:
        G, S = E.ROWS[row]["G"], E.ROWS[row]["S_C0_ns"]
        B = S // 3
        pairs = e78_pairs(row)
        wl = E.ROWS[row]["worst_loss_c0"]
        for pol in ("C", "W", "V", "I", "F"):
            arms[(row, pol)] = {"row": row, "cells": E.run_pool(grid80(row, "C0", pol, S, B, pairs, binp, wl, (G, G - 1), f"pilot {row} {pol}"))}
            print(row, pol, sum(c["passes_e76"] for c in arms[(row, pol)]["cells"]), flush=True)
        rr = {"S_ns": S, "B_ns": B, "intervals_ns": {p: E.interval_ns(p, S, B, pairs) for p in ("I", "A", "C", "W", "V")},
              "upper_util": {p: E.ROWS[row]["upper_miss"] * E.interval_ns(p, S, B, pairs) / 1e9 for p in ("I", "A", "C", "W", "V")}}
        for pol in ("A", "C", "W", "V", "I", "F"):
            cs = arms[(row, pol)]["cells"]
            rr[pol] = {"pass": sum(c["passes_e76"] for c in cs), "of": len(cs), "worst_p99_s": max(c["p99"] for c in cs) / 1e3,
                       "worst_judge_s": max(c["judge_p99"] for c in cs) / 1e3, "work_checks": all(c["work_checks"] for c in cs),
                       "early_grants": sum(c.get("early_vs_prev_ack", 0) for c in cs), "min_write_gap_ns": min((c.get("min_write_gap_ns", 10**18) for c in cs)),
                       "primary_p99_s": {str(s): c["p99"] / 1e3 for s, c in sorted(primary(cs, row).items())}}
        for x, y in (("V", "A"), ("V", "C"), ("V", "W"), ("W", "A"), ("C", "A")):
            rr[f"{x}_over_{y}"] = ratio(arms[(row, x)], arms[(row, y)])
        # work equality across pacers for the fixed C0 plan (totals, 1e-8 relative)
        ref = {E.ckey(c): c for c in arms[(row, "A")]["cells"]}
        rr["work_rel_max"] = max(max(abs(c["disk_MB"] - ref[E.ckey(c)]["disk_MB"]) / ref[E.ckey(c)]["disk_MB"], abs(c["cpu_s"] - ref[E.ckey(c)]["cpu_s"]) / ref[E.ckey(c)]["cpu_s"])
                                 for p in ("C", "W", "V", "I", "F") for c in arms[(row, p)]["cells"])
        res["rows"][row] = rr
        E.save_cells(ROOT / f"runs/phase29/e79-pilot-{row}.cells.json.gz", [c for p in ("A", "C", "W", "V", "I", "F") for c in arms[(row, p)]["cells"]])
    d, a, v = res["rows"]["D50"], res["rows"]["A50"], res["rows"]["D70"]
    clause_i = all(res["rows"][r]["V_over_A"]["wins"] >= 4 and res["rows"][r]["V_over_A"]["median"] <= .90 for r in ("A50", "D70"))
    clause_ii = a["V"]["pass"] == 80 or v["V"]["pass"] == 80
    res["advance"] = {"tests_clean": json.loads((ROOT / "runs/phase29/e79-tests.json").read_text())["pass"], "D50_80": d["V"]["pass"] == 80,
                      "clause_i": clause_i, "clause_ii": clause_ii}
    res["advance"]["V_advances"] = res["advance"]["tests_clean"] and res["advance"]["D50_80"] and (clause_i or clause_ii)
    if res["advance"]["V_advances"]:
        sel = "V"
    else:
        sel = next((p for p in ("W", "C", "A") if d[p]["pass"] == 80 and d["upper_util"][p] < 1 and d[p]["early_grants"] == 0), None)
    res["selected_issuer"] = sel
    av, aw = a["V_over_C"], a["V_over_W"]
    res["v_specific_pilot"] = int(av["median"] <= .95 and av["wins"] >= 4 and aw["median"] <= .95 and aw["wins"] >= 4)
    res["elapsed_s"] = time.time() - t0
    E.atomic_write(out, res)
    print(json.dumps({"advance": res["advance"], "selected": sel, "v_specific": res["v_specific_pilot"],
                      "pass": {r: {p: res["rows"][r][p]["pass"] for p in ("A", "C", "W", "V", "I", "F")} for r in PILOT_ROWS},
                      "V_over_A": {r: round(res["rows"][r]["V_over_A"]["median"], 4) for r in PILOT_ROWS}}), flush=True)
    return res




# ----------------------------------------------------------------------------- timing sources
def _gz(p):
    import gzip
    with gzip.open(ROOT / p, "rt", encoding="utf-8") as g:
        return json.loads(g.read())


def timing_streams(row, plan, policy, S, source):
    """{state_label: pairs} for the branch's own measured timing. e78: the 28L pairs; e80: two-server busy; e82: owner transport."""
    if source == "e78":
        return {"any": e78_pairs(row)}
    if source.startswith("e80"):
        d = _gz("runs/phase29/e80-busy-deltas.json.gz")["pairs"][row][policy]
        return {"any": [tuple(x) for sd in sorted(d) for x in d[sd]]}
    if source.startswith("e82"):
        d = _gz("runs/phase29/e82-deltas.json.gz")["streams"]
        rname = source.split(":")[2] if source.count(":") >= 2 else row       # a fallback may reuse a matching capture row
        out = {}
        for k, v in d.items():
            r_, p_, st_, pol_, sd_, mode_, S_ = k.split()[:7]
            if r_ == rname and p_ == plan and pol_ == policy and mode_ == "busy" and int(S_) == S and len(k.split()) == 7:
                out.setdefault(st_, []).append((int(sd_), [tuple(x) for x in v["pairs"]], v["residual"]))
        return {st: [x for _, pr, _ in sorted(v) for x in pr] for st, v in out.items()} | {f"{st}:residual": [x for _, _, rs in sorted(v) for x in rs] for st, v in out.items()}
    raise ValueError(source)


def pick_stream(streams, lost, policy, S, plan_kind=None, H=None):
    """Registered transfer rule: healthy stream only when healthy; a captured loss uses its own stream; an uncaptured
    loss uses the captured loss stream with the greatest mean excess over B (A: mean b), then largest p99 b, then
    smallest lost id."""
    if "any" in streams:
        return streams["any"], "any"
    key = "h" if lost is None else str(lost)
    if key in streams:
        return streams[key], key
    if lost is None:
        raise ValueError("no healthy stream")
    B = S // 3 if policy == "V" else 0
    cand = []
    for k, v in streams.items():
        if k in ("h",) or k.endswith(":residual"):
            continue
        b = sorted(o + h for o, h in v)
        mex = sum(max(0, x - B) for x in b) / len(b) if policy == "V" else sum(b) / len(b)
        cand.append((-mex, -b[max(0, -(-len(b) * 99 // 100) - 1)], int(k), k))
    if not cand:
        raise ValueError("no captured loss stream")
    c = sorted(cand)[0]
    return streams[c[3]], f"{c[3]} (transfer)"


# ----------------------------------------------------------------------------- static, guard, bound (cached by value)
STATIC = ROOT / "runs/phase29/static.json"


def _load_static():
    return json.loads(STATIC.read_text()) if STATIC.exists() else {}


def static(row, kind, G=None, e72bin=None):
    import e83_capacity as C
    import e71_grid as E71
    r = E.ROWS[row] if row in E.ROWS else EXTRA_ROWS[row]
    q, H = r["q"], r["H"]
    G = G or r["G"]
    scn = r["input"]
    f = C.F_MB[scn]
    key = f"{q} {H}+{G} {scn} {kind}"
    st = _load_static()
    if key in st:
        return st[key]
    gm = json.loads((ROOT / "runs/phase28h/e71-analytic.json").read_text())["gpu_mean_s"]
    S = C.s_plan(kind, H, f)["S_ns"] if kind != "C0" else None
    out = {"q": q, "H": H, "G": G, "scn": scn, "kind": kind, "bill_cents": C.bill_cents(H, G), "S_plan_ns": S,
           "gpu_min": E71.g_min(q, max(gm["trace"], gm["cohort"])), "aggregate_ok": bool(E71.lam(q) * E71.W(f) / (H - 1) <= 6000)}
    out["price_ok"] = out["bill_cents"] < 3_000_000
    out["gpu_ok"] = G >= out["gpu_min"]
    d = C.static_disk(kind, H, q, f)
    c = C.static_cpu(kind, H, q)
    out |= {"disk": d, "cpu_max": max(c.values()), "disk_ok": d["fits"], "cpu_ok": max(c.values()) < 1}
    out["eligible_static"] = all(out[k] for k in ("price_ok", "gpu_ok", "aggregate_ok", "disk_ok", "cpu_ok"))
    st[key] = out
    E.atomic_write(STATIC, st)
    return out


def guard(q, G):
    import queue25a as QA
    from multiprocessing import Pool
    st = _load_static()
    k = f"guard {q} {G}"
    if k in st:
        return st[k]
    g28 = json.loads((ROOT / "runs/phase28j/e76-grid.json").read_text())["guard"].get(f"{q} {G}")
    if g28 is not None:
        st[k] = g28 | {"source": "28J e76-grid.json (identical inputs)"}
    else:
        with Pool(2) as pool:
            memo = QA.Memo(pool)
            ok, fail, cells = QA.guard(memo, 160, "full", round(2 * q * .6, 4), G, 0.40)
        st[k] = {"pass": ok, "first_fail": fail, "cells": len(cells), "max_p99_ms": max(c[2] for c in cells), "source": "computed (queue25a.guard)"}
    E.atomic_write(STATIC, st)
    return st[k]


def bounds(row, kind, e72bin, worst):
    import e83_capacity as C
    r = E.ROWS[row] if row in E.ROWS else EXTRA_ROWS[row]
    st = _load_static()
    k = f"bound {r['q']} {r['H']} {r['input']} {kind} worst {worst}"
    worst = [int(x) for x in str(worst).split(",")]
    if k in st:
        return st[k]
    b = C.bound_screen(r["q"], kind, r["H"], r["f_mb"], worst, e72bin, os.environ["E73_SCRATCH"])
    st[k] = {"pass": b["pass"], "first_fail": b.get("first_fail"), "states": len(b["rows"]), "max_e72": max(x["e72"] for x in b["rows"]),
             "max_e56": max(x["e56_matched"] for x in b["rows"]), "allowed_min": min(x["allowed"] for x in b["rows"])}
    E.atomic_write(STATIC, st)
    return st[k]


EXTRA_ROWS = {
    "D65": {"q": 65, "H": 52, "G": 9, "input": "D32", "f_mb": "2.937204736", "upper_miss": 79, "worst_loss_c0": 26},
    "D60": {"q": 60, "H": 52, "G": 9, "input": "D32", "f_mb": "2.937204736", "upper_miss": 73, "worst_loss_c0": 26},
    "A50_48": {"q": 50, "H": 48, "G": 8, "input": "A1", "f_mb": "3.597444096", "upper_miss": 61, "worst_loss_c0": 0},
    "D50_467": {"q": 50, "H": 46, "G": 7, "input": "D32", "f_mb": "2.937204736", "upper_miss": 61, "worst_loss_c0": 13},
    "D77": {"q": 77.5, "H": 52, "G": 9, "input": "D32", "f_mb": "2.937204736", "upper_miss": 94, "worst_loss_c0": 26},
    "D80": {"q": 80, "H": 52, "G": 9, "input": "D32", "f_mb": "2.937204736", "upper_miss": 97, "worst_loss_c0": 26},
    "D77b": {"q": 77.5, "H": 52, "G": 10, "input": "D32", "f_mb": "2.937204736", "upper_miss": 94, "worst_loss_c0": 26},   # extension on the confirmed D75b fleet
    "D80b": {"q": 80, "H": 52, "G": 10, "input": "D32", "f_mb": "2.937204736", "upper_miss": 97, "worst_loss_c0": 26},
}


def row_of(row):
    return E.ROWS[row] if row in E.ROWS else EXTRA_ROWS[row]


# ----------------------------------------------------------------------------- screens
def branch_jobs(br, grid, binp, seeds=SEEDS):
    """br: {row, plan, policy, S, source, G, worst}. grid: pilot5 | anchor80 | extended | allloss | replication | band."""
    r = row_of(br["row"])
    H, G = r["H"], br["G"]
    streams = timing_streams(br.get("timing_row", br["row"]), br["plan"], br.get("timing_policy", br["policy"]), br["S"], br["source"])
    wl = br["worst"]
    cand = br.get("cand_worst", wl)
    if grid == "pilot5":
        keys = [("historical", wl, 1, sd, (G - 1,)) for sd in seeds]
    elif grid == "anchor80":
        keys = [(v, l, t, sd, (G, G - 1)) for v in ("historical", "matched") for l in (None, wl) for t in (0, 1) for sd in seeds]
    elif grid == "extended":
        states = [None] + sorted({0, 10, 23, wl, cand} - {None})
        keys = [(v, l, t, sd, (G, G - 1)) for v in ("historical", "matched") for l in states for t in (-1, 0, 1) for sd in seeds]
    elif grid == "allloss":
        keys = [("historical", l, 1, 49103, (G - 1,)) for l in range(H)]
    elif grid == "allloss5":                       # optional 8.3(1): every single loss, five screening seeds
        keys = [("historical", l, 1, sd, (G - 1,)) for l in range(H) for sd in seeds]
    elif grid == "replication":
        keys = [(v, l, t, sd, (G - 1,)) for v in ("historical", "matched") for l in (None, cand) for t in (0, 1) for sd in (83101, 83102, 83103, 83104, 83105)]
    elif grid == "band":
        states = [None] + sorted({0, 10, 23, wl, cand} - {None})
        keys = [(v, l, i / 20, sd, (G, G - 1)) for v in ("historical", "matched") for l in states for i in range(-20, 21) for sd in (49201, 49202, 49203, 49204, 49205)]
    else:
        raise ValueError(grid)
    plans, jobs, used = {}, [], {}
    for view, lost, tick, sd, actives in keys:
        if lost not in plans:
            plans[lost] = E.make_plan(br["plan"], H, lost)
        pairs, label = pick_stream(streams, lost, br["policy"], br["S"])
        if label.endswith("(transfer)"):
            envelope_ok(br, plans[lost], label)
        used[str(lost)] = label
        spec = E.spec_for(br["row"], view, lost, tick, sd) if br["row"] in E.ROWS else _spec_extra(br["row"], view, lost, tick, sd)
        jobs.append({"binp": binp, "spec": spec, "plan": plans[lost], "policy": br["policy"], "S": br["S"], "B": br["S"] // 3, "pairs": pairs,
                     "offset": E.offset_for(sd, len(pairs)), "actives": actives, "scratch": os.environ["E73_SCRATCH"], "label": f"{br['row']} {br['plan']} {br['policy']}",
                     "add_ns": br.get("add_ns", 0), "svc": br.get("svc")})
    return jobs, used


_ENV = {}


def envelope_ok(br, plan, label):
    """An uncaptured loss state may borrow a captured loss stream only if its mean owners per parent and frame bytes
    do not exceed the largest captured loss state of the same plan and gap (registered transfer rule)."""
    key = (br.get("timing_row", br["row"]), br["plan"], br.get("timing_policy", br["policy"]), br["S"])
    if key not in _ENV:
        tr = json.loads((ROOT / "runs/phase29/e82-transport.json").read_text())["captures"]
        cap = [x for k, x in tr.items() if len(k.split()) == 7 and tuple(k.split()[i] for i in (0, 1, 3)) == key[:3] and int(k.split()[6]) == key[3]
               and k.split()[2] != "h" and k.split()[5] == "busy"]
        _ENV[key] = (max(x["mean_owners"] for x in cap), max(x["mean_bytes"] for x in cap))
    owners = sum(len(set(r)) for r in plan.rows) / plan.L
    if owners > _ENV[key][0] + 1e-9:
        raise ValueError(f"uncaptured loss {plan.lost}: {owners:.2f} owners/parent exceeds the captured envelope {_ENV[key][0]:.2f}; capture it or block")
    return True


def _spec_extra(row, view, lost, tick, sd):
    import e73_replay as X
    r = EXTRA_ROWS[row]
    tr = X.traces_path(os.environ["E73_SCRATCH"])
    b = X.base_spec(tr, r["q"], r["H"], r["G"], view, E.SCN[r["input"]]) | {"seed": sd, "rate": round(2 * r["q"] * .6 + tick, 4), "scenario": E.SCN[r["input"]], "tick": tick}
    if lost is not None:
        b["lost"] = lost
    return b


def summ(cells):
    if not cells:
        return {"cells": 0}
    fails = [c for c in cells if not c["passes_e76"]]
    return {"cells": len(cells), "pass": len(cells) - len(fails), "worst_p99_s": max(c["p99"] for c in cells) / 1e3, "worst_judge_s": max(c["judge_p99"] for c in cells) / 1e3,
            "worst_p999_s": max(c["p999"] for c in cells) / 1e3, "worst_max_s": max(c["max_ms"] for c in cells) / 1e3, "max_gate_util": max((c["gate_util"] or 0) for c in cells),
            "max_disk_util": max(c["max_disk_util"] for c in cells), "max_cpu_util": max(c["max_host_util"] for c in cells), "max_admit_p99_ms": max(c["admit_p99_ms"] for c in cells),
            "work_checks": all(c["work_checks"] for c in cells), "early_grants": sum(c.get("early_vs_prev_ack", 0) for c in cells),
            "first_fail": ({k: fails[0].get(k) for k in ("view", "lost", "tick", "rate", "seed", "active", "p99", "judge_p99", "admit_p99_ms", "gate_util", "growing", "admit_growing")}
                           if fails else None)}


def screen(binp, specjson, out):
    br = json.loads(Path(specjson).read_text()) if Path(specjson).exists() else json.loads(specjson)
    t0 = time.time()
    res = {"branch": br, "grids": {}}
    for grid in br["grids"]:
        jobs, used = branch_jobs(br, grid, binp)
        cells = E.run_pool(jobs)
        res["grids"][grid] = summ(cells) | {"timing_streams": used, "required": sum(len(j["actives"]) for j in jobs)}
        res["grids"][grid]["complete"] = len(cells) == res["grids"][grid]["required"]
        E.save_cells(Path(out).with_suffix(f".{grid}.cells.json.gz"), cells)
        print(br["name"], grid, res["grids"][grid]["pass"], "/", len(cells), round(res["grids"][grid]["worst_p99_s"], 3), flush=True)
    res["elapsed_s"] = time.time() - t0
    E.atomic_write(out, res)
    return res


# ----------------------------------------------------------------------------- seal and band
BANDS = ROOT / "runs/phase29/bands.json"


def _src_hashes():
    import hashlib
    fs = ["python/e83_replay.py", "python/e83_grid.py", "python/e83_capacity.py", "python/e79_gate.py", "python/e73_replay.py", "python/e76_replay.py",
          "python/e81_quota.py", "python/e81_check.py", "scripts/e73_kernel.rs", "docs/registry-29.json"]
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in fs}


def seal(name, specjson):
    import hashlib
    p = ROOT / f"runs/phase29/seal-{name}.json"
    if p.exists():
        raise SystemExit("seal already written (write-once)")
    br = json.loads(Path(specjson).read_text()) if Path(specjson).exists() else json.loads(specjson)
    r = row_of(br["row"])
    states = [None] + sorted({0, 10, 23, br["worst"], br.get("cand_worst", br["worst"])} - {None})
    streams = timing_streams(br.get("timing_row", br["row"]), br["plan"], br.get("timing_policy", br["policy"]), br["S"], br["source"])
    plans = {str(l): E.make_plan(br["plan"], r["H"], l).digest for l in states}
    tim = {}
    for l in states:
        pairs, label = pick_stream(streams, l, br["policy"], br["S"])
        tim[str(l)] = {"stream": label, "sha256": hashlib.sha256(json.dumps(pairs).encode()).hexdigest(), "n": len(pairs)}
    screens = {}
    for f in br.get("screens", []):
        sc = json.loads((ROOT / f).read_text())
        screens[f] = {g: {k: v.get(k) for k in ("cells", "pass", "complete", "worst_p99_s", "worst_judge_s", "first_fail")} for g, v in sc["grids"].items()}
    body = {"name": name, "branch": br, "states": [None if l is None else l for l in states], "plan_digests": plans, "timing": tim, "B_ns": br["S"] // 3 if br["policy"] == "V" else 0,
            "offset_rule": "(7919 * seed + 97) mod len(pairs)", "screens": screens, "static": br.get("static"), "exclusions": br.get("exclusions", []),
            "sources": _src_hashes(), "sealed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "confirmation_seeds_read": False}
    raw = json.dumps(body, indent=1) + "\n"
    p.write_text(raw, newline="\n")
    (ROOT / f"runs/phase29/seal-{name}.sha256").write_text(hashlib.sha256(raw.encode()).hexdigest() + "  " + p.name + "\n", newline="\n")
    print("sealed", name, hashlib.sha256(raw.encode()).hexdigest())


def band(binp, name, out):
    import hashlib
    p = ROOT / f"runs/phase29/seal-{name}.json"
    raw = p.read_text()
    want = (ROOT / f"runs/phase29/seal-{name}.sha256").read_text().split()[0]
    if hashlib.sha256(raw.encode()).hexdigest() != want:
        raise SystemExit("seal digest mismatch")
    sealed = json.loads(raw)
    br = sealed["branch"]
    att = json.loads(BANDS.read_text()) if BANDS.exists() else {"attempts": []}
    if len(att["attempts"]) >= 8:
        raise SystemExit("band budget (8) exhausted")
    att["attempts"].append({"name": name, "role": br.get("role", "primary"), "row": br["row"], "start_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seal_sha256": want})
    E.atomic_write(BANDS, att)
    t0 = time.time()
    jobs, used = branch_jobs(br, "band", binp)
    for l, lab in used.items():
        if sealed["timing"][l]["stream"] != lab:
            raise SystemExit("timing stream differs from the seal")
    need = sum(len(j["actives"]) for j in jobs)
    cells = E.run_pool(jobs, stop_first=True)
    keys = {E.ckey(c) for c in cells}
    sm = summ(cells)
    res = {"name": name, "branch": br, "required": need, "cells_run": len(cells), "unique": len(keys) == len(cells), "complete": len(cells) == need,
           "states": sealed["states"], "summary": sm, "elapsed_s": time.time() - t0, "seal_sha256": want}
    res["pass_all"] = bool(res["complete"] and res["unique"] and sm["pass"] == need and sm["max_gate_util"] < 1 and sm["work_checks"] and sm["early_grants"] == 0)
    res["code"] = 1 if res["pass_all"] else (0 if sm.get("first_fail") else None)
    E.save_cells(Path(out).with_suffix(".cells.json.gz"), cells)
    E.atomic_write(out, res)
    att = json.loads(BANDS.read_text())
    att["attempts"][-1] |= {"end_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "code": res["code"], "cells_run": len(cells), "required": need}
    E.atomic_write(BANDS, att)
    print("band", name, res["code"], len(cells), "/", need, json.dumps(sm)[:400], flush=True)


# ----------------------------------------------------------------------------- D75 geometry panel (search tree B)
D75_SCHEDULES = [("C0_own", "C0", 9875697), ("quota_oldS", "quota", 9875697), ("quota_own", "quota", None), ("spread_own", "spread", None), ("shuffle_own", "shuffle", None)]


def d75_panel(binp, out, G=9):
    """Primary five (upper tick, historical, C0 worst loss 26, one judge down) for each registered schedule with its own
    measured owner-transport timing, and the matched-timing control (the chosen Quota busy trace for every assignment)."""
    t0 = time.time()
    Sq = static("D75", "quota")["S_plan_ns"]
    res = {"G": G, "S_quota_ns": Sq, "own": {}, "matched": {}}
    qstreams = timing_streams("D75", "quota", "V", Sq, "e82:V")
    for name, kind, S in D75_SCHEDULES:
        S = S or Sq
        br = {"name": name, "row": "D75", "plan": kind, "policy": "V", "S": S, "source": "e82:V", "G": G, "worst": 26}
        jobs, used = branch_jobs(br, "pilot5", binp)
        cells = E.run_pool(jobs)
        res["own"][name] = {"S_ns": S, "cells": cells, "timing": used, "summary": summ(cells)}
        mj = []
        for j in jobs:
            pairs, lab = pick_stream(qstreams, 26, "V", Sq)
            mj.append(j | {"pairs": pairs, "offset": E.offset_for(j["spec"]["seed"], len(pairs))})
        mc = E.run_pool(mj)
        res["matched"][name] = {"S_ns": S, "cells": mc, "summary": summ(mc)}
        print("d75", name, S, res["own"][name]["summary"]["pass"], round(res["own"][name]["summary"]["worst_p99_s"], 3),
              "matched", res["matched"][name]["summary"]["pass"], round(res["matched"][name]["summary"]["worst_p99_s"], 3), flush=True)

    def rat(a, b, key="p99"):
        pa = {c["seed"]: c for c in a}
        pb = {c["seed"]: c for c in b}
        r = sorted((pa[s][key] / pb[s][key], s) for s in pa)
        return {"median": r[2][0], "wins": sum(pa[s][key] < pb[s][key] for s in pa), "ratios": {str(s): x for x, s in r}}
    m = res["matched"]
    res["order"] = {"quota_over_spread": rat(m["quota_own"]["cells"], m["spread_own"]["cells"]), "quota_over_shuffle": rat(m["quota_own"]["cells"], m["shuffle_own"]["cells"]),
                    "quota_over_spread_judge": rat(m["quota_own"]["cells"], m["spread_own"]["cells"], "judge_p99"),
                    "quota_over_shuffle_judge": rat(m["quota_own"]["cells"], m["shuffle_own"]["cells"], "judge_p99"),
                    "quota_over_c0_own": rat(res["own"]["quota_own"]["cells"], res["own"]["C0_own"]["cells"]),
                    "quota_own_over_quota_oldS": rat(res["own"]["quota_own"]["cells"], res["own"]["quota_oldS"]["cells"])}
    o = res["order"]
    res["ordering_gate"] = int(o["quota_over_spread"]["median"] <= .95 and o["quota_over_spread"]["wins"] >= 4 and o["quota_over_shuffle"]["median"] <= .95
                               and o["quota_over_shuffle"]["wins"] >= 4 and o["quota_over_spread_judge"]["median"] <= 1.05 and o["quota_over_shuffle_judge"]["median"] <= 1.05)
    res["quota_upper_p99_median_s"] = sorted(c["p99"] for c in res["own"]["quota_own"]["cells"])[2] / 1e3
    res["elapsed_s"] = time.time() - t0
    E.atomic_write(out, res)
    print(json.dumps({"order": {k: (round(v["median"], 4), v["wins"]) for k, v in o.items()}, "ordering_gate": res["ordering_gate"],
                      "quota_upper_p99_median_s": res["quota_upper_p99_median_s"]}), flush=True)
    return res


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "pilot":
        pilot(sys.argv[2], sys.argv[3])
    elif c == "static":
        print(json.dumps(static(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else None)))
    elif c == "screen":
        screen(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "seal":
        seal(sys.argv[2], sys.argv[3])
    elif c == "band":
        band(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "d75":
        d75_panel(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 9)
    elif c == "guard":
        print(json.dumps(guard(float(sys.argv[2]) if "." in sys.argv[2] else int(sys.argv[2]), int(sys.argv[3]))))
    elif c == "bounds":
        print(json.dumps(bounds(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])))
    else:
        raise SystemExit(__doc__)
