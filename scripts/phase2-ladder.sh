#!/usr/bin/env bash
# Phase 2 shard-size ladder on FineWeb: for each size, build the index (S4), measure bytes by
# component (S1) and latency (S3) as built and after bisection + pruning, and the work-budget
# curve as overlap with the exhaustive top 10 (S2).
#   bash scripts/phase2-ladder.sh OUT_DIR       (env: DATA, SIZES, PRUNE, BP_CHUNK, THREADS)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
. "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
THREADS="${THREADS:-$(nproc)}"
SIZES="${SIZES:-10000 30000 100000 300000 1000000 3000000 6000000}"
PRUNE="${PRUNE:-0.95}"
IMPACT_BITS="${IMPACT_BITS:-6}"
CODEC="${CODEC:-bp128}"
BP_CHUNK="${BP_CHUNK:-1000000}"
KEEP="${KEEP:-1000000}"   # delete ladder indexes above this size once measured (disk)
FINAL_MAX="${FINAL_MAX:-6000000}"  # above this size, measure the built index only (bisection ~10 min per 1M pages here)
OUT="$1"
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
# the largest corpus file available
CORPUS=$(ls -1 "$DATA"/fineweb/fineweb-*.jsonl.zst | sort -t- -k2 -n | tail -1)
Q="$DATA/msmarco/dev.tsv"
echo "corpus $CORPUS"

# Latency in memory, not disk: read the index files into the page cache, let the CPU cool for
# 30 s, run the queries once to warm up, then measure. (A 10M-page index measured right after its
# build was still on disk and read 3.5x slower.) Needs the index to fit in RAM.
measure() {  # index dir, output json, extra search args...
  local idx=$1 out=$2; shift 2
  cat "$idx"/* > /dev/null
  sleep 30
  "$SE" search --index "$idx" --queries "$Q" --threads "$THREADS" "$@" > /dev/null
  "$SE" search --index "$idx" --queries "$Q" --threads "$THREADS" "$@" > "$out"
}

for n in $SIZES; do
  base="$DATA/idx/lad-$n"
  final="$DATA/idx/lad-$n-final"
  echo "== $n pages"
  if [ ! -f "$base/meta.json" ]; then
    rm -rf "$base"
    /usr/bin/time -v "$SE" index --corpus "$CORPUS" --out "$base" --limit "$n" --threads "$THREADS" \
      > "$OUT/lad-$n-index.json" 2> "$OUT/lad-$n-index.log"
  fi
  measure "$base" "$OUT/lad-$n-dev.json" --k 10 --run "$OUT/lad-$n-safe.trec"
  if [ "$n" -gt "$FINAL_MAX" ]; then
    rm -f "$OUT"/lad-$n-*.trec
    if [ "$n" -gt "$KEEP" ]; then rm -rf "$base"; fi
    continue
  fi
  if [ ! -f "$final/meta.json" ]; then
    rm -rf "$final"
    chunk=$BP_CHUNK; [ "$n" -le "$BP_CHUNK" ] && chunk=0
    /usr/bin/time -v "$SE" rewrite --index "$base" --out "$final" --order bp --bp-chunk "$chunk" --prune "$PRUNE" \
      --impact-bits "$IMPACT_BITS" --codec "$CODEC" --interpolative --threads "$THREADS" \
      > "$OUT/lad-$n-final-index.json" 2> "$OUT/lad-$n-final-index.log"
  fi
  measure "$final" "$OUT/lad-$n-final-dev.json" --k 10 --run "$OUT/lad-$n-final.trec"
  # size with the hybrid doc-id codec (smaller, ~15% slower to decode)
  rm -rf "$final-hybrid"
  "$SE" rewrite --index "$final" --out "$final-hybrid" --codec hybrid > "$OUT/lad-$n-hybrid-index.json" 2>/dev/null
  rm -rf "$final-hybrid"
  for b in 1 2 4 8 16 0; do
    "$SE" search --index "$final" --queries "$Q" --threads "$THREADS" --k 10 --ranges 64 --budget $b \
      --run "$OUT/lad-$n-any-b$b.trec" > "$OUT/lad-$n-any-b$b.json"
  done
  # reference: the exhaustive top 10 of the unpruned index
  python -I python/overlap.py "$OUT/lad-$n-safe.trec" "$OUT/lad-$n-final.trec" "$OUT"/lad-$n-any-b*.trec > "$OUT/lad-$n-overlap.json"
  rm -f "$OUT"/lad-$n-*.trec
  if [ "$n" -gt "$KEEP" ]; then rm -rf "$base" "$final"; fi
done
echo done
