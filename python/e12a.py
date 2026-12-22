"""E12a (E12.md): how small W192's stored prefixes can be, losslessly, with random access per page.

usage: e12a.py PARQUET OUT_DIR [N_PAGES]

Writes OUT_DIR/{a.bin,b.bin}: the held-out pages in format A (variable-length uint16) and B (static canonical
Huffman), each with a 128-page group directory, and OUT_DIR/summary.{json,md}. Every page is decoded back from its
file and compared with the original token ids.
"""

import hashlib
import heapq
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from transformers import AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402

import os
PREFIX = int(os.environ.get("E12A_PREFIX", 192))  # other lengths for the Case B cost check
GROUP, CHARS, SHARD_PAGES = 128, 12000, 104_938_071
LEN_BYTES = 1 if PREFIX <= 255 else 2
HEADER = 64


def load_pages(path, n):
    pf = pq.ParquetFile(path)
    ids, texts = [], []
    for b in pf.iter_batches(batch_size=4096, columns=["id", "text"]):
        for i, t in zip(b.column("id").to_pylist(), b.column("text").to_pylist()):
            ids.append(i); texts.append(t)
            if len(ids) == n:
                return ids, texts
    return ids, texts


def tokenize(tok, texts):
    out = []
    for i in range(0, len(texts), 1024):
        enc = tok([t[:CHARS] for t in texts[i:i + 1024]], add_special_tokens=False)["input_ids"]
        out += [e[:PREFIX] for e in enc]
    return out


def huffman_lengths(freq):
    """Code length per symbol (all symbols have freq > 0)."""
    heap = [(f, i, (s,)) for i, (s, f) in enumerate(freq.items())]
    heapq.heapify(heap)
    depth = {s: 0 for s in freq}
    n = len(heap)
    while len(heap) > 1:
        f1, _, a = heapq.heappop(heap)
        f2, _, b = heapq.heappop(heap)
        for s in a + b:
            depth[s] += 1
        n += 1
        heapq.heappush(heap, (f1 + f2, n, a + b))
    return depth


def canonical(lengths):
    order = sorted(lengths, key=lambda s: (lengths[s], s))
    codes, code, prev = {}, 0, 0
    for s in order:
        L = lengths[s]
        code <<= (L - prev)
        codes[s] = (code, L)
        code += 1
        prev = L
    maxlen = max(lengths.values())
    count = [0] * (maxlen + 1)
    for s in order:
        count[lengths[s]] += 1
    first, offset, c, o = [0] * (maxlen + 2), [0] * (maxlen + 2), 0, 0
    for L in range(1, maxlen + 1):
        first[L], offset[L] = c, o
        c = (c + count[L]) << 1
        o += count[L]
    return codes, order, count, first, offset, maxlen


def directory_bytes(sizes):
    """128-page groups: u64 absolute offset + u8 flag + per page u16 (u32 if the group's payload > 65,535)."""
    total, overflow = 0, 0
    for g in range(0, len(sizes), GROUP):
        part = sizes[g:g + GROUP]
        wide = sum(part) > 65535
        overflow += wide
        total += 8 + 1 + len(part) * (4 if wide else 2)
    return total, overflow


def write_file(path, payloads, codebook=b"", lengths=None):
    sizes = [len(p) for p in payloads]
    dbytes, overflow = directory_bytes(sizes)
    with open(path, "wb") as f:
        f.write(b"SEPX" + struct.pack("<IIII", len(payloads), GROUP, len(codebook), 1 if lengths is not None else 0).ljust(HEADER - 4, b"\0"))
        f.write(codebook)
        for g in range(0, len(payloads), GROUP):  # directory
            part = sizes[g:g + GROUP]
            wide = sum(part) > 65535
            f.write(struct.pack("<QB", sum(sizes[:g]), wide))
            rel = np.cumsum([0] + part[:-1])
            f.write(np.array(rel, dtype="<u4" if wide else "<u2").tobytes())
        if lengths is not None:
            f.write(np.array(lengths, dtype="<u1" if LEN_BYTES == 1 else "<u2").tobytes())
        for p in payloads:
            f.write(p)
    return Path(path).stat().st_size, overflow, len(codebook)


def main():
    parquet, out = sys.argv[1], Path(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 100_000
    out.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    V = tok.vocab_size
    ids, texts = load_pages(parquet, n)
    toks = tokenize(tok, texts)
    held = [int(hashlib.sha1(i.encode()).hexdigest(), 16) % 5 == 0 for i in ids]
    train = [t for t, h in zip(toks, held) if not h]
    test = [t for t, h in zip(toks, held) if h]
    lens = np.array([len(t) for t in toks])
    assert all(0 <= x < V for t in toks for x in t) and V < 65536
    cnt = Counter(x for t in train for x in t)
    N = sum(cnt.values())
    h0 = -sum(c / N * math.log2(c / N) for c in cnt.values())
    freq = {s: cnt.get(s, 0) + 1 for s in range(V)}  # +1 smoothing over the whole vocabulary
    F = sum(freq.values())
    test_tokens = sum(len(t) for t in test)
    xent = -sum(math.log2(freq[x] / F) for t in test for x in t) / test_tokens
    # A: variable-length uint16
    pa = [np.array(t, dtype="<u2").tobytes() for t in test]
    size_a, ovf_a, _ = write_file(out / "a.bin", pa)
    raw = (out / "a.bin").read_bytes()
    # B: canonical Huffman
    lengths = huffman_lengths(freq)
    codes, order, count, first, offset, maxlen = canonical(lengths)
    pb = []
    for t in test:
        bits = "".join(format(codes[x][0], f"0{codes[x][1]}b") for x in t)
        pad = (-len(bits)) % 8
        pb.append(int(bits + "0" * pad, 2).to_bytes((len(bits) + pad) // 8, "big") if bits else b"")
    codebook = bytes(lengths[s] for s in range(V))
    assert maxlen < 256
    size_b, ovf_b, cb = write_file(out / "b.bin", pb, codebook, [len(t) for t in test])
    # exact round trip from the files
    def read_dir(buf, npages, cbl, has_len):
        pos = HEADER + cbl
        offs, gstarts = [], []
        for g in range(0, npages, GROUP):
            m = min(GROUP, npages - g)
            base, wide = struct.unpack_from("<QB", buf, pos); pos += 9
            w = 4 if wide else 2
            rel = np.frombuffer(buf, dtype="<u4" if wide else "<u2", count=m, offset=pos); pos += m * w
            offs += [base + int(r) for r in rel]
        lens_ = list(np.frombuffer(buf, dtype="<u1" if LEN_BYTES == 1 else "<u2", count=npages, offset=pos)) if has_len else None
        if has_len:
            pos += npages * LEN_BYTES
        return offs, lens_, pos
    offs, _, data = read_dir(raw, len(test), 0, False)
    ends = offs[1:] + [len(raw) - data]
    ok_a = all(list(np.frombuffer(raw, dtype="<u2", count=(e - o) // 2, offset=data + o)) == t for o, e, t in zip(offs, ends, test))
    rb = (out / "b.bin").read_bytes()
    offs, plen, data = read_dir(rb, len(test), V, True)
    ends = offs[1:] + [len(rb) - data]
    ok_b = True
    for o, e, L, t in zip(offs, ends, plen, test):
        bits = "".join(format(b, "08b") for b in rb[data + o:data + e])
        dec, code, cl, i = [], 0, 0, 0
        while len(dec) < L:
            code = (code << 1) | (bits[i] == "1"); i += 1; cl += 1
            if code - first[cl] < count[cl]:
                dec.append(order[offset[cl] + code - first[cl]]); code = cl = 0
        if dec != t:
            ok_b = False
            break
    npg = len(test)
    per = lambda size, cbl: (size - cbl) / npg + cbl / SHARD_PAGES
    res = {
        "pages": len(toks), "train_pages": len(train), "heldout_pages": npg, "vocab": V,
        "length": {"mean": float(lens.mean()), "median": float(np.median(lens)), "p90": float(np.percentile(lens, 90)),
                   "p95": float(np.percentile(lens, 95)), "p99": float(np.percentile(lens, 99)), "share_under_192": float((lens < PREFIX).mean()),
                   "heldout_mean": test_tokens / npg},
        "entropy_bits_per_token_train": h0, "heldout_cross_entropy_bits_per_token": xent,
        "A": {"file_bytes": size_a, "bytes_per_page_file": size_a / npg, "bytes_per_page": per(size_a, 0), "overflow_groups": ovf_a, "exact": ok_a},
        "B": {"file_bytes": size_b, "bytes_per_page_file": size_b / npg, "bytes_per_page": per(size_b, cb), "codebook_bytes": cb,
              "overflow_groups": ovf_b, "max_code_bits": maxlen, "payload_bits_per_token": sum(len(p) for p in pb) * 8 / test_tokens, "exact": ok_b},
        "ideal_static_coder_bytes_per_page_estimate": xent * test_tokens / 8 / npg + (per(size_b, cb) - sum(len(p) for p in pb) / npg),
    }
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
