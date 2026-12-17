#!/usr/bin/env bash
# PISA baseline on MS MARCO passages: same analysis as our engine (lowercase, Porter2, Lucene
# stopwords), BM25 k1=0.9 b=0.4, SIMD-BP128 blocks, 64-posting block-max data.
#   bash scripts/pisa-baseline.sh OUT_DIR       (env: DATA, THREADS, PISA_DIR)
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="$1"
DATA="${DATA:-$HOME/se-data}"
THREADS="${THREADS:-$(nproc)}"
B="${PISA_DIR:-$HOME/pisa}/build/bin"
P="$DATA/pisa/msmarco"
BM25=(-s bm25 --bm25-k1 0.9 --bm25-b 0.4)
TEXT=(-F lowercase porter2 --stopwords "$P/stopwords.txt")

python -I python/pisa_inputs.py "$DATA" "$P"
if [ ! -f "$P/inv.block_simdbp" ]; then
  t0=$(date +%s.%N)
  rm -f "$P"/fwd.batch.*
  # PISA holds every batch of every thread in memory: 4 threads x 100k docs fits in 8 GB.
  # -L err: PISA otherwise logs a warning for every stopword occurrence (12 GB on MS MARCO).
  "$B/parse_collection" -L err -f plaintext -b 100000 "${TEXT[@]}" -o "$P/fwd" -j 4 < "$P/collection.txt"
  [ -f "$P/fwd.termlex" ] || "$B/lexicon" build "$P/fwd.terms" "$P/fwd.termlex"
  [ -f "$P/fwd.doclex" ] || "$B/lexicon" build "$P/fwd.documents" "$P/fwd.doclex"
  "$B/invert" -L err -i "$P/fwd" -o "$P/inv" -j "$THREADS"
  "$B/create_wand_data" -L err -c "$P/inv" -b 64 -o "$P/wand.bm25" "${BM25[@]}"
  "$B/compress_inverted_index" -L err -e block_simdbp -c "$P/inv" -o "$P/inv.block_simdbp"
  rm -f "$P/fwd" "$P/inv.docs" "$P/inv.freqs"
  t1=$(date +%s.%N)
  python3 -c "import json,os; P='$P'; n=8841823
s={k: os.path.getsize(f'{P}/{f}') for k,f in [('postings','inv.block_simdbp'),('wand','wand.bm25'),('terms','fwd.termlex'),('docs','fwd.doclex')]}
print(json.dumps({'docs': n, 'build_seconds': $t1-$t0, 'bytes': s, 'bytes_per_doc': sum(s.values())/n, 'postings_bytes_per_doc': s['postings']/n}))" > "$P/index.json"
fi
cp "$P/index.json" "$OUT/pisa-msmarco-index.json"

Q=(-L err -e block_simdbp -i "$P/inv.block_simdbp" -w "$P/wand.bm25" --terms "$P/fwd.termlex" "${TEXT[@]}" --weighted "${BM25[@]}")
for s in dl19 dl20 dev; do
  rel=2; [ "$s" = dev ] && rel=1
  "$B/evaluate_queries" "${Q[@]}" --documents "$P/fwd.doclex" -k 1000 -a block_max_maxscore -q "$P/$s.queries" -j "$THREADS" -r pisa \
    > "$OUT/pisa-msmarco-$s.trec" 2> /dev/null
  python -I python/score.py "$OUT/pisa-msmarco-$s.trec" "$DATA/msmarco/$s.qrels" --rel $rel > "$OUT/pisa-msmarco-$s.quality.json"
done
for a in maxscore block_max_maxscore block_max_wand; do
  "$B/queries" "${Q[@]}" -k 10 -a $a -q "$P/dev.queries" --runs 1 -o "$OUT/pisa-msmarco-dev-$a.times" > "$OUT/pisa-msmarco-dev-$a.log" 2>&1
  python3 - "$OUT/pisa-msmarco-dev-$a.times" "$OUT/pisa-msmarco-dev-$a-latency.json" <<'EOF'
import json, sys
# per-run timing file: one line per query run, last field microseconds
us = []
for line in open(sys.argv[1]):
    parts = line.replace(",", " ").split()
    if parts:
        try:
            us.append(float(parts[-1]))
        except ValueError:
            pass
us.sort()
n = len(us)
pct = lambda p: us[min(n - 1, round(p / 100 * (n - 1)))] / 1e3
mean = sum(us) / n / 1e3
json.dump({"engine": "pisa", "queries": n, "mean_ms": mean, "p50_ms": pct(50), "p95_ms": pct(95), "p99_ms": pct(99),
           "ns_per_doc": mean * 1e6 / 8841823}, open(sys.argv[2], "w"))
EOF
done
