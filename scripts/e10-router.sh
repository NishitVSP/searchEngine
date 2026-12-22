#!/usr/bin/env bash
# E10-REVIEW Test 2, step 1: one fresh routing model trained only on the 2,000 MS MARCO training queries (train2k),
# with router.py's original protocol (64 ranges, LightGBM lambdarank, 90/10 split, labels from the exhaustive top 10
# on the 8.8M production index), then frozen for every v2 shard and size.
#   bash scripts/e10-router.sh OUT
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
OUT=$1; I="$DATA/idx/p2-mm-bp"; R=64
mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
cp "$DATA/msmarco/train2k.tsv" "$OUT/train.tsv"
"$SE" search --index "$I" --queries "$OUT/train.tsv" --threads 8 --k 10 --run "$OUT/train.exh10.trec" > /dev/null
"$SE" route-features --index "$I" --queries "$OUT/train.tsv" --ranges $R --out "$OUT/train.feat.jsonl" --run "$OUT/train.exh10.trec" --threads 8
python -I python/router.py train "$OUT" --ranges $R | tee "$OUT/train.log"
sha256sum "$OUT/router.lgb" | tee "$OUT/router.sha256"
rm -f "$OUT/train.feat.jsonl" "$OUT/train.exh10.trec"
