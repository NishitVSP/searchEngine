"""E10-REVIEW Test 2 and E11.4 A: routed W at MS MARCO v2 scale (from .github/workflows/e10-wr-v2.yml).

usage: e10_wr_v2_report.py OUT

Runs in OUT/runs: W{full,routed}-{size}-{set}.trec (judged), F{full,routed}-... (FINAL), B-... (BM25 full top 200),
full160-/routed160- (pre-judge W pools), pool320full-/pool320routed- (merged working pools of 320); qrels OUT/{set}.qrels.
"""

import json
import math
import sys
from pathlib import Path

import ir_measures
import numpy as np
from ir_measures import nDCG, R

out = Path(sys.argv[1])
SETS = ("dl21", "dl22")
ROOT = Path(__file__).resolve().parents[1]
STAGE4 = json.loads((ROOT / "runs/phase10-e10/w-v2/summary.json").read_text())["quality"]  # full controls at 138M
PRED_W = {"dl21": (0.490, 0.570), "dl22": (0.335, 0.420)}
PRED_WF = {"dl21": (0.015, 0.065), "dl22": (0.015, 0.070)}
size = {f.stem[6:]: json.loads(f.read_text())["docs"] for f in out.glob("index-*.json")}
names = sorted(size, key=size.get)
qrels = {s: list(ir_measures.read_trec_qrels(str(out / f"{s}.qrels"))) for s in SETS}
grade = {s: {} for s in SETS}
for s in SETS:
    for q in qrels[s]:
        grade[s].setdefault(q.query_id, {})[q.doc_id] = q.relevance


def per_query(run, s, m):
    return {r.query_id: r.value for r in ir_measures.iter_calc([m], qrels[s], ir_measures.read_trec_run(str(run)))}


def agg(run, s, m):
    return ir_measures.calc_aggregate([m], qrels[s], ir_measures.read_trec_run(str(run)))[m]


def runs(path):
    by = {}
    for l in open(path):
        qid, _, d, r, *_ = l.split()
        by.setdefault(qid, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


def oracle_ndcg(pool, s):
    """DCG@10 of the pool sorted by grade, over the collection's ideal DCG@10 (judged queries only)."""
    vals = []
    for qid, g in grade[s].items():
        if not any(v > 0 for v in g.values()):
            continue
        got = sorted((g.get(d, 0) for d in pool.get(qid, [])), reverse=True)[:10]
        ideal = sorted(g.values(), reverse=True)[:10]
        dcg = lambda xs: sum((2 ** x - 1) / math.log2(i + 2) for i, x in enumerate(xs))
        vals.append(dcg(got) / dcg(ideal) if dcg(ideal) else 0.0)
    return float(np.mean(vals))


def recall(pool, s, rel=2):
    vals = []
    for qid, g in grade[s].items():
        relset = {d for d, v in g.items() if v >= rel}
        if relset:
            vals.append(len(relset & set(pool.get(qid, []))) / len(relset))
    return float(np.mean(vals))


rep = {"sizes": size, "quality": {}, "gates": {}, "e11_opportunity": {}}
print("nDCG@10, DL21 / DL22. Every size is 14 shards (graph-bisected, 64 ranges each); routed = 4/64 per shard with the "
      "frozen train2k router.\n")
print("| Passages | BM25 full | W full | FINAL full | **W routed** | FINAL routed |\n|---:|---|---|---|---|---|")
for n in names:
    cell = {}
    for m in ("B", "Wfull", "Ffull", "Wrouted", "Frouted"):
        f = out / "runs" / (f"B-{n}" if m == "B" else f"{m}-{n}")
        cell[m] = [agg(Path(f"{f}-{s}.trec"), s, nDCG @ 10) for s in SETS]
        rep["quality"][f"{n}-{m}"] = cell[m]
    c = lambda m: " / ".join(f"{v:.3f}" for v in cell[m])
    print(f"| {size[n]:,} | {c('B')} | {c('Wfull')} | {c('Ffull')} | **{c('Wrouted')}** | {c('Frouted')} |")

big = names[-1]
q = {m: rep["quality"][f"{big}-{m}"] for m in ("B", "Wfull", "Ffull", "Wrouted", "Frouted")}
print("\n### Controls reproduce (D4.1, within .001 of stage 4)\n")
ok41 = True
for m, key in (("Wfull", "W"), ("Ffull", "F"), ("B", "bm25")):
    for i, s in enumerate(SETS):
        old = STAGE4.get(f"full-{s}-{key}")
        d = q[m][i] - old if old is not None else float("nan")
        ok41 &= abs(d) <= 0.001
        print(f"- {m} {s}: {q[m][i]:.4f} vs stage 4 {old:.4f} ({d:+.4f})")
print(f"D4.1: **{'pass' if ok41 else 'FAIL (bisected shards vs stage 4 unbisected; see deltas)'}**")

print("\n### Pass rule for routed W at 138M (E10-REVIEW Test 2)\n")
print("| Set | W routed | predicted | W - FINAL routed | predicted | W - BM25 full | own-ranker gap (W routed - W full) | D4.3 97.5% lower bound of W - FINAL |")
print("|---|---:|---|---:|---|---:|---:|---:|")
passes = True
for i, s in enumerate(SETS):
    w, f, b, wf = q["Wrouted"][i], q["Frouted"][i], q["B"][i], q["Wfull"][i]
    a = per_query(out / "runs" / f"Wrouted-{big}-{s}.trec", s, nDCG @ 10)
    c = per_query(out / "runs" / f"Frouted-{big}-{s}.trec", s, nDCG @ 10)
    qids = sorted(set(a) | set(c))
    diff = np.array([a.get(x, 0.0) - c.get(x, 0.0) for x in qids])
    rng = np.random.default_rng(10101 + i)
    boots = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(10000)])
    lb = float(np.quantile(boots, 0.025))
    g1, g2, g3 = w - f >= 0.010, w >= b - 0.010, lb > -0.010
    passes &= g1 and g2 and g3
    lo, hi = PRED_W[s]
    plo, phi = PRED_WF[s]
    rep["gates"][s] = {"W_routed": w, "F_routed": f, "B": b, "W_full": wf, "lower_bound": lb, "pass": g1 and g2 and g3}
    print(f"| {s} | {w:.4f} | {lo:.3f}-{hi:.3f} {'ok' if lo <= w <= hi else '**miss**'} | {w - f:+.4f} {'pass' if g1 else '**FAIL**'} | "
          f"{plo:+.3f}-{phi:+.3f} {'ok' if plo <= w - f <= phi else '**miss**'} | {w - b:+.4f} {'pass' if g2 else '**FAIL**'} | "
          f"{w - wf:+.4f} | {lb:+.4f} {'pass' if g3 else '**inconclusive/FAIL**'} |")
print(f"\n**Test 2 at {size[big]:,} passages: {'PASS' if passes else 'FAIL'}** (W beats routed FINAL by ≥ .010, W ≥ exhaustive BM25 − .010, "
      f"and the bootstrap lower bound > −.010 on both sets).")

print("\n### E11.4 A: opportunity in the merged working pool of 320 (first 128 protected, oracle choice of 32 from ranks 129-320)\n")
print("| Mode | Set | R@160, W160 pool | R@160, oracle 128 + 32 | additional | oracle nDCG@10, W160 pool | oracle nDCG@10, 320 pool |")
print("|---|---|---:|---:|---:|---:|---:|")
gate_a = True
for mode in ("full", "routed"):
    for s in SETS:
        w160 = runs(out / "runs" / f"{mode}160-{big}-{s}.trec")
        p320 = runs(out / "runs" / f"pool320{mode}-{big}-{s}.trec")
        orc = {}
        for qid, docs in p320.items():
            g = grade[s].get(qid, {})
            tail = sorted(docs[128:], key=lambda d: -g.get(d, 0))[:32]
            orc[qid] = docs[:128] + tail
        r0, r1 = recall(w160, s), recall(orc, s)
        if mode == "full":
            gate_a &= r1 - r0 >= 0.005
        rep["e11_opportunity"][f"{mode}-{s}"] = {"r160_w": r0, "r160_oracle": r1, "ndcg_ceiling_w160": oracle_ndcg(w160, s),
                                                 "ndcg_ceiling_320": oracle_ndcg(p320, s)}
        e = rep["e11_opportunity"][f"{mode}-{s}"]
        print(f"| {mode} | {s} | {r0:.4f} | {r1:.4f} | {r1 - r0:+.4f} | {e['ndcg_ceiling_w160']:.4f} | {e['ndcg_ceiling_320']:.4f} |")
print(f"\nE11.4 A (full mode, ≥ .005 additional achievable R@160 on both sets): **{'continue E11' if gate_a else 'STOP E11'}**.")
rep["gates"]["test2_pass"] = passes
rep["gates"]["e11_a"] = gate_a
rep["gates"]["d41"] = ok41
(out / "summary.json").write_text(json.dumps(rep, indent=1))
