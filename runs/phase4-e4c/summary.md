# E4a: learned term weights in our engine (MS MARCO passages)

| Model | Layout | Bytes/page | Postings/page | Query terms | Dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | Dev R@1000 | Mean ms | p99 ms | Mean vs BM25 (same machine) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bm25 (os-doc-v2-mini machine) | built | 76 | 30.0 | 4.4 | 0.184 | 0.506 | 0.477 | 0.857 | 1.78 | 12.9 | 1.00x |
| os-doc-v2-mini | built | 467 | 218.5 | 6.9 | 0.340 | 0.692 | 0.669 | 0.967 | 9.11 | 42.4 | 5.12x |
| os-doc-v2-mini | bp | 453 | 218.5 | 6.9 | 0.340 | 0.692 | 0.669 | 0.967 | 7.51 | 35.9 | 4.22x |
| os-doc-v2-mini | bp-p0.95 | 341 | 157.5 | 6.5 | 0.339 | 0.695 | 0.671 | 0.967 | 5.72 | 27.6 | 3.21x |
| os-doc-v2-mini | bp-p0.95-q6 | 300 | 157.5 | 6.5 | 0.335 | 0.690 | 0.671 | 0.966 | 5.62 | 27.2 | 3.16x |
| os-doc-v2-mini | bp-p0.8 | 224 | 97.4 | 6.1 | 0.334 | 0.686 | 0.664 | 0.963 | 3.89 | 18.5 | 2.19x |

Machines: os-doc-v2-mini: 12th Gen Intel(R) Core(TM) i5-12450H
