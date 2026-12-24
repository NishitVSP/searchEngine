#!/usr/bin/env bash
# E26b v1 (E26.md, 24E §5.7): Q, Q+1, Q+2, Q+3 and H at local top 320 on the 14 v1 shards (VERIFY: true K160 for Q and
# Q+3), all 6,980 dev queries, DL19 and DL20; plus Q, Q+3 and H at 160 on the original single-index layout (p2-mm-bp).
# One judge backend for every v1 row: MiniLM fbf9045 fp32 on the laptop GPU, in parts.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$HOME/venvs/se/bin/python -B"; M=$HOME/se-data/msmarco
ROOT=$HOME/se-runs/e26/v1; ROOT1=$HOME/se-runs/e26/v1single; OUT=$ROOT/judge; mkdir -p $ROOT $ROOT1 $OUT
log() { echo "$(date -u +%T) $*" | tee -a $ROOT/e26-v1.log; }
df -h / | tail -1 | tee -a $ROOT/e26-v1.log
cp $M/dev.tsv $ROOT/dev.tsv; head -1000 $M/dev.tsv | cut -f1 > $ROOT/dev1k.qids
for s in dl19 dl20; do awk 'NR==FNR { j[$1] = 1; next } ($1 in j)' $M/$s.qrels $M/$s.tsv > $ROOT/$s.tsv; done
cp $ROOT/dev.tsv $ROOT/dl19.tsv $ROOT/dl20.tsv $ROOT1/
for s in dev dl19 dl20; do
  VERIFY_K160=1 bash scripts/e26-v1-shards.sh $ROOT $s 320 Q Q1 Q2 Q3 H
  $PY python/e26_matrix.py merge $ROOT $s 14 Q Q1 Q2 Q3 H | tee -a $ROOT/e26-v1.log
  $PY python/e26_matrix.py verify $ROOT $s 14 Q Q3 | tee -a $ROOT/e26-v1.log
  log "$s: 14-shard pools"
done
mkdir -p $HOME/se-runs/e26/single && ln -sfn $HOME/se-data/idx/p2-mm-bp $HOME/se-runs/e26/single/idx
for s in dev dl19 dl20; do
  SINGLE=$HOME/se-runs/e26/single bash scripts/e26-v1-shards.sh $ROOT1 $s 160 Q Q3 H
  $PY python/e26_matrix.py merge $ROOT1 $s 1 Q Q3 H | tee -a $ROOT/e26-v1.log
  log "$s: single-index pools"
done
for s in dev dl19 dl20; do $PY python/e26_matrix.py pairs $ROOT $OUT $s | tail -1; $PY python/e26_matrix.py pairs $ROOT1 $OUT $s | tail -1; done | tee -a $ROOT/e26-v1.log
$PY python/e26_matrix.py texts $OUT $M/passages.jsonl.zst | tee -a $ROOT/e26-v1.log
df -h / | tail -1 | tee -a $ROOT/e26-v1.log
PARTS=48   # ~85k pairs per part keeps the judge under ~1 GB of token lists in WSL
for p in $(seq 0 $((PARTS - 1))); do
  [ -s $OUT/judge-$p.tsv ] && continue
  ( cd python && JUDGE_DEVICE=cuda JUDGE_BATCH=128 $PY e19v2.py judge $OUT $OUT/texts.jsonl $p $PARTS 2>&1 | grep -v -i warn | tail -1 ) | tee -a $ROOT/e26-v1.log
done
log "judged"
# evaluation (run after judging): 14 shards with dev1k / complement cohorts, then the single-index control
for s in dev dl19 dl20; do
  Q=$M/$s.qrels; [ $s = dev ] && Q=$M/dev.qrels
  $PY python/e26_matrix.py evaluate $ROOT $OUT $s $Q dev1k=$ROOT/dev1k.qids | tee -a $ROOT/e26-v1.log
  $PY python/e26_matrix.py evaluate $ROOT1 $OUT $s $Q tag=single dev1k=$ROOT/dev1k.qids | tee -a $ROOT/e26-v1.log
done
log "evaluated"
