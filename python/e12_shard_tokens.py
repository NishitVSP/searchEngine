"""E12c: one shard's W192 token sequences, in the shard index's internal doc order, as a SETK file.

usage: fineweb_stream.py ... | e12_shard_tokens.py DOCS_BIN OUT.setk
DOCS_BIN is the shard index's docs.bin (one u64 external id per internal doc). Pages are read as JSONL {"id", "text"}
and tokenized exactly as W judges them: tok(text[:12000], add_special_tokens=False)["input_ids"][:192].
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from transformers import AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402

tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
ext = np.fromfile(sys.argv[1], dtype="<u8")
pos = {int(e): i for i, e in enumerate(ext)}
seqs = [None] * len(ext)
batch, ids = [], []


def flush():
    for i, e in zip(ids, tok(batch, add_special_tokens=False)["input_ids"]):
        seqs[pos[i]] = np.asarray(e[:192], dtype="<u2")
    batch.clear(); ids.clear()


n = 0
for line in sys.stdin.buffer:
    r = json.loads(line)
    if r["id"] in pos:
        ids.append(r["id"]); batch.append(r["text"][:12000])
        if len(batch) == 2048:
            flush()
    n += 1
flush()
import os
missing = sum(s is None for s in seqs)
if os.environ.get("ALLOW_MISSING") == "1":  # smoke runs stream a limited number of pages
    seqs = [s if s is not None else np.zeros(0, dtype="<u2") for s in seqs]
else:
    assert missing == 0, f"{missing} index pages have no text"
with open(sys.argv[2], "wb") as f:
    f.write(b"SETK" + struct.pack("<I", len(seqs)))
    for s in seqs:
        f.write(bytes([len(s)]) + s.tobytes())
print(json.dumps({"streamed": n, "missing": missing, "pages": len(seqs), "tokens": int(sum(len(s) for s in seqs))}))
