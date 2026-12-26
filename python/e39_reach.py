"""E39 (26A §2.1): can the proposed graph seeds even reach the pages routing missed? Training 1,600 (t2ktrain).

R = Q+3/160 and H = whole/160 on the canonical 14-shard v1 layout (merged by e40_eval.py), binary positives
(train2k qrels), MiniLM-L6 fp32 logits from e40_judge.py. M = judged positives in H minus R. Reach from the owners of
the first 80 R entries, and from the best 8 of them by judge logit (ties by position). A 953-way sensitivity re-assigns
the same fixed lists to owners by salted digest (salts 39001-39064): a hypothetical placement, not a relevance claim.
Decomposition: J(H) - J(R) = [O(H) - O(R)] + [(O(R) - J(R)) - (O(H) - J(H))] with O = 1 if any positive (MRR oracle).

  e39_reach.py OUT.json
"""
import gzip
import json
import statistics
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e40_ref import owner, reach  # noqa: E402
from e40_eval import positives, QRELS  # noqa: E402
from e40_judge import logits, mrr10  # noqa: E402

HOME = Path.home()


def main(out):
    L = json.load(gzip.open(HOME / "se-runs/e40/out/t2ktrain-lists.json.gz", "rt"))
    z = logits(HOME / "se-runs/e40/judge-t2ktrain")
    pos = positives(*QRELS["t2ktrain"])
    own = {}
    rows80, rows8, dec = [], [], []
    for q, v in L.items():
        for d, s in zip(v["R"], v["R_owner"]):
            own[d] = s
        for d, s in zip(v["H"], v["H_owner"]):
            own[d] = s
        P = pos.get(q, set())
        R, H = v["R"], v["H"]
        rows80.append((R, H, P))
        first = R[:80]
        best8 = [d for _, _, d in sorted((-z[(q, str(d))], i, d) for i, d in enumerate(first))[:8]]
        rows8.append((best8 + [d for d in R if d not in best8], H, P))   # reach() uses R[:b] with b = 8
        jo = lambda ids: [d for _, _, d in sorted((-z[(q, str(d))], i, d) for i, d in enumerate(ids))]
        JR, JH = mrr10(jo(R), P), mrr10(jo(H), P)
        OR, OH = float(bool(set(R) & P)), float(bool(set(H) & P))
        OU = float(bool((set(R) | set(H)) & P))
        dec.append((JH - JR, OH - OR, (OR - JR) - (OH - JH), OU - OR))
    shard = lambda d: own[d]
    a80 = reach(rows80, shard, 80)
    a8 = reach(rows8, shard, 8)
    sal80, sal8 = [], []
    for salt in range(39001, 39065):
        f = lambda d, s=salt: owner(d, s, 953)
        sal80.append(reach(rows80, f, 80)["micro"])
        sal8.append(reach(rows8, f, 8)["micro"])
    rng = Random(39099)
    def ci(xs, draws=20000):
        n = len(xs)
        m = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
        return [sum(xs) / n, m[int(.025 * draws)], m[int(.975 * draws) - 1]]
    res = {"queries": len(L), "A07_micro_reach_best8_14way": a8["micro"], "reach_best8_14way": a8, "reach_first80_14way": a80,
           "uniform_model_b80_n953": 1 - (1 - 1 / 953) ** 80, "uniform_model_b8_n14": 1 - (13 / 14) ** 8,
           "salted953_b80": {"median": statistics.median(sal80), "min": min(sal80), "max": max(sal80)},
           "salted953_b8": {"median": statistics.median(sal8), "min": min(sal8), "max": max(sal8)},
           "clustered_by_parent_url": "not run: MS MARCO v1 passages carry no parent URL",
           "decomposition": {"J(H)-J(R)": ci([d[0] for d in dec]), "O(H)-O(R)": ci([d[1] for d in dec]),
                             "exchange_term": ci([d[2] for d in dec]), "A08_O(HuR)-O(R)": ci([d[3] for d in dec])},
           "pilot_gate": {"queries_with_positive_in_M": a80["queries"], "queries_accessible_from_best8": a8["accessible_queries"],
                          "pilot_eligible": a80["queries"] >= 20 and a8["accessible_queries"] >= 8,
                          "fleet_local_graph_eligible": statistics.median(sal80) >= .25}}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
