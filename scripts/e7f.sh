#!/usr/bin/env bash
# E7f (REPRESENTATIONS.md): BM25 and the hybrid on MS MARCO v2 passages (138M) at 3M, 10M and 138M,
# TREC DL 2021 and 2022 judged queries. Needs msmarco_v2_passage.tar (21.8 GB, msmarco.z22.web.core.windows.net).
#   bash scripts/e7f.sh V2_DIR OUT_DIR E7A_DIR      env: SIZES (default "3000000 10000000"), THREADS
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
THREADS="${THREADS:-$(nproc)}"; SIZES="${SIZES:-3000000 10000000}"
V2=$1; OUT=$2; E7A=$3
mkdir -p "$OUT/runs"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
FULL="$V2/passages.jsonl.zst"
[ -f "$FULL" ] || { python -I python/e7_v2.py convert "$V2/msmarco_v2_passage.tar" "$FULL.tmp" && mv "$FULL.tmp" "$FULL"; }
[ -f "$OUT/dl22.qrels" ] || python -I python/e7_v2.py topics "$OUT"
build() {  # name, corpus
  [ -f "$V2/idx-$1/meta.json" ] || "$SE" index --corpus "$2" --out "$V2/idx-$1" --threads "$THREADS" --field text:1:0.4 > "$OUT/index-$1.json"
  for s in dl21 dl22; do
    [ -f "$OUT/runs/bm25-$1-$s.trec" ] || "$SE" search --index "$V2/idx-$1" --queries "$OUT/$s.tsv" --threads "$THREADS" --k 100 \
      --run "$OUT/runs/bm25-$1-$s.trec" > "$OUT/search-$1-$s.json"
  done
}
for n in $SIZES; do
  [ -f "$V2/sub-$n.jsonl.zst" ] || python -I python/e7_v2.py subset "$n" "$FULL" "$OUT" "$V2/sub-$n.jsonl.zst"
  build "n$n" "$V2/sub-$n.jsonl.zst"
done
build full "$FULL"
echo "$(date -u +%T) indexes and BM25 runs done" | tee -a "$OUT/stages.log"
[ -f "$OUT/texts.jsonl" ] || python -I python/e7_v2.py texts "$FULL" "$OUT/texts.jsonl" "$OUT"/runs/bm25-*.trec
for f in "$OUT"/runs/bm25-*.trec; do
  b=$(basename "$f" .trec); s=${b##*-}; size=${b#bm25-}; size=${size%-*}
  python -I python/e7_v2.py rerank "$OUT" "$OUT/texts.jsonl" "$E7A" "$f" "$s" "$OUT/runs/hy-$size"
done
for f in "$OUT"/runs/*.trec; do
  b=$(basename "$f" .trec); s=${b##*-}
  python -I python/score.py "$f" "$OUT/$s.qrels" --rel 2 > "$OUT/runs/$b.quality.json"
done
python -I python/e7f_report.py "$OUT" | tee "$OUT/summary.md"
