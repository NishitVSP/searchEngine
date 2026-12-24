"""AUDIT-24F (docs/astra-directive-2026-12-24f-followup.md §2A): queue counts, billing minima and direct boundary tests.

  audit24f.py counts OUT.json                      first qualifying billed count per depth, transfer, schedule and peak
                                                   rate, from the committed E26 parent tables and E20's tables
  audit24f.py billing SWEEP.json OUT.json P224 P320
                                                   per arch, view, load, scenario: the cost model's own judge minimum,
                                                   the queue minimum and the final billed count (the 24E path)
  audit24f.py cells OUT.json [CELLS]               direct all-seed checks at exact rates (every seed saved), with the
                                                   old fixed coordinator count (bridge) and the count bought at the load
  audit24f.py boundary OUT.json                    last pass / first fail to <= 0.02 misses/s inside the table brackets
Inputs as E26 (scripts/e26-service.sh): runs/phase24e/service/service.json, runs/phase20-e20/run/seq-capped.jsonl.
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
SVC = ROOT / "runs/phase24e/service/service.json"
SEQ = ROOT / "runs/phase20-e20/run/seq-capped.jsonl"
KEYS = {"full": "GEX45, full transfer", "half": "GEX45, half transfer", "none": "GEX45, none transfer"}
THR = {"full": "2552.6", "half": "2347.8", "none": "2143.0"}
# peak parent misses/s = 2 x average q/s x (1 - cache)
LOADS = {60.0: (50, 0.40), 70.0: (50, 0.30), 90.0: (75, 0.40), 105.0: (75, 0.30), 120.0: (100, 0.40), 140.0: (100, 0.30)}


def first(tab, rate):
    return next((b for b in sorted(tab) if tab[b] >= rate), None)


def counts(out):
    res = {"e26": {}, "e20": {}}
    for d in (160, 224, 320):
        P = json.loads((ROOT / f"runs/phase24e/service/parent-{d}.json").read_text())
        for t, key in KEYS.items():
            kr = P["keys"][key]
            f = {int(b): v for b, v in kr["fifo"].items()}
            s = {int(b): v for b, v in kr["serial"].items()}
            better = {b: max(f[b], s.get(b, 0)) for b in f}
            res["e26"][f"{d}/{t}"] = {str(r): {"fifo": first(f, r), "serial": first(s, r), "better": first(better, r)} for r in LOADS}
    qt = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())["E21-Q, E17 m=16, E20 measured queue"]["queue_tables"]
    for t, thr in THR.items():
        tab = {int(b): v for b, v in qt[thr].items()}
        res["e20"][f"160/{t}"] = {str(r): first(tab, r) for r in LOADS}
    Path(out).write_text(json.dumps(res, indent=1))
    for k, v in res["e26"].items():
        print(k, {r: x["fifo"] for r, x in v.items()}, "| E20", res["e20"].get(k))


def billing(sweep, out, *parents):
    import importlib, os
    import frontier_24e as F
    parent = {}
    for f in parents:
        P = json.loads(Path(f).read_text())
        best = {}
        for key, kr in P["keys"].items():
            best[THR[key.split(", ")[1].split()[0]]] = {b: max(kr["fifo"].get(b, 0), kr["serial"].get(b, 0)) for b in kr["fifo"]}
        best["default"] = best.get("2552.6")
        parent[str(P["depth"])] = best
    meas, unit = F.measured(sweep)
    os.environ["FRONTIER_PROFILE"] = "fixed"
    import capacity_frontier as cf
    cf = importlib.reload(cf)
    rows = []
    for name, a in F.archs(meas, unit, parent).items():
        for sn, sc in F.SCEN.items():
            for q in F.LOADS:
                for v in ("A", "B"):
                    b = cf.bill(a, v, q, sc, {})
                    if not b:
                        continue
                    rows.append({"arch": name, "scenario": sn, "q": q, "view": v, "path": "E26 parent" if a.get("parent_tables") else "E20 (depth 160)",
                                 "model_min": b["gpus_billed_by_model"], "queue_min": b["gpus_queue_need"], "final": b["gpus"],
                                 "servers": b["servers"], "total": b["total_exact"]})
    os.environ["FRONTIER_PROFILE"] = "legacy"
    Path(out).write_text(json.dumps(rows, indent=1))
    for r in rows:
        if r["arch"].split(" ")[0] in ("E21-Q", "E21-Q1", "E21-Q3") and r["view"] == "A":
            print(f'{r["arch"]:24s} {r["scenario"][:8]:8s} {r["q"]:3d} {r["path"]:16s} model {r["model_min"]:2d} queue {r["queue_min"]:2d} final {r["final"]:2d}  ${r["total"]:,.0f} ({r["servers"]}+{r["final"]})')


def _one(args):
    import e20_queue as Q
    import e26_queue as E
    depth, t, rate, billed, workers, serial, seed = args[:7]
    S = json.loads(Path(args[7] if len(args) > 7 else SVC).read_text())
    svc = {(int(c) if str(c).isdigit() else c): v for c, v in S["keys"][KEYS[t]].items()}
    rows = Q.tuples(str(SEQ))
    r = E.simulate(rows, svc, depth, rate, workers, billed - 1, seed, serial)
    r["passes"] = bool(E.passes(r))
    return {k: (float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v) for k, v in r.items()}


def check(pool, depth, t, rate, billed, workers, serial=False, service=None):
    from e16_queue import SEEDS
    got = pool.map(_one, [(depth, t, rate, billed, workers, serial, s, str(service or SVC)) for s in SEEDS])
    return {"depth": depth, "transfer": t, "rate": rate, "billed": billed, "workers": workers, "schedule": "serial" if serial else "fifo",
            "passes": all(g["passes"] for g in got), "p99_worst": max(g["p99"] for g in got),
            "seeds": [{"seed": s, **g} for s, g in zip(SEEDS, got)]}


def workers_for(rate):
    import e20_queue as Q
    fixed = Q.coord_workers(50, 0.40)[1]
    if rate not in LOADS:                     # a probe between decision loads: the bridge count only
        return fixed, fixed
    q, cache = LOADS[rate]
    return fixed, Q.coord_workers(q, cache)[1]


def default_cells():
    """(depth, transfer, rate, billed): each table's first qualifying FIFO count at the rate and the count below it,
    the registered F1-F3 cells, and 160 at 120 with 11 and 12."""
    C = json.loads((ROOT / "runs/phase24e/audit/counts.json").read_text())["e26"]
    cells = set()
    for k, v in C.items():
        d, t = k.split("/")
        for r, x in v.items():
            b = x["fifo"]
            if b:
                cells |= {(int(d), t, float(r), b), (int(d), t, float(r), b - 1)}
    cells |= {(224, "full", 60.0, 9), (320, "full", 60.0, 13), (160, "full", 120.0, 11), (160, "full", 120.0, 12)}
    return sorted(cells)


def cells(out, spec=None):
    todo = [tuple(c) for c in json.loads(Path(spec).read_text())] if spec else default_cells()
    res = []
    with Pool(5) as pool:
        for d, t, r, b in todo:
            fixed, actual = workers_for(r)
            for w, lab in ((fixed, "fixed (50 q/s, 40%)"), (actual, "bought at the load")):
                if lab != "fixed (50 q/s, 40%)" and w == fixed:
                    continue
                c = check(pool, d, t, r, b, w)
                c["workers_label"] = lab
                res.append(c)
                print(f"{d} {t:4s} {r:5.0f}/s billed {b:2d} workers {w:3d} ({lab}): worst p99 {c['p99_worst']:7.1f} ms "
                      f"{'PASS' if c['passes'] else 'fail'}", flush=True)
                Path(out).write_text(json.dumps(res, indent=1))


def boundary(out, spec=None, service=None):
    """For each (depth, transfer, billed, workers label): bisect between the table's lower bound and +0.586 until the
    directly run last pass and first fail are <= 0.02 misses/s apart (both ends run, all seeds)."""
    import e20_queue as Q
    fixed = Q.coord_workers(50, 0.40)[1]
    if spec:
        todo = json.loads(Path(spec).read_text())
    else:   # the committed table lower bound for each (depth, transfer, billed) the decisions and forecasts use
        todo = []
        for d, t, b in default_boundaries():
            P = json.loads((ROOT / f"runs/phase24e/service/parent-{d}.json").read_text())
            lo = P["keys"][KEYS[t]]["fifo"][str(b)]
            todo.append([d, t, b, lo, round(lo + 300 / 2 ** 9, 4), fixed])
    res = []
    with Pool(5) as pool:
        for d, t, b, lo, hi, w in todo:
            seen = []
            def run(rate):
                c = check(pool, d, t, round(rate, 4), b, w, service=service); seen.append(c); return c
            last, fail = run(lo), run(hi)
            step = 300 / 2 ** 9
            while not last["passes"] and last["rate"] > step:      # the table's lower bound fails when run directly
                fail, last = last, run(last["rate"] - step)
            while fail["passes"]:                                  # its upper bracket passes when run directly
                last, fail = fail, run(fail["rate"] + step)
            while fail["rate"] - last["rate"] > 0.02:
                c = run((last["rate"] + fail["rate"]) / 2)
                last, fail = (c, fail) if c["passes"] else (last, c)
            # non-monotonicity: a directly run rate that failed below the reported last pass
            below = sorted(c["rate"] for c in seen if not c["passes"] and c["rate"] < last["rate"])
            res.append({"cell": [d, t, b, w], "table_lower_bound": lo, "last_pass": last, "first_fail": fail,
                        "failed_below_last_pass": below, "runs": [{k: c[k] for k in ("rate", "passes", "p99_worst")} for c in seen]})
            why = "p99" if fail["p99_worst"] >= 250 else "other check"
            print(f"{d} {t:4s} billed {b:2d}: table {lo:7.2f} | last pass {last['rate']:8.4f} (p99 {last['p99_worst']:.1f}) | first fail "
                  f"{fail['rate']:8.4f} (p99 {fail['p99_worst']:.1f}, {why}){' | NON-MONOTONE ' + str(below) if below else ''}", flush=True)
            Path(out).write_text(json.dumps(res, indent=1))


def default_boundaries():
    """Counts that bill a decision (nominal: full transfer at 60/90/120; combined stress: none at 70/105/140) on the
    direct cells, the forecast cells, and 7 GPUs at every depth and transfer (the fixed 46+7 fleet)."""
    out = {(224, "full", 9), (320, "full", 13), (160, "full", 11)}
    for d in (160, 224, 320):
        for t in ("full", "half", "none"):
            out.add((d, t, 7))
    out |= {(160, "full", 7), (160, "full", 9), (160, "full", 11), (224, "full", 10), (224, "full", 13), (224, "full", 16),
            (320, "full", 14), (320, "full", 18), (320, "full", 22), (320, "full", 23),
            (160, "none", 9), (160, "none", 12), (160, "none", 15), (224, "none", 12), (224, "none", 17), (224, "none", 21),
            (320, "none", 18), (320, "none", 24)}
    return sorted(out)


def service128(out, bench_dir=None):
    """The committed E26 service file plus a "128" list per transfer: genuine prefix128 (rows 0-127 of the same requests),
    projected as e26_service.project but relative to the same-session 160-row control (bench24f/bench-c160a.json), so
    session drift cancels. Every committed list is copied unchanged."""
    import numpy as np
    B = Path(bench_dir) if bench_dir else Path.home() / "se-runs/e26/svc/bench24f"
    g = lambda n: np.array(json.loads((B / f"bench-{n}.json").read_text())["service_ms"]["vec+pad=len8+b=160+compile"])
    spec = json.loads((ROOT / "runs/phase16-e16/queue-spec.json").read_text())
    s, asm = spec["speedup_gpu_part"], spec["laptop"]["opt_assembly_sort_ms"]
    c160, c128 = g("c160a"), g("c128")
    hist = 160 / 2143.0 * 1e3
    S = json.loads(SVC.read_text())
    S["source"] += "; 128 (AUDIT-24F): genuine prefix128, same-session ratio to a 160-row control"
    S["laptop_mean_ms"]["c128"] = float(c128.mean()); S["laptop_mean_ms"]["c160a_control_24f"] = float(c160.mean())
    S["qids"] = [json.loads(l)["qid"] for l in open(Path.home() / "se-runs/e26/svc/chunks/c128.jsonl")]   # list order
    for lab, f in (("none", 1.0), ("half", 1 + (s - 1) / 2), ("full", s)):
        gpu = np.maximum(c128 - asm, 0.05) / (c160 - asm).mean() * hist / f
        S["keys"][f"GEX45, {lab} transfer"]["128"] = (gpu + asm).tolist()
    Path(out).write_text(json.dumps(S, indent=1))
    print({k: round(float(np.mean(v["128"])), 2) for k, v in S["keys"].items()}, {k: round(float(np.mean(v["160"])), 2) for k, v in S["keys"].items()})


def overlap():
    """Whether the coordinator tuples (E20 seq-capped, E13h's requests) and the service lists (the e26 trace) are the same
    requests, so a whole request could be sampled."""
    import e20_queue as Q
    rows = Q.tuples(str(SEQ))
    web = [json.loads(l)["qid"] for l in open(Path.home() / "se-runs/e26/svc/web320.jsonl")]
    a, b = [r["qid"] for r in rows], web
    print(json.dumps({"coordinator_tuples": len(a), "service_requests": len(b), "shared_qids": len(set(a) & set(b)),
                      "same_order": a == b[:len(a)]}))


DECISIONS = [("full", 60.0), ("full", 90.0), ("full", 120.0), ("none", 70.0), ("none", 105.0), ("none", 140.0)]


def decide(out, service=None, tables="runs/phase24e/service/parent-{d}.json,runs/phase24e/audit/tables/parent-128.json"):
    """At each decision rate (nominal full transfer 60/90/120; combined no transfer 70/105/140 peak misses/s) and judge
    depth 128/160/224/320: from the table's first count, direct all-seed tests down or up until a count passes and the
    count below it fails (FIFO, coordinator workers bought at the load). Every tested cell and seed is kept."""
    service = Path(service) if service else ROOT / "runs/phase24e/audit/service-24f.json"
    paths = {}
    for p in tables.split(","):
        for d in (128, 160, 224, 320):
            q = ROOT / p.format(d=d)
            if q.exists() and json.loads(q.read_text())["depth"] == d:
                paths[d] = q
    res = []
    with Pool(5) as pool:
        for d in sorted(paths):
            P = json.loads(paths[d].read_text())
            for t, r in DECISIONS:
                tab = {int(b): v for b, v in P["keys"][KEYS[t]]["fifo"].items()}
                c = first(tab, r) or max(tab)
                w = workers_for(r)[1]
                tested = {}
                def run(b):
                    tested[b] = check(pool, d, t, r, b, w, service=service); return tested[b]["passes"]
                if run(c):
                    while c - 1 >= 2 and run(c - 1):
                        c -= 1
                else:
                    while not run(c + 1):
                        c += 1
                        if c > 40:
                            c = None; break
                    else:
                        c += 1
                rec = {"depth": d, "transfer": t, "rate": r, "workers": w, "table_first": first(tab, r), "count": c,
                       "tested": {b: {"passes": x["passes"], "p99_worst": x["p99_worst"]} for b, x in sorted(tested.items())},
                       "cells": [tested[b] for b in sorted(tested)]}
                res.append(rec)
                print(f"judge {d} {t:4s} {r:5.0f}/s workers {w}: table {rec['table_first']} -> direct {c} "
                      f"{ {b: (x['passes'], round(x['p99_worst'], 1)) for b, x in sorted(tested.items())} }", flush=True)
                Path(out).write_text(json.dumps(res, indent=1))



def band(out, service=None):
    """The pass/fail band around each deciding boundary: the all-seed rule at center +/- 1.0 misses/s in 0.05 steps
    (41 rates). The simulation's random stream depends on the rate (arrival times scale with it), so feasibility near
    the edge is not a single threshold; this reports the highest passing and lowest failing rate in the band and the
    share passing. Centers: the decision rates and the 7-GPU (fixed 46+7) edges."""
    import e20_queue as Q
    w = Q.coord_workers(50, 0.40)[1]
    service = Path(service) if service else ROOT / "runs/phase24e/audit/service-24f.json"
    cells = [(160, "full", 7, 63.3), (160, "none", 7, 50.1), (160, "full", 11, 120.0), (160, "full", 12, 120.0),
             (224, "full", 9, 60.0), (224, "full", 10, 60.0), (224, "none", 12, 70.0), (224, "full", 7, 40.0),
             (320, "full", 13, 60.0), (320, "full", 14, 60.0), (320, "full", 22, 120.0), (320, "full", 23, 120.0),
             (320, "full", 7, 22.75)]
    res = []
    with Pool(5) as pool:
        for d, t, b, c in cells:
            grid = [round(c - 1.0 + 0.05 * i, 2) for i in range(41)]
            got = [check(pool, d, t, r, b, w, service=service) for r in grid]
            ok = [g["rate"] for g in got if g["passes"]]; bad = [g["rate"] for g in got if not g["passes"]]
            rec = {"cell": [d, t, b], "center": c, "pass_share": len(ok) / len(got), "highest_pass": max(ok) if ok else None,
                   "lowest_fail": min(bad) if bad else None, "center_passes": next(g["passes"] for g in got if g["rate"] == round(c, 2)),
                   "grid": [{"rate": g["rate"], "passes": g["passes"], "p99_worst": g["p99_worst"]} for g in got]}
            res.append(rec)
            print(f"{d} {t:4s} billed {b:2d} around {c:6.2f}: pass share {rec['pass_share']:.2f}, highest pass {rec['highest_pass']}, "
                  f"lowest fail {rec['lowest_fail']}, center {'passes' if rec['center_passes'] else 'fails'}", flush=True)
            Path(out).write_text(json.dumps(res, indent=1))



def captured_rows(depth, admit=None):
    """Coordinator rows from the AUDIT-24F §5a capture at this depth: per parent, gather + decode + selection + encoding
    summed over its children; one-way transfer as E20 (round trip less the worker's parse and assembly, halved), the
    mean over the children. In the trace's request order, which is the service file's order."""
    A = Path(admit) if admit else ROOT / "runs/phase24e/audit/admit"
    kids = [l.rstrip("\n").split("\t") for l in open(A / f"parent-{depth}.tsv")]
    tup = [json.loads(l) for l in open(A / f"tuples-{depth}.jsonl")]
    per = {}
    for (i, q, c, n), t in zip(kids, tup):
        assert t["qid"] == q
        p = per.setdefault(int(i), {"qid": q, "coord": 0.0, "ow": []})
        p["coord"] += t["decode_ms"] + t["select_ms"] + t["encode_ms"]
        p["ow"].append(max(0.0, t["rtt_ms"] - (t["worker_parse_us"] + t["worker_assemble_us"]) / 1e3) / 2)
    return [{"qid": p["qid"], "coord": p["coord"], "oneway": sum(p["ow"]) / len(p["ow"])} for _, p in sorted(per.items())]


def _one_cap(args):
    import e26_queue as E
    depth, t, rate, billed, workers, seed, service = args
    S = json.loads(Path(service).read_text())
    svc = {(int(c) if str(c).isdigit() else c): v for c, v in S["keys"][KEYS[t]].items()}
    at = {q: i for i, q in enumerate(S["qids"])}
    rows = [r for r in captured_rows(depth) if r["qid"] in at]        # the benchmark's 20 warm-up requests have no service
    pair = np.array([at[r["qid"]] for r in rows])
    r = E.simulate(rows, svc, depth, rate, workers, billed - 1, seed, False, pair, coord_scale=False)
    r["passes"] = bool(E.passes(r))
    return {k: (float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v) for k, v in r.items()}


def captured(out, service=None, depths="128,160,224,320"):
    """AUDIT-24F §5: the decision walk with the captured per-parent coordinator cost (no depth scaling), each request's
    own service lists (paired by qid). Same seeds, arrivals and pass rule; FIFO; workers bought at the load."""
    from e16_queue import SEEDS
    global np
    import numpy as np
    service = str(service or ROOT / "runs/phase24e/audit/service-24f.json")
    base = {(r["depth"], r["transfer"], r["rate"]): r["count"] for r in json.loads((ROOT / "runs/phase24e/audit/decisions.json").read_text())}
    res = []
    with Pool(5) as pool:
        for d in map(int, depths.split(",")):
            for t, r in DECISIONS:
                c = base.get((d, t, r))
                if c is None:
                    continue
                w = workers_for(r)[1]
                tested = {}
                def run(b):
                    got = pool.map(_one_cap, [(d, t, r, b, w, s, service) for s in SEEDS])
                    tested[b] = {"passes": all(g["passes"] for g in got), "p99_worst": max(g["p99"] for g in got),
                                 "seeds": [{"seed": s, **g} for s, g in zip(SEEDS, got)]}
                    return tested[b]["passes"]
                if run(c):
                    while c - 1 >= 2 and run(c - 1):
                        c -= 1
                else:
                    while not run(c + 1):
                        c += 1
                    c += 1
                res.append({"depth": d, "transfer": t, "rate": r, "workers": w, "e20_coordinator_count": base[(d, t, r)],
                            "captured_count": c, "tested": tested})
                print(f"judge {d} {t:4s} {r:5.0f}/s: E20-coordinator count {base[(d, t, r)]} -> captured + paired {c} "
                      f"{ {b: (x['passes'], round(x['p99_worst'], 1)) for b, x in sorted(tested.items())} }", flush=True)
                Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"counts": counts, "billing": billing, "cells": cells, "boundary": boundary, "service128": service128, "overlap": overlap,
     "decide": decide, "band": band, "captured": captured}[sys.argv[1]](*sys.argv[2:])
