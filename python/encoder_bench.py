"""E4b (LEARNED.md): throughput of learned sparse document encoders on one GPU.

usage: encoder_bench.py --texts passages.jsonl.zst --models M1 M2 --lengths 128 512 \
                        [--pages 2000] [--batch-tokens 8192] > out.jsonl

Texts are MS MARCO passages joined until each input fills exactly LENGTH tokens (a web page cut
at 512 tokens costs the same as any other 512 tokens). Each model runs a masked-LM forward pass,
SPLADE max pooling of log(1 + relu(logits)), and copies the non-zero terms to the CPU, which is
the whole per-page cost of indexing with it. Prints one JSON line per model and length.
"""

import argparse
import json
import subprocess
import sys
import time

import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer


def texts(path, n_chars, n):
    """n texts of at least n_chars characters, from consecutive passages."""
    out, cur = [], []
    p = subprocess.Popen(["zstd", "-dcq", path], stdout=subprocess.PIPE, text=True, encoding="utf-8")
    with p.stdout as reader:
        for line in reader:
            cur.append(json.loads(line)["text"])
            if sum(map(len, cur)) >= n_chars:
                out.append(" ".join(cur))
                cur = []
                if len(out) == n:
                    break
    p.kill()
    return out


@torch.inference_mode()
def bench(name, docs, length, batch_tokens):
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForMaskedLM.from_pretrained(name, torch_dtype=torch.float16).cuda().eval()
    params = sum(p.numel() for p in model.parameters())
    bs = max(1, batch_tokens // length)
    enc = tok(docs, max_length=length, truncation=True, padding="max_length", return_tensors="pt")
    ids, mask = enc["input_ids"], enc["attention_mask"]
    real = float(mask.sum()) / len(docs)

    def run(lo, hi):
        i, m = ids[lo:hi].cuda(non_blocking=True), mask[lo:hi].cuda(non_blocking=True)
        logits = model(input_ids=i, attention_mask=m).logits
        w = torch.log1p(torch.relu(logits)) * m.unsqueeze(-1)
        v = w.max(dim=1).values
        nz = v.nonzero()
        return nz.shape[0], nz.cpu(), v[nz[:, 0], nz[:, 1]].float().cpu()

    for lo in range(0, min(len(docs), 2 * bs), bs):  # warm-up
        run(lo, lo + bs)
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    t0, nnz = time.time(), 0
    for lo in range(0, len(docs), bs):
        nnz += run(lo, lo + bs)[0]
    torch.cuda.synchronize()
    dt = time.time() - t0
    res = {
        "model": name,
        "params_m": round(params / 1e6, 1),
        "gpu": torch.cuda.get_device_name(0),
        "length": length,
        "real_tokens": round(real, 1),
        "batch": bs,
        "pages": len(docs),
        "pages_per_s": round(len(docs) / dt, 1),
        "tokens_per_s": round(len(docs) * length / dt),
        "nonzeros_per_page": round(nnz / len(docs), 1),
        "peak_vram_mb": torch.cuda.max_memory_allocated() // 2**20,
    }
    del model
    torch.cuda.empty_cache()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--texts", required=True)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--lengths", nargs="+", type=int, default=[128, 512])
    ap.add_argument("--pages", type=int, default=2000)
    ap.add_argument("--batch-tokens", type=int, default=8192)
    a = ap.parse_args()
    for length in a.lengths:
        docs = texts(a.texts, length * 6, a.pages)
        for m in a.models:
            r = bench(m, docs, length, a.batch_tokens)
            print(json.dumps(r), flush=True)
            print(r, file=sys.stderr)


if __name__ == "__main__":
    main()
