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


def pilot(merged, qrels, out, first="400", n="400"):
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


if __name__ == "__main__":
    {"merge": merge, "pilot": pilot}[sys.argv[1]](*sys.argv[2:])
