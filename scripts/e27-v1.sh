#!/usr/bin/env bash
# E27 v1 test evaluation (E27.md round 25A.4): capture the frozen Q+1 pools for dev, DL19 and DL20 on the 14 v1 shards,
# pairs, texts, batched judge inputs, logits (24E cache hits + the rest), then e27_v1.py eval with the frozen models.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$HOME/venvs/se/bin/python -B"; M=$HOME/se-data/msmarco; ROOT=$HOME/se-runs/e27; OUT=$ROOT/judge-v1; R=runs/phase25a/e27
mkdir -p $OUT $R
for s in dev dl19 dl20; do
  cp $HOME/se-runs/e26/v1/$s.tsv $ROOT/$s.tsv
  [ -s $ROOT/$s/x/13/b0-320.jsonl ] || SET=$s bash scripts/e27-gate-a.sh > $ROOT/capture-$s.log 2>&1
  [ -s $ROOT/$s/pools.json ] || $PY python/e27_bc.py pools $ROOT $s 0
done
[ -s $OUT/pairs.tsv ] || $PY python/e27_bc.py pairs $ROOT $OUT dev dl19 dl20
[ -s $OUT/texts.jsonl ] || $PY python/e26_matrix.py texts $OUT $M/passages.jsonl.zst
[ -s $OUT/tokens.pkl ] || ( cd python && $PY e27_v1.py tokens $OUT dev dl19 dl20 2>&1 | grep -v -i warn | tail -1 )
[ -s $OUT/judge.tsv ] || ( cd python && $PY e27_v1.py judge $OUT $HOME/se-runs/e26/v1/judge dev dl19 dl20 2>&1 | grep -v -i warn | tail -1 )
$PY python/e27_v1.py eval $ROOT $OUT t2ktrain $ROOT/t2ktrain.qrels $R/v1-test.json dev dl19 dl20
