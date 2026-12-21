"""E7e (REPRESENTATIONS.md): quality vs corpus size for BM25, dense search and the hybrid.

Subsets of MS MARCO keep every passage judged for DL19, DL20 or dev (relevant or not, about 28K) and fill
up to N with passages drawn at random, so the same queries meet more distractors as N grows.

usage:
  e7_scale.py subset N OUT          OUT/passages.jsonl.zst (the subset, original ids) and OUT/ids.npy
  e7_scale.py dense OUT E7A         exact dense top 100 over the subset -> OUT/runs/dense-<set>.trec
"""

import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e7  # noqa: E402

SEED = 11


def judged():
    ids = set()
    for s in e7.SETS:
        for line in open(e7.QDIR / f"{s}.qrels"):
            ids.add(int(line.split()[2]))
    return ids


def subset(n, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    keep = np.zeros(e7.N, dtype=bool)
    j = np.fromiter(judged(), dtype=np.int64)
    keep[j] = True
    rest = np.flatnonzero(~keep)
    rng = np.random.default_rng(SEED)
    keep[rng.choice(rest, size=max(0, n - len(j)), replace=False)] = True
    ids = np.flatnonzero(keep)
    np.save(out / "ids.npy", ids)
    src = subprocess.Popen(["zstd", "-dc", str(e7.QDIR / "passages.jsonl.zst")], stdout=subprocess.PIPE)
    with open(out / "passages.jsonl.zst", "wb") as f:
        dst = subprocess.Popen(["zstd", "-q", "-3", "-c"], stdin=subprocess.PIPE, stdout=f)
        for i, line in enumerate(src.stdout):  # lines are in id order, id == line number
            if keep[i]:
                dst.stdin.write(line)
        dst.stdin.close()
        dst.wait()
    src.wait()
    print(f"subset {len(ids):,} passages ({len(j):,} judged)", flush=True)


def dense(out, e7a, k=100):
    import torch
    out = Path(out)
    ids = np.load(out / "ids.npy")
    cs = e7.chunks("bge", e7a)
    for s in e7.SETS:
        q = torch.from_numpy(np.load(Path(e7a) / f"bge-q-{s}.npy")).cuda()
        best_s = torch.full((len(q), k), -1e9, device="cuda")
        best_i = torch.zeros((len(q), k), dtype=torch.int64, device="cuda")
        for c, v in enumerate(cs):
            local = ids[(ids >= c * e7.CHUNK) & (ids < (c + 1) * e7.CHUNK)]
            if not len(local):
                continue
            d = torch.from_numpy(np.ascontiguousarray(v[local - c * e7.CHUNK])).cuda()
            gid = torch.from_numpy(local).cuda()
            for i in range(0, len(q), 256):
                sc = (q[i:i + 256] @ d.T).float()
                t = torch.topk(sc, min(k, sc.shape[1]), dim=1)
                allv = torch.cat([best_s[i:i + 256], t.values], 1)
                alli = torch.cat([best_i[i:i + 256], gid[t.indices]], 1)
                o = torch.topk(allv, k, dim=1)
                best_s[i:i + 256], best_i[i:i + 256] = o.values, torch.gather(alli, 1, o.indices)
            del d
        qids = [qid for qid, _ in e7.queries(s)]
        e7.write_run(out / "runs" / f"dense-{s}.trec", qids, best_i.cpu().numpy(), best_s.cpu().numpy(), "dense")
        print(f"dense {s}: done", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "subset":
        subset(int(sys.argv[2]), sys.argv[3])
    elif sys.argv[1] == "dense":
        dense(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
