#!/usr/bin/env bash
# E15 data: queries, router features (train2k with exhaustive top-10 labels), query terms, out-of-fold and frozen
# routes, then every set at every budget: top 160 with per-query single-thread times.
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target IR_DATASETS_HOME=$HOME/se-data/ir_datasets
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"
IDX=$HOME/se-data/idx/p2-mm-bp; M=$HOME/se-data/msmarco; W=$HOME/se-runs/e15; mkdir -p $W
cp $M/train2k.tsv $W/train2k.tsv; head -1000 $M/dev.tsv > $W/dev1k.tsv; cp $M/dl19.tsv $M/dl20.tsv $W/
cp runs/phase10-e10/router/router.lgb $W/router.lgb
for s in train2k dev1k dl19 dl20; do
  [ -s $W/$s.feat.jsonl ] && continue
  if [ $s = train2k ]; then
    $SE search --index $IDX --queries $W/$s.tsv --k 10 --latency-k 10 --threads 8 --run $W/$s.exh.trec > /dev/null
    $SE route-features --index $IDX --queries $W/$s.tsv --ranges 64 --out $W/$s.feat.jsonl --run $W/$s.exh.trec --threads 8 > /dev/null
  else
    $SE route-features --index $IDX --queries $W/$s.tsv --ranges 64 --out $W/$s.feat.jsonl --threads 8 > /dev/null
  fi
  $SE e10-analyze --index $IDX --queries $W/$s.tsv --out $W/$s.qt.jsonl
done
$PY python/e15.py oof $W
for s in train2k dev1k dl19 dl20; do
  for b in 2 4 6 8 12; do
    [ -s $W/$s.b$b.trec ] && continue
    $SE search --index $IDX --queries $W/$s.tsv --threads 1 --k 160 --latency-k 160 --floor --ranges 64 --budget $b \
      --route $W/$s.route --run $W/$s.b$b.trec --times $W/$s.b$b.times > $W/$s.b$b.json
  done
  echo "$(date -u +%T) $s searched"
done
# anchor: fixed 4/64 pools against the ones behind E13g's routed passage scores
for s in dl19 dl20; do
  $PY - $W/$s.b4.trec $HOME/se-runs/e12/w192v1/$s-routed-pre.trec <<'P'
import sys
def pools(p):
    d = {}
    for l in open(p):
        q, _, doc, r, *_ = l.split(); d.setdefault(q, []).append((int(r), doc))
    return {q: [x for _, x in sorted(v)][:160] for q, v in d.items()}
a, b = pools(sys.argv[1]), pools(sys.argv[2])
same = sum(a[q] == b.get(q) for q in a); sets = sum(set(a[q]) == set(b.get(q, [])) for q in a)
print(sys.argv[1].split("/")[-1], "queries", len(a), "identical pools", same, "same sets", sets)
P
done
echo finished
