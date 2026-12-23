#!/usr/bin/env bash
# E19: judge the new (query, passage) pairs of budgets 16 and 24 into a copy of E15's exact judge file (E16's
# vec+pad=len8+b=160, identical to base), in restartable blocks; then the table, E17 ratios, the train2k fit and the
# evaluation of A-F.
set -euo pipefail
cd "$(dirname "$0")/.."
export IR_DATASETS_HOME=$HOME/se-data/ir_datasets
PY="$HOME/venvs/se/bin/python -B"; W=$HOME/se-runs/e19
[ -s $W/judge-e19.tsv ] || cp $HOME/se-runs/e15/judge-exact.tsv $W/judge-e19.tsv
export E15_SETS=train2k,devfull,dl19,dl20 E15_JUDGE_BUDGETS=16,24 E15_JUDGE_FILE=judge-e19.tsv E15_MAX_QUERIES=1200
for i in $(seq 1 40); do
  $PY python/e15.py judge $W vec+pad=len8+b=160 > $W/judge.log 2>&1 || { tail -5 $W/judge.log; exit 1; }
  grep -q "stopping after" $W/judge.log || break
  echo "$(date -u +%T) block $i: $(wc -l < $W/judge-e19.tsv) pairs"
done
echo "$(date -u +%T) judged: $(wc -l < $W/judge-e19.tsv) pairs"
