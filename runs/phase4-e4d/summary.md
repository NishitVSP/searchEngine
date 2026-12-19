## A. MS MARCO documents (3,213,835 pages; TREC DL 2019/2020 documents, MS MARCO document dev)

| Index | Postings/page | Bytes/page | Dev mean / p99 ms | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@100 | DL19 R@1000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25, whole page, as built | 335.3 | 733.4 | 1.154 / 7.79 | 0.5252 | 0.5333 | 0.2493 | 0.704 |
| BM25, production (bisection + 95%) | 284.7 | 664.5 | 1.162 / 8.58 | 0.5050 | 0.5303 | 0.2465 | 0.714 |
| doc-v2-mini, first 512 tokens, as built | 277.7 | 578.1 | 5.288 / 22.89 | 0.6279 | 0.6132 | 0.3633 | 0.544 |
| doc-v2-mini, bisection + 60% | 76.4 | 182.4 | 1.362 / 5.43 | 0.6178 | 0.6061 | 0.3495 | 0.523 |
| doc-v2-mini, bisection + 50% | 57.4 | 142.7 | 1.067 / 4.29 | 0.6147 | 0.5924 | 0.3429 | 0.514 |
| doc-v2-mini, bisection + 40% | 41.5 | 108.3 | 0.768 / 3.21 | 0.6101 | 0.5638 | 0.3346 | 0.492 |

Learned 40% vs BM25 production: bytes/page 0.163x, dev latency 0.660x

## B. FineWeb (first 500,000 pages of sample-100BT file 0; MS MARCO dev questions)

| Index | Postings/page | Bytes/page | Dev mean / p99 ms |
|---|---:|---:|---:|
| BM25 text + URL, production | 170.4 | 389.1 | 0.318 / 2.15 |
| BM25 text + URL, production (run again after) | 170.4 | 389.1 | 0.342 / 2.29 |
| doc-v2-mini, bisection + 40% | 49.5 | 126.5 | 0.147 / 0.58 |
| URL field alone, production | 7.9 | 46.8 | 0.045 / 0.22 |

Learned 40% vs BM25: bytes/page 0.325x, latency 0.447x (BM25 = mean of its two runs, 0.330 ms)
With the URL field added back (one shared doc table): bytes/page 165.3, 0.425x; latency at most 0.193 ms, 0.583x
