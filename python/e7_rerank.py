"""E7a part 2 (REPRESENTATIONS.md): BM25 candidates re-ranked by stored page vectors at several
precisions and depths, and the cost of encoding a query on one CPU core.

usage: e7_rerank.py OUT BM25_DIR      (OUT holds bge-<chunk>.npy and bge-q-<set>.npy from e7.py)
writes OUT/runs/rr-<variant>-d<depth>-<set>.trec (top 100) and OUT/query-encode.json
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e7  # noqa: E402

DEPTHS = (100, 200, 500, 1000)


def main(out, bm25_dir):
    out = Path(out)
    cs = e7.chunks("bge", out)
    sample = np.asarray(cs[0][:200_000], dtype=np.float32)
    scale = np.abs(sample).max(axis=0) / 127.0  # per-dimension int8 scale
    for s in e7.SETS:
        qs = e7.queries(s)
        q = np.load(out / f"bge-q-{s}.npy").astype(np.float32)
        bm = e7.read_run(Path(bm25_dir) / f"{s}.trec")
        files = {}
        for i, (qid, _) in enumerate(qs):
            cand = bm.get(qid, [])
            if not cand:
                continue
            v = e7.vectors_of(cs, cand).astype(np.float32)
            scores = {
                "f16": v @ q[i],
                "int8": (np.clip(np.round(v / scale), -127, 127) * scale) @ q[i],
                "bin-asym": np.where(v >= 0, 1.0, -1.0) @ q[i],
                "bin-sym": np.where(v >= 0, 1.0, -1.0) @ np.where(q[i] >= 0, 1.0, -1.0),
            }
            for name, sc in scores.items():
                for depth in DEPTHS:
                    tag = f"rr-{name}-d{depth}"
                    if tag not in files:
                        files[tag] = open(out / "runs" / f"{tag}-{s}.trec", "w")
                    head = sc[:depth]
                    order = np.argsort(-head, kind="stable")
                    f = files[tag]
                    for r, j in enumerate(order[:100]):  # nDCG@10 and MRR@10 need only the head
                        f.write(f"{qid} Q0 {cand[j]} {r + 1} {head[j]:.6f} {tag}\n")
        for f in files.values():
            f.close()
        print(f"{s}: {len(files)} variants", flush=True)

    # query encoding cost: one query at a time on one CPU core, as a search server would
    import torch
    from transformers import AutoModel, AutoTokenizer
    torch.set_num_threads(1)
    tok = AutoTokenizer.from_pretrained(e7.BGE)
    model = AutoModel.from_pretrained(e7.BGE).eval()
    texts = [e7.BGE_QUERY + t for _, t in e7.queries("dev")[:300]]
    with torch.inference_mode():
        for t in texts[:20]:
            model(**tok([t], return_tensors="pt"))
        times = []
        for t in texts:
            t0 = time.perf_counter()
            model(**tok([t], return_tensors="pt"))
            times.append(time.perf_counter() - t0)
    ms = np.array(times) * 1000
    rep = {"queries": len(ms), "threads": 1, "mean_ms": float(ms.mean()), "p50_ms": float(np.percentile(ms, 50)),
           "p99_ms": float(np.percentile(ms, 99)), "cpu": open("/proc/cpuinfo").read().split("model name")[1].split("\n")[0].strip(": ")}
    (out / "query-encode.json").write_text(json.dumps(rep, indent=1))
    print(rep, flush=True)


if __name__ == "__main__" and sys.argv[1] not in ("apply", "fuse"):
    main(sys.argv[1], sys.argv[2])


KINDS = {"int8": 384, "int4": 192, "pca256": 256, "pca128": 128, "bin": 48}  # bytes per page


def projection(out, kind):
    """For pcaN: the top N eigenvectors of the (uncentered) second-moment matrix of 200K page vectors,
    the rotation that best keeps dot products when truncated. None for the other kinds."""
    if not kind.startswith("pca"):
        return None
    f = Path(out) / f"bge-{kind}-proj.npy"
    if not f.exists():
        v = np.asarray(e7.chunks("bge", out)[0][:200_000], dtype=np.float32)
        w, u = np.linalg.eigh(v.T @ v)
        np.save(f, u[:, np.argsort(-w)[: int(kind[3:])]].astype(np.float32))
    return np.load(f)


def codes(out, kind):
    """Page codes, built once in one sequential pass over the float16 vectors and saved as
    OUT/bge-<kind>.npy (memory-mapped): 'int8' and 'pcaN' are int8 with per-dimension scales,
    'int4' packs two 4-bit values per byte, 'bin' is 48 bytes of sign bits."""
    out = Path(out)
    f, fs = out / f"bge-{kind}.npy", out / f"bge-{kind}-scale.npy"
    w = projection(out, kind)
    cs = e7.chunks("bge", out)
    if not f.exists():
        sample = np.asarray(cs[0][:200_000], dtype=np.float32)
        if w is not None:
            sample = sample @ w
        scale = np.abs(sample).max(axis=0) / (7.0 if kind == "int4" else 127.0)
        np.save(fs, scale)
        parts = []
        for c in cs:
            for i in range(0, len(c), 200_000):
                v = np.asarray(c[i:i + 200_000], dtype=np.float32)
                if kind == "bin":
                    parts.append(np.packbits(v >= 0, axis=1))
                    continue
                if w is not None:
                    v = v @ w
                lim = 7 if kind == "int4" else 127
                x = np.clip(np.round(v / scale), -lim, lim).astype(np.int8)
                parts.append(((x[:, 0::2] + 8) | ((x[:, 1::2] + 8) << 4)).astype(np.uint8) if kind == "int4" else x)
        tmp = out / f"bge-{kind}.tmp.npy"
        np.save(tmp, np.concatenate(parts))
        tmp.replace(f)
    scale = np.load(fs) if fs.exists() else None
    return np.load(f, mmap_mode="r"), scale, w


def decode(rows, kind, scale):
    if kind == "bin":
        return np.unpackbits(rows, axis=1).astype(np.float32) * 2 - 1
    if kind == "int4":
        x = np.empty((len(rows), rows.shape[1] * 2), dtype=np.float32)
        x[:, 0::2] = (rows & 15).astype(np.float32) - 8
        x[:, 1::2] = (rows >> 4).astype(np.float32) - 8
        return x * scale
    return rows.astype(np.float32) * scale


def apply(out, s, run_in, run_out, kind="int8", depth=1000):
    """Re-rank the first `depth` candidates of each query in run_in by the page codes; top 100 to run_out."""
    c, scale, w = codes(out, kind)
    q = np.load(Path(out) / f"bge-q-{s}.npy").astype(np.float32)
    if w is not None:
        q = q @ w
    qids = [qid for qid, _ in e7.queries(s)]
    run = e7.read_run(run_in)
    with open(run_out, "w") as f:
        for i, qid in enumerate(qids):
            cand = run.get(qid, [])[:depth]
            if not cand:
                continue
            ids = np.asarray(cand)
            o = np.argsort(ids)  # read the codes in page order
            rows = np.empty((len(ids), c.shape[1]), dtype=c.dtype)
            rows[o] = c[ids[o]]
            sc = decode(rows, kind, scale) @ q[i]
            for r, j in enumerate(np.argsort(-sc, kind="stable")[:100]):
                f.write(f"{qid} Q0 {cand[j]} {r + 1} {sc[j]:.6f} {kind}-d{depth}\n")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "apply":
    # e7_rerank.py apply E7A_OUT SET RUN_IN RUN_OUT KIND DEPTH
    apply(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], int(sys.argv[7]))


def fuse(out, s, run_in, run_out, kind="bin", depth=200, lam=0.0):
    """Re-rank the first `depth` candidates by the page code's score plus lam x the first-stage score,
    each standardized over the query's candidates (E8c), so the first stage's word evidence is kept."""
    c, scale, w = codes(out, kind)
    q = np.load(Path(out) / f"bge-q-{s}.npy").astype(np.float32)
    if w is not None:
        q = q @ w
    qids = [qid for qid, _ in e7.queries(s)]
    run = {}
    for line in open(run_in):
        qid, _, x, r, sc, _ = line.split()
        run.setdefault(qid, []).append((int(r), int(x), float(sc)))
    with open(run_out, "w") as f:
        for i, qid in enumerate(qids):
            rows = sorted(run.get(qid, []))[:depth]
            if not rows:
                continue
            ids = np.asarray([x for _, x, _ in rows])
            first = np.asarray([sc for _, _, sc in rows], dtype=np.float32)
            o = np.argsort(ids)
            code = np.empty((len(ids), c.shape[1]), dtype=c.dtype)
            code[o] = c[ids[o]]
            sk = decode(code, kind, scale) @ q[i]
            z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
            sc = z(sk) + lam * z(first)
            for r, j in enumerate(np.argsort(-sc, kind="stable")[:100]):
                f.write(f"{qid} Q0 {ids[j]} {r + 1} {sc[j]:.6f} fuse\n")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "fuse":
    # e7_rerank.py fuse E7A_OUT SET RUN_IN RUN_OUT KIND DEPTH LAMBDA
    fuse(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], int(sys.argv[7]), float(sys.argv[8]))
