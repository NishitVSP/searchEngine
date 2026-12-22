nDCG@10 on TREC DL document queries, all 3.2M MS MARCO documents, BM25 top 160 re-ranked by MiniLM.

| Set | BM25 | W, 96 | W, 192 | W, 480 | 96 vs 192 | 96 vs 480 |
|---|---:|---:|---:|---:|---:|---:|
| dl19 | 0.5252 | 0.6202 | 0.6297 | 0.6224 | -0.0095 | -0.0021 |
| dl20 | 0.5333 | 0.5574 | 0.5960 | 0.5995 | -0.0386 | -0.0421 |

Prediction (addendum): 96 loses 0-0.04 to 480 on each set: **missed**.
Gate: 96 loses at most 0.010 to every longer prefix on both sets -> **REJECT 96**.
