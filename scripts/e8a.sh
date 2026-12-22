#!/usr/bin/env bash
# E8a (CONCEPTS.md): words + concept terms in one index, on all 8.8M MS MARCO passages.
# For each autoencoder (plain, balanced): corpus with a concepts field; for each field weight W an index,
# tuned on 2,000 MS MARCO training queries over A; the best (W, A) is tested once on DL19, DL20 and dev:
# words + concepts, concepts alone, words alone; then the 1-bit re-rank of the top 100. Indexes are deleted
# after use (disk).
#   bash scripts/e8a.sh OUT E7A E8      (E8 holds sae-plain/ and sae-bal/ from concepts.py train + stats)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}" QDIR="$DATA/msmarco"
THREADS="${THREADS:-$(nproc)}"; WS="${WS:-0.1 0.3 1}"; AS="${AS:-1 2 4 8}"
OUT=$1; E7A=$2; E8=$3
mkdir -p "$OUT/q" "$OUT/runs"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; case "$1" in dev|train2k) rel=1;; esac; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }

# tuning queries: 2,000 MS MARCO training queries with judgments, and their bge-small vectors
if [ ! -f "$QDIR/train2k.qrels" ]; then
  python -I - "$QDIR" <<'PY'
import random, sys, ir_datasets
from pathlib import Path
d = Path(sys.argv[1]); ds = ir_datasets.load("msmarco-passage/train/judged")
qrels = {}
for q in ds.qrels_iter():
    qrels.setdefault(q.query_id, []).append(q.doc_id)
qs = [q for q in ds.queries_iter() if q.query_id in qrels]
random.Random(21).shuffle(qs); qs = qs[:2000]
with open(d / "train2k.tsv", "w") as f:
    for q in qs: f.write(f"{q.query_id}\t{q.text}\n")
with open(d / "train2k.qrels", "w") as f:
    for q in qs:
        for doc in qrels[q.query_id]: f.write(f"{q.query_id} 0 {doc} 1\n")
PY
fi
[ -f "$E7A/bge-q-train2k.npy" ] || python -I - "$E7A" "$QDIR/train2k.tsv" <<'PY'
import sys, numpy as np
sys.path.insert(0, "python"); import e7
qs = [l.rstrip("\n").split("\t", 1) for l in open(sys.argv[2], encoding="utf-8")]
np.save(f"{sys.argv[1]}/bge-q-train2k.npy", e7.Bge().encode([t for _, t in qs], query=True))
PY

for sae in plain bal; do
  cap=0; [ "$sae" = plain ] && cap=0.05
  C="$DATA/e8-$sae.jsonl.zst"
  [ -f "$C" ] || python -I python/concepts.py corpus "$E7A" "$E8/sae-$sae" "$QDIR/passages.jsonl.zst" "$C" --q 8 --df-cap $cap
  for s in train2k dl19 dl20 dev; do
    python -I python/concepts.py queries "$E7A" "$E8/sae-$sae" "$s" "$QDIR/$s.tsv" "$OUT/q/$sae-$s.both.tsv" --kq 32 --q 4 --df-cap $cap
    awk -F'\t' '{n = split($2, w, " "); c = ""; for (i = 1; i <= n; i++) if (w[i] ~ /^zc[0-9]+$/) c = c " " w[i]; print $1 "\t" c}' \
      "$OUT/q/$sae-$s.both.tsv" > "$OUT/q/$sae-$s.concepts.tsv"
  done
  for w in $WS; do
    I="$DATA/idx/e8-$sae-w$w"
    [ -f "$I/meta.json" ] || "$SE" index --corpus "$C" --out "$I" --threads "$THREADS" --field text:1:0.4 --field "concepts:$w:0:sep" > "$OUT/index-$sae-w$w.json"
    for a in $AS; do
      t="$sae-w$w-a$a-train2k"
      [ -f "$OUT/runs/$t.quality.json" ] || {
        "$SE" search --index "$I" --queries "$OUT/q/$sae-train2k.both.tsv" --threads "$THREADS" --k 100 --sep-weight "concepts=$a" --run "$OUT/runs/$t.trec" > /dev/null
        score train2k "$OUT/runs/$t.trec" > "$OUT/runs/$t.quality.json"; rm -f "$OUT/runs/$t.trec"; }
    done
    # keep only the best index of this autoencoder so far
    best=$(python3 -c "
import json, glob, re
r = [(json.load(open(f))['MRR@10'], f) for f in glob.glob('$OUT/runs/$sae-w*-a*-train2k.quality.json')]
print(re.search(r'-w([0-9.]+)-a', max(r)[1])[1])")
    for old in "$DATA"/idx/e8-$sae-w*; do [ "$old" = "$DATA/idx/e8-$sae-w$best" ] || rm -rf "$old"; done
  done
  read -r W A < <(python3 -c "
import json, glob, re
r = [(json.load(open(f))['MRR@10'], f) for f in glob.glob('$OUT/runs/$sae-w*-a*-train2k.quality.json')]
m = re.search(r'-w([0-9.]+)-a(\d+)-', max(r)[1]); print(m[1], m[2])")
  echo "$sae best W=$W A=$A" | tee -a "$OUT/stages.log"
  I="$DATA/idx/e8-$sae-w$W"
  for s in dl19 dl20 dev; do
    "$SE" search --index "$I" --queries "$OUT/q/$sae-$s.both.tsv" --threads "$THREADS" --k 1000 --latency-k 10 --sep-weight "concepts=$A" --run "$OUT/runs/$sae-both-$s.trec" > "$OUT/$sae-both-$s.json"
    "$SE" search --index "$I" --queries "$OUT/q/$sae-$s.concepts.tsv" --threads "$THREADS" --k 1000 --latency-k 10 --sep-weight "concepts=$A" --run "$OUT/runs/$sae-concepts-$s.trec" > "$OUT/$sae-concepts-$s.json"
    "$SE" search --index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" --k 1000 --latency-k 10 --sep-weight "concepts=0" --run "$OUT/runs/$sae-words-$s.trec" > "$OUT/$sae-words-$s.json"
    for m in both concepts words; do
      score "$s" "$OUT/runs/$sae-$m-$s.trec" > "$OUT/runs/$sae-$m-$s.quality.json"
      python -I python/e7_rerank.py apply "$E7A" "$s" "$OUT/runs/$sae-$m-$s.trec" "$OUT/runs/$sae-$m-rr-$s.trec" bin 100
      score "$s" "$OUT/runs/$sae-$m-rr-$s.trec" > "$OUT/runs/$sae-$m-rr-$s.quality.json"
    done
  done
  echo "$(date -u +%T) $sae done" | tee -a "$OUT/stages.log"
  rm -f "$OUT"/runs/*.trec
done
python -I python/e8a_report.py "$OUT" "$E8" | tee "$OUT/summary.md"
