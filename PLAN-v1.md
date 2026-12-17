# A web-scale search engine for under $30k/month

Plan for building a search engine, deriving its scaling laws, and proving it can serve 100 billion web pages on less than $30,000/month of infrastructure.

## 1. The exact claim

"It scales" is unfalsifiable, so we fix the claim first:

| Parameter | Target |
|---|---|
| Corpus | 100B deduplicated HTML pages, text search |
| Query load | 100 QPS sustained (~260M queries/month) |
| Latency | p99 < 500 ms, server side |
| Freshness | full corpus re-crawled every 180 days (~6,400 pages/s), faster for head pages |
| Availability | 2 replicas of every shard, survives loss of any one server |
| Retrieval quality | hybrid beats our own BM25 baseline on nDCG@10; sharded search keeps ≥95% of exhaustive recall@10 |
| Cost | < $30k/month recurring infra, at public list prices, excl. VAT, salaries, setup fees and the one-time initial crawl |

## 2. Is it feasible? First-pass math

Prices read from Hetzner's live price feed on 17 Dec 2026 (USD, excl. VAT) and Backblaze's pricing page. Byte sizes for text and HTML come from 2026 Common Crawl archives (~2.2B pages, ~6 TiB WET, ~87 TiB WARC, so ~3 KB text and ~43 KB HTML per page, compressed).

Assumed: **256 bytes/page of NVMe index** (lexical + vectors + metadata), 75% disk fill.

| Component | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas | AX102 (16c, 128 GB, 2x1.92 TB NVMe) @ $304 | 18 | 5,506 |
| Page text for snippets and reindexing, 2 copies | SX135 (8x22 TB HDD) @ $529 | 5 | 2,654 |
| Crawlers | AX42 @ $119 | 7 | 846 |
| URL frontier + dedupe | AX102 | 2 | 612 |
| Index builders | AX102 | 4 | 1,224 |
| Query routers + reranker | AX102 | 4 | 1,224 |
| Embedding GPUs | rented, allowance (not yet measured) | - | 1,500 |
| Off-site backup of index + text | Backblaze B2 @ $6.95/TB | - | 2,263 |
| Load balancer, monitoring | allowance | - | 300 |
| Subtotal | | | 16,129 |
| 20% contingency | | | 3,226 |
| **Total** | | | **19,355** |

Server lines include $1.90/month per IPv4.

The number that decides everything is **index bytes per page**:

| NVMe bytes/page | 128 | 256 | 384 | 512 | 640 | 768 | 1024 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Total $/month | 16.3k | **19.4k** | 23.1k | 26.2k | 30.0k | 33.0k | 39.8k |

**Break-even is ~660 bytes/page.** We design for 256, which leaves about 2.5x room for being wrong.

This is a hypothesis. Phases 1-7 exist to replace every assumed number with a measured one. In particular, the server count above is storage-driven: that these nodes also sustain 100 QPS at p99 < 500 ms is unproven until Phase 7.

## 3. Architecture

```
                 query
                   |
            [ query router ]        shard centroids in RAM
                   |                picks k of S shards
        +----------+-----------+
        v          v           v
   [ head tier ] [shard i]  [shard j]     each shard, 2 replicas, NVMe:
   best ~2% of     |           |            - inverted index, Block-Max MaxScore
   pages, always   |           |            - IVF + 1-bit RaBitQ vectors
   searched        +-----+-----+
        |                |
        +---> [ merge: RRF ] ---> [ learned reranker, top 100 ]
                                          |
                                  [ text store, HDD ] -> snippets for top 10
                                          |
                                        results

 offline: crawler -> extract -> dedupe -> embed -> build immutable segments -> ship to shards
```

Six ideas carry the cost:

1. **Don't search everything.** Topically clustered shards plus a router, so a query touches a fraction of the fleet (selective search).
2. **Two tiers.** A small high-quality head tier answers most queries; the tail is probed selectively.
3. **Compress the inverted index hard.** No positions, impact-quantized scores, static pruning, recursive-bisection doc reordering, SIMD bit-packing.
4. **1-bit vectors.** 256-d embeddings as RaBitQ codes are 32 bytes instead of 1 KB in float32.
5. **Match data to media.** At current prices NVMe is roughly 10x the cost of HDD per TB, and RAM far more. Index on NVMe, text on HDD, only routing structures in RAM.
6. **Immutable segments.** Build offline, ship files, swap atomically. No distributed transactions on the query path.

## 4. Language

**Rust** for the engine, crawler and servers. **Python** only for experiment orchestration, curve fitting and plots.

- No GC, so p99 latency is not at the mercy of collection pauses.
- Direct control of memory layout, mmap and SIMD, which is where bytes/page and query speed are won.
- Tokio covers the crawler's tens of thousands of concurrent connections.
- Proven for exactly this workload (Tantivy, Quickwit).

Rejected: C++ (same speed, more memory bugs, slower to ship), Go (GC, weak SIMD), TypeScript/Python (too slow for the hot path).

The core index is written from scratch. Tantivy is used only as a baseline to benchmark against.

## 5. The scaling laws to derive

Each is a hypothesis with a functional form, an experiment, and a cost it determines.

| # | Law | Hypothesized form | How measured | What it decides |
|---|---|---|---|---|
| L1 | Vocabulary growth | V = k·N^β (Heaps) | unique terms at each corpus size | RAM for term dictionaries |
| L2 | Index size | b(N) = a + c·log N bytes/page | on-disk bytes, per component | NVMe fleet, the largest cost |
| L3 | Query work | postings scored = c·N^α, α < 1 | instrumented MaxScore, fixed query set | cores per shard, max shard size |
| L4 | Tail latency | p99 as a function of fan-out k and load | open-loop load test | max shards probed, replica count |
| L5 | Routing recall | recall@10 = g(k/S, S) | routed vs. exhaustive search | fraction of the fleet a query needs |
| L6 | Quality dilution | nDCG@10 = q₀ − γ·log N, separate γ for BM25 / dense / hybrid | fixed judged queries, growing distractor set | bits per vector, whether dense survives at 100B |
| L7 | Cost | $/month = F(N, QPS; L1..L6) | composition of the above + live prices | the headline claim |

## 6. How we prove it

We cannot rent 100B pages' worth of hardware, so the argument has four steps:

1. **Measure across 4+ orders of magnitude**: 10K, 100K, 1M, 10M pages on the laptop, 100M streamed.
2. **Fit L1-L6** with bootstrap confidence intervals, and compare against competing functional forms.
3. **Pre-register predictions** for a scale never run: commit predicted bytes/page, p99 and QPS to git *before* the big run.
4. **Run one production shard at full size.** The system is N copies of one server. Build ~10B real pages on one real AX102, load-test it, and compare to the predictions. What remains unmeasured is only fan-out across ~10 shard groups, which L4 and L5 cover.

The claim is **false** if measured bytes/page exceeds 660, if routing needs most shards to hold 95% recall, or if a full shard misses p99 at its share of the load. We report whichever happens.

## 7. Phases

### Phase 0: Foundations
- Rust toolchain in WSL2 Ubuntu (already present on this machine), Cargo workspace, CI.
- Dataset fetchers: FineWeb samples, Common Crawl WET, MS MARCO passages + qrels.
- Benchmark and eval harness: nDCG@10, recall@k, bytes/page, p50/p99. Tantivy baseline.
- **Done when:** one command indexes 1M pages with Tantivy and prints all metrics.

### Phase 1: Single-node lexical engine
- Tokenizer, external-memory indexer (must fit in 16 GB RAM), segment format, BM25, Block-Max MaxScore, CLI search.
- Property tests: optimized top-k equals brute-force top-k.
- **Done when:** nDCG@10 on MS MARCO dev is within 0.5 points of Tantivy.

### Phase 2: Shrink and speed up
- Recursive-bisection doc reordering, SIMD-BP128, impact quantization, static pruning, zstd-dictionary text store.
- Ablation for every technique: bytes saved vs. nDCG lost.
- **Done when:** lexical index ≤ 200 bytes/page with < 2% relative nDCG loss; p99 < 100 ms at 10M pages on the laptop.

### Phase 3: Semantic retrieval and ranking
- Compare small embedding models (including static ones that run on CPU), Matryoshka truncation to 256-d, IVF + RaBitQ, RRF fusion, GBDT reranker with text, link and URL features.
- **Done when:** vectors ≤ 48 bytes/page and hybrid beats BM25 on nDCG@10.

### Phase 4: Distribution
- Topical sharding, centroid router, head/tail tiers, coordinator, replicas, hedged requests, timeouts with partial results.
- **Done when:** ≥ 95% of exhaustive recall@10 while probing ≤ 20% of shards, and killing a shard process during a load test fails zero queries.

### Phase 5: Crawl and freshness
- Async crawler with robots.txt and per-host rate limits, priority frontier, main-text extraction, SimHash dedupe, link-graph quality score, incremental segments.
- Run at small scale only (~1-5M pages); measure pages/s/core and bytes/page to validate the crawler line of the budget.
- **Done when:** a newly crawled page is searchable within minutes, with no full rebuild.

### Phase 6: Scaling laws
- Run the full ladder, fit L1-L6, plot with confidence intervals, write the cost model as code.
- Freeze and commit predictions for Phase 7.
- **Done when:** laws fitted on ≤ 10M predict the 100M run within ±15%.

### Phase 7: Full-shard proof (the only phase that costs real money)
- 7a: 1B pages on a rented AX102 for about a week. About $230 ($149 setup + hourly).
- 7b: if 7a matches predictions, ~10B pages on the same class of server for about a month. About $450-600. Lexical index on all real pages; real embeddings on a subset and distribution-matched vectors for the rest for latency tests, disclosed as such.
- **Done when:** measured bytes/page, QPS/server and p99 are plugged into the cost model and the 100B total is still < $30k.

### Phase 8: Ship it
- Paper-style report: claim, laws, predicted vs. measured, limitations.
- Interactive cost calculator (pages, QPS, freshness → $/month).
- Live demo UI, plus a `/search` endpoint shaped like Firecrawl's search API so a reviewer can point their existing client at it.
- README with reproduce commands and a 2-minute demo video.
- **Done when:** someone who has never seen the repo can reproduce the 1M-page numbers from the README.

## 8. Order of risk

| Risk | Why it matters | Mitigation |
|---|---|---|
| Bytes/page overshoots | It is the dominant cost | Measured first, in Phase 2, before any distributed work |
| Dense retrieval degrades at scale | Low-dimensional embeddings gain false positives as the index grows (Reimers & Gurevych) | L6 measures it; hybrid keeps lexical as the floor |
| Router misses relevant shards | Selective search is what keeps fan-out affordable | Head tier always searched; L5 sets k; replicate borderline pages |
| NVMe random reads dominate p99 | Storage math can pass while latency fails | Block layout sized to bound reads per query; Phase 7a catches it cheaply |
| Hardware prices move | Hetzner prices rose sharply in 2026 | Cost model takes prices as input; 35% headroom at baseline |
| Crawling from a hosting provider | 6,400 pages/s triggers abuse reports and blocks | Bootstrap from Common Crawl; strict politeness; crawl at scale is costed, not demonstrated |

## 9. What this will not claim

- Google-level relevance. That depends on click data and years of spam fighting.
- JavaScript-rendered crawling, images or video.
- That we ran 100B pages. We run one full shard and derive the rest, and the report says exactly which numbers are measured and which are extrapolated.

## 10. References

- Reimers & Gurevych, [The Curse of Dense Low-Dimensional Information Retrieval for Large Index Sizes](https://arxiv.org/abs/2012.14210)
- Fang et al., [Scaling Laws for Dense Retrieval](https://arxiv.org/abs/2403.18684)
- Zhou et al., [Bit-Aware Scaling Laws for Memory-Bounded Dense Retrieval](https://arxiv.org/abs/2612.05551)
- Gao & Long, [RaBitQ](https://arxiv.org/abs/2405.12497)
- Bruch et al., [Efficient Inverted Indexes for Approximate Retrieval over Learned Sparse Representations (Seismic)](https://arxiv.org/abs/2404.18812)
- Feldman et al., [On the Impact of Random Index-Partitioning on Index Compression](https://arxiv.org/abs/1107.5661), relevant to L2 under sharding
- turbopuffer, [ANN v3: 100B+ vectors](https://turbopuffer.com/blog/ann-v3), production precedent for vector search at this count
- [Wilson Lin's blog](https://blog.wilsonl.in), a one-person neural web search engine (2025)
- [FineWeb](https://huggingface.co/datasets/HuggingFaceFW/fineweb) and [Common Crawl](https://commoncrawl.org), corpora
- [Hetzner AX servers](https://www.hetzner.com/dedicated-rootserver/matrix-ax/), [Hetzner SX servers](https://www.hetzner.com/dedicated-rootserver/matrix-sx/), [Backblaze B2 pricing](https://www.backblaze.com/cloud-storage/pricing)
