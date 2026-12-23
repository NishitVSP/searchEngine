#!/usr/bin/env bash
# E23b v1 judged trial (E23.md): on the pilot's 14 v1 shards, dev1k, DL19 and DL20 (judged queries): Q's pools against
# Q + threshold-guided expansion at cap 16, global top 160 each, judged by MiniLM on E13g's inputs (CPU).
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
M=$HOME/se-data/msmarco; W=$HOME/se-runs/e23b-v1; J=$W/trial; mkdir -p $J; rm -f $J/pairs.tsv $J/df.json $J/trial.json
log() { echo "$(date -u +%T) $*" | tee -a $W/trial.log; }
CAP=16
head -1000 $M/dev.tsv > $J/dev1k.tsv
for s in dl19 dl20; do
  $PY -c "import sys; j={l.split()[0] for l in open('$M/$s.qrels')}; [sys.stdout.write(l) for l in open('$M/$s.tsv') if l.split('\t',1)[0] in j]" > $J/$s.tsv
done
for set in dev1k dl19 dl20; do
  Q=$W/sets/$set; mkdir -p $Q
  for s in $(seq 0 13); do
    P=$W/p$s; V=$Q/w/$s; mkdir -p $V; cp $J/$set.tsv $V/q.tsv; cp $P/idx/meta.json $V/
    $SE route-features --index $P/idx --queries $V/q.tsv --ranges 64 --out $V/q.feat.jsonl --threads 8 > /dev/null
    $SE e10-analyze --index $P/idx --queries $V/q.tsv --out $V/q.qt.jsonl
    cp runs/phase10-e10/router/router.lgb $V/
    $PY python/e19b.py policies $V > $V/policies-stdout.json
    for fl in floor nofloor; do
      F=""; [ $fl = floor ] && F="--floor"
      D=$Q/r1/m4-$fl/$s; mkdir -p $D; cp $P/idx/meta.json $D/
      $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 --budget 4 --budgets $V/budgets-E21-Q.tsv \
        --m 4 --k 160 --reps 1 $F --only shallow --out $D/e17.jsonl > /dev/null
      gzip -f $D/e17.jsonl
    done
    T=$Q/trace/part/$s; mkdir -p $T
    $SE e23-trace --index $P/idx --queries $V/q.tsv --route $V/q.route --budgets $V/budgets-E21-Q.tsv --out $T/trace.jsonl > /dev/null
    gzip -f $T/trace.jsonl; ls -l $P/idx > $T/files.txt
  done
  $PY python/e23_plan.py offline $Q/trace $Q/r1 $Q/offline.json > /dev/null
  for s in $(seq 0 13); do
    P=$W/p$s; V=$Q/w/$s; X=$Q/x/$s; mkdir -p $X; cp $P/idx/meta.json $V/q.qt.jsonl $X/
    $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 --budget 4 --budgets $V/budgets-E21-Q.tsv \
      --m 16 --k 160 --reps 1 --only b0 --out $X/b0-base.jsonl > /dev/null
    $PY python/e23_plan.py routes $Q/offline.plans.jsonl.gz $V $s $CAP >> $Q/routes.log
    $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q-x$CAP.route --ranges 64 --budget 4 --budgets $V/budgets-x$CAP.tsv \
      --m 16 --k 160 --reps 1 --only b0 --out $X/b0-x$CAP.jsonl > /dev/null
  done
  $PY python/e23_trial.py gather $J $set $CAP $(ls -d $Q/x/* | sort -t/ -k9 -n) | tee -a $W/trial.log
  log "$set: pools built"
done
$PY python/e23_trial.py texts $J $M/passages.jsonl.zst | tee -a $W/trial.log
( cd python && JUDGE_THREADS=8 $PY e19v2.py judge $J $J/texts.jsonl 0 1 2>&1 | grep -v -i warn | tail -1 ) | tee -a $W/trial.log
$PY python/e23_trial.py report $J dev1k $CAP $M/dev.qrels | tee -a $W/trial.log
$PY python/e23_trial.py report $J dl19 $CAP $M/dl19.qrels | tee -a $W/trial.log
$PY python/e23_trial.py report $J dl20 $CAP $M/dl20.qrels | tee -a $W/trial.log
log done
