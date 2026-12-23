#!/usr/bin/env bash
# E15 timing: 3 repetitions, budget order rotated each repetition, single thread; table uses per-query medians
set -euo pipefail
cd "$(dirname "$0")/.."
SE=$HOME/se-target/release/se; IDX=$HOME/se-data/idx/p2-mm-bp; W=$HOME/se-runs/e15
B=(2 4 6 8 12)
for s in train2k dev1k dl19 dl20; do
  $SE search --index $IDX --queries $W/$s.tsv --threads 1 --k 160 --latency-k 160 --floor --ranges 64 --budget 4 --route $W/$s.route > /dev/null  # warm
  for r in 1 2 3; do
    for i in 0 1 2 3 4; do
      b=${B[$(( (i + r) % 5 ))]}
      $SE search --index $IDX --queries $W/$s.tsv --threads 1 --k 160 --latency-k 160 --floor --ranges 64 --budget $b \
        --route $W/$s.route --times $W/$s.b$b.r$r.times > /dev/null
    done
  done
  echo "$(date -u +%T) $s timed"
done
