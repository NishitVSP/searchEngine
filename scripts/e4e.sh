#!/usr/bin/env bash
# Phase 4, E4e (LEARNED.md section 13): how the learned index's size and query time grow with shard
# size, against BM25 and the URL field, at 0.5M, 1M, 2M and 4M FineWeb pages, on the laptop.
#   bash scripts/e4e.sh OUT_DIR
#   env: WORK (default ~/se-data/e4e), THREADS, SIZES (default "500000 1000000 2000000 4000000"),
#        BP_CHUNK (default 1000000)
# Every stage leaves a .done marker in WORK, so running it again resumes where it stopped.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
OUT=$1
WORK="${WORK:-$HOME/se-data/e4e}"
THREADS="${THREADS:-$(nproc)}"
SIZES="${SIZES:-500000 1000000 2000000 4000000}"
BP_CHUNK="${BP_CHUNK:-1000000}"
MODEL=opensearch-project/opensearch-neural-sparse-encoding-doc-v2-mini
FW_DIR="${FW_DIR:-$HOME/se-data/e4d/fineweb}"   # E4d left file 0 here; files 1-3 are added
Q="${Q:-$HOME/se-data/e4d/q}"                   # fwdev.tsv and fwdev.lsr.tsv from E4d
mkdir -p "$OUT" "$WORK/enc"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
{ lscpu | grep -E "Model name|^CPU\(s\)"; free -g | head -2; nvidia-smi --query-gpu=name --format=csv,noheader || true; } > "$OUT/machine.txt"
stage() { [ -f "$WORK/$1.done" ]; }
mark() { touch "$WORK/$1.done"; echo "$(date -u +%T) $1 done" | tee -a "$OUT/stages.log"; }
max=0; for n in $SIZES; do [ "$n" -gt "$max" ] && max=$n; done
ROWS=1058640   # pages per sample-100BT file
nfiles=$(( (max + ROWS - 1) / ROWS ))

measure() {  # name, index dir, queries file
  cat "$2"/* > /dev/null
  "$SE" search --index "$2" --queries "$3" --threads "$THREADS" --k 10 > /dev/null
  "$SE" search --index "$2" --queries "$3" --threads "$THREADS" --k 10 > "$OUT/$1-fwdev.json"
}
production() {  # source, out, name, rewrite args...
  local src=$1 dst=$2 name=$3; shift 3
  rm -rf "$dst"
  "$SE" rewrite --index "$src" --out "$dst" --order bp --bp-chunk "$BP_CHUNK" --threads "$THREADS" "$@" > "$OUT/$name-index.json"
  rm -rf "$src"
}
stream() {  # first N FineWeb pages as JSONL (text + URL)
  set +o pipefail
  python -I python/fineweb_stream.py --path sample/100BT --first 0 --count "$nfiles" --limit "$1" --keep \
    --tmp "$FW_DIR" --homepages /dev/null --stats /dev/null
}

# 1. Encode the first $max pages once, file by file (resumable per file).
for ((k = 0; k < nfiles; k++)); do
  f="$WORK/enc/file-$k.jsonl.zst"
  [ -f "$f" ] && continue
  pq="$FW_DIR/sample/100BT/$(printf '%03d_00000' "$k").parquet"
  if [ ! -f "$pq" ]; then
    python -I -c 'import sys; from huggingface_hub import hf_hub_download
hf_hub_download("HuggingFaceFW/fineweb", sys.argv[2], repo_type="dataset", local_dir=sys.argv[1])' \
      "$FW_DIR" "sample/100BT/$(printf '%03d_00000' "$k").parquet"
  fi
  lim=$(( max - k * ROWS )); [ "$lim" -gt "$ROWS" ] && lim=$ROWS
  env -u MALLOC_ARENA_MAX python -I python/lsr_encode.py docs "$MODEL" "$pq" --limit "$lim" --id-offset $(( k * ROWS )) \
      2>> "$OUT/encode.log" | zstd -q -3 -T2 -o "$f.tmp" -f
  mv "$f.tmp" "$f"
  echo "$(date -u +%T) encoded file $k" >> "$OUT/stages.log"
done

# 2. Each size: BM25, learned, URL, then BM25 timed again.
for n in $SIZES; do
  if ! stage "size-$n"; then
    stream "$n" | "$SE" index --corpus /dev/stdin --out "$WORK/bm25" --threads "$THREADS" \
        --field text:1:0.4 --field url:10:0.75 > "$OUT/bm25-$n-built-index.json" 2> "$OUT/bm25-$n-built-index.log"
    set -o pipefail
    production "$WORK/bm25" "$WORK/bm25-prod" "bm25-$n-prod" --prune 0.95
    set +o pipefail
    zstd -dcq $(ls "$WORK"/enc/file-*.jsonl.zst | sort -V) | head -n "$n" \
      | "$SE" index --corpus /dev/stdin --out "$WORK/lsr" --threads "$THREADS" --vectors \
        > "$OUT/lsr-$n-built-index.json" 2> "$OUT/lsr-$n-built-index.log"
    set -o pipefail
    production "$WORK/lsr" "$WORK/lsr-bp" "lsr-$n-bp"
    "$SE" rewrite --index "$WORK/lsr-bp" --out "$WORK/lsr-p0.4" --threads "$THREADS" --prune 0.4 > "$OUT/lsr-$n-p0.4-index.json"
    rm -rf "$WORK/lsr-bp"
    stream "$n" | "$SE" index --corpus /dev/stdin --out "$WORK/url" --threads "$THREADS" --field url:10:0.75 \
        > "$OUT/url-$n-built-index.json" 2> "$OUT/url-$n-built-index.log"
    set -o pipefail
    production "$WORK/url" "$WORK/url-prod" "url-$n-prod" --prune 0.95
    measure "bm25-$n-prod" "$WORK/bm25-prod" "$Q/fwdev.tsv"
    measure "lsr-$n-p0.4" "$WORK/lsr-p0.4" "$Q/fwdev.lsr.tsv"
    measure "url-$n-prod" "$WORK/url-prod" "$Q/fwdev.tsv"
    measure "bm25-$n-prod-again" "$WORK/bm25-prod" "$Q/fwdev.tsv"
    rm -rf "$WORK/bm25-prod" "$WORK/lsr-p0.4" "$WORK/url-prod"
    mark "size-$n"
  fi
done
python -I python/e4e_report.py "$OUT" > "$OUT/summary.md"
echo done
