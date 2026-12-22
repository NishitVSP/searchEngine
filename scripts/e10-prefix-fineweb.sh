#!/usr/bin/env bash
# E10-ADDENDUM section 5, part (a): does W's 96-token prefix change its ranking on real web pages? First 100K FineWeb
# pages, first 256 train2k queries, BM25 top 160 frozen, MiniLM at prefixes of 96, 192 and 480 WordPieces; top-10
# overlap with 480 and pages with no query word in the prefix. No judgments. Also judge throughput per prefix.
#   bash scripts/e10-prefix-fineweb.sh OUT PARQUET
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco"
OUT=$1; PQ=$2; PAGES="${PAGES:-100000}"
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
[ -f "$OUT/pages.jsonl.zst" ] || python -I - "$PQ" "$OUT/pages.jsonl.zst" "$PAGES" <<'PY'
import json, subprocess, sys, pyarrow.parquet as pq
f = pq.ParquetFile(sys.argv[1]); n = int(sys.argv[3]); i = 0
with open(sys.argv[2], "wb") as o:
    z = subprocess.Popen(["zstd", "-q", "-3", "-c"], stdin=subprocess.PIPE, stdout=o)
    for b in f.iter_batches(batch_size=5000, columns=["text", "url"]):
        for t, u in zip(b.column(0).to_pylist(), b.column(1).to_pylist()):
            if i == n: break
            z.stdin.write((json.dumps({"id": i, "url": u, "text": t}, ensure_ascii=False) + "\n").encode()); i += 1
        if i == n: break
    z.stdin.close(); z.wait()
PY
[ -f "$OUT/idx/meta.json" ] || "$SE" index --corpus "$OUT/pages.jsonl.zst" --out "$OUT/idx" --field text:1:0.4 > "$OUT/index.json"
head -n 256 "$QDIR/train2k.tsv" > "$OUT/q.tsv"
"$SE" search --index "$OUT/idx" --queries "$OUT/q.tsv" --k 160 --run "$OUT/bm25.trec" > /dev/null
python -I python/e7_v2.py texts "$OUT/pages.jsonl.zst" "$OUT/texts.jsonl" "$OUT/bm25.trec"
for p in 96 192 480; do
  python -I python/e10_models.py judge-texts --queries "$OUT/q.tsv" --texts "$OUT/texts.jsonl" --out "$OUT/judge-$p.txt" --prefix $p "$OUT/bm25.trec"
  python -I python/e10_models.py rank "$OUT/judge-$p.txt" "$OUT/bm25.trec" "$OUT/W-$p.trec"
  python -I python/e10_models.py bench "$OUT/bench-$p.json" --prefix $p
done
python -I python/e10_prefix_report.py fineweb "$OUT" | tee "$OUT/summary.md"
rm -rf "$OUT/idx" "$OUT/pages.jsonl.zst"
