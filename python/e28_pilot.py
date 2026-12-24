"""E28 pilot (25A §7), training data only; runs after every E27 choice is locked (REGISTRY-25A.md §E28).

  e28_pilot.py merge ROOT SET OUT.pkl         per query: the 14 shards' e28-trace rows merged in canonical order
                                              (-score x unit, shard ordinal, internal id), per-term contributions in
                                              exact rationals (integer x Fraction(score unit)), terms aligned by string
  e28_pilot.py pilot MERGED.pkl QRELS OUT.json   steps 1-2 on the first 400 training ids (frozen permutation positions
                                              400-799): the opportunity screen, then the reserve ranking and its stops
  e28_pilot.py extend MERGED.pkl QRELS OUT.json  step 3-4 on all 1,600 at depth 1,000, against the registered controls
Definitions: plain = BM25 ranks 1-160 of the Q+3 domain; candidate pool = ranks 145 onward; solved = a known positive
(binary train qrel) in the 160 output slots; R(d) = python/e28_overtake.reserve, exact.
"""
import json
import pickle
import sys
from collections import Counter
from fractions import Fraction as Fr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e28_overtake import overtake, reserve  # noqa: E402

SHARDS = 14


def merge(root, s, out):
    root = Path(root) / s
    units = {i: Fr(json.loads((root / f"x/{i}/meta.json").read_text())["score_unit"]) for i in range(SHARDS)}
    per = {}
    bad = 0
    for i in range(SHARDS):
        for l in open(root / f"x/{i}/e28-trace.jsonl"):
            r = json.loads(l)
            bad += not r["sums_ok"]
            per.setdefault(r["qid"], []).append((i, r))
    merged = {}
    for q, parts in per.items():
        if len(parts) != SHARDS:
            raise SystemExit(f"{q}: missing shard trace")
        terms = sorted({t for _, r in parts for t in r["terms"]})
        rows = []
        for i, r in parts:
            pos = {t: k for k, t in enumerate(r["terms"])}
            for (ext, score, doc), c in zip(r["hits"], r["c"]):
                v = [Fr(c[pos[t]]) * units[i] if t in pos else Fr(0) for t in terms]
                assert sum(v) == Fr(score) * units[i]
                rows.append(((-(score * units[i]), i, doc), str(ext), v))
        rows.sort(key=lambda x: x[0])
        merged[q] = {"terms": terms, "ids": [x[1] for x in rows], "coords": [x[2] for x in rows]}
    with open(out, "wb") as f:
        pickle.dump(merged, f)
    print(json.dumps({"queries": len(merged), "rows_not_summing": bad}))


def positives(qrels):
    pos = {}
    for l in open(qrels):
        q, _, d, g = l.split()[:4]
        if int(g) > 0:
            pos.setdefault(q, set()).add(d)
    return pos


def certified_by(rows, best16, depth):
    """The bound with the depth-th score as the cap on every unexamined document proves the reserve complete."""
    if len(rows) < depth or len(best16) < 16:
        return len(rows) < depth     # an exhausted domain is complete
    T = sum(rows[depth - 1])
    ub = sum(overtake(h, upper_score=T) for h in rows[128:144])
    return ub <= best16[-1]


def reserve_scores(rows):
    anchor = rows[128:144]
    return [(sum(overtake(h, rows[i]) for h in anchor), i) for i in range(144, len(rows))]


def pilot(merged, qrels, out, first="0", n="400"):
    M = pickle.load(open(merged, "rb"))
    pos = positives(qrels)
    import numpy as np
    perm_ids = [l.strip() for l in open(Path(merged).with_suffix(".order"))][int(first):int(first) + int(n)]
    A = B = changed = 0
    solved_plain = solved_res = 0
    entries, losses, slots_out, cert = [], [], [], 0
    for q in perm_ids:
        r = M[q]
        rows, ids = r["coords"][:320], r["ids"][:320]
        p = pos.get(q, set())
        rel = [d in p for d in ids]
        plain = set(range(min(160, len(rows))))
        first_pos = next((k for k, x in enumerate(rel) if x), None)
        if first_pos is not None and 160 <= first_pos < 320:
            A += 1
        if any(rel[160:320]):
            B += 1
        sel, depth = reserve(rows)
        sel = set(sel)
        sc = sorted(reserve_scores(rows), key=lambda x: (-x[0], x[1]))[:16]
        cert += certified_by(rows, [v for v, _ in sc], 320)
        changed += sel != plain
        sp, sr = any(rel[k] for k in plain), any(rel[k] for k in sel)
        solved_plain += sp; solved_res += sr
        if sr and not sp:
            entries.append(q)
        if sp and not sr:
            losses.append(q)
        slots_out.append(sum(k >= 160 for k in sel))
    res = {"queries": len(perm_ids), "unsolved_first_positive_161_320": A, "queries_new_positive_161_320": B}
    if A < 4 and B < 10:
        res["stop"] = "opportunity stop (fewer than 4 unsolved queries with a first positive at 161-320 and fewer than 10 with any)"
    res.update({"pools_changed": changed, "solved_plain160": solved_plain, "solved_reserve": solved_res,
                "net_solved": solved_res - solved_plain, "entries": len(entries), "losses": len(losses),
                "R1_mean_slots_from_rank_gt160": float(np.mean(slots_out)), "R3_certified_by_B320": cert / len(perm_ids)})
    if "stop" not in res:
        if changed < 20:
            res["stop"] = "fewer than 20 of 400 pools changed"
        elif solved_plain - solved_res >= 5:
            res["stop"] = "lost >= 5 net solved queries versus H160"
    res["survives"] = "stop" not in res
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))




# ----------------------------------------------------------------------------- steps 3-5 (registered in round 25A.5)
def stream(root, s, depth=1000):
    """Per query (lockstep over the 14 shards' e28-trace-1000 files): the global top `depth` rows, exact rationals."""
    root = Path(root) / s
    units = {i: Fr(json.loads((root / f"x/{i}/meta.json").read_text())["score_unit"]) for i in range(SHARDS)}
    fs = [open(root / f"x/{i}/e28-trace-1000.jsonl") for i in range(SHARDS)]
    try:
        while True:
            ls = [f.readline() for f in fs]
            if not ls[0]:
                return
            parts = [json.loads(l) for l in ls]
            q = parts[0]["qid"]
            assert all(p["qid"] == q and p["sums_ok"] for p in parts)
            terms = sorted({t for p in parts for t in p["terms"]})
            rows = []
            for i, p in enumerate(parts):
                pos = {t: k for k, t in enumerate(p["terms"])}
                for (ext, score, doc), c in zip(p["hits"], p["c"]):
                    rows.append(((-(score * units[i]), i, doc), str(ext), [Fr(c[pos[t]]) * units[i] if t in pos else Fr(0) for t in terms]))
            rows.sort(key=lambda x: x[0])
            rows = rows[:depth]
            yield q, [x[1] for x in rows], [x[2] for x in rows]
    finally:
        for f in fs:
            f.close()


def controls(coords):
    """The registered cheap controls, each 144 pinned + 16 chosen from ranks 145 onward (zero-based 144+)."""
    n = len(coords)
    if n <= 160:
        r = list(range(n))
        return {"plain": r, "coverage": r, "order1": r, "rrf": r}
    pin = list(range(144))
    cand = list(range(144, n))
    cov = sorted(cand, key=lambda i: (-sum(1 for x in coords[i] if x > 0), i))[:16]
    o1 = reserve(coords, use_bound=False, order=1)[0]
    T = len(coords[0])
    B = [sum(c) for c in coords]
    rrf = {i: Fr(0) for i in cand}
    for t in range(T):
        order = sorted(range(n), key=lambda i: (-(B[i] - coords[i][t] / 2), i))
        for rank, i in enumerate(order, 1):
            if i >= 144:
                rrf[i] += Fr(1, 60 + rank)
    rr = sorted(cand, key=lambda i: (-rrf[i], i))[:16]
    return {"plain": list(range(160)), "coverage": pin + sorted(cov), "order1": o1, "rrf": pin + sorted(rr)}


def extend(root, s, qrels, order_file, out, n="1600"):
    """Steps 3-5 on the 1,600 training queries at depth 1,000 (one pass, then the locked validation step if allowed)."""
    import time as _t
    import numpy as np
    pos = positives(qrels)
    stats = {a: {"solved": 0, "recall": []} for a in ("plain", "coverage", "order1", "rrf", "e28")}
    ident = cert320 = deep = 0
    depth_needed, slots, cpu = [], [], []
    qn = 0
    for q, ids, coords in stream(root, s):
        qn += 1
        p = pos.get(q, set())
        rel = [d in p for d in ids]
        t0 = _t.process_time()
        sel_b, examined = reserve(coords, use_bound=True)
        cpu.append((_t.process_time() - t0) * 1e3)
        sel_f, _ = reserve(coords, use_bound=False)
        ident += sel_b == sel_f
        depth_needed.append(examined)
        sc = sorted(reserve_scores(coords), key=lambda x: (-x[0], x[1]))[:16]
        c320 = certified_by(coords, [v for v, _ in sc], 320)
        cert320 += c320
        deep += not c320
        arms = controls(coords)
        arms["e28"] = sel_b
        slots.append(sum(k >= 160 for k in sel_b))
        npos = max(1, sum(rel))
        for a, sel in arms.items():
            hit = sum(rel[k] for k in sel)
            stats[a]["solved"] += hit > 0
            stats[a]["recall"].append(hit / npos if sum(rel) else 0.0)
    rec = {a: float(np.mean(v["recall"])) for a, v in stats.items()}
    ctrl = max(("plain", "coverage", "order1", "rrf"), key=lambda a: (rec[a], -("plain", "coverage", "order1", "rrf").index(a)))
    res = {"queries": qn, "depth": 1000, "solved": {a: v["solved"] for a, v in stats.items()}, "macro_recall160": rec,
           "selected_control": ctrl, "R2_net_solved_vs_plain": stats["e28"]["solved"] - stats["plain"]["solved"],
           "reserve_identity_bound_vs_full": ident / qn, "certified_by_320": cert320 / qn, "needs_exact_beyond_320": deep,
           "examined_depth_p50_p95": [float(np.percentile(depth_needed, 50)), float(np.percentile(depth_needed, 95))],
           "mean_slots_from_rank_gt160": float(np.mean(slots)), "reserve_cpu_ms_p50_p95": [float(np.percentile(cpu, 50)), float(np.percentile(cpu, 95))]}
    rng = np.random.default_rng(251006)
    rv = {a: np.array(v["recall"]) for a, v in stats.items()}
    ix = rng.integers(0, qn, size=(20000, qn))
    res["paired_recall_delta"] = {f"e28-{b}": {"delta": float((rv["e28"] - rv[b]).mean()),
                                               "ci95": [float(np.percentile((rv["e28"] - rv[b])[ix].mean(axis=1), 2.5)),
                                                        float(np.percentile((rv["e28"] - rv[b])[ix].mean(axis=1), 97.5))]}
                                  for b in ("plain", "coverage", "order1", "rrf")}
    g = {"net_solved_vs_plain_ge_4": res["R2_net_solved_vs_plain"] >= 4, "recall_gt_selected_control": rec["e28"] > rec[ctrl],
         "identity_with_safe_screening": ident == qn}
    res["step4_train"] = {"conditions": g, "passes": all(g.values()),
                          "cheap_serving_claim": "stopped (bound certifies < 40% by 320)" if res["certified_by_320"] < 0.40 else "open"}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"merge": merge, "pilot": pilot, "extend": extend}[sys.argv[1]](*sys.argv[2:])
