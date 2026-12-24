#!/usr/bin/env bash
# E28 pilot (25A §7; REGISTRY-25A.md): training data only, after every E27 choice is locked. The first 400 training ids
# in the frozen permutation; Q+3 exact top 320 on each v1 shard with per-term impacts (se e28-trace); merge; pilot.
#   e28.sh
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
ROOT=$HOME/se-runs/e27; S=$ROOT/t2ktrain; O=$HOME/se-runs/e28; mkdir -p $O runs/phase25a/e28
head -400 $ROOT/t2ktrain-perm.order > $O/pilot.ids
awk 'NR==FNR { k[$1] = 1; next } ($1 in k)' $O/pilot.ids $ROOT/t2ktrain.tsv > $O/pilot.tsv
for s in $(seq 0 13); do
  V=$S/w/$s; X=$S/x/$s
  [ -s $X/e28-trace.jsonl ] || $SE e28-trace --index $HOME/se-runs/e23b-v1/p$s/idx --queries $O/pilot.tsv --route $V/q.route --ranges 64 \
    --budget 4 --budgets $V/budgets-q3.tsv --k 320 --out $X/e28-trace.jsonl | tee $X/e28-summary.json
done
cp $O/pilot.ids $O/merged.order
$PY python/e28_pilot.py merge $ROOT t2ktrain $O/merged.pkl
$PY python/e28_pilot.py pilot $O/merged.pkl $ROOT/t2ktrain.qrels runs/phase25a/e28/pilot.json
