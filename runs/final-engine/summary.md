| Pipeline | DL19 | DL20 | dev | ms/query (dev, 1 thread) |
|---|---:|---:|---:|---:|
| BM25, whole index | 0.5057 | 0.4769 | 0.1842 | 3.43 |
| BM25 + sketch re-rank, whole index | 0.7038 | 0.6350 | 0.3061 | 3.74 |
| BM25, 1/16 of the index (routed) | 0.4430 | 0.3872 | 0.1485 | 0.81 |
| BM25 + sketch re-rank, 1/16 of the index | 0.5739 | 0.5163 | 0.2344 | 0.96 |
