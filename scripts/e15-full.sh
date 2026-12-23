#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export IR_DATASETS_HOME=$HOME/se-data/ir_datasets
SE=$HOME/se-target/release/se; IDX=$HOME/se-data/idx/p2-mm-bp; W=$HOME/se-runs/e15; PY="$HOME/venvs/se/bin/python -B"
for s in dev1k dl19 dl20; do
  $SE search --index $IDX --queries $W/$s.tsv --threads 8 --k 160 --floor --ranges 64 --budget 64 --route $W/$s.route --run $W/$s.b64.trec > /dev/null
done
E15_JUDGE_BUDGETS=64 $PY python/e15.py judge $W vec+pad=len8+b=160+compile > $W/judge-full.log 2>&1 || { tail -5 $W/judge-full.log; exit 1; }
$PY python/e15.py full $W
