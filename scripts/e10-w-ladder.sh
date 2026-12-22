#!/usr/bin/env bash
# E10 stage 3 for W (E10-ADDENDUM section 2, E10 D2/D3.5): the v1 size ladder. For each of E7e's subsets (every
# judged passage kept; 0.3M, 1M, 3M): a graph-bisected BM25 index, E5d's 64-range router applied to it, the 1-bit
# sketches (FINAL control), then per set: BM25 exhaustive (B), W full and routed 4/64 (top 160 + MiniLM),
# FINAL full and routed (top 200 + sketch, fused). The 8.8M point comes from runs/phase10-e10/w and runs/final-engine.
#   bash scripts/e10-w-ladder.sh OUT E7A E7E ROUTER_DIR JUDGE_CACHE
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
THREADS="${THREADS:-$(nproc)}"; SIZES="${SIZES:-300000 1000000 3000000}"
OUT=$1; E7A=$2; E7E=$3; ROUTER=$4; JUDGE=$5; R=64
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }
python -I -c "import sys; sys.path.insert(0, 'python'); import e7_rerank; e7_rerank.codes('$E7A', 'bin')"
for n in $SIZES; do
  D="$OUT/n$n"; mkdir -p "$D"
  [ -f "$D/done" ] && continue
  C="$DATA/e10w-n$n.jsonl.zst"; I0="$DATA/idx/e10w-n$n-raw"; I="$DATA/idx/e10w-n$n"
  [ -f "$C" ] || python -I - "$E7E/n$n/ids.npy" "$QDIR/passages.jsonl.zst" "$C" <<'PY'
import subprocess, sys, numpy as np
keep = np.zeros(8841823, dtype=bool); keep[np.load(sys.argv[1])] = True
src = subprocess.Popen(["zstd", "-dc", sys.argv[2]], stdout=subprocess.PIPE)
with open(sys.argv[3], "wb") as f:
    dst = subprocess.Popen(["zstd", "-q", "-3", "-c"], stdin=subprocess.PIPE, stdout=f)
    for i, line in enumerate(src.stdout):
        if keep[i]:
            dst.stdin.write(line)
    dst.stdin.close(); dst.wait()
PY
  [ -f "$I/meta.json" ] || {
    "$SE" index --corpus "$C" --out "$I0" --threads "$THREADS" --field text:1:0.4 > /dev/null
    "$SE" rewrite --index "$I0" --out "$I" --order bp --threads "$THREADS" > "$D/index.json"
    rm -rf "$I0"; }
  "$SE" sketch --index "$I" --codes "$E7A/bge-bin.npy" > "$D/sketch.json"
  cp "$ROUTER/router.lgb" "$D/"
  for s in dl19 dl20 dev; do
    cp "$QDIR/$s.tsv" "$D/$s.tsv"
    "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" --k 1000 --run "$D/$s.B.trec" > /dev/null
    awk '$4 <= 10' "$D/$s.B.trec" > "$D/$s.exh10.trec"
    "$SE" route-features --index "$I" --queries "$QDIR/$s.tsv" --ranges $R --out "$D/$s.feat.jsonl" --run "$D/$s.exh10.trec" --threads "$THREADS"
  done
  python -I python/router.py predict "$D" --ranges $R
  rm -f "$D"/*.feat.jsonl "$D"/*.exh10.trec "$D"/*.bound.route "$D"/*.mass.route
  for s in dl19 dl20 dev; do
    route=(--ranges $R --budget 4 --route "$D/$s.ltr.route")
    "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" --k 160 --run "$D/$s.Wfull-pre.trec" > /dev/null
    "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" --k 160 "${route[@]}" --run "$D/$s.Wrouted-pre.trec" > /dev/null
    sk=(--sketch --qvec "$E7A/bge-q-$s.npy" --rerank 200 --fuse 0.25 --k 100)
    "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" "${sk[@]}" --run "$D/$s.Ffull.trec" > /dev/null
    "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" "${sk[@]}" "${route[@]}" --run "$D/$s.Frouted.trec" > /dev/null
  done
  python -I python/e10_models.py judge --queries "$QDIR"/dl19.tsv "$QDIR"/dl20.tsv "$QDIR"/dev.tsv --out "$JUDGE" "$D"/*-pre.trec
  for s in dl19 dl20 dev; do
    for m in Wfull Wrouted; do
      python -I python/e10_models.py rank "$JUDGE" "$D/$s.$m-pre.trec" "$D/$s.$m.trec"
    done
    for m in B Wfull Wrouted Ffull Frouted; do score "$s" "$D/$s.$m.trec" > "$D/$s.$m.quality.json"; done
  done
  rm -rf "$I" "$C" "$D"/*.trec
  touch "$D/done"; echo "$(date -u +%T) n=$n done" | tee -a "$OUT/stages.log"
done
python -I python/e10_w_ladder_report.py "$OUT" | tee "$OUT/summary.md"
