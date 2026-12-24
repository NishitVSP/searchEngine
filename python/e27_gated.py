"""E27 Gate D (24F §3D, §10; E27.md round 25A.4): the learned-128 arm's measured inputs, queue and price.

  e27_gated.py select WEB320.jsonl IDS320.tsv OUTDIR      the frozen Credit model (refit, hash-checked) on the 1,000-request
                                                          web calibration trace: features from each row's E13g input
                                                          and integer BM25 score, 48 pinned + 80 chosen; chunk file
                                                          c128L.jsonl (actual selected sequences) and per-request
                                                          feature + inference CPU time (process time, Python)
  e27_gated.py service BENCHDIR OUT.json                  GEX45 projection of c128L relative to the same session's 160
                                                          control (AUDIT-24F R4 method), appended to service-24f.json
  e27_gated.py decide SERVICE.json OUT.json               the direct decision walk at 60/90/120 (full) and 70/105/140
                                                          (none) for the learned arm: coordinator = captured 320-row
                                                          gather + decode + selection, 128-row encoding and the measured
                                                          feature + inference time, paired by qid with the service lists
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def select(web, ids, outdir):
    import hashlib
    import e27_v1 as V
    from e27_features import features
    from e27_pool import choose
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    gate_c = json.loads((ROOT / "runs/phase25a/e27/gate-c.json").read_text())
    models = V.fit_models(Path.home() / "se-runs/e27", Path.home() / "se-runs/e27/judge", "t2ktrain", Path.home() / "se-runs/e27/t2ktrain.qrels")
    mh = {k: hashlib.sha256(m.model_to_string().encode()).hexdigest()[:16] for k, m in models.items()}
    if mh["credit"] != gate_c["model_sha256_16"]["credit"]:
        raise SystemExit("Credit model differs from Gate C")
    score = {}
    for l in open(ids):
        q, rest = l.rstrip("\n").split("\t", 1)
        score[q] = {x.split(":")[2]: int(x.split(":")[1]) for x in rest.split()}
    rows, cpu, outside = [], [], []
    for l in open(web):
        r = json.loads(l)
        bm = [float(score[r["qid"]][k]) for k in r["keys"]]
        t0 = time.process_time()
        F = features(r["q"], r["docs"], bm)
        pred = models["credit"].predict(np.asarray(F[48:], dtype=np.float32))
        sel = choose(list(range(len(r["keys"]))), list(map(float, pred)))
        cpu.append((time.process_time() - t0) * 1e3)
        outside.append(sum(i >= 160 for i in sel))
        rows.append({**r, "keys": [r["keys"][i] for i in sel], "docs": [r["docs"][i] for i in sel]})
    with open(outdir / "c128L.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    res = {"requests": len(rows), "credit_sha256_16": mh["credit"], "feature_inference_cpu_ms": {"mean": float(np.mean(cpu)), "p50": float(np.median(cpu)),
           "p95": float(np.percentile(cpu, 95))}, "admitted_outside_first160_median": float(np.median(outside)),
           "per_request_cpu_ms": cpu, "qids": [r["qid"] for r in rows]}
    (outdir / "select.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("per_request_cpu_ms", "qids")}))


def service(bench_dir, out):
    import audit24f as A
    B = Path(bench_dir)
    g = lambda n: np.array(json.loads((B / f"bench-{n}.json").read_text())["service_ms"]["vec+pad=len8+b=160+compile"])
    spec = json.loads((ROOT / "runs/phase16-e16/queue-spec.json").read_text())
    s, asm = spec["speedup_gpu_part"], spec["laptop"]["opt_assembly_sort_ms"]
    c160, cL = g("c160a"), g("c128L")
    hist = 160 / 2143.0 * 1e3
    S = json.loads((ROOT / "runs/phase24e/audit/service-24f.json").read_text())
    S["source"] += "; 128L (E27 Gate D): Credit-selected 128 rows, same-session ratio to a 160-row control"
    S["laptop_mean_ms"]["c128L"] = float(cL.mean()); S["laptop_mean_ms"]["c160a_control_gated"] = float(c160.mean())
    for lab, f in (("none", 1.0), ("half", 1 + (s - 1) / 2), ("full", s)):
        S["keys"][f"GEX45, {lab} transfer"]["128L"] = ((np.maximum(cL - asm, 0.05) / (c160 - asm).mean() * hist / f) + asm).tolist()
    S["S4_device_time_ratio_128L_160"] = float(cL.mean() / c160.mean())
    Path(out).write_text(json.dumps(S, indent=1))
    print(json.dumps({"S4": S["S4_device_time_ratio_128L_160"], "laptop_ms": [float(c160.mean()), float(cL.mean())]}))


FEATURE_MS = None      # sensitivity override of the measured feature + inference time (None = measured, per request)


def coord_rows():
    """Per request (trace order): captured 320-row gather+decode+selection, 128-row encoding (captured at 128), the
    measured feature + inference time; one-way as the 160 capture."""
    import audit24f as A
    sel = json.loads((ROOT / "runs/phase25a/e27/gated/select.json").read_text())
    cpu = dict(zip(sel["qids"], sel["per_request_cpu_ms"]))
    r320 = {r["qid"]: r for r in A.captured_rows(320)}
    adm = ROOT / "runs/phase24e/audit/admit"
    enc128 = {json.loads(l)["qid"]: json.loads(l)["encode_ms"] for l in open(adm / "tuples-128.jsonl")}
    dec320 = {}
    kids = [l.rstrip("\n").split("\t") for l in open(adm / "parent-320.tsv")]
    for (i, q, c, n), l in zip(kids, open(adm / "tuples-320.jsonl")):
        t = json.loads(l)
        dec320[q] = dec320.get(q, 0.0) + t["decode_ms"] + t["select_ms"]
    rows = []
    for q in r320:
        f = cpu.get(q, float(np.median(sel["per_request_cpu_ms"]))) if FEATURE_MS is None else FEATURE_MS
        rows.append({"qid": q, "coord": dec320[q] + enc128[q] + f,
                     "oneway": r320[q]["oneway"]})
    return rows


def _one(args):
    import e26_queue as E
    global FEATURE_MS
    depth_key, t, rate, billed, workers, seed, service = args[:7]
    FEATURE_MS = args[7] if len(args) > 7 else None
    S = json.loads(Path(service).read_text())
    keys = {"full": "GEX45, full transfer", "half": "GEX45, half transfer", "none": "GEX45, none transfer"}
    lst = S["keys"][keys[t]][depth_key]
    at = {q: i for i, q in enumerate(S["qids"])}
    rows = [r for r in coord_rows() if r["qid"] in at]
    pair = np.array([at[r["qid"]] for r in rows])
    svc = {128: lst}
    r = E.simulate(rows, svc, 128, rate, workers, billed - 1, seed, False, pair, coord_scale=False)
    r["passes"] = bool(E.passes(r))
    return r


def decide(service, out, feature_ms="measured"):
    from multiprocessing import Pool
    from e16_queue import SEEDS
    import audit24f as A
    res = []
    with Pool(5) as pool:
        for t, r in A.DECISIONS:
            w = A.workers_for(r)[1]
            c = 6 if t == "full" else 8
            tested = {}
            def run(b):
                fm = None if feature_ms == "measured" else float(feature_ms)
                got = pool.map(_one, [("128L", t, r, b, w, s, service, fm) for s in SEEDS])
                tested[b] = {"passes": all(g["passes"] for g in got), "p99_worst": max(g["p99"] for g in got)}
                return tested[b]["passes"]
            start = c
            if run(c):
                while c - 1 >= 2 and run(c - 1):
                    c -= 1
            else:
                while c < start + 3 and not run(c + 1):   # 25A §3: stop three GPUs beyond the start; then unresolved
                    c += 1
                c = c + 1 if tested.get(c + 1, {}).get("passes") else None
            res.append({"transfer": t, "rate": r, "workers": w, "count": c, "unresolved": c is None, "feature_ms": feature_ms,
                        "tested": tested})
            print(t, r, c, {b: (x["passes"], round(x["p99_worst"], 1)) for b, x in sorted(tested.items())}, flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


def boundary7(service, out, feature_ms="measured"):
    """The 7-billed-GPU judge limit of the learned arm (full transfer): bisection to .25 misses/s, all five seeds pass,
    coordinator workers bought at the load; the old point rule (a diagnostic, as AUDIT-24F)."""
    from multiprocessing import Pool
    from e16_queue import SEEDS
    import audit24f as A
    import e20_queue as Q
    fm = None if feature_ms == "measured" else float(feature_ms)
    def ok(pool, r):
        w = Q.coord_workers(r / 1.2, 0.40)[1]
        return all(g["passes"] for g in pool.map(_one, [("128L", "full", r, 7, w, s, service, fm) for s in SEEDS]))
    with Pool(5) as pool:
        lo, hi = 10.0, 120.0
        if not ok(pool, lo):
            res = {"last_pass": None, "first_fail": lo, "feature_ms": feature_ms, "note": "fails at 10 misses/s"}
        else:
            while hi - lo > 0.25:
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if ok(pool, mid) else (lo, mid)
            res = {"last_pass": lo, "first_fail": hi, "feature_ms": feature_ms}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def price(decisions, b7, out):
    """S5-S7: the learned arm (retained 160, certified 160, gather 320, judge 128) against Q+1/160, fixed profile, both
    views; billed GPUs from the direct decision walk; the fixed 46+7 judge limit from boundary7."""
    import importlib, os
    import frontier_24e as F
    import frontier_24f as G
    R = ROOT; A = R / "runs/phase24e/audit"; sweep = R / "runs/phase24e/depth/sweep/summary.json"
    meas, unit = F.measured(sweep)
    tables, _ = G.load_tables(A / "tables-consistent.json")
    dec = {(r["depth"], r["transfer"], r["rate"]): r["count"] for r in json.loads((A / "decisions.json").read_text()) if r.get("count")}
    os.environ["FRONTIER_PROFILE"] = "fixed"
    import capacity_frontier as cf
    cf = importlib.reload(cf)
    arms, _ = G.arms(meas, unit, G.b0_at(sweep), tables, dec)
    base = arms["Q+1/160"]
    fsel = json.loads((R / "runs/phase25a/e27/gated/select.json").read_text())["feature_inference_cpu_ms"]["p50"]
    # coordinator charge: routing 2.41 + gather/decode/selection over 320 rows (the cost model's 5.55 ms per 160) + the
    # measured Python feature and inference time (labelled: no Rust implementation)
    D = json.loads(Path(decisions).read_text())
    fm = D[0].get("feature_ms", "measured")
    if fm != "measured":
        fsel = float(fm)
    learned = dict(base, gather=320, depth=128, parent_tables=tables[128], coord_ms=2.41 + (2.64 + 2.91) * 2 + fsel,
                   exact_counts={f"{G.THR[d['transfer']]}|{round(float(d['rate']), 6)}": d["count"] for d in D if d["count"]})
    unresolved = [(d["transfer"], d["rate"]) for d in D if not d["count"]]
    lim7 = json.loads(Path(b7).read_text())["last_pass"] or 0.0
    res = {}
    for name, a in (("Q+1/160", base), ("Q+1/learned128", learned)):
        row = {}
        for q in (50, 75, 100):
            bA, bB = cf.bill(a, "A", q, {}, {}), cf.bill(a, "B", q, {}, {})
            S, Gp = max(bA["servers"], bB["servers"]), max(bA["gpus"], bB["gpus"])
            tot = max(bA["total_exact"] + (S - bA["servers"]) * cf.SERVER + (Gp - bA["gpus"]) * cf.GPU,
                      bB["total_exact"] + (S - bB["servers"]) * cf.SERVER + (Gp - bB["gpus"]) * cf.GPU)
            row[str(q)] = [round(tot, 2), S, Gp]
        lo = 0.0; hi = 200.0
        for view in ("A", "B"):
            l, h = 0.0, 200.0
            for _ in range(30):
                mid = (l + h) / 2
                b = cf.bill({**a, "exact_counts": {}}, view, mid, {}, {})
                l, h = (mid, h) if b and b["servers"] <= 46 else (l, mid)
            row[f"servers_limit_{view}"] = round(l, 2)
        row["judge_limit_7"] = round((lim7 if name != "Q+1/160" else 63.27) / 1.2, 2)
        row["fixed_46_7"] = {v: min(row[f"servers_limit_{v}"], row["judge_limit_7"]) for v in ("A", "B")}
        res[name] = row
    # a load whose full (q x 1.2) or none (q x 1.4) cell has no passing count within +3 GPUs has no valid learned bill
    for q in ("50", "75", "100"):
        bad = [c for c in unresolved if abs(c[1] - float(q) * (1.2 if c[0] == "full" else 1.4)) < 1e-6]
        if bad:
            res["Q+1/learned128"][q] = None
    res["learned_unresolved_cells"] = unresolved
    res["feature_ms"] = fm
    if unresolved:
        res["note"] = "cells without a passing count up to three GPUs beyond the start are unresolved; their bills fall back to the 128-prefix table and are not valid"
    b, l = res["Q+1/160"], res["Q+1/learned128"]
    res["S5_billed_gpus_50"] = l["50"][2] if l["50"] else None
    res["S6_fixed_ratio"] = {v: l["fixed_46_7"][v] / b["fixed_46_7"][v] for v in ("A", "B")}
    res["S7_bill_delta_50"] = l["50"][0] - b["50"][0] if l["50"] else None
    g = {"capacity_ge_5pct": min(res["S6_fixed_ratio"].values()) >= 1.05,
         "gpu_saved": any(l[q] and l[q][2] < b[q][2] for q in ("50", "75", "100"))}
    res["gate_d"] = {"conditions": g, "passes": any(g.values()), "note": "the quality-at-no-cost condition is moot: Credit failed the v1 mechanism gate"}
    os.environ["FRONTIER_PROFILE"] = "legacy"
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"select": select, "service": service, "decide": decide, "boundary7": boundary7, "price": price}[sys.argv[1]](*sys.argv[2:])
