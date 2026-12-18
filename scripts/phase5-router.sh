#!/usr/bin/env bash
# AI-2 prototype on MS MARCO: route queries to the 64 topical doc-id ranges of the bisected
# index (Phase 2) with score bounds, score mass, or a learned ranker; compare at equal budgets.
#   bash scripts/phase5-router.sh OUT_DIR       (needs $DATA/idx/p2-mm-bp from Phase 2)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
. "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export IR_DATASETS_HOME="$DATA/ir_datasets"
THREADS="${THREADS:-$(nproc)}"
OUT="$1"
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
IDX="$DATA/idx/p2-mm-bp"

[ -f "$OUT/train.tsv" ] || python -I python/router.py queries "$DATA" "$OUT" --train "${TRAIN:-100000}"
for s in train dev dl19 dl20; do
  if [ ! -f "$OUT/$s.feat.ranges.tsv" ]; then
    "$SE" search --index "$IDX" --queries "$OUT/$s.tsv" --k 10 --latency-k 10 --threads "$THREADS" --run "$OUT/$s.exh.trec" > /dev/null
    "$SE" route-features --index "$IDX" --queries "$OUT/$s.tsv" --ranges 64 --out "$OUT/$s.feat.jsonl" --run "$OUT/$s.exh.trec" --threads "$THREADS"
  fi
done
python -I python/router.py train "$OUT"

for s in dev dl19 dl20; do
  rel=2; [ "$s" = dev ] && rel=1
  for r in bound mass ltr; do
    for b in 2 4 8 16; do
      "$SE" search --index "$IDX" --queries "$OUT/$s.tsv" --threads "$THREADS" --k 10 --ranges 64 --budget $b \
        --route "$OUT/$s.$r.route" --run "$OUT/$s.$r.b$b.trec" > "$OUT/$s.$r.b$b.json"
      python -I python/score.py "$OUT/$s.$r.b$b.trec" "$DATA/msmarco/$s.qrels" --rel $rel > "$OUT/$s.$r.b$b.quality.json"
    done
  done
done
rm -f "$OUT"/*.trec "$OUT"/train.feat.jsonl
echo done
