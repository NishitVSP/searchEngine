#!/usr/bin/env bash
# Phase 5, E5c (ROUTING.md): judged quality (nDCG@10 on DL19, DL20, MS MARCO dev) and time vs share
# of the corpus scored, learned router and bound order, at 64, 256 and 1,024 ranges of the bisected
# MS MARCO index.
#   bash scripts/e5c.sh OUT_DIR       env: DATA, RANGES, TRAIN (default 20000), THREADS
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
THREADS="${THREADS:-$(nproc)}"
RANGES="${RANGES:-64 256 1024}"
TRAIN="${TRAIN:-20000}"
OUT=$1
mkdir -p "$OUT/q"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
IDX="$DATA/idx/p2-mm-bp"
head -n "$TRAIN" runs/phase5-router/train.tsv > "$OUT/q/train.tsv"
for s in dev dl19 dl20; do cp "$DATA/msmarco/$s.tsv" "$OUT/q/$s.tsv"; done
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$DATA/msmarco/$1.qrels" --rel $rel; }

# exhaustive: labels, quality and the reference time (warm-up pass first)
"$SE" search --index "$IDX" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 > /dev/null
for s in train dev dl19 dl20; do
  "$SE" search --index "$IDX" --queries "$OUT/q/$s.tsv" --threads "$THREADS" --k 10 --run "$OUT/$s.exh.trec" > "$OUT/exh-$s.json"
  [ "$s" = train ] || score "$s" "$OUT/$s.exh.trec" > "$OUT/exh-$s.quality.json"
done
# shares as eighths/sixteenths of the ranges: 1/8 3/16 1/4 3/8 1/2 5/8 3/4 1
SHARES="2 3 4 6 8 10 12 16"   # in sixteenths
for r in $RANGES; do
  D="$OUT/r$r"; mkdir -p "$D"
  for s in train dev dl19 dl20; do
    cp "$OUT/q/$s.tsv" "$D/$s.tsv"
    "$SE" route-features --index "$IDX" --queries "$D/$s.tsv" --ranges "$r" --out "$D/$s.feat.jsonl" \
        --run "$OUT/$s.exh.trec" --threads "$THREADS"
  done
  python -I python/router.py train "$D" --ranges "$r" > "$D/train.log"
  rm -f "$D"/*.feat.jsonl
  for router in ltr bound; do
    for x in $SHARES; do
      b=$(( r * x / 16 ))
      for s in dev dl19 dl20; do
        "$SE" search --index "$IDX" --queries "$D/$s.tsv" --threads "$THREADS" --k 10 --ranges "$r" --budget "$b" \
          --route "$D/$s.$router.route" --run "$D/$s.$router.x$x.trec" > "$D/$s.$router.x$x.json"
        score "$s" "$D/$s.$router.x$x.trec" > "$D/$s.$router.x$x.quality.json"
        rm -f "$D/$s.$router.x$x.trec"
      done
    done
  done
  rm -f "$D"/*.route
  echo "$(date -u +%T) r$r done" | tee -a "$OUT/stages.log"
done
rm -f "$OUT"/*.trec
python -I python/e5c_report.py "$OUT" > "$OUT/summary.md"
echo done
