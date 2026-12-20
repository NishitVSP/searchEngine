## E4e: size and latency vs shard size (FineWeb sample-100BT, MS MARCO dev questions)

| Pages | BM25 B/page | Learned 40% B/page | URL B/page | Learned + URL vs BM25, bytes | BM25 ms | Learned ms | URL ms | Learned + URL vs BM25, time |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 500,000 | 389.1 | 126.5 | 46.8 | 0.425x | 0.355 | 0.158 | 0.047 | 0.576x |
| 1,000,000 | 378.0 | 124.5 | 44.3 | 0.425x | 0.559 | 0.286 | 0.076 | 0.648x |
| 2,000,000 | 371.4 | 124.4 | 42.3 | 0.427x | 0.789 | 0.542 | 0.126 | 0.846x |
| 4,000,000 | 364.4 | 124.3 | 40.4 | 0.430x | 1.285 | 0.996 | 0.202 | 0.932x |

Fits (y = a n^b): bm25_bytes b = -0.031, comb_bytes b = -0.025, bm25_ms b = 0.606, lsr_ms b = 0.889, url_ms b = 0.707, comb_ms b = 0.853

Extrapolated to 14M pages: bytes ratio 0.432x, time ratio 1.297x

Encoding: 353 pages/s over 3,987,985 pages
