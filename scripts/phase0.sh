#!/usr/bin/env bash
# Phase 0 in one command: fetch data, build, index 1M web pages and MS MARCO, measure everything.
#   bash scripts/phase0.sh            (from WSL; env: DATA, PAGES, THREADS)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
. "$HOME/venvs/se/bin/activate"

export DATA="${DATA:-$HOME/se-data}"
export PAGES="${PAGES:-1000000}"
THREADS="${THREADS:-$(nproc)}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export IR_DATASETS_HOME="$DATA/ir_datasets"
OUT="runs/phase0-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"

echo "== data"
python -I python/prepare.py --data "$DATA" --pages "$PAGES"

echo "== build"
cargo build --release -q -p se-bench
BIN="$CARGO_TARGET_DIR/release/se-bench"
FW="$DATA/idx/fineweb-$PAGES"
MM="$DATA/idx/msmarco"
rm -rf "$FW" "$MM"

echo "== FineWeb: index, latency, navigational"
"$BIN" index --corpus "$DATA/fineweb/fineweb-$PAGES.jsonl.zst" --out "$FW" --threads "$THREADS" > "$OUT/fineweb-index.json"
"$BIN" search --index "$FW" --queries "$DATA/msmarco/dev.tsv" --threads "$THREADS" > "$OUT/fineweb-latency.json"
"$BIN" search --index "$FW" --queries "$DATA/nav/queries-$PAGES.tsv" --k 10 --run "$OUT/fineweb-nav.trec" --threads "$THREADS" > "$OUT/fineweb-nav.json"

echo "== MS MARCO passages: index, TREC DL 2019 and 2020"
"$BIN" index --corpus "$DATA/msmarco/passages.jsonl.zst" --out "$MM" --threads "$THREADS" > "$OUT/msmarco-index.json"
for s in dl19 dl20; do
  "$BIN" search --index "$MM" --queries "$DATA/msmarco/$s.tsv" --run "$OUT/$s.trec" --threads "$THREADS" > "$OUT/$s.json"
done

python -I python/evaluate.py "$OUT"
