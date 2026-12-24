#!/usr/bin/env bash
# E27 Gate A (24F §3A, 25A §2): on the 1,600 train2k training queries (E15 seed-1515 permutation positions 400-1999),
# per v1 shard (14 shards = 14 logical hosts, emulated aggregation): the frozen Q+1 domain (E21-Q + 1 range, the 24E
# budgets), shallow E17 at m=4, C2 (lookahead-heads), K=160, --floor (the accepted round-one packet: each shard's
# fully scored retained rows, at most 160); and exact B0 top 320 on the same domain (X). Then python/e27_gate_a.py.
#   e27-gate-a.sh            (SET=t2kval e27-gate-a.sh: the same capture for the 400 validation queries, no gate)
set -euo pipefail
cd "$(dirname "$0")/.."
. $HOME/.cargo/env; export CARGO_TARGET_DIR=$HOME/se-target
SE=$CARGO_TARGET_DIR/release/se; PY="$HOME/venvs/se/bin/python -B"; M=$HOME/se-data/msmarco
ROOT=$HOME/se-runs/e27; SET=${SET:-t2ktrain}; mkdir -p $ROOT
$PY - $HOME/se-runs/e15/table.json $M/train2k.tsv $M/train2k.qrels $ROOT <<'P'
import json, sys
import numpy as np
qs = json.load(open(sys.argv[1]))["train2k"]["queries"]
perm = list(np.random.default_rng(1515).permutation(qs))
val, train = set(perm[:400]), set(perm[400:]); assert len(val) == 400 and len(train) == 1600 and not val & train
open(sys.argv[4] + "/t2ktrain.tsv", "w").writelines(l for l in open(sys.argv[2]) if l.split("\t", 1)[0] in train)
open(sys.argv[4] + "/t2ktrain.qrels", "w").writelines(l for l in open(sys.argv[3]) if l.split()[0] in train)
open(sys.argv[4] + "/t2kval.tsv", "w").writelines(l for l in open(sys.argv[2]) if l.split("\t", 1)[0] in val)
print(json.dumps({"train": sum(1 for _ in open(sys.argv[4] + "/t2ktrain.tsv")), "val": len(val)}))
P
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
for s in $(seq 0 13); do
  P=$HOME/se-runs/e23b-v1/p$s; V=$ROOT/$SET/w/$s; X=$ROOT/$SET/x/$s; mkdir -p $V $X
  cp $ROOT/$SET.tsv $V/q.tsv; cp $P/idx/meta.json $V/; cp $P/idx/meta.json $X/
  if [ ! -s $V/budgets-q1.tsv ]; then
    $SE route-features --index $P/idx --queries $V/q.tsv --ranges 64 --out $V/q.feat.jsonl --threads 8 > /dev/null
    $SE e10-analyze --index $P/idx --queries $V/q.tsv --out $V/q.qt.jsonl
    cp runs/phase10-e10/router/router.lgb $V/
    $PY python/e19b.py policies $V > $V/policies-stdout.json
    $PY python/e23_plan.py plus $V 1 q1
  fi
  cp $V/q.qt.jsonl $X/
  nq=$(wc -l < $V/q.tsv)
  B="--budget 4 --budgets $V/budgets-q1.tsv"
  if [ ! -s $X/shallow.jsonl ] || [ "$(wc -l < $X/shallow.jsonl)" -ne "$nq" ]; then
    $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 $B --m 4 --k 160 --floor --reps 1 \
      --only shallow --out $X/shallow.jsonl.tmp > $X/shallow-summary.json && mv $X/shallow.jsonl.tmp $X/shallow.jsonl
  fi
  if [ ! -s $X/b0-320.jsonl ] || [ "$(wc -l < $X/b0-320.jsonl)" -ne "$nq" ]; then
    $SE e17-shard --index $P/idx --queries $V/q.tsv --route $V/q.route --ranges 64 $B --m 16 --k 320 --reps 1 \
      --only b0 --out $X/b0-320.jsonl.tmp > $X/b0-summary.json && mv $X/b0-320.jsonl.tmp $X/b0-320.jsonl
  fi
  echo "shard $s done $(date -u +%T)"
done
[ $SET = t2ktrain ] && $PY python/e27_gate_a.py $ROOT/$SET $ROOT/t2ktrain.qrels runs/phase25a/e27/gate-a.json
true
