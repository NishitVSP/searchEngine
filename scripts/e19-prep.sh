#!/usr/bin/env bash
# E19 (E19.md): a work directory linked to E15's inputs, pools at budgets 16 and 24, one interleaved timing session over
# all seven budgets (single thread, 3 repetitions, order rotated), and E17's single-shard ratios r_local(b) on train2k.
set -euo pipefail
cd "$(dirname "$0")/.."
SE=$HOME/se-target/release/se; IDX=$HOME/se-data/idx/p2-mm-bp; E=$HOME/se-runs/e15; W=$HOME/se-runs/e19; mkdir -p $W
SETS="train2k devfull dl19 dl20"; B=(2 4 6 8 12 16 24)
for s in $SETS; do
  for f in tsv feat.jsonl qt.jsonl scores.jsonl route; do ln -sf $E/$s.$f $W/$s.$f; done
  for b in 2 4 6 8 12; do ln -sf $E/$s.b$b.trec $W/$s.b$b.trec; done
  for b in 16 24; do
    [ -s $W/$s.b$b.trec ] || $SE search --index $IDX --queries $W/$s.tsv --threads 8 --k 160 --latency-k 160 --floor --ranges 64 \
      --budget $b --route $W/$s.route --run $W/$s.b$b.trec > /dev/null
  done
done
ln -sf $E/router.lgb $W/router.lgb
echo "$(date -u +%T) pools done"
for s in $SETS; do
  $SE search --index $IDX --queries $W/$s.tsv --threads 1 --k 160 --latency-k 160 --floor --ranges 64 --budget 4 --route $W/$s.route > /dev/null  # warm
  for r in 1 2 3; do
    for i in 0 1 2 3 4 5 6; do
      b=${B[$(( (i + r) % 7 ))]}
      [ -s $W/$s.b$b.r$r.times ] && continue
      $SE search --index $IDX --queries $W/$s.tsv --threads 1 --k 160 --latency-k 160 --floor --ranges 64 --budget $b \
        --route $W/$s.route --times $W/$s.b$b.r$r.times > /dev/null
    done
  done
  echo "$(date -u +%T) $s timed"
done
# E17 single-shard ratios: B0 and the shallow pass (m = 16) interleaved inside se e17-shard, 3 repetitions
for b in "${B[@]}"; do
  [ -s $W/e17-b$b.jsonl ] && continue
  $SE e17-shard --index $IDX --queries $W/train2k.tsv --route $W/train2k.route --ranges 64 --budget $b --m 16 --k 160 --reps 3 \
    --floor --only both-timed --out $W/e17-b$b.jsonl > /dev/null
  echo "$(date -u +%T) e17 b$b"
done
