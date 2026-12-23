#!/usr/bin/env bash
# E17 tie check for E19's quality (python/e17ties.py): canonical E17 pools for C, E and F on dev, DL19 and DL20 at
# 8.8M, the swapped passages judged (exact config), the quality recomputed.
set -euo pipefail
cd "$(dirname "$0")/.."
export IR_DATASETS_HOME=$HOME/se-data/ir_datasets
SE=$HOME/se-target/release/se; IDX=$HOME/se-data/idx/p2-mm-bp; W=$HOME/se-runs/e19; PY="$HOME/venvs/se/bin/python -B"
$PY python/e17ties.py budgets $W
for s in devfull dl19 dl20; do
  for c in C E F; do
    [ -s $W/ties-e17-$c-$s.jsonl ] || $SE e17-shard --index $IDX --queries $W/$s.tsv --route $W/$s.route --ranges 64 --budget 4 \
      --budgets $W/ties-budgets-$c-$s.tsv --m 16 --k 160 --reps 1 --floor --out $W/ties-e17-$c-$s.jsonl > /dev/null
    echo "$(date -u +%T) $c $s"
  done
done
$PY python/e17ties.py compare $W
E15_SETS=devfull,dl19,dl20 E15_JUDGE_BUDGETS=999 E15_JUDGE_FILE=judge-e19.tsv E15_MAX_QUERIES=100000000 $PY python/e15.py judge $W vec+pad=len8+b=160 > $W/ties-judge.log 2>&1
$PY python/e17ties.py quality $W
