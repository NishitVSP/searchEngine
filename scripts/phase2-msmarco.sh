#!/usr/bin/env bash
# Phase 2 on MS MARCO passages (judged quality): graph bisection, static pruning, impact bits,
# and the anytime work-budget curve.
#   bash scripts/phase2-msmarco.sh OUT_DIR        (needs the Phase 1 index at $DATA/idx/se-msmarco)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
. "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
THREADS="${THREADS:-$(nproc)}"
OUT="$1"
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
SRC="$DATA/idx/se-msmarco"
BP="$DATA/idx/p2-mm-bp"

rewrite() {  # name, args...
  local name=$1; shift
  if [ ! -f "$DATA/idx/p2-mm-$name/meta.json" ]; then
    rm -rf "$DATA/idx/p2-mm-$name"
    "$SE" rewrite --out "$DATA/idx/p2-mm-$name" --threads "$THREADS" "$@" > "$OUT/mm-$name-index.json"
  else
    "$SE" info --index "$DATA/idx/p2-mm-$name" > "$OUT/mm-$name-index.json"
  fi
}

evaluate() {  # name, index dir, extra search args...
  local name=$1 idx=$2; shift 2
  for s in dl19 dl20 dev; do
    local rel=2; [ "$s" = dev ] && rel=1
    "$SE" search --index "$idx" --queries "$DATA/msmarco/$s.tsv" --threads "$THREADS" --run "$OUT/mm-$name-$s.trec" "$@" > "$OUT/mm-$name-$s.json"
    python -I python/score.py "$OUT/mm-$name-$s.trec" "$DATA/msmarco/$s.qrels" --rel $rel > "$OUT/mm-$name-$s.quality.json"
  done
}

if [ "${STAGE:-all}" = combos ]; then
  echo "== combined settings, hybrid doc-id codec"
  rewrite bp-hybrid --index "$BP" --codec hybrid
  evaluate bp-hybrid "$DATA/idx/p2-mm-bp-hybrid"
  for p in 0.95 0.9; do
    rewrite bp-p$p-q6-hybrid --index "$BP" --prune $p --impact-bits 6 --codec hybrid
    evaluate bp-p$p-q6-hybrid "$DATA/idx/p2-mm-bp-p$p-q6-hybrid"
    for b in 8 16 0; do
      evaluate "bp-p$p-q6-hybrid-any-b$b" "$DATA/idx/p2-mm-bp-p$p-q6-hybrid" --ranges 64 --budget $b --k 10
    done
  done
  rm -f "$OUT"/*.trec
  echo done
  exit 0
fi

echo "== graph bisection"
rewrite bp --index "$SRC" --order bp --interpolative
"$SE" info --index "$SRC" > "$OUT/mm-orig-index.json"
evaluate orig "$SRC"
evaluate bp "$BP"

echo "== static pruning"
for p in 0.8 0.9 0.95; do
  rewrite bp-p$p --index "$BP" --prune $p --interpolative
  evaluate bp-p$p "$DATA/idx/p2-mm-bp-p$p"
done

echo "== impact bits"
for b in 6 5 4; do
  rewrite bp-q$b --index "$BP" --impact-bits $b
  evaluate bp-q$b "$DATA/idx/p2-mm-bp-q$b"
done

echo "== work budget (anytime ranking, 64 ranges, top 10)"
for idx in orig bp; do
  dir="$SRC"; [ "$idx" = bp ] && dir="$BP"
  for b in 1 2 4 8 16 32 0; do
    evaluate "$idx-any-b$b" "$dir" --ranges 64 --budget $b --k 10
  done
done
rm -f "$OUT"/*.trec
echo done
