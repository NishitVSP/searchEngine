#!/usr/bin/env bash
# E8c (CONCEPTS.md): (a) fusion: the re-rank keeps the first stage's score (sketch + lambda x first stage),
# lambda tuned on the 2,000 training queries, for words alone and for words + 8 balanced concepts;
# (b) scale: both at 0.3M, 1M, 3M (E7e's subsets: every judged passage kept) and 8.8M passages.
#   bash scripts/e8c.sh OUT E7A E8B E7E
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco"
THREADS="${THREADS:-$(nproc)}"; LAMS="${LAMS:-0 0.25 0.5 1 2}"; SIZES="${SIZES:-300000 1000000 3000000}"
OUT=$1; E7A=$2; E8B=$3; E7E=$4
V=bal-k8-c0.05
mkdir -p "$OUT/runs"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; case "$1" in dev|train2k) rel=1;; esac; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }
qfile() { if [ "$1" = words ]; then echo "$QDIR/$2.tsv"; else echo "$E8B/q/$V-$2.tsv"; fi; }
first() {  # index, tag, sets...
  local I=$1 tag=$2; shift 2
  for s in "$@"; do for m in words concepts; do
    local w=1; [ "$m" = words ] && w=0
    "$SE" search --index "$I" --queries "$(qfile $m $s)" --threads "$THREADS" --k 200 --sep-weight "concepts=$w" --run "$OUT/runs/$tag-$m-$s.trec" > /dev/null
    score "$s" "$OUT/runs/$tag-$m-$s.trec" > "$OUT/runs/$tag-$m-$s.quality.json"
  done; done
}
fuse() {  # tag, set, method, lambda
  python -I python/e7_rerank.py fuse "$E7A" "$2" "$OUT/runs/$1-$3-$2.trec" "$OUT/runs/$1-$3-f$4-$2.trec" bin 200 "$4"
  score "$2" "$OUT/runs/$1-$3-f$4-$2.trec" > "$OUT/runs/$1-$3-f$4-$2.quality.json"
  rm -f "$OUT/runs/$1-$3-f$4-$2.trec"
}

# (a) full corpus: tune lambda on the training queries, then test once
I="$DATA/idx/e8-bal-w0.1"
first "$I" n8841823 train2k dl19 dl20 dev
for m in words concepts; do
  for l in $LAMS; do fuse n8841823 train2k $m $l; done
  lam=$(python3 -c "
import json
print(max((json.load(open('$OUT/runs/n8841823-$m-f' + l + '-train2k.quality.json'))['MRR@10'], l) for l in '$LAMS'.split())[1])")
  echo "$m lambda=$lam" | tee -a "$OUT/stages.log"
  for s in dl19 dl20 dev; do fuse n8841823 $s $m $lam; done
  "$SE" search --index "$I" --queries "$(qfile $m dev)" --threads 1 --k 200 --latency-k 200 --sep-weight "concepts=$([ $m = words ] && echo 0 || echo 1)" > "$OUT/time-$m-k200.json"
done
LW=$(grep "^words lambda" "$OUT/stages.log" | tail -1 | cut -d= -f2); LC=$(grep "^concepts lambda" "$OUT/stages.log" | tail -1 | cut -d= -f2)
rm -f "$OUT"/runs/n8841823-*.trec

# (b) smaller corpora, same lambdas
for n in $SIZES; do
  C="$DATA/e8c-n$n.jsonl.zst"; I="$DATA/idx/e8c-n$n"
  [ -f "$C" ] || python -I - "$E7E/n$n/ids.npy" "$DATA/e8-bal.jsonl.zst" "$C" <<'PY'
import subprocess, sys, numpy as np
keep = set(np.load(sys.argv[1]).tolist())
src = subprocess.Popen(["zstd", "-dc", sys.argv[2]], stdout=subprocess.PIPE)
with open(sys.argv[3], "wb") as f:
    dst = subprocess.Popen(["zstd", "-q", "-3", "-c"], stdin=subprocess.PIPE, stdout=f)
    for line in src.stdout:
        if int(line[7:line.index(b",")]) in keep:
            dst.stdin.write(line)
    dst.stdin.close(); dst.wait()
PY
  [ -f "$I/meta.json" ] || "$SE" index --corpus "$C" --out "$I" --threads "$THREADS" --field text:1:0.4 --field "concepts:0.1:0:sep" > "$OUT/index-n$n.json"
  first "$I" "n$n" dl19 dl20 dev
  for s in dl19 dl20 dev; do fuse "n$n" $s words $LW; fuse "n$n" $s concepts $LC; done
  rm -rf "$I" "$C" "$OUT"/runs/n$n-*.trec
  echo "$(date -u +%T) n=$n done" | tee -a "$OUT/stages.log"
done
python -I python/e8c_report.py "$OUT" | tee "$OUT/summary.md"
