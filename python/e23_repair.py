"""E23a (E23.md): bounded certified repair. Planners over se e17-shard outputs of S shards.

Global order: key = (-(score x unit), shard ordinal, internal doc id), smaller wins (as e17_coordinator.py).
  original   e17_coordinator's rule: repair a range whose certificate score >= T's score (score only).
  corrected  repair a range r only if its best possible key (-(c x unit), shard, lo_r) <= T's key, lo_r = r x ceil(docs/64).
A shard is locally proven when it retains >= m hits and its m-th retained score >= every certificate it emitted (every
omission is witnessed). The repair-count bound ceil(K/m) holds over proven shards; unproven repairs are counted apart.
  hybrid     before round one, a locally unproven shard's floor-run response is replaced by its no-floor response
             (charged: both passes), then the corrected planner.

  e23_repair.py plan PLANNER M OUT FLOOR_DIR... [-- NOFLOOR_DIR...]  writes OUT/<shard>/e17.jsonl (hybrid), repair-requests
  e23_repair.py final OUT DIR...                                      e17_coordinator.final-like exactness + bound report
  e23_repair.py fixture                                               synthetic adversarial cases (asserts)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

K = 160
NRANGES = 64


def load(d):
    meta = json.loads((Path(d) / "meta.json").read_text())
    rows = {}
    for l in open(Path(d) / "e17.jsonl"):
        r = json.loads(l)
        rows[r["qid"]] = r
    return meta["score_unit"], int(meta["docs"]), rows


def key(hit, unit, shard):
    ext, score, doc = hit
    return (-(score * unit), shard, doc)


def topk(keys, k=K):
    best = {}
    for kk in keys:
        best[kk[1:]] = kk
    return sorted(best.values())[:k]


def proven_local(row, m):
    """Every certificate is witnessed by m retained, fully scored hits at least as high."""
    certs = [c for _, c in row["certs"] if c is not None]
    if not certs:
        return True
    scores = sorted((h[1] for h in row["retained"]), reverse=True)
    return len(scores) >= m and scores[m - 1] >= max(certs)


def needed(planner, c, u, shard, r, rl, T, Tkey):
    if c is None:
        return False
    if T is None:
        return True
    if planner == "original":
        return c * u >= T - 1e-9
    return (-(c * u), shard, r * rl) <= Tkey


def plan_rows(planner, m, shards):
    """shards: [(unit, docs, rows)]. Returns per-shard request lists and statistics."""
    qs = sorted(shards[0][2])
    reqs = [[] for _ in shards]
    st = {"queries": len(qs), "shards": len(shards), "repairs": 0, "repaired_shard_queries": 0,
          "unproven_shard_queries": 0, "unproven_repairs": 0, "bound_violations": 0, "max_repaired_proven": 0,
          "bound": math.ceil(K / m)}
    for q in qs:
        init = topk([key(h, u, i) for i, (u, _, rows) in enumerate(shards) for h in rows[q]["retained"]])
        Tkey = init[-1] if len(init) == K else None
        T = -Tkey[0] if Tkey else None
        repaired_proven = 0
        for i, (u, docs, rows) in enumerate(shards):
            row = rows[q]
            rl = math.ceil(docs / NRANGES)
            need = [r for r, c in row["certs"] if needed(planner, c, u, i, r, rl, T, Tkey)]
            ok = proven_local(row, m)
            st["unproven_shard_queries"] += not ok
            if need:
                fl = 0 if T is None else max(0, math.ceil(T / u - 1e-9) - 2)
                reqs[i].append({"qid": q, "floor": fl, "ranges": need})
                st["repairs"] += len(need); st["repaired_shard_queries"] += 1
                if ok:
                    repaired_proven += 1
                else:
                    st["unproven_repairs"] += 1
        st["max_repaired_proven"] = max(st["max_repaired_proven"], repaired_proven)
        if Tkey is not None and planner != "original" and repaired_proven > st["bound"]:
            st["bound_violations"] += 1
    st["repaired_shard_share"] = st["repaired_shard_queries"] / max(1, len(qs) * len(shards))
    return reqs, st


def plan(planner, m, out, *dirs):
    m = int(m)
    out = Path(out)
    if "--" in dirs:
        i = dirs.index("--")
        fdirs, ndirs = dirs[:i], dirs[i + 1:]
    else:
        fdirs, ndirs = dirs, ()
    shards = [load(d) for d in fdirs]
    rerun = 0
    if planner == "hybrid":
        nos = [load(d) for d in ndirs]
        for (u, docs, rows), (_, _, nrows) in zip(shards, nos):
            for q, row in rows.items():
                if not proven_local(row, m):
                    nr = dict(nrows[q])
                    nr["sh_us"] = [a + b for a, b in zip(row["sh_us"], nr["sh_us"])]   # both passes charged
                    nr["rerun_no_floor"] = True
                    rows[q] = nr
                    rerun += 1
    reqs, st = plan_rows("corrected" if planner == "hybrid" else planner, m, shards)
    st["planner"] = planner
    st["no_floor_reruns"] = rerun
    for i, d in enumerate(fdirs):
        od = out / Path(d).name
        od.mkdir(parents=True, exist_ok=True)
        (od / "meta.json").write_text((Path(d) / "meta.json").read_text())
        with open(od / "e17.jsonl", "w") as f:
            for q in sorted(shards[i][2]):
                f.write(json.dumps(shards[i][2][q]) + "\n")
        with open(od / "repair-requests.jsonl", "w") as f:
            for r in reqs[i]:
                f.write(json.dumps(r) + "\n")
    (out / "plan.json").write_text(json.dumps(st, indent=1))
    print(json.dumps(st))


def final(out, *dirs):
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
    qs = sorted(shards[0][2])
    exact = 0
    mism = []
    b0_cpu = sh_cpu = rep_cpu = 0.0
    per_q = []
    med = lambda v: float(np.median(v)) if v else 0.0
    for q in qs:
        ref = topk([key(h, u, i) for i, (u, _, rows) in enumerate(shards) for h in rows[q]["ref"]])
        cand = [key(h, u, i) for i, (u, _, rows) in enumerate(shards) for h in rows[q]["retained"]]
        for i, (u, _, _) in enumerate(shards):
            if q in reps[i]:
                cand += [key(h, u, i) for h in reps[i][q]["hits"]]
        got = topk(cand)
        exact += got == ref
        if got != ref and len(mism) < 10:
            mism.append(q)
        bq = sum(med(rows[q]["b0_us"]) for (_, _, rows) in shards)
        sq = sum(med(rows[q]["sh_us"]) for (_, _, rows) in shards)
        rq = sum(med(reps[i][q]["us"]) for i in range(len(dirs)) if q in reps[i])
        b0_cpu += bq; sh_cpu += sq; rep_cpu += rq
        per_q.append((sq + rq) / bq if bq else 1.0)
    st = json.loads((out / "plan.json").read_text())
    res = {**st, "exact_vs_canonical": exact, "mismatches": mism, "b0_cpu_ms": b0_cpu / 1e3, "shallow_cpu_ms": sh_cpu / 1e3,
           "repair_cpu_ms": rep_cpu / 1e3, "repair_over_shallow": rep_cpu / sh_cpu if sh_cpu else None,
           "total_cpu_ratio": (sh_cpu + rep_cpu) / b0_cpu if b0_cpu else None,
           "median_query_ratio": float(np.median(per_q)), "p95_query_ratio": float(np.percentile(per_q, 95))}
    (out / "final.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "mismatches"}))


def fixture():
    """Directive 23c-24 §5.2: 953 shards, each retaining four score-7 documents with a certificate of 7."""
    m, S = 4, 953
    shards = []
    for s in range(S):
        rows = {"q": {"retained": [[s * 10 + j, 7, j] for j in range(4)], "certs": [[0, 7]], "b0": [], "ref": [],
                      "b0_us": [1.0], "sh_us": [1.0]}}
        shards.append((1.0, 64 * 1000, rows))      # unit 1, range length 1,000: range 0 spans internal ids [0, 1000)
    _, st_o = plan_rows("original", m, shards)
    _, st_c = plan_rows("corrected", m, shards)
    assert st_o["repaired_shard_queries"] == 953, st_o
    assert st_c["repaired_shard_queries"] == 40, st_c          # shards 0..39: lo = 0 precedes (-7, 39, 3)
    assert st_c["bound_violations"] == 0 and st_c["max_repaired_proven"] == 40
    # the directive's reference function on the same keys
    def repair_needed(upper, shard, lo, kth, proven=True):
        if not proven:
            return True
        if upper is None:
            return False
        if kth is None:
            return True
        return (-upper, shard, lo) <= kth
    t = (-7, 39, 3)
    assert sum(repair_needed(7, s, 0, t) for s in range(953)) == 40
    assert not repair_needed(7, 39, 4, t)
    assert repair_needed(None, 40, 0, t, proven=False)
    # an unproven shard (fewer than m witnesses) is counted apart and still repaired
    rows = {"q": {"retained": [[1, 9, 0]], "certs": [[0, 8]], "b0": [], "ref": [], "b0_us": [1.0], "sh_us": [1.0]}}
    assert not proven_local(rows["q"], 4)
    print(json.dumps({"original_repairs": st_o["repaired_shard_queries"], "corrected_repairs": st_c["repaired_shard_queries"],
                      "bound": st_c["bound"], "ok": True}))


if __name__ == "__main__":
    {"plan": plan, "final": final, "fixture": fixture}[sys.argv[1]](*sys.argv[2:])
