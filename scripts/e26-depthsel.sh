#!/usr/bin/env bash
# E26 depth selection (24E §7.4): Q+3 on the v1 14-shard layout, train2k validation 400 (E15 seed 1515 positions 0-399),
# global top 320, MiniLM on the laptop GPU (fp32); the smallest of 192/224/256 recovering >= 70% of the 160->320 MRR@10
# gain if that gain >= .003, else 224.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$HOME/venvs/se/bin/python -B"; M=$HOME/se-data/msmarco
ROOT=$HOME/se-runs/e26/v1; OUT=$ROOT/judge-t2kval; mkdir -p $ROOT $OUT
$PY - $HOME/se-runs/e15/table.json $M/train2k.tsv $M/train2k.qrels $ROOT <<'P'
import json, sys
import numpy as np
qs = json.load(open(sys.argv[1]))["train2k"]["queries"]
val = set(list(np.random.default_rng(1515).permutation(qs))[:400]); assert len(val) == 400
open(sys.argv[4] + "/t2kval.tsv", "w").writelines(l for l in open(sys.argv[2]) if l.split("\t", 1)[0] in val)
open(sys.argv[4] + "/t2kval.qrels", "w").writelines(l for l in open(sys.argv[3]) if l.split()[0] in val)
P
bash scripts/e26-v1-shards.sh $ROOT t2kval 320 Q3
$PY python/e26_matrix.py merge $ROOT t2kval 14 Q3
$PY python/e26_matrix.py pairs $ROOT $OUT t2kval
$PY python/e26_matrix.py texts $OUT $M/passages.jsonl.zst
( cd python && JUDGE_DEVICE=cuda JUDGE_BATCH=128 $PY e19v2.py judge $OUT $OUT/texts.jsonl 0 1 2>&1 | grep -v -i warn | tail -1 )
$PY python/e26_matrix.py evaluate $ROOT $OUT t2kval $ROOT/t2kval.qrels
$PY - $OUT/eval-t2kval.json <<'P'
import json, sys
r = json.load(open(sys.argv[1]))["cohorts"]["all"]["means"]
g = {d: r[f"Q3/{d}"] - r["Q3/160"] for d in (192, 224, 256, 320)}
pick = next((d for d in (192, 224, 256) if g[d] >= 0.7 * g[320]), 256) if g[320] >= 0.003 else 224
print(json.dumps({"means": {k: round(v, 5) for k, v in r.items()}, "gain_over_160": {d: round(v, 5) for d, v in g.items()}, "locked_depth": pick}))
P
