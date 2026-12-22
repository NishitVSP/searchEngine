#!/usr/bin/env bash
# E7b timing, repeated: single-threaded time per dev query for the reference (exhaustive 95%-pruned BM25,
# k=10) and the routed settings, interleaved REPS times so that drift between the laptop's fast and slow
# cores (which WSL hides) hits every setting alike. The report uses the median of each.
#   bash scripts/e7b-time.sh OUT_DIR ROUTES_DIR      (ROUTES_DIR: an E7b output with dev.ltr.route)
# A config sN-xX re-ranks the top N with the page sketches (needs sketch.bin and env QVEC: dev query vectors);
# a leading f (fk10-x5, fs200-x1) adds --floor, the safe starting threshold (needs kth tables, se kth).
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
OUT=$1; ROUTES=$2; R=64; REPS="${REPS:-5}"; UNIT="${UNIT:-16}"   # x in 1/UNIT of the index
mkdir -p "$OUT"; echo "$UNIT" > "$OUT/unit"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
I="$DATA/idx/p2-mm-bp"; P95="$DATA/idx/p2-mm-bp-p0.95"; Q="$DATA/msmarco/dev.tsv"
CONFIGS="${CONFIGS:-ref k10-x5 k100-x1 k100-x2 k100-x3 k100-x5 k100-x8 k100-x16 k1000-x1 k1000-x2 k1000-x8 k1000-x16}"
"$SE" search --index "$P95" --queries "$Q" --threads 1 --k 10 > /dev/null   # warm-up
"$SE" search --index "$I" --queries "$Q" --threads 1 --k 10 > /dev/null
for rep in $(seq "$REPS"); do
  for c in $CONFIGS; do
    if [ "$c" = ref ]; then
      "$SE" search --index "$P95" --queries "$Q" --threads 1 --k 10 > "$OUT/$c-r$rep.json"
      continue
    fi
    cc=$c; floor=(); if [ "${cc:0:1}" = f ]; then cc=${cc#f}; floor=(--floor); fi   # fCONFIG: with the safe threshold
    k=${cc%%-*}; x=${cc##*-x}
    if [ "${k:0:1}" = s ]; then  # sN-xX: the top N re-ranked by the 1-bit sketch, a results page of 100
      flags=(--k 100 --latency-k 100 --sketch --qvec "$QVEC" --rerank "${k#s}")
    else
      k=${k#k}; flags=(--k "$k" --latency-k "$k")
    fi
    if [ "$x" = "$UNIT" ]; then
      "$SE" search --index "$I" --queries "$Q" --threads 1 "${flags[@]}" "${floor[@]}" > "$OUT/$c-r$rep.json"
    else
      "$SE" search --index "$I" --queries "$Q" --threads 1 "${flags[@]}" "${floor[@]}" --ranges $R \
        --budget $(( R * x / UNIT )) --route "$ROUTES/dev.ltr.route" > "$OUT/$c-r$rep.json"
    fi
  done
  echo "$(date -u +%T) rep $rep done" | tee -a "$OUT/stages.log"
done
python3 - "$OUT" $CONFIGS <<'PY' | tee "$OUT/summary.md"
import json, statistics, sys
from pathlib import Path
d = Path(sys.argv[1]); cfgs = sys.argv[2:]
med = {c: statistics.median(json.loads(f.read_text())["mean_ms"] for f in d.glob(f"{c}-r*.json")) for c in cfgs}
spread = {c: (lambda v: (max(v) - min(v)) / statistics.median(v))([json.loads(f.read_text())["mean_ms"] for f in d.glob(f"{c}-r*.json")]) for c in cfgs}
print(f"Reference (exhaustive 95%-pruned, k=10): {med['ref']:.3f} ms median\n")
print("| Setting | Median ms | x reference | Spread (max-min)/median |\n|---|---:|---:|---:|")
for c in cfgs:
    print(f"| {c} | {med[c]:.3f} | {med[c] / med['ref']:.3f} | {spread[c]:.0%} |")
(d / "summary.json").write_text(json.dumps({c: {"median_ms": med[c], "x_ref": med[c] / med["ref"], "spread": spread[c]} for c in cfgs}, indent=1))
PY
