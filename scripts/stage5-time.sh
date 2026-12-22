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
CAPSET=${CAPSET:-"none r12 r5"}   # which conditions to run
CFGS=${CFGS:-"base W FINAL"}      # which settings (rotated per repetition)
MEMSTAT=${MEMSTAT:-0}             # 1: log the memory group's files and each pass's faults and disk reads
SEPARATE=${SEPARATE:-0}           # 1: every setting in its own memory group (caches dropped before each)
WARMQ=${WARMQ:-}                  # warm-up on these queries (with routes WARMROUTE) instead of the measured ones
WARMROUTE=${WARMROUTE:-}
GATHER=${GATHER:-1}               # 0: skip W's prefix gather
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
read -r -a cfgs <<< "$CFGS"
rotate() { local n=${#cfgs[@]} i; for i in $(seq 0 $(( n - 1 ))); do printf '%s ' "${cfgs[$(( (i + $1) % n ))]}"; done; }
warm() {  # the warm-up command for setting $1
  if [ -n "$WARMQ" ]; then
    echo "$SE search --index $IDX --queries $WARMQ --threads 4 ${FLAGS[$1]//$ROUTE/$WARMROUTE} > /dev/null"
  else
    echo "$SE search --index $IDX --queries $Q --threads 4 ${FLAGS[$1]} > /dev/null"
  fi
}
run_scope() {  # script file, cap
  if [ "${DROP:-1}" = 1 ]; then sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'; fi   # DROP=0 for a dry run without sudo
  if [ "$2" = none ]; then
    bash "$1"
  else
    sudo systemd-run --scope --quiet -p MemoryMax="$2" -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
      --setenv=PATH="$PATH" bash "$1"
  fi
}
for rep in $(seq "$REPS"); do
  for lab in $CAPSET; do
    cap=none; [ "$lab" = r12 ] && cap=$c12; [ "$lab" = r5 ] && cap=$c5
    # bppNNNN: a cap of NNNN/100 bytes of RAM per page (e.g. bpp2944 = 46 AX102 for 100B pages, 2 replicas)
    if [ "${lab:0:3}" = bpp ]; then cap=$(( docs * ${lab:3} / 100 / 1048576 ))M; fi
    s="$OUT/scope-$lab-r$rep.sh"
    {
      echo "set -euo pipefail"
      if [ "$MEMSTAT" = 1 ]; then
        # the memory group this script runs in, and a dump of its accounting files
        echo 'CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)'
        echo 'memdump() { for f in memory.max memory.current memory.peak memory.swap.max memory.events memory.stat memory.pressure; do echo "== $f"; cat "$CG/$f" 2>/dev/null || echo n/a; done > "$1"; }'
        echo "memdump $OUT/mem-$lab-r$rep-start.txt"
      fi
      for c in $(rotate $(( rep - 1 ))); do
        if [ "$SEPARATE" = 1 ] && [ "$c" != "$(rotate $(( rep - 1 )) | cut -d' ' -f1)" ]; then
          # close this memory group and open a fresh one for the next setting
          echo "#SPLIT"; echo "set -euo pipefail"
          [ "$MEMSTAT" = 1 ] && { echo 'CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)'; echo 'memdump() { for f in memory.max memory.current memory.peak memory.swap.max memory.events memory.stat memory.pressure; do echo "== $f"; cat "$CG/$f" 2>/dev/null || echo n/a; done > "$1"; }'; }
        fi
        warm "$c"
        if [ "$MEMSTAT" = 1 ]; then
          echo "memdump $OUT/mem-$lab-r$rep-$c-before.txt"
          echo "/usr/bin/time -f '{\"major\": %F, \"minor\": %R, \"fs_in_512B\": %I, \"max_rss_kb\": %M, \"user_s\": %U, \"sys_s\": %S}' -o $OUT/time-$c-$lab-r$rep.json $SE search --index $IDX --queries $Q --threads 4 ${FLAGS[$c]} > $OUT/$c-$lab-r$rep.json"
          echo "memdump $OUT/mem-$lab-r$rep-$c-after.txt"
        else
          echo "$SE search --index $IDX --queries $Q --threads 4 ${FLAGS[$c]} > $OUT/$c-$lab-r$rep.json"
        fi
        if [ "$c" = W ] && [ "$GATHER" = 1 ]; then
          echo "python3 -I $HERE/python/stage5.py gather $STORE $OFFS > /dev/null"
          echo "python3 -I $HERE/python/stage5.py gather $STORE $OFFS > $OUT/gather-$lab-r$rep.json"
        fi
      done
      echo "$SE route-features --index $IDX --queries $Q --ranges 64 --out /tmp/rf.jsonl --threads 1 > /dev/null"
      echo "$SE route-features --index $IDX --queries $Q --ranges 64 --out /tmp/rf.jsonl --threads 1 > $OUT/route-$lab-r$rep.json"
    } > "$s"
    if [ "$SEPARATE" = 1 ]; then
      # one memory group per setting: cut the script at #SPLIT and run the parts one after another
      rm -f "$s".part*
      awk -v base="$s" 'BEGIN { f = base ".part0" } /^#SPLIT$/ { n++; f = base ".part" n; next } { print > f }' "$s"
      for part in "$s".part*; do run_scope "$part" "$cap"; done
    else
      run_scope "$s" "$cap"
    fi
    echo "$(date -u +%T) rep $rep cap $lab done" | tee -a "$OUT/stages.log"
  done
done
