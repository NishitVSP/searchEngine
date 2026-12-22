#!/usr/bin/env bash
# E10-ADDENDUM section 3, candidate W on all 8.8M MS MARCO v1 passages: BM25 top 160, over the whole index and
# routed to 4/64 ranges (E7b's learned routes), re-ranked by MiniLM-L6 on 96-token prefixes. Also the judge's
# throughput benchmark and same-session single-thread timing of the routed first stage against the base.
#   bash scripts/e10-w.sh OUT ROUTES       (ROUTES: E7b dir with {dl19,dl20,dev}.ltr.route)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
OUT=$1; ROUTES=$2; I="$DATA/idx/p2-mm-bp"
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }
for s in dl19 dl20 dev; do
  mkdir -p "$OUT/$s"
  [ -f "$OUT/$s/routed-pre.trec" ] && continue
  "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads 8 --k 160 --run "$OUT/$s/full-pre.trec" > /dev/null
  "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads 8 --k 160 --ranges 64 --budget 4 \
    --route "$ROUTES/$s.ltr.route" --run "$OUT/$s/routed-pre.trec" > /dev/null
done
[ -f "$OUT/judge-bench.json" ] || python -I python/e10_models.py bench "$OUT/judge-bench.json"
python -I python/e10_models.py judge --queries "$QDIR"/dl19.tsv "$QDIR"/dl20.tsv "$QDIR"/dev.tsv --out "$OUT/judge.txt" "$OUT"/*/*-pre.trec
for s in dl19 dl20 dev; do
  for m in full routed; do
    score "$s" "$OUT/$s/$m-pre.trec" > "$OUT/$s/$m-pre.quality.json"
    python -I python/e10_models.py rank "$OUT/judge.txt" "$OUT/$s/$m-pre.trec" "$OUT/$s/$m-W.trec"
    score "$s" "$OUT/$s/$m-W.trec" > "$OUT/$s/$m-W.quality.json"
  done
done
QVEC="$HOME/se-runs/e7a/bge-q-dev.npy" CONFIGS="ref fk10-x5 k160-x1 fk160-x1 fs200-x1" REPS=5 \
  bash scripts/e7b-time.sh "$OUT/time" "$ROUTES" > "$OUT/time.log" 2>&1
rm -f "$OUT"/*/*.trec
python -I python/e10_w_report.py "$OUT" | tee "$OUT/summary.md"
