"""E7a (REPRESENTATIONS.md): other page representations on MS MARCO passages (8.8M), judged on
TREC DL19, DL20 and MS MARCO dev.

usage:
  e7.py encode  {bge|static|lsi} OUT        pages -> OUT/<model>-<chunk>.npy (float16, unit length;
                                             resumable per chunk) and queries -> OUT/<model>-q-<set>.npy
  e7.py search  {bge|static|lsi} OUT        exact top 1,000 -> OUT/runs/<model>-exact-<set>.trec
  e7.py binary  bge OUT                     1-bit codes, top 1,000 re-scored with the vectors
  e7.py hybrid  bge OUT BM25_DIR            re-rank BM25's top 1,000 (BM25_DIR/<set>.trec): dense, RRF
Queries: QDIR/{dl19,dl20,dev}.tsv (env QDIR, default ~/se-data/msmarco).
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

N = 8_841_823
CHUNK = 1_000_000
SETS = ("dl19", "dl20", "dev")
QDIR = Path(os.environ.get("QDIR", Path.home() / "se-data" / "msmarco"))
BGE = "BAAI/bge-small-en-v1.5"
BGE_QUERY = "Represent this sentence for searching relevant passages: "
STATIC = "minishlab/potion-retrieval-32M"


def passages(lo, hi):
    import ir_datasets
    for d in ir_datasets.load("msmarco-passage").docs_iter()[lo:hi]:
        yield d.text


def queries(s):
    out = []
    for line in open(QDIR / f"{s}.tsv", encoding="utf-8"):
        if "\t" in line:
            qid, text = line.rstrip("\n").split("\t", 1)
            out.append((qid, text))
    return out


def unit(x):
    x = np.asarray(x, dtype=np.float32)
    return (x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)).astype(np.float16)


class Bge:
    def __init__(self):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(BGE)
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"  # float16 on the GPU, float32 on a CPU
        dtype = torch.float16 if self.dev == "cuda" else torch.float32
        self.model = AutoModel.from_pretrained(BGE, dtype=dtype).to(self.dev).eval()

    def encode(self, texts, query=False, budget=32768, max_length=256):
        torch = self.torch
        if query:
            texts = [BGE_QUERY + t for t in texts]
        lens = [len(x) for x in self.tok(texts, truncation=True, max_length=max_length)["input_ids"]]
        order = sorted(range(len(texts)), key=lambda i: lens[i])
        out = np.zeros((len(texts), 384), dtype=np.float16)
        i = 0
        with torch.inference_mode():
            while i < len(order):
                j, longest = i, 0
                while j < len(order) and max(longest, lens[order[j]]) * (j - i + 1) <= budget:
                    longest = max(longest, lens[order[j]])
                    j += 1
                j = max(j, i + 1)
                idx = order[i:j]
                enc = self.tok([texts[k] for k in idx], truncation=True, max_length=max_length, padding=True, return_tensors="pt")
                h = self.model(**{k: v.to(self.dev) for k, v in enc.items()}).last_hidden_state[:, 0]
                h = torch.nn.functional.normalize(h.float(), dim=-1).half().cpu().numpy()
                out[idx] = h
                i = j
        return out


class Static:
    def __init__(self):
        from model2vec import StaticModel
        self.model = StaticModel.from_pretrained(STATIC)

    def encode(self, texts, query=False):
        return unit(self.model.encode(texts, batch_size=4096))


class Lsi:
    """TF-IDF over hashed words (2^20 buckets), truncated SVD to 128 dimensions, fitted on 500K pages."""

    def __init__(self, out):
        import pickle
        from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
        from sklearn.decomposition import TruncatedSVD
        self.hv = HashingVectorizer(n_features=2 ** 20, alternate_sign=False, norm=None, stop_words="english")
        path = Path(out) / "lsi-model.pkl"
        if path.exists():
            self.tfidf, self.svd = pickle.loads(path.read_bytes())
            return
        sample = [t for i, t in enumerate(passages(0, N)) if i % 18 == 0][:500_000]
        x = self.hv.transform(sample)
        self.tfidf = TfidfTransformer(sublinear_tf=True).fit(x)
        self.svd = TruncatedSVD(n_components=128, algorithm="randomized", n_iter=5, random_state=7).fit(self.tfidf.transform(x))
        path.write_bytes(pickle.dumps((self.tfidf, self.svd)))

    def encode(self, texts, query=False):
        return unit(self.svd.transform(self.tfidf.transform(self.hv.transform(texts))))


def model_of(name, out):
    return {"bge": Bge, "static": Static}[name]() if name != "lsi" else Lsi(out)


def encode(name, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    m = model_of(name, out)
    log = open(out / f"{name}-encode.jsonl", "a")
    for c in range((N + CHUNK - 1) // CHUNK):
        f = out / f"{name}-{c}.npy"
        if f.exists():
            continue
        lo, hi = c * CHUNK, min(N, (c + 1) * CHUNK)
        texts = list(passages(lo, hi))
        t = time.time()
        v = np.concatenate([m.encode(texts[i:i + 65536]) for i in range(0, len(texts), 65536)])
        dt = time.time() - t
        np.save(f.with_suffix(".tmp.npy"), v)
        os.replace(f.with_suffix(".tmp.npy"), f)
        log.write(json.dumps({"chunk": c, "pages": hi - lo, "seconds": dt, "pages_per_s": (hi - lo) / dt}) + "\n")
        log.flush()
        print(f"{name} chunk {c}: {(hi - lo) / dt:.0f} pages/s", flush=True)
    for s in SETS:
        q = queries(s)
        np.save(out / f"{name}-q-{s}.npy", m.encode([t for _, t in q], query=True))


def chunks(name, out):
    return [np.load(Path(out) / f"{name}-{c}.npy", mmap_mode="r") for c in range((N + CHUNK - 1) // CHUNK)]


def topk(name, out, q, k=1000, binary=False):
    """Exact top k by dot product over all chunks on the GPU; with binary, over sign codes (Hamming)."""
    import torch
    ids = np.zeros((len(q), 0), dtype=np.int64)
    sc = np.zeros((len(q), 0), dtype=np.float32)
    qt = torch.from_numpy(np.ascontiguousarray(q)).cuda()
    if binary:
        qt = torch.where(qt >= 0, 1.0, -1.0).half()
    base = 0
    for v in chunks(name, out):
        d = torch.from_numpy(np.ascontiguousarray(v)).cuda()
        if binary:
            d = torch.where(d >= 0, 1.0, -1.0).half()
        bi, bs = [], []
        for i in range(0, len(q), 256):
            s = qt[i:i + 256] @ d.T
            t = torch.topk(s.float(), k, dim=1)
            bi.append(t.indices.cpu().numpy() + base)
            bs.append(t.values.cpu().numpy())
        ids = np.concatenate([ids, np.concatenate(bi)], axis=1)
        sc = np.concatenate([sc, np.concatenate(bs)], axis=1)
        keep = np.argsort(-sc, axis=1, kind="stable")[:, :k]
        ids, sc = np.take_along_axis(ids, keep, 1), np.take_along_axis(sc, keep, 1)
        base += len(v)
        del d
        torch.cuda.empty_cache()
    return ids, sc


def vectors_of(cs, docids):
    return np.stack([cs[d // CHUNK][d % CHUNK] for d in docids]).astype(np.float32)


def write_run(path, qids, ids, scores, tag):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for qid, row, srow in zip(qids, ids, scores):
            for r, (d, s) in enumerate(zip(row, srow)):
                f.write(f"{qid} Q0 {int(d)} {r + 1} {float(s):.5f} {tag}\n")


def search(name, out, binary=False):
    out = Path(out)
    for s in SETS:
        qids = [qid for qid, _ in queries(s)]
        q = np.load(out / f"{name}-q-{s}.npy")
        t = time.time()
        ids, sc = topk(name, out, q, binary=binary)
        if binary:  # re-score the 1,000 binary candidates with the vectors
            cs = chunks(name, out)
            for i in range(len(qids)):
                exact = vectors_of(cs, ids[i]) @ q[i].astype(np.float32)
                o = np.argsort(-exact, kind="stable")
                ids[i], sc[i] = ids[i][o], exact[o]
        tag = f"{name}-{'binary' if binary else 'exact'}"
        write_run(out / "runs" / f"{tag}-{s}.trec", qids, ids, sc, tag)
        print(f"{tag} {s}: {len(qids)} queries in {time.time() - t:.1f} s", flush=True)


def read_run(path):
    run = {}
    for line in open(path):
        qid, _, d, r, s, _ = line.split()
        run.setdefault(qid, []).append(int(d))
    return run


def hybrid(name, out, bm25_dir):
    out = Path(out)
    cs = chunks(name, out)
    for s in SETS:
        qs = queries(s)
        q = np.load(out / f"{name}-q-{s}.npy")
        bm = read_run(Path(bm25_dir) / f"{s}.trec")
        rd, rr = {}, {}
        for i, (qid, _) in enumerate(qs):
            cand = bm.get(qid, [])
            if not cand:
                continue
            dense = vectors_of(cs, cand) @ q[i].astype(np.float32)
            order = np.argsort(-dense, kind="stable")
            rd[qid] = [(cand[j], float(dense[j])) for j in order]
            drank = {cand[j]: r for r, j in enumerate(order)}
            fused = {d: 1 / (60 + r + 1) + 1 / (60 + drank[d] + 1) for r, d in enumerate(cand)}
            rr[qid] = sorted(fused.items(), key=lambda x: -x[1])
        for tag, run in ((f"{name}-rerank", rd), (f"{name}-rrf", rr)):
            p = out / "runs" / f"{tag}-{s}.trec"
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w") as f:
                for qid, rows in run.items():
                    for r, (d, sc) in enumerate(rows):
                        f.write(f"{qid} Q0 {d} {r + 1} {sc:.6f} {tag}\n")
        print(f"hybrid {s}: done", flush=True)


if __name__ == "__main__":
    cmd, name, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if cmd == "encode":
        encode(name, out)
    elif cmd == "search":
        search(name, out)
    elif cmd == "binary":
        search(name, out, binary=True)
    elif cmd == "hybrid":
        hybrid(name, out, sys.argv[4])
    else:
        sys.exit(__doc__)
