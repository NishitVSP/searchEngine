"""E17 coordinator (E17.md): round 1 merges each shard's retained candidates into the provisional global top K and its
K-th key T; every certificate whose bound can reach T (in the shard's own score unit, rounded conservatively) asks for
a repair of that range with T as floor; round 2 merges the repairs; the result is compared with B0 (each shard's exact
top K over the same frozen domain, merged).
Keys: (score in float units = impact x the shard's score unit, then the lower external id). Server-local reduction is
not simulated here (it changes communication, not results or CPU).
  e17_coordinator.py plan  OUT_DIR SHARD_DIR...     -> OUT_DIR/repair-<i>.jsonl per shard + plan.json
  e17_coordinator.py final OUT_DIR SHARD_DIR...     (after each shard's se e17-repair wrote SHARD_DIR/repairs.jsonl)
Each SHARD_DIR holds e17.jsonl (se e17-shard) and meta.json (its score unit).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

K = 160


def load(d):
    unit = json.loads((Path(d) / "meta.json").read_text())["score_unit"]
    rows = {}
    for l in open(Path(d) / "e17.jsonl"):
        r = json.loads(l)
        rows[r["qid"]] = r
    return unit, rows


def key(hit, unit, shard):
    """Total order, best first: higher float score, then shard, then the shard's internal doc id (the engine's own
    tie order inside a shard)."""
    ext, score, doc = hit
    return (-(score * unit), shard, doc)


def topk(keys, k=K):
    best = {}
    for kk in keys:
        ident = kk[1:]
        if ident in best and best[ident] != kk:
            raise ValueError(f"doc {ident} with two scores")
        best[ident] = kk
    return sorted(best.values())[:k]


def plan(out, dirs):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    shards = [load(d) for d in dirs]
    qs = sorted(shards[0][1])
    stats = {"queries": len(qs), "shards": len(dirs), "repairs": 0, "repaired_shard_queries": 0, "unknown": 0}
    reqs = [[] for _ in dirs]
    thresholds = {}
    for q in qs:
        cand = [key(h, u, i) for i, (u, rows) in enumerate(shards) for h in rows[q]["retained"]]
        init = topk(cand)
        T = -init[-1][0] if len(init) == K else None       # float score of the provisional K-th
        thresholds[q] = T
        for i, (u, rows) in enumerate(shards):
            need = []
            for r, c in rows[q]["certs"]:
                if c is None:
                    continue
                if T is None or c * u >= T - 1e-9:          # conservative: a tie at T is repaired
                    need.append(r)
            if need:
                # admit every score >= T in this shard's units, one unit of slack below
                fl = 0 if T is None else max(0, math.ceil(T / u - 1e-9) - 2)
                reqs[i].append({"qid": q, "floor": fl, "ranges": need})
                stats["repairs"] += len(need); stats["repaired_shard_queries"] += 1
    for i, rq in enumerate(reqs):
        with open(Path(dirs[i]) / "repair-requests.jsonl", "w") as f:
            for r in rq:
                f.write(json.dumps(r) + "\n")
    stats["repaired_shard_share"] = stats["repaired_shard_queries"] / (len(qs) * len(dirs))
    (out / "plan.json").write_text(json.dumps({"stats": stats, "thresholds": thresholds}))
    print(json.dumps(stats))


def final(out, dirs):
    out = Path(out)
    shards = [load(d) for d in dirs]
    reps = []
    for d in dirs:
        rr = {}
        p = Path(d) / "repairs.jsonl"
        if p.exists():
            for l in open(p):
                r = json.loads(l)
                rr[r["qid"]] = r
        reps.append(rr)
    qs = sorted(shards[0][1])
    med = lambda v: float(np.median(v))
    exact_ids = exact_scores = tie_only = e17_ref = b0_ref = 0
    mism_ref = []
    b0_cpu = sh_cpu = rep_cpu = 0.0
    per_q = []
    mism = []
    for q in qs:
        b0 = topk([key(h, u, i) for i, (u, rows) in enumerate(shards) for h in rows[q]["b0"]])
        ref = topk([key(h, u, i) for i, (u, rows) in enumerate(shards) for h in rows[q]["ref"]])   # canonical, tie-complete
        cand = [key(h, u, i) for i, (u, rows) in enumerate(shards) for h in rows[q]["retained"]]
        for i, (u, _) in enumerate(shards):
            if q in reps[i]:
                cand += [key(h, u, i) for h in reps[i][q]["hits"]]
        e17 = topk(cand)
        same_scores = [x[0] for x in b0] == [x[0] for x in e17]
        same_ids = b0 == e17
        exact_scores += same_scores; exact_ids += same_ids
        if same_scores and not same_ids:
            tie_only += 1                                 # same scores, different ids among equal scores
        if not same_scores and len(mism) < 5:
            mism.append(q)
        e17_ref += e17 == ref
        b0_ref += b0 == ref
        if e17 != ref and len(mism_ref) < 5:
            mism_ref.append(q)
        bq = sum(med(rows[q]["b0_us"]) for (_, rows) in shards)
        sq = sum(med(rows[q]["sh_us"]) for (_, rows) in shards)
        rq = sum(med(reps[i][q]["us"]) for i in range(len(dirs)) if q in reps[i])
        b0_cpu += bq; sh_cpu += sq; rep_cpu += rq
        per_q.append(((sq + rq) / bq) if bq else 1.0)
    res = {"queries": len(qs), "shards": len(dirs), "e17_equals_canonical": e17_ref, "b0_equals_canonical": b0_ref,
           "e17_canonical_mismatches": mism_ref, "identical_ids_and_scores": exact_ids, "identical_scores": exact_scores,
           "ties_only_differences": tie_only, "score_mismatch_queries": len(qs) - exact_scores, "first_mismatches": mism,
           "b0_cpu_ms": b0_cpu / 1e3, "shallow_cpu_ms": sh_cpu / 1e3, "repair_cpu_ms": rep_cpu / 1e3,
           "total_cpu_ratio": (sh_cpu + rep_cpu) / b0_cpu, "median_query_cpu_ratio": float(np.median(per_q)),
           "p95_query_cpu_ratio": float(np.percentile(per_q, 95))}
    plan_stats = json.loads((out / "plan.json").read_text())["stats"]
    res.update({"repaired_shard_share": plan_stats["repaired_shard_share"], "repaired_ranges": plan_stats["repairs"]})
    (out / "final.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def summary(out, dirs):
    """Per-shard CPU and work: B0 vs shallow vs repair (median times), evaluated documents, certificate counts."""
    shards = [load(d) for d in dirs]
    med = lambda v: float(np.median(v))
    rows = []
    for d, (u, rr) in zip(dirs, shards):
        reps = {}
        p = Path(d) / "repairs.jsonl"
        if p.exists():
            for l in open(p):
                r = json.loads(l); reps[r["qid"]] = r
        b0 = sum(med(r["b0_us"]) for r in rr.values()); sh = sum(med(r["sh_us"]) for r in rr.values())
        rp = sum(med(x["us"]) for x in reps.values())
        ev_b0 = sum(r["b0_evaluated"] for r in rr.values()); ev_sh = sum(r["sh_evaluated"] for r in rr.values())
        certs = sum(1 for r in rr.values() for _, c in r["certs"] if c is not None)
        rows.append({"shard": Path(d).name, "b0_ms": b0 / 1e3, "shallow_ms": sh / 1e3, "repair_ms": rp / 1e3,
                     "evaluated_b0": ev_b0, "evaluated_shallow": ev_sh, "ranges_with_certificates": certs,
                     "queries_repaired": len(reps)})
    print(json.dumps({"shards": rows}, indent=1))


if __name__ == "__main__":
    {"plan": plan, "final": final, "summary": summary}[sys.argv[1]](sys.argv[2], sys.argv[3:])
