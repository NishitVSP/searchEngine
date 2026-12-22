# Other ways to represent pages: a small bake-off

Our index today is a word index: for each word, the pages that contain it, with a score (BM25). This page lists the other representations that could serve as an index, or help one, and tests the promising ones on MS MARCO with human judgments (TREC DL 2019, 2020, MS MARCO dev).

## The options

| Representation | What it is | Bytes per page | What the literature says | In E7a |
|---|---|---:|---|---|
| **Word index, BM25** (ours) | lists of pages per word | 367 | strongest at web scale on its own [Wang 2026 "BM25 Wins at Scale"; Reimers & Gurevych] | baseline |
| **Learned term weights** (SPLADE-like) | the same index, with weights from a model | ~120 | better quality, but slower as shards grow (our E4e) | done (LEARNED.md) |
| **Dense embeddings** | one vector per page from a neural model; nearest vectors match in meaning | 1,536 (float32, 384 dims), 384 (int8), 48 (1 bit) | match meaning, not words; lose their edge as the corpus grows [Reimers]; int8 costs ≤1.5 points [Ponel 2026]; 1-bit with re-checking keeps nearly full quality [Moran 2026] | **yes**: float, int8, 1-bit + rescore |
| **Hybrid**: BM25 finds candidates, embeddings re-rank them | word index first, then vectors for the top 1,000 | 367 + 48-384 | usually the best quality for the cost | **yes** |
| **Eigenvectors of the word-page matrix** (LSI, SVD) | the 128 strongest "topics" of the collection | 256 (int8) | the classic 1990 method; weaker than BM25 on large collections | **yes** |
| **Static embeddings** (Model2Vec) | word vectors averaged, no neural model at query or index time | 256-1,024 | ~75% of a neural embedder's quality, CPU only [Lansiaux] | **yes** |
| **Eigenvector of the link graph** (PageRank) | how important a page is from who links to it | 4 | a query-independent prior, not a retrieval method | no: MS MARCO has no links; site popularity already plays this role (NAVIGATION.md) |
| Multi-vector (ColBERT) | one vector per word of the page | thousands | the best quality; petabytes at 100B pages | no: re-ranking only |
| Hashes (SimHash, MinHash, LSH) | short fingerprints | 8 | for finding duplicates, not relevance | used for dedup (E6a) |
| **Protocol Buffers** | a file and message format (like JSON, but binary) | - | a way to store data, not a way to find it; our posting lists already use tighter codes (SIMD-BP128, Elias-Fano) than protobuf's varints | no |

## E7a: the bake-off (predictions fixed 21 Dec 2026, before the run)

- **Corpus:** all 8.8M MS MARCO passages, so scale effects show. Queries: DL19 (43), DL20 (54), dev (6,980).
- **Models:**
  - `BAAI/bge-small-en-v1.5` (33M parameters, 384 dimensions, MIT license), encoded on the laptop GPU;
  - `minishlab/potion-retrieval-32M` (static, CPU);
  - LSI: TF-IDF over hashed words, truncated SVD to 128 dimensions fitted on 500K passages.
- **Methods, each scored by [python/score.py](python/score.py):**
  1. BM25 (our engine, exhaustive);
  2. dense, exact search over float16 vectors;
  3. dense, 1-bit codes (48 bytes), top 1,000 re-scored with the float vectors;
  4. hybrid: BM25's top 1,000 re-ranked by the dense score, and fused with BM25 by reciprocal rank fusion (RRF, k = 60);
  5. static embeddings, exact search;
  6. LSI, exact search.
- **Also measured:** encoding speed (pages/s on the laptop GPU or CPU) and bytes per page.

| Prediction | Value |
|---|---|
| BM25 (DL19 / DL20 nDCG@10, dev MRR@10) | 0.506 / 0.478 / 0.184 (as measured before) |
| Dense bge-small, exact: DL19 / DL20 / dev | 0.60-0.72 / 0.58-0.70 / 0.30-0.38 |
| Dense 1-bit + rescore vs exact, nDCG@10 | within 0.02 |
| Hybrid RRF vs dense exact, DL19 nDCG@10 | within ±0.03 of each other; both above BM25 by ≥ 0.10 |
| Static embeddings, DL19 nDCG@10 | 0.35-0.55 |
| LSI, DL19 nDCG@10 | below BM25 (≤ 0.45) |
| bge-small encoding on the laptop GPU | 800-2,500 passages/s |

**What the result decides:**
- If the hybrid beats BM25 by ≥ 0.10 nDCG@10, it becomes the quality layer: vectors stored at 48 bytes a page (1-bit) and re-ranking only the top 1,000.
- Its extra cost is priced next: encoder GPUs, about 5 TB of vectors per copy, and little CPU.
- A higher-quality ranker also leaves room to route more aggressively while staying within 0.01 of exhaustive BM25, which lowers the CPU line. That trade is measured in a follow-up (E7b).

## E7a results (21-22 Dec 2026, laptop: RTX 3050 4 GB, all 8,841,823 passages)

| Method | Bytes per page | DL19 nDCG@10 | DL20 nDCG@10 | dev MRR@10 | DL19 recall@1000 | Encoding |
|---|---:|---:|---:|---:|---:|---|
| BM25 (our engine, exhaustive) | 389 (web design figure) | 0.506 | 0.477 | 0.184 | 0.762 | - |
| Dense bge-small, exact search | 768 (float16) | 0.696 | **0.702** | **0.346** | **0.812** | 1,747 pages/s (GPU) |
| Dense, 1-bit codes, top 1,000 re-scored | 48 + vectors to re-score | 0.695 | 0.700 | **0.346** | 0.748 | same |
| **Hybrid: BM25 top 1,000, re-ranked by the dense score** | 389 + vectors | **0.724** | 0.694 | 0.343 | 0.762 | same |
| Hybrid: BM25 and dense fused (RRF) | 389 + vectors | 0.669 | 0.605 | 0.277 | 0.762 | same |
| Static embeddings (potion-retrieval-32M) | 1,024 (float16, 512 dims) | 0.447 | 0.454 | 0.148 | 0.781 | 146,038 pages/s (CPU) |
| LSI (TF-IDF, SVD to 128 dims) | 256 (float16) | 0.003 | 0.019 | 0.004 | 0.038 | 36,255 pages/s (CPU) |

Passages average 77 model tokens, so the encoder ran at about 134K tokens/s.
Runs: `bash scripts/e7a.sh OUT` (about 2.5 hours, most of it encoding), scored by [python/score.py](python/score.py).

**What it shows**

1. **Meaning beats words, even at 8.8M pages.** A 33M-parameter embedding model scores 0.19-0.22 nDCG@10 above BM25 on all three query sets. The literature's warning that dense retrieval loses its edge as the corpus grows describes the gap narrowing, not reversing, at this size.
2. **The hybrid gets dense quality without a vector index.** BM25 finds 1,000 candidates; the page vectors re-order them. That matches dense exact search (0.724 vs 0.696 on DL19, 0.694 vs 0.702 on DL20, 0.343 vs 0.346 on dev) and needs no nearest-neighbour index over 100B vectors: the lexical index stays the only index, and the vectors are only looked up for candidates.
3. **Fusing the two rankings (RRF) is worse than letting the vectors decide.** BM25's order drags the fused list down by 0.05-0.09.
4. **1 bit per dimension is enough to find candidates.** Sign codes (48 bytes) followed by re-scoring lose at most 0.002, so a dense first stage, where one is used (the head tier), can scan 48-byte codes.
5. **Static embeddings are fast but weaker than BM25** (0.447 vs 0.506 on DL19): 84x faster to encode than the neural model, on a CPU, but not better than the word index they would replace.
6. **LSI fails at this size, and not because of a bug.** Relevant passages do score far above random ones (mean cosine 0.32 vs 0.03), and the passage ids line up. But 128 topics are too coarse: for "do goldfish grow" the top hits are about growing chilli and cantaloupe. Among 8.8M passages, thousands sit closer to the query's topic mix than the relevant ones do.

**Predictions:** 6 of 7 rows held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| BM25 | 0.506 / 0.478 / 0.184 | 0.506 / 0.477 / 0.184 | yes |
| Dense exact | 0.60-0.72 / 0.58-0.70 / 0.30-0.38 | 0.696 / **0.702** / 0.346 | **no** (DL20 0.002 above the range) |
| 1-bit + re-score vs exact | within 0.02 | within 0.002 | yes |
| Hybrid vs dense, DL19; both ≥ 0.10 above BM25 | within ±0.03 | re-rank +0.028, RRF -0.027; +0.22 and +0.16 over BM25 | yes |
| Static embeddings, DL19 | 0.35-0.55 | 0.447 | yes |
| LSI, DL19 | ≤ 0.45 | 0.003 | yes (far below what was expected) |
| bge-small encoding | 800-2,500 pages/s | 1,747 | yes |

### Re-ranking variants: how much vector, how many candidates

BM25's top candidates, re-ordered by the page vectors stored at different precisions ([python/e7_rerank.py](python/e7_rerank.py)). Each cell shows DL19 nDCG@10 / DL20 nDCG@10 / dev MRR@10.

| Page vector | Bytes | Top 100 | Top 200 | Top 500 | Top 1,000 |
|---|---:|---|---|---|---|
| float16 | 768 | 0.703 / 0.643 / 0.323 | 0.715 / 0.652 / 0.330 | 0.710 / 0.674 / 0.338 | **0.724 / 0.694 / 0.343** |
| int8 (per-dimension scale) | 384 | 0.701 / 0.641 / 0.324 | 0.715 / 0.650 / 0.330 | 0.712 / 0.673 / 0.338 | **0.723 / 0.693 / 0.343** |
| 1 bit, float query | 48 | 0.693 / 0.626 / 0.304 | 0.698 / 0.637 / 0.309 | 0.704 / 0.651 / 0.313 | 0.706 / 0.656 / 0.317 |
| 1 bit, 1-bit query | 48 | 0.677 / 0.615 / 0.286 | 0.683 / 0.613 / 0.289 | 0.680 / 0.626 / 0.291 | 0.684 / 0.636 / 0.293 |

Smaller codes at top 1,000 (DL19 / DL20 / dev; loss vs float16 in brackets):

| Code | Bytes | Quality | Loss (worst set) |
|---|---:|---|---:|
| int8 | 384 | 0.723 / 0.693 / 0.343 | 0.0015 |
| int8 of the top 256 eigenvectors (PCA, uncentered) | 256 | 0.714 / 0.679 / 0.340 | 0.015 |
| int4 | 192 | 0.714 / 0.669 / 0.330 | 0.025 |
| int8 of the top 128 eigenvectors | 128 | 0.648 / 0.661 / 0.309 | 0.076 |
| 1 bit | 48 | 0.706 / 0.656 / 0.317 | 0.039 |

- **int8 is free:** it stays within 0.0015 of float16 everywhere.
- **Only int8 stays within 0.01**, so the hybrid stores 384 bytes a page. Every smaller code loses 0.015 or more on at least one set.
- **1 bit is not enough to re-rank.** It loses 0.02-0.04 at top 1,000, beyond the 0.01 target. It was enough to *find* candidates (above) because float vectors re-scored them.
- **Depth matters:** re-ranking only the top 100 instead of the top 1,000 gives back 0.02-0.05 (0.051 on DL20).
- **Encoding a query:** 19.9 ms mean, 28 ms p99, on one laptop core (i5-12450H, PyTorch, no ONNX or quantization). At 50 queries/s with 40% served from cache, that is 0.6 cores.

## E7b: routing plus re-ranking (predictions fixed 22 Dec 2026, before the run)

The engine today scores 5/16 of the index (learned router over 64 topical ranges, E5d) and returns the top 10.
Re-ranking needs the top 1,000, which costs more per query because the k-th best score, which drives the skipping, is lower.
[scripts/e7b.sh](scripts/e7b.sh) measures both sides on the 8.8M-passage index:
- **quality:** routed BM25 at shares of 1/16 to 16/16, returning the top 100 or 1,000, re-ranked by int8 page vectors, against the same pipeline over the whole index;
- **time:** single-threaded, per query, against an exhaustive 95%-pruned search at k=10 (the unit of `probe_frac`), measured in the same session.

| Prediction | Value |
|---|---|
| Exhaustive search at k=1,000 vs the unit | 2.5-5x |
| Exhaustive search at k=100 vs the unit | 1.3-2.5x |
| Smallest share within 0.01 of the re-ranked whole index (worst of DL19, DL20, dev), top 1,000 | 6/16-8/16 |
| Routed and re-ranked at 1/16, top 1,000, vs exhaustive BM25 | ≥ 0.10 better on every set |
| Time of the setting that meets the target, top 1,000 | ≥ 1.0x the unit (today's base: 0.526x) |

**Decision rule, fixed now:**
- The quality target compares like with like: routed against the same ranker over the whole index.
- The hybrid enters the base case only if, at 50 queries/s, it keeps the bill under $30,000. The bill must include its time, the vector bytes, the GPUs that encode pages and the CPU that encodes queries.
- Otherwise it is offered as a priced quality tier, and BM25 stays the base.

## E7b results (22 Dec 2026, laptop, 8.8M passages, int8 page vectors)

Each cell shows DL19 nDCG@10 / DL20 nDCG@10 / dev MRR@10. Time is single-threaded per query, in units of an exhaustive 95%-pruned BM25 search at k=10 (1.73 ms; today's base case runs at 0.526 of it). Run data: [runs/phase7-e7b](runs/phase7-e7b).

| Candidates | Share of index | BM25 alone | Re-ranked | Loss vs re-ranked whole index | Time |
|---:|---:|---|---|---:|---:|
| 100 | 1/16 | 0.443 / 0.387 / 0.149 | 0.565 / 0.520 / 0.243 | 0.136 | 0.43 |
| 100 | 2/16 | 0.478 / 0.447 / 0.163 | 0.645 / 0.617 / 0.279 | 0.056 | 0.59 |
| 100 | 3/16 | 0.500 / 0.466 / 0.170 | 0.688 / 0.633 / 0.295 | 0.028 | 0.70 |
| 100 | 5/16 | 0.495 / 0.474 / 0.177 | 0.698 / 0.649 / 0.309 | 0.014 | 0.89 |
| 100 | **8/16** | 0.504 / 0.476 / 0.181 | 0.707 / 0.647 / 0.318 | **0.005** | **1.07** |
| 100 | 16/16 | 0.506 / 0.477 / 0.184 | 0.701 / 0.641 / 0.324 | 0 | 1.68 |
| 1,000 | 1/16 | 0.443 / 0.387 / 0.149 | 0.583 / 0.542 / 0.255 | 0.151 | 0.75 |
| 1,000 | 3/16 | 0.500 / 0.466 / 0.170 | 0.691 / 0.651 / 0.312 | 0.041 | 1.27 |
| 1,000 | 5/16 | 0.495 / 0.474 / 0.177 | 0.704 / 0.682 / 0.327 | 0.019 | 1.61 |
| 1,000 | **8/16** | 0.504 / 0.476 / 0.181 | 0.718 / 0.692 / 0.337 | **0.006** | **1.98** |
| 1,000 | 16/16 | 0.506 / 0.477 / 0.184 | 0.723 / 0.693 / 0.343 | 0 | 3.05 |

**Priced at 100B pages** ([python/e7_cost.py](python/e7_cost.py)). Each setting changes three inputs of the base case:
- its time becomes `probe_frac`;
- `index_bytes` grows by 384 for the vectors;
- the page GPUs also run the dense encoder (about 1,290 pages/s each at 512 tokens, from E7a's 134K tokens/s).

| Setting | Meets the like-for-like target | $/month at 50 q/s | at 100 q/s |
|---|---|---:|---:|
| Base: BM25, top 10, 5/16 | yes | **28,819** | 46,439 |
| Hybrid, top 100, 8/16 | yes (0.005) | 49,281 | 85,255 |
| Hybrid, top 1,000, 8/16 | yes (0.006) | 80,116 | 146,924 |
| Hybrid, top 100, 2/16 | no (0.056 short of its own whole-index run) | 33,129 | 52,952 |
| Hybrid, top 100, 1/16 | no (0.136 short) | 33,129 | 41,939 |

**What it shows**

1. **Re-ranking makes routing harder.** BM25 alone met the target at 5/16 (E5d). Its re-ranked version needs 8/16, because the vectors promote pages that BM25 ranked far down, and those are spread over more ranges.
2. **Deep candidate lists are expensive.** The top 1,000 costs 3.05x the top 10 over the whole index (the k-th score that drives skipping is lower); the top 100 costs 1.68x.
3. **Under the like-for-like target, the hybrid does not fit the budget.** The cheapest setting that meets it costs $49.3k at 50 q/s. By the rule fixed before the run, **BM25 stays the base case** and the hybrid is a priced quality tier.
4. **Against exhaustive BM25, even the cheapest hybrid is better.** At 1/16 of the index and the top 100, it scores 0.565 / 0.520 / 0.243 against exhaustive BM25's 0.506 / 0.477 / 0.184, using less CPU than today's base (0.43 vs 0.526). Its extra cost is storage: the int8 vectors make the index fleet storage-bound ($33.1k).

**Predictions:** 4 of 5 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Exhaustive k=1,000 vs the unit | 2.5-5x | 3.05x | yes |
| Exhaustive k=100 vs the unit | 1.3-2.5x | 1.68x | yes |
| Smallest share within 0.01, top 1,000 | 6/16-8/16 | 8/16 | yes |
| 1/16, top 1,000, vs exhaustive BM25 | ≥ 0.10 better on every set | +0.077 / +0.065 / +0.071 | **no** |
| Time of the setting meeting the target, top 1,000 | ≥ 1.0x | 1.98x | yes |

## E7c (exploratory, no predictions): smaller vectors in the routed hybrid

E7b's cheap corner beat exhaustive BM25 but was storage-bound by its 384-byte vectors. The same routed runs, re-ranked with smaller codes (`KIND=bin|int4|pca256 bash scripts/e7b.sh`), top 100. Run data: [runs/phase7-e7c](runs/phase7-e7c).

| Code | Bytes | 1/16 | 2/16 | 3/16 | Whole index |
|---|---:|---|---|---|---|
| int8 | 384 | 0.565 / 0.520 / 0.243 | 0.645 / 0.617 / 0.279 | 0.688 / 0.633 / 0.295 | 0.701 / 0.641 / 0.324 |
| int8 of 256 eigenvectors | 256 | 0.561 / 0.513 / 0.242 | 0.640 / 0.610 / 0.278 | 0.685 / 0.623 / 0.294 | 0.700 / 0.632 / 0.323 |
| int4 | 192 | 0.561 / 0.502 / 0.236 | 0.643 / 0.596 / 0.270 | 0.682 / 0.615 / 0.286 | 0.703 / 0.622 / 0.313 |
| **1 bit** | **48** | 0.559 / 0.510 / 0.230 | **0.635 / 0.602 / 0.263** | 0.681 / 0.615 / 0.278 | 0.693 / 0.626 / 0.304 |
| *Exhaustive BM25, top 10* | - | *0.506 / 0.477 / 0.184* | | | |

**At small shares, the code size barely matters.** 1-bit codes stay within 0.01-0.02 of int8 at 1/16-3/16, and every code beats exhaustive BM25 by 0.03-0.18. At 48 bytes a page the vectors fit in the disk the compute-bound index fleet already has: its break-even is 717 bytes a page against 367 + 48.

### Timing, repeated

Single runs of the routed settings drifted by up to 40% on the laptop. The worst runs came right after building codes, which pushed the index out of the page cache; the laptop's fast and slow cores, which WSL hides, are a second source. [scripts/e7b-time.sh](scripts/e7b-time.sh) repeats every setting 5 times, interleaved, and takes medians; the spread is now 2-9% ([runs/phase7-e7b-time](runs/phase7-e7b-time)). The medians agree with E7b's first run within 0.02, and BM25's own setting (top 10, 5/16) measures 0.511 (E5d: 0.553).

| Candidates | 1/16 | 2/16 | 3/16 | 5/16 | 8/16 | 16/16 |
|---:|---:|---:|---:|---:|---:|---:|
| 10 (BM25 base) | | | | 0.511 | | |
| 100 | **0.420** | 0.570 | 0.690 | 0.879 | 1.061 | 1.696 |
| 1,000 | 0.740 | 1.018 | | | 1.928 | 2.966 |

### Priced with the repeated times

| Setting | Quality (DL19 / DL20 / dev) | vs exhaustive BM25 | vs its own whole index | $/month at 50 q/s | at 100 q/s |
|---|---|---|---|---:|---:|
| **Base: BM25, top 10, 5/16** | 0.495 / 0.474 / 0.177 | within 0.01 | within 0.01 | **28,819** | 46,439 |
| Hybrid int8, top 100, 8/16 | 0.707 / 0.647 / 0.318 | +0.20 / +0.17 / +0.13 | within 0.01 | 48,547 | 84,521 |
| **Hybrid 1-bit, top 100, 1/16** | 0.559 / 0.510 / 0.230 | **+0.05 / +0.03 / +0.05** | 0.134 short | **27,256** | **41,205** |
| Hybrid 1-bit, top 100, 2/16 | 0.635 / 0.602 / 0.263 | +0.13 / +0.13 / +0.08 | 0.058 short | 32,395 | 51,483 |

**Two readings of the quality target give two answers:**
- **Like for like** (routed vs the same ranker over the whole index, the rule fixed before E7b): the hybrid needs half the index. It costs $48.5k, so BM25 stays the base.
- **Against the exhaustive BM25 baseline** (the target's own wording: exhaustive full search on DL19, DL20 and dev): the 1-bit hybrid over 1/16 of the index is *better* than that baseline on every set. It is also *cheaper* than today's base, $27.3k at 50 q/s and $41.2k at 100. The re-ranker more than makes up for what the narrow routing loses.

**Not yet adopted.** E7c was exploratory, with no predictions fixed before the run. Its adoption needs:
- a confirming run with predictions fixed first, which should also try 1/32;
- a check that BM25's top 100 from 1/16 of a 100B-page index still holds the pages the vectors need. A larger index has more distractors, which this 8.8M-passage test cannot show.

## E7d: confirming the cheap hybrid (predictions fixed 22 Dec 2026, before the run)

- **Setup:** 1-bit vectors re-ranking BM25 over 1/64, 1/32, 1/16 and 1/8 of the index (1, 2, 4 and 8 of the 64 ranges) and over the whole index, with the top 100 and top 200 candidates.
- **Commands:** `KIND=bin UNIT=64 SHARES="1 2 4 8 64" DEPTHS="100 200" bash scripts/e7b.sh`, then the repeated timing with `UNIT=64`.
- **Test:** whether each setting is at least exhaustive BM25 minus 0.01 (0.496 / 0.467 / 0.174) on all three sets.

| Prediction | Value |
|---|---|
| 1/16, top 100 | identical to E7c (the run is deterministic) |
| 1/32, top 100 | DL19 0.50-0.54, DL20 0.44-0.49, dev 0.20-0.22: passes on DL19 and dev, fails on DL20 |
| 1/64, top 100 | fails on at least two sets |
| Time, top 100 | 1/32: 0.30-0.36x the unit; 1/64: 0.22-0.30x |
| Top 200 vs top 100 at 1/16 | +0.005 to +0.02 on each set, at 1.15-1.35x the time |
| Cheapest setting that passes | 1/16, top 100 |

**Decision rule:** E7d does not change the base case; which baseline the target means is the project owner's call. It fixes the setting quoted under the BM25-baseline reading: the cheapest one that passes, by repeated median time.

## E7d results (22 Dec 2026)

Each cell shows DL19 / DL20 / dev. Times are medians of 5 interleaved runs, spread 2-9%. Run data: [runs/phase7-e7d](runs/phase7-e7d).

| Share | Top 100 | Time | Top 200 | Time | Passes (≥ exhaustive BM25 − 0.01)? |
|---:|---|---:|---|---:|---|
| 1/64 | 0.314 / 0.335 / 0.125 | 0.207 | 0.309 / 0.334 / 0.127 | - | no |
| 1/32 | 0.436 / 0.435 / 0.177 | 0.310 | 0.440 / 0.442 / 0.179 | 0.356 | no (DL19, DL20) |
| **1/16** | **0.559 / 0.510 / 0.230** | **0.421** | 0.561 / 0.517 / 0.234 | 0.491 | **yes** |
| 1/8 | 0.635 / 0.602 / 0.263 | 0.579 | 0.629 / 0.604 / 0.267 | 0.686 | yes |
| whole index | 0.693 / 0.626 / 0.304 | - | 0.698 / 0.637 / 0.309 | - | yes |

**Predictions:** 3 of 6 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| 1/16, top 100, identical to E7c | identical | identical | yes |
| 1/32, top 100 | 0.50-0.54 / 0.44-0.49 / 0.20-0.22; fails on DL20 only | 0.436 / 0.435 / 0.177; fails on DL19 and DL20 | **no** |
| 1/64 fails on at least two sets | yes | fails on all three | yes |
| Time, top 100 | 1/32: 0.30-0.36; 1/64: 0.22-0.30 | 0.310; **0.207** | **no** |
| Top 200 vs top 100 at 1/16 | +0.005 to +0.02 each, at 1.15-1.35x the time | +0.002 / +0.007 / +0.004, at 1.17x | **no** |
| Cheapest setting that passes | 1/16, top 100 | 1/16, top 100 | yes |

**Under the BM25-baseline reading, the setting is 1/16 of the index, top 100, 1-bit vectors.** Its bill at 50 queries/s, through [cost_model.py](cost_model.py) with three inputs changed:
- `probe_frac` 0.421;
- `index_bytes` 367 + 48;
- `gpu_docs_s` 1,500 in series with the dense encoder.

| Line | Base (BM25, 5/16) | Hybrid (1-bit, 1/16) |
|---|---:|---:|
| Search index servers (AX102) | 50: $15,295 | 40: $12,236 |
| Page encoder GPUs (GEX45) | 6: $1,505 | 13: $3,262 |
| Everything else | $7,216 | $7,216 |
| Contingency 20% | $4,803 | $4,543 |
| **Total** | **$28,819** | **$27,256** |

- **Above about 38 queries/s the hybrid is the cheaper one.** Below that its 7 extra GPUs cost more than the CPU it saves (at 30 queries/s: $24.3k vs $21.5k).
- **It stays under $30k up to 59 queries/s** (the base: 54).
- At 100 queries/s it costs $41.2k, against $46.4k for the base.

## E7e: does the hybrid's lead survive a bigger corpus? (predictions fixed 22 Dec 2026, before the run)

**Why this run:** E7d's case for the hybrid rests on an 8.8M-passage collection. A 100B-page index holds about 10,000 times more distractors.

**Setup** ([scripts/e7e.sh](scripts/e7e.sh)):
- Each corpus size keeps every passage judged for DL19, DL20 or dev (about 28K, relevant or not) and fills up with random passages, to 0.3M, 1M, 3M and the full 8.8M. The same queries then meet more and more distractors.
- At each size: its own BM25 index, the exhaustive top 100, re-ranked by 1-bit and int8 vectors, and exact dense search over the same passages.
- The gain over BM25 is fitted as a straight line in log10(N), and that line is read at 100B pages.
- This tests the whole index, not routing: routing's own loss is a separate question.

| Prediction | Value |
|---|---|
| BM25 nDCG@10, 0.3M to 8.8M | falls by 0.03-0.12 on DL19 and on DL20 |
| Dense's gain over BM25 | smaller at 8.8M than at 0.3M on all three sets |
| The 1-bit hybrid's gain over BM25 | changes by less than 0.03 between 0.3M and 8.8M, on each set |
| BM25 recall@100 on DL19 | falls by 0.03-0.12 |
| The 1-bit hybrid's gain line at 100B | ≥ +0.02 on all three sets |

**Decision rule:**
- If the 1-bit hybrid's gain line reads ≤ +0.01 at 100B on any set, the 1/16 hybrid is marked unsupported at web scale, whichever reading of the target is chosen.
- Otherwise it stays the candidate for the base case under the BM25-baseline reading.

## E7e results (22 Dec 2026)

Each cell shows DL19 nDCG@10 / DL20 nDCG@10 / dev MRR@10. All methods search the whole index; the hybrids re-rank BM25's top 100. Run data: [runs/phase7-e7e](runs/phase7-e7e).

| Passages | BM25 | Dense, exact | Hybrid, 1-bit | Hybrid, int8 | BM25 recall@100 |
|---:|---|---|---|---|---|
| 300,000 | 0.494 / 0.479 / 0.561 | 0.733 / 0.713 / 0.779 | 0.718 / 0.669 / 0.728 | 0.732 / 0.679 / 0.755 | 0.629 / 0.664 / 0.909 |
| 1,000,000 | 0.503 / 0.479 / 0.424 | 0.724 / 0.710 / 0.645 | 0.712 / 0.660 / 0.591 | 0.728 / 0.670 / 0.619 | 0.590 / 0.639 / 0.848 |
| 3,000,000 | 0.506 / 0.480 / 0.298 | 0.718 / 0.708 / 0.499 | 0.707 / 0.646 / 0.446 | 0.726 / 0.655 / 0.472 | 0.552 / 0.600 / 0.766 |
| 8,841,823 | 0.506 / 0.477 / 0.184 | 0.696 / 0.702 / 0.346 | 0.693 / 0.626 / 0.304 | 0.701 / 0.641 / 0.324 | 0.501 / 0.562 / 0.663 |

The 1-bit hybrid's gain over BM25, as a straight line in log10(N):

| Set | Gain at 0.3M | at 8.8M | Per 10x more passages | Line at 100B |
|---|---:|---:|---:|---:|
| DL19 | +0.224 | +0.187 | -0.024 | +0.089 |
| DL20 | +0.190 | +0.149 | -0.028 | +0.038 |
| dev | +0.167 | +0.120 | -0.033 | **-0.006** |

**Verdict by the rule fixed before the run: the 1/16 hybrid is marked unsupported at web scale.** Its dev line reads below +0.01 at 100B.

**What the rule's straight line cannot capture**, recorded here but not used to change the verdict:
- **On dev the line is not credible.** Each dev query has about one judged answer. BM25's own dev score falls 0.257 per 10x, and on the same straight line it would go below zero at about 45M passages. Scores near zero shrink every gain with them.
- **In relative terms, the hybrid's lead on dev grows:** 1.30x BM25 at 0.3M, 1.39x, 1.50x, then 1.65x at 8.8M.
- **On TREC DL, BM25 does not degrade at all over this range** (0.494 to 0.506 on DL19). The hybrid's gain shrinks slowly: its relative lead goes from 1.45x to 1.37x on DL19 and from 1.40x to 1.31x on DL20.
- **The real limit is BM25's recall.** Its top 100 holds 63% of DL19's relevant passages at 0.3M and 50% at 8.8M. The re-ranker can only promote what BM25 finds.

**Predictions:** 1 of 5 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| BM25 nDCG@10 falls by 0.03-0.12, DL19 and DL20 | falls | +0.012 and -0.002 | **no** |
| Dense's gain smaller at 8.8M, all three sets | smaller | 0.239 to 0.190, 0.234 to 0.225, 0.218 to 0.162 | yes |
| 1-bit hybrid's gain changes by < 0.03 | < 0.03 | -0.037 / -0.041 / -0.047 | **no** |
| BM25 recall@100 on DL19 falls 0.03-0.12 | 0.03-0.12 | 0.128 | **no** (just outside) |
| 1-bit hybrid's line at 100B ≥ +0.02, all sets | ≥ +0.02 | +0.089 / +0.038 / -0.006 | **no** |

**What would settle it is a bigger real corpus, not a longer line.** MS MARCO v2 has 138M passages with deep TREC judgments (DL21, DL22). The hybrid needs vectors only for BM25's candidates, about 13,000 passages for those queries, so the laptop can run it. That is E7f.

## E7f: the hybrid on 138M passages (predictions fixed 22 Dec 2026, before the download)

- **Corpus:** MS MARCO v2 passages (138,364,198), 15x E7e's largest. Queries are the judged TREC DL 2021 (53) and DL 2022 (76) sets, with graded judgments 0-3.
- **Points:** the same E7e method at 3M and 10M passages (every judged passage kept, filled at random) and at the full 138M.
- **At each point:** our BM25 over the whole index, its top 100 re-ranked by bge-small vectors (float, int8, 1 bit). Only the about 13,000 candidates per point need vectors, so the laptop GPU encodes them in minutes.
- **Reference:** Anserini's published BM25 on this corpus is 0.446 (DL21) and 0.269 (DL22) nDCG@10, from memory of its regression pages.

| Prediction | Value |
|---|---|
| Our BM25 at 138M | within 0.02 of 0.446 / 0.269 |
| 1-bit hybrid at 138M | DL21 0.56-0.66, DL22 0.38-0.48 |
| 1-bit hybrid's gain over BM25 at 138M | +0.10 to +0.20 on each set |
| Its gain from 3M to 138M | shrinks, by less than 0.05 per 10x |
| int8 vs 1-bit at top 100 | int8 ahead by 0.005-0.03 |

**Decision rule:**
- E7e marked the 1/16 hybrid unsupported at web scale. That verdict is reversed if two things hold:
  - the 1-bit hybrid's gain over BM25 at 138M is at least +0.10 on both sets;
  - its straight line in log10(N), over 3M, 10M and 138M, reads at least +0.02 at 100B on both.
- Otherwise the verdict stands.
- Either way, routing at this size is not tested here.

**Moved to free GitHub runners (22 Dec 2026, before any result):** the laptop's disk filled during the corpus conversion. The predictions above stand. Three things change in how the run is done ([.github/workflows/e7f.yml](.github/workflows/e7f.yml)):
- **Sharding:** 14 runners each fetch 5 of the corpus's 70 files by byte range and index their ~10M passages. Each shard scores BM25 with its own statistics, and the 138M top 100 is merged by score, as Phase 3 did.
- **Encoding:** the candidates are encoded on a CPU, in float32.
- **int8 scale:** taken from the candidates' own range per dimension, not from E7a's sample.

## E7f results (22 Dec 2026, free GitHub runners, run 50933173175)

nDCG@10, DL21 / DL22. BM25 searches the whole index; the hybrids re-rank its top 100. Run data: [runs/phase7-e7f](runs/phase7-e7f).

| Passages | BM25 | Hybrid, float | Hybrid, int8 | Hybrid, 1-bit | BM25 recall@100 |
|---:|---|---|---|---|---|
| 3,000,658 | 0.448 / 0.262 | 0.657 / 0.528 | 0.656 / 0.523 | 0.631 / 0.518 | 0.518 / 0.251 |
| 9,999,204 | 0.448 / 0.266 | 0.649 / 0.518 | 0.648 / 0.513 | 0.617 / 0.503 | 0.472 / 0.220 |
| **138,364,198** | **0.430 / 0.259** | 0.603 / 0.436 | 0.601 / 0.435 | **0.589 / 0.427** | 0.311 / 0.129 |

| 1-bit hybrid's gain | at 3M | at 10M | at 138M | Per 10x | Line at 100B |
|---|---:|---:|---:|---:|---:|
| DL21 | +0.183 | +0.169 | **+0.159** | -0.014 | +0.119 |
| DL22 | +0.255 | +0.237 | **+0.167** | -0.054 | **+0.014** |

**What it shows**

1. **At 138M passages the hybrid still beats BM25 by 0.16-0.17 nDCG@10**: +37% on DL21, +65% on DL22. That is 15x the largest corpus tested before, on real data, not an extrapolation.
2. **Our sharded BM25 matches the reference.** It scores 0.430 / 0.259 against Anserini's published 0.446 / 0.269, with each of the 14 shards using its own statistics.
3. **The gain does shrink.** On DL22 it drops fastest between 10M and 138M, where BM25's recall@100 halves (0.220 to 0.129): the re-ranker can only promote what BM25 retrieves.
4. **1 bit costs 0.008-0.012 against int8 at 138M**, about as at 8.8M.

**Verdict by the rule fixed before the run: E7e's "unsupported at web scale" stands, narrowly.** The gain at 138M clears +0.10 on both sets, but DL22's line reads +0.014 at 100B, under the +0.02 bar. DL21's reads +0.119. So BM25 stays the base case.
- The hybrid is the strongest measured quality upgrade, and it costs about the same.
- What would move the verdict: deeper candidate lists, or better first-stage recall at scale. BM25's recall@100, not the vectors, is what decays.

**Predictions:** 4 of 5 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Our BM25 at 138M | within 0.02 of 0.446 / 0.269 | 0.430 / 0.259 | yes |
| 1-bit hybrid at 138M | 0.56-0.66 / 0.38-0.48 | 0.589 / 0.427 | yes |
| Its gain at 138M | +0.10 to +0.20 on each set | +0.159 / +0.167 | yes |
| Gain shrinks by < 0.05 per 10x | both sets | 0.014 / **0.054** | **no** |
| int8 ahead of 1-bit at top 100 | 0.005-0.03 | 0.012 / 0.008 | yes |

## E7g: deeper candidate lists at 138M (predictions fixed 22 Dec 2026, before the run)

E7f found that what decays with size is BM25's recall, not the vectors. E7g reruns E7f's 3M, 10M and 138M points with BM25 returning its top 1,000 ([.github/workflows/e7g.yml](.github/workflows/e7g.yml)). The 1-bit hybrid re-ranks the top 100, 200, 500 and 1,000. Ten runners encode the candidates in parallel.

| Prediction | Value |
|---|---|
| 1-bit hybrid, top 100 | identical to E7f (the same shards, merged the same way) |
| BM25 recall@1000 at 138M | DL21 0.50-0.70, DL22 0.25-0.40 |
| Gain at 138M, top 1,000 vs top 100 | +0.01 to +0.05 higher on each set |
| DL22's shrink per 10x, top 1,000 | smaller than top 100's 0.054 |
| Line at 100B, top 1,000 | ≥ +0.02 on both sets |
| Smallest depth whose line is ≥ +0.02 on both sets | 200 or 500 |

**Decision rule:**
- Find the smallest depth whose 1-bit gain at 138M is at least +0.10 on both sets and whose line reads at least +0.02 at 100B on both.
- If one exists, the "unsupported at web scale" verdict is reversed at that depth, and the hybrid is priced there. The time comes from E7b/E7d: 0.421 at top 100, 0.491 at top 200 and 0.740 at top 1,000 for 1/16 of the index; top 500 is measured first if needed.
- If none does, the verdict stands. Routing at this size stays untested either way.

## E7g results (22 Dec 2026, free GitHub runners, run 50954329777)

nDCG@10, DL21 / DL22. BM25 searches the whole index and returns its top 1,000; the hybrid re-ranks the first 100-1,000. Run data: [runs/phase7-e7g](runs/phase7-e7g).

| Passages | BM25 | 1-bit, top 100 | top 200 | top 500 | top 1,000 | int8, top 1,000 | BM25 recall@100 / @1,000 |
|---:|---|---|---|---|---|---|---|
| 3.0M | 0.448 / 0.262 | 0.631 / 0.518 | 0.637 / 0.525 | 0.639 / 0.528 | 0.641 / 0.524 | 0.666 / 0.552 | 0.52 / 0.88; 0.25 / 0.64 |
| 10.0M | 0.448 / 0.266 | 0.617 / 0.503 | 0.633 / 0.516 | 0.633 / 0.518 | 0.634 / 0.518 | 0.661 / 0.552 | 0.47 / 0.82; 0.22 / 0.57 |
| **138.4M** | 0.430 / 0.259 | 0.589 / 0.427 | **0.592 / 0.452** | 0.584 / 0.458 | 0.587 / 0.468 | **0.645 / 0.496** | 0.31 / 0.61; 0.13 / 0.32 |

| 1-bit hybrid's gain | Top 100 | Top 200 | Top 500 | Top 1,000 |
|---|---|---|---|---|
| At 138M, DL21 / DL22 | +0.159 / +0.167 | **+0.162 / +0.193** | +0.154 / +0.198 | +0.157 / +0.209 |
| Per 10x more passages | -0.014 / -0.054 | -0.017 / -0.044 | -0.023 / -0.042 | -0.023 / -0.033 |
| Line at 100B | +0.119 / **+0.014** | **+0.115 / +0.070** | +0.089 / +0.080 | +0.093 / +0.116 |

**What it shows**

1. **Re-ranking a little deeper fixes the decay.** Going from the top 100 to the top 200 lifts DL22 at 138M from 0.427 to 0.452. Its gain then shrinks 0.044 per 10x instead of 0.054, and its line reads +0.070 at 100B instead of +0.014.
2. **Verdict by the rule fixed before the run: reversed at the top 200.** It is the smallest depth whose gain at 138M is at least +0.10 on both sets and whose line reads at least +0.02 at 100B on both. The 1-bit hybrid is no longer marked unsupported at web scale. Routing at 138M is still untested.
3. **Deeper still helps DL22 but not DL21**, and int8 gains more from depth than 1 bit does: at the top 1,000, 0.645 / 0.496 against 0.587 / 0.468.
4. **The top 100 reproduces E7f exactly**, as predicted.

**Priced at 100B pages:** 1-bit vectors re-ranking the top 200 over 1/16 of the index.
- **Time:** 0.491, from E7d's repeated medians.
- **Quality** on DL19 / DL20 / dev: 0.561 / 0.517 / 0.234, at least exhaustive BM25 on all three.
- **Bill:** **$29,459/month at 50 queries/s**, against the base's $28,819. It is under $30k up to 51 queries/s, and $46.3k at 100 (base: $46.4k).
- **Correction (final engine, same day):** with the re-rank built into `se search` and the base timed in the same session, the setting needs 1.08x the base's query CPU. Its bill is **$32,395/month at 50 queries/s** (under $30k to 44 queries/s). The estimate above divided by a time unit measured in a different session.

**Predictions:** 5 of 6 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Top 100 identical to E7f | identical | identical | yes |
| BM25 recall@1000 at 138M | 0.50-0.70 / 0.25-0.40 | 0.612 / 0.324 | yes |
| Gain at 138M, top 1,000 vs top 100 | +0.01 to +0.05 on each | -0.002 / +0.042 | **no** (DL21) |
| DL22 shrink per 10x, top 1,000 | < 0.054 | 0.033 | yes |
| Line at 100B, top 1,000 | ≥ +0.02 on both | +0.093 / +0.116 | yes |
| Smallest depth passing | 200 or 500 | 200 | yes |
