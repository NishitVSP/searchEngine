#!/usr/bin/env bash
# E15: judge every candidate pool (E16's frozen opt config), then the per-query table, fit, eval
set -euo pipefail
cd "$(dirname "$0")/.."
export IR_DATASETS_HOME=$HOME/se-data/ir_datasets
PY="$HOME/venvs/se/bin/python -B"; W=$HOME/se-runs/e15
$PY python/e15.py judge $W vec+pad=len8+b=160+compile > $W/judge.log 2>&1
$PY python/e15.py table $W
$PY python/e15.py fit $W
$PY python/e15.py eval $W
