#!/usr/bin/env bash
# Phase 1 demo: index, measure and serve the first N FineWeb pages on a laptop (default 10M).
#   bash scripts/demo.sh                 (from WSL; env: DATA, PAGES, THREADS, PORT; SERVE=0 to skip serving)
# Then open http://localhost:8080 on Windows.
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"
. "$HOME/venvs/se/bin/activate"

export DATA="${DATA:-$HOME/se-data}"
PAGES="${PAGES:-10000000}"
THREADS="${THREADS:-$(nproc)}"
PORT="${PORT:-8080}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
OUT="runs/demo-$PAGES-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"

python -I python/prepare.py --data "$DATA" --pages "$PAGES" --skip-msmarco
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
IDX="$DATA/idx/se-fineweb-$PAGES"
STORE="$DATA/store/fineweb-$PAGES"
CORPUS="$DATA/fineweb/fineweb-$PAGES.jsonl.zst"

if [ ! -f "$IDX/meta.json" ]; then
  rm -rf "$IDX"
  "$SE" index --corpus "$CORPUS" --out "$IDX" --threads "$THREADS" > "$OUT/index.json"
else
  "$SE" info --index "$IDX" > "$OUT/index.json"
fi
if [ ! -f "$STORE/store.json" ]; then
  rm -rf "$STORE"
  "$SE" store-build --corpus "$CORPUS" --out "$STORE" --codec zstd-dict --level 9 --threads "$THREADS" > "$OUT/store.json"
else
  cp "$STORE/store.json" "$OUT/store.json"
fi

"$SE" search --index "$IDX" --queries "$DATA/msmarco/dev.tsv" --threads "$THREADS" > "$OUT/dev-latency.json"
"$SE" search --index "$IDX" --queries "$DATA/nav/queries-$PAGES.tsv" --k 10 --run "$OUT/nav.trec" --threads "$THREADS" > "$OUT/nav.json"
python -I python/score.py "$OUT/nav.trec" "$DATA/nav/qrels-$PAGES.txt" --nav > "$OUT/nav.quality.json"
rm -f "$OUT/nav.trec"
python3 - "$OUT" <<'EOF'
import json, sys, pathlib
o = pathlib.Path(sys.argv[1])
m, s = json.loads((o / "index.json").read_text()), json.loads((o / "store.json").read_text())
d, n = json.loads((o / "dev-latency.json").read_text()), json.loads((o / "nav.quality.json").read_text())
print(f"{m['docs']:,} pages: index {m['bytes_per_doc']:.0f} bytes/page ({sum(m['bytes'].values()) / 1e9:.2f} GB), "
      f"built at {m['build']['docs_per_second']:,.0f} pages/s; text {s['record_bytes'] / s['docs']:.0f} bytes/page")
print(f"MS MARCO dev queries, top-10: mean {d['mean_ms']:.2f} ms, p50 {d['p50_ms']:.2f}, p99 {d['p99_ms']:.2f} ms, "
      f"{d['ns_per_doc']:.3f} ns/page, {d['throughput_qps']:,.0f} QPS on {d['threads']} threads")
print(f"navigational hit@1 {n['hit@1']:.3f} over {n['targets']} Tranco homepages")
EOF

if [ "${SERVE:-1}" = 1 ]; then
  echo "serving on http://localhost:$PORT (Ctrl-C to stop)"
  exec "$SE" serve --index "$IDX" --store "$STORE" --addr "127.0.0.1:$PORT"
fi
