"""E7f (REPRESENTATIONS.md): BM25 and the hybrid on MS MARCO v2 passages (138M), TREC DL 2021 and 2022.

A v2 passage id "msmarco_passage_FF_OFFSET" is packed into one u64 as FF << 40 | OFFSET (the engine takes
numeric ids), and unpacked the same way, so no id table is stored.

usage:
  e7_v2.py convert TAR OUT.jsonl.zst          the corpus as {"id": u64, "text": ...} lines
  e7_v2.py topics DIR                          DIR/{dl21,dl22}.tsv (judged queries) and .qrels (packed ids)
  e7_v2.py subset N SRC.jsonl.zst DIR OUT.jsonl.zst   every judged passage plus random ones, about N in all
  e7_v2.py texts SRC.jsonl.zst OUT.jsonl RUN...       the text of every passage the runs name
  e7_v2.py mergeruns OUT K RUN...                     top K per query over shard runs, by score
  e7_v2.py split TEXTS PARTS OUTDIR RUN...             candidate texts, deduplicated, in PARTS files (E7g)
  e7_v2.py encode TEXTS OUT.npz                        bge-small vectors of every text
  e7_v2.py rerank-depths DIR RUN SET PREFIX "DEPTHS" VECS.npz...   re-rank at each depth
  e7_v2.py rerank DIR TEXTS.jsonl E7A RUN_IN SET RUN_OUT_PREFIX   top 100 re-ranked: f16, int8, bin
"""

import gzip
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e7  # noqa: E402

TOTAL = 138_364_198
SETS = {"dl21": "msmarco-passage-v2/trec-dl-2021/judged", "dl22": "msmarco-passage-v2/trec-dl-2022/judged"}


def pack(pid):
    _, _, f, off = pid.split("_")
    return int(f) << 40 | int(off)


def unpack(x):
    return f"msmarco_passage_{x >> 40:02d}_{x & ((1 << 40) - 1)}"


def zwriter(path):
    f = open(path, "wb")
    return subprocess.Popen(["zstd", "-q", "-3", "-T4", "-c"], stdin=subprocess.PIPE, stdout=f), f


def zlines(path):
    p = subprocess.Popen(["zstd", "-dc", str(path)], stdout=subprocess.PIPE)
    yield from p.stdout
    p.wait()


def convert(tar, out):
    z, f = zwriter(out)
    n = 0
    with tarfile.open(tar, "r|") as t:
        for m in t:
            if not m.isfile():
                continue
            for line in gzip.open(t.extractfile(m), "rt", encoding="utf-8"):
                d = json.loads(line)
                z.stdin.write((json.dumps({"id": pack(d["pid"]), "text": d["passage"]}, ensure_ascii=False) + "\n").encode())
                n += 1
            print(f"{m.name}: {n:,} passages so far", flush=True)
    z.stdin.close()
    z.wait()
    f.close()
    print(f"converted {n:,} passages", flush=True)


def topics(d):
    import ir_datasets
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    for s, name in SETS.items():
        ds = ir_datasets.load(name)
        with open(d / f"{s}.tsv", "w") as f:
            for q in ds.queries_iter():
                f.write(f"{q.query_id}\t{q.text}\n")
        with open(d / f"{s}.qrels", "w") as f:
            for q in ds.qrels_iter():
                f.write(f"{q.query_id} 0 {pack(q.doc_id)} {q.relevance}\n")


def judged(d):
    ids = set()
    for s in SETS:
        for line in open(Path(d) / f"{s}.qrels"):
            ids.add(int(line.split()[2]))
    return ids


def subset(n, src, d, out):
    j = judged(d)
    p = (n - len(j)) / (TOTAL - len(j))
    rng = np.random.default_rng(13)
    z, f = zwriter(out)
    kept = 0
    for line in zlines(src):
        x = int(line[7:line.index(b",")])  # lines start with {"id": N,
        if x in j or rng.random() < p:
            z.stdin.write(line)
            kept += 1
    z.stdin.close()
    z.wait()
    f.close()
    print(f"subset {kept:,} passages ({len(j):,} judged)", flush=True)


def mergeruns(out, k, runs):
    """Top k per query over shard runs, by score (each shard scores with its own statistics)."""
    best = {}
    for r in runs:
        for line in open(r):
            qid, _, x, _, sc, _ = line.split()
            best.setdefault(qid, []).append((float(sc), int(x)))
    with open(out, "w") as f:
        for qid, rows in best.items():
            for r, (sc, x) in enumerate(sorted(rows, key=lambda t: (-t[0], t[1]))[:k]):
                f.write(f"{qid} Q0 {x} {r + 1} {sc:.6f} merged\n")


def texts(src, out, runs):
    want = set()
    for r in runs:
        for line in open(r):
            want.add(int(line.split()[2]))
    with open(out, "w", encoding="utf-8") as f:
        for line in zlines(src):
            x = int(line[7:line.index(b",")])
            if x in want:
                f.write(line.decode("utf-8"))
    print(f"{len(want):,} candidate passages", flush=True)


def rerank(d, texts_path, e7a, run_in, s, prefix):
    d = Path(d)
    cache = d / "vectors.npz"
    tx = {}
    for line in open(texts_path, encoding="utf-8"):
        o = json.loads(line)
        tx[o["id"]] = o["text"]
    qs = [line.rstrip("\n").split("\t", 1) for line in open(d / f"{s}.tsv", encoding="utf-8")]
    if cache.exists():
        z = np.load(cache)
        ids, vec = [int(x) for x in z["ids"]], z["vec"]
    else:
        ids, vec = [], None
    have = {x: i for i, x in enumerate(ids)}
    missing = [x for x in tx if x not in have]
    qcache = d / f"q-{s}.npy"
    if missing or not qcache.exists():
        m = e7.Bge()
        if missing:
            v = m.encode([tx[x] for x in missing])
            vec = v if vec is None else np.concatenate([vec, v])
            ids += missing
            np.savez(cache, ids=np.array(ids, dtype=np.uint64), vec=vec)
            have = {x: i for i, x in enumerate(ids)}
        if not qcache.exists():
            np.save(qcache, m.encode([t for _, t in qs], query=True))
    q = np.load(qcache).astype(np.float32)
    f = Path(e7a) / "bge-int8-scale.npy"  # E7a's per-dimension int8 scale; else the candidates' own range
    scale = np.load(f) if f.exists() else np.abs(vec.astype(np.float32)).max(axis=0) / 127.0
    run = {}
    for line in open(run_in):
        qid, _, x, r, *_ = line.split()
        if int(r) <= 100:
            run.setdefault(qid, []).append(int(x))
    outs = {k: open(f"{prefix}-{k}-{s}.trec", "w") for k in ("f16", "int8", "bin")}
    for i, (qid, _) in enumerate(qs):
        cand = run.get(qid, [])
        if not cand:
            continue
        v = vec[[have[x] for x in cand]].astype(np.float32)
        for k, w in (("f16", v), ("int8", np.clip(np.round(v / scale), -127, 127) * scale), ("bin", np.where(v >= 0, 1.0, -1.0))):
            sc = w @ q[i]
            for r, j in enumerate(np.argsort(-sc, kind="stable")):
                outs[k].write(f"{qid} Q0 {cand[j]} {r + 1} {sc[j]:.6f} {k}\n")
    for f in outs.values():
        f.close()


def split(texts_path, runs, parts, outdir):
    """The texts of the passages the runs name, deduplicated, split into `parts` files for parallel encoding."""
    want = {int(line.split()[2]) for r in runs for line in open(r)}
    seen, files = set(), [open(Path(outdir) / f"part-{i}.jsonl", "w", encoding="utf-8") for i in range(parts)]
    for line in open(texts_path, encoding="utf-8"):
        x = json.loads(line)["id"]
        if x in want and x not in seen:
            files[len(seen) % parts].write(line)
            seen.add(x)
    for f in files:
        f.close()
    print(f"{len(seen):,} of {len(want):,} passages to encode, in {parts} parts", flush=True)


def encode(texts_path, out):
    tx = [json.loads(line) for line in open(texts_path, encoding="utf-8")]
    v = e7.Bge().encode([o["text"] for o in tx])
    np.savez(out, ids=np.array([o["id"] for o in tx], dtype=np.uint64), vec=v)
    print(f"encoded {len(tx):,} passages", flush=True)


def rerank_depths(d, vec_files, run_in, s, prefix, depths):
    """Re-rank the top `depth` of run_in for each depth with pre-encoded vectors (float16, int8 with the
    candidates' own per-dimension range, 1 bit); writes prefix-<kind>-d<depth>-<set>.trec, top 100 each."""
    d = Path(d)
    ids, vecs = [], []
    for f in vec_files:
        z = np.load(f)
        ids += [int(x) for x in z["ids"]]
        vecs.append(z["vec"])
    vec = np.concatenate(vecs)
    have = {x: i for i, x in enumerate(ids)}
    qs = [line.rstrip("\n").split("\t", 1) for line in open(d / f"{s}.tsv", encoding="utf-8")]
    qcache = d / f"q-{s}.npy"
    if not qcache.exists():
        np.save(qcache, e7.Bge().encode([t for _, t in qs], query=True))
    q = np.load(qcache).astype(np.float32)
    scale = np.abs(vec.astype(np.float32)).max(axis=0) / 127.0
    run = {}
    for line in open(run_in):
        qid, _, x, r, *_ = line.split()
        run.setdefault(qid, []).append((int(r), int(x)))
    outs = {(k, dp): open(f"{prefix}-{k}-d{dp}-{s}.trec", "w") for k in ("f16", "int8", "bin") for dp in depths}
    for i, (qid, _) in enumerate(qs):
        cand = [x for _, x in sorted(run.get(qid, []))]
        if not cand:
            continue
        v = vec[[have[x] for x in cand]].astype(np.float32)
        for k, w in (("f16", v), ("int8", np.clip(np.round(v / scale), -127, 127) * scale), ("bin", np.where(v >= 0, 1.0, -1.0))):
            sc_all = w @ q[i]
            for dp in depths:
                sc = sc_all[:dp]
                for r, j in enumerate(np.argsort(-sc, kind="stable")[:100]):
                    outs[(k, dp)].write(f"{qid} Q0 {cand[j]} {r + 1} {sc[j]:.6f} {k}-d{dp}\n")
    for f in outs.values():
        f.close()



def rerank_fused(d, vec_files, run_in, s, out, depth=200, lam=0.25):
    """FINAL's re-rank (crates/se/src/sketch.rs): the first `depth` pages by z(sign dot) + lam z(BM25), each
    standardized (population SD + 1e-9) over the query's candidates; top 100 out."""
    d = Path(d)
    ids, vecs = [], []
    for f in vec_files:
        z = np.load(f)
        ids += [int(x) for x in z["ids"]]
        vecs.append(z["vec"])
    vec = np.concatenate(vecs)
    have = {x: i for i, x in enumerate(ids)}
    qs = [line.rstrip("\n").split("\t", 1) for line in open(d / f"{s}.tsv", encoding="utf-8")]
    qcache = d / f"q-{s}.npy"
    if not qcache.exists():
        np.save(qcache, e7.Bge().encode([t for _, t in qs], query=True))
    q = np.load(qcache).astype(np.float32)
    run = {}
    for line in open(run_in):
        qid, _, x, r, sc, _ = line.split()
        if int(r) <= depth:
            run.setdefault(qid, []).append((int(r), int(x), float(sc)))
    z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    with open(out, "w") as f:
        for i, (qid, _) in enumerate(qs):
            rows = sorted(run.get(qid, []))
            if not rows:
                continue
            cand = [x for _, x, _ in rows]
            first = np.array([sc for _, _, sc in rows], dtype=np.float64)
            sk = np.where(vec[[have[x] for x in cand]].astype(np.float32) >= 0, 1.0, -1.0) @ q[i]
            fused = z(sk.astype(np.float64)) + lam * z(first)
            for r, j in enumerate(np.argsort(-fused, kind="stable")[:100]):
                f.write(f"{qid} Q0 {cand[j]} {r + 1} {fused[j]:.6f} final\n")

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "convert":
        convert(sys.argv[2], sys.argv[3])
    elif c == "topics":
        topics(sys.argv[2])
    elif c == "subset":
        subset(int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5])
    elif c == "mergeruns":
        mergeruns(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
    elif c == "texts":
        texts(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == "rerank":
        rerank(*sys.argv[2:8])
    elif c == "split":  # split TEXTS PARTS OUTDIR RUN...
        split(sys.argv[2], sys.argv[5:], int(sys.argv[3]), sys.argv[4])
    elif c == "encode":
        encode(sys.argv[2], sys.argv[3])
    elif c == "rerank-fused":  # rerank-fused DIR RUN SET OUT VECS.npz...
        rerank_fused(sys.argv[2], sys.argv[6:], sys.argv[3], sys.argv[4], sys.argv[5])
    elif c == "rerank-depths":  # rerank-depths DIR RUN SET PREFIX "DEPTHS" VECS.npz...
        rerank_depths(sys.argv[2], sys.argv[7:], sys.argv[3], sys.argv[4], sys.argv[5], [int(x) for x in sys.argv[6].split()])
    else:
        sys.exit(__doc__)
