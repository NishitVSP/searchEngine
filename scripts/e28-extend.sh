#!/usr/bin/env bash
# E28 steps 3-5 (REGISTRY-25A.md round 25A.5): all 1,600 training queries, Q+3 exact top 1,000 per shard with per-term
# impacts, streamed merge, the registered controls and the step-4 training checks. SET=t2kval for the locked 400.
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
ROOT=$HOME/se-runs/e27; SET=${SET:-t2ktrain}; S=$ROOT/$SET; QR=$ROOT/t2ktrain.qrels
[ $SET = t2kval ] && QR=$HOME/se-data/msmarco/train2k.qrels
for s in $(seq 0 13); do
  V=$S/w/$s; X=$S/x/$s
  [ -s $V/budgets-q3.tsv ] || $PY python/e23_plan.py plus $V 3 q3 > /dev/null
  [ -s $X/e28-trace-1000.jsonl ] || $SE e28-trace --index $HOME/se-runs/e23b-v1/p$s/idx --queries $V/q.tsv --route $V/q.route \
    --ranges 64 --budget 4 --budgets $V/budgets-q3.tsv --k 1000 --out $X/e28-trace-1000.jsonl > $X/e28-1000-summary.json
done
$PY python/e28_pilot.py extend $ROOT $SET $QR $ROOT/t2ktrain-perm.order runs/phase25a/e28/extend-$SET.json
