#!/usr/bin/env bash
# E23 control E21-lambda (E23.md): E21-Q's penalties x0.5 and x0.75 on the v1 trial; judged (new pairs only) and
# compared with Q and with Q+3.
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
M=$HOME/se-data/msmarco; W=$HOME/se-runs/e23b-v1; J=$W/trial; J2=$W/trial-l; rm -rf $J2; mkdir -p $J2; rm -f $J/pairs-new.tsv
log() { echo "$(date -u +%T) $*" | tee -a $W/control-lambda.log; }
for set in dev1k dl19 dl20; do
  Q=$W/sets/$set
  for s in $(seq 0 13); do
    P=$W/p$s; V=$Q/w/$s; X=$Q/x/$s
    cp $V/budgets-E21-Q.tsv $V/budgets-E21-Q.before
    E21_SCALES=0.5,0.75 $PY python/e19b.py policies $V > $V/policies-lambda.json
    cmp -s $V/budgets-E21-Q.tsv $V/budgets-E21-Q.before || { echo "E21-Q budgets changed on $set/$s"; exit 1; }
    for l in 0.5 0.75; do
      $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 --budget 4 --budgets $V/budgets-E21-Qs$l.tsv \
        --m 16 --k 160 --reps 1 --only b0 --out $X/b0-l$l.jsonl > /dev/null
    done
  done
  for l in 0.5 0.75; do
    $PY python/e23_trial.py gather_one $J $set l$l $(ls -d $Q/x/* | sort -t/ -k9 -n) | tee -a $W/control-lambda.log
  done
  log "$set: mean budgets $(cat $Q/w/*/budgets-E21-Q.tsv | awk '{s+=$2} END {printf "%.2f", s/NR}') (Q) $(cat $Q/w/*/budgets-E21-Qs0.5.tsv | awk '{s+=$2} END {printf "%.2f", s/NR}') (x0.5) $(cat $Q/w/*/budgets-E21-Qs0.75.tsv | awk '{s+=$2} END {printf "%.2f", s/NR}') (x0.75) $(cat $Q/w/*/budgets-q3.tsv | awk '{s+=$2} END {printf "%.2f", s/NR}') (Q+3)"
done
cp $J/pairs-new.tsv $J2/pairs.tsv; cp $J/df.json $J/dev1k.tsv $J/dl19.tsv $J/dl20.tsv $J2/
$PY python/e23_trial.py texts $J2 $M/passages.jsonl.zst | tee -a $W/control-lambda.log
( cd python && JUDGE_THREADS=8 $PY e19v2.py judge $J2 $J2/texts.jsonl 0 1 2>&1 | grep -v -i warn | tail -1 ) | tee -a $W/control-lambda.log
cp $J2/judge-0.tsv $J/judge-3.tsv
for set in dev1k dl19 dl20; do
  q=$M/dev.qrels; [ $set != dev1k ] && q=$M/$set.qrels
  for l in 0.5 0.75; do
    $PY python/e23_trial.py compare_pools $J $set base l$l $q | tee -a $W/control-lambda.log
    $PY python/e23_trial.py compare_pools $J $set q3 l$l $q | tee -a $W/control-lambda.log
  done
done
log done
