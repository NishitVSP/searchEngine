# How to store the data: literature review

Companion to [PLAN.md](PLAN.md). Superseded as the evidence base by [LITERATURE.md](LITERATURE.md) (180 peer-reviewed papers). Several numbers below come from 2026 arXiv preprints that are not peer-reviewed; treat those as leads to verify. Question: for each kind of data a 100B-page search engine keeps, which representation is cheapest per page at acceptable quality and speed?

## What was read

| | Count |
|---|---:|
| Literature searches run | 23 |
| Abstracts screened | ~125 |
| Papers read in depth (targeted sections of the full text, for numbers) | 12 |
| Sources cited below | 36 |

"Read in depth" means the result tables and method sections, not cover to cover. Numbers below come from those papers; anything marked *estimate* is mine and still has to be measured.

## The data, and what it costs

| Data | Per page today (PLAN v2) | Where | Share of bill |
|---|---|---|---|
| Lexical index | ~160 B (estimate) | NVMe | largest |
| Dense vectors | 40 B | NVMe | large |
| Page text for snippets and rebuilds | 3.1 KB | HDD, 2 copies + off-site | second largest |
| Link graph | not stored | - | - |
| URL frontier and seen-set | ~8 B per known URL | HDD | small |
| Near-duplicate fingerprints | not specified | - | small |

## 1. Lexical index (the largest cost)

### Grounding the byte budget

The PLAN v2 estimate (216 B/page) was too low. Measured on ClueWeb09 (50M web pages), the index holds ~300 postings per page (14.9B postings in lists over 4,096 entries alone) [Pibiri & Venturini].

| Component | Bits/posting | Bytes/page | Source |
|---|---:|---:|---|
| Doc ids, Partitioned Elias-Fano, URL order | 4.99 | 187 | measured, ClueWeb09 [Dhulipala] |
| Doc ids, PEF, recursive graph bisection order | 4.34 | 163 | measured, ClueWeb09 [Dhulipala] |
| Doc ids, interpolative coding, bisection order | 3.50 | 131 | measured, ClueWeb09 [Dhulipala] |
| Quantized impacts | ~2.5 | ~94 | *estimate* |
| **Unpruned lexical, PEF + bisection** | | **~257** | |

Add per-page data, anchors, skip and block-max metadata and vectors, and the unpruned total is **~350 B/page, above the 300 B design budget** (still under the 768 B break-even). Static pruning moves from optional to required.

### Options compared

| Representation | Size | Speed | Verdict |
|---|---|---|---|
| **Doc-ordered inverted index, PEF, bisection reordering** | 4.34 bits/doc id on ClueWeb09 | ~1 ns per decoded integer | **Keep as the base format** |
| Same with interpolative coding (BIC) | 3.50 bits, 19% smaller | 5-6 ns per integer, ~5x slower | Only for rarely touched tail data |
| VByte / Opt-VByte | 9.2 / 5.7 bits | fastest decode | Rejected: up to 2x larger |
| Roaring bitmaps | 9.8 bits | fastest intersections | Rejected: 2x larger |
| **Document-centric static pruning** (keep the terms carrying 90% of each page's score) | index 18-82% smaller | 1.2-6.6x faster | **Adopt.** nDCG@10 drops 0.000-0.014 on TREC DL deep judgments across 3 engines [Song]. Measured on learned sparse models; must re-measure for BM25 on web pages |
| **Topical document ranges + anytime evaluation** | same | strict per-query time limit | **Adopt as the work-budget mechanism.** Beats impact-ordered indexes under a latency budget and keeps the doc-ordered format [Mackenzie 2021] |
| Impact-ordered, score-at-a-time | similar | predictable tail latency; on ClueWeb09B with 10% of postings, p99 51 ms vs 296 ms exhaustive [Mackenzie 2021] | Fallback if ranges underperform |
| Learned sparse (SPLADE family) | more postings per page | 1.3-6.3x BM25 latency on 9B web titles at NAVER [Won] | Head tier only, unless top-k term pruning keeps size flat |
| Learned term weights without expansion | same postings as BM25 | same as BM25 | **Try on the tail:** better weights, and they rank which terms to prune |
| Bit-sliced signatures (BitFunnel) | bigger, but simple bit rows | very fast boolean matching in RAM | Bing replaced its inverted index with it for cost [Goodwin]. Not for an NVMe tail; candidate for a small in-RAM fresh tier |
| Clustered "hierarchical BM25" | flat index ~400 B/page at 1B pages (LanceDB, synthetic vocabulary) | 16-term queries in 300 ms, 25-32 QPS on one server at 1B pages, visiting ~4% of clusters | Confirms the routing design. Visiting 5-10% of clusters recovers 0.83-0.92 of exhaustive result quality (measured at 500K pages only) [Deshpande] |
| Compressed self-index (FM-index family) | about the size of compressed text, replaces the text store | ranked top-k over word alphabets is slow and complex | Rejected |
| Generative retrieval (index stored in model weights) | 201M pages in a 9.7 GiB model, vs 412 GB of fp16 vectors | 2.3 GPU-ms per query | Rejected for now: trained on click logs we do not have, ~1,000 H200-hours to train, weaker than BM25 on rarely visited pages (14.3% vs 25.5% hit@1) [Xu]. Earlier work found scaling past millions of passages unsolved [Pradeep] |

## 2. Dense vectors

**The main risk.** Dense retrieval loses its edge as the index grows. On MS MARCO, the best dense model's error relative to BM25 rose from 43% at 10K passages to 87% at 8.8M; a model trained without hard negatives fell below BM25 at 8.8M. With 100M random-string passages added, random text outranked the relevant passage for 7-12% of queries for most dense models tested; for BM25, 0% [Reimers]. Low-bit codes add a floor: retrieval loss includes a log(corpus size) term that only finer precision or more dimensions reduce [Zhou].

| Representation | Bytes/page | Quality | Verdict |
|---|---:|---|---|
| 1-bit RaBitQ, 256 dims (PLAN v2) | 40 | generic quantizer with error bounds [Gao] | Superseded for the tail |
| **Ranking-trained binary codes (MHR)** | 16 / 32 | nDCG@10 0.502 / 0.556 averaged over 7 BEIR sets; float 0.637; product quantization at 16 B: 0.217 [Hua] | **Use if the tail keeps vectors:** 16-24 B instead of 40 |
| int8, projected dims | 128-512 | best at moderate budgets; binary has the worst floor [Zhou] | Head tier |
| IVF lists on SSD, centroids in RAM (SPANN) | vectors on disk | 90% recall@10 in ~1 ms with 32 GB RAM per 1B vectors; serves hundreds of billions of vectors in Bing [Chen] | **Index structure for the head tier** |
| Multi-vector (ColBERT, MUVERA, FLINT) | several vectors per page; FLINT 5-9x smaller than ColBERTv2 | strongest quality | Reranking the top candidates at most |
| Static embeddings (Model2Vec/Potion) | same as above | ~75% of SBERT on complex retrieval; 50K requests/s on CPU [Lansiaux] | Candidate to delete the GPU line |

**Decision:** lexical retrieval is the floor everywhere. Dense first-stage retrieval on the 5B head tier (int8, SPANN layout). On the 95B tail, vectors are off by default and earn their 16-24 B only if law X3 shows they help at measured scale.

## 3. Page text

| Representation | Size | Random access | Verdict |
|---|---|---|---|
| Per-page gzip (Common Crawl WET style) | ~3.1 KB/page | fast | PLAN v2 base |
| Per-document zlib on raw HTML | 24% of original | fast | - |
| lzma, 1 MB blocks | 10.8% | 22 docs/s from disk: too slow | Rejected |
| **Relative Lempel-Ziv**: one shared dictionary sampled from the collection | 9.3-13.5% of GOV2 with a 0.5-2 GB dictionary, depending on coding | ~110 random docs/s from a 2011 hard disk, faster than all block methods tested | **Adopt.** A dictionary built from 10% of the data loses under 1% compression, so it survives updates [Hoobin] |

GOV2 is raw HTML; extracted text has less boilerplate, so the gain over gzip will be smaller. *Estimate*: ~2.0 KB/page instead of 3.1 KB. Measured in Phase 1.

## 4. Link graph

PLAN v2 said a page-level link graph (trillions of edges) is too big and fell back to host-level rank. **That was wrong.** Web graphs compress to about 3 bits per link with the WebGraph format [Boldi & Vigna]; the uk-2014 crawl (788M pages, 47.6B links) is stored at 1.03 bits per link [LAW]. Recursive graph bisection improves this further [Dhulipala].

100B pages × ~50 links ≈ 5T links ≈ **0.6-1.9 TB**. That fits on the HDD frontier server already in the budget, so page-level PageRank (streaming passes over the compressed graph) and full anchor text cost nothing extra.

## 5. Smaller items

| Data | Choice | Why |
|---|---|---|
| Near-duplicates | MinHash during builds; a 64-bit SimHash (8 B) per page in the index to collapse near-duplicates at query time | MinHash is more accurate on set similarity [Shrivastava & Li]; SimHash is the cheapest to store |
| Fresh pages | Small in-memory index at ~2 bytes per posting, queryable at once, merged into compressed segments later | [Moffat & Mackenzie] |
| Tail passages | Drop low-quality passages before indexing with a learned quality score; >25% of a corpus pruned with no significant loss | [Chang] |

## 6. What this changes

| Change | Effect on 100B-page cost (cost_model.py) |
|---|---:|
| PLAN v2 base: 300 B index, 3.1 KB text | $19,954 |
| Grounded unpruned index (~350 B) | $21,423 |
| Pruned lexical + 24 B ranking-trained code (235 B) | $18,486 |
| Same, no vectors on the tail (211 B) | $17,752 |
| RLZ text store (2.0 KB, estimate) | $17,763 |
| **235 B index + RLZ text** | **$16,294** |
| Same, without the off-site text copy | $14,626 |

At 235 B and RLZ text, the claim survives a 1.84x price rise (was 1.5x) and stretches to 216B pages (was 160B). The base in PLAN.md stays at $19,954 until these are measured.

## 7. Experiments added to the plan

1. **Codec bake-off (Phase 2):** PEF vs interpolative vs Opt-VByte, URL order vs bisection order, document-centric pruning at 80/90/95% score mass. Output: bytes/page and ns/query for each.
2. **Text store bake-off (Phase 1):** per-page gzip vs zstd with dictionary vs RLZ on extracted text.
3. **Tail representation (Phase 4):** BM25 vs learned term weights with top-k pruning; with and without 16/24 B codes; measured as distractors grow (X3).
4. **Head tier vectors (Phase 4):** int8 vs binary codes in a SPANN-style layout.

## References

Read in depth:
- Pibiri & Venturini, [Techniques for Inverted Index Compression](https://arxiv.org/abs/1908.10598)
- Dhulipala et al., [Compressing Graphs and Indexes with Recursive Graph Bisection](https://arxiv.org/abs/1602.08820)
- Song et al., [Static Pruning Across Sparse Retrieval Regimes](https://arxiv.org/abs/2608.16309)
- Mackenzie, Petri & Moffat, [Anytime Ranking on Document-Ordered Indexes](https://arxiv.org/abs/2104.08976)
- Deshpande & Sundararaman, [Hierarchical BM25: Lexical Search at Billion-Document Scale](https://arxiv.org/abs/2608.00229)
- Won et al., [Efficiency and Effectiveness of SPLADE Models on Billion-Scale Web Document Titles](https://arxiv.org/abs/2511.22263)
- Reimers & Gurevych, [The Curse of Dense Low-Dimensional Information Retrieval for Large Index Sizes](https://arxiv.org/abs/2012.14210)
- Zhou et al., [Bit-Aware Scaling Laws for Memory-Bounded Dense Retrieval](https://arxiv.org/abs/2612.05551)
- Hua & Xiao, [Matryoshka Hash Representations](https://arxiv.org/abs/2609.07276)
- Chen et al., [SPANN: Billion-scale Approximate Nearest Neighbor Search](https://arxiv.org/abs/2111.08566)
- Xu et al., [Octen-WebGR: Scaling Generative Retrieval to 200 Million Web Pages](https://arxiv.org/abs/2610.35256)
- Hoobin, Puglisi & Zobel, [Relative Lempel-Ziv Factorization for Web Collections](https://arxiv.org/abs/1106.2587)

Abstract or summary only:
- Goodwin et al., [BitFunnel: Revisiting Signatures for Search](https://www.microsoft.com/en-us/research/publication/bitfunnel-revisiting-signatures-search/) (SIGIR 2017)
- Boldi & Vigna, [The WebGraph Framework](https://archives.iw3c2.org/www2004/proceedings/docs/1p595.pdf); [LAW datasets](https://law.di.unimi.it/datasets.php)
- Lassance et al., [A Static Pruning Study on Sparse Neural Retrievers](https://arxiv.org/abs/2304.12702)
- Mackenzie, Trotman & Lin, [Wacky Weights and Score-at-a-Time Evaluation](https://arxiv.org/abs/2110.11540)
- Moffat & Mackenzie, [Efficient Immediate-Access Dynamic Indexing](https://arxiv.org/abs/2211.06030)
- Chang et al., [Neural Passage Quality Estimation for Static Pruning](https://arxiv.org/abs/2407.12170)
- Basnet et al., [DeeperImpact](https://arxiv.org/abs/2405.17093)
- Formal et al., [SPLADE v2](https://arxiv.org/abs/2109.10086)
- Gao & Long, [RaBitQ](https://arxiv.org/abs/2405.12497)
- Zhan et al., [JPQ: Jointly Optimizing Query Encoder and Product Quantization](https://arxiv.org/abs/2108.00644)
- Dhulipala et al., [MUVERA](https://arxiv.org/abs/2405.19504)
- Handa et al., [FLINT: Fixed-budget Late Interaction](https://arxiv.org/abs/2610.27273)
- Yang et al., [Recast: Refinement-Centered ANN Search](https://arxiv.org/abs/2611.02765)
- Lansiaux et al., [SwiftEmbed: Static Token Embeddings](https://arxiv.org/abs/2510.24793)
- Pradeep et al., [How Does Generative Retrieval Scale to Millions of Passages?](https://arxiv.org/abs/2305.11841)
- Tay et al., [Differentiable Search Index](https://arxiv.org/abs/2202.06991)
- Gog, Moffat & Petri, [CSA++](https://arxiv.org/abs/1605.05404)
- Gagie, Navarro & Prezza, [Optimal-Time Text Indexing in BWT-runs Bounded Space](https://arxiv.org/abs/1705.10382)
- Petri et al., [Access Time Tradeoffs in Archive Compression](https://arxiv.org/abs/1602.08829)
- Shrivastava & Li, [In Defense of MinHash over SimHash](https://arxiv.org/abs/1407.4416)
- MacAvaney et al., [FlashRetrieve: GPU Sparse Retrieval](https://arxiv.org/abs/2612.04332)
- Bingmann et al., [COBS: Compact Bit-Sliced Signature Index](https://arxiv.org/abs/1905.09624)
- Feldman et al., [Random Index-Partitioning and Index Compression](https://arxiv.org/abs/1107.5661)
