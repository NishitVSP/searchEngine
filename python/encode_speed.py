"""E9b (CONCEPTS.md): page-encoder throughput on real web pages (FineWeb) at several token lengths.

usage: encode_speed.py PARQUET OUT.json [--pages 20000] [--lengths 128 256 512]
Encodes the first N pages with bge-small-en-v1.5 on the GPU (fp16, length-sorted batches, as for MS MARCO in
E7a), after a warm-up, and reports pages/s and tokens/s per maximum length, plus the page-length distribution.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e7  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("parquet")
ap.add_argument("out")
ap.add_argument("--pages", type=int, default=20000)
ap.add_argument("--lengths", type=int, nargs="+", default=[128, 256, 512])
a = ap.parse_args()

import pyarrow.parquet as pq  # noqa: E402

f = pq.ParquetFile(a.parquet)
texts = []
for batch in f.iter_batches(batch_size=5000, columns=["text"]):
    texts += batch.column(0).to_pylist()
    if len(texts) >= a.pages:
        break
texts = texts[: a.pages]
m = e7.Bge()
full = [len(x) for x in m.tok(texts[:5000], truncation=False)["input_ids"]]
rep = {"pages": len(texts), "tokens_p50": float(np.median(full)), "tokens_mean": float(np.mean(full)),
       "share_over": {str(L): float(np.mean(np.array(full) > L)) for L in a.lengths}, "runs": {}}
m.encode(texts[:2000], max_length=max(a.lengths))  # warm-up
import torch  # noqa: E402

for L in a.lengths:
    torch.cuda.synchronize()
    t = time.time()
    m.encode(texts, max_length=L)
    torch.cuda.synchronize()
    dt = time.time() - t
    toks = sum(min(n, L) for n in [len(x) for x in m.tok(texts, truncation=True, max_length=L)["input_ids"]])
    rep["runs"][str(L)] = {"seconds": dt, "pages_per_s": len(texts) / dt, "tokens_per_s": toks / dt}
    print(L, rep["runs"][str(L)], flush=True)
rep["gpu"] = torch.cuda.get_device_name(0)
Path(a.out).write_text(json.dumps(rep, indent=1))
print(json.dumps(rep, indent=1))
