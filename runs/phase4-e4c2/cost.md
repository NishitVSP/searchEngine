Base (BM25 web inputs): index 369 B/page, 0.388 ns/page, $20,573/month

| Model | Layout | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Bytes vs BM25 production | Time vs BM25 production | $/month at 100B |
|---|---|---:|---:|---:|---:|---:|---:|
| BM25 | built | 0.506 | 0.477 | 0.184 | 1.09x | 1.12x | 21,308 |
| os-doc-v2-mini | built | 0.692 | 0.669 | 0.340 | 6.65x | 6.06x | 73,433 |
| os-doc-v2-mini | bp | 0.692 | 0.669 | 0.340 | 6.45x | 5.01x | 71,965 |
| os-doc-v2-mini | bp-p0.4 | 0.667 | 0.629 | 0.305 | 1.17x | 1.04x | 22,042 |
| os-doc-v2-mini | bp-p0.5 | 0.666 | 0.653 | 0.316 | 1.54x | 1.38x | 25,713 |
| os-doc-v2-mini | bp-p0.6 | 0.682 | 0.650 | 0.326 | 1.98x | 1.72x | 29,383 |
| os-doc-v2-mini | bp-p0.7 | 0.685 | 0.652 | 0.329 | 2.51x | 2.10x | 34,523 |
| os-doc-v2-mini | bp-p0.6-q6 | 0.676 | 0.652 | 0.321 | 1.78x | 1.71x | 27,915 |
