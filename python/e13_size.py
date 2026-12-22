"""E13c sizing on unlabeled FineWeb pages (E13.md): stored bytes/page of W192's prefix + an index-time evidence span of
m tokens from tokens 193-480, for m = 16 and 24, Huffman-coded with the frozen E12a codebook, in the Rust store's
layout (12-byte group records per 128 pages, u16 offsets, u8 prefix count + u8 evidence count, one byte-padded payload).
Same pages and split as E12a; document frequencies from the training pages only.
  python e13_size.py PARQUET CODEBOOK OUT.json"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from transformers import AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402
from e12a import load_pages  # noqa: E402
import e13  # noqa: E402

parquet, cbfile, out = sys.argv[1], sys.argv[2], sys.argv[3]
lens = np.frombuffer(open(cbfile, "rb").read(), dtype=np.uint8).astype(np.int64)
tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
ids_, texts = load_pages(parquet, 100_000)
held = [int(hashlib.sha1(i.encode()).hexdigest(), 16) % 5 == 0 for i in ids_]
df, n_train = {}, 0
toks = []
for i in range(0, len(texts), 1024):
    enc = tok([t[:12000] for t in texts[i:i + 1024]], add_special_tokens=False)["input_ids"]
    toks += [e[:480] for e in enc]
for t, h, ids in zip(texts, held, toks):
    if h:
        continue
    n_train += 1
    for s in {x for w in e13.lex_tokens(t[:12000]) if w not in e13.STOP for x in [e13.STEM.stemWord(w)]}:
        df[s] = df.get(s, 0) + 1
META = 12 / 128 + 2 + 2  # group records, u16 offsets, two u8 counts
res = {"heldout_pages": sum(held), "train_pages_for_df": n_train}
for m in (0, 16, 24):
    total, with_ev, ev_tokens = 0, 0, 0
    for h, ids in zip(held, toks):
        if not h:
            continue
        head = ids[:192]
        ev = []
        if m:
            pieces = tok.convert_ids_to_tokens(ids)
            ab = e13.index_span(pieces, ids, df, n_train, m)
            if ab:
                ev = ids[ab[0]:ab[1]]
        bits = int(lens[head].sum() + (lens[ev].sum() if ev else 0))
        total += (bits + 7) // 8 + META
        with_ev += bool(ev); ev_tokens += len(ev)
    nh = res["heldout_pages"]
    res[f"m{m}"] = {"bytes_per_page": total / nh + 30522 / 104_938_071 + 64 / 104_938_071, "pages_with_evidence": with_ev / nh,
                    "mean_evidence_tokens": ev_tokens / max(1, with_ev)}
    print(m, json.dumps(res[f"m{m}"]), flush=True)
Path(out).write_text(json.dumps(res, indent=1))
