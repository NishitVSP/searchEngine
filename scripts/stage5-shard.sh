#!/usr/bin/env bash
# Stage 5 (E10-REVIEW.md Test 3): one shard of the production layout, streamed from FineWeb: text + URL fields,
# graph bisection (1M-page chunks, as Phase 3), no pruning, 8-bit impacts, the hybrid doc-id codec.
#   bash scripts/stage5-shard.sh OUT_IDX FIRST_FILE FILE_COUNT [LIMIT]
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=$1 FIRST=$2 COUNT=$3 LIMIT=${4:-0}
WORK="${WORK:-$HOME/work}"
mkdir -p "$WORK" results
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/target}"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
{ lscpu | grep -E "^Model name|^CPU\(s\)"; free -g | head -2; df -h "$WORK" | tail -1; } > results/machine.txt
python -I python/fineweb_stream.py --first "$FIRST" --count "$COUNT" --limit "$LIMIT" --tmp "$WORK/tmp" \
    --homepages /dev/null --stats results/stream.json \
  | /usr/bin/time -v "$SE" index --corpus /dev/stdin --out "$WORK/base" --threads "$(nproc)" --mem-mb 2048 \
    > results/base-index.json 2> results/base-index.log
rm -rf "$WORK/tmp"
/usr/bin/time -v "$SE" rewrite --index "$WORK/base" --out "$OUT" --order bp --bp-chunk 1000000 --codec hybrid \
    --threads "$(nproc)" > results/final-index.json 2> results/final-index.log
rm -rf "$WORK/base"
du -sh "$OUT" | tee results/size.txt
