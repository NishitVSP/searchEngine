# Phase 5: how much of the corpus a query must score

The cost model's largest uncertainty is `probe_frac`, the share of the corpus a query scores. The base case assumes 5%, and the claim breaks at 10.7%. A 2x change moves the chance of staying under $30k from 58% to 91%. Phase 5's first experiment measured 64 topical ranges of MS MARCO: the learned router kept 89% of the exhaustive top 10 at 25% of the corpus, and 78% at 12.5%. Those numbers are well above 5%.

Selective search on topical shards ([Kulkarni & Callan], D08) reports quality close to exhaustive while searching a few percent of hundreds of shards. If finer partitions concentrate a query's results, the share needed falls as the number of shards grows (law X5). Production would have thousands of topical shards.

## E5b: share scored vs number of topical ranges (predictions fixed 21 Dec 2026, before the run)

- **Indexes:** the bisected MS MARCO passage index (8.8M) and the bisected 1M-page FineWeb index from Phase 2, each cut into 64, 256 and 1,024 doc-id ranges. Bisection makes neighbouring documents share terms, so the ranges stand in for topical shards.
- **Routers:**
  - **bound:** score upper bound, the engine's own anytime order;
  - **learned:** a LightGBM ranker over the same index statistics as in Phase 5, trained on 20,000 MS MARCO training questions labelled with the ranges holding their exhaustive top 10.
- **Measures:**
  - **Recall:** the share of each query's exhaustive top 10 inside the first f of the ranges visited, for f from 1/256 to 1/2, on MS MARCO dev questions (6,980) for both indexes.
  - **Judged quality (MS MARCO only):** dev MRR@10 and TREC DL19/DL20 nDCG@10 when the search is cut at 1/32, 1/16 and 1/8 of the ranges.
- **Run:** [scripts/e5b.sh](scripts/e5b.sh), on the laptop.

| Prediction | Value |
|---|---|
| MS MARCO, learned, share scored for 90% recall: 64 / 256 / 1,024 ranges | 25-35% / 12-30% / 8-30% |
| MS MARCO, learned, share scored for 95% recall: 64 / 256 / 1,024 ranges | 35-50% / 20-45% / 15-45% |
| The learned router needs less than bound order at every range count | yes |
| FineWeb, learned, share for 90% recall at 1,024 ranges | 5-30% |
| MS MARCO, learned, 1,024 ranges, 1/16 of the corpus: dev MRR@10 vs exhaustive (0.184) | within 0.015 |

A smoke test (64 ranges, 2,000 training questions) ran after this table was written and before it was committed; the table was not changed.

**Decision rule:**
- `probe_frac` becomes the share at which the learned router keeps 95% of the exhaustive top 10 at the largest range count, taking the larger of MS MARCO and FineWeb. That is the plan's quality target.
- The base value moves only to measured numbers. If finer ranges lower the share, the trend sets the range's low end, not the base.
