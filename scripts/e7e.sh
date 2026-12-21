#!/usr/bin/env bash
# E7e (REPRESENTATIONS.md): quality vs corpus size. For each N: a subset keeping every judged passage,
# its own BM25 index, exhaustive top 100; re-ranked by 1-bit and int8 page vectors; exact dense search.
# The full 8.8M point comes from E7a's runs (bm25 top 1000 cut to 100, re-ranked the same way).
#   bash scripts/e7e.sh OUT_DIR E7A_DIR       env: SIZES (default "300000 1000000 3000000"), THREADS
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}" QDIR="$DATA/msmarco"
THREADS="${THREADS:-$(nproc)}"; SIZES="${SIZES:-300000 1000000 3000000}"
OUT=$1; E7A=$2
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$DATA/msmarco/$1.qrels" --rel $rel; }
point() {  # dir, with runs/bm25-<set>.trec (top 100 or more) in place
  local D=$1
  for s in dl19 dl20 dev; do
    head_run "$D/runs/bm25-$s.trec" 100 > "$D/runs/bm25top-$s.trec"
    score "$s" "$D/runs/bm25top-$s.trec" > "$D/runs/bm25-$s.quality.json"
    for kind in bin int8; do
      python -I python/e7_rerank.py apply "$E7A" "$s" "$D/runs/bm25top-$s.trec" "$D/runs/$kind-$s.trec" "$kind" 100
      score "$s" "$D/runs/$kind-$s.trec" > "$D/runs/$kind-$s.quality.json"
    done
    [ -f "$D/runs/dense-$s.trec" ] && score "$s" "$D/runs/dense-$s.trec" > "$D/runs/dense-$s.quality.json"
  done
}
head_run() { awk -v k="$2" '$4 <= k' "$1"; }
for n in $SIZES; do
  D="$OUT/n$n"; mkdir -p "$D/runs"
  [ -f "$D/done" ] && continue
  [ -f "$D/ids.npy" ] || python -I python/e7_scale.py subset "$n" "$D"
  [ -f "$D/idx/meta.json" ] || "$SE" index --corpus "$D/passages.jsonl.zst" --out "$D/idx" --threads "$THREADS" --field text:1:0.4 > "$D/index.json"
  for s in dl19 dl20 dev; do
    "$SE" search --index "$D/idx" --queries "$DATA/msmarco/$s.tsv" --threads "$THREADS" --k 100 --run "$D/runs/bm25-$s.trec" > /dev/null
  done
  python -I python/e7_scale.py dense "$D" "$E7A"
  point "$D"
  rm -rf "$D/idx" "$D/passages.jsonl.zst"; rm -f "$D"/runs/*.trec
  touch "$D/done"; echo "$(date -u +%T) n=$n done" | tee -a "$OUT/stages.log"
done
D="$OUT/n8841823"; mkdir -p "$D/runs"
if [ ! -f "$D/done" ]; then
  for s in dl19 dl20 dev; do cp "$E7A/bm25/$s.trec" "$D/runs/bm25-$s.trec"; cp "$E7A/runs/bge-exact-$s.trec" "$D/runs/dense-$s.trec"; done
  point "$D"; rm -f "$D"/runs/*.trec; touch "$D/done"
fi
python -I python/e7e_report.py "$OUT" | tee "$OUT/summary.md"
