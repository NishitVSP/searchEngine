# E4a: learned term weights in our engine (MS MARCO passages)

| Model | Layout | Bytes/page | Postings/page | Query terms | Dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | Dev R@1000 | Mean ms | p99 ms | Mean vs BM25 (same machine) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bm25 (os-doc-v2-mini machine) | built | 76 | 30.0 | 4.4 | 0.184 | 0.506 | 0.477 | 0.857 | 1.69 | 11.7 | 1.00x |
| os-doc-v2-mini | built | 467 | 218.5 | 6.9 | 0.340 | 0.692 | 0.669 | 0.967 | 9.11 | 41.8 | 5.39x |
| os-doc-v2-mini | bp | 453 | 218.5 | 6.9 | 0.340 | 0.692 | 0.669 | 0.967 | 7.54 | 36.4 | 4.46x |
| os-doc-v2-mini | bp-p0.4 | 82 | 29.9 | 5.5 | 0.305 | 0.667 | 0.629 | 0.939 | 1.57 | 7.5 | 0.93x |
| os-doc-v2-mini | bp-p0.5 | 108 | 41.7 | 5.7 | 0.316 | 0.666 | 0.653 | 0.950 | 2.07 | 9.9 | 1.22x |
| os-doc-v2-mini | bp-p0.6 | 139 | 56.1 | 5.7 | 0.326 | 0.682 | 0.650 | 0.958 | 2.58 | 12.6 | 1.53x |
| os-doc-v2-mini | bp-p0.7 | 176 | 74.0 | 5.7 | 0.329 | 0.685 | 0.652 | 0.961 | 3.16 | 15.6 | 1.87x |
| os-doc-v2-mini | bp-p0.6-q6 | 125 | 56.1 | 5.7 | 0.321 | 0.676 | 0.652 | 0.957 | 2.56 | 12.6 | 1.52x |

Machines: os-doc-v2-mini: 12th Gen Intel(R) Core(TM) i5-12450H
