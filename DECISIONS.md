# Design decisions

**Status: decided 17 Dec 2026.** Every row marked **Pick** below is adopted, plus the AI layer in decision 13. [PLAN.md](PLAN.md) is built on these.

Each decision lists the options the literature supports, the evidence (IDs from [LITERATURE.md](LITERATURE.md)), and my pick. Decisions 1-9 are about structure and come from papers. Decisions 10-12 (language, libraries, tools) are engineering choices the papers only touch on; I say so where that is the case.

## 1. Lexical index layout

| Option | Evidence | Trade-off | |
|---|---|---|---|
| **A. Doc-ordered inverted index, BP doc-id reordering, block-max metadata** | A02, A03, A05, A13, B02, B10 | Standard in research and practice; supports pruning, updates, anytime stops | **Pick** |
| B. Impact-ordered, score-at-a-time | B06, B08 (comparison) | Predictable latency; lost to option A + topical ranges under time limits in B08 | Fallback |

**Phase 2 measurements:**
- **Graph bisection,** our implementation of A13, takes 5–10 minutes per 1M pages on the laptop. It runs on 1M-page chunks so memory stays at 1.4 GB.
- **Ordering does not change results;** it shrinks doc ids.
- **The anytime work budget (B08) needs it.** On MS MARCO with 16 of 64 doc-id ranges:
  - Bisected order: DL19 nDCG@10 0.505, against 0.425 in crawl order.
  - That is 2.7x faster than scoring every candidate.
  - Ranking ranges by bound is 28% faster than plain block-max MaxScore even with no budget.
| C. Bit-sliced signatures (BitFunnel) | E02 | Bing's production choice for cost; best when held in RAM; needs a separate ranking pass | Fresh tier candidate |
| D. Forward index + Block-Max Pruning | B11 | Fastest for learned sparse (SPLADE) models | Only if decision 3 picks SPLADE |

## 2. Posting codec

| Option | Evidence | Trade-off | |
|---|---|---|---|
| **Partitioned Elias-Fano** | A02, A03 | Best space/time trade-off in A02's benchmark | **Pick for the tail (NVMe-bound)** |
| **SIMD-BP128** | A05 | Fastest decode; somewhat larger | **Pick for the head tier (CPU-bound)** |
| Interpolative (BIC) | A02, A08 | Smallest, ~5x slower decode | Cold data only |
| VByte family | A06, A15 | Fast, up to 2x larger | No |

**Phase 2 measurements** ([RESULTS.md](RESULTS.md)):

*Doc ids after graph bisection, bits per posting:*

| Codec | MS MARCO | 1M FineWeb pages |
|---|---:|---:|
| SIMD-BP128 | 9.98 | 7.72 |
| Hybrid (per block, the smaller of BP128 and Elias-Fano) | 7.88 | |
| Elias-Fano per 128-posting block | | 6.38 |
| Interpolative (estimate) | 6.73 | 5.77 |

*Speed:* the hybrid codec's queries run ~15% slower than SIMD-BP128 with Elias-Fano's low bits on the SIMD unpacker, ~50% slower with a scalar unpacker.

*Picks:*
- **The hybrid codec is the production default.** At Phase 2's measured time per page the index fleet is storage-bound ([RESULTS.md](RESULTS.md)), so 9% fewer bytes beat 15% more CPU.
- **SIMD-BP128 for CPU-bound shards,** such as the head tier.
- Optimally partitioned EF stays a later candidate for the NVMe-bound tail.

**Impacts:** 8-bit stays. 6-bit loses nothing when every page is scored (MS MARCO dev MRR −0.3 pts), but under a work budget its coarser bounds order ranges worse: −3 pts DL19 at 16 of 64 ranges.

**Static pruning:** keep 95% of each page's score mass. That cuts postings 9% (MS MARCO) to 14% (FineWeb) at −0.2 to −2 pts nDCG@10. 90% costs more on DL20 and dev; 80% is too lossy.

## 3. Term weighting for first-stage retrieval

| Option | Evidence | Trade-off | |
|---|---|---|---|
| **BM25F over body, title, URL, anchors** | M06, B10 | No model inference over 100B pages; anchors drive navigational queries | **Pick as the floor** |
| **Learned term weights in the same index (DeepImpact-style)** | F03, F04 | Better quality, same index shape; needs one model pass per page | **Pick to test in Phase 4** |
| SPLADE++ (learned expansion) | F01, F02, B11 | Best quality; many more postings. With MaxScore, SPLADE top-10 took 120.6 ms vs 13.6-14.5 ms for lighter learned models (B11) | Head tier only |
| Document expansion with filtering | F06 | Better recall; grows the index | Head tier only |

## 4. Semantic (dense) layer

| Option | Evidence | Trade-off | |
|---|---|---|---|
| None on the tail | G06 | Dense advantage shrinks as the index grows | **Pick for 95B tail (default)** |
| **Compact codes trained for ranking** | G08, G09, I11 | ~30x smaller than float vectors at near full quality | **Pick to test on the tail** |
| **IVF lists on SSD, centroids in RAM** | I08 | Proven at very large scale in Bing | **Pick for the 5B head tier** |
| Graph index on SSD (DiskANN) | I07 | 1B vectors on one 64 GB node; graph updates are harder | Alternative to SPANN |
| Multi-vector (ColBERTv2) | H02, H03 | 20-36 bytes per token vector: petabytes at 100B pages | Reranking only |

## 5. Distribution

| Option | Evidence | Trade-off | |
|---|---|---|---|
| **Document-partitioned topical shards, search a few** | D04, D06, D07, D08 | Lower cost per query than exhaustive search at similar quality | **Pick** |
| **Head/tail tiers** | C08, C05, C06 | Most queries answered by the head | **Pick** |
| Random document partitioning, search all | D01 | Simplest, balanced load; every query touches every server | No: compute cost |
| Term partitioning | D15, D16 | Fewer servers per query; hard load balancing | No |

Plus, for all options: hedged requests (D02), selective parallelism for slow queries (D09), result and posting caches (D11, D12).

## 6. Ranking stack

| Stage | Pick | Evidence |
|---|---|---|
| Candidate fusion | Convex score combination (RRF as fallback) | J10, J11 |
| Learned ranker | LambdaMART in LightGBM, scored QuickScorer-style | J02, J04 |
| Optional reranker | Small cross-encoder (monoT5-style) on head queries only | J09 |
| Rejected | LLM reranking per query | J13: cost |

## 7. Crawler

| Option | Evidence | Trade-off | |
|---|---|---|---|
| **Own crawler on IRLbot principles** (disk-based URL-seen, host budgets, spam-resistant ordering) | K03, K05, K07 | One IRLbot server sustained 1,789 pages/s; we need ~8,400/s | **Pick** |
| Reuse BUbiNG (open source, Java) | K04 | Proven; adds a JVM service to operate | Fallback |
| Bootstrap from Common Crawl | P08 | Free starting corpus; no freshness control | **Pick for Phases 1-7** |

Dedupe: 64-bit SimHash (L03). Spam: link-based demotion (L06) plus content features (L07). Refresh: Poisson change model (K05).

## 8. Storage of text, graph and fresh pages

| Data | Pick | Evidence |
|---|---|---|
| Page text | **zstd per page with a 1 MB dictionary trained on sample pages, level 9.** Changed from RLZ by the Phase 1 bake-off on 1M FineWeb pages ([RESULTS.md](RESULTS.md)): 1,099 bytes/page vs 1,186 for RLZ with a 55 MB dictionary and 1,471 for gzip; 6.3 MB/s/core to compress, ~8 µs to decode one page | N01, N05 (RLZ, tested and dropped) |
| Snippets | Compressed document cache in RAM for hot pages | N02 |
| Link graph | WebGraph-style compression with reordering | M01, M02 |
| Fresh pages | In-memory index, single writer and many readers, merged later | E03, O04 |
| Index building | External-memory single-pass build, then merge | O01, O02 |
| URL-seen set | Disk-based batch checks (LSM / sorted runs) with a Bloom filter in front | K03, O06, O07 |

## 9. Evaluation

| Use | Pick | Evidence |
|---|---|---|
| Judged relevance | MS MARCO + TREC DL | P01, P02 |
| Zero-shot check | BEIR | P03 |
| Our own crawl, no labels | LLM relevance labels, hand-checked sample | P05 |
| Development corpus | FineWeb, then Common Crawl | P08 |
| Efficiency baseline | PISA | A17, A16 |

## 10. Language

Papers do not settle this. The evidence is what state-of-the-art systems are written in: BMP is Rust (B11), PISA is C++ (A17), BUbiNG is Java (K04).

| Option | For | Against | |
|---|---|---|---|
| **Rust** | Memory safety at C++ speed; SIMD; async I/O for the crawler; BMP shows SOTA IR work is being done in it | Smaller IR ecosystem than C++ or Java | **Pick** |
| C++ | PISA, FAISS and DiskANN are C++; fastest path to reuse them | Memory-safety bugs in a long-running network service | Reuse via FFI where needed |
| Java | Lucene, Anserini, BUbiNG | Garbage-collection pauses hurt p99 | Baselines only |
| Go | Simple concurrency | Weak SIMD, GC | No |

Python for experiments, model training and fitting the scaling laws.

## 11. Libraries (engineering choice)

| Need | Option to evaluate |
|---|---|
| Async networking, HTTP server | tokio, hyper, axum |
| HTTP client for the crawler | reqwest or hyper directly |
| Memory-mapped index files | memmap2 |
| Data parallelism in builders | rayon |
| Integer codecs | bitpacking (SIMD-BP128); own PEF implementation, checked against PISA |
| Term dictionary | fst |
| Compression | zstd with trained dictionaries (RLZ tested in Phase 1, dropped) |
| Model inference (embeddings, term weights, rerankers) | ort (ONNX Runtime) or candle |
| Ranker training | LightGBM (Python), model exported for Rust scoring |
| Benchmarks | criterion |

## 12. Tools

| Need | Option to evaluate |
|---|---|
| Baselines | PISA (C++), Anserini (Lucene) |
| Index interchange with baselines | CIFF (common index file format) |
| Evaluation | ir_datasets, ir-measures |
| Experiments and fits | Python: polars, numpy, scipy |
| Servers | Hetzner dedicated (see PLAN.md) |
| Provisioning | Ansible |
| Monitoring | Prometheus + Grafana |
| Model training | PyTorch + Hugging Face; export to ONNX for Rust inference |
| GPU hours for training (development) | Laptop RTX 3050 and free Google Colab T4s, $0. The production cost model keeps hourly Hetzner GPUs for retraining. |
| Scale experiments (Phase 3) | Free GitHub Actions runners (20 in parallel) and the laptop; no paid servers |

## 13. AI in the structure

Rule: use models where they shrink or replace a data structure, or decide where work is spent. No large-model call per query over 100B pages.

| | Component | What the model replaces | Evidence | Cost/month | Risk | |
|---|---|---|---|---:|---|---|
| AI-1 | Page encoder: one small multitask model per page outputs term weights, quality score, 24 B semantic code, shard ID | Hand-tuned weights, quality heuristics, separate embedder and clustering | F03, R05, P08, G09, R06 | $1,004 (4 GPUs) | Throughput below 2,500 pages/s per GPU | **Pick** |
| AI-2 | Learned router: query → ranked shards | Statistical shard selection | D17; baselines D04, D08; R09 | in router CPUs | No gain over statistical routing | **Pick** |
| AI-3 | Generative navigational index: model weights map a query to one of ~200M page IDs | URL lookup for navigational queries | Q01, R08, R09; limits Q02; preprint Octen-WebGR (201M pages in 9.7 GiB) | $502 (2 GPUs) | No click logs: trained on anchor text and synthetic queries instead | **Pick, as an experiment** with a drop rule |
| AI-4 | Learned data structures: learned index for URL → doc id and doc id → text offset; learned Bloom filter; learned posting codec | B-trees, hash maps, Bloom filters, hand-made codecs | R01, R02, R03, R04, A19 | none | Small gains | **Pick to test**; kept only if measured better |
| AI-5 | Ranker trained on LLM labels and LLM-written queries | Human labels | P05, R06, R07, J02 | in retraining budget | Label bias | **Pick** |
| - | Retraining on hourly rented GPUs | - | - | $600 | | **Pick** |
| No | LLM-written answer per query | - | - | far over budget at 100 QPS | | Not now |
| No | Generative retrieval over all 100B pages | - | Q02 | - | Unsolved beyond millions of passages | No |

Effect on the claim (cost_model.py): the AI layer adds ~$1.9k/month with contingency. With Phase 1's measured inputs the base is $23,884. If the learned router halves the share of the index each query scans, P(under $30k) goes from 29% to 78%.

Papers to read in full next: mark them in the `your_pick` column of [literature.csv](literature.csv).
