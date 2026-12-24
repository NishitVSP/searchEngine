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
        rows.append({"qid": q, "coord": dec320[q] + enc128[q] + cpu.get(q, float(np.median(sel["per_request_cpu_ms"]))),
                     "oneway": r320[q]["oneway"]})
    return rows


def _one(args):
    import e26_queue as E
    depth_key, t, rate, billed, workers, seed, service = args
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


def decide(service, out):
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
                got = pool.map(_one, [("128L", t, r, b, w, s, service) for s in SEEDS])
                tested[b] = {"passes": all(g["passes"] for g in got), "p99_worst": max(g["p99"] for g in got)}
                return tested[b]["passes"]
            if run(c):
                while c - 1 >= 2 and run(c - 1):
                    c -= 1
            else:
                while not run(c + 1):
                    c += 1
                c += 1
            res.append({"transfer": t, "rate": r, "workers": w, "count": c, "tested": tested})
            print(t, r, c, {b: (x["passes"], round(x["p99_worst"], 1)) for b, x in sorted(tested.items())}, flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"select": select, "service": service, "decide": decide}[sys.argv[1]](*sys.argv[2:])
