#!/usr/bin/env bash
# E13c timing: W's search, then E13g's gather + decode + evidence selection of its top 160 pages from the real
# context-coded stores, each (repetition, cap, read mode) in its own memory group after the page cache is dropped.
# Warm-up on other queries (warm.tsv, in-warm/), measured on dev.tsv (in-dev/). Read modes: "serial" reads each page
# when it is decoded; "prefetch" first asks the kernel for all 160 pages at once (MADV_WILLNEED), as a server would
# issue them together.
#   bash scripts/e13c-time.sh SE IDX OUT STORE...   (expects dev.tsv, warm.tsv, rt/{dev,warm}.ltr.route, in-{dev,warm}/)
set -euo pipefail
SE=$1 IDX=$2 OUT=$3; shift 3
STORES="$*"
REPS=${REPS:-3}; CAPSET=${CAPSET:-"bpp2944 none"}; MODES=${MODES:-"prefetch serial"}
mkdir -p "$OUT"
docs=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["docs"])' "$IDX/meta.json")
W="--k 160 --latency-k 160 --floor --ranges 64 --budget 4"
T="/usr/bin/time -f '{\"major\":%F,\"minor\":%R,\"fs_in_512B\":%I,\"max_rss_kb\":%M,\"user_s\":%U,\"sys_s\":%S}'"
for rep in $(seq "$REPS"); do
  for lab in $CAPSET; do
    ms=$MODES; [ $(( rep % 2 )) = 0 ] && ms=$(echo $MODES | tr ' ' '\n' | tac | tr '\n' ' ')   # alternate the order
    for mode in $ms; do
      pf=""; [ "$mode" = prefetch ] && pf="--prefetch"
      cap=none; [ "${lab:0:3}" = bpp ] && cap=$(( docs * ${lab:3} / 100 / 1048576 ))M
      tag="$lab-$mode-r$rep"; s="$OUT/scope-$tag.sh"
      cat > "$s" <<SH
set -euo pipefail
CG=/sys/fs/cgroup\$(cut -d: -f3 /proc/self/cgroup)
memdump() { for f in memory.max memory.current memory.peak memory.events memory.stat memory.pressure; do echo "== \$f"; cat "\$CG/\$f" 2>/dev/null || echo n/a; done > "\$1"; }
$SE search --index $IDX --queries warm.tsv --threads 4 $W --route rt/warm.ltr.route > /dev/null
$SE e13-select --store $STORES $pf --vocab in-warm/vocab.txt --qterms in-warm/qterms.jsonl --requests in-warm/requests.tsv --out /dev/null > /dev/null
memdump $OUT/mem-$tag-before.txt
$T -o $OUT/time-W-$tag.json $SE search --index $IDX --queries dev.tsv --threads 4 $W --route rt/dev.ltr.route > $OUT/W-$tag.json
$T -o $OUT/time-S-$tag.json $SE e13-select --store $STORES $pf --vocab in-dev/vocab.txt --qterms in-dev/qterms.jsonl --requests in-dev/requests.tsv --out /dev/null > $OUT/S-$tag.json
memdump $OUT/mem-$tag-after.txt
SH
      if [ "${DROP:-1}" = 1 ]; then sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'; fi   # DROP=0: dry run without sudo
      if [ "$cap" = none ]; then bash "$s"; else
        sudo systemd-run --scope --quiet -p MemoryMax="$cap" -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" --setenv=PATH="$PATH" bash "$s"
      fi
      echo "$(date -u +%T) rep $rep cap $lab mode $mode done" | tee -a "$OUT/stages.log"
    done
  done
done
