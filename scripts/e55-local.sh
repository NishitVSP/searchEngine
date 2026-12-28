#!/bin/bash
# 27C E55 / E53 retrieval replays (laptop, WSL): the archived e40v1 path with an explicit route directory and budget file.
#   scripts/e55-local.sh SET ARM ROUTE_DIR BUDGET WORK
#     SET in t2ktrain|t2kval|dev|dl19|dl20; ARM a label; ROUTE_DIR holds route-S.route (or "orig" for the frozen U route);
#     BUDGET Q3|Q (Q3 = budgets-q3.tsv when present, else WORK/budgets/SET/S/budgets-q3.tsv written by e53_stable.py)
# Output per shard: WORK/replay/SET-ARM/SET-S.jsonl.gz (+ .json). Writes nothing outside WORK.
set -euo pipefail
SET=$1; ARM=$2; RD=$3; BUD=$4; WORK=$5
case $SET in t2ktrain|t2kval|dev|dl19|dl20) ;; *) echo "bad set $SET"; exit 2 ;; esac
case $BUD in Q3|Q) ;; *) echo "bad budget $BUD"; exit 2 ;; esac
SE=${SE:-$HOME/se-target/release/se}
R=$HOME/se-runs; O=$WORK/replay/$SET-$ARM; mkdir -p "$O"
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
for s in $(seq 0 13); do
  I=$R/e23b-v1/p$s/idx; V=$R/e27/$SET/w/$s
  n=$(python3 -c "import json;print(json.load(open('$I/meta.json'))['docs'])")
  cut=$(( (4096*n + 104938070) / 104938071 ))
  if [ "$BUD" = Q ]; then B=$V/budgets-E21-Q.tsv; elif [ -f $V/budgets-q3.tsv ]; then B=$V/budgets-q3.tsv; else B=$WORK/budgets/$SET/$s/budgets-q3.tsv; fi
  [ -f "$B" ] || { echo "missing budget file $B"; exit 3; }
  if [ "$RD" = orig ]; then RT=$V/q.route; else RT=$RD/route-$s.route; fi
  "$SE" e40v1 --index "$I" --queries "$R/e27/$SET.tsv" --route "$RT" --budgets "$B" --floor --cutoff "$cut" \
    --out "$O/$SET-$s.jsonl.gz" > "$O/$SET-$s.json"
  echo "$(date -u +%T) $SET $ARM $s $(cat "$O/$SET-$s.json")"
done
