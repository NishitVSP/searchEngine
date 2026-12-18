"""Scores one variant of the navigational experiment: OUT_DIR/VARIANT.SET.trec against
OUT_DIR/SET.qrels. TREC DL: nDCG@10; MS MARCO dev: MRR@100; ORCAS navigational: hit@1, MRR@10.
Also the mean latency of each set. Prints JSON.

usage: navexp_score.py OUT_DIR VARIANT
"""
import json, sys
from pathlib import Path

import ir_measures
from ir_measures import nDCG, RR, P

MEASURES = {"dl19": [nDCG @ 10], "dl20": [nDCG @ 10], "dev": [RR @ 100],
            "orcas-dev": [P @ 1, RR @ 10], "orcas-test": [P @ 1, RR @ 10]}


def main(out: Path, variant: str):
    res = {}
    for s, ms in MEASURES.items():
        run, qrels = out / f"{variant}.{s}.trec", out / f"{s}.qrels"
        if not run.exists() or not qrels.exists():
            continue
        agg = ir_measures.calc_aggregate(ms, ir_measures.read_trec_qrels(str(qrels)), ir_measures.read_trec_run(str(run)))
        res[s] = {str(m): agg[m] for m in ms}
        rep = out / f"{variant}.{s}.json"
        if rep.exists():
            res[s]["mean_ms"] = json.loads(rep.read_text())["mean_ms"]
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
