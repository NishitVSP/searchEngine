#!/usr/bin/env bash
# E12c timing: W's search and the gather + Huffman decode of its top 160 prefixes from the real compressed store, both
# inside one memory group per (repetition, cap), page cache dropped first. Warm-up on other queries (warm.tsv, warm ids);
# measured on dev.tsv. Logs the group's accounting files and each measured process's faults and disk reads.
#   bash scripts/e12c-time.sh SE IDX STORE OUT        (expects dev.tsv, warm.tsv, rt/{dev,warm}.ltr.route, ids-{dev,warm}.txt)
set -euo pipefail
SE=$1 IDX=$2 STORE=$3 OUT=$4
REPS=${REPS:-3}; CAPSET=${CAPSET:-"none bpp2944"}
mkdir -p "$OUT"
docs=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["docs"])' "$IDX/meta.json")
W="--k 160 --latency-k 160 --floor --ranges 64 --budget 4"
T="/usr/bin/time -f '{\"major\":%F,\"minor\":%R,\"fs_in_512B\":%I,\"max_rss_kb\":%M,\"user_s\":%U,\"sys_s\":%S}'"
for rep in $(seq "$REPS"); do
  for lab in $CAPSET; do
    cap=none; [ "${lab:0:3}" = bpp ] && cap=$(( docs * ${lab:3} / 100 / 1048576 ))M
    s="$OUT/scope-$lab-r$rep.sh"
    cat > "$s" <<SH
set -euo pipefail
CG=/sys/fs/cgroup\$(cut -d: -f3 /proc/self/cgroup)
memdump() { for f in memory.max memory.current memory.peak memory.events memory.stat memory.pressure; do echo "== \$f"; cat "\$CG/\$f" 2>/dev/null || echo n/a; done > "\$1"; }
$SE search --index $IDX --queries warm.tsv --threads 4 $W --route rt/warm.ltr.route > /dev/null
$SE prefix-bench --store $STORE --ids ids-warm.txt > /dev/null
memdump $OUT/mem-$lab-r$rep-before.txt
$T -o $OUT/time-W-$lab-r$rep.json $SE search --index $IDX --queries dev.tsv --threads 4 $W --route rt/dev.ltr.route > $OUT/W-$lab-r$rep.json
$T -o $OUT/time-P-$lab-r$rep.json $SE prefix-bench --store $STORE --ids ids-dev.txt > $OUT/P-$lab-r$rep.json
memdump $OUT/mem-$lab-r$rep-after.txt
SH
    if [ "${DROP:-1}" = 1 ]; then sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'; fi   # DROP=0: dry run without sudo
    if [ "$cap" = none ]; then bash "$s"; else
      sudo systemd-run --scope --quiet -p MemoryMax="$cap" -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" --setenv=PATH="$PATH" bash "$s"
    fi
    echo "$(date -u +%T) rep $rep cap $lab done" | tee -a "$OUT/stages.log"
  done
done
