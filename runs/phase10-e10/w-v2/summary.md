nDCG@10, DL21 / DL22; every size is 14 shards with shard-local BM25 statistics.

| Passages | BM25 | W (top 160 + MiniLM) | FINAL (top 200 + sketch) |
|---:|---|---|---|
| 3,000,658 | 0.440 / 0.259 | 0.684 / 0.589 | 0.630 / 0.509 |
| 9,999,204 | 0.439 / 0.259 | 0.680 / 0.570 | 0.628 / 0.494 |
| 138,364,198 | 0.430 / 0.259 | 0.659 / 0.502 | 0.605 / 0.440 |

| Set | b(W-B) per 10x | b(W-F) per 10x | predicted b(W-F) | held? | D3.5 (either >= 0) | W-F at 138M |
|---|---:|---:|---|---|---|---:|
| dl21 | -0.0093 | +0.0001 | -0.012 to +0.027 | yes | pass | +0.054 |
| dl22 | -0.0536 | -0.0110 | -0.010 to +0.037 | **no** | **FAIL** | +0.062 |

Predictions held: 1 of 2. D3.5, v2 full part, with W-F > 0 at the largest size: **FAIL**.
