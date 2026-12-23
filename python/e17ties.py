"""E17 tie check for E19's quality (directive 23c section 2.3): E19's pools are B0's top 160 (MaxScore drops equal-score
documents met later in route order); E17 returns the canonical top 160 under (score, then internal id). Where they
differ (only at rank-160 ties), the swapped passages are judged and the configuration's quality recomputed.

  e17ties.py budgets W          per-query budgets of D, E (frozen policies, from table-e19.json's features) and F
  e17ties.py compare W          canonical pools from se e17-shard's tie-complete reference vs the B0 pools; writes
                                W/{set}.b999.trec (pairs to judge) and W/ties.json
  e17ties.py quality W          quality with canonical pools (after the missing pairs are judged into judge-e19.tsv)
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e19  # noqa: E402
import e19b  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SETS = ("devfull", "dl19", "dl20")
CONFIGS = ("C", "E", "F")


def budgets(work):
    W = Path(work)
    pols = {"C": e19b.load_e15_policy(ROOT / "runs/phase15-e15"), "E": e19b.load_e19_policy(ROOT / "runs/phase19-e19")}
    fb = json.loads((ROOT / "runs/phase19-e19/policies-e19.json").read_text())["F"]["budget"]
    for s in SETS:
        _, feats, qs = e19.load_table(W, s)
        for c in CONFIGS:
            with open(W / f"ties-budgets-{c}-{s}.tsv", "w") as f:
                for q in qs:
                    b = fb if c == "F" else e19b.choose(pols[c], feats[q])
                    f.write(f"{q}\t{b}\n")


def canonical(rows, k=160):
    """E17's single-shard canonical top k: the tie-complete reference ordered by score, then internal id."""
    return [str(e) for e, _, _ in sorted(rows, key=lambda h: (-h[1], h[2]))[:k]]


def compare(work):
    W = Path(work)
    judged = set()
    for l in open(W / "judge-e19.tsv"):
        q, d, _ = l.split()
        judged.add((q, d))
    out, missing = {}, defaultdict(list)
    for s in SETS:
        for c in CONFIGS:
            bud = dict(l.split() for l in open(W / f"ties-budgets-{c}-{s}.tsv"))
            b0 = {}
            for b in set(bud.values()):
                by = defaultdict(list)
                for l in open(W / f"{s}.b{b}.trec"):
                    q, _, d, r, *_ = l.split()
                    by[q].append((int(r), d))
                b0[b] = {q: [d for _, d in sorted(v)][:160] for q, v in by.items()}
            diff = same = b0_match = 0
            canon = {}
            for l in open(W / f"ties-e17-{c}-{s}.jsonl"):
                r = json.loads(l)
                q = r["qid"]
                cp = canonical(r["ref"])
                canon[q] = cp
                pool = b0[bud[q]].get(q, [])
                b0_match += [str(h[0]) for h in r["b0"]] == pool          # se e17-shard's B0 = se search's pool
                if set(cp) != set(pool):
                    diff += 1
                    missing[s] += [(q, d) for d in cp if (q, d) not in judged]
                else:
                    same += 1
            with open(W / f"ties-canon-{c}-{s}.trec", "w") as f:
                for q, ds in canon.items():
                    for i, d in enumerate(ds):
                        f.write(f"{q} Q0 {d} {i + 1} {160 - i} canon\n")
            out[f"{c}-{s}"] = {"queries": diff + same, "pool_differs": diff, "b0_equals_search_pool": b0_match}
    for s in SETS:          # judged by e15.py judge as budget "999" (E15_JUDGE_BUDGETS=999)
        with open(W / f"{s}.b999.trec", "w") as f:
            for i, (q, d) in enumerate(sorted(set(missing[s]))):
                f.write(f"{q} Q0 {d} {i + 1} 1 missing\n")
    out["pairs_to_judge"] = {s: len(set(missing[s])) for s in SETS}
    (W / "ties.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def quality(work):
    import ir_measures
    from ir_measures import RR, nDCG
    W = Path(work)
    M = Path.home() / "se-data/msmarco"
    logit = {}
    for l in open(W / "judge-e19.tsv"):
        q, d, z = l.split()
        logit[(q, d)] = float(z)
    ev = json.loads((ROOT / "runs/phase19-e19/eval.json").read_text())
    res = json.loads((W / "ties.json").read_text())
    for s in SETS:
        qrels = list(ir_measures.read_trec_qrels(str(M / e19.E.QRELS[s])))
        metric = nDCG @ 10 if s.startswith("dl") else RR @ 10
        _, _, qs = e19.load_table(W, s)
        for c in CONFIGS:
            by = defaultdict(list)
            for l in open(W / f"ties-canon-{c}-{s}.trec"):
                q, _, d, r, *_ = l.split()
                by[q].append((int(r), d))
            lines = []
            for q in qs:
                ds = [d for _, d in sorted(by.get(q, []))]
                o = sorted(range(len(ds)), key=lambda i: (-logit[(q, ds[i])], i))
                lines += [ir_measures.ScoredDoc(q, ds[i], float(len(ds) - k)) for k, i in enumerate(o)]
            per = {m.query_id: m.value for m in ir_measures.iter_calc([metric], [r for r in qrels if r.query_id in set(qs)], lines)}
            v = float(np.mean([per.get(q, 0.0) for q in qs]))
            res[f"{c}-{s}"]["quality_canonical"] = v
            res[f"{c}-{s}"]["quality_b0_pools"] = ev[s][c]["quality"]
            res[f"{c}-{s}"]["difference"] = v - ev[s][c]["quality"]
    (ROOT / "runs/phase19-e19/ties.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"budgets": budgets, "compare": compare, "quality": quality}[sys.argv[1]](*sys.argv[2:])
