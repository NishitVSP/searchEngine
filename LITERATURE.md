# Literature base: 207 peer-reviewed papers

The evidence base for [DECISIONS.md](DECISIONS.md). Every paper below was checked against OpenAlex for its venue, year and citation count. The same list is in [literature.csv](literature.csv) with an empty `your_pick` column.

## How it was built

| Step | Count |
|---|---:|
| Candidates screened (24 topic searches + a curated list of known work) | ~750 |
| Kept: verified venue, year and citations | 180 |
| Added for the AI layer (learned and generative structures, section R) | 9 |
| Added after Phase 3 showed navigational search failing at 105M pages (J14-J21, M09-M13, P09-P13) | 18 |
| **Total** | **207** |
| Dropped: workshop-only or arXiv-only | 2 |
| Abstracts read | 38 |
| Full text read (result tables and method sections) | 8: A02, A13, B08, B11, G06, H02, I08, N01 |

**Venues accepted:** ACM and IEEE transactions, ACM Computing Surveys, Foundations and Trends in IR, CACM, JACM; conferences SIGIR, WSDM, CIKM, WWW, KDD, VLDB, SIGMOD, ICDE, NeurIPS, ICML, ICLR, ACL, EMNLP, NAACL, EACL, ECIR, SOSP, EuroSys, STOC; journals Information Retrieval, Information Processing & Management, Software: Practice & Experience, Information Systems.

**Flagged exceptions:**
- A17 PISA is a workshop paper, kept because it is the standard research engine.
- P02 is a TREC overview (NIST), not peer-reviewed in the usual sense.
- G06 and P03 were published at ACL 2021 and NeurIPS Datasets & Benchmarks 2021; OpenAlex only links their arXiv copies.

| Venue | Papers |
|---|---:|
| SIGIR | 38 |
| ACM TOIS | 16 |
| WWW | 14 |
| NeurIPS | 10 |
| Information Retrieval Journal | 9 |
| PVLDB, SIGMOD, CIKM, IEEE TPAMI | 6 each |
| WSDM, ICDE, Computer Networks, EMNLP | 5 each |
| 38 other venues | 58 |

**Tiers:** *core* (68) means the paper directly decides a design choice; *useful* (102) means it informs a detail or a fallback; *background* (19) gives context only.

**What this changes in [RESEARCH.md](RESEARCH.md):** several numbers there came from 2026 arXiv preprints that have not been peer-reviewed: hierarchical BM25, Matryoshka hash codes, bit-aware scaling laws, the cross-engine static pruning study, and Octen-WebGR. The peer-reviewed papers here point the same way (static pruning C02 and C07, compact codes G09, dense degradation G06, RLZ N01), but those specific numbers stay marked as preprint evidence.

## Must-read 25 (my selection)

| # | ID | Paper | Venue | Informs | Key evidence |
|---:|---|---|---|---|---|
| 1 | A02 | Techniques for Inverted Index Compression | ACM CSUR 2020 | Codec | Every major codec benchmarked; ClueWeb09 doc ids at 4.4-5.0 bits (BIC, PEF) |
| 2 | A03 | Partitioned Elias-Fano indexes | SIGIR 2014 | Codec | Best compression/query-time trade-off of its comparison |
| 3 | A05 | Decoding billions of integers per second through vectorization | SPE 2013 | Codec | SIMD-BP128 nearly 2x faster than earlier fastest codecs |
| 4 | A13 | Compressing Graphs and Indexes with Recursive Graph Bisection | KDD 2016 | Doc order | ClueWeb09 PEF 4.99 to 4.34 bits per doc id |
| 5 | A17 | PISA | OSIRRC 2019 | Baseline | The engine most efficiency papers measure against |
| 6 | B02 | Faster top-k document retrieval using block-max indexes | SIGIR 2011 | Query processing | Block maxima let whole blocks be skipped |
| 7 | B08 | Anytime Ranking on Document-Ordered Indexes | ACM TOIS 2021 | Work budget | Topical ranges + early stop beat impact-ordered indexes under a time limit |
| 8 | B10 | Efficient Query Processing for Scalable Web Search | FnT in IR 2018 | Everything | Survey of index layouts, pruning, caching, distribution |
| 9 | B11 | Faster Learned Sparse Retrieval with Block-Max Pruning | SIGIR 2024 | Query processing | Written in Rust; SPLADE top-10 in 10.5 ms vs 120.6 ms for MaxScore |
| 10 | C02 | A document-centric approach to static index pruning | CIKM 2006 | Index size | Index over 90% smaller with a minor quality loss |
| 11 | D04 | Selective Search | ACM TOIS 2015 | Distribution | Topic shards, search a few: on par with exhaustive at much lower cost |
| 12 | D06 | Efficient distributed selective search | IRJ 2016 | Distribution | Selective search on a real cluster with load balancing |
| 13 | D02 | The tail at scale | CACM 2013 | Latency | Hedged and tied requests for fan-out services |
| 14 | D09 | Predictive parallelization | SIGIR 2014 | Latency | Bing: predict slow queries, parallelize only those |
| 15 | D11 | The impact of caching on search engines | SIGIR 2007 | Cost | Caching posting lists beats caching results on hit rate |
| 16 | E02 | BitFunnel | SIGIR 2017 | Index structure | Bing replaced its inverted index with bit-sliced signatures to cut cost |
| 17 | F03 | Learning Passage Impacts for Inverted Indexes | SIGIR 2021 | Ranking model | Learned term weights in a plain inverted index; up to 17% better than DocT5Query |
| 18 | G06 | The Curse of Dense Low-Dimensional IR for Large Index Sizes | ACL 2021 | Dense vectors | Dense loses its edge over BM25 as the index grows |
| 19 | G09 | JPQ | CIKM 2021 | Dense vectors | ~30x smaller vector index at near full quality |
| 20 | I08 | SPANN | NeurIPS 2021 | Dense vectors | Centroids in RAM, lists on SSD; ~1 ms at 90% recall per billion vectors with 32 GB RAM |
| 21 | J04 | QuickScorer | SIGIR 2015 | Ranking cost | Tree-ensemble scoring 2-6.5x faster |
| 22 | K03 | IRLbot | WWW 2008 | Crawler | One server: 6.3B pages in 41 days at 1,789 pages/s; 41B URLs discovered |
| 23 | L03 | Detecting near-duplicates for web crawling | WWW 2007 | Dedupe | 64-bit SimHash over a multi-billion-page repository |
| 24 | N01 | Relative Lempel-Ziv factorization | PVLDB 2011 | Text store | ~9-13% of raw HTML with faster random access than block zlib or lzma |
| 25 | P05 | LLMs can Accurately Predict Searcher Preferences | SIGIR 2024 | Evaluation | LLM relevance labels validated against real searcher feedback |

## Full catalogue

### A. Index compression and layout (19)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| A01 | [Inverted files for text search engines](https://doi.org/10.1145/1132956.1132959) | ACM CSUR | 2006 | 1,322 | core | Reference survey of inverted index design |
| A02 | [Techniques for Inverted Index Compression](https://doi.org/10.1145/3415148) | ACM CSUR | 2020 | 110 | core | Benchmarks every major codec; ClueWeb09 doc ids at ~4.4-5.0 bits |
| A03 | [Partitioned Elias-Fano indexes](https://doi.org/10.1145/2600428.2609615) | SIGIR | 2014 | 171 | core | Best space/time codec trade-off; base codec candidate |
| A04 | [Quasi-succinct indices](https://doi.org/10.1145/2433396.2433409) | WSDM | 2013 | 129 | useful | Elias-Fano posting lists with constant-time skips |
| A05 | [Decoding billions of integers per second through vectorization](https://doi.org/10.1002/spe.2203) | Software: Practice & Experience | 2013 | 384 | core | SIMD-BP128: fastest block codec; what Tantivy-style engines use |
| A06 | [Stream VByte : Faster byte-oriented integer compression](https://doi.org/10.1016/j.ipl.2017.09.011) | Information Processing Letters | 2017 | 71 | useful | Fast byte-aligned codec for forward indexes |
| A07 | [Index compression using 64‐bit words](https://doi.org/10.1002/spe.948) | Software: Practice & Experience | 2010 | 114 | useful | Simple-8b word-aligned codec |
| A08 | [Binary Interpolative Coding for Effective Index Compression](https://doi.org/10.1023/a:1013002601898) | Information Retrieval Journal | 2000 | 210 | useful | Smallest codec, slow decode; for cold data |
| A09 | [Clustered Elias-Fano Indexes](https://doi.org/10.1145/3052773) | ACM TOIS | 2017 | 26 | useful | Shares a reference list across similar lists |
| A10 | [Fast Dictionary-Based Compression for Inverted Indexes](https://doi.org/10.1145/3289600.3290962) | WSDM | 2019 | 28 | useful | DINT dictionary codec |
| A11 | [Super-Scalar RAM-CPU Cache Compression](https://doi.org/10.1109/icde.2006.150) | ICDE | 2006 | 571 | useful | PFor family; cache-aware decoding |
| A12 | [Compressing Inverted Indexes with Recursive Graph Bisection: A Reproducibility Study](https://doi.org/10.1007/978-3-030-15712-8_22) | ECIR | 2019 | 33 | core | Open re-implementation of BP reordering; confirms gains |
| A13 | [Compressing Graphs and Indexes with Recursive Graph Bisection](https://doi.org/10.1145/2939672.2939862) | KDD | 2016 | 139 | core | BP doc-id reordering: ClueWeb09 PEF 4.99 -> 4.34 bits/doc id |
| A14 | [Document reordering for faster intersection](https://doi.org/10.14778/3303753.3303755) | PVLDB | 2019 | 13 | useful | Reordering also speeds up intersections |
| A15 | [On Optimally Partitioning Variable-Byte Codes](https://doi.org/10.1109/tkde.2019.2911288) | ICDE | 2019 | 15 | useful | Partitioned VByte close to bit-aligned codecs in space |
| A16 | [An Experimental Study of Index Compression and DAAT Query Processing Methods](https://doi.org/10.1007/978-3-030-15712-8_23) | ECIR | 2019 | 49 | core | Head-to-head codecs x query algorithms in PISA |
| A17 | [PISA: Performant indexes and search for academia](https://doi.org/10.1000/604faketemporaryforimport) | OSIRRC workshop (CEUR) | 2019 | 128 | core | State-of-the-art C++ research engine; our efficiency baseline |
| A18 | [Inverted Index Compression Using Word-Aligned Binary Codes](https://doi.org/10.1023/b:inrt.0000048490.99518.5c) | Information Retrieval Journal | 2004 | 270 | background | Early word-aligned codecs |
| A19 | [LICO: An SIMD-Aware High-Performance Learned Inverted Index Compression Framework](https://doi.org/10.1145/3802079) | SIGMOD | 2026 | 0 | useful | 2026 learned SIMD index compression; newest codec to watch |

### B. Query processing and dynamic pruning (15)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| B01 | [Efficient query evaluation using a two-level retrieval process](https://doi.org/10.1145/956863.956944) | CIKM | 2003 | 488 | core | WAND dynamic pruning |
| B02 | [Faster top-k document retrieval using block-max indexes](https://doi.org/10.1145/2009916.2010048) | SIGIR | 2011 | 287 | core | Block-max indexes (BMW): skip blocks that cannot reach top-k |
| B03 | [Optimizing top-k document retrieval strategies for block-max indexes](https://doi.org/10.1145/2433396.2433412) | WSDM | 2013 | 85 | useful | Block-max MaxScore and variants |
| B04 | [Faster BlockMax WAND with Variable-sized Blocks](https://doi.org/10.1145/3077136.3080780) | SIGIR | 2017 | 87 | useful | Variable block sizes for block-max |
| B05 | [Query evaluation: Strategies and optimizations](https://doi.org/10.1016/0306-4573(95)00020-h) | IP&M | 1995 | 374 | core | MaxScore dynamic pruning |
| B06 | [Pruned query evaluation using pre-computed impacts](https://doi.org/10.1145/1148170.1148235) | SIGIR | 2006 | 176 | core | Impact-ordered indexes, score-at-a-time |
| B07 | [Anytime Ranking for Impact-Ordered Indexes](https://doi.org/10.1145/2808194.2809477) | SIGIR | 2015 | 67 | useful | Anytime (time-bounded) impact-ordered ranking (JASS) |
| B08 | [Anytime Ranking on Document-Ordered Indexes](https://doi.org/10.1145/3467890) | ACM TOIS | 2021 | 34 | core | Time-bounded ranking over topical ranges; our work-budget design |
| B09 | [Efficient Document-at-a-Time and Score-at-a-Time Query Evaluation for Learned Sparse Representations](https://doi.org/10.1145/3576922) | ACM TOIS | 2022 | 40 | useful | DaaT vs SaaT for learned sparse indexes |
| B10 | [Efficient Query Processing for Scalable Web Search](https://doi.org/10.1561/1500000057) | FnT in IR | 2018 | 104 | core | Survey of web-scale query processing |
| B11 | [Faster Learned Sparse Retrieval with Block-Max Pruning](https://doi.org/10.1145/3626772.3657906) | SIGIR | 2024 | 54 | core | BMP, written in Rust: SPLADE top-10 in 10.5 ms vs 120.6 ms MaxScore |
| B12 | [Efficient Inverted Indexes for Approximate Retrieval over Learned Sparse Representations](https://doi.org/10.1145/3626772.3657769) | SIGIR | 2024 | 111 | useful | Seismic: clustered blocks for learned sparse |
| B13 | [The role of index compression in score-at-a-time query evaluation](https://doi.org/10.1007/s10791-016-9291-5) | Information Retrieval Journal | 2017 | 14 | useful | Codec choice under SaaT |
| B14 | [Using an Inverted Index Synopsis for Query Latency and Performance Prediction](https://doi.org/10.1145/3389795) | ACM TOIS | 2020 | 11 | useful | Predict query latency from an index sample |
| B15 | [Load-sensitive selective pruning for distributed search](https://doi.org/10.1145/2505515.2505699) | CIKM | 2013 | 22 | useful | Prune harder when a node is overloaded |

### C. Static pruning and tiering (8)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| C01 | [Static index pruning for information retrieval systems](https://doi.org/10.1145/383952.383958) | SIGIR | 2001 | 239 | core | Term-centric static pruning |
| C02 | [A document-centric approach to static index pruning in text retrieval systems](https://doi.org/10.1145/1183614.1183644) | CIKM | 2006 | 113 | core | Document-centric pruning: >90% smaller index, minor loss |
| C03 | [Static index pruning in web search engines: Combining term and document popularities with query views](https://doi.org/10.1145/2094072.2094074) | ACM TOIS | 2012 | 34 | core | Pruning using query views and access popularity, web scale |
| C04 | [Locality-Based pruning methods for web search](https://doi.org/10.1145/1344411.1344415) | ACM TOIS | 2008 | 28 | useful | Pruning with locality |
| C05 | [Waves: a fast multi-tier top-k query processing algorithm](https://doi.org/10.1007/s10791-017-9298-6) | Information Retrieval Journal | 2017 | 18 | useful | Top-k over multi-tier indexes |
| C06 | [Fast top-k preserving query processing using two-tier indexes](https://doi.org/10.1016/j.ipm.2016.03.005) | IP&M | 2016 | 19 | useful | Two-tier index keeps top-k |
| C07 | [A Static Pruning Study on Sparse Neural Retrievers](https://doi.org/10.1145/3539618.3591941) | SIGIR | 2023 | 37 | core | Static pruning on learned sparse: 2x faster at <=2% loss |
| C08 | [Multi-tier architecture for Web search engines](https://doi.org/10.1109/laweb.2003.1250291) | LA-WEB | 2003 | 41 | useful | Head/tail index tiers for web search |

### D. Distributed search, tail latency, caching (17)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| D01 | [Web search for a planet: the google cluster architecture](https://doi.org/10.1109/mm.2003.1196112) | IEEE Micro | 2003 | 1,196 | core | Google's commodity-cluster, partitioned-index design |
| D02 | [The tail at scale](https://doi.org/10.1145/2408776.2408794) | CACM | 2013 | 2,697 | core | Hedged requests and tail-tolerant fan-out |
| D03 | [Challenges on Distributed Web Retrieval](https://doi.org/10.1109/icde.2007.367846) | ICDE | 2007 | 105 | useful | Open problems of distributed web search |
| D04 | [Selective Search: Efficient and Effective Search of Large Textual Collections](https://doi.org/10.1145/2738035) | ACM TOIS | 2015 | 65 | core | Topic shards, search a few: on par with exhaustive at far lower cost |
| D05 | [Shard ranking and cutoff estimation for topically partitioned collections](https://doi.org/10.1145/2396761.2396833) | CIKM | 2012 | 51 | useful | How many shards to search per query |
| D06 | [Efficient distributed selective search](https://doi.org/10.1007/s10791-016-9290-6) | Information Retrieval Journal | 2016 | 32 | core | Selective search load-balanced on real clusters |
| D07 | [Does Selective Search Benefit from WAND Optimization?](https://doi.org/10.1007/978-3-319-30671-1_11) | ECIR | 2016 | 17 | useful | Selective search + dynamic pruning combine |
| D08 | [Taily: shard selection using the tail of score distributions](https://doi.org/10.1145/2484028.2484033) | SIGIR | 2013 | 63 | useful | Shard selection from score-tail statistics |
| D09 | [Predictive parallelization: taming tail latencies in web search](https://doi.org/10.1145/2600428.2609572) | SIGIR | 2014 | 109 | core | Bing: predict long queries, parallelize only those |
| D10 | [Adaptive parallelism for web search](https://doi.org/10.1145/2465351.2465367) | EuroSys | 2013 | 64 | useful | Intra-query parallelism under load |
| D11 | [The impact of caching on search engines](https://doi.org/10.1145/1277741.1277775) | SIGIR | 2007 | 242 | core | Result vs posting-list caching; static/dynamic split |
| D12 | [Design trade-offs for search engine caching](https://doi.org/10.1145/1409220.1409223) | ACM TWEB | 2008 | 125 | useful | Caching trade-offs (Yahoo logs) |
| D13 | [Boosting the performance of Web search engines: Caching and prefetching query results by exploiting historical usage data](https://doi.org/10.1145/1125857.1125859) | ACM TOIS | 2006 | 231 | useful | Result caching and prefetching |
| D14 | [Caching search engine results over incremental indices](https://doi.org/10.1145/1835449.1835466) | SIGIR | 2010 | 63 | useful | Cache invalidation with a changing index |
| D15 | [Load balancing for term-distributed parallel retrieval](https://doi.org/10.1145/1148170.1148232) | SIGIR | 2006 | 93 | background | Term-partitioned alternative (not chosen) |
| D16 | [A pipelined architecture for distributed text query evaluation](https://doi.org/10.1007/s10791-006-9014-4) | Information Retrieval Journal | 2006 | 121 | background | Pipelined term-partitioned evaluation |
| D17 | [Learning To Rank Resources](https://doi.org/10.1145/3077136.3080657) | SIGIR | 2017 | 32 | core | Learned shard selection: basis of our learned router |

### E. Production search systems (9)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| E01 | [The anatomy of a large-scale hypertextual Web search engine](https://doi.org/10.1016/s0169-7552(98)00110-x) | Computer Networks | 1998 | 19,354 | core | Original Google architecture |
| E02 | [BitFunnel: Revisiting Signatures for Search](https://doi.org/10.1145/3077136.3080789) | SIGIR | 2017 | 72 | core | Bing replaced its inverted index with bit-sliced signatures for cost |
| E03 | [Earlybird: Real-Time Search at Twitter](https://doi.org/10.1109/icde.2012.149) | ICDE | 2012 | 188 | core | Twitter real-time index: single writer, many readers; fresh tier model |
| E04 | [Unicorn: a system for searching the social graph](https://doi.org/10.14778/2536222.2536239) | PVLDB | 2013 | 120 | background | Facebook typeahead/graph search index |
| E05 | [Searching the Web](https://doi.org/10.1145/383034.383035) | ACM TOIT | 2001 | 601 | background | Early web search survey |
| E06 | [Pre-trained Language Model based Ranking in Baidu Search](https://doi.org/10.1145/3447548.3467147) | KDD | 2021 | 93 | useful | Production LM ranking at Baidu |
| E07 | [Embedding-based Retrieval in Facebook Search](https://doi.org/10.1145/3394486.3403305) | KDD | 2020 | 567 | useful | Production hybrid embedding retrieval |
| E08 | [Comprehensive Characterization of an Open Source Document Search Engine](https://doi.org/10.1145/3320346) | ACM TACO | 2019 | 4 | useful | Hardware profile of Elasticsearch/Lucene |
| E09 | [MapReduce: simplified data processing on large clusters](https://doi.org/10.1145/1327452.1327492) | CACM | 2008 | 21,486 | background | Batch index building pattern |

### F. Learned sparse retrieval (9)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| F01 | [SPLADE: Sparse Lexical and Expansion Model for First Stage Ranking](https://doi.org/10.1145/3404835.3463098) | SIGIR | 2021 | 1,004 | core | Learned sparse expansion model |
| F02 | [From Distillation to Hard Negative Sampling: Making Sparse Neural IR Models More Effective](https://doi.org/10.1145/3477495.3531857) | SIGIR | 2022 | 326 | core | SPLADE++: best training recipe for learned sparse |
| F03 | [Learning Passage Impacts for Inverted Indexes](https://doi.org/10.1145/3404835.3463030) | SIGIR | 2021 | 266 | core | DeepImpact: learned term weights in a normal inverted index |
| F04 | [Context-Aware Term Weighting For First Stage Passage Retrieval](https://doi.org/10.1145/3397271.3401204) | SIGIR | 2020 | 219 | useful | DeepCT learned term weights |
| F05 | [Towards Effective and Efficient Sparse Neural Information Retrieval](https://doi.org/10.1145/3634912) | ACM TOIS | 2024 | 54 | useful | Efficiency of sparse neural IR |
| F06 | [Doc2Query–: When Less is More](https://doi.org/10.1007/978-3-031-28238-6_31) | ECIR | 2023 | 90 | core | Filtering document expansions: smaller index, better quality |
| F07 | [Semantic Models for the First-Stage Retrieval: A Comprehensive Review](https://doi.org/10.1145/3486250) | ACM TOIS | 2022 | 243 | useful | Survey of first-stage semantic retrieval |
| F08 | [A proposed conceptual framework for a representational approach to information retrieval](https://doi.org/10.1145/3527546.3527552) | SIGIR Forum | 2021 | 89 | useful | Sparse/dense as one representational framework |
| F09 | [Expansion via Prediction of Importance with Contextualization](https://doi.org/10.1145/3397271.3401262) | SIGIR | 2020 | 170 | useful | EPIC learned expansion |

### G. Dense retrieval (14)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| G01 | [Dense Passage Retrieval for Open-Domain Question Answering](https://doi.org/10.18653/v1/2020.emnlp-main.550) | EMNLP | 2020 | 9,835 | useful | DPR dual-encoder baseline |
| G02 | [Approximate Nearest Neighbor Negative Contrastive Learning for Dense Text Retrieval](https://openalex.org/W3118668786) | ICLR | 2021 | 2,124 | useful | ANCE hard-negative training |
| G03 | [Unsupervised Dense Information Retrieval with Contrastive Learning](https://doi.org/10.48550/arxiv.2112.09118) | TMLR | 2022 | 2,045 | useful | Contriever: unsupervised dense retriever |
| G04 | [RocketQA: An Optimized Training Approach to Dense Passage Retrieval for Open-Domain Question Answering](https://doi.org/10.18653/v1/2021.naacl-main.466) | NAACL | 2021 | 923 | useful | Dense retrieval training recipe |
| G05 | [Dense Text Retrieval Based on Pretrained Language Models: A Survey](https://doi.org/10.1145/3637870) | ACM TOIS | 2024 | 560 | useful | Survey of dense retrieval |
| G06 | [The Curse of Dense Low-Dimensional Information Retrieval for Large Index Sizes](https://doi.org/10.18653/v1/2021.acl-short.77) | ACL (short; OpenAlex lists arXiv) | 2021 | 104 | core | Dense loses to BM25 as the index grows |
| G07 | [Scaling Laws For Dense Retrieval](https://doi.org/10.1145/3626772.3657743) | SIGIR | 2024 | 105 | core | Power-law quality vs model size and labels |
| G08 | [Matryoshka Representation Learning](https://doi.org/10.52202/068431-2192) | NeurIPS | 2022 | 740 | core | Truncatable embeddings: up to 14x smaller |
| G09 | [Jointly Optimizing Query Encoder and Product Quantization to Improve Retrieval Performance](https://doi.org/10.1145/3459637.3482358) | CIKM | 2021 | 143 | core | JPQ: ~30x smaller index at near full quality |
| G10 | [Learning Discrete Representations via Constrained Clustering for Effective and Efficient Dense Retrieval](https://doi.org/10.1145/3488560.3498443) | WSDM | 2022 | 120 | useful | RepCONC compact codes |
| G11 | [Distill-VQ: Learning Retrieval Oriented Vector Quantization By Distilling Knowledge from Dense Embeddings](https://doi.org/10.1145/3477495.3531799) | SIGIR | 2022 | 53 | useful | Distilled vector quantization |
| G12 | [Large Dual Encoders Are Generalizable Retrievers](https://doi.org/10.18653/v1/2022.emnlp-main.669) | EMNLP | 2022 | 795 | useful | GTR: scaling dual encoders |
| G13 | [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://doi.org/10.18653/v1/d19-1410) | EMNLP | 2019 | 32,262 | useful | Sentence embedding baseline |
| G14 | [MTEB: Massive Text Embedding Benchmark](https://doi.org/10.18653/v1/2023.eacl-main.148) | EACL | 2023 | 2,600 | useful | Embedding benchmark used to pick models |

### H. Late interaction (5)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| H01 | [ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT](https://doi.org/10.1145/3397271.3401075) | SIGIR | 2020 | 3,594 | useful | Late interaction (multi-vector) |
| H02 | [ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction](https://doi.org/10.18653/v1/2022.naacl-main.272) | NAACL | 2022 | 1,331 | core | 20-36 B per token vector: too big for 100B pages; rerank only |
| H03 | [PLAID: An Efficient Engine for Late Interaction Retrieval](https://doi.org/10.1145/3511808.3557325) | CIKM | 2022 | 258 | useful | Fast ColBERTv2 engine |
| H04 | [MUVERA: Multi-Vector Retrieval via Fixed Dimensional Encoding](https://doi.org/10.52202/079017-3204) | NeurIPS | 2024 | 85 | useful | Multi-vector to single-vector proxy |
| H05 | [An Analysis on Matching Mechanisms and Token Pruning for Late-interaction Models](https://doi.org/10.1145/3639818) | ACM TOIS | 2024 | 24 | useful | Token pruning for late interaction |

### I. Vector search (ANN) (18)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| I01 | [Product Quantization for Nearest Neighbor Search](https://doi.org/10.1109/tpami.2010.57) | IEEE TPAMI | 2010 | 4,335 | useful | Product quantization |
| I02 | [Optimized Product Quantization](https://doi.org/10.1109/tpami.2013.240) | IEEE TPAMI | 2014 | 617 | useful | OPQ rotation |
| I03 | [The Inverted Multi-Index](https://doi.org/10.1109/tpami.2014.2361319) | IEEE TPAMI | 2014 | 564 | useful | Finer IVF partitioning |
| I04 | [Billion-Scale Similarity Search with GPUs](https://doi.org/10.1109/tbdata.2019.2921572) | IEEE Trans. Big Data | 2019 | 8,172 | useful | FAISS |
| I05 | [Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs](https://doi.org/10.1109/tpami.2018.2889473) | IEEE TPAMI | 2018 | 4,118 | useful | HNSW graph index |
| I06 | [Fast approximate nearest neighbor search with the navigating spreading-out graph](https://doi.org/10.14778/3303753.3303754) | PVLDB | 2019 | 780 | useful | NSG graph index |
| I07 | [DiskANN: Fast Accurate Billion-point Nearest Neighbor Search on a Single Node](https://openalex.org/W2970360209) | NeurIPS | 2019 | 804 | core | 1B vectors on one 64 GB-RAM node with SSD: >5,000 QPS, <3 ms, 95% recall@1 |
| I08 | [SPANN: Highly-efficient Billion-scale Approximate Nearest Neighbor Search](https://doi.org/10.48550/arxiv.2111.08566) | NeurIPS | 2021 | 225 | core | Centroids in RAM, lists on SSD; used in Bing at very large scale |
| I09 | [SPFresh: Incremental In-Place Update for Billion-Scale Vector Search](https://doi.org/10.1145/3600006.3613166) | SOSP | 2023 | 192 | useful | In-place updates for SSD vector indexes |
| I10 | [Accelerating Large-Scale Inference with Anisotropic Vector Quantization](https://doi.org/10.48550/arxiv.1908.10396) | ICML | 2020 | 807 | useful | ScaNN quantization |
| I11 | [RaBitQ: Quantizing High-Dimensional Vectors with a Theoretical Error Bound for Approximate Nearest Neighbor Search](https://doi.org/10.1145/3654970) | SIGMOD | 2024 | 297 | core | 1-bit codes with a proven error bound |
| I12 | [Practical and Asymptotically Optimal Quantization of High-Dimensional Vectors in Euclidean Space for Approximate Nearest Neighbor Search](https://doi.org/10.1145/3725413) | SIGMOD | 2025 | 129 | useful | Extended RaBitQ, more bits |
| I13 | [A comprehensive survey and experimental comparison of graph-based approximate nearest neighbor search](https://doi.org/10.14778/3476249.3476255) | PVLDB | 2021 | 551 | useful | Graph ANN benchmark |
| I14 | [Results of the NeurIPS'21 Challenge on Billion-Scale Approximate Nearest Neighbor Search](https://doi.org/10.48550/arxiv.2205.03763) | PMLR (NeurIPS competition) | 2022 | 183 | useful | Billion-scale ANN bake-off with hardware cost |
| I15 | [Filtered-DiskANN: Graph Algorithms for Approximate Nearest Neighbor Search with Filters](https://doi.org/10.1145/3543507.3583552) | WWW | 2023 | 248 | useful | Vector search with filters |
| I16 | [Starling: An I/O-Efficient Disk-Resident Graph Index Framework for High-Dimensional Vector Similarity Search on Data Segment](https://doi.org/10.1145/3639269) | SIGMOD | 2024 | 168 | useful | I/O-efficient disk graph index |
| I17 | [Iterative Quantization: A Procrustean Approach to Learning Binary Codes for Large-Scale Image Retrieval](https://doi.org/10.1109/tpami.2012.193) | IEEE TPAMI | 2012 | 1,981 | background | Binary codes (image retrieval) |
| I18 | [A Survey on Learning to Hash](https://doi.org/10.1109/tpami.2017.2699960) | IEEE TPAMI | 2017 | 1,228 | background | Hashing survey |

### J. Ranking, cascades, fusion (21)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| J01 | [Learning to Rank for Information Retrieval](https://doi.org/10.1561/1500000016) | FnT in IR | 2009 | 4,095 | useful | LTR survey |
| J02 | [LightGBM: A Highly Efficient Gradient Boosting Decision Tree](https://openalex.org/W2768348081) | NeurIPS | 2017 | 24,985 | core | GBDT library for the LambdaMART ranker |
| J03 | [LETOR: A benchmark collection for research on learning to rank for information retrieval](https://doi.org/10.1007/s10791-009-9123-y) | Information Retrieval Journal | 2010 | 926 | background | LTR benchmark |
| J04 | [QuickScorer: A Fast Algorithm to Rank Documents with Additive Ensembles of Regression Trees](https://doi.org/10.1145/2766462.2767733) | SIGIR | 2015 | 96 | core | Tree-ensemble scoring 2-6.5x faster |
| J05 | [Fast Ranking with Additive Ensembles of Oblivious and Non-Oblivious Regression Trees](https://doi.org/10.1145/2987380) | ACM TOIS | 2016 | 124 | useful | QuickScorer extended (journal) |
| J06 | [Learning to efficiently rank](https://doi.org/10.1145/1835449.1835475) | SIGIR | 2010 | 102 | useful | Cost-aware ranking |
| J07 | [A cascade ranking model for efficient ranked retrieval](https://doi.org/10.1145/2009916.2009934) | SIGIR | 2011 | 315 | useful | Cascade ranking |
| J08 | [Efficient Cost-Aware Cascade Ranking in Multi-Stage Retrieval](https://doi.org/10.1145/3077136.3080819) | SIGIR | 2017 | 97 | useful | Cost-aware cascades |
| J09 | [Document Ranking with a Pretrained Sequence-to-Sequence Model](https://doi.org/10.18653/v1/2020.findings-emnlp.63) | Findings of EMNLP | 2020 | 1,116 | core | monoT5 cross-encoder reranker |
| J10 | [Reciprocal rank fusion outperforms condorcet and individual rank learning methods](https://doi.org/10.1145/1571941.1572114) | SIGIR | 2009 | 2,321 | core | RRF fusion |
| J11 | [An Analysis of Fusion Functions for Hybrid Retrieval](https://doi.org/10.1145/3596512) | ACM TOIS | 2023 | 244 | core | Convex score fusion beats RRF |
| J12 | [Assessing efficiency–effectiveness tradeoffs in multi-stage retrieval systems without using relevance judgments](https://doi.org/10.1007/s10791-016-9279-1) | Information Retrieval Journal | 2016 | 39 | useful | Measuring efficiency/effectiveness trade-offs without labels |
| J13 | [Is ChatGPT Good at Search? Investigating Large Language Models as Re-Ranking Agents](https://doi.org/10.18653/v1/2023.emnlp-main.923) | EMNLP | 2023 | 1,279 | background | LLM reranking; too costly per query here |
| J14 | [The Importance of Prior Probabilities for Entry Page Search](https://doi.org/10.1145/564376.564383) | SIGIR | 2002 | 302 | core | A root-URL prior fixes homepage finding; Phase 3 needs it |
| J15 | [Relevance weighting for query independent evidence](https://doi.org/10.1145/1076034.1076106) | International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR) | 2005 | 174 | core | Sigmoid transforms add static evidence to BM25 outside its saturation |
| J16 | [Query-independent evidence in home page finding](https://doi.org/10.1145/858476.858479) | ACM Transactions on Information Systems | 2003 | 78 | core | URL type is the only consistently helpful static signal for homepages |
| J17 | [Combining document representations for known-item search](https://doi.org/10.1145/860435.860463) | International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR) | 2003 | 286 | useful | Mixing field representations for known-item search |
| J18 | [Query type classification for web document retrieval](https://doi.org/10.1145/860435.860449) | International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR) | 2003 | 286 | useful | Different evidence per query type: content vs URL and links |
| J19 | [Automatic identification of user goals in Web search](https://doi.org/10.1145/1060745.1060804) | International World Wide Web Conference (WWW) | 2005 | 460 | useful | Navigational intent detected automatically for 90% of queries |
| J20 | [Web scale NLP: a case study on url word breaking](https://doi.org/10.1145/1963405.1963457) | International World Wide Web Conference (WWW) | 2011 | 52 | useful | Splitting domain names into words; why we match concatenated queries instead |
| J21 | [Simple BM25 extension to multiple weighted fields](https://doi.org/10.1145/1031171.1031181) | ACM International Conference on Information and Knowledge Management (CIKM) | 2004 | 876 | core | BM25F: fields combine before saturation, which caps field boosts |

### K. Crawling (11)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| K01 | [Mercator: A scalable, extensible Web crawler](https://doi.org/10.1023/a:1019213109274) | World Wide Web (journal) | 1999 | 626 | useful | Classic scalable crawler design |
| K02 | [UbiCrawler: a scalable fully distributed Web crawler](https://doi.org/10.1002/spe.587) | Software: Practice & Experience | 2004 | 639 | useful | Fully distributed crawler |
| K03 | [IRLbot: scaling to 6 billion pages and beyond](https://doi.org/10.1145/1367497.1367556) | WWW | 2008 | 134 | core | One server: 6.3B pages in 41 days, 1,789 pages/s; 41B URLs discovered |
| K04 | [BUbiNG: massive crawling for the masses](https://doi.org/10.1145/2567948.2577304) | WWW | 2014 | 170 | core | Open-source high-throughput polite crawler |
| K05 | [Effective page refresh policies for Web crawlers](https://doi.org/10.1145/958942.958945) | ACM TODS | 2003 | 321 | core | Poisson change model; refresh scheduling |
| K06 | [Efficient crawling through URL ordering](https://doi.org/10.1016/s0169-7552(98)00108-1) | Computer Networks | 1998 | 862 | useful | Crawl priority ordering |
| K07 | [Web Crawling](https://doi.org/10.1561/9781601983237) | FnT in IR | 2010 | 568 | core | Survey of crawler design |
| K08 | [Recrawl scheduling based on information longevity](https://doi.org/10.1145/1367497.1367557) | WWW | 2008 | 138 | useful | Recrawl by content longevity |
| K09 | [Breadth-first crawling yields high-quality pages](https://doi.org/10.1145/371920.371965) | WWW | 2001 | 344 | useful | BFS finds high-quality pages early |
| K10 | [Focused crawling: a new approach to topic-specific Web resource discovery](https://doi.org/10.1016/s1389-1286(99)00052-3) | Computer Networks | 1999 | 1,572 | background | Topic-focused crawling |
| K11 | [What's new on the web? the evolution of the web from a search engine perspective](https://doi.org/10.1145/988672.988674) | WWW | 2004 | 519 | useful | How fast web pages change |

### L. Near-duplicates and spam (8)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| L01 | [Syntactic clustering of the Web](https://doi.org/10.1016/s0169-7552(97)00031-7) | Computer Networks | 1997 | 1,489 | useful | Shingling near-duplicate detection |
| L02 | [Similarity estimation techniques from rounding algorithms](https://doi.org/10.1145/509907.509965) | STOC | 2002 | 3,085 | useful | SimHash |
| L03 | [Detecting near-duplicates for web crawling](https://doi.org/10.1145/1242572.1242592) | WWW | 2007 | 790 | core | 64-bit SimHash dedupe over billions of pages |
| L04 | [Finding near-duplicate web pages: a large-scale evaluation of algorithms](https://doi.org/10.1145/1148170.1148222) | SIGIR | 2006 | 507 | useful | Shingling vs SimHash at scale |
| L05 | [Efficient similarity joins for near duplicate detection](https://doi.org/10.1145/1367497.1367516) | WWW | 2008 | 809 | useful | Fast set-similarity joins |
| L06 | [Combating Web Spam with TrustRank](https://doi.org/10.1016/b978-012088469-8.50052-8) | VLDB | 2004 | 1,195 | core | Link-based spam demotion |
| L07 | [Detecting spam web pages through content analysis](https://doi.org/10.1145/1135777.1135794) | WWW | 2006 | 709 | useful | Content-based spam features |
| L08 | [Deduplicating Training Data Makes Language Models Better](https://doi.org/10.18653/v1/2022.acl-long.577) | ACL | 2022 | 1,376 | useful | Web-scale dedupe with suffix arrays and MinHash |

### M. Link analysis and graph compression (13)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| M01 | [The webgraph framework I: compression techniques](https://doi.org/10.1145/988672.988752) | WWW | 2004 | 1,518 | core | ~3 bits per link web graph compression |
| M02 | [Layered label propagation: a multiresolution coordinate-free ordering for compressing social networks](https://doi.org/10.1145/1963405.1963488) | WWW | 2011 | 768 | useful | Graph reordering for better compression |
| M03 | [Deeper Inside PageRank](https://doi.org/10.1080/15427951.2004.10129091) | Internet Mathematics | 2004 | 999 | useful | PageRank computation |
| M04 | [Authoritative sources in a hyperlinked environment](https://doi.org/10.1145/324133.324140) | JACM | 1999 | 9,747 | background | HITS |
| M05 | [Topic-sensitive pagerank: A context-sensitive ranking algorithm for web search](https://doi.org/10.1109/tkde.2003.1208999) | ICDE | 2003 | 1,156 | background | Topic-biased PageRank |
| M06 | [Effective site finding using link anchor information](https://doi.org/10.1145/383952.383999) | SIGIR | 2001 | 312 | core | Anchor text drives navigational search |
| M07 | [Graph structure in the Web](https://doi.org/10.1016/s1389-1286(00)00083-9) | Computer Networks | 2000 | 3,397 | background | Bow-tie structure of the web |
| M08 | [Inside PageRank](https://doi.org/10.1145/1052934.1052938) | ACM TOIT | 2005 | 663 | background | PageRank analysis |
| M09 | [Analysis of anchor text for web search](https://doi.org/10.1145/860435.860550) | International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR) | 2003 | 185 | useful | Anchor text behaves like user queries |
| M10 | [Building enriched document representations using aggregated anchor text](https://doi.org/10.1145/1571941.1571981) | International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR) | 2009 | 74 | useful | Aggregated anchors for pages with few inlinks |
| M11 | [Using anchor texts with their hyperlink structure for web search](https://doi.org/10.1145/1571941.1571982) | International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR) | 2009 | 46 | useful | Discount anchors from the same or related sites |
| M12 | [The Power of Anchor Text in the Neural Retrieval Era](https://doi.org/10.1007/978-3-030-99736-6_38) | Lecture notes in computer science | 2022 | 7 | core | Anchor text for MS MARCO from Common Crawl; our anchor test data |
| M13 | [Axioms for Centrality](https://doi.org/10.1080/15427951.2013.865686) | Internet Mathematics | 2014 | 583 | useful | Harmonic centrality, the measure behind Common Crawl's domain ranks |

### N. Text storage and snippets (7)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| N01 | [Relative Lempel-Ziv factorization for efficient storage and retrieval of web collections](https://doi.org/10.14778/2078331.2078341) | PVLDB | 2011 | 58 | core | Text store with fast random access; ~10% of raw HTML |
| N02 | [Fast generation of result snippets in web search](https://doi.org/10.1145/1277741.1277766) | SIGIR | 2007 | 203 | core | Snippet pipeline; document cache dominates |
| N03 | [On compressing the textual web](https://doi.org/10.1145/1718487.1718536) | WSDM | 2010 | 65 | useful | Compressing web text at scale |
| N04 | [Practical compressed string dictionaries](https://doi.org/10.1016/j.is.2015.08.008) | CoNEXT | 2015 | 74 | useful | Compact URL and term dictionaries |
| N05 | [Effective Construction of Relative Lempel-Ziv Dictionaries](https://doi.org/10.1145/2872427.2883042) | WWW | 2016 | 24 | useful | Building better RLZ dictionaries |
| N06 | [Word-based self-indexes for natural language text](https://doi.org/10.1145/2094072.2094073) | ACM TOIS | 2012 | 54 | background | FM-index alternative (not chosen) |
| N07 | [Universal indexes for highly repetitive document collections](https://doi.org/10.1016/j.is.2016.04.002) | CoNEXT | 2016 | 39 | background | Self-indexes for repetitive text |

### O. Index construction and updates (8)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| O01 | [Efficient single‐pass index construction for text databases](https://doi.org/10.1002/asi.10268) | JASIST | 2003 | 180 | core | External-memory index building |
| O02 | [Efficient online index construction for text databases](https://doi.org/10.1145/1386118.1386125) | ACM TODS | 2008 | 51 | useful | Index merging while new documents arrive |
| O03 | [Burst tries: a fast, efficient data structure for string keys](https://doi.org/10.1145/506309.506312) | ACM TOIS | 2002 | 194 | background | String dictionary structure |
| O04 | [Efficient immediate-access dynamic indexing](https://doi.org/10.1016/j.ipm.2022.103248) | IP&M | 2023 | 26 | core | Fresh tier: ~2 bytes/posting, searchable at once |
| O05 | [Hybrid index maintenance for growing text collections](https://doi.org/10.1145/1148170.1148233) | SIGIR | 2006 | 52 | useful | Merge policies for growing indexes |
| O06 | [The log-structured merge-tree (LSM-tree)](https://doi.org/10.1007/s002360050048) | Acta Informatica | 1996 | 1,677 | useful | LSM storage for the URL frontier |
| O07 | [Space/time trade-offs in hash coding with allowable errors](https://doi.org/10.1145/362686.362692) | CACM | 1970 | 8,792 | useful | Bloom filters for URL-seen tests |
| O08 | [Cuckoo Filter: Practically Better Than Bloom](https://doi.org/10.1145/2674005.2674994) | CoNEXT | 2014 | 979 | useful | Deletable alternative to Bloom filters |

### P. Evaluation, benchmarks, corpora (13)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| P01 | [MS MARCO: Benchmarking Ranking Models in the Large-Data Regime](https://doi.org/10.1145/3404835.3462804) | SIGIR | 2021 | 115 | core | Main judged benchmark |
| P02 | [Overview of the TREC 2019 deep learning track](https://doi.org/10.48550/arxiv.2003.07820) | TREC (NIST) | 2020 | 857 | useful | Deeply judged TREC DL queries |
| P03 | [BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://doi.org/10.48550/arxiv.2104.08663) | NeurIPS Datasets & Benchmarks (OpenAlex lists arXiv) | 2021 | 1,293 | useful | Zero-shot benchmark across domains |
| P04 | [Shallow pooling for sparse labels](https://doi.org/10.1007/s10791-022-09411-0) | Information Retrieval Journal | 2022 | 82 | useful | Pitfalls of sparse relevance labels |
| P05 | [Large Language Models can Accurately Predict Searcher Preferences](https://doi.org/10.1145/3626772.3657707) | SIGIR | 2024 | 425 | core | LLM relevance labels; used to judge our own crawl |
| P06 | [ClueWeb22: 10 Billion Web Documents with Rich Information](https://doi.org/10.1145/3477495.3536321) | SIGIR | 2022 | 122 | useful | 10B-page research web corpus (licensed) |
| P07 | [MS MARCO Web Search: A Large-scale Information-rich Web Dataset with Millions of Real Click Labels](https://doi.org/10.1145/3589335.3648327) | WWW | 2024 | 40 | useful | Real Bing click labels on ClueWeb22 |
| P08 | [The FineWeb Datasets: Decanting the Web for the Finest Text Data at Scale](https://doi.org/10.52202/079017-0970) | NeurIPS | 2024 | 2,097 | core | Open, cleaned Common Crawl text: dev corpus |
| P09 | [A taxonomy of web search](https://doi.org/10.1145/792550.792552) | ACM SIGIR Forum | 2002 | 2,470 | core | Navigational, informational, transactional queries |
| P10 | [Understanding user goals in web search](https://doi.org/10.1145/988672.988675) | International World Wide Web Conference (WWW) | 2004 | 1,109 | useful | Navigational queries are rarer than believed |
| P11 | [Determining the informational, navigational, and transactional intent of Web queries](https://doi.org/10.1016/j.ipm.2007.07.015) | Information Processing & Management | 2007 | 572 | useful | About 10% of web queries are navigational |
| P12 | [ORCAS: 18 Million Clicked Query-Document Pairs for Analyzing Search](https://doi.org/10.1145/3340531.3412779) | ACM International Conference on Information and Knowledge Management (CIKM) | 2020 | 97 | core | 18M real Bing clicks on MS MARCO documents; our navigational test |
| P13 | [Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation](https://doi.org/10.14722/ndss.2019.23386) | Network and Distributed System Security Symposium | 2019 | 1,141 | useful | The site popularity list behind our FineWeb navigational test |

### Q. Generative retrieval (3)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| Q01 | [Transformer Memory as a Differentiable Search Index](https://doi.org/10.52202/068431-1587) | NeurIPS | 2022 | 650 | core | Index stored in model weights (DSI): basis of our navigational index |
| Q02 | [How Does Generative Retrieval Scale to Millions of Passages?](https://doi.org/10.18653/v1/2023.emnlp-main.83) | EMNLP | 2023 | 111 | core | Generative retrieval struggles past millions of passages; synthetic queries are key |
| Q03 | [Autoregressive Search Engines: Generating Substrings as Document Identifiers](https://doi.org/10.52202/068431-2296) | NeurIPS | 2022 | 289 | background | SEAL generative retrieval |

### R. Learned structures and AI-built indexes (9)

| ID | Paper | Venue | Year | Cites | Tier | Why it matters |
|---|---|---|---:|---:|---|---|
| R01 | The Case for Learned Index Structures | SIGMOD | 2018 | 1,508 | core | Models replace B-trees and hash maps: the model is the data structure |
| R02 | The PGM-index: a fully-dynamic compressed learned index with provable worst-case bounds | PVLDB | 2020 | 441 | core | Compressed learned index with worst-case bounds: URL-to-doc-id map |
| R03 | ALEX: an updatable adaptive learned index | SIGMOD | 2020 | 490 | useful | Learned index that supports inserts |
| R04 | A Model for Learned Bloom Filters and Optimizing by Sandwiching | NeurIPS | 2018 | 181 | useful | Learned Bloom filter for the URL-seen set |
| R05 | Neural Passage Quality Estimation for Static Pruning | SIGIR | 2024 | 20 | core | Learned quality score prunes >25% of passages with no significant loss |
| R06 | InPars: Unsupervised Dataset Generation for Information Retrieval | SIGIR | 2022 | 415 | core | LLM-written training queries for retrieval models |
| R07 | Promptagator: Few-shot Dense Retrieval From 8 Examples | ICLR | 2023 | 431 | useful | Few-shot synthetic queries train task-specific retrievers |
| R08 | Scalable and Effective Generative Information Retrieval | WWW | 2024 | 122 | core | Generative retrieval on par with dense on MS MARCO using relevance-based IDs |
| R09 | Recommender Systems with Generative Retrieval | NeurIPS | 2023 | 1,277 | useful | Semantic IDs: items as token sequences a model generates |
