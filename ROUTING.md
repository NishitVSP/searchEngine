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

## E5b result (measured 21 Dec 2026)

- **What was run:** [scripts/e5b.sh](scripts/e5b.sh) on the laptop, 10 minutes.
- **Results:** [runs/phase5-e5b/summary.md](runs/phase5-e5b/summary.md), dollars in [runs/phase5-e5b/cost.md](runs/phase5-e5b/cost.md).

**Share of the corpus scored to keep 90% / 95% of the exhaustive top 10** (6,980 MS MARCO dev questions)

| Corpus | Ranges | Score-bound order | Learned router |
|---|---:|---:|---:|
| MS MARCO (8.8M passages) | 64 | 39.0% / 54.7% | 27.8% / 42.8% |
| | 256 | 39.3% / 55.4% | 23.5% / 39.0% |
| | 1,024 | 44.2% / 60.4% | 20.0% / 35.4% |
| FineWeb (1M pages) | 64 | 65.2% / 80.6% | 44.8% / 60.5% |
| | 256 | 73.2% / 85.9% | 40.0% / 56.3% |
| | 1,024 | 80.9% / over 87.5% | 36.6% / 53.1% |

**MS MARCO, 1,024 ranges, learned router: judged quality and time when the search stops early**

| Share scored | Dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | Dev time vs exhaustive |
|---:|---:|---:|---:|---:|
| 1/32 | 0.154 | 0.459 | 0.428 | 26% |
| 1/16 | 0.163 | 0.493 | 0.440 | 36% |
| 1/8 | 0.173 | 0.516 | 0.446 | 54% |
| all (exhaustive) | 0.184 | 0.506 | 0.478 | 100% (1.62 ms) |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| MS MARCO, learned, 90%: 64 / 256 / 1,024 ranges | 25-35% / 12-30% / 8-30% | 27.8% / 23.5% / 20.0% | Met |
| MS MARCO, learned, 95%: 64 / 256 / 1,024 ranges | 35-50% / 20-45% / 15-45% | 42.8% / 39.0% / 35.4% | Met |
| The learned router needs less than bound order everywhere | yes | yes, at every range count on both corpora | Met |
| FineWeb, learned, 90% at 1,024 ranges | 5-30% | 36.6% | Missed |
| MS MARCO, 1,024 ranges, 1/16: dev MRR@10 within 0.015 of exhaustive | ≥ 0.169 | 0.163 | Missed |

**Findings:**
- **Keeping 95% of the exhaustive top 10 takes a third to a half of the corpus, not 5%.**
  - The learned router needs 35.4% on MS MARCO and 53.1% on FineWeb at 1,024 ranges. Bound order needs 60% and more.
  - FineWeb is harder: a question's best web pages are spread over more ranges than its best MS MARCO passages.
- **More ranges help only slowly.** From 64 to 1,024 ranges, the share for 95% falls as R^-0.07 on MS MARCO and R^-0.05 on FineWeb. At 100,000 ranges that would still be about 26% and 43%.
- **Judged quality is more forgiving than overlap with the exhaustive top 10.** At 1/8 of the corpus:
  - DL19 is at the exhaustive level (0.516 vs 0.506);
  - dev MRR@10 loses 0.011 and DL20 0.032.
- **Time does not fall in proportion to the share.** At 1/8 of the corpus a routed query takes 54% of exhaustive time (35% at 64 ranges).
  - Exhaustive search already skips most pages: it fully scores 1.3% of them.
  - The router sends a query to the ranges where competition is hardest.
- **The cost model takes the rule's value: `probe_frac` 0.531 (range 0.354-0.75).**
  - **$105,172/month at 100 queries/s; P(< $30k) 0%.**
  - The claim holds up to 20 queries/s, or at 100 queries/s if time per scored page falls to 0.078 ns (5x below the 14M-page measurement).
- **What could bring it back (not priced; each needs its own measurement):**
  - **Larger shards.** Time per page falls as n^-0.31 (law S3, measured from 10K to 40M pages). If that holds to one 7.1B-page shard per server, routed search at 53% would cost $24.4k and exhaustive search $36.2k. That is a 175x extrapolation.
  - **Better routers.** This router sees only per-range score statistics. Query-text features, or a central sample index (ReDDE-style), are untested.
  - **A judged-quality target** instead of 95% of the exhaustive top 10: 1/8 of the corpus costs $33.2k. That is still over $30k, before counting that time falls slower than the share.

## E3c: time per page in a 105M-page shard (predictions fixed 21 Dec 2026, before the run)

The other factor in query CPU is time per scored page. It falls as shards grow (law S3: latency ~ n^0.69, measured from 10K to 40M pages), and the cost model takes it at 14M pages. If it keeps falling, larger shards cut the bill: at one 7.1B-page shard per server, routed search would cost about $24k. E3c measures it 2.6x beyond the largest shard so far, on server CPUs.
- **Run:** [.github/workflows/bigshard.yml](.github/workflows/bigshard.yml).
  - 20 free runners build Phase 3's production-layout shards (about 5.25M FineWeb pages each) and upload them.
  - One runner joins them with `se merge` into indexes of 21M, 52M and 105M pages. Each 5M block keeps its own bisection and statistics.
  - It times the 6,980 MS MARCO dev questions on one shard and on each joined index: four threads, after one warm-up pass, with 16 GB of RAM against indexes of up to about 29 GB.

| Prediction | Value |
|---|---|
| Mean latency exponent, 5.25M to 105M pages | 0.57-0.80 (law S3: 0.686) |
| Time per page at 105M vs at 5.25M | 0.35x-0.60x |
| Index bytes per page, joined vs one shard | within 5% |

A test of the script on two small laptop indexes (100K and 400K pages) ran after this table was written and before it was committed; the table was not changed.

**Decision rule:** `ns_per_doc` takes the time per page measured at 105M on the runner, which is the largest measured shard. Extrapolating the fitted law to billion-page shards sets the range's low end, not the base.

## E5c: the share that keeps nDCG@10 within 0.01 of exhaustive (predictions fixed 21 Dec 2026, before the run)

On 21 Dec 2026 the quality target was set: routed search must stay within an absolute 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev. It replaces 95% of the exhaustive top 10. E5b measured judged quality only up to 1/8 of the corpus, where DL20 was still 0.032 short.
- **Run:** [scripts/e5c.sh](scripts/e5c.sh), on the laptop. MS MARCO bisected index at 64, 256 and 1,024 ranges; learned router (as in E5b) and bound order. Searches stop at 1/8, 3/16, 1/4, 3/8, 1/2, 5/8, 3/4 and all of the ranges.
- **Measure:** nDCG@10 on DL19, DL20 and dev at each share, and the dev questions' mean time against exhaustive search timed in the same run.

| Prediction | Value |
|---|---|
| Smallest share meeting the target, learned router, best range count | 1/4-1/2 |
| Time at that share vs exhaustive | 0.55-0.90 |
| Bound order needs a larger share than the learned router at every range count | yes |

**Decision rule:** `probe_frac` takes the time ratio (routed vs exhaustive) at the cheapest range count and share that meets the target. Time, not share, is what the CPU line prices. If no share below all of the ranges meets it, `probe_frac` = 1.0.
