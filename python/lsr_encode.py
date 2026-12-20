"""E4c (LEARNED.md): encode MS MARCO passages with an inference-free learned sparse model, as
JSONL for `se index --vectors`, and encode queries to match.

usage: lsr_encode.py docs MODEL PASSAGES.jsonl[.zst]|irds|irds-doc|FILE.parquet [--limit N] [--shard I/N] [--device cpu]
                       [--batch-tokens 8192] > vectors.jsonl
       lsr_encode.py queries MODEL TOPICS.tsv > encoded.tsv

Inference-free models (OpenSearch doc-v2/v3) score a query as the sum over its distinct tokens of
idf(token) * doc_weight(token). The idf is folded into the document weight here, so a query is
just its distinct tokens, each once, and rankings are unchanged. Weights are scaled by 100 and
rounded, as in Anserini's encoded corpora. PASSAGES `irds` reads MS MARCO through ir_datasets;
--shard I/N takes the I-th of N contiguous slices (one free runner each); throughput goes to stderr.
"""

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time

SCALE = 100
# Only the first 512 tokens are encoded, but the tokenizer reads the whole text first. Cutting the
# text to 12,000 characters left the first 512 tokens unchanged for all of 20,000 MS MARCO documents
# (mean 6,825 characters) and made tokenizing 3.2x faster; no MS MARCO passage is this long.
CHAR_CAP = 12_000


def load(model_name):
    from huggingface_hub import hf_hub_download
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_name)
    idf = json.load(open(hf_hub_download(model_name, "idf.json")))
    return tok, idf


MSMARCO_PASSAGES = 8_841_823


MSMARCO_DOCS = 3_213_835


def passages(path, limit, shard, id_offset=0):
    """(id, text) of one contiguous slice of a corpus.

    irds      MS MARCO passages (ir_datasets)
    irds-doc  MS MARCO documents: title + body, id = the number in "D1234"
    *.parquet a FineWeb file: url + text, id = row (as fineweb_stream.py numbers file 0)
    else      JSONL[.zst] with id and text
    """
    i, n = shard
    if path in ("irds", "irds-doc"):
        import ir_datasets
        total = MSMARCO_PASSAGES if path == "irds" else MSMARCO_DOCS
    elif path.endswith(".parquet"):
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(path, pre_buffer=False, buffer_size=1 << 22)
        total = pf.metadata.num_rows
    else:
        total = MSMARCO_PASSAGES
    lo, hi = total * i // n, total * (i + 1) // n
    if limit:
        hi = min(hi, lo + limit)
    if path == "irds":
        for d in ir_datasets.load("msmarco-passage").docs_iter()[lo:hi]:
            yield int(d.doc_id), d.text
        return
    if path == "irds-doc":
        for d in ir_datasets.load("msmarco-document").docs_iter()[lo:hi]:
            yield int(d.doc_id.lstrip("D")), f"{d.title}\n{d.body}"
        return
    if path.endswith(".parquet"):
        row = 0
        for batch in pf.iter_batches(batch_size=4_000, columns=["text"], use_threads=False):
            for text in batch.column("text").to_pylist():
                if row >= hi:
                    return
                if row >= lo:
                    yield row + id_offset, text
                row += 1
        return
    cmd = ["zstd", "-dcq", path] if path.endswith(".zst") else ["cat", path]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    for k, line in enumerate(p.stdout):
        if k < lo:
            continue
        if k >= hi:
            break
        d = json.loads(line)
        yield int(d["id"]), d["text"]
    p.kill()


def docs(a):
    import torch
    from transformers import AutoModelForMaskedLM

    tok, idf = load(a.model)
    vocab = tok.convert_ids_to_tokens(list(range(tok.vocab_size)))
    dev = torch.device(a.device)
    if a.device == "cpu":
        torch.set_num_threads(os.cpu_count() or 4)
    idf_vec = torch.tensor([float(idf.get(t, 0.0)) for t in vocab]).to(dev)
    for i in tok.all_special_ids:
        idf_vec[i] = 0.0
    dtype = torch.float16 if a.device == "cuda" else torch.float32
    model = AutoModelForMaskedLM.from_pretrained(a.model, torch_dtype=dtype).to(dev).eval()
    out = sys.stdout

    @torch.inference_mode()
    def encode(part, enc):
        ids, mask = enc["input_ids"].to(dev), enc["attention_mask"].to(dev)
        logits = model(input_ids=ids, attention_mask=mask).logits
        logits.masked_fill_(mask.unsqueeze(-1) == 0, 0)
        v = torch.log1p(torch.relu(logits.max(dim=1).values.float())) * idf_vec
        q = torch.round(v * SCALE)
        nz = q.nonzero()
        vals = q[nz[:, 0], nz[:, 1]].int().cpu().tolist()
        rows, cols = nz[:, 0].cpu().tolist(), nz[:, 1].cpu().tolist()
        vecs = [{} for _ in part]
        for r, c, w in zip(rows, cols, vals):
            vecs[r][vocab[c]] = w
        for (pid, _), vec in zip(part, vecs):
            out.write(json.dumps({"id": pid, "vector": vec}, ensure_ascii=False) + "\n")

    def tokenize(part):
        return tok([t for _, t in part], max_length=512, truncation=True, padding=True, return_tensors="pt")

    def produce(q):
        # Reading and tokenizing run in this thread, ahead of the GPU (the tokenizer releases the GIL).
        def split(buf):
            # sort by length and cap tokens per batch (the vocabulary logits are tokens x 30,522)
            lens = [min(512, len(x)) for x in tok([t for _, t in buf], add_special_tokens=True)["input_ids"]]
            order = sorted(range(len(buf)), key=lambda i: lens[i])
            part, longest = [], 0
            for i in order:
                longest = max(longest, lens[i])
                if part and longest * (len(part) + 1) > a.batch_tokens:
                    q.put((part, tokenize(part)))
                    part, longest = [], lens[i]
                part.append(buf[i])
            if part:
                q.put((part, tokenize(part)))
            q.put(len(buf))

        try:
            buf = []
            for pid, text in passages(a.input, a.limit, a.shard, a.id_offset):
                buf.append((pid, text[:CHAR_CAP]))
                if len(buf) == 8192:
                    split(buf)
                    buf = []
            if buf:
                split(buf)
            q.put(None)
        except BaseException as e:
            q.put(e)

    q = queue.Queue(maxsize=256)
    threading.Thread(target=produce, args=(q,), daemon=True).start()
    n, t0 = 0, time.time()
    while (item := q.get()) is not None:
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, int):
            n += item
            print(f"encoded {n} passages, {n / (time.time() - t0):.1f}/s", file=sys.stderr, flush=True)
        else:
            encode(*item)
    out.flush()
    dt = time.time() - t0
    print(json.dumps({"model": a.model, "device": a.device, "passages": n, "seconds": round(dt, 1),
                      "passages_per_s": round(n / dt, 1)}), file=sys.stderr)


def queries(a):
    tok, _ = load(a.model)
    special = set(tok.all_special_tokens)
    with open(a.input, encoding="utf-8") as f:
        for line in f:
            if "\t" not in line:
                continue
            qid, text = line.rstrip("\n").split("\t", 1)
            seen, toks = set(), []
            for t in tok.tokenize(text):
                if t not in special and t not in seen:
                    seen.add(t)
                    toks.append(t)
            print(f"{qid}\t{' '.join(toks)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["docs", "queries"])
    ap.add_argument("model")
    ap.add_argument("input")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch-tokens", type=int, default=8192)
    ap.add_argument("--shard", default="0/1", help="I/N: the I-th of N contiguous slices")
    ap.add_argument("--id-offset", type=int, default=0, help="added to parquet row ids (several files)")
    ap.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    a = ap.parse_args()
    a.shard = tuple(int(x) for x in a.shard.split("/"))
    try:
        docs(a) if a.mode == "docs" else queries(a)
    except BrokenPipeError:
        pass


if __name__ == "__main__":
    main()
