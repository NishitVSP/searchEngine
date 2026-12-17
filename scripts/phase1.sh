#!/usr/bin/env bash
# Phase 1 in one command: our engine on MS MARCO (quality vs Anserini, speed vs PISA) and on
# 1M FineWeb pages (bytes, latency, navigational), plus the text store bake-off.
#   bash scripts/phase1.sh            (from WSL; env: DATA, PAGES, THREADS; PISA=0 to skip PISA)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
. "$HOME/venvs/se/bin/activate"

export DATA="${DATA:-$HOME/se-data}"
export PAGES="${PAGES:-1000000}"
THREADS="${THREADS:-$(nproc)}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export IR_DATASETS_HOME="$DATA/ir_datasets"
OUT="runs/phase1-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"

echo "== data"
python -I python/prepare.py --data "$DATA" --pages "$PAGES"

echo "== build and test"
cargo test --release -q -p se
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
MM="$DATA/idx/se-msmarco"
FW="$DATA/idx/se-fineweb-$PAGES"
rm -rf "$MM" "$FW"

echo "== MS MARCO passages"
"$SE" index --corpus "$DATA/msmarco/passages.jsonl.zst" --out "$MM" --threads "$THREADS" --field text:1:0.4 > "$OUT/msmarco-index.json"
head -n 1000 "$DATA/msmarco/dev.tsv" > "$OUT/dev1000.tsv"
"$SE" verify --index "$MM" --queries "$OUT/dev1000.tsv" --k 100 | tee "$OUT/verify.txt"
rm "$OUT/dev1000.tsv"
for s in dl19 dl20 dev; do
  rel=2; [ "$s" = dev ] && rel=1
  "$SE" search --index "$MM" --queries "$DATA/msmarco/$s.tsv" --threads "$THREADS" --run "$OUT/msmarco-$s.trec" > "$OUT/msmarco-$s.json"
  python -I python/score.py "$OUT/msmarco-$s.trec" "$DATA/msmarco/$s.qrels" --rel $rel > "$OUT/msmarco-$s.quality.json"
done
for a in exhaustive maxscore; do
  "$SE" search --index "$MM" --queries "$DATA/msmarco/dev.tsv" --threads "$THREADS" --algo $a > "$OUT/msmarco-dev-$a-latency.json"
done

echo "== FineWeb $PAGES pages"
"$SE" index --corpus "$DATA/fineweb/fineweb-$PAGES.jsonl.zst" --out "$FW" --threads "$THREADS" > "$OUT/fineweb-index.json"
"$SE" search --index "$FW" --queries "$DATA/msmarco/dev.tsv" --threads "$THREADS" > "$OUT/fineweb-dev.json"
"$SE" search --index "$FW" --queries "$DATA/nav/queries-$PAGES.tsv" --k 10 --run "$OUT/fineweb-nav.trec" --threads "$THREADS" > "$OUT/fineweb-nav.json"
python -I python/score.py "$OUT/fineweb-nav.trec" "$DATA/nav/qrels-$PAGES.txt" --nav > "$OUT/fineweb-nav.quality.json"

if [ "${PISA:-1}" = 1 ] && [ -x "$HOME/pisa/build/bin/queries" ]; then
  echo "== PISA baseline on MS MARCO"
  bash scripts/pisa-baseline.sh "$OUT"
fi

echo "== text store bake-off"
"$SE" store-bench --corpus "$DATA/fineweb/fineweb-$PAGES.jsonl.zst" --threads "$THREADS" > "$OUT/store-bench.json"

rm -f "$OUT"/*.trec
python -I python/phase1_report.py "$OUT"
