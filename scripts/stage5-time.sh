#!/usr/bin/env bash
# Stage 5 timing (E10-REVIEW.md Test 3) on one runner: base (top 10, 20/64 ranges), W (top 160, 4/64) and FINAL
# (top 200 + sketch, 4/64), all with the safe threshold and the frozen router's order, plus router features and
# W's prefix gather, at no cap and with the search process's memory group capped at 12% and 5% of 593 B/page.
# REPS interleaved repetitions; each (repetition, cap) is one memory group holding the warm-up and the measured
# pass (pages cached by an earlier group are dropped first, so they cannot lend it memory beyond its cap).
#   bash scripts/stage5-time.sh SE IDX QUERIES ROUTE QVEC STORE OFFSETS OUT
set -euo pipefail
SE=$1 IDX=$2 Q=$3 ROUTE=$4 QVEC=$5 STORE=$6 OFFS=$7 OUT=$8
REPS=${REPS:-5}
HERE="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$OUT"
docs=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["docs"])' "$IDX/meta.json")
# at least 256 MB, so a small smoke-test index still leaves the process room to run
c12=$(( docs * 593 * 12 / 100 / 1048576 )); c12=$(( c12 < 256 ? 256 : c12 ))M
c5=$(( docs * 593 * 5 / 100 / 1048576 )); c5=$(( c5 < 256 ? 257 : c5 ))M
echo "caps: 12% = $c12, 5% = $c5" | tee "$OUT/caps.txt"
declare -A FLAGS=(
  [base]="--k 10 --latency-k 10 --floor --ranges 64 --budget 20 --route $ROUTE"
  [W]="--k 160 --latency-k 160 --floor --ranges 64 --budget 4 --route $ROUTE"
  [FINAL]="--k 100 --latency-k 100 --sketch --qvec $QVEC --rerank 200 --floor --ranges 64 --budget 4 --route $ROUTE"
)
orders=("base W FINAL" "W FINAL base" "FINAL base W")
for rep in $(seq "$REPS"); do
  for cap in none "$c12" "$c5"; do
    lab=none; [ "$cap" = "$c12" ] && lab=r12; [ "$cap" = "$c5" ] && lab=r5
    s="$OUT/scope-$lab-r$rep.sh"
    {
      echo "set -euo pipefail"
      for c in ${orders[$(( (rep - 1) % 3 ))]}; do
        echo "$SE search --index $IDX --queries $Q --threads 4 ${FLAGS[$c]} > /dev/null"
        echo "$SE search --index $IDX --queries $Q --threads 4 ${FLAGS[$c]} > $OUT/$c-$lab-r$rep.json"
        if [ "$c" = W ]; then
          echo "python3 -I $HERE/python/stage5.py gather $STORE $OFFS > /dev/null"
          echo "python3 -I $HERE/python/stage5.py gather $STORE $OFFS > $OUT/gather-$lab-r$rep.json"
        fi
      done
      echo "$SE route-features --index $IDX --queries $Q --ranges 64 --out /tmp/rf.jsonl --threads 1 > /dev/null"
      echo "$SE route-features --index $IDX --queries $Q --ranges 64 --out /tmp/rf.jsonl --threads 1 > $OUT/route-$lab-r$rep.json"
    } > "$s"
    sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
    if [ "$cap" = none ]; then
      bash "$s"
    else
      sudo systemd-run --scope --quiet -p MemoryMax="$cap" -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
        --setenv=PATH="$PATH" bash "$s"
    fi
    echo "$(date -u +%T) rep $rep cap $lab done" | tee -a "$OUT/stages.log"
  done
done
