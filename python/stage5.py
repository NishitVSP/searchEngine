"""Stage 5 (E10-REVIEW.md Test 3): capped-RAM web timing of W at 105M FineWeb pages. Helpers for
.github/workflows/e10-stage5.yml and scripts/stage5-time.sh.

  stage5.py synth IDX STORE NQ QVEC     sketch.bin (48 B/page) in IDX, the prefix store (194 B/page) at STORE and
                                         NQ x 384 query vectors: random bytes in the exact layouts (read cost
                                         depends on layout and size, not on content)
  stage5.py offsets IDX RUN OUT          byte offsets of each query's W top 160 in the prefix store (int64 .npy)
  stage5.py gather STORE OFFS            time reading those records, one query at a time (JSON)
  stage5.py infer RT ROUTER              time the router model per query on RT/dev.feat.jsonl (JSON)
  stage5.py merge                        time a coordinator merge of 23 shard lists of 160 (JSON)
  stage5.py queue                        judge queues at sustained and peak miss traffic (JSON)
  stage5.py report OUT                   summary.md / summary.json from the timing files
"""

import heapq
import json
import math
import os
import resource
import statistics
import sys
import time
from pathlib import Path

import numpy as np

PREFIX_BYTES = 194  # 96 WordPiece ids x 2 bytes + a 2-byte length
SKETCH_BYTES = 48
LOCAL_SSD_READ_MS = 0.272  # E3g: one random 4 KB read on a local SSD
MODEL_BASE_NS = 0.526 * 0.322  # probe_frac x ns_per_doc of the cost model: the base's ns per page
DEPTH = 160


def majflt():
    return resource.getrusage(resource.RUSAGE_SELF).ru_majflt


def synth(idx, store, nq, qvec):
    idx = Path(idx)
    docs = json.loads((idx / "meta.json").read_text())["docs"]
    rng = np.random.default_rng(5)
    chunk = 1 << 26
    with open(idx / "sketch.bin", "wb") as f:
        f.write(b"SESK" + (SKETCH_BYTES * 8).to_bytes(4, "little") + docs.to_bytes(4, "little"))
        left = docs * SKETCH_BYTES
        while left:
            n = min(chunk, left)
            f.write(rng.bytes(n))
            left -= n
    with open(store, "wb") as f:
        left = docs * PREFIX_BYTES
        while left:
            n = min(chunk, left)
            f.write(rng.bytes(n))
            left -= n
    np.save(qvec, rng.standard_normal((int(nq), 384)).astype(np.float32))
    print(json.dumps({"docs": docs, "sketch_bytes": docs * SKETCH_BYTES, "store_bytes": docs * PREFIX_BYTES}))


def offsets(idx, run, out):
    ext = np.fromfile(Path(idx) / "docs.bin", dtype="<u8")
    order = np.argsort(ext, kind="stable")
    srt = ext[order]
    by = {}
    for line in open(run):
        q, _, d, r, *_ = line.split()
        by.setdefault(q, []).append((int(r), int(d)))
    rows = np.full((len(by), DEPTH), -1, dtype=np.int64)
    for i, (q, v) in enumerate(by.items()):
        e = np.array([d for _, d in sorted(v)][:DEPTH], dtype=np.uint64)
        pos = np.searchsorted(srt, e)
        assert (srt[pos] == e).all(), "run lists a page the index does not have"
        rows[i, : len(e)] = order[pos].astype(np.int64) * PREFIX_BYTES
    np.save(out, rows)
    print(json.dumps({"queries": len(by), "records": int((rows >= 0).sum())}))


def ids(idx, run, out):
    """Each query's W top 160 as internal doc ids, one query per line (for se prefix-bench --ids)."""
    ext = np.fromfile(Path(idx) / "docs.bin", dtype="<u8")
    order = np.argsort(ext, kind="stable")
    srt = ext[order]
    by = {}
    for line in open(run):
        q, _, d, r, *_ = line.split()
        by.setdefault(q, []).append((int(r), int(d)))
    with open(out, "w") as f:
        for q, v in by.items():
            e = np.array([d for _, d in sorted(v)][:DEPTH], dtype=np.uint64)
            pos = np.searchsorted(srt, e)
            assert (srt[pos] == e).all()
            f.write(" ".join(str(int(x)) for x in order[pos]) + "\n")
    print(json.dumps({"queries": len(by)}))


def gather(store, offs):
    rows = np.load(offs)
    fd = os.open(store, os.O_RDONLY)
    ms, f0 = [], majflt()
    for row in rows:
        t = time.perf_counter()
        for off in row:
            if off >= 0:
                os.pread(fd, PREFIX_BYTES, int(off))
        ms.append((time.perf_counter() - t) * 1e3)
    faults = majflt() - f0
    os.close(fd)
    n = len(rows)
    print(json.dumps({"queries": n, "records_per_query": float((rows >= 0).sum() / n), "mean_ms": float(np.mean(ms)),
                      "p99_ms": float(np.percentile(ms, 99)), "major_faults": faults / n}))


def infer(rt, model_file):
    import lightgbm as lgb
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from router import features, load
    model = lgb.Booster(model_file=model_file)
    f, _ = load(Path(rt), "dev", 64)
    ms = []
    for _ in range(2):  # the first pass warms up
        ms = []
        for ub, mass in f.values():
            t = time.perf_counter()
            np.argsort(-model.predict(features(ub, mass), num_iteration=model.best_iteration or None), kind="stable")
            ms.append((time.perf_counter() - t) * 1e3)
    print(json.dumps({"queries": len(ms), "mean_ms": float(np.mean(ms)), "p99_ms": float(np.percentile(ms, 99))}))


def merge():
    rng = np.random.default_rng(3)
    ms = []
    for _ in range(2000):
        lists = [sorted(((-s, i * 1000 + j) for j, s in enumerate(rng.random(DEPTH))), key=lambda x: x[0]) for i in range(23)]
        t = time.perf_counter()
        top = list(heapq.merge(*lists))[:DEPTH]
        ms.append((time.perf_counter() - t) * 1e3)
    assert len(top) == DEPTH
    print(json.dumps({"shards": 23, "depth": DEPTH, "mean_ms": float(np.mean(ms))}))


def queue(seconds=3600, seed=9):
    """Poisson misses, each needing DEPTH judge pairs, sent to the GPU with the least work queued.
    Fleet: 50 q/s x 0.6 misses = 30/s sustained, 60/s at a 2x peak; 4 GEX45 judges (3 + 1 spare)."""
    res = {}
    for name, pairs_s in (("gex45_assumed_4000", 4000.0), ("rtx3050_measured_2972", 2972.0)):
        for load, rate in (("sustained", 30.0), ("peak", 60.0)):
            for gpus in (3, 4):
                rng = np.random.default_rng(seed)
                free = [0.0] * gpus
                t, waits = 0.0, []
                svc = DEPTH / pairs_s
                while t < seconds:
                    t += rng.exponential(1 / rate)
                    g = min(range(gpus), key=lambda i: free[i])
                    start = max(t, free[g])
                    free[g] = start + svc
                    waits.append(free[g] - t)
                w = np.array(waits[len(waits) // 10:]) * 1e3
                rho = rate * svc / gpus
                res[f"{name}-{load}-{gpus}gpu"] = {"rho": rho, "mean_ms": float(w.mean()), "p99_ms": float(np.percentile(w, 99)),
                                                   "max_ms": float(w.max()), "stable": rho < 1}
    print(json.dumps(res, indent=1))


def report(out):
    out = Path(out)
    docs = json.loads((out / "index.json").read_text())["docs"]
    caps = ["none", "r12", "r5"]
    med = lambda xs: statistics.median(xs) if xs else float("nan")
    def series(prefix, key, cap):
        return [json.loads(f.read_text())[key] for f in sorted(out.glob(f"{prefix}-{cap}-r*.json"))]
    t, flt, thr = {}, {}, {}
    for c in ("base", "W", "FINAL"):
        for cap in caps:
            t[c, cap] = med(series(c, "mean_ms", cap))
            flt[c, cap] = med(series(c, "latency_major_faults", cap))
            thr[c, cap] = med(series(c, "throughput_qps", cap))
    rt = {cap: med(series("route", "mean_ms", cap)) for cap in caps}
    rtf = {cap: med(series("route", "major_faults", cap)) for cap in caps}
    ga = {cap: med(series("gather", "mean_ms", cap)) for cap in caps}
    gaf = {cap: med(series("gather", "major_faults", cap)) for cap in caps}
    infer_ms = json.loads((out / "infer.json").read_text())["mean_ms"]
    merge_ms = json.loads((out / "merge.json").read_text())["mean_ms"]
    model = lambda c, cap: t[c, "none"] + max(0.0, flt[c, cap] - flt[c, "none"]) * LOCAL_SSD_READ_MS
    route_model = lambda cap: rt["none"] + max(0.0, rtf[cap] - rtf["none"]) * LOCAL_SSD_READ_MS + infer_ms
    base_model_ms = MODEL_BASE_NS * docs / 1e6
    rows, ratios = [], {"existing": 0.911}
    for cap in ("r12", "r5"):
        w = model("W", cap) + route_model(cap)
        ratios[f"rel_{cap}"] = w / model("base", cap)
        ratios[f"abs_{cap}"] = w / base_model_ms
    r_star = max(ratios.values())
    gather_model = ga["none"] + max(0.0, gaf["r5"] - gaf["none"]) * LOCAL_SSD_READ_MS
    router_ms = gather_model + merge_ms
    rep = {"docs": docs, "mean_ms": {f"{c}-{cap}": t[c, cap] for c, cap in t}, "faults": {f"{c}-{cap}": flt[c, cap] for c, cap in flt},
           "throughput_qps": {f"{c}-{cap}": thr[c, cap] for c, cap in thr}, "route_ms": rt, "route_faults": rtf,
           "infer_ms": infer_ms, "gather_ms": ga, "gather_faults": gaf, "merge_ms": merge_ms,
           "model_ms": {f"{c}-{cap}": model(c, cap) for c in ("base", "W", "FINAL") for cap in caps},
           "route_model_ms": {cap: route_model(cap) for cap in caps}, "base_model_ms": base_model_ms,
           "ratios": ratios, "r_star": r_star, "router_ms_per_miss": router_ms}
    (out / "summary.json").write_text(json.dumps(rep, indent=1))
    nq = json.loads((out / "offsets.json").read_text())["queries"]
    reps = len(list(out.glob("base-none-r*.json")))
    caps_txt = (out / "caps.txt").read_text().strip()
    md = [f"Stage 5 at {docs:,} FineWeb pages (unpruned, bisected, 8-bit impacts, hybrid codec, text + URL), {nq:,} MS MARCO dev "
          f"queries, medians of {reps} interleaved repetitions. {caps_txt} (12% and 5% of 593 B/page); warm-up and measured passes in one capped group.\n",
          "| Config | ms, all in RAM | ms, 12% | ms, 5% | disk reads/query, none / 12% / 5% | model ms, 12% | model ms, 5% | q/s, 4 threads, 5% |",
          "|---|---:|---:|---:|---|---:|---:|---:|"]
    for c in ("base", "W", "FINAL"):
        md.append(f"| {c} | {t[c, 'none']:.2f} | {t[c, 'r12']:.2f} | {t[c, 'r5']:.2f} | {flt[c, 'none']:.1f} / {flt[c, 'r12']:.1f} / {flt[c, 'r5']:.1f} | "
                  f"{model(c, 'r12'):.2f} | {model(c, 'r5'):.2f} | {thr[c, 'r5']:.1f} |")
    md += ["", f"Routing per shard-query (features from rstats-64.bin + router model): {rt['none']:.3f} / {rt['r12']:.3f} / {rt['r5']:.3f} ms "
           f"(features, none / 12% / 5%) + {infer_ms:.3f} ms model (Python LightGBM).",
           f"Prefix gather, 160 records: {ga['none']:.2f} / {ga['r12']:.2f} / {ga['r5']:.2f} ms, {gaf['r5']:.1f} disk reads at 5%; coordinator merge {merge_ms:.3f} ms.",
           "", "Model ms = time with all in RAM + extra disk reads x 0.272 ms (E3g local SSD). "
           f"The model's base is {base_model_ms:.2f} ms per query at this size (0.526 x 0.322 ns/page).", "",
           "| Ratio | Value |", "|---|---:|"]
    for k, v in ratios.items():
        md.append(f"| {k} | {v:.3f} |")
    md += ["", f"**Conservative ratio r* = {r_star:.3f}** (limit 0.990). Coordinator charge per miss: {router_ms:.2f} ms."]
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"synth": synth, "offsets": offsets, "ids": ids, "gather": gather, "infer": infer, "merge": merge, "queue": queue, "report": report}[cmd](*args)
