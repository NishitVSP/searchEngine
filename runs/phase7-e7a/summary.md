| Method | DL19 nDCG@10 | DL20 nDCG@10 | dev MRR@10 | DL19 R@1000 |
|---|---:|---:|---:|---:|
| bge-binary | 0.6951 | 0.7002 | 0.3462 | 0.748 |
| bge-exact | 0.6960 | 0.7016 | 0.3460 | 0.812 |
| bge-rerank | 0.7243 | 0.6942 | 0.3428 | 0.762 |
| bge-rrf | 0.6687 | 0.6052 | 0.2766 | 0.762 |
| bm25 | 0.5057 | 0.4769 | 0.1842 | 0.762 |
| lsi-exact | 0.0032 | 0.0188 | 0.0038 | 0.038 |
| static-exact | 0.4469 | 0.4537 | 0.1484 | 0.781 |

bge-encode.jsonl: 1747 pages/s over 8,841,823 pages

lsi-encode.jsonl: 36255 pages/s over 8,841,823 pages

static-encode.jsonl: 146038 pages/s over 8,841,823 pages
