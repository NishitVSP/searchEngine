#!/usr/bin/env bash
# E26 (E26.md): per-shard frozen domains and exact local top-K B0 for routing arms on the 14 v1 shards of the E23b
# pilot layout (~/se-runs/e23b-v1/p*/idx), or on one index (SINGLE=path: the original single-index layout, shard 0).
#   e26-v1-shards.sh ROOT SET K ARM...   (SET.tsv in ROOT; arms: Q Q1 Q2 Q3 H; VERIFY_K160=1 adds K160 for Q and Q3)
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
ROOT=$1; SET=$2; K=$3; shift 3
SH=$(seq 0 13); [ -n "${SINGLE:-}" ] && SH=0
for s in $SH; do
  P=$HOME/se-runs/e23b-v1/p$s; [ -n "${SINGLE:-}" ] && P=$SINGLE; V=$ROOT/$SET/w/$s; X=$ROOT/$SET/x/$s; mkdir -p $V $X
  cp $ROOT/$SET.tsv $V/q.tsv; cp $P/idx/meta.json $V/; cp $P/idx/meta.json $X/
  if [ ! -s $V/budgets-q3.tsv ]; then
    $SE route-features --index $P/idx --queries $V/q.tsv --ranges 64 --out $V/q.feat.jsonl --threads 8 > /dev/null
    $SE e10-analyze --index $P/idx --queries $V/q.tsv --out $V/q.qt.jsonl
    cp runs/phase10-e10/router/router.lgb $V/
    $PY python/e19b.py policies $V > $V/policies-stdout.json
    for n in 1 2 3; do $PY python/e23_plan.py plus $V $n q$n; done
  fi
  cp $V/q.qt.jsonl $X/
  for arm in "$@"; do
    case $arm in
      Q) B="--budget 4 --budgets $V/budgets-E21-Q.tsv" ;;
      Q1|Q2|Q3) B="--budget 4 --budgets $V/budgets-q${arm#Q}.tsv" ;;
      H) B="--budget 0" ;;
    esac
    nq=$(wc -l < $V/q.tsv)
    if [ ! -s $X/b0-$arm.jsonl ] || [ "$(wc -l < $X/b0-$arm.jsonl)" -ne "$nq" ]; then   # resume: complete files are kept
      $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 $B --m 16 --k $K --reps 1 --only b0 \
        --out $X/b0-$arm.jsonl.tmp > /dev/null && mv $X/b0-$arm.jsonl.tmp $X/b0-$arm.jsonl
    fi
    if [ "${VERIFY_K160:-}" = 1 ] && { [ $arm = Q ] || [ $arm = Q3 ]; }; then
      if [ ! -s $X/b0-$arm-k160.jsonl ] || [ "$(wc -l < $X/b0-$arm-k160.jsonl)" -ne "$nq" ]; then
        $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 $B --m 16 --k 160 --reps 1 --only b0 \
          --out $X/b0-$arm-k160.jsonl.tmp > /dev/null && mv $X/b0-$arm-k160.jsonl.tmp $X/b0-$arm-k160.jsonl
      fi
    fi
  done
done
