#!/usr/bin/env bash
# Phase 5, E5d (ROUTING.md): learned routing (64 ranges) over the bisected MS MARCO index at several
# static-pruning levels; nDCG@10 vs unpruned exhaustive, time vs 95%-pruned exhaustive.
#   bash scripts/e5d.sh OUT_DIR       env: DATA, PRUNES (default "1.0 0.99 0.98 0.95"), TRAIN, THREADS
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
THREADS="${THREADS:-$(nproc)}"
PRUNES="${PRUNES:-1.0 0.99 0.98 0.95}"
TRAIN="${TRAIN:-20000}"
R=64
OUT=$1
mkdir -p "$OUT/q"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
BP="$DATA/idx/p2-mm-bp"
head -n "$TRAIN" runs/phase5-router/train.tsv > "$OUT/q/train.tsv"
for s in dev dl19 dl20; do cp "$DATA/msmarco/$s.tsv" "$OUT/q/$s.tsv"; done
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$DATA/msmarco/$1.qrels" --rel $rel; }
idx_of() { if [ "$1" = 1.0 ]; then echo "$BP"; else echo "$DATA/idx/p2-mm-bp-p$1"; fi; }
for p in $PRUNES; do
  I=$(idx_of "$p")
  [ -f "$I/meta.json" ] || "$SE" rewrite --index "$BP" --out "$I" --prune "$p" --threads "$THREADS" > /dev/null
  "$SE" info --index "$I" > "$OUT/p$p-index.json"
done
# exhaustive on every index, timed back to back after one warm-up each
for p in $PRUNES; do
  I=$(idx_of "$p")
  "$SE" search --index "$I" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 > /dev/null
  for s in dev dl19 dl20; do
    "$SE" search --index "$I" --queries "$OUT/q/$s.tsv" --threads "$THREADS" --k 10 --run "$OUT/p$p-$s.exh.trec" > "$OUT/p$p-exh-$s.json"
    score "$s" "$OUT/p$p-$s.exh.trec" > "$OUT/p$p-exh-$s.quality.json"
  done
done
SHARES="4 5 6 8 10 12 16"   # sixteenths
for p in $PRUNES; do
  I=$(idx_of "$p"); D="$OUT/p$p"; mkdir -p "$D"
  "$SE" search --index "$I" --queries "$OUT/q/train.tsv" --threads "$THREADS" --k 10 --run "$OUT/p$p-train.exh.trec" > /dev/null
  for s in train dev dl19 dl20; do
    cp "$OUT/q/$s.tsv" "$D/$s.tsv"
    "$SE" route-features --index "$I" --queries "$D/$s.tsv" --ranges $R --out "$D/$s.feat.jsonl" \
        --run "$OUT/p$p-$s.exh.trec" --threads "$THREADS"
  done
  python -I python/router.py train "$D" --ranges $R > "$D/train.log"
  rm -f "$D"/*.feat.jsonl
  for x in $SHARES; do
    b=$(( R * x / 16 ))
    for s in dev dl19 dl20; do
      "$SE" search --index "$I" --queries "$D/$s.tsv" --threads "$THREADS" --k 10 --ranges $R --budget "$b" \
        --route "$D/$s.ltr.route" --run "$D/$s.x$x.trec" > "$D/$s.x$x.json"
      score "$s" "$D/$s.x$x.trec" > "$D/$s.x$x.quality.json"
      rm -f "$D/$s.x$x.trec"
    done
  done
  rm -f "$D"/*.route
  echo "$(date -u +%T) p$p done" | tee -a "$OUT/stages.log"
done
rm -f "$OUT"/*.trec
python -I python/e5d_report.py "$OUT" > "$OUT/summary.md"
echo done
