nDCG@10 on TREC DL document queries, all 3.2M MS MARCO documents, BM25 top 160 re-ranked by MiniLM.

| Set | BM25 | W, 96 | W, 192 | W, 480 | 96 vs 192 | 96 vs 480 |
|---|---:|---:|---:|---:|---:|---:|
| dl19 | 0.5252 | 0.6038 | 0.6184 | 0.6163 | -0.0146 | -0.0125 |
| dl20 | 0.5333 | 0.5539 | 0.5831 | 0.5993 | -0.0292 | -0.0454 |

Prediction (addendum): 96 loses 0-0.04 to 480 on each set: **missed**.
Gate: 96 loses at most 0.010 to every longer prefix on both sets -> **REJECT 96**.
