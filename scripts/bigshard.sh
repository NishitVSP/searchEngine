#!/usr/bin/env bash
# E3c (ROUTING.md): time per page in one large shard. Joins the shard indexes in IDX_DIR/idx-<i>
# (Phase 3 production layout) with `se merge` into 21M, 52M and 105M-page indexes and times the
# MS MARCO dev questions on one shard and on each joined index, on the same machine.
#   bash scripts/bigshard.sh IDX_DIR QUERIES.tsv OUT_DIR
set -euo pipefail
cd "$(dirname "$0")/.."
IDX=$1 Q=$2 OUT=$3
mkdir -p "$OUT"
SE="${CARGO_TARGET_DIR:-target}/release/se"
THREADS="${THREADS:-$(nproc)}"
{ lscpu | grep -E "^Model name|^CPU\(s\)"; free -g | head -2; df -h "$IDX" | tail -1; } > "$OUT/machine.txt"
measure() {  # name, index
  "$SE" info --index "$2" > "$OUT/$1-index.json"
  "$SE" search --index "$2" --queries "$Q" --threads "$THREADS" --k 10 > /dev/null
  "$SE" search --index "$2" --queries "$Q" --threads "$THREADS" --k 10 > "$OUT/$1-dev.json"
  echo "$(date -u +%T) $1 measured" | tee -a "$OUT/stages.log"
}
n=$(ls -d "$IDX"/idx-* | wc -l)
measure s1 "$IDX/idx-0"
for k in 4 10 "$n"; do
  [ "$k" -gt "$n" ] && continue
  srcs=(); for ((i = 0; i < k; i++)); do srcs+=("$IDX/idx-$i"); done
  /usr/bin/time -v "$SE" merge --index "${srcs[@]}" --out "$IDX/m$k" > /dev/null 2> "$OUT/m$k-merge.log"
  measure "m$k" "$IDX/m$k"
  rm -rf "$IDX/m$k"
done
python3 -B python/bigshard_report.py "$OUT" > "$OUT/summary.md"
cat "$OUT/summary.md"
