"""E14 (fourth review, section 10): order-1 context Huffman for stored judge prefixes, measured as real bytes with an
exact round trip, against E12a's static Huffman on the same pages and split.

Contexts: page start, each of the 63 most frequent preceding tokens (training pages), and one OTHER context.
P(t | c) = (count(c, t) + alpha * P_global(t)) / (count(c) + alpha), alpha = 128, P_global = training counts + 1.
Each context gets its own canonical Huffman code (integer pseudo-counts, lengths capped at 28 bits); pages are coded
independently, the context reset at each page start. Persistent cost: 65 code-length tables (65 x 30,522 bytes per
store), plus E12a's per-page metadata (u8/u16 count, 128-page directory, header).
  python e14.py PARQUET OUT.json LENGTHS...
"""
import hashlib
import heapq
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from transformers import AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402
from e12a import load_pages  # noqa: E402

import os
ALPHA, CAP, SHARD = 128, 28, 104_938_071
NCTX = int(os.environ.get("E14_CONTEXTS", 63))  # most frequent preceding tokens with their own context


def lengths_from(freq):
    """Huffman code lengths (parent-array build, deterministic), capped at CAP bits by halving the counts."""
    f = [max(1, int(x)) for x in freq]
    while True:
        n = len(f)
        heap = [(c, i) for i, c in enumerate(f)]
        heapq.heapify(heap)
        parent = [-1] * (2 * n - 1)
        nxt = n
        while len(heap) > 1:
            a, i = heapq.heappop(heap); b, j = heapq.heappop(heap)
            parent[i] = parent[j] = nxt
            heapq.heappush(heap, (a + b, nxt)); nxt += 1
        depth = [0] * (2 * n - 1)
        for v in range(nxt - 2, -1, -1):
            depth[v] = depth[parent[v]] + 1
        L = depth[:n]
        if max(L) <= CAP:
            return L
        f = [max(1, c // 2) for c in f]


def canonical(L):
    order = sorted(range(len(L)), key=lambda s: (L[s], s))
    codes, code, prev = [0] * len(L), 0, 0
    for s in order:
        code <<= (L[s] - prev); codes[s] = code; code += 1; prev = L[s]
    maxlen = max(L)
    count = [0] * (maxlen + 2)
    for s in order:
        count[L[s]] += 1
    first, offset, c, o = [0] * (maxlen + 2), [0] * (maxlen + 2), 0, 0
    for l in range(1, maxlen + 1):
        first[l], offset[l] = c, o
        c = (c + count[l]) << 1; o += count[l]
    return codes, order, count, first, offset


def main():
    parquet, out = sys.argv[1], sys.argv[2]
    lengths = [int(x) for x in sys.argv[3:]] or [192, 256]
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    V = tok.vocab_size
    ids, texts = load_pages(parquet, 100_000)
    held = [int(hashlib.sha1(i.encode()).hexdigest(), 16) % 5 == 0 for i in ids]
    import os
    if os.environ.get("E14_INDEPENDENT"):  # evaluate on rows START..START+99,999 instead of the held-out split
        start = int(os.environ["E14_INDEPENDENT"]) if os.environ["E14_INDEPENDENT"].isdigit() and int(os.environ["E14_INDEPENDENT"]) >= 100_000 else 100_000
        ids2, texts2 = load_pages(parquet, start + 100_000)
        ids = [i for i, h in zip(ids, held) if not h] + ids2[start:]
        texts = [t for t, h in zip(texts, held) if not h] + texts2[start:]
        held = [False] * (len(ids) - 100_000) + [True] * 100_000
    allt = []
    for i in range(0, len(texts), 1024):
        allt += [e[:max(lengths)] for e in tok([t[:12000] for t in texts[i:i + 1024]], add_special_tokens=False)["input_ids"]]
    res = {}
    for L in lengths:
        train = [t[:L] for t, h in zip(allt, held) if not h]
        test = [t[:L] for t, h in zip(allt, held) if h]
        g = Counter(x for t in train for x in t)
        G = sum(g.values()) + V
        pg = np.array([(g.get(s, 0) + 1) / G for s in range(V)])
        prevc = Counter(p for t in train for p in t[:-1])
        top = [s for s, _ in prevc.most_common(NCTX)]
        cid = {s: i + 2 for i, s in enumerate(top)}  # 0 = page start, 1 = OTHER
        ctx_of = lambda prev: 0 if prev is None else cid.get(prev, 1)
        cc = [Counter() for _ in range(NCTX + 2)]
        for t in train:
            prev = None
            for x in t:
                cc[ctx_of(prev)][x] += 1; prev = x
        codes = []
        for c in range(NCTX + 2):
            n = sum(cc[c].values())
            p = (np.array([cc[c].get(s, 0) for s in range(V)]) + ALPHA * pg) / (n + ALPHA)
            Lc = lengths_from(np.maximum(1, np.round(p * 2 ** 24)))
            codes.append((Lc,) + canonical(Lc))
        if os.environ.get("E14_SAVE_MODEL"):  # the frozen context model, for se prefix-build --context-model
            import struct
            with open(os.environ["E14_SAVE_MODEL"], "wb") as fm:
                fm.write(b"SECM" + struct.pack("<II", NCTX + 2, V) + struct.pack(f"<{NCTX}H", *top))
                for c in range(NCTX + 2):
                    fm.write(bytes(codes[c][0]))
            if os.environ.get("E14_SAVE_ONLY"):
                print("saved", os.environ["E14_SAVE_MODEL"], flush=True)
                return
        static = lengths_from([g.get(s, 0) + 1 for s in range(V)])
        len_bytes = 1 if L <= 255 else 2
        meta = 12 / 128 + 2 + len_bytes
        tot_ctx = tot_static = 0
        ok = True
        for t in test:
            prev, bits, sbits = None, [], 0
            for x in t:
                Lc, cd = codes[ctx_of(prev)][0], codes[ctx_of(prev)][1]
                bits.append(format(cd[x], f"0{Lc[x]}b")); sbits += static[x]; prev = x
            s = "".join(bits)
            tot_ctx += (len(s) + 7) // 8; tot_static += (sbits + 7) // 8
            # exact round trip
            dec, prev, pos = [], None, 0
            while len(dec) < len(t):
                Lc, cd, order, count, first, offset = codes[ctx_of(prev)]
                code, l = 0, 0
                while True:
                    code = (code << 1) | (s[pos] == "1"); pos += 1; l += 1
                    if code - first[l] < count[l]:
                        sym = order[offset[l] + code - first[l]]; break
                dec.append(sym); prev = sym
            ok &= dec == t
        nh = len(test)
        tables = (NCTX + 2) * V
        res[L] = {"pages": nh, "static_bytes_per_page": tot_static / nh + meta + (V + 64) / SHARD,
                  "context_bytes_per_page": tot_ctx / nh + meta + (tables + 64) / SHARD,
                  "context_tables_bytes": tables, "exact": ok}
        res[L]["reduction"] = 1 - res[L]["context_bytes_per_page"] / res[L]["static_bytes_per_page"]
        print(L, json.dumps(res[L]), flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
