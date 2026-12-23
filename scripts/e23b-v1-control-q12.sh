#!/usr/bin/env bash
# E23b controls Q+1, Q+2 (E23.md): E21-Q's budget + 3 for every (shard, query), route order; judged by the same MiniLM (new
# pairs only); compared with Q and with C-prefix.
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
M=$HOME/se-data/msmarco; W=$HOME/se-runs/e23b-v1; J=$W/trial; J2=$W/trial-q12; rm -rf $J2; mkdir -p $J2; rm -f $J/pairs-new.tsv
log() { echo "$(date -u +%T) $*" | tee -a $W/control-q12.log; }
CAP=16
for set in dev1k dl19 dl20; do
  Q=$W/sets/$set
  for s in $(seq 0 13); do
    P=$W/p$s; V=$Q/w/$s; X=$Q/x/$s
    for n in 1 2; do
      $PY python/e23_plan.py plus $V $n q$n
      $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 --budget 4 --budgets $V/budgets-q$n.tsv \
        --m 16 --k 160 --reps 1 --only b0 --out $X/b0-q$n.jsonl > /dev/null
    done
  done
  for n in 1 2; do $PY python/e23_trial.py gather_one $J $set q$n $(ls -d $Q/x/* | sort -t/ -k9 -n) | tee -a $W/control-q12.log; done
done
cp $J/pairs-new.tsv $J2/pairs.tsv; cp $J/df.json $J/dev1k.tsv $J/dl19.tsv $J/dl20.tsv $J2/
$PY python/e23_trial.py texts $J2 $M/passages.jsonl.zst | tee -a $W/control-q12.log
( cd python && JUDGE_THREADS=8 $PY e19v2.py judge $J2 $J2/texts.jsonl 0 1 2>&1 | grep -v -i warn | tail -1 ) | tee -a $W/control-q12.log
cp $J2/judge-0.tsv $J/judge-4.tsv
for set in dev1k dl19 dl20; do
  q=$M/dev.qrels; [ $set != dev1k ] && q=$M/$set.qrels
  for n in 1 2; do $PY python/e23_trial.py compare_pools $J $set base q$n $q | tee -a $W/control-q12.log; done
done
log done
