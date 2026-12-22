#!/usr/bin/env bash
# E10 stage 0 (E10-ADDENDUM.md section 2), all 8,841,823 MS MARCO v1 passages.
#   bash scripts/e10-stage0.sh a OUT     0a: frozen proposer on DL19, DL20, dev; coverage; 100 dev proposals for review
#   bash scripts/e10-stage0.sh b OUT     0b: exact pools, exchange, MiniLM judge on L and E10, W validity check, scores
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
STAGE=$1; OUT=$2; I="$DATA/idx/p2-mm-bp"; N=8841823
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }
if [ "$STAGE" = a ]; then
  python -I python/e10_models.py vocab "$OUT"
  "$SE" e10-analyze --index "$I" --words "$OUT/vocab.txt" --out "$OUT/vocab-map.jsonl"
  for s in dl19 dl20 dev; do
    "$SE" e10-analyze --index "$I" --queries "$QDIR/$s.tsv" --out "$OUT/$s.analyzed.jsonl"
    python -I python/e10_models.py propose "$OUT/$s.analyzed.jsonl" "$OUT/vocab-map.jsonl" $N "$OUT/$s.proposals.jsonl"
  done
  python -I python/e10_models.py review "$OUT/dev.proposals.jsonl" "$OUT/review.tsv"
  exit 0
fi
for s in dl19 dl20 dev; do
  "$SE" e10-pools --index "$I" --proposals "$OUT/$s.proposals.jsonl" --k 160 --out "$OUT/$s.pools.jsonl"
  python -I python/e10_models.py exchange "$OUT/$s.pools.jsonl" "$OUT/$s"
  "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads 8 --k 160 --run "$OUT/$s/W-pre.trec" > /dev/null
done
python -I python/e10_models.py judge --queries "$QDIR"/dl19.tsv "$QDIR"/dl20.tsv "$QDIR"/dev.tsv --out "$OUT/judge.txt" \
  "$OUT"/dl19/L.trec "$OUT"/dl19/E10.trec "$OUT"/dl20/L.trec "$OUT"/dl20/E10.trec "$OUT"/dev/L.trec "$OUT"/dev/E10.trec "$OUT"/*/W-pre.trec
for s in dl19 dl20 dev; do
  for m in L E10 W-pre; do
    score "$s" "$OUT/$s/$m.trec" > "$OUT/$s/$m.pre.quality.json"
    python -I python/e10_models.py rank "$OUT/judge.txt" "$OUT/$s/$m.trec" "$OUT/$s/$m.judged.trec"
    score "$s" "$OUT/$s/$m.judged.trec" > "$OUT/$s/$m.judged.quality.json"
  done
done
python -I python/e10_stage0_report.py "$OUT" | tee "$OUT/summary.md"
