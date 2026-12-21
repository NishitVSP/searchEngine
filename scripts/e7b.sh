#!/usr/bin/env bash
# E7b (REPRESENTATIONS.md): learned routing combined with re-ranking by page vectors. BM25 over a share of
# the 64 topical ranges returns K candidates; their int8 page codes re-order them. Quality vs the same
# pipeline over the whole index; time vs an exhaustive 95%-pruned BM25 search at k=10 (probe_frac's unit).
#   bash scripts/e7b.sh OUT_DIR E7A_DIR      env: DATA, THREADS, ROUTER (E5d's p1.0 dir with router.lgb)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}" QDIR="$DATA/msmarco"
THREADS="${THREADS:-$(nproc)}"
ROUTER="${ROUTER:-$HOME/se-runs/e5d/p1.0}"
OUT=$1; E7A=$2; R=64
DEPTHS="${DEPTHS:-100 1000}"; SHARES="${SHARES:-1 2 3 4 5 8 16}"; KIND="${KIND:-int8}"
UNIT="${UNIT:-16}"   # SHARES are in 1/UNIT of the index; x = UNIT is the whole index
mkdir -p "$OUT/q" "$OUT/runs"; echo "$UNIT" > "$OUT/unit"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
I="$DATA/idx/p2-mm-bp"; P95="$DATA/idx/p2-mm-bp-p0.95"
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$DATA/msmarco/$1.qrels" --rel $rel; }
for s in dev dl19 dl20; do cp "$DATA/msmarco/$s.tsv" "$OUT/q/$s.tsv"; done

# routes for the test queries from E5d's trained router (features need an exhaustive top 10 for labels)
cp "$ROUTER/router.lgb" "$OUT/"
for s in dev dl19 dl20; do
  [ -f "$OUT/$s.ltr.route" ] && continue
  "$SE" search --index "$I" --queries "$OUT/q/$s.tsv" --threads "$THREADS" --k 10 --run "$OUT/$s.exh10.trec" > /dev/null
  "$SE" route-features --index "$I" --queries "$OUT/q/$s.tsv" --ranges $R --out "$OUT/$s.feat.jsonl" \
      --run "$OUT/$s.exh10.trec" --threads "$THREADS"
done
[ -f "$OUT/dev.ltr.route" ] || python -I python/router.py predict "$OUT" --ranges $R
rm -f "$OUT"/*.feat.jsonl "$OUT"/*.exh10.trec

# time reference, measured in this session: exhaustive 95%-pruned search at k=10, one warm-up first
"$SE" search --index "$P95" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 > /dev/null
"$SE" search --index "$P95" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 > "$OUT/ref-p95-k10-dev.json"

for k in $DEPTHS; do
  for x in $SHARES; do
    for s in dev dl19 dl20; do
      t="x$x-k$k-$s"
      [ -f "$OUT/runs/$t.rr.quality.json" ] && continue
      if [ "$x" = "$UNIT" ]; then
        "$SE" search --index "$I" --queries "$OUT/q/$s.tsv" --threads "$THREADS" --k "$k" --latency-k "$k" --run "$OUT/runs/$t.trec" > "$OUT/$t.json"
      else
        "$SE" search --index "$I" --queries "$OUT/q/$s.tsv" --threads "$THREADS" --k "$k" --latency-k "$k" --ranges $R \
          --budget $(( R * x / UNIT )) --route "$OUT/$s.ltr.route" --run "$OUT/runs/$t.trec" > "$OUT/$t.json"
      fi
      score "$s" "$OUT/runs/$t.trec" > "$OUT/runs/$t.quality.json"
      python -I python/e7_rerank.py apply "$E7A" "$s" "$OUT/runs/$t.trec" "$OUT/runs/$t.rr.trec" "$KIND" "$k"
      score "$s" "$OUT/runs/$t.rr.trec" > "$OUT/runs/$t.rr.quality.json"
      rm -f "$OUT/runs/$t.trec" "$OUT/runs/$t.rr.trec"
    done
  done
  echo "$(date -u +%T) k=$k done" | tee -a "$OUT/stages.log"
done
python -I python/e7b_report.py "$OUT" | tee "$OUT/summary.md"
