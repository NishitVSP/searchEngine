#!/usr/bin/env bash
# E23b v1 pilot (E23.md): 14 shards of MS MARCO v1 by passage id mod 14, screening 400 train2k queries.
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
M=$HOME/se-data/msmarco; W=$HOME/se-runs/e23b-v1; mkdir -p $W
log() { echo "$(date -u +%T) $*" | tee -a $W/stages.log; }
$PY - $HOME/se-runs/e15/table.json $M/train2k.tsv $M/train2k.qrels $W <<'PY'
import json, sys
import numpy as np
qs = json.load(open(sys.argv[1]))["train2k"]["queries"]
perm = list(np.random.default_rng(1515).permutation(qs))
screen = set(perm[400:800])
assert len(screen) == 400
with open(sys.argv[4] + "/q.tsv", "w") as f:
    for l in open(sys.argv[2]):
        if l.split("\t", 1)[0] in screen:
            f.write(l)
with open(sys.argv[4] + "/q.qrels", "w") as f:
    for l in open(sys.argv[3]):
        if l.split()[0] in screen:
            f.write(l)
PY
log "queries: $(wc -l < $W/q.tsv), qrels: $(wc -l < $W/q.qrels)"
for s in $(seq 0 13); do
  P=$W/p$s; mkdir -p $P/w
  if [ ! -f $P/idx/meta.json ]; then
    zstd -dc $M/passages.jsonl.zst | $PY -c "
import sys, json
s = $s
for l in sys.stdin:
    i = l.find('\"id\": ') + 6
    j = l.find(',', i)
    if int(l[i:j]) % 14 == s:
        sys.stdout.write(l)" > $P/corpus.jsonl
    $SE index --corpus $P/corpus.jsonl --out $P/base --threads 8 --mem-mb 2048 > /dev/null
    $SE rewrite --index $P/base --out $P/idx --order bp --bp-chunk 1000000 --codec hybrid --threads 8 > /dev/null
    rm -rf $P/base $P/corpus.jsonl
    $SE kth --index $P/idx --k 10 > /dev/null; $SE kth --index $P/idx --k 200 > /dev/null
    $SE range-stats --index $P/idx --ranges 64 --min-df 4096 > /dev/null
  fi
  log "shard $s built: $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["docs"])' $P/idx/meta.json) docs"
  cp $W/q.tsv $P/w/q.tsv; cp $P/idx/meta.json $P/w/
  $SE route-features --index $P/idx --queries $P/w/q.tsv --ranges 64 --out $P/w/q.feat.jsonl --threads 8 > /dev/null
  $SE e10-analyze --index $P/idx --queries $P/w/q.tsv --out $P/w/q.qt.jsonl
  cp runs/phase10-e10/router/router.lgb $P/w/
  $PY python/e19b.py policies $P/w > $P/w/policies-stdout.json
  for fl in floor nofloor; do
    F=""; [ $fl = floor ] && F="--floor"
    D=$W/r1/m4-$fl/$s; mkdir -p $D; cp $P/idx/meta.json $D/
    $SE e17-shard --index $P/idx --queries $P/w/q.tsv --route $P/w/q.route --ranges 64 --budget 4 --budgets $P/w/budgets-E21-Q.tsv \
      --m 4 --k 160 --reps 1 $F --only shallow --out $D/e17.jsonl > /dev/null
    gzip -f $D/e17.jsonl
  done
  T=$W/trace/part/$s; mkdir -p $T
  $SE e23-trace --index $P/idx --queries $P/w/q.tsv --route $P/w/q.route --budgets $P/w/budgets-E21-Q.tsv --out $T/trace.jsonl > /dev/null
  gzip -f $T/trace.jsonl; ls -l $P/idx > $T/files.txt
  log "shard $s: round one, trace"
done
$PY python/e23_plan.py offline $W/trace $W/r1 $W/offline.json > /dev/null
log "offline plan: $(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print({c: round(v["admitted_per_shard_query"],2) for c, v in d["caps"].items()})' $W/offline.json)"
for s in $(seq 0 13); do
  P=$W/p$s; X=$W/x/$s; mkdir -p $X; cp $P/idx/meta.json $X/
  $SE e17-shard --index $P/idx --queries $P/w/q.tsv --route $P/w/q.route --ranges 64 --budget 4 --budgets $P/w/budgets-E21-Q.tsv \
    --m 16 --k 160 --reps 1 --only b0 --out $X/b0-base.jsonl > /dev/null
  for cap in 16 48 96; do
    $PY python/e23_plan.py routes $W/offline.plans.jsonl.gz $P/w $s $cap >> $W/routes.log
    $SE e17-shard --index $P/idx --queries $P/w/q.tsv --route $P/w/q-x$cap.route --ranges 64 --budget 4 --budgets $P/w/budgets-x$cap.tsv \
      --m 16 --k 160 --reps 1 --only b0 --out $X/b0-x$cap.jsonl > /dev/null
  done
  log "shard $s replayed"
done
$PY python/e23_plan.py compare $W/compare.json $(ls -d $W/x/* | sort -t/ -k7 -n) > /dev/null
$PY python/e23_plan.py relevance $W/relevance.json $W/q.qrels $(ls -d $W/x/* | sort -t/ -k7 -n) > /dev/null
log "relevance: $(cat $W/relevance.json | tr -d "\n ")"
log "done"
