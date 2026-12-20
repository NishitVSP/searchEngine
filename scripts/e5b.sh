#!/usr/bin/env bash
# Phase 5, E5b (ROUTING.md): share of the corpus a query must score vs the number of topical ranges,
# for the learned router and score-bound order, on the bisected MS MARCO and FineWeb 1M indexes.
#   bash scripts/e5b.sh OUT_DIR
#   env: DATA (default ~/se-data), RANGES (default "64 256 1024"), TRAIN (default 20000), THREADS
# Each (index, ranges) pair leaves summary files in OUT_DIR/<corpus>-r<R>; finished pairs are skipped.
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

# Queries: the first $TRAIN of Phase 5's shuffled MS MARCO training questions, and the eval sets.
head -n "$TRAIN" runs/phase5-router/train.tsv > "$OUT/q/train.tsv"
for s in dev dl19 dl20; do cp "$DATA/msmarco/$s.tsv" "$OUT/q/$s.tsv"; done

for corpus in mm fw; do
  case $corpus in
    mm) IDX="$DATA/idx/p2-mm-bp"; SETS="train dev dl19 dl20" ;;
    fw) IDX="$DATA/idx/p2-fw1m-bp"; SETS="train dev" ;;
  esac
  # exhaustive top 10 once per corpus (the labels and the recall reference)
  for s in $SETS; do
    [ -f "$OUT/$corpus-$s.exh.trec" ] || "$SE" search --index "$IDX" --queries "$OUT/q/$s.tsv" --k 10 \
        --threads "$THREADS" --run "$OUT/$corpus-$s.exh.trec" > "$OUT/$corpus-$s.exh.json"
  done
  for r in $RANGES; do
    D="$OUT/$corpus-r$r"
    [ -f "$D/route_recall.json" ] && continue
    mkdir -p "$D"
    for s in $SETS; do
      cp "$OUT/q/$s.tsv" "$D/$s.tsv"
      "$SE" route-features --index "$IDX" --queries "$D/$s.tsv" --ranges "$r" --out "$D/$s.feat.jsonl" \
          --run "$OUT/$corpus-$s.exh.trec" --threads "$THREADS"
    done
    python -I python/router.py train "$D" --ranges "$r" > "$D/train.log"
    rm -f "$D/train.feat.jsonl"
    if [ "$corpus" = mm ]; then
      for s in dev dl19 dl20; do
        rel=2; [ "$s" = dev ] && rel=1
        for router in bound ltr; do
          for f in 32 16 8; do
            b=$(( r / f ))
            "$SE" search --index "$IDX" --queries "$D/$s.tsv" --threads "$THREADS" --k 10 --ranges "$r" --budget "$b" \
              --route "$D/$s.$router.route" --run "$D/$s.$router.f$f.trec" > "$D/$s.$router.f$f.json"
            python -I python/score.py "$D/$s.$router.f$f.trec" "$DATA/msmarco/$s.qrels" --rel $rel > "$D/$s.$router.f$f.quality.json"
            rm -f "$D/$s.$router.f$f.trec"
          done
        done
      done
    fi
    rm -f "$D"/*.route "$D"/*.feat.jsonl
    echo "$(date -u +%T) $corpus r$r done" | tee -a "$OUT/stages.log"
  done
done
for s in dev dl19 dl20; do
  rel=2; [ "$s" = dev ] && rel=1
  python -I python/score.py "$OUT/mm-$s.exh.trec" "$DATA/msmarco/$s.qrels" --rel $rel > "$OUT/mm-$s.exh.quality.json"
done
rm -f "$OUT"/*.trec
python -I python/e5b_report.py "$OUT" > "$OUT/summary.md"
echo done
