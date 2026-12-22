#!/usr/bin/env bash
# E8b (CONCEPTS.md): the cost of concept queries. On E8a's best index per autoencoder, queries keep only
# their KQ strongest concepts and only concepts on at most QCAP of the pages. Chosen on the 2,000 training
# queries (MRR@10, among settings at most 2x words-alone time on dev), then tested once on DL19, DL20, dev,
# with the 1-bit re-rank of the top 100 and the top 200.
#   bash scripts/e8b.sh OUT E8A E7A E8
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco"
THREADS="${THREADS:-$(nproc)}"; KQS="${KQS:-4 8 16}"; QCAPS="${QCAPS:-0.05 0.01 0.002}"
OUT=$1; E8A=$2; E7A=$3; E8=$4
mkdir -p "$OUT/q" "$OUT/runs"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; case "$1" in dev|train2k) rel=1;; esac; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }
for sae in plain bal; do
  read -r W A < <(grep "^$sae best" "$E8A/stages.log" | tail -1 | sed 's/.*W=\([0-9.]*\) A=\([0-9]*\).*/\1 \2/')
  I="$DATA/idx/e8-$sae-w$W"
  "$SE" search --index "$I" --queries "$QDIR/dev.tsv" --threads 1 --k 10 --sep-weight concepts=0 > "$OUT/$sae-words-dev-time.json"
  "$SE" search --index "$I" --queries "$QDIR/train2k.tsv" --threads "$THREADS" --k 100 --sep-weight concepts=0 --run "$OUT/runs/$sae-words.trec" > /dev/null
  score train2k "$OUT/runs/$sae-words.trec" > "$OUT/$sae-words-train2k.quality.json"
  for kq in $KQS; do
    for cap in $QCAPS; do
      v="$sae-k$kq-c$cap"
      for s in train2k dev; do
        python -I python/concepts.py queries "$E7A" "$E8/sae-$sae" "$s" "$QDIR/$s.tsv" "$OUT/q/$v-$s.tsv" --kq "$kq" --q 4 --df-cap "$cap"
      done
      "$SE" search --index "$I" --queries "$OUT/q/$v-train2k.tsv" --threads "$THREADS" --k 100 --sep-weight "concepts=$A" --run "$OUT/runs/$v-train2k.trec" > /dev/null
      score train2k "$OUT/runs/$v-train2k.trec" > "$OUT/runs/$v-train2k.quality.json"
      "$SE" search --index "$I" --queries "$OUT/q/$v-dev.tsv" --threads 1 --k 10 --sep-weight "concepts=$A" > "$OUT/$v-dev-time.json"
      rm -f "$OUT/runs/$v-train2k.trec"
    done
  done
  pick=$(python3 - "$OUT" "$sae" <<'PY'
import json, glob, sys, re
out, sae = sys.argv[1], sys.argv[2]
base = json.load(open(f"{out}/{sae}-words-dev-time.json"))["mean_ms"]
c = []
for f in glob.glob(f"{out}/runs/{sae}-k*-c*-train2k.quality.json"):
    v = re.search(r"/(%s-k\d+-c[0-9.]+)-train2k" % sae, f)[1]
    t = json.load(open(f"{out}/{v}-dev-time.json"))["mean_ms"] / base
    c.append((t <= 2.0, json.load(open(f))["MRR@10"], -t, v))
print(max(c)[3])
PY
)
  echo "$sae W=$W A=$A pick=$pick" | tee -a "$OUT/stages.log"
  kq=$(echo "$pick" | sed 's/.*-k\([0-9]*\)-c.*/\1/'); cap=${pick##*-c}
  for s in dl19 dl20 dev; do
    python -I python/concepts.py queries "$E7A" "$E8/sae-$sae" "$s" "$QDIR/$s.tsv" "$OUT/q/$pick-$s.tsv" --kq "$kq" --q 4 --df-cap "$cap"
    "$SE" search --index "$I" --queries "$OUT/q/$pick-$s.tsv" --threads "$THREADS" --k 200 --sep-weight "concepts=$A" --run "$OUT/runs/$pick-$s.trec" > /dev/null
    score "$s" "$OUT/runs/$pick-$s.trec" > "$OUT/runs/$pick-$s.quality.json"
    for d in 100 200; do
      python -I python/e7_rerank.py apply "$E7A" "$s" "$OUT/runs/$pick-$s.trec" "$OUT/runs/$pick-rr$d-$s.trec" bin $d
      score "$s" "$OUT/runs/$pick-rr$d-$s.trec" > "$OUT/runs/$pick-rr$d-$s.quality.json"
    done
  done
  rm -f "$OUT"/runs/*.trec
done
python3 - "$OUT" <<'PY' | tee "$OUT/summary.md"
import json, glob, re, sys
out = sys.argv[1]
print("| Setting | Training MRR@10 | Time vs words alone (dev, 1 thread) |\n|---|---:|---:|")
for f in sorted(glob.glob(f"{out}/runs/*-train2k.quality.json")):
    v = re.search(r"/([^/]+)-train2k", f)[1]; sae = v.split("-")[0]
    base = json.load(open(f"{out}/{sae}-words-dev-time.json"))["mean_ms"]
    t = json.load(open(f"{out}/{v}-dev-time.json"))["mean_ms"] / base
    print(f"| {v} | {json.load(open(f))['MRR@10']:.4f} | {t:.2f}x |")
PY
