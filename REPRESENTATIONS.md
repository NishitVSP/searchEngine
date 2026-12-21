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
