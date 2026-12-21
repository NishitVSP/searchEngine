#!/usr/bin/env bash
# E3i (ROUTING.md): block skipping in MaxScore. Builds the engine at OLD_REV (default: HEAD~0 without
# the working-tree change is not possible, so pass the commit before the change) and at the working
# tree, then times both, interleaved 3 times, with --floor, on MS MARCO and FineWeb 1M.
#   bash scripts/e3i.sh OUT_DIR OLD_REV       env: DATA, TRAIN (default 20000)
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
export DATA="${DATA:-$HOME/se-data}"
OUT=$1 OLD=$2 TRAIN="${TRAIN:-20000}"
mkdir -p "$OUT/q" "$OUT/r64" "$OUT/bin"
MM="$DATA/idx/p2-mm-bp" FW="$DATA/idx/p2-fw1m-bp"
# two builds: the working tree (new) and OLD_REV (old), in separate target dirs
CARGO_TARGET_DIR="$HOME/se-target" cargo build --release -q -p se && cp "$HOME/se-target/release/se" "$OUT/bin/se-new"
rm -rf /tmp/se-old && git worktree add -f /tmp/se-old "$OLD" -q && (cd /tmp/se-old && CARGO_TARGET_DIR="$HOME/se-target-old" cargo build --release -q -p se) && cp "$HOME/se-target-old/release/se" "$OUT/bin/se-old"
git worktree remove --force /tmp/se-old
head -n "$TRAIN" runs/phase5-router/train.tsv > "$OUT/q/train.tsv"
cp "$DATA/msmarco/dev.tsv" "$OUT/q/dev.tsv"
SE="$OUT/bin/se-new"
for I in "$MM" "$FW"; do [ -f "$I/kth.bin" ] || "$SE" kth --index "$I" > /dev/null; done
# learned router at 64 ranges on MS MARCO (as in E5d/E3f)
for s in train dev; do
  "$SE" search --index "$MM" --queries "$OUT/q/$s.tsv" --threads 8 --k 10 --run "$OUT/$s.exh.trec" > /dev/null
  cp "$OUT/q/$s.tsv" "$OUT/r64/$s.tsv"
  "$SE" route-features --index "$MM" --queries "$OUT/r64/$s.tsv" --ranges 64 --out "$OUT/r64/$s.feat.jsonl" --run "$OUT/$s.exh.trec" --threads 8
done
python -I python/router.py train "$OUT/r64" --ranges 64 > "$OUT/r64/train.log"
bench() {  # name, index, extra args...
  local name=$1 idx=$2; shift 2
  for v in old new; do "$OUT/bin/se-$v" search --index "$idx" --queries "$OUT/q/dev.tsv" --threads 4 --k 10 --floor "$@" > /dev/null; done
  for r in 1 2 3; do
    for v in old new; do
      "$OUT/bin/se-$v" search --index "$idx" --queries "$OUT/q/dev.tsv" --threads 4 --k 10 --floor "$@" --run "$OUT/$name-$v.trec" > "$OUT/$name-$v-$r.json"
    done
  done
  if cmp -s "$OUT/$name-old.trec" "$OUT/$name-new.trec"; then echo identical > "$OUT/$name-compare.txt"; else echo DIFFERENT > "$OUT/$name-compare.txt"; fi
}
bench mm-exh "$MM"
bench fw-exh "$FW"
bench mm-routed-5of16 "$MM" --ranges 64 --budget 20 --route "$OUT/r64/dev.ltr.route"
rm -f "$OUT"/*.trec "$OUT"/r64/*.feat.jsonl "$OUT"/r64/*.route
python3 - "$OUT" <<'PY' | tee "$OUT/summary.md"
import json, statistics, sys
from pathlib import Path
d = Path(sys.argv[1]); out = {}
print("| Search | Old ms (median of 3) | New ms | New vs old | Pages scored, old / new | Results |\n|---|---:|---:|---:|---:|---|")
for name in ("mm-exh", "fw-exh", "mm-routed-5of16"):
    r = {v: [json.loads((d / f"{name}-{v}-{i}.json").read_text()) for i in (1, 2, 3)] for v in ("old", "new")}
    m = {v: statistics.median(x["mean_ms"] for x in r[v]) for v in r}
    ev = {v: r[v][0]["mean_evaluated"] for v in r}
    same = (d / f"{name}-compare.txt").read_text().strip()
    out[name] = {"old_ms": m["old"], "new_ms": m["new"], "ratio": m["new"] / m["old"], "old_evaluated": ev["old"], "new_evaluated": ev["new"], "results": same,
                 "old_runs": [x["mean_ms"] for x in r["old"]], "new_runs": [x["mean_ms"] for x in r["new"]]}
    print(f"| {name} | {m['old']:.3f} | {m['new']:.3f} | {m['new'] / m['old']:.3f} | {ev['old']:,.0f} / {ev['new']:,.0f} | {same} |")
(d / "summary.json").write_text(json.dumps(out, indent=1))
PY
