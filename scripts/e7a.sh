#!/usr/bin/env bash
# E7a (REPRESENTATIONS.md): BM25, dense (bge-small: exact, 1-bit + rescore, hybrid re-rank and RRF),
# static embeddings and LSI on all 8.8M MS MARCO passages, judged on DL19, DL20 and dev.
#   bash scripts/e7a.sh OUT_DIR      (each step is skipped if its output exists)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/.cargo/env"; . "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}" IR_DATASETS_HOME="${IR_DATASETS_HOME:-$HOME/se-data/ir_datasets}" CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
OUT=$1; mkdir -p "$OUT/runs" "$OUT/bm25"
python -c "import model2vec, sklearn" 2>/dev/null || pip install -q model2vec scikit-learn
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
for s in dl19 dl20 dev; do
  [ -f "$OUT/bm25/$s.trec" ] || "$SE" search --index "$DATA/idx/p2-mm-bp" --queries "$DATA/msmarco/$s.tsv" --threads 8 --k 1000 --run "$OUT/bm25/$s.trec" > /dev/null
  cp "$OUT/bm25/$s.trec" "$OUT/runs/bm25-$s.trec"
done
step() { local mark="$OUT/$1.done"; shift; [ -f "$mark" ] || { "$@" && touch "$mark"; }; }
step bge-encode python -I python/e7.py encode bge "$OUT"
step bge-exact python -I python/e7.py search bge "$OUT"
step bge-binary python -I python/e7.py binary bge "$OUT"
step bge-hybrid python -I python/e7.py hybrid bge "$OUT" "$OUT/bm25"
step static-encode python -I python/e7.py encode static "$OUT"
step static-exact python -I python/e7.py search static "$OUT"
rm -f "$OUT"/static-[0-9]*.npy
step lsi-encode python -I python/e7.py encode lsi "$OUT"
step lsi-exact python -I python/e7.py search lsi "$OUT"
rm -f "$OUT"/lsi-[0-9]*.npy
for f in "$OUT"/runs/*.trec; do
  b=$(basename "$f" .trec); s=${b##*-}; rel=2; [ "$s" = dev ] && rel=1
  [ -f "$OUT/runs/$b.quality.json" ] || python -I python/score.py "$f" "$DATA/msmarco/$s.qrels" --rel $rel > "$OUT/runs/$b.quality.json"
done
python3 - "$OUT" <<'PY' | tee "$OUT/summary.md"
import json, sys
from pathlib import Path
d = Path(sys.argv[1]); rows = {}
for f in sorted((d / "runs").glob("*.quality.json")):
    b = f.name[:-len(".quality.json")]; m, s = b.rsplit("-", 1)
    rows.setdefault(m, {})[s] = json.loads(f.read_text())
print("| Method | DL19 nDCG@10 | DL20 nDCG@10 | dev MRR@10 | DL19 R@1000 |\n|---|---:|---:|---:|---:|")
for m, r in rows.items():
    g = lambda s, k: r.get(s, {}).get(k, float("nan"))
    print(f"| {m} | {g('dl19','nDCG@10'):.4f} | {g('dl20','nDCG@10'):.4f} | {g('dev','MRR@10'):.4f} | {g('dl19','R@1000'):.3f} |")
for e in sorted(d.glob("*-encode.jsonl")):
    rs = [json.loads(l) for l in e.read_text().splitlines()]
    print(f"\n{e.name}: {sum(x['pages'] for x in rs) / sum(x['seconds'] for x in rs):.0f} pages/s over {sum(x['pages'] for x in rs):,} pages")
PY
