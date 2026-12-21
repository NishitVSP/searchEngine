# A web-scale search engine for under $30k/month

Plan for building a search engine with learned components, deriving its scaling laws, and showing it can serve 100 billion web pages on less than $30,000/month of infrastructure.

Design choices are final (see [DECISIONS.md](DECISIONS.md)). Evidence: 189 peer-reviewed papers in [LITERATURE.md](LITERATURE.md); paper IDs such as `B08` below refer to it.

## Summary

- **Base estimate: $19,479/month** for 100B pages at 100 queries/s, including the AI layer and 20% contingency, at Hetzner list prices read on 17 Dec 2026. Computed by [`cost_model.py`](cost_model.py). Text size, time per page and index size are now measurements from Phases 1-2, not guesses.
- **AI is part of the structure, not a chatbot on top.** Models assign term weights, judge page quality, compress meaning into 24-byte codes, decide which shards a query visits, and, for navigational queries, *are* the index: model weights map a query straight to one of ~200M page IDs.
- **The AI layer costs ~$1.9k/month and is aimed at the biggest risk.** On Phase 2's measured inputs the claim holds with 71% probability across the uncertainty ranges. If the learned router halves how much of the index each query scans, that rises to 98%.
- **$0, free tiers only.** Development runs on the laptop, free GitHub Actions runners and free Google Colab GPUs. No paid server is ever rented (section 8).
- **Measured vs. extrapolated.** Production keeps shards at sizes we measure, with hundreds of them on each server.
  - Per-shard behaviour is measured directly.
  - How those shards share one server's cores, SSD and RAM is computed from spec sheets, and the report labels that step as unmeasured.
- **Risk-first order.** Phase 3 runs 100M pages across 20 free GitHub runners, plus the largest single shard the laptop can hold, against predictions committed in advance. That is the minimum credible result.
- **Phase 0 measured the top risk early ([RESULTS.md](RESULTS.md)).** On a stock baseline engine, question-style queries cost 3.45 ns per page visited, not the 0.2 ns assumed.
- **Phase 1 built our own engine ([RESULTS.md](RESULTS.md)).**
  - It matches Anserini and PISA on TREC DL quality.
  - On 1M web pages it costs 0.60 ns per page, 5.7x faster than the baseline. On MS MARCO it is ~20% faster than PISA.
  - Page text compresses to 1.1 KB per page, against 3.1 KB assumed.
  - With these numbers the index fleet is CPU-bound and the break-even is 0.86 ns per page at 5% of the index scored. CPU per query now decides the claim.
  - Three levers lower it: larger shards, doc-id reordering (Phase 2), and the learned router (Phase 5).
- **Phase 2 measured how a shard scales ([RESULTS.md](RESULTS.md)).**
  - **Latency grows as n^0.69,** so time per page falls with shard size: 0.29 ns at 14M pages.
  - **Size:** bisection, 95% pruning and a hybrid codec bring the index to 347 bytes/page (286 with 6-bit impacts).
  - **Work budget:** topical doc-id ranges allow a hard per-query budget at 2.7x less CPU for −0 to −2 pts nDCG@10.
  - **The fleet is storage-bound again.** The claim now breaks at 0.86 ns/page, at 12.8% of the index scored per query, or at a 1.54x price rise.

## 1. The claim

| Parameter | Target |
|---|---|
| Corpus | 100B deduplicated HTML pages, text search |
| Load | 100 queries/s sustained (~260M/month); cost also reported for 300 and 1,000 |
| Latency | p99 < 500 ms, server side |
| Freshness | all pages re-crawled every 180 days; best 5B pages every 30 days |
| Availability | every shard on 2 servers; losing any one server fails no queries |
| Quality | beats our own BM25 baseline; routed search within an absolute 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev (set 21 Dec 2026, replacing ≥ 95% of exhaustive recall@10); navigational hit@1 reported |
| Cost | < $30k/month recurring, public list prices, excl. VAT, setup fees, salaries and the one-time initial crawl |

## 2. Cost model

Prices: Hetzner's live USD price feed and configurator, Backblaze's pricing page, 17 Dec 2026. Server lines include one IPv4 ($1.90).

### Base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound), BM25 | AX102: 16 cores, 128 GB, 2x1.92 TB NVMe, $304 | 258 | 78,922 |
| Page text + link text, 2 copies | SX135: 8x22 TB HDD, $529 | 2 | 1,062 |
| URL frontier, seen-set | SX135 | 1 | 531 |
| Crawlers | AX42: 8 cores, 1 Gbit, $119 | 11 | 1,330 |
| **Page encoder** (quality, code, shard; term weights for an optional head tier) | GEX45: RTX PRO 4000 Blackwell, $249 | 6 | 1,505 |
| **Generative navigational index**, serving | GEX45 | 2 | 502 |
| **Model retraining**, hourly rented GPUs | e.g. GEX131 at $2.72/h | - | 600 |
| Index builders (+1 spare) | AX102 | 2 | 612 |
| Link text: outlinks sorted to their targets | AX102 | 1 | 306 |
| Query routers, learned router, ranker | AX102 | 3 | 918 |
| Staging | AX102 | 1 | 306 |
| Off-site copy of page text + link text | Backblaze B2, $6.95/TB | - | 900 |
| Monitoring, failover IPs | cloud | - | 150 |
| Subtotal | | | 87,643 |
| Contingency 20% | | | 17,529 |
| **Total** | | | **105,172** |

Derived:
- 76 TB of index across both replicas; storage alone needs 28 AX102s.
- **4,121 CPU cores needed for queries.** A query scores 53.1% of the corpus to keep 95% of the exhaustive top 10 (E5b, [ROUTING.md](ROUTING.md)); 5% had been assumed, which needed 388 cores and gave $20,744.
- 8,359 new pages/s, 10,240 fetches/s (4.1 Gbit/s). Bandwidth sets the crawler count; parsing needs 2 of the 11 crawlers' CPUs (E6a, [CRAWL.md](CRAWL.md)).
- 130 TB of page text and link text per copy. Link text is 180 bytes per page compressed once repeated (target, text) pairs within a site are stored once (E6b).
- AX162 servers lose at $182k for the index.
- **Learned term weights are not in the base case.** On FineWeb they take 0.43x BM25's bytes, but their query time grows faster with shard size (n^0.89 vs n^0.61, E4e): 1.30x BM25's time at 14M pages ([LEARNED.md](LEARNED.md) section 14). With the measured routing share that is $133.8k ($99.3k at 4M-page shards).

Measured in Phases 1-6 ([RESULTS.md](RESULTS.md)):
- **Text, 1,115 bytes per page.** zstd with a 1 MB trained dictionary; 3,100 had been assumed.
- **Time per scored page, 0.388 ns.** 0.293 measured at 14M FineWeb pages as built, +15% for the hybrid codec, +15% for server cores (Phase 3); 0.2 had been assumed, and Phase 1 measured 0.60 at 1M.
- **Index, 347 bytes per page for BM25 text + URL.** Bisection, 95% pruning, 8-bit impacts and the hybrid codec, measured at 1M pages; bytes fall with shard size. Navigation adds 22.
- **Crawl (E6a, E6b), from Common Crawl:** 50,354 bytes per fetch, 1.225 fetches per indexed page, 80 unique outlinks per page, 1,661 pages/s parsed per core; link text 180 bytes per page compressed after deduping within each site ([CRAWL.md](CRAWL.md)).

### How far each input can move before the claim breaks

The base case is over budget, so this table gives the value each input would need, alone, to bring it under $30k.

| Input | Base | Needed for $30k | Measured in |
|---|---:|---:|---|
| Time per scored page | 0.388 ns | 0.078 ns | Phase 2 up to 14M pages; Phase 3 on server CPUs; falls with shard size (law S3, measured to 40M) |
| Fraction of corpus scored per query | 53.1% | 10.7% | Phase 5 (E5b) |
| Queries per second | 100 | 20 | design choice |
| Hardware price multiplier | 1.0 | 0.29 | market |
| Pages | 100B | 24B | - |
| Index bytes per page, page text bytes | 347, 1,115 | no value is enough | Phases 1-2 |

CPU time per query is the fraction of the corpus a query scores × pages × time per scored page: 20.6 core-s at base, against 4.2 for the claim to hold. The levers left are the third factor, which falls as shards grow (law S3), and the first, through better routers.

### Where the uncertainty is

| Input | Range | Swing in total |
|---|---|---:|
| Time per scored page | 0.15 to 0.7 ns | $134.4k |
| Fraction of corpus scored per query | 35.4% to 75% | $70.5k |
| Hardware prices | 0.95x to 1.4x | $47.3k |
| Page encoder throughput | 570 to 2,200 pages/s per GPU | $3.3k |
| Everything else | | < $2.2k each |

| Scenario | Base | P(under $30k) | Median |
|---|---:|---:|---:|
| As measured (FineWeb share, 53.1%) | $105.2k | 0% | $125.5k |
| MS MARCO share (35.4%) | $73.6k | 0% | $93.3k |
| Judged-quality target: 1/8 of the corpus (12.5%) | $33.2k | 10% | $43.0k |
| 20 queries/s | $29.6k | 20% | $36.3k |
| Law S3 extrapolated to 7.1B-page shards, 53.1% (unmeasured beyond 40M) | $24.4k | - | - |

Query CPU decides the claim. Storage, crawling, text and link text together cost under $10k.

### Cost by corpus size and load

| Pages | 100 QPS | 300 QPS | 1,000 QPS |
|---|---:|---:|---:|
| 10B | $15.6k | $34.7k | $101.5k |
| 30B | $35.5k | $92.0k | $291.7k |
| 100B | **$105.2k** | $294.6k | $956.8k |
| 200B | $205.9k | $584.0k | $1,908.4k |

## 3. Index byte budget

Grounded on ClueWeb09 (50M web pages, A02, A13): ~300 postings per page; doc ids take 4.34 bits each with Partitioned Elias-Fano after recursive graph bisection.

| Component | Unpruned | Target | Basis |
|---|---:|---:|---|
| Doc ids | 163 | 98 | 300 × 4.34 bits, measured. Target keeps the terms carrying 90% of each page's score (C02, R05); assumed 40% fewer postings |
| Impacts | 94 | 56 | ~2.5 bits each, estimate; values come from learned term weights (AI-1) |
| Anchor text field | 15 | 15 | estimate |
| Semantic code, tail pages | 40 | 24 | ranking-trained binary code (G09); 0 if law X3 says it does not pay |
| Per-page data | 16 | 16 | quality score, length, host, date, language, SimHash, text pointer |
| Skip, block-max, dictionaries | 25 | 25 | estimate |
| **Total** | **353** | **234** | |
| Design budget | 300 | | |
| Break-even | 768 | | |

Head-tier pages get +200 bytes for int8 vectors and extra fields.

Measured in Phase 1 on 1M FineWeb pages, before reordering and pruning: 199 postings per page.

| Component | Bytes per page | Bits per posting |
|---|---:|---:|
| Doc ids | 197 | 7.9 |
| Impacts (8-bit BM25F) | 152 | 6.1 |
| Block tables | 33 | |
| Term dictionary | 25 | |
| Doc table | 8 | |
| **Total** | **415** | |

Phase 2 must bring doc ids to about 4.3 bits per posting (by reordering) and impacts to about 2.5 bits (by quantization and learned weights).

**Phase 2 result:**
- With bisection, 95% pruning (171 postings per page) and the hybrid codec, doc ids reached about 6.5 bits per posting (interpolative coding would need 6.5).
- The 4.3 bits of ClueWeb09 were not reached. FineWeb is a sparse random sample of the web: pages of a site are rarely neighbours, so the papers' dense crawls compress better.
- Total: 347 bytes/page at 1M pages (8-bit impacts), 286 at 6M (6-bit impacts).
- Impacts to ~2.5 bits wait for learned term weights (Phase 4).

## 4. Architecture

```
                                   query
                                     |
                         [ query understanding ]   intent, spelling
                          |                   |
             navigational |                   | all queries
                          v                   v
     [ AI-3 generative navigational   [ AI-2 learned router ]  query -> top shards
       index: model weights map              |
       query -> ~200M page IDs ]   +---------+-----------+--------------+
                          |        v                     v              v
                          |   [ head tier, 5B ]     [ shard i ]    [ shard j ] ...
                          |   BM25F + learned term weights, block-max, fixed work budget;
                          |   head tier also has int8 vectors in an SSD list layout
                          +------------>[ fusion ]<--------------------+
                                            |
                          [ LambdaMART ranker on top ~200, trained on LLM labels (AI-5) ]
                                            |
                          [ text store (zstd + trained dictionary) ] -> snippets for top 10

offline: crawl -> extract -> dedupe -> link graph + anchors
         -> [ AI-1 page encoder: term weights, quality, 24 B code, shard ID ]
         -> build immutable segments -> ship to index servers
```

### Structure (decisions 1-9)

1. **Hard work budget per query.** Pages in each shard are grouped into topical ranges; a query visits the most promising ranges first and stops at a fixed budget (B08). CPU per query becomes a design constant.
2. **Doc-ordered inverted index**, recursive graph bisection order (A13), Partitioned Elias-Fano on the tail and SIMD-BP128 on the head (A03, A05), block-max metadata (B02).
3. **Document-partitioned topical shards plus a head tier**; only routed shards are searched (D04, D06). Hedged requests (D02), selective parallelism for slow queries (D09), posting and result caches (D11).
4. **BM25F over body, title, URL and anchor text** as the floor (M06); learned term weights replace hand-tuned ones where they test better (F03).
5. **Dense vectors only where they help.** Dense loses its edge as the index grows (G06). Head tier: int8 vectors, centroids in RAM, lists on SSD (I08). Tail: 24 B codes only if X3 says so.
6. **Ranking:** convex score fusion (J11), LambdaMART in LightGBM (J02) scored QuickScorer-style (J04); small cross-encoder only on head queries (J09).
7. **Crawler** on IRLbot principles (K03), Poisson refresh scheduling (K05), 64-bit SimHash dedupe (L03), link-based spam demotion (L06). Bootstrap from Common Crawl.
8. **Storage:** text store with per-page zstd and a 1 MB trained dictionary (beat RLZ, N01, in the Phase 1 bake-off), WebGraph-compressed link graph, ~0.6-1.9 TB for 5T links (M01), in-memory fresh tier at ~2 bytes per posting (E03, O04), immutable checksummed segments.
9. **Evaluation:** MS MARCO and TREC DL (P01, P02), BEIR (P03), LLM labels on our own crawl (P05), PISA as efficiency baseline (A17).

### AI layer (decision 13)

Rule: use models where they shrink or replace a data structure, or decide where work is spent. No large-model call per query over 100B pages.

| | Component | What the model replaces | Evidence | Runs on |
|---|---|---|---|---|
| AI-1 | **Page encoder**: one small multitask model per fetched page outputs term weights, a quality score, a 24 B semantic code and a shard ID | Hand-tuned weights, quality heuristics, a separate embedder and clustering pass | F03, R05, P08, G09, R06 | 4 GPUs at build time |
| AI-2 | **Learned router**: query → ranked shards. The model is a map of the corpus's topics | Statistical shard selection | D17; baselines D04, D08; semantic IDs R09 | router CPUs |
| AI-3 | **Generative navigational index**: model weights hold ~200M page IDs; constrained decoding emits only valid IDs | A URL lookup for "brand name → homepage" queries | Q01, R08, R09; limits in Q02. A 2026 preprint (Octen-WebGR) put 201M pages in a 4B model of 9.7 GiB vs 412 GB of fp16 vectors, trained on clicks | 2 GPUs |
| AI-4 | **Learned data structures**: learned index for URL → doc id and doc id → text offset; learned Bloom filter for the URL-seen set; learned posting compression as a codec candidate | B-trees, hash maps, plain Bloom filters | R01, R02, R03, R04, A19 | CPU |
| AI-5 | **Ranker trained on LLM relevance labels** and LLM-written training queries | Human labels we do not have | P05, R06, R07, J02 | retraining budget |

How each is trained without click logs: AI-1 on MS MARCO plus LLM-written queries over our own crawl (R06) and LLM labels (P05); AI-2 on which shards held the exhaustive top-10 for a large sample of queries; AI-3 on anchor text → target URL pairs from the link graph, page titles, URL tokens and LLM-written queries (synthetic queries are what made generative retrieval scale furthest in Q02). AI-3 is the most experimental part: it only answers when confident, and the lexical anchor-text field is always the fallback.

## 5. Language and tools

- **Rust** for the engine, crawler, servers and model inference. No GC pauses on the p99 path; SIMD and mmap control; recent state-of-the-art IR code is being written in it (B11).
- **Python** for training (PyTorch, Hugging Face), experiments and fitting the laws.
- Models trained in Python, exported to ONNX, run in Rust through ONNX Runtime (`ort`). AI-3's constrained decoding starts as a small Python service and moves to Rust if it ships.
- Libraries and tools are listed in [DECISIONS.md](DECISIONS.md) sections 11-12.

## 6. Scaling laws

The system is a set of identical shards. Laws that depend only on **shard size n** are measured on one server; laws that depend on **total corpus N** are where extrapolation happens.

### Per shard (measured up to full size)

| Law | Question | Expected form |
|---|---|---|
| S1 | Index bytes/page, per component | a + c·log n |
| S2 | Quality vs. work budget per query | saturating curve; find the knee |
| S3 | Per-shard latency distribution vs. n and load | measured histogram |
| S4 | Build throughput, pages/s/core | ~constant in n, plus reorder cost |

### Across shards (partly extrapolated)

| Law | Question | Why it matters |
|---|---|---|
| X1 | Recall@10 vs. pages scored per query, as N grows | **The crux**: does work per query grow slower than N? |
| X2 | p99 latency vs. fan-out | order statistics over S3, with and without hedging |
| X3 | Quality vs. N for BM25, learned weights, dense, hybrid | whether tail codes are worth 24 B/page |
| X4 | Share of queries the head tier answers vs. head size | how often the tail is searched |
| X5 | Learned vs. statistical routing: recall vs. fraction of shards probed, as N grows | the AI layer's main payoff |

### AI components

| Law | Question |
|---|---|
| G1 | Generative navigational hit@1 vs. number of page IDs and model size: does the model need to grow as fast as the ID set? |
| E1 | Page encoder throughput (pages/s per GPU) vs. model size and quality of its outputs |

### Crawl

| Law | Question |
|---|---|
| C1 | Pages/s per crawler server (IRLbot reached 1,789 on one server, K03) |
| C2 | Politeness bound: refresh time ≥ max over hosts of (pages on host ÷ allowed rate); at 1 request/s a host yields at most 15.5M pages per 180 days |
| C3 | URLs discovered per page fetched (IRLbot: 41B URLs from 6.3B pages) and duplicate fraction |

### Cost law

$/month = α·N + β·Q·W(N) + γ·N/T + δ + AI

N pages, Q queries/s, W(N) work per query, T refresh period, AI the model serving and training cost (~flat in N for AI-2 and AI-5, ~linear in pages/s for AI-1, in navigational ID count for AI-3). If X1 and X5 show W(N) grows sublinearly, cost is linear in N.

## 7. How we show it

1. **Measure** per-shard laws from 10K to 14M pages on the laptop (done), then up to ~40M pages on the laptop and 100M pages across 20 free GitHub runners.
   - A production server holds ~7.7B pages (100B pages × 2 replicas over 26 servers), as hundreds of shards of measured size.
   - How those shards share one server's cores, SSD and RAM is computed from spec sheets, not measured.
2. **Fit** each law with bootstrap confidence intervals against competing forms.
3. **Pre-register** predicted bytes/page, latency, throughput and router recall in git before each large run.
4. **Compose** measured numbers in `cost_model.py` for 100B pages.

The claim is **false** if, at measured values, the model exceeds $30k: for example index above 768 bytes/page, more than 3.5 core-seconds per query at 100 QPS, or a server built from measured shards missing p99 at its share of the load. Extrapolated, and labeled as such:
- a full server's cores, SSD and RAM shared by its shards;
- network time in the fan-out across the 13 servers of one replica set (X2); Phase 3 measures the per-shard part;
- quality at 100B (X3).

## 8. Phases

One person full time.

### Development budget: $0, free tiers only (decided 18 Dec 2026)

Nothing is paid, and no cloud account with a card is used. Compute comes from:
- **The laptop:** i5-12450H, 7.7 GB RAM for WSL, RTX 3050 (4 GB). The host disk is the tight limit: D: has 15 GB free and holds the WSL disk.
- **GitHub Actions:**
  - Free and unlimited on public repositories: 4 vCPU, 16 GB RAM and 14 GB SSD per runner, up to 20 jobs at once, 6 hours per job.
  - Private repositories get 2 vCPU and a monthly allowance, so Phase 3 needs the repository public.
  - Runners only build and benchmark this repository's own code, as GitHub's terms allow.
- **Google Colab, free:** a T4 GPU when one is available, for model training and encoder throughput. Sessions are time-limited and can disconnect, so jobs save checkpoints to the Hugging Face Hub and resume.
- **Free data:** FineWeb on the Hugging Face Hub, MS MARCO and TREC judgments, Common Crawl.

**What $0 cannot show:** one machine holding a production server's ~2.7 TB of index. The report measures shards at the sizes production uses. It then computes a full server from spec sheets (cores, SSD reads per second, RAM) and labels that step as unmeasured.

### Phase 0: Setup (2-3 days)
- Move WSL Ubuntu from C: to D:; Rust toolchain, Cargo workspace, CI; Python env with PyTorch and Hugging Face.
- Data: first 1M pages of FineWeb `sample-10BT`, MS MARCO v1 passages + TREC DL 2019/2020 judgments, Tranco top sites. MS MARCO v2.1 documents and Common Crawl link data come in later phases.
- Harness: bytes/page by component, p50/p99, throughput, nDCG@10, MRR@10, recall@1000, navigational hit@1; Tantivy as the first baseline (PISA joins in Phase 1); `cost_model.py` in CI.
- **Exit:** one command indexes 1M pages and prints every metric.

### Phase 1: Lexical engine (1-2 weeks) — done 17 Dec 2026
- Tokenizer, external-memory indexer within 16 GB RAM (O01), segments, BM25F, block-max MaxScore, CLI and web UI.
- Text store bake-off: per-page gzip vs zstd with dictionary vs RLZ.
- **Exit:** nDCG@10 within 1 point of PISA/Anserini on TREC DL; demo over 10M pages on the laptop.
- **Result ([RESULTS.md](RESULTS.md)):**
  - nDCG@10 is 0.506 on DL19 and 0.477 on DL20, within 1 point of both baselines.
  - 0.60 ns per page on 1M web pages.
  - Page text is 1,115 bytes per page with zstd and a trained dictionary; RLZ was dropped.
  - The demo has run at 6M pages: 0.45 ns per page, 2.7 ms mean latency, a working web UI. 10M is waiting on the download; `bash scripts/demo.sh` runs it.

### Phase 2: Small index, bounded work, per-shard laws (1-2 weeks) — done 18 Dec 2026
- Codec bake-off: PEF vs SIMD-BP128 vs interpolative vs learned compression (A19); URL order vs bisection; pruning at 80/90/95% of score mass; topical ranges as the work budget.
- Ladder 10K → 100M pages (last rung streamed). Fit S1-S4.
- **Exit:** ≤ 300 bytes/page measured; quality-vs-budget curve; cost model rerun.
- **Result ([RESULTS.md](RESULTS.md)):**
  - **Size:** 286 bytes/page at 6M pages with the compact setting. The production setting keeps 8-bit impacts and is larger (~360 bytes at 6M); it stays under break-even.
  - **Work budget:** graph bisection makes topical ranges work. Visiting 16 of 64 ranges is 2.7x faster at −0 to −2 pts nDCG@10 on TREC DL.
  - **Latency:** grows as N^0.68 per shard, so time per page falls with shard size.
  - **Ladder size:** 14M pages on the laptop (all of FineWeb sample-10BT). Larger shards come in Phase 3 (laptop and GitHub runners).
  - **Codecs:** learned compression (A19) was not tested. Elias-Fano and the hybrid codec stand in for PEF.

### Phase 3: 100M pages on free machines (~1-2 weeks, $0) — GitHub part done 18 Dec 2026
- Commit predictions from the Phase 2 laws first: bytes/page, time per page, build rate, fan-out tail.
- **20 GitHub runners in parallel.**
  - Each runner streams its own 5M FineWeb pages (sample-100BT), builds a reordered, pruned, hybrid-coded shard, and runs the same query sets.
  - Merging their results gives:
    - the exact top 10 over 100M pages;
    - per-shard latency on server CPUs;
    - the fan-out tail: the slowest of 20 shards per query.
- **The largest shard the laptop holds** (target 40M pages):
  - It extends the per-shard laws past 14M.
  - It brackets SSD behaviour between fully cached and evicted before each query, against production's ~5% of the index in RAM.
  - It needs ~50 GB freed on D:, by turning on WSL's sparse disk and deleting data the scripts can rebuild.
- **Exit:** measured vs. predicted within ±15% or explained. **Interim report: minimum credible result.**
- **How it runs:** `gh workflow run phase3` ([.github/workflows/phase3.yml](.github/workflows/phase3.yml)).
  - Runner *s* streams FineWeb sample-100BT files 5*s*…5*s*+4 (~5M pages) through [scripts/phase3-shard.sh](scripts/phase3-shard.sh); the corpus is never stored.
  - A last job merges the 20 shards with [python/phase3_merge.py](python/phase3_merge.py).
  - Page ids are global (file × 10M + row); scores are BM25 with each shard's own statistics, as in production.
- **Pre-registered predictions** (written 18 Dec 2026, before the run; from the Phase 2 laws at 6M pages, scaled by n^0.68 and by ~1.3x slower runner cores):

  | Per 5M-page shard on a 4-core runner | Prediction |
  |---|---|
  | Bytes/page: built → final → hybrid | 397 → 318 → 285, ±3% |
  | Build, streaming included | 3,000–4,500 pages/s; peak memory ≤ 5 GB |
  | Bisection | 60–100 minutes |
  | Final layout latency, one shard | mean 1.5–2.5 ms, p99 12–20 ms |
  | Fan-out over 20 shards (slowest shard per query) | p50 1.5–2.5 ms, p99 18–26 ms |
  | Merged top 10 vs. exhaustive, recall | final 0.77 ± 0.03; budget 8 ranges 0.22 ± 0.03, 16 ranges 0.38 ± 0.04 |
  | Navigational hit@1 over 100M | 0.78 ± 0.05 (0.81 at 6M) |

- **Result** ([RESULTS.md](RESULTS.md), Phase 3): 104.9M pages in 43 minutes. Size, latency, fan-out tail and work-budget recall met their predictions. Build and bisection were 3x faster than predicted. Merged recall (0.70 vs 0.77) is explained by score ties, with 98% of the exhaustive top 10 in the candidate lists. **Navigational hit@1 fell to 0.13**: brand-stuffed pages outrank homepages at scale, so a root-URL prior (J14) and anchor text (M06) move ahead of Phase 4. Design, scenarios and pre-registered predictions: [NAVIGATION.md](NAVIGATION.md). The laptop shard is still to do.
- **Navigation result** ([RESULTS.md](RESULTS.md)): over 105M pages the exact homepage field with popularity brings hit@1 back to 0.97 (+2.8% bytes/page). On real Bing queries (ORCAS) link text is the lever: MRR@10 0.106 → 0.253 with ordinary queries unharmed, while the homepage field adds only +0.024. So Phase 6's crawler must keep link text, and sorting outlinks to their targets is now a cost line. Per-word homepage matching hurts ordinary queries and waits for AI-3's intent model. Follow-ups E1b and E2c are pre-registered in NAVIGATION.md, section 9.
- **Laptop shard, pre-registered predictions** (written 18 Dec 2026, before the run).
  - Setup: 40M pages from FineWeb sample-100BT files 0–38, the same fields and queries as E2c, on the laptop (12 threads, 7.7 GB RAM).
  - The final index (~12 GB) is larger than RAM, so this is the first shard that cannot be fully cached.
  - Two memory fixes come first: pruning thresholds are computed over ranges of ≤ 1B postings (it held every posting before, ~8 GB here), and the indexer runs on 6 threads with 1.5 GB of inversion memory.

  | 40M-page shard on the laptop | Prediction | Basis |
  |---|---|---|
  | Bytes/page: built → final → hybrid | 385 → 311 → 280, each ±12 | 5.3M runner shards 407 → 329 → 296; S1 slope at the top of the ladder |
  | Build | 1,800–2,600 pages/s (limited by the ~4.5 MB/s download); indexer peak ≤ 5.5 GB | |
  | Bisection | 1.25–3 hours | Each 1M-page chunk re-reads an index that no longer fits in RAM |
  | Latency, built index | mean 7–9.5 ms, p99 55–80 ms | S3 from 14M (4.11 / 32.7 ms) |
  | Latency, final index | mean 5.3–7.5 ms (0.13–0.19 ns/page), p99 40–60 ms | S3 from 6M (1.74 / 13.7 ms) |
  | Built index, evicted from the page cache before the run | mean 2–6x the cached mean | |
  | Adopted navigational setting vs fields off, mean latency | +5% or less | |
  | Navigational hit@1, adopted setting, sites whose homepage is in the shard | ≥ 0.93 | |
- **Laptop shard result** ([RESULTS.md](RESULTS.md)): 5 of 8 predictions met.
  - Bytes, build, final-layout latency (n^0.686 from 6M, 0.16 ns/page), adopted-setting cost and homepage hit@1 all landed inside.
  - Bisection (5.1 h) and the built layout's latency were slower than predicted, and evicting the index first cost only 10%.

### Phase 4: AI-1 page encoder and ranking (2-3 weeks)
- Generate training queries with an LLM over our corpus (R06); label with an LLM, hand-check a sample (P05).
  - The LLM is a small open model on a free Colab T4 or the laptop GPU.
  - TREC human judgments stay the ground truth.
- Train one small multitask encoder: term weights, quality score, 24 B code, cluster ID. Develop on the laptop GPU; train and measure E1 on a free Colab T4.
- Learned weights vs BM25 on the tail; quality score for pruning and head-tier selection; LambdaMART on LLM labels (AI-5). Fit X3.
- **Exit:** learned stack beats BM25 on TREC DL and our LLM-judged set at equal bytes/page; encoder ≥ 1,250 pages/s per GPU.
- **First step, E4a ([LEARNED.md](LEARNED.md), predictions fixed 18 Dec 2026):** four published learned sparse models (uniCOIL with and without expansion, DeepImpact, SPLADE++) indexed by our engine from Anserini's public encodings of MS MARCO. It measures quality, bytes and latency against BM25 on the same machine, with no GPU. Encoder throughput (E4b), web pages (E4c) and our own encoder (E4d) follow.
- **Status, 21 Dec 2026 ([LEARNED.md](LEARNED.md) sections 8-14):** an inference-free learned index (doc-v2-mini, pruned to 40%) beats BM25 on TREC DL documents (+0.10 nDCG@10 on DL19) at 0.43x the bytes. Its query time grows as n^0.89 against BM25's n^0.61 (E4e), so at 14M-page shards it costs 1.30x BM25's time and is not in the base case. Next: query processing built for learned sparse indexes (BMP, Seismic), or learned weights for the head tier only.

### Phase 5: Distribution and AI-2 learned router (2 weeks)
- Shards from encoder cluster IDs; coordinator, replicas, hedging, partial results.
- Train the router on exhaustive-search results for a large query sample; compare with statistical selection (D08). Fit X1, X2, X4, X5.
- **Exit:** ≥ 95% of exhaustive recall@10 inside the cost model's budget; learned router probes less than the statistical one at equal recall, or the report says it does not.
- **E5b, 21 Dec 2026 ([ROUTING.md](ROUTING.md)):** 95% of the exhaustive top 10 takes 35.4% of MS MARCO and 53.1% of FineWeb with the learned router at 1,024 ranges (bound order: 60%+). The share falls only as R^-0.05 to R^-0.07 with more ranges. The exit fails at 100 queries/s; next are billion-page shards (law S3) and routers that read the query text.
- **First experiment done, 18 Dec 2026 ([RESULTS.md](RESULTS.md)).** A LightGBM router over 64 topical ranges of MS MARCO, trained on 90K queries:
  - It needs half the ranges of score-bound order or a statistical router for the same recall of the exhaustive top 10. At 8 ranges it recovers 77.5%, against 64.7% for bound order.
  - At equal judged quality that is ~1.3x less CPU.
  - Not done yet: distribution across servers, text features, web-page evaluation.

### Phase 6: Crawler (1-2 weeks)
- IRLbot-style frontier and URL-seen set (learned Bloom filter as an experiment, R04), politeness, DNS cache, extraction, SimHash, fresh tier; encoder quality score sets crawl priority.
- Throughput without a big crawl: replay Common Crawl WARC files (free) through parse, extract and dedup on the laptop and a GitHub runner. Network fetch rate comes from IRLbot's published numbers (C1). A small, polite live crawl runs only with your go-ahead.
- **Exit:** pages/s per core measured (C1, C3); a new page searchable within minutes.
- **First step done, 20 Dec 2026 (E6a, [CRAWL.md](CRAWL.md)):** 375,770 Common Crawl fetches replayed on 16 free runners.
  - Measured: bytes per fetch 50,354, fetches per indexed page 1.225, 80 unique outlinks per page, 1,661 pages/s parsed per core.
  - E6b: link text is 180 bytes per page compressed once each site's repeated (target, text) pairs are stored once (1,070 without).
  - Not done yet: the live fetcher (politeness, DNS, TLS), the URL-seen set, the fresh tier, and the frontier growth law (C3), which needs a whole crawl's links.

### Phase 7: AI-3 generative navigational index (2-3 weeks, $0)
- Build anchor-text → URL, title and synthetic-query training pairs from the link graph (Common Crawl link data, free).
- On a free Colab T4, train small models at 100K, 1M and 10M page IDs; constrained decoding over valid IDs; fit G1. The 100M point needs paid GPUs and is dropped.
- **Exit:** on the Tranco navigational set, generative + lexical beats lexical alone at hit@1, or AI-3 is dropped and its $502/month line removed.

### Phase 8: Close the cost model (~1 week, $0)
- Put the final measured inputs from Phases 3-7 into `cost_model.py`.
- A full server is computed from measured shards and spec sheets, and labeled as unmeasured. The full-size server run is dropped, because no free tier holds a production server's ~2.7 TB of index.
- **Exit:** 100B total still < $30k, or the report says by how much it is not.

### Phase 9: Ship (~1 week)
- Paper-style report, interactive cost calculator, public demo with a `/search` endpoint for AI agents on a free Hugging Face CPU Space (~10M pages; no card needed), README with reproduce commands, 2-minute video.
- **Exit:** someone new reproduces the 1M-page numbers from the README.

Total: about 14-18 weeks, $0: the laptop, free GitHub runners and free Colab GPUs.

## 9. Risks

| Risk | Mitigation |
|---|---|
| CPU per query higher than guessed (largest swing; Phase 1 measured 3x the assumed time per page) | Hard work budget; learned router; doc-id reordering; per-shard laws (Phase 2) show how time per page changes with shard size |
| No full-size server is ever measured | Production uses shards of measured size; a server is composed from spec sheets and labeled as extrapolation; SSD reads bracketed between cached and cold |
| Free tiers change or throttle (no Colab GPU, runner limits) | Every job checkpoints and resumes; the laptop is the fallback for each step |
| Hardware prices rise again (break-even 1.54x at base) | Smaller index (hybrid codec, pruning) and less CPU per query raise it; second provider priced in the report |
| Router misses relevant shards | Head tier always searched; probe more when router confidence is low |
| Generative navigational index fails without click data | Answers only when confident; lexical anchor field is the fallback; dropped at Phase 7 exit if it does not beat lexical |
| Page encoder slower than 2,500 pages/s per GPU | $1.5k swing at worst; smaller model or CPU for quality and weights |
| LLM labels biased | Hand-check samples; report agreement; keep TREC human judgments as ground truth |
| Dense degrades at scale (G06) | Tail codes off unless X3 says otherwise; lexical is the floor |
| Static pruning hurts BM25 on web pages more than in published tests | Measured in Phase 2; the unpruned index (415 B/page measured) is under the 768 B break-even |
| Silent memory errors in non-ECC builders | Verify segments by replaying queries against brute force, or ECC builders (~$900/month) |
| Crawling draws abuse reports | Bootstrap from Common Crawl; strict politeness; crawlers can sit at another provider |

## 10. What this will not claim

- Google-level relevance, which depends on click data and years of spam fighting.
- Generative retrieval over all 100B pages: unsolved beyond millions of passages in peer-reviewed work (Q02). AI-3 covers navigational queries only.
- JavaScript-rendered pages, images or video.
- That we ran 100B pages: one full production server is run and the fleet is modeled, with every number labeled measured or extrapolated.

## 11. References

All 189 papers, with venues and citation counts: [LITERATURE.md](LITERATURE.md). Most cited here:

- A02 Pibiri & Venturini, Techniques for Inverted Index Compression, ACM CSUR 2020
- A13 Dhulipala et al., Compressing Graphs and Indexes with Recursive Graph Bisection, KDD 2016
- B08 Mackenzie, Petri & Moffat, Anytime Ranking on Document-Ordered Indexes, ACM TOIS 2021
- D04 Kulkarni & Callan, Selective Search, ACM TOIS 2015
- D17 Learning to Rank Resources, SIGIR 2017
- F03 Mallia et al., Learning Passage Impacts for Inverted Indexes, SIGIR 2021
- G06 Reimers & Gurevych, The Curse of Dense Low-Dimensional IR for Large Index Sizes, ACL 2021
- I08 Chen et al., SPANN, NeurIPS 2021
- K03 Lee et al., IRLbot: Scaling to 6 Billion Pages and Beyond, WWW 2008
- N01 Hoobin, Puglisi & Zobel, Relative Lempel-Ziv Factorization, PVLDB 2011
- P05 Thomas et al., Large Language Models can Accurately Predict Searcher Preferences, SIGIR 2024
- Q01 Tay et al., Transformer Memory as a Differentiable Search Index, NeurIPS 2022
- Q02 Pradeep et al., How Does Generative Retrieval Scale to Millions of Passages?, EMNLP 2023
- R01 Kraska et al., The Case for Learned Index Structures, SIGMOD 2018
- R05 Chang et al., Neural Passage Quality Estimation for Static Pruning, SIGIR 2024
- R06 Bonifacio et al., InPars, SIGIR 2022
- R08 Zeng et al., Scalable and Effective Generative Information Retrieval, WWW 2024
- Preprint, not peer-reviewed: Xu et al., [Octen-WebGR: Scaling Generative Retrieval to 200 Million Web Pages](https://arxiv.org/abs/2610.35256), 2026
- Prices: [Hetzner AX](https://www.hetzner.com/dedicated-rootserver/matrix-ax/), [Hetzner SX](https://www.hetzner.com/dedicated-rootserver/matrix-sx/), [Hetzner GPU](https://www.hetzner.com/dedicated-rootserver/gex45/), [Backblaze B2](https://www.backblaze.com/cloud-storage/pricing)
