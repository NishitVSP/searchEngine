#!/usr/bin/env bash
# E3f (ROUTING.md): a safe starting threshold (each list's 10th-largest impact) for top-10 queries:
# time with and without it, exhaustive and learned-routed, MS MARCO and FineWeb 1M; results compared.
#   bash scripts/e3f.sh OUT_DIR       env: DATA, TRAIN (default 20000), THREADS
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
if [ -f "$HOME/venvs/se/bin/activate" ]; then . "$HOME/venvs/se/bin/activate"; fi
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
THREADS="${THREADS:-$(nproc)}"
TRAIN="${TRAIN:-20000}"
OUT=$1
mkdir -p "$OUT/q" "$OUT/r64"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
MM="$DATA/idx/p2-mm-bp" FW="$DATA/idx/p2-fw1m-bp"
head -n "$TRAIN" runs/phase5-router/train.tsv > "$OUT/q/train.tsv"
for s in dev dl19 dl20; do cp "$DATA/msmarco/$s.tsv" "$OUT/q/$s.tsv"; done
for I in "$MM" "$FW"; do [ -f "$I/kth.bin" ] || "$SE" kth --index "$I" > /dev/null; done
time_pair() {  # name, index, extra args...: without, then with the floor; warm-up first
  local name=$1 idx=$2; shift 2
  "$SE" search --index "$idx" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 "$@" > /dev/null
  "$SE" search --index "$idx" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 "$@" --run "$OUT/$name-plain.trec" > "$OUT/$name-plain.json"
  "$SE" search --index "$idx" --queries "$OUT/q/dev.tsv" --threads "$THREADS" --k 10 "$@" --floor --run "$OUT/$name-floor.trec" > "$OUT/$name-floor.json"
  if cmp -s "$OUT/$name-plain.trec" "$OUT/$name-floor.trec"; then echo identical > "$OUT/$name-compare.txt"; else echo DIFFERENT > "$OUT/$name-compare.txt"; fi
}
time_pair mm-exh "$MM"
time_pair fw-exh "$FW"
# learned router at 64 ranges on the MS MARCO index, as in E5d
for s in train dev; do
  "$SE" search --index "$MM" --queries "$OUT/q/$s.tsv" --threads "$THREADS" --k 10 --run "$OUT/$s.exh.trec" > /dev/null
  cp "$OUT/q/$s.tsv" "$OUT/r64/$s.tsv"
  "$SE" route-features --index "$MM" --queries "$OUT/r64/$s.tsv" --ranges 64 --out "$OUT/r64/$s.feat.jsonl" --run "$OUT/$s.exh.trec" --threads "$THREADS"
done
python -I python/router.py train "$OUT/r64" --ranges 64 > "$OUT/r64/train.log"
time_pair mm-routed-5of16 "$MM" --ranges 64 --budget 20 --route "$OUT/r64/dev.ltr.route"
time_pair mm-routed-all "$MM" --ranges 64 --route "$OUT/r64/dev.ltr.route"
rm -f "$OUT"/*.trec "$OUT"/r64/*.feat.jsonl "$OUT"/r64/*.route
python3 - "$OUT" <<'PY' | tee "$OUT/summary.md"
import json, sys
from pathlib import Path
d = Path(sys.argv[1])
print("## E3f: time with the starting threshold vs without (MS MARCO dev questions)\n")
print("| Search | Without (ms) | With (ms) | Ratio | Re-run share | Results |\n|---|---:|---:|---:|---:|---|")
out = {}
for name in ("mm-exh", "fw-exh", "mm-routed-5of16", "mm-routed-all"):
    a, b = (json.loads((d / f"{name}-{k}.json").read_text()) for k in ("plain", "floor"))
    same = (d / f"{name}-compare.txt").read_text().strip()
    out[name] = {"plain_ms": a["mean_ms"], "floor_ms": b["mean_ms"], "ratio": b["mean_ms"] / a["mean_ms"], "fallback": b["floor_fallback_share"], "results": same,
                 "plain_evaluated": a["mean_evaluated"], "floor_evaluated": b["mean_evaluated"]}
    print(f"| {name} | {a['mean_ms']:.3f} | {b['mean_ms']:.3f} | {out[name]['ratio']:.3f} | {b['floor_fallback_share']:.1%} | {same} |")
(d / "summary.json").write_text(json.dumps(out, indent=1))
PY
