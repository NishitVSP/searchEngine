#!/usr/bin/env bash
# Phase 4, E4d (LEARNED.md section 11): learned term weights on real web pages, on the laptop GPU.
#   A. MS MARCO documents (3.2M web pages), TREC DL 2019/2020 document queries with human judgments
#      and MS MARCO document dev: BM25 over the whole page vs OpenSearch doc-v2-mini over the first
#      512 tokens (title + body), each in its production layout, timed on the same machine.
#   B. FineWeb pages (first 500K of sample-100BT file 0): the same two indexes, size and latency only.
#   bash scripts/e4d.sh OUT_DIR
#   env: WORK (default ~/se-data/e4d), THREADS, LIMIT (pages for a smoke test; 0 = all),
#        FW_PAGES (default 500000), PARTS (encoding slices for resuming, default 16)
# Every stage leaves a .done marker in WORK, so running it again resumes where it stopped.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
OUT=$1
WORK="${WORK:-$HOME/se-data/e4d}"
THREADS="${THREADS:-$(nproc)}"
LIMIT="${LIMIT:-0}"
FW_PAGES="${FW_PAGES:-500000}"
PARTS="${PARTS:-16}"
MODEL=opensearch-project/opensearch-neural-sparse-encoding-doc-v2-mini
export IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
mkdir -p "$OUT" "$WORK/q" "$WORK/enc"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
{ lscpu | grep -E "Model name|^CPU\(s\)"; free -g | head -2; nvidia-smi --query-gpu=name --format=csv,noheader || true; } > "$OUT/machine.txt"
LIM=(); if [ "$LIMIT" != 0 ]; then LIM=(--limit "$LIMIT"); fi
stage() { [ -f "$WORK/$1.done" ]; }
mark() { touch "$WORK/$1.done"; echo "$(date -u +%T) $1 done" | tee -a "$OUT/stages.log"; }

measure() {  # name, index dir, query suffix (".lsr" for encoded), sets...
  local name=$1 idx=$2 sfx=$3; shift 3
  cat "$idx"/* > /dev/null
  for s in "$@"; do
    local q="$WORK/q/$s$sfx.tsv" rel=1
    "$SE" search --index "$idx" --queries "$q" --threads "$THREADS" --k 10 > /dev/null
    "$SE" search --index "$idx" --queries "$q" --threads "$THREADS" --run "$WORK/$name-$s.trec" > "$OUT/$name-$s.json"
    if [ -f "$WORK/q/$s.qrels" ]; then
      python -I python/score.py "$WORK/$name-$s.trec" "$WORK/q/$s.qrels" --rel $rel > "$OUT/$name-$s.quality.json"
    fi
    rm -f "$WORK/$name-$s.trec"
  done
}
production() {  # source index, out index, name: bisection + 95% (BM25) or given pruning
  local src=$1 dst=$2 name=$3; shift 3
  rm -rf "$dst"
  "$SE" rewrite --index "$src" --out "$dst" --order bp --bp-chunk 2000000 --threads "$THREADS" "$@" > "$OUT/$name-index.json"
}

# A0. Queries and judgments (DL19/DL20 documents, MS MARCO document dev), text and encoded.
if ! stage queries; then
  : > "$WORK/roots.tsv"
  python -I python/msmarco_doc.py queries "$WORK/q" --roots "$WORK/roots.tsv" 2> "$OUT/queries.log"
  for s in dl19 dl20 dev; do python -I python/lsr_encode.py queries "$MODEL" "$WORK/q/$s.tsv" > "$WORK/q/$s.lsr.tsv"; done
  mark queries
fi

# A1. BM25 over whole pages (text = title + body, url), as built and in the production layout.
if ! stage bm25; then
  set +o pipefail
  python -I python/msmarco_doc.py stream --roots "$WORK/roots-all.tsv" --limit "$LIMIT" \
    | "$SE" index --corpus /dev/stdin --out "$WORK/bm25" --threads "$THREADS" --field text:1:0.4 --field url:10:0.75 \
    > "$OUT/bm25-built-index.json" 2> "$OUT/bm25-built-index.log"
  set -o pipefail
  measure bm25-built "$WORK/bm25" "" dl19 dl20 dev
  production "$WORK/bm25" "$WORK/bm25-prod" bm25-prod --prune 0.95
  rm -rf "$WORK/bm25"
  measure bm25-prod "$WORK/bm25-prod" "" dl19 dl20 dev
  mark bm25
fi

# A2. Encode the first 512 tokens of every document on the GPU, in resumable slices. (The tokenizer
# threads run 1.7x slower with MALLOC_ARENA_MAX=2, which the launcher may set for the index builds.)
for ((i = 0; i < PARTS; i++)); do
  f="$WORK/enc/part-$i.jsonl.zst"
  if [ ! -f "$f" ]; then
    env -u MALLOC_ARENA_MAX python -I python/lsr_encode.py docs "$MODEL" irds-doc --shard "$i/$PARTS" --limit $(( LIMIT / PARTS )) \
      2>> "$OUT/encode.log" | zstd -q -3 -T2 -o "$f.tmp" -f
    mv "$f.tmp" "$f"
    echo "$(date -u +%T) encoded part $i" >> "$OUT/stages.log"
  fi
done

# A3. The learned index: as built, bisected, then pruned to 40% (adopted), 50% and 60%.
if ! stage lsr; then
  # shellcheck disable=SC2046
  zstd -dcq $(ls "$WORK"/enc/part-*.jsonl.zst | sort -V) \
    | "$SE" index --corpus /dev/stdin --out "$WORK/lsr" --threads "$THREADS" --vectors \
    > "$OUT/lsr-built-index.json" 2> "$OUT/lsr-built-index.log"
  measure lsr-built "$WORK/lsr" .lsr dl19 dl20 dev
  production "$WORK/lsr" "$WORK/lsr-bp" lsr-bp
  rm -rf "$WORK/lsr"
  for p in 0.4 0.5 0.6; do
    "$SE" rewrite --index "$WORK/lsr-bp" --out "$WORK/lsr-p$p" --threads "$THREADS" --prune "$p" > "$OUT/lsr-p$p-index.json"
    measure "lsr-p$p" "$WORK/lsr-p$p" .lsr dl19 dl20 dev
    rm -rf "$WORK/lsr-p$p"
  done
  rm -rf "$WORK/lsr-bp"
  mark lsr
fi
rm -rf "$WORK/bm25-prod"

# B. FineWeb pages: BM25 (production) vs learned (pruned to 40%), size and dev-query latency.
FW="$WORK/fineweb/sample/100BT/000_00000.parquet"
if ! stage fineweb; then
  if [ ! -f "$FW" ]; then
    python -I -c 'import sys; from huggingface_hub import hf_hub_download
hf_hub_download("HuggingFaceFW/fineweb", "sample/100BT/000_00000.parquet", repo_type="dataset", local_dir=sys.argv[1])' "$WORK/fineweb"
  fi
  cp "$HOME/se-data/q-e2c/dev.tsv" "$WORK/q/fwdev.tsv"
  python -I python/lsr_encode.py queries "$MODEL" "$WORK/q/fwdev.tsv" > "$WORK/q/fwdev.lsr.tsv"
  set +o pipefail
  python -I python/fineweb_stream.py --path sample/100BT --first 0 --count 1 --limit "$FW_PAGES" --keep \
      --tmp "$WORK/fineweb" --homepages /dev/null --stats "$OUT/fw-stream.json" \
    | "$SE" index --corpus /dev/stdin --out "$WORK/fw-bm25" --threads "$THREADS" --field text:1:0.4 --field url:10:0.75 \
    > "$OUT/fw-bm25-built-index.json" 2> "$OUT/fw-bm25-built-index.log"
  set -o pipefail
  production "$WORK/fw-bm25" "$WORK/fw-bm25-prod" fw-bm25-prod --prune 0.95
  rm -rf "$WORK/fw-bm25"
  measure fw-bm25-prod "$WORK/fw-bm25-prod" "" fwdev
  env -u MALLOC_ARENA_MAX python -I python/lsr_encode.py docs "$MODEL" "$FW" --limit "$FW_PAGES" 2>> "$OUT/encode-fw.log" \
    | "$SE" index --corpus /dev/stdin --out "$WORK/fw-lsr" --threads "$THREADS" --vectors \
    > "$OUT/fw-lsr-built-index.json" 2> "$OUT/fw-lsr-built-index.log"
  production "$WORK/fw-lsr" "$WORK/fw-lsr-bp" fw-lsr-bp
  rm -rf "$WORK/fw-lsr"
  "$SE" rewrite --index "$WORK/fw-lsr-bp" --out "$WORK/fw-lsr-p0.4" --threads "$THREADS" --prune 0.4 > "$OUT/fw-lsr-p0.4-index.json"
  rm -rf "$WORK/fw-lsr-bp"
  measure fw-lsr-p0.4 "$WORK/fw-lsr-p0.4" .lsr fwdev
  # the BM25 run again right after, so the two latencies share the machine's state
  measure fw-bm25-prod-again "$WORK/fw-bm25-prod" "" fwdev
  rm -rf "$WORK/fw-lsr-p0.4" "$WORK/fw-bm25-prod"
  mark fineweb
fi

# B2 (added after the first run). The learned index holds text only, BM25 text and URL; the URL
# field still has to be indexed, so measure it alone on the same pages (LEARNED.md section 12).
if ! stage url; then
  set +o pipefail
  python -I python/fineweb_stream.py --path sample/100BT --first 0 --count 1 --limit "$FW_PAGES" --keep \
      --tmp "$WORK/fineweb" --homepages /dev/null --stats /dev/null \
    | "$SE" index --corpus /dev/stdin --out "$WORK/fw-url" --threads "$THREADS" --field url:10:0.75 \
    > "$OUT/fw-url-built-index.json" 2> "$OUT/fw-url-built-index.log"
  set -o pipefail
  production "$WORK/fw-url" "$WORK/fw-url-prod" fw-url-prod --prune 0.95
  rm -rf "$WORK/fw-url"
  measure fw-url-prod "$WORK/fw-url-prod" "" fwdev
  rm -rf "$WORK/fw-url-prod"
  mark url
fi
python -I python/e4d_report.py "$OUT" > "$OUT/summary.md"
echo done
