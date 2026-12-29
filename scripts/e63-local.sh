#!/bin/bash
# 28C E63 (REGISTRY-28C.md) laptop replays: exact v1 e40v1 lists for one arm, compacted per shard, raw records deleted.
#   scripts/e63-local.sh SET ARM WORK       routes in WORK/routes/SET-ARM/route-S.route; budgets = budgets-E21-Q.tsv (Q)
#   BUDGET_DIR=D scripts/e63-local.sh ...   per-query budgets from D/budgets-S.tsv instead (28D E67 T replays)
set -euo pipefail
SET=$1; ARM=$2; WORK=$3
case $SET in t2ktrain|t2kval) ;; *) echo "bad set $SET"; exit 2 ;; esac
SE=${SE:-$HOME/se-target/release/se}
R=$HOME/se-runs; T=$WORK/tmp/$SET-$ARM; mkdir -p "$T"
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
for s in $(seq 0 13); do
  I=$R/e23b-v1/p$s/idx; V=$R/e27/$SET/w/$s
  n=$(python3 -c "import json;print(json.load(open('$I/meta.json'))['docs'])")
  cut=$(( (4096*n + 104938070) / 104938071 ))
  if [ -n "${BUDGET_DIR:-}" ]; then BF=$BUDGET_DIR/budgets-$s.tsv; else BF=$V/budgets-E21-Q.tsv; fi
  "$SE" e40v1 --index "$I" --queries "$R/e27/$SET.tsv" --route "$WORK/routes/$SET-$ARM/route-$s.route" \
    --budgets "$BF" --floor --cutoff "$cut" --out "$T/$SET-$s.jsonl.gz" > "$T/$SET-$s.json"
  python3 -B python/e63_routes.py compact --work "$WORK" --set "$SET" --arm "$ARM" --shard "$s" --replay "$T/$SET-$s.jsonl.gz"
  rm -f "$T/$SET-$s.jsonl.gz"
done
