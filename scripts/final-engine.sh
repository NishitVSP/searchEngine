#!/usr/bin/env bash
# The final engine on all 8.8M MS MARCO passages: BM25 (bisected, unpruned index) plus the 1-bit page sketch
# re-ranking the top 200 with the fused score (CONCEPTS.md E8c), inside `se search`. Over the whole index and
# routed to 1/16 of it (64 ranges, learned router); quality on DL19, DL20 and dev; one-thread latency.
#   bash scripts/final-engine.sh OUT E7A ROUTES     (ROUTES: a dir with dev/dl19/dl20.ltr.route, e.g. E7b's)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export QDIR="$DATA/msmarco"
THREADS="${THREADS:-$(nproc)}"
OUT=$1; E7A=$2; ROUTES=$3; I="$DATA/idx/p2-mm-bp"
mkdir -p "$OUT/runs"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
score() { local rel=2; [ "$1" = dev ] && rel=1; python -I python/score.py "$2" "$QDIR/$1.qrels" --rel $rel; }
# 1-bit codes of every page (48 bytes), in external-id order, then sketch.bin in the index's doc order
python -I -c "import sys; sys.path.insert(0, 'python'); import e7_rerank; e7_rerank.codes('$E7A', 'bin')"
"$SE" sketch --index "$I" --codes "$E7A/bge-bin.npy" | tee "$OUT/sketch.json"
for s in dl19 dl20 dev; do
  for m in exh exh-sketch r4 r4-sketch; do
    args=(--index "$I" --queries "$QDIR/$s.tsv" --threads "$THREADS" --k 100 --latency-k 100)
    case $m in r4*) args+=(--ranges 64 --budget 4 --route "$ROUTES/$s.ltr.route");; esac
    case $m in *sketch) args+=(--sketch --qvec "$E7A/bge-q-$s.npy" --rerank 200 --fuse 0.25);; esac
    "$SE" search "${args[@]}" --run "$OUT/runs/$m-$s.trec" > "$OUT/$m-$s.json"
    score "$s" "$OUT/runs/$m-$s.trec" > "$OUT/runs/$m-$s.quality.json"
  done
done
rm -f "$OUT"/runs/*.trec
python3 - "$OUT" <<'PY' | tee "$OUT/summary.md"
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); K = {"dl19": "nDCG@10", "dl20": "nDCG@10", "dev": "MRR@10"}
names = {"exh": "BM25, whole index", "exh-sketch": "BM25 + sketch re-rank, whole index",
         "r4": "BM25, 1/16 of the index (routed)", "r4-sketch": "BM25 + sketch re-rank, 1/16 of the index"}
print("| Pipeline | DL19 | DL20 | dev | ms/query (dev, 1 thread) |\n|---|---:|---:|---:|---:|")
for m, n in names.items():
    q = [json.loads((d / "runs" / f"{m}-{s}.quality.json").read_text())[k] for s, k in K.items()]
    ms = json.loads((d / f"{m}-dev.json").read_text())["mean_ms"]
    print(f"| {n} | {q[0]:.4f} | {q[1]:.4f} | {q[2]:.4f} | {ms:.2f} |")
PY
