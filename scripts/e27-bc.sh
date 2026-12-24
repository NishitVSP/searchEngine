#!/usr/bin/env bash
# E27 Gates B and C (E27.md, round 25A.1): validation capture, pools, pairs, texts, the GPU judge, the invariance check,
# Gate B; Gate C only if Gate B passed.   e27-bc.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$HOME/venvs/se/bin/python -B"; M=$HOME/se-data/msmarco; ROOT=$HOME/se-runs/e27; OUT=$ROOT/judge; R=runs/phase25a/e27
mkdir -p $OUT $R
SET=t2kval bash scripts/e27-gate-a.sh > $ROOT/capture-val.log 2>&1
for s in t2ktrain t2kval; do $PY python/e27_bc.py pools $ROOT $s; done
[ -s $OUT/pairs.tsv ] || $PY python/e27_bc.py pairs $ROOT $OUT t2ktrain t2kval
[ -s $OUT/texts.jsonl ] || $PY python/e26_matrix.py texts $OUT $M/passages.jsonl.zst
[ -s $OUT/judge.tsv ] || ( cd python && JUDGE_DEVICE=cuda JUDGE_BATCH=128 $PY e27_bc.py judge $OUT $OUT/texts.jsonl 2>&1 | grep -v -i warn | tail -2 )
$PY python/e27_bc.py invariance $OUT $ROOT t2ktrain 100 2>&1 | grep -v -i warn | tail -1
cp $OUT/invariance.json $R/
$PY python/e27_bc.py gate_b $ROOT $OUT t2ktrain $ROOT/t2ktrain.qrels > $ROOT/gate-b.log
python3 -c "import json;d=json.load(open('$OUT/gate-b.json'));d.pop('per_query');json.dump(d,open('$R/gate-b.json','w'),indent=1)"
cat $R/gate-b.json
