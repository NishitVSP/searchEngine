"""E12b: the E12a pages as token files (SETK) for `se prefix-build` / `prefix-check`: same pages, split and tokenizer.

usage: e12_tokens.py PARQUET OUT_DIR [N_PAGES]   -> OUT_DIR/train.setk, OUT_DIR/heldout.setk
SETK: magic, u32 pages, then per page a u8 count and that many little-endian u16 ids.
"""
import hashlib
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e12a import load_pages, tokenize, JUDGE, JUDGE_REV  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402


def write(path, pages):
    with open(path, "wb") as f:
        f.write(b"SETK" + struct.pack("<I", len(pages)))
        for p in pages:
            f.write(bytes([len(p)]) + struct.pack(f"<{len(p)}H", *p))


ids, texts = load_pages(sys.argv[1], int(sys.argv[3]) if len(sys.argv) > 3 else 100_000)
toks = tokenize(AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV), texts)
held = [int(hashlib.sha1(i.encode()).hexdigest(), 16) % 5 == 0 for i in ids]
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
write(out / "train.setk", [t for t, h in zip(toks, held) if not h])
write(out / "heldout.setk", [t for t, h in zip(toks, held) if h])
print(sum(held), "held out,", len(toks) - sum(held), "train")
