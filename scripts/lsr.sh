#!/usr/bin/env bash
# Phase 4, experiment E4a (LEARNED.md): learned term weights in our engine, with no GPU.
# MS MARCO passages (8.8M) as already encoded by a learned sparse model (Anserini's public
# encoded corpora and pre-encoded queries), indexed with impacts linear in the learned weights.
# Every job also builds BM25 on the same machine, so latency ratios compare like with like.
#   bash scripts/lsr.sh MODEL OUT_DIR
#   MODEL: unicoil-noexp | unicoil | deepimpact | splade-pp-ed
#   env: WORK (scratch, default ~/se-data/lsr-work), THREADS, LIMIT (documents, 0 = all; smoke test)
# Outputs in OUT_DIR: machine.txt, per layout L in {built, bp, bp-p0.95, bp-p0.95-q6, bp-p0.8}
# and for bm25-built: L-index.json, and per query set S in {dev, dl19, dl20}: L-S.json (latency)
# and L-S.quality.json (nDCG@10, MRR@10, R@1000).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
MODEL=$1 OUT=$2
WORK="${WORK:-$HOME/se-data/lsr-work}"
THREADS="${THREADS:-$(nproc)}"
LIMIT="${LIMIT:-0}"
RGW=https://rgw.cs.uwaterloo.ca
TOOLS=https://raw.githubusercontent.com/castorini/anserini-tools/master
case "$MODEL" in
  unicoil-noexp) URL=$RGW/JIMMYLIN-bucket0/data/msmarco-passage-unicoil-noexp.tar Q=unicoil-noexp DLQ=unicoil-noexp.0shot ;;
  unicoil)       URL=$RGW/JIMMYLIN-bucket0/data/msmarco-passage-unicoil.tar       Q=unicoil       DLQ=unicoil.0shot ;;
  deepimpact)    URL=$RGW/JIMMYLIN-bucket0/data/msmarco-passage-deepimpact.tar    Q=deepimpact    DLQ= ;;
  splade-pp-ed)  URL=$RGW/pyserini/data/msmarco-passage-splade-pp-ed.tar          Q=splade-pp-ed  DLQ=splade-pp-ed ;;
  *) echo "unknown model $MODEL"; exit 1 ;;
esac
mkdir -p "$OUT" "$WORK/q"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
{ lscpu | grep -E "Model name|^CPU\(s\)"; free -g | head -2; } > "$OUT/machine.txt"
LIM=(); if [ "$LIMIT" != 0 ]; then LIM=(--limit "$LIMIT"); fi

# Queries and judgments: plain text for BM25, the model's own encoding for the learned index.
# Encoded queries repeat a term once per unit of weight, which our engine counts.
q="$WORK/q"
fetch() { curl -sfL --retry 5 "$TOOLS/$1" -o "$2"; }
fetch qrels/qrels.msmarco-passage.dev-subset.txt "$q/dev.qrels"
fetch qrels/qrels.dl19-passage.txt "$q/dl19.qrels"
fetch qrels/qrels.dl20-passage.txt "$q/dl20.qrels"
fetch topics/topics.msmarco-passage.dev-subset.txt "$q/dev.tsv"
fetch topics/topics.dl19-passage.txt "$q/dl19.tsv"
fetch topics/topics.dl20.txt "$q/dl20.tsv"
fetch "topics/topics.msmarco-passage.dev-subset.$Q.tsv.gz" "$q/dev.$Q.tsv.gz"
zcat "$q/dev.$Q.tsv.gz" > "$q/dev.lsr.tsv"
if [ -n "$DLQ" ]; then
  fetch "topics/topics.dl19-passage.$DLQ.tsv.gz" "$q/dl19.$Q.tsv.gz"
  fetch "topics/topics.dl20.$DLQ.tsv.gz" "$q/dl20.$Q.tsv.gz"
  zcat "$q/dl19.$Q.tsv.gz" > "$q/dl19.lsr.tsv"
  zcat "$q/dl20.$Q.tsv.gz" > "$q/dl20.lsr.tsv"
else
  # DeepImpact queries are the query's words (BERT basic tokenization: lowercase, accents and
  # punctuation split off), each once. Only dev is published; DL19/DL20 are made the same way,
  # and the script reports how often that matches the published dev encoding.
  python -I python/lsr_queries.py basic "$q/dl19.tsv" > "$q/dl19.lsr.tsv"
  python -I python/lsr_queries.py basic "$q/dl20.tsv" > "$q/dl20.lsr.tsv"
  python -I python/lsr_queries.py check "$q/dev.tsv" "$q/dev.lsr.tsv" > "$OUT/deepimpact-query-check.json"
  python -I python/lsr_queries.py basic "$q/dev.tsv" > "$q/devbasic.lsr.tsv"
fi

measure() {  # name, index dir, query suffix ("" for text, ".lsr" for encoded)
  local name=$1 idx=$2 sfx=$3
  cat "$idx"/* > /dev/null
  for s in dev dl19 dl20; do
    local rel=2; [ "$s" = dev ] && rel=1
    # a warm-up pass over the dev queries, then the timed runs
    if [ "$s" = dev ]; then
      "$SE" search --index "$idx" --queries "$q/dev$sfx.tsv" --threads "$THREADS" --k 10 > /dev/null
    fi
    "$SE" search --index "$idx" --queries "$q/$s$sfx.tsv" --threads "$THREADS" \
      --run "$WORK/$name-$s.trec" > "$OUT/$name-$s.json"
    python -I python/score.py "$WORK/$name-$s.trec" "$q/$s.qrels" --rel $rel > "$OUT/$name-$s.quality.json"
    rm -f "$WORK/$name-$s.trec"
  done
}

# 1. BM25 on the same machine (text from ir_datasets), the built layout.
python -I -c '
import json, sys, ir_datasets
lim = int(sys.argv[1])
for i, d in enumerate(ir_datasets.load("msmarco-passage").docs_iter()):
    if lim and i >= lim:
        break
    sys.stdout.write(json.dumps({"id": int(d.doc_id), "text": d.text}) + "\n")
' "$LIMIT" | "$SE" index --corpus /dev/stdin --out "$WORK/bm25" --threads "$THREADS" --field text:1:0.4 \
  > "$OUT/bm25-built-index.json" 2> "$OUT/bm25-built-index.log"
measure bm25-built "$WORK/bm25" ""
rm -rf "$WORK/bm25"

# 2. The learned index, streamed from the encoded corpus (never stored).
set +o pipefail
curl -sfL --retry 5 "$URL" | tar -xO --wildcards '*.json*' \
  | gzip -dcf | "$SE" index --corpus /dev/stdin --out "$WORK/built" --threads "$THREADS" --vectors "${LIM[@]}" \
  > "$OUT/built-index.json" 2> "$OUT/built-index.log"
set -o pipefail
test -f "$WORK/built/meta.json"
measure built "$WORK/built" .lsr
if [ -z "$DLQ" ]; then  # dev scored with our own query encoding too, to vouch for DL19/DL20
  "$SE" search --index "$WORK/built" --queries "$q/devbasic.lsr.tsv" --threads "$THREADS" \
    --run "$WORK/devbasic.trec" > "$OUT/built-devbasic.json"
  python -I python/score.py "$WORK/devbasic.trec" "$q/dev.qrels" --rel 1 > "$OUT/built-devbasic.quality.json"
fi

# 3. Production layouts: bisection, then static pruning and fewer impact bits on top of it.
"$SE" rewrite --index "$WORK/built" --out "$WORK/bp" --order bp --threads "$THREADS" > "$OUT/bp-index.json"
rm -rf "$WORK/built"
measure bp "$WORK/bp" .lsr
for v in "bp-p0.95:--prune 0.95" "bp-p0.95-q6:--prune 0.95 --impact-bits 6" "bp-p0.8:--prune 0.8"; do
  name=${v%%:*} flags=${v#*:}
  read -r -a f <<< "$flags"
  "$SE" rewrite --index "$WORK/bp" --out "$WORK/$name" --threads "$THREADS" "${f[@]}" > "$OUT/$name-index.json"
  measure "$name" "$WORK/$name" .lsr
  rm -rf "${WORK:?}/$name"
done
rm -rf "$WORK/bp"
echo done
