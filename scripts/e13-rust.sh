#!/usr/bin/env bash
# E13g in Rust: (1) the 255-context store of a 100k-page FineWeb sample (rows 200k-300k of file 000_00000, 240 tokens)
# built, checked exact and timed; (2) query-time lead+evidence selection on the frozen DL19/DL20 document candidates,
# compared pair by pair with python/e13.lead_plus_evidence, and timed. Outputs: runs/phase13-e13/rust/.
#   bash scripts/e13-rust.sh FINEWEB_PARQUET E13_DOC_EXPORT_DIR WORK_DIR
set -euo pipefail
cd "$(dirname "$0")/.."
PQ=$1; X=$2; O=$3; SE=${SE:-$HOME/se-target/release/se}; R=runs/phase13-e13/rust
TOK="cross-encoder/ms-marco-MiniLM-L6-v2@fbf9045f293a58fa68636213c5e0cb8a2de5d45e"
CM=runs/phase13-e13/context-model-255.bin
mkdir -p "$O" "$R"
sha256sum "$CM" | tee "$R/context-model.sha256"
# (1) store on the third FineWeb sample
python - "$PQ" "$O/third240.setk" <<'PY'
import struct, sys
sys.path.insert(0, "python")
from e12a import load_pages
from e10_models import JUDGE, JUDGE_REV
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
_, texts = load_pages(sys.argv[1], 300_000)
texts = texts[200_000:]
with open(sys.argv[2], "wb") as f:
    f.write(b"SETK" + struct.pack("<I", len(texts)))
    for i in range(0, len(texts), 2048):
        for e in tok([t[:12000] for t in texts[i:i + 2048]], add_special_tokens=False)["input_ids"]:
            e = e[:240]; f.write(bytes([len(e)]) + struct.pack(f"<{len(e)}H", *e))
PY
"$SE" prefix-build --context-model "$CM" --tokens "$O/third240.setk" --out "$O/third240.sepx" --tokenizer "$TOK" --max-tokens 240 > "$R/store-build.json"
"$SE" prefix-check --store "$O/third240.sepx" --tokens "$O/third240.setk" > "$R/store-check.json"
"$SE" prefix-bench --store "$O/third240.sepx" --k 160 --requests 5000 > "$R/store-bench.json"
# (2) selection on the document candidates
python python/e13_rust_check.py "$X" "$O/doc"
"$SE" prefix-build --context-model "$CM" --tokens "$O/doc/pages.setk" --out "$O/doc/pages.sepx" --tokenizer "$TOK" --max-tokens 240 > /dev/null
"$SE" prefix-check --store "$O/doc/pages.sepx" --tokens "$O/doc/pages.setk" > "$R/doc-store-check.json"
for rep in 1 2 3 4 5; do
  "$SE" e13-select --store "$O/doc/pages.sepx" --vocab "$O/doc/vocab.txt" --qterms "$O/doc/qterms.jsonl" --requests "$O/doc/requests.tsv" --out "$O/doc/rust.txt"
done > "$R/select-timing.jsonl"
python python/e13_rust_check.py --compare "$O/doc" "$O/doc/rust.txt" > "$R/select-compare.json"
cat "$R"/*.json "$R/select-timing.jsonl"
