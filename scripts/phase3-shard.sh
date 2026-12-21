#!/usr/bin/env bash
# Phase 3: build and measure one FineWeb shard, streamed from Hugging Face (the corpus is never
# stored). Runs on a free GitHub runner (20 at once: .github/workflows/phase3.yml) or the laptop.
#   bash scripts/phase3-shard.sh OUT_DIR QUERIES_DIR FIRST_FILE FILE_COUNT
#   env: WORK      scratch dir for indexes (default ~/se-data/phase3-work)
#        LIMIT     stop after this many pages (0: every page of the files)
#        FINAL     1: also bisect + prune + re-quantize (the production layout); 0: built index only
#        COLD      1: also measure with the index evicted from the page cache (index > RAM)
#        FW_PATH   FineWeb folder (default sample/100BT); FW_TMP, FW_KEEP=1 to read parquet files
#                  already on disk without deleting them
#        FIELDS    index fields, e.g. "text:1:0.4 url:10:0.75 home:0.25:0:exact" (default: text, url)
#        SITE_FIELDS=1  add the site/home/homet fields (NAVIGATION.md); POP=FILE popularity ranks
#        SEARCH_FLAGS   extra search flags, e.g. "--concat --sep-weight home=2"
#        NAV_VARIANTS   more navigational runs, "name:flags;name:flags" (flags override
#                       SEARCH_FLAGS), each as base-nav-NAME and final-nav-NAME
#        DEV_VARIANTS   the dev queries again with other flags, same format, each as
#                       base-dev-NAME and final-dev-NAME (same machine, so latencies compare)
#        THREADS, PRUNE, IMPACT_BITS, BP_CHUNK
#        BUILD_THREADS, MEM_MB  indexer threads and inversion memory (less RAM on the laptop)
#        RESUME=1  the built index and its measurements exist: go straight to the production layout
# Outputs in OUT_DIR: machine.txt, stream.json, homepages.tsv, {base,final}-index.{json,log},
# hybrid-index.json, and per measurement NAME.json (latency report), NAME.times (per-query ms),
# NAME.trec (top 10 per query, global page ids).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
OUT=$1 QDIR=$2 FIRST=$3 COUNT=$4
WORK="${WORK:-$HOME/se-data/phase3-work}"
LIMIT="${LIMIT:-0}"
FINAL="${FINAL:-1}"
COLD="${COLD:-0}"
THREADS="${THREADS:-$(nproc)}"
PRUNE="${PRUNE:-0.95}"
IMPACT_BITS="${IMPACT_BITS:-6}"
BP_CHUNK="${BP_CHUNK:-1000000}"
BUILD_THREADS="${BUILD_THREADS:-$THREADS}"
MEM_MB="${MEM_MB:-2048}"
FW_PATH="${FW_PATH:-sample/100BT}"
FW_TMP="${FW_TMP:-$WORK/tmp}"
KEEP_ARG=""; if [ "${FW_KEEP:-0}" = 1 ]; then KEEP_ARG=--keep; fi
FIELD_ARGS=(); for f in ${FIELDS:-}; do FIELD_ARGS+=(--field "$f"); done
SITE_ARGS=(); if [ "${SITE_FIELDS:-0}" = 1 ]; then SITE_ARGS+=(--site-fields); fi
if [ -n "${POP:-}" ]; then SITE_ARGS+=(--pop "$POP"); fi
read -r -a SFLAGS <<< "${SEARCH_FLAGS:-}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
mkdir -p "$OUT" "$WORK"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
base="$WORK/base" final="$WORK/final"
if [ "${RESUME:-0}" = 1 ] && [ -f "$base/meta.json" ]; then
  rm -rf "$final" "$final-hybrid" "$WORK/tmp"
else
  rm -rf "$base" "$final" "$final-hybrid" "$WORK/tmp"
  { lscpu | grep -E "^Model name|^CPU\(s\)"; free -g | head -2; df -h "$WORK" | tail -1; } > "$OUT/machine.txt"
fi

# Latency with the index in the page cache: read it in, let the CPU settle, run the queries once
# to warm up, then measure. With COLD=1 the index is evicted first instead (no warm-up run).
measure() {  # index dir, name, queries file, extra search args...
  local idx=$1 name=$2 q=$3; shift 3
  cat "$idx"/* > /dev/null
  sleep 10
  "$SE" search --index "$idx" --queries "$q" --threads "$THREADS" --k 10 "${SFLAGS[@]}" "$@" > /dev/null
  "$SE" search --index "$idx" --queries "$q" --threads "$THREADS" --k 10 "${SFLAGS[@]}" \
    --run "$OUT/$name.trec" --times "$OUT/$name.times" "$@" > "$OUT/$name.json"
}
measure_cold() {
  local idx=$1 name=$2 q=$3; shift 3
  python -I -c 'import os, sys
for p in sys.argv[1:]:
    fd = os.open(p, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)' "$idx"/*
  "$SE" search --index "$idx" --queries "$q" --threads "$THREADS" --k 10 "${SFLAGS[@]}" \
    --run "$OUT/$name.trec" --times "$OUT/$name.times" "$@" > "$OUT/$name.json"
}

# 1. Build (S4): FineWeb parquet -> JSONL -> indexer, through a pipe.
RESUME="${RESUME:-0}"
if [ "$RESUME" = 1 ] && [ -f "$base/meta.json" ]; then
  echo "resuming from $base"
else
python -I python/fineweb_stream.py --path "$FW_PATH" --first "$FIRST" --count "$COUNT" --limit "$LIMIT" \
    --tmp "$FW_TMP" $KEEP_ARG "${SITE_ARGS[@]}" --homepages "$OUT/homepages.tsv" --stats "$OUT/stream.json" \
  | /usr/bin/time -v "$SE" index --corpus /dev/stdin --out "$base" --threads "$BUILD_THREADS" --mem-mb "$MEM_MB" "${FIELD_ARGS[@]}" \
    > "$OUT/base-index.json" 2> "$OUT/base-index.log"
rm -rf "$WORK/tmp"
fi

# 2. The index as built (S1 bytes, S3 latency): the exhaustive reference top 10.
nav_variants() {  # index dir, prefix
  local v name flags
  IFS=';' read -r -a vs <<< "${NAV_VARIANTS:-}"
  for v in "${vs[@]}"; do
    name=${v%%:*} flags=${v#*:}
    read -r -a f <<< "$flags"
    measure "$1" "$2-nav-$name" "$QDIR/nav.tsv" "${f[@]}"
  done
}
dev_variants() {  # index dir, prefix
  local v name flags
  IFS=';' read -r -a vs <<< "${DEV_VARIANTS:-}"
  for v in "${vs[@]}"; do
    name=${v%%:*} flags=${v#*:}
    read -r -a f <<< "$flags"
    measure "$1" "$2-dev-$name" "$QDIR/dev.tsv" "${f[@]}"
  done
}
if [ "$RESUME" != 1 ]; then
  if [ "$COLD" = 1 ]; then measure_cold "$base" base-dev-cold "$QDIR/dev.tsv"; fi
  measure "$base" base-dev "$QDIR/dev.tsv"
  measure "$base" base-nav "$QDIR/nav.tsv"
  nav_variants "$base" base
  dev_variants "$base" base
fi
if [ "$FINAL" != 1 ]; then echo done; exit 0; fi

# 3. Production layout: bisection order, pruning, 6-bit impacts; then the same measurements and
#    the work budget (anytime ranking over 64 ranges, 8 or 16 visited).
/usr/bin/time -v "$SE" rewrite --index "$base" --out "$final" --order bp --bp-chunk "$BP_CHUNK" \
    --prune "$PRUNE" --impact-bits "$IMPACT_BITS" --codec bp128 --interpolative --threads "$THREADS" \
  > "$OUT/final-index.json" 2> "$OUT/final-index.log"
rm -rf "$base"
measure "$final" final-dev "$QDIR/dev.tsv"
measure "$final" final-nav "$QDIR/nav.tsv"
nav_variants "$final" final
dev_variants "$final" final
for b in 8 16; do
  measure "$final" "any-b$b" "$QDIR/dev.tsv" --ranges 64 --budget "$b"
done
# size with the hybrid doc-id codec
"$SE" rewrite --index "$final" --out "$final-hybrid" --codec hybrid > "$OUT/hybrid-index.json" 2>/dev/null
# KEEP_FINAL=1 leaves the production-layout index in $WORK/final (E3c joins shards)
if [ "${KEEP_FINAL:-0}" = 1 ]; then rm -rf "$final-hybrid"; else rm -rf "$final" "$final-hybrid"; fi
echo done
