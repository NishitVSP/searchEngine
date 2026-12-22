# Results

Measured numbers, phase by phase. Each feeds [cost_model.py](cost_model.py) once our own engine produces it.

## E10, stages 3-4: W across corpus sizes (22 Dec 2026)

- **W beats FINAL at every size**, 0.3M-8.8M (v1) and 3M-138M (v2), on every set. At 138M: 0.659 / 0.502 vs 0.605 / 0.440 (DL21 / DL22).
- **The pre-registered scale gate fails** on DL20 (full), DL19 (routed) and DL22 (full): its lead over BM25 shrinks per 10x. By the rule, FINAL stays the default unless the owner overrides. 6 of 8 slope predictions held.

## E10, stage 0: the word exchange fails, the re-ranker wins (22 Dec 2026)

- **0a:** the frozen proposer swaps a word in 97% of queries, but only 39/100 swaps keep the meaning (gate: 60). The exchange stops.
- **W:** BM25 top 160 + MiniLM-L6 on 96-token prefixes. Routed 1/16: 0.597 / 0.581 / 0.275; whole index: 0.742 / 0.691 / 0.372. It beats FINAL on all six for $28,922/month at 50 q/s. 6/6 predictions held.
- Details: [E10-RESULTS.md](E10-RESULTS.md).

## E9b: page-encoder speed on real web pages (22 Dec 2026)

- bge-small runs at 317 / 471 / 631 FineWeb pages/s at 512 / 256 / 128 tokens on the laptop GPU, 52% faster at 512 than assumed.
- The final engine is re-priced at **$31,492/month at 50 q/s** (10 page GPUs).

## E9a: a safe threshold for the top 200 (22 Dec 2026)

- `se kth --k 200` stores each list's 200th-largest impact. Exact results, at 0.961x the time of the final engine's first stage.
- That is short of the 0.95x the rule required, so the final engine stays priced at $32,395/month at 50 q/s ($31,661 measured with it). Details: [CONCEPTS.md](CONCEPTS.md).

## E8a-E8c: concept terms, a new page encoding (22 Dec 2026)

- **Design:** a balanced sparse autoencoder over bge-small turns each page into 32 weighted concepts, indexed as a separate BM25 field next to the words and scored in the same pass. Details: [CONCEPTS.md](CONCEPTS.md).
- **First stage:** words + 8 query concepts beat BM25 by 0.10 / 0.11 / 0.07 (DL19 / DL20 / dev) at 1.5x the time. With 4 query concepts the engine runs faster than words alone.
- **After the 1-bit re-rank:** +0.02 on DL20 and dev, but -0.04 on DL19. The concepts' first-stage lead also shrinks with corpus size. Not adopted, by the rules fixed before each run.
- **Final encoding:** words + 1-bit sketch, re-ranking the top 200.

## E7g: deeper re-ranking at 138M passages (22 Dec 2026)

- **The top 200 instead of 100:** the 1-bit hybrid's gain at 138M becomes +0.162 / +0.193 (DL21 / DL22), and its lines read +0.115 / +0.070 at 100B. By the fixed rule, the hybrid is supported at web scale from the top 200.
- **Priced over 1/16 of the index:** first estimated at $29,459/month at 50 q/s. Measured end to end in the engine, with the base timed in the same session: **$32,395** ([REPORT.md](REPORT.md)).
- **int8 gains more from depth:** 0.645 / 0.496 at the top 1,000.
- Details: [REPRESENTATIONS.md](REPRESENTATIONS.md), run data in [runs/phase7-e7g](runs/phase7-e7g).

## E7d-E7f: the cheap hybrid confirmed, then tested for scale (22 Dec 2026)

Details: [REPRESENTATIONS.md](REPRESENTATIONS.md).
- **E7d:** 1-bit vectors re-ranking BM25's top 100 over 1/16 of the index is the cheapest setting at least as good as exhaustive BM25 on DL19, DL20 and dev: 0.559 / 0.510 / 0.230, $27,256 at 50 q/s. 1/32 fails.
- **E7e (0.3M-8.8M passages, every judged passage kept):** the hybrid's gain over BM25 shrinks 0.024-0.033 per 10x. On dev the straight line reaches -0.006 at 100B, so by the fixed rule it is unsupported at web scale. That line also drives BM25's own dev score below zero at about 45M passages.
- **E7f (MS MARCO v2, 138M passages, 14 free runners):** the hybrid beats BM25 by +0.159 (DL21) and +0.167 (DL22) at 138M. Our sharded BM25 scores 0.430 / 0.259, against Anserini's 0.446 / 0.269. DL22's gain line reads +0.014 at 100B (bar: +0.02), so the verdict stands narrowly and BM25 stays the base.
- **The laptop's D: drive filled** during the first E7f attempt: the WSL disk grows into D:. The run moved to GitHub runners; the owner freed space.

## E7a-E7c: other representations of a page (21-22 Dec 2026)

Details: [REPRESENTATIONS.md](REPRESENTATIONS.md). All 8.8M MS MARCO passages; laptop GPU for encoding.

- **Dense embeddings (bge-small, 33M parameters) beat BM25 by 0.16-0.22.** DL19 / DL20 / dev: 0.696 / 0.702 / 0.346 vs 0.506 / 0.477 / 0.184.
- **BM25's top 1,000 re-ranked by int8 page vectors matches dense search** (0.723 / 0.693 / 0.343) with no vector index; the word index stays the only index.
- **Not good enough:**
  - LSI, eigenvectors of the word-page matrix: 0.003. 128 topics are too coarse at this size.
  - Static embeddings: 0.447, below BM25.
  - RRF fusion: worse than letting the vectors decide.
  - To re-rank within 0.01 at full depth, only int8 (384 B a page) works. int4, PCA-256 and 1 bit lose 0.015-0.039.
- **Routing and re-ranking together (E7b):**
  - Like for like, the hybrid needs half the index (top 100, 8/16): $48.5k at 50 q/s, so BM25 stays the base case.
  - Deeper lists cost more: the top 100 costs 1.70x the top 10, and the top 1,000 costs 2.97x.
- **The cheap corner (E7c, exploratory):** 1-bit vectors (48 B) re-ranking BM25's top 100 over 1/16 of the index score 0.559 / 0.510 / 0.230.
  - That beats exhaustive BM25 on every set, for $27,256 at 50 q/s (base: $28,819).
  - Pending a confirming run (E7d), and the owner's choice of baseline.
- **Timing:** single laptop runs drift by up to 40% (cache eviction; fast and slow cores hidden by WSL). [scripts/e7b-time.sh](scripts/e7b-time.sh) repeats interleaved runs and takes medians (spread 2-9%).

## Phase 3, E3j: lazy impact decoding (21 Dec 2026): no change, reverted

- **Tried:** decode a block's impacts only when a score is read from it.
- **Measured:** 0.993x, 1.033x and 0.999x the old time, with identical results; reverted.
- The engine spends about 14 ns per scored candidate. With E3i, this says code-level gains are small. The remaining gap to 100 queries/s under $30k is the production server's speed, which no free machine can measure.

## Phase 3, E3i: block skipping in MaxScore (21 Dec 2026): slower, reverted

Details in [ROUTING.md](ROUTING.md); results in [runs/phase3-e3i](runs/phase3-e3i).

- **Tried:** skip a stretch of documents when every list's block maximum together cannot beat the top-10 threshold.
- **Measured:** 1.16-1.21x slower, with 1% fewer pages scored. Routed results also differed from the old build's. 0 of 4 predictions met.
- **Reverted;** the cost model is unchanged at $46,439/month at 100 queries/s. With the safe starting threshold, the remaining candidates mostly need scoring, so further gains need cheaper scoring per candidate.

## Phase 3, E3h: the RAM cap on an Azure VM with a local SSD (21 Dec 2026)

Details in [ROUTING.md](ROUTING.md); results in [runs/phase3-e3h](runs/phase3-e3h).

- **Setup:** one `Standard_D4ds_v4` VM (Xeon 8272CL, 16 GB) from the user's student credits. The planned Zen 4 VM had no quota in any region the subscription allows. The 105M-page index was on a 150 GB local SSD, as in E3e.
- **Measured:** a 4 KB read takes 0.144 ms one at a time. Capping RAM slowed search 1.96x at 27% of the index in RAM and 2.87x at 13%, against the runner's 1.09x and 1.48x. 1 of 3 predictions met.
- **Page-fault counts did not track the disk wait here,** so the per-read method of E3g does not carry across machines.
- **Cost model unchanged by the rule:** $46,439/month at 100 queries/s. How much a RAM cap costs depends on the machine (1.48x to 2.87x here), so the gap to $30k needs a measurement on the production server type.

## Phase 3, E3g: what a disk read costs on a local SSD (21 Dec 2026)

Details in [ROUTING.md](ROUTING.md); results in [runs/phase3-e3g](runs/phase3-e3g).

- **Setup:** the MS MARCO index on the laptop's local SSD (behind WSL's virtual disk), with the search process capped at 47%, 27% and 13% of it plus 64 MB.
- **A disk read costs 0.27 ms,** against the runner's 0.35 ms on network-attached SSD. 0 of 2 predictions met: 0.03-0.20 ms had been expected.
- **Cost model:** `ns_per_doc` 0.322. **$46,439/month at 100 queries/s; under $30k up to 54 queries/s.**

## Phase 3, E3e: time per page with production's share of the index in RAM (21 Dec 2026)

Details in [ROUTING.md](ROUTING.md); results in [runs/phase3-e3e](runs/phase3-e3e).

- **Setup:** the 105M-page index (30 GB) on a free runner, with the search process capped at 15 GB (about 47% of the index in RAM), 8 GB (27%) and 4 GB (13%). Page cache counts against the cap.
- **Time per page:** 0.204, 0.222 and 0.302 ns. At an eighth of the index in RAM a query does 29 more disk reads, at 0.35 ms each on the runner's network-attached SSD. 3 of 3 predictions met.
- **Cost model, by the rule fixed before the run:** `ns_per_doc` 0.347 (0.302 × 1.15). **$49,376/month at 100 queries/s; under $30k up to 50 queries/s.** With local-NVMe read times (estimated, not measured) it would be about $39.8k.

## Phase 3, E3f: a safe starting threshold (21 Dec 2026)

Details in [ROUTING.md](ROUTING.md); results in [runs/phase3-e3f](runs/phase3-e3f).

- **What:** top-10 pruning starts from the largest weighted 10th impact among a query's lists, a proven lower bound on its 10th score. It costs one byte per term (`se kth`, `se search --floor`).
- **Results are identical on every query.** Exhaustive search takes 0.90x the time on MS MARCO and 0.92x on FineWeb; learned routing at 5/16 takes 0.96x. 5 of 5 predictions met.
- **Cost model:** $36,895/month at 100 queries/s; under $30k up to 73 queries/s.

## Phase 5, E5d and Phase 3, E3d: pruning, hyperthreads and caching (21 Dec 2026)

Details in [ROUTING.md](ROUTING.md); results in [runs/phase5-e5d](runs/phase5-e5d) and [runs/phase3-e3d](runs/phase3-e3d).

- **E5d, routing × pruning on MS MARCO:**
  - 95% static pruning alone misses the quality target on DL19 (−0.018), and it saves no search time.
  - The cheapest setting within the target is the unpruned index routed at 5/16 of the corpus: 0.55x the time of exhaustive search. 4 of 5 predictions met.
- **E3d, hyperthreads:** a free runner's 4 vCPUs are 2 cores × 2 threads. With all of them busy, a core serves 1.31x the queries of one thread on an idle machine. 3 of 3 predictions met.
  - The rule's premise was wrong: our latencies are single-threaded. So the model counts an AX102 as 16 × 1.31 cores, not 32.
- **Result cache (cited, not measured):** 40% of queries, below published static-plus-dynamic cache hit rates of 47% (AOL) and 55% (MSN) at 1M entries.
- **Cost model:** **$37,629/month at 100 queries/s; under $30k up to 70 queries/s.**

## Phase 5, E5c and Phase 3, E3c: query CPU at the target quality (21 Dec 2026)

Details in [ROUTING.md](ROUTING.md); results in [runs/phase5-e5c](runs/phase5-e5c) and [runs/phase3-e3c](runs/phase3-e3c).

- **Target (set 21 Dec 2026):** routed search within an absolute 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev.
- **E5c:** the cheapest setting meeting it is 64 topical ranges with the learned router, scoring 3/8 of the corpus, at 0.56x exhaustive time. More ranges cost more: at 1,024 ranges routed search is slower than exhaustive. 3 of 3 predictions met.
- **E3c:** 20 Phase 3 shards joined with `se merge` into 21M, 52M and 105M-page indexes on one free runner. Time per page falls from 0.366 ns at 5.3M to 0.205 ns at 105M (latency ~ n^0.80). It nearly stops falling past 52M, where the index outgrows the runner's 15 GB of RAM. 3 of 3 predictions met.
- **Cost model:** `ns_per_doc` 0.235 (105M, with the hybrid codec), `probe_frac` 0.56.
  - **$71,401/month at 100 queries/s; $28,819 at 30 queries/s.**
  - Billion-page shards (extrapolated) plus a result cache (assumed) would give $25,883 at 100 queries/s.

## Phase 5, E5b: share of the corpus a query must score (21 Dec 2026)

Details and predictions in [ROUTING.md](ROUTING.md); results in [runs/phase5-e5b](runs/phase5-e5b).

- **Setup:** the bisected MS MARCO (8.8M) and FineWeb (1M) indexes cut into 64, 256 and 1,024 topical ranges. Score-bound order and a learned router (20,000 training questions). Recall of each dev question's exhaustive top 10 at each share of ranges visited.
- **Keeping 95% of the exhaustive top 10 takes 35.4% of the corpus on MS MARCO and 53.1% on FineWeb** with the learned router at 1,024 ranges. Bound order needs 60% and more. More ranges help only slowly (share ∝ R^-0.05 to R^-0.07).
- **Judged quality:** at 1/8 of the corpus, DL19 stays at the exhaustive level and dev MRR@10 loses 0.011. Time is 54% of exhaustive, not 12.5%.
- 3 of 5 predictions met.
- **Cost model, by the rule fixed before the run:** `probe_frac` 0.531 instead of the assumed 0.05. **$105,172/month at 100 queries/s, P(< $30k) 0%.** Under $30k up to 20 queries/s.
- **Next:** time per page in shards beyond 40M pages (law S3 says it keeps falling; if it holds to 7.1B-page shards, routed search would cost $24.4k), and routers that see the query text.

## Phase 4, E4e: the learned index vs shard size (21 Dec 2026)

Details in [LEARNED.md](LEARNED.md) sections 13-14; results in [runs/phase4-e4e](runs/phase4-e4e).

- **Setup:** BM25, the learned index (doc-v2-mini, 40%) and the URL field at 0.5M, 1M, 2M and 4M FineWeb pages, all in the production layout, timed on the laptop.
- **Bytes:** the learned index plus the URL field stays 0.43x BM25 at every size.
- **Time:** the learned index grows as n^0.89, BM25 as n^0.61.
  - The ratio rises from 0.58x at 0.5M to 0.93x at 4M, and extrapolates to 1.30x at 14M pages.
  - BM25 scores 7% of the pages its lists touch; the learned index scores 78%. Its pruned lists give block-max skipping little to work with.
- 5 of 7 predictions met.
- **The rule fixed before the run puts the base case back to BM25:** **$20,744/month**, P(< $30k) **58%**, median $28.7k. Learned weights at the 14M ratios would be $22,212.

## Phase 6, E6a: crawler inputs from Common Crawl (20 Dec 2026)

Details and predictions are in [CRAWL.md](CRAWL.md); results in [runs/phase6-e6a](runs/phase6-e6a).

- **Setup:** 16 WARC files of the December 2026 crawl (375,770 fetches, 370,288 HTML pages) replayed through our crawler's per-page work on 16 free runners, plus fetch counts from the crawl's whole index ([run 50557305693](https://github.com/NishitVSP/searchEngine/actions/runs/50557305693)).
- **Bytes per fetch:** 50,354 on the wire (43,000 assumed). The median HTML page is 24 KB; large pages and PDFs pull the mean up.
- **Fetches per indexed page:** 1.225 (1.3 assumed). Redirects and errors add 0.18 and robots.txt 0.035 per capture.
- **Outlinks:** 80 unique targets per page, as assumed; 13% to other hosts.
- **Link text:** 1,070 bytes per page compressed, 7x the 150 assumed. Most is a site's own menus repeated on every page; other hosts' text is 11%.
- **Parsing:** 1,661 pages/s per core for tokenizing, links, text and SimHash. The fleet needs 2 crawlers' CPUs; bandwidth needs 11.
- 6 of 11 predictions met.
- **Cost model after E6a:** $18,355/month, P(< $30k) 84% (was $16,169 and 89%). Link text storage was the increase.
- **E6b, link text deduped within a site** ([runs/phase6-e6b](runs/phase6-e6b), [run 50562742256](https://github.com/NishitVSP/searchEngine/actions/runs/50562742256)):
  - 149 hosts drawn in proportion to size from one index part, 50 pages each (7,026 pages, fetched by byte range).
  - A (target, text) pair stored once per site leaves 449 raw bytes per page out of 1,768 (25%), 180 with zstd. All 4 predictions met.
  - **Cost model:** $16,339/month, P(< $30k) 87%, median $23.1k, with learned weights (before E4e). 87% of the hosts had more than 50 pages, so the dedup is understated.

## Phase 4, first experiments: learned term weights (19-20 Dec 2026)

Details, scenarios and predictions are in [LEARNED.md](LEARNED.md).

- **E4a, published learned sparse models in our engine** ([runs/phase4-e4a](runs/phase4-e4a)):
  - Our engine reproduces BM25 and SPLADE++ on MS MARCO to within 0.003.
  - Learned weights add +0.14 to +0.25 nDCG@10 on TREC DL. At BM25's own index size, uniCOIL without expansion is +0.15.
  - They cost 1.3-4.4x BM25's query time. SPLADE++ costs 79x, because its expanded queries defeat block-max skipping.
  - Priced at 100B pages, only DeepImpact pruned to 80% stays under $30k ($25.7k). Its docT5query expansion at indexing is not affordable.
- **E4b, encoder throughput** ([runs/phase4-e4b](runs/phase4-e4b)):
  - A single-pass sparse encoder does 92-247 pages/s at 512 tokens on the laptop GPU, ~1,500 per server GPU by spec sheet.
  - The cost model now has 6 encoder GPUs instead of 4: **$20,573/month**, P(< $30k) 61%.
- **E4c, an inference-free encoder** (OpenSearch doc-v2-mini, Apache-2.0, 23M parameters, no query model) ([runs/phase4-e4c](runs/phase4-e4c)):
  - Dev MRR@10 0.340, DL19 0.692, DL20 0.669: the best quality per unit of encoder cost so far.
  - Its documents expand to 218 terms (7.3x BM25).
  - Pruned to 80% of each page's weight, it keeps 0.334 / 0.686 / 0.664 at 2.2x BM25's query time. That is still $41k at 100B pages.
- **E4c-2, pruning sweep** ([runs/phase4-e4c2](runs/phase4-e4c2)):
  - Pruned to 40% of each page's weight, the learned index has BM25's postings per page, 1.08x its bytes and 0.93x its query time.
  - It keeps dev MRR@10 0.305, DL19 0.667 and DL20 0.629: +0.12 / +0.16 / +0.15 over BM25.
  - It was adopted in the cost model at 1.17x BM25's bytes and 1.04x its time: $22,042/month, P(< $30k) 46% (BM25 alone: $20,573, 61%).
- **E4d, the same weights on real web pages** ([runs/phase4-e4d](runs/phase4-e4d), [LEARNED.md](LEARNED.md) section 12):
  - **MS MARCO documents** (3.2M pages, TREC DL document judgments): BM25 reads the whole page, the encoder only the first 512 tokens.
    - Pruned to 40%, the learned index still scores DL19 0.610, DL20 0.564 and dev MRR@100 0.335, against BM25's 0.505 / 0.530 / 0.247.
    - It is 0.16x BM25's bytes and 0.66x its query time.
    - Recall at depth is lower (DL19 R@1000 0.49 vs 0.71), which Phase 8's reranker has to account for.
  - **FineWeb** (500K pages): 0.33x BM25's bytes and 0.45x its time; with the URL field it still needs, 0.43x and at most 0.58x.
  - 6 of 8 predictions met. Pruning BM25 to 95% cost 0.02 on DL19 documents (predicted ≤ 0.01). The encoder first ran at 109 documents/s; three output-identical fixes brought it to 271-277.
  - The decision rule passed, so the cost model takes the FineWeb ratios with the URL field: **$16,169/month**, P(< $30k) **89%**, median $22.6k. The index is 36 TB and bound by CPU.

## Navigational search at scale (18 Dec 2026)

**Question:** Phase 3 found that a site's homepage is first for its name only 13% of the time over 105M pages. Do the fixes from [NAVIGATION.md](NAVIGATION.md) (separately scored homepage fields, site popularity, link text) restore it without hurting ordinary queries?

**Setup:**
- **E1, real users:** MS MARCO documents (3.2M pages with URLs), on 6 free GitHub runners, [run 50267851583](https://github.com/NishitVSP/searchEngine/actions/runs/50267851583).
  - Navigational test: ORCAS, real Bing queries whose clicked page is a site's homepage (5,000 dev, 5,000 test).
  - Ordinary queries: TREC DL 2019 and 2020 (nDCG@10) and MS MARCO dev (MRR@100).
  - Link text: from the public webis anchor-text set for MS MARCO.
- **E2, scale:** FineWeb 105M pages, 20 runners, with popularity ([run 50268758206](https://github.com/NishitVSP/searchEngine/actions/runs/50268758206)) and without ([run 50268778458](https://github.com/NishitVSP/searchEngine/actions/runs/50268778458)). Queries are Tranco domain labels ("github"): 484 top-10k sites and 452 sites ranked 10k-1M.
- Results: [runs/navexp/summary.md](runs/navexp/summary.md), [runs/phase3-nav-pop/summary.md](runs/phase3-nav-pop/summary.md), [runs/phase3-nav-nopop/summary.md](runs/phase3-nav-nopop/summary.md).

**E2: homepage-first over 105M pages (hit@1, final layout)**

| Query-time setting | Top sites, no popularity | Top sites, popularity | Less popular sites, popularity |
|---|---:|---:|---:|
| Off (Phase 3) | 0.124 | 0.124 | 0.308 |
| Exact homepage field ("h2") | 0.837 | **0.971** | **0.971** |
| Per-word homepage field ("t1") | 0.717 | 0.963 | 0.962 |

**E1: real Bing queries vs ordinary queries**

| Setting | ORCAS MRR@10, dev / test | TREC DL19 / DL20 nDCG@10 | Dev MRR@100 | Bytes/page |
|---|---:|---:|---:|---:|
| Base | 0.106 / 0.102 | 0.525 / 0.533 | 0.249 | 733 |
| Exact homepage field | 0.130 / 0.128 | 0.525 / 0.533 | 0.249 | 739 |
| Per-word homepage field | 0.250-0.282 | **0.451-0.478** / 0.503-0.507 | 0.204-0.216 | 739 |
| **Link text, ordinary field (selected)** | **0.253 / 0.259** | **0.529 / 0.547** | **0.255** | 746 |
| Link text, separately scored | 0.289-0.315 | 0.393-0.461 / 0.311-0.348 | 0.139-0.155 | 765 |
| All of it together | 0.383 / 0.395 | 0.449 / 0.341 | 0.148 | 771 |

**Findings:**
- **At scale, the homepage problem is solved for queries that are a site's name:** hit@1 0.13 → 0.97, in the pruned production layout, on popular and less popular sites. Popularity matters for top brands (0.84 → 0.97), where country sites and copies share the name; it hardly matters below the top 10k (0.94 → 0.97).
- **These FineWeb queries are the favourable case.** The query is the domain label, which is exactly what the homepage field holds. Real users often type more or other words.
- **On real Bing queries, link text is the lever, not the URL.** Link text raises ORCAS MRR@10 2.4x (0.106 → 0.253) and slightly improves ordinary queries (DL20 +0.014). The exact homepage field adds only +0.024. This matches Craswell et al. (SIGIR 2001): for site finding, link text is twice as effective as content.
- **Per-word homepage matching hurts ordinary queries badly** (DL19 −0.05 to −0.07): an informational query's words match the names of unrelated sites, whose homepages then rank high. It may only fire when a model says the query is navigational (AI-3, Phase 7).
- **Cost:** the homepage fields add 9 bytes/page to the production layout at 105M pages (320 → 329, +2.8%); link text adds 13 (MS MARCO). Link text also needs the crawl's outlinks sorted to their targets. Cost model: base **$19,971/month** (was $18,745), P(< $30k) **67%** (was 70%).
- **Adopted:** exact homepage field with popularity on every query; link text as an ordinary field once the crawl has links; per-word homepage field off until the intent model exists.

**Against the predictions written before the runs** ([NAVIGATION.md](NAVIGATION.md), section 6):

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| FineWeb top sites, no popularity | 0.45-0.75 | 0.837-0.845 | Missed: better |
| FineWeb top sites, popularity | 0.60-0.85 | 0.971-0.979 | Missed: better (favourable queries, above) |
| FineWeb less popular sites | 0.55-0.85 | 0.969-0.971 | Missed: better |
| ORCAS MRR@10 | +0.10 or more | homepage field +0.024; link text +0.147 | Missed by the homepage field; met by link text |
| Link text on top of the homepage field | a further +0.03 | E1b: +0.010 over link text alone (0.253 → 0.263) | Missed |
| TREC DL within ±0.01 | | exact field 0.000; link text +0.004 / +0.014 | Met by the adopted settings |
| MS MARCO dev within ±0.005 | | exact field 0.000; link text +0.006 | Met (link text slightly better) |
| Bytes/page, final layout | +3% or less | +2.8% (hybrid codec +3.1%) | Met |
| Latency per shard | +5% or less | E2c: mean −0.3% to +1.1%, p99 within ±1.1% | Met |

**E2c: latency of the adopted setting** ([run 50338061638](https://github.com/NishitVSP/searchEngine/actions/runs/50338061638), [runs/phase3-nav-e2c/summary.md](runs/phase3-nav-e2c/summary.md)). The same 4 FineWeb shards (21M pages) each ran the 6,980 ordinary queries three ways on the same machine.

| Ordinary queries, change vs fields off (final layout, 4 shards) | Mean | p50 | p99 | Fan-out mean / p99 |
|---|---:|---:|---:|---:|
| Adopted: exact homepage field + query joining | −0.2% to +1.1% | −0.1% to +1.4% | −0.5% to 0.0% | −0.3% / +0.7% |
| Per-word homepage field on as well | +20% to +23% | +34% to +43% | +8% to +13% | +32% / +13% |

- **The adopted setting costs nothing measurable.** Ordinary queries rarely hit a site name, so the extra lookups find nothing to score. Its top-10 overlap with exhaustive search is unchanged (0.743), and site-name queries over these 21M pages reach hit@1 0.99-1.00.
- **The per-word field is the expensive one.** Its p50 rose 34-43% per shard in the final layout (37-52% as built), above the predicted 15-35%. That is a second reason, besides quality, to keep it off until the intent model can gate it.

**E1b: link text and the homepage field together; which real queries each one finds** ([run 50345785438](https://github.com/NishitVSP/searchEngine/actions/runs/50345785438), [runs/navexp-e1b/summary.md](runs/navexp-e1b/summary.md)). The 5,000 ORCAS dev queries are split by how the query relates to the clicked site's name:
- **exact (3.4%):** the query is the site's name ("tmz", "j. d. power");
- **name+words (37%):** it contains the name with other words ("dodge rams", "tunein kostenlos");
- **other (60%):** neither ("h20 american water" → amwater.com, typos, descriptions).

| hit@1 on ORCAS dev | exact | name+words | other | all (MRR@10) | DL19 / DL20 nDCG@10 |
|---|---:|---:|---:|---:|---:|
| Fields off | 0.30 | 0.12 | 0.03 | 0.07 (0.106) | 0.525 / 0.533 |
| Exact homepage field | **0.92** | 0.13 | 0.03 | 0.10 (0.130) | 0.525 / 0.533 |
| Link text (weight 3) + exact field | 0.91 | 0.25 | 0.13 | 0.20 (0.263) | 0.529 / 0.547 |
| **Link text (weight 10) + exact field, selected** | 0.91 | 0.26 | 0.15 | 0.21 (0.283) | 0.528 / 0.530 |
| Same + per-word homepage field | 0.89 | **0.54** | 0.11 | 0.30 (0.367) | **0.449** / 0.495 |

- **Each signal covers a different class.** The exact homepage field solves the exact class (0.30 → 0.92), but that is only 3.4% of real navigational queries. Link text is what moves the other 97%.
- **The rule fixed in advance picks link text at weight 10** with the exact field: ORCAS dev MRR@10 0.283, test 0.286. Against the base, DL19 is +0.003, DL20 −0.003 and dev MRR@100 −0.004, all inside the limits.
  - The rule chose weight 3 for the homepage field; weights 2 and 3 tie to the fourth decimal.
  - Production keeps weight 2, the one measured at 105M pages and in E2c.
- **The largest gap left is name+words (37%).** Matching single words against site names reaches 0.54 there, but costs DL19 0.08 on ordinary queries.
  - With a perfect intent detector, ORCAS MRR@10 would rise from 0.283 to 0.367 at no cost to DL. That is the measured prize for AI-3's intent model (Phase 7).
- **Against the predictions** ([NAVIGATION.md](NAVIGATION.md), section 9):

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| ORCAS dev MRR@10, link text + exact field | 0.27–0.30 | 0.263 (weight 3); 0.283 (weight 10) | Missed at weight 3, met at weight 10 |
| DL19 within 0.01 of link text alone (0.529) | | 0.529 / 0.528 | Met |
| Link text weight 10 vs 3 | higher ORCAS, lower DL19 | ORCAS +0.020; DL19 −0.001, DL20 −0.017 | Met |
| Exact class share of ORCAS | 5–20% | 3.4% | Missed: smaller |
| Exact class hit@1 with the exact field | ≥ 0.5 | 0.92 | Met |
| Adopted setting latency (E2c) | mean, p99 ≤ +5% | ≤ +1.1% | Met |
| Per-word field latency (E2c) | p50 +15% to +35% | +34% to +43% | Missed: costlier |

## Phase 3: 105M pages on 20 free GitHub runners (18 Dec 2026)

**Question:** do the Phase 2 per-shard laws hold on server CPUs at 5M pages per shard, and what does a query cost when it must wait for 20 shards?

**Setup:**
- **Run:** [GitHub Actions run 50251348234](https://github.com/NishitVSP/searchEngine/actions/runs/50251348234), `gh workflow run phase3`. 20 runners (4 vCPU, 15 GB RAM each) in parallel; 43 minutes from start to merged result.
- **Corpus:** FineWeb sample-100BT, files 0-99, streamed from Hugging Face into the indexer and never stored: **104,938,071 pages**, ~5.25M per shard.
- **Layouts:** the index as built (8-bit impacts), and the production layout (graph bisection, pruning to 95% of each page's impact mass, 6-bit impacts), plus anytime ranking with a budget of 8 or 16 of 64 ranges.
- **Queries:** 6,980 MS MARCO dev questions for latency and recall; 10,000 Tranco domain names (e.g. "github") for navigation.
- **Scoring:** BM25F with each shard's own statistics; the corpus-wide top 10 is the best 10 of the shards' top 10s.
- **Latency:** one query at a time on one core with the index in memory; a query's fan-out latency is its slowest shard's.
- Results: [runs/phase3/summary.md](runs/phase3/summary.md); merge code [python/phase3_merge.py](python/phase3_merge.py).

**Against the predictions written before the run** ([PLAN.md](PLAN.md), Phase 3):

| Per 5.25M-page shard | Predicted | Measured | Verdict |
|---|---|---|---|
| Bytes/page: built → final → hybrid | 397 → 318 → 285, ±3% | 398 → 320 → 287 | Met |
| Build, streaming included | 3,000-4,500 pages/s | 9,400-14,600 pages/s | Missed: 3x faster |
| Peak memory | ≤ 5 GB | 3.4 GB | Met |
| Bisection | 60-100 min | 17-27 min | Missed: 3-4x faster |
| Final layout latency, one shard | mean 1.5-2.5 ms, p99 12-20 ms | mean 1.83 ms, p99 14.7 ms | Met |
| Fan-out over 20 shards | p50 1.5-2.5 ms, p99 18-26 ms | p50 0.96 ms, p99 17.5 ms | p99 met (3% under the range); p50 missed |
| Merged top-10 recall, final layout | 0.77 ± 0.03 | 0.697 | Missed, explained below |
| Merged top-10 recall, budget 8 / 16 ranges | 0.22 / 0.38 | 0.229 / 0.375 | Met |
| Navigational hit@1 | 0.78 ± 0.05 | **0.132** | Missed: a real problem, below |

**Findings:**
- **Index size (S1) holds:** 5.25M-page shards land on the Phase 2 curve within 1%, on every shard.
- **Server cores are 1.15x slower per query than the laptop core.** The final layout costs 0.349 ns per page on the runners (0.27-0.40 across six CPU models) against the laptop's 0.303 at the same size. The cost model's CPU input rises from 0.337 to 0.388 core-ns per page.
- **Builds are 3x faster than predicted.** The prediction treated a 4-vCPU runner as a third of the laptop's 12 threads; for building and bisection it matched or beat them. Build + bisection is ~3,100 pages/s per runner, so the cost model's builder rate rises from 4,000 to 12,000 pages/s per 16-core server.
- **Fan-out barely hurts.** Waiting for the slowest of 20 shards raises p99 from 14.7 to 17.5 ms (1.19x) and the mean by 1.23x: a query that is slow is slow on every shard, so the tail does not compound. The p50 prediction assumed it would.
- **Recall: the right candidates are found; the order among near-ties changes.**
  - Within one shard the final layout keeps 0.771 of the exhaustive top 10, as predicted.
  - Across 20 shards the merged top 10 keeps 0.697, because 6-bit scores tie more often: 16% of queries have a tie between 10th and 11th place, against 6% at 8 bits, and ties are broken by page id.
  - 98.3% of the exhaustive top 10 is in the shards' candidate lists, so the second-stage ranker (AI-5) can restore the order.
- **Navigation fails at scale: hit@1 0.13 over 105M pages, against 0.46 within one 5M-page shard.**
  - Targets are the 484 domains among Tranco's top 10,000 whose homepage is in the corpus. These are popular brands, so the set is harder than Phase 1's (0.81 at 6M, targets ranked up to 1M).
  - Pages that repeat a brand name in their URL and text outrank its homepage, and there are more of them as the corpus grows. For "yahoo" the first result is `mytechorbit.com/www-yahoomail-com-yahoomail-com-login-yahoo-mail-sign-in/`; for "github", a wiki page with "GitHub" in its URL.
  - BM25F alone cannot do site finding at web scale. The peer-reviewed fixes are a prior for root URLs (Kraaij et al., SIGIR 2002; J14) and anchor text (Craswell et al., SIGIR 2001; M06); the plan has both, plus the AI-3 navigational model.
  - Pruning costs navigation too: 0.35 per shard in the final layout against 0.46 as built.
- **Throughput:** 1,363 queries/s per 4-vCPU runner per 5.25M-page shard (final layout, all 4 threads busy).

**What this does not show:** a production server holds ~1,500 such shards (7.7B pages). How they share its cores, SSD and RAM is still computed from spec sheets (X2).

### The largest laptop shard: 40M pages (19 Dec 2026)

[runs/phase3-laptop40m](runs/phase3-laptop40m)
- **Setup:** one 40M-page shard (FineWeb sample-100BT files 0-38), with E2c's fields and queries, on the laptop (12 threads, 7.7 GB RAM).
  - The indexes (15.6 GB built, 12.4 GB final) are larger than RAM.
  - Bisection ran in 2M-page chunks rather than Phase 3's 1M. The resumed run inherited E4c's setting.
- **Two interruptions:** the run was restarted once for memory fixes. Later the app session ended mid-bisection, and the bisection resumed from the saved built index (`RESUME=1`).

| 40M-page shard | Predicted (PLAN.md, before the run) | Measured | Verdict |
|---|---|---|---|
| Bytes/page: built → final → hybrid | 385 → 311 → 280, ± 12 | 390 → 309 → 276 | Met |
| Build | 1,800-2,600 pages/s; peak ≤ 5.5 GB | 2,187 pages/s (download-bound); 4.2 GB | Met |
| Bisection | 1.25-3 hours | 5.1 hours | Missed: slower |
| Latency, built index | mean 7-9.5 ms, p99 55-80 ms | 12.7 / 94.7 ms | Missed: slower |
| Latency, final index | mean 5.3-7.5 ms (0.13-0.19 ns/page), p99 40-60 ms | **6.4 ms (0.160 ns/page), p99 54.7 ms** | Met |
| Built index evicted from the page cache first | mean 2-6x the cached one | 1.10x | Missed |
| Adopted navigational setting vs fields off | +5% or less | −0.1% (final), −1.3% (built) | Met |
| Homepage hit@1, adopted setting | ≥ 0.93 | 0.978 top sites, 0.990 less popular | Met |

- **The per-shard law holds to 40M pages in the production layout.**
  - Final-layout latency grew as n^0.686 from 6M to 40M; the Phase 2 fit was n^0.68 [0.67, 0.70].
  - Time per page keeps falling: 0.29 ns at 6M, 0.16 ns at 40M.
- **The built layout's 40M point is 1.5x above its fit.** From 14M to 40M it grew as n^1.08.
  - The index not fitting in RAM is the obvious suspect. But the final index does not fit either and follows the law, and evicting the built index first cost only 10%.
  - This is unexplained, and flagged. The cost model uses the final layout.
- **Bisection is slow at this size.** It re-reads the whole index twice per chunk, so its cost grows with shard size × number of chunks.
  - It took 7.7 minutes per 1M pages here, against ~4 on runner shards of 5M.
  - Production shards are ~5M pages, so the cost model is not affected. A single-pass forward index would fix it for larger shards.
- **The work budget still works at 40M:** visiting 16 of 64 ranges gives a mean of 2.8 ms, 2.3x faster than the full final layout.
  - The final layout's overlap with exhaustive top 10 keeps falling with shard size: 0.77 (5M), 0.74 (21M across 4 shards), 0.71 (40M). Ties and pruning cut deeper on bigger shards.

**Cost model after Phase 3:** base **$18,745/month** (was $19,479), P(< $30k) **70%** (was 71%). CPU time per page can rise to 0.90 core-ns, or the share of the corpus each query scores to 11.5%, before the budget breaks.

## Phase 5, first experiment: a learned router (AI-2) over topical ranges (18 Dec 2026)

**Question:** can a learned router pick which parts of an index to search better than the index's own score bounds can? This is law X5 at small scale. Distribution across servers, the rest of Phase 5, is not done.

**Setup:**
- **Shards:** the bisected MS MARCO index from Phase 2, cut into 64 doc-id ranges. Bisection makes them topical, so they stand in for 64 topical shards.
- **Training data:** 100,000 MS MARCO training queries, each labelled with which ranges hold its exhaustive top 10.
- **Features:** per range, the query's score upper bound and score mass. Both come from index statistics; a production router would keep the mass as a precomputed term × range table.
- **Routers:**
  - **bound** visits ranges by score upper bound, which is Phase 2's anytime ranking;
  - **mass** visits by total score mass, a statistical router in the style of ReDDE and CORI (D08);
  - **learned** is a LightGBM LambdaMART ranker over those features (D17), trained on 90,000 queries.
- **Evaluation:** dev (6,980 queries), TREC DL19 and DL20, against judged quality.

Run: [scripts/phase5-router.sh](scripts/phase5-router.sh) → [runs/phase5-router](runs/phase5-router).

| Router | Ranges visited (of 64) | Recall of exhaustive top 10, dev | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Dev mean ms |
|---|---:|---:|---:|---:|---:|---:|
| bound | 4 | 0.475 | 0.412 | 0.341 | 0.122 | 0.49 |
| bound | 8 | 0.647 | 0.471 | 0.407 | 0.147 | 0.60 |
| bound | 16 | 0.814 | 0.505 | 0.462 | 0.166 | 0.89 |
| mass | 8 | 0.643 | 0.437 | 0.397 | 0.148 | 0.71 |
| mass | 16 | 0.788 | 0.500 | 0.432 | 0.164 | 0.97 |
| **learned** | 4 | **0.627** | 0.460 | 0.392 | 0.147 | 0.49 |
| **learned** | 8 | **0.775** | 0.462 | 0.442 | 0.164 | 0.69 |
| **learned** | 16 | **0.890** | 0.492 | 0.475 | 0.174 | 0.90 |

Exhaustive scoring: DL19 0.506, DL20 0.477, dev 0.184.

**Findings:**
- **The learned router halves the ranges needed for the same recall.**
  - 8 learned ranges recover 77.5% of the exhaustive top 10; bound order needs about 16 for that.
  - On dev and DL20, judged quality at 8 learned ranges matches bound order at 16.
  - At 16 ranges the learned router comes within 1 point of exhaustive on dev MRR and DL20.
- **DL19 is the exception.** There the learned router is 1-2 points below bound order at 8 and 16 ranges. DL19 has only 43 queries.
- **CPU falls less than the range count.** The learned router picks heavier ranges, so 8 learned ranges take 0.69 ms against 0.89 ms for 16 bound-order ranges: about 1.3x less CPU at equal quality, not 2x.
- **The statistical router (mass) is no better than the bounds.**

**What this means for the claim:** this is the first measurement of the AI-2 lever. The cost model's scenario "router halves the fraction scored" (P(under $30k) 71% → 98%) assumed 2x. This experiment shows 2x fewer ranges and 1.3x less CPU at equal quality, on passages and within one index.

**Still to do in Phase 5:**
- distribution across servers;
- routers that use query text (embeddings);
- the same experiment on web pages, with LLM-judged quality (needs Phase 4 labels).

## Phase 2: smaller index, work budget, per-shard laws (18 Dec 2026)

**Setup:** same laptop. The engine gained a `se rewrite` command:
- graph bisection (A13), run on 1M-page chunks so memory stays at 1.4 GB;
- URL ordering;
- static pruning by share of each page's score (C02);
- impact re-quantization;
- a choice of doc-id codec: SIMD-BP128, Elias-Fano per block, or a per-block hybrid of the two.

It also gained **anytime ranking** (B08): each shard is cut into 64 doc-id ranges, ranges are visited from the highest score bound down, and a budget caps how many get visited.

Tests:
- 21 tests pass.
- Rewritten indexes return exactly the same results.
- Anytime ranking with no budget returns exactly the same scores as scoring every page.

Runs: [scripts/phase2.sh](scripts/phase2.sh) → [runs/phase2-msmarco](runs/phase2-msmarco), [runs/phase2-ladder](runs/phase2-ladder).

**Measurement noise:** single-query latency on this laptop varies about ±15% between identical runs. The i5-12450H mixes fast and slow cores, and WSL cannot pin a process to a fast one. Differences below ~15% are not conclusions.

### Exit criteria

| Criterion | Result |
|---|---|
| ≤ 300 bytes per page measured | **Met with the compact setting:** 286 bytes per page at 6M FineWeb pages (bisection, 95% pruning, 6-bit impacts, hybrid codec). The production setting keeps 8-bit impacts (see work budget below): 347 bytes at 1M pages with the hybrid codec, about 310–320 at 6M by law S1. That is above 300, but far under the 768 break-even |
| Quality-vs-budget curve | Done: judged on MS MARCO; on FineWeb as overlap with the exhaustive top 10 |
| Cost model rerun | Done, below |

### What each lever does (MS MARCO passages, 8.8M)

| Index | Bytes/passage | Doc-id bits | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Mean ms |
|---|---:|---:|---:|---:|---:|---:|
| Phase 1 (crawl order) | 76.4 | 10.56 | 0.5057 | 0.4769 | 0.1842 | 2.08 |
| Graph bisection | 74.1 | 9.98 | 0.5057 | 0.4769 | 0.1842 | 2.09 |
| + hybrid doc-id codec | 66.2 | 7.88 | 0.5057 | 0.4769 | 0.1842 | 2.14 |
| Bisection, prune to 95% of score | 70.2 | 10.42 | 0.4864 | 0.4745 | 0.1832 | 1.85 |
| Bisection, prune to 90% | 66.0 | 10.76 | 0.4882 | 0.4678 | 0.1782 | 1.70 |
| Bisection, prune to 80% | 58.5 | 11.37 | 0.4873 | 0.4468 | 0.1705 | 1.35 |
| Bisection, 6-bit impacts | 66.5 | 9.98 | 0.5069 | 0.4770 | 0.1815 | 1.75 |
| Bisection, 5-bit impacts | 62.4 | 9.98 | 0.5000 | 0.4713 | 0.1749 | 1.58 |
| Bisection, 4-bit impacts | 57.9 | 9.98 | 0.5063 | 0.4561 | 0.1633 | 1.69 |
| Bisection, 95%, 6-bit, hybrid | 55.9 | 8.26 | 0.4947 | 0.4691 | 0.1801 | 2.03 |

Doc ids under each codec, bits per posting:

| Codec | Crawl order, 1M FineWeb | Bisection, 1M FineWeb | Bisection, MS MARCO |
|---|---:|---:|---:|
| SIMD-BP128 | 7.92 | 7.72 | 9.98 |
| Elias-Fano per block | 7.05 | 6.38 | |
| Hybrid, per block | | | 7.88 |
| Interpolative, size estimate | 7.01 | 5.77 | 6.73 |

**Codec findings:**
- Bisection makes doc ids more compressible: 18% fewer bits under interpolative coding on web pages.
- SIMD-BP128 sees only 3% of that gain, because each block of 128 pays for its largest gap.
- Elias-Fano and the hybrid codec capture most of it, at about +15% query time.

**Pick:** SIMD-BP128 while the fleet is CPU-bound, the hybrid codec where storage binds. See [DECISIONS.md](DECISIONS.md) decision 2.

### Work budget: quality vs share of the shard visited (S2)

Anytime ranking over 64 ranges, top 10, MS MARCO:

| Order | Ranges visited | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Mean ms |
|---|---:|---:|---:|---:|---:|
| Crawl order | 8 | 0.350 | 0.289 | 0.073 | 0.48 |
| Crawl order | 16 | 0.425 | 0.352 | 0.103 | 0.71 |
| Crawl order | 32 | 0.461 | 0.406 | 0.140 | 1.14 |
| Bisection | 8 | 0.471 | 0.407 | 0.147 | 0.55 |
| **Bisection** | **16** | **0.505** | **0.462** | **0.166** | **0.76** |
| Bisection | 32 | 0.503 | 0.479 | 0.179 | 1.08 |
| Bisection | until safe (58.5 on average) | 0.506 | 0.478 | 0.184 | 1.50 |
| Bisection, 6-bit impacts | 16 | 0.472 | 0.435 | 0.164 | 0.84 |
| Bisection, prune 95% | 16 | 0.486 | 0.462 | 0.166 | 0.99 |
| Block-max MaxScore, no ranges | all | 0.506 | 0.477 | 0.184 | 2.09 |

**Work-budget findings:**
- **Bisection is what makes a work budget work.** Its doc-id ranges are topical, so the first quarter of them holds most of the answers.
- **Visiting 16 of 64 ranges is 2.7x faster than scoring every candidate.** It loses nothing on DL19, 1.5 points on DL20 and 1.9 on dev.
- **Ranking ranges by bound beats plain block-max MaxScore** (1.50 vs 2.09 ms) even with no budget, with identical results.
- **6-bit impacts hurt under a budget.** They cost nothing when every page is scored, but their coarser bounds order ranges worse. Production keeps 8-bit.

On FineWeb there are no judgments, so the same curve is measured as the share of the exhaustive top 10 recovered (pruned 6-bit index):

| Pages | Pruning alone | 8/64 ranges | 16/64 | Until safe |
|---:|---:|---:|---:|---:|
| 1M | 0.79 | 0.33 | 0.51 | 0.79 |
| 6M | 0.77 | 0.22 | 0.38 | 0.77 |

**On web pages, top-10 overlap falls faster than judged quality does on MS MARCO.**
- Pruning plus 6-bit impacts reorders near-ties, so overlap with the exact top 10 is a strict proxy.
- At a fixed 64 ranges, larger shards recover less per range visited. The number of ranges per shard has to grow with shard size, and the Phase 5 router is meant to pick the ranges.
- Recovering judged quality on web pages needs the LLM labels of Phase 4.

### Shard-size ladder (S1, S3, S4)

FineWeb, 10K to 14M pages. "Final" is bisection + 95% pruning + 6-bit impacts + SIMD-BP128 (up to 6M pages; bisecting 10M and 14M would take 2-3 hours on this laptop). Latency: MS MARCO dev questions, top 10, one thread. [laws.md](runs/phase2-ladder/laws.md), [laws.png](runs/phase2-ladder/laws.png).

| Pages | Bytes/page: built → final (hybrid) | Postings/page | Mean ms: built → final | ns/page: built → final | Build pages/s | Bisection s per 1M pages |
|---:|---|---:|---|---|---:|---:|
| 10K | 522 → 458 (433) | 199 → 171 | 0.03 → 0.03 | 3.45 → 3.34 | 13,083 | 64 |
| 30K | 486 → 418 (389) | 202 → 173 | 0.06 → 0.05 | 1.90 → 1.82 | 9,915 | 78 |
| 100K | 453 → 382 (350) | 200 → 171 | 0.12 → 0.11 | 1.19 → 1.10 | 11,548 | 143 |
| 300K | 432 → 357 (325) | 199 → 171 | 0.31 → 0.23 | 1.02 → 0.76 | 10,359 | 222 |
| 1M | 415 → 336 (304) | 199 → 171 | 0.65 → 0.51 | 0.65 → 0.51 | 7,948 | 273 |
| 3M | 404 → 325 (293) | 199 → 171 | 1.59 → 1.07 | 0.53 → 0.36 | 8,952 | 300 |
| 6M | 397 → 319 (**286**) | 199 → 171 | 2.44 → 1.74 | 0.41 → **0.29** | 9,732 | 319 |
| 14M | 391 | 200 | 4.11 | **0.293** | 7,278 | not run |

Production setting at 1M pages (bisection, 95% pruning, **8-bit** impacts): **379 bytes/page with SIMD-BP128, 347 with the hybrid codec.**

**Laws** (bootstrap 95% intervals):

| Law | Fit | Data |
|---|---|---|
| **S1** index bytes per page | built: 666 − 17.5 ln n; final: 639 − 21.3 ln n | 10K–14M |
| **S3** latency | built: ∝ n^0.69 [0.62, 0.75]; final: ∝ n^0.68 [0.67, 0.70] | 300K–14M and 300K–6M |
| **S3** local slope, final, between consecutive sizes | 0.66, 0.67, 0.68, 0.70 | 100K–6M |
| **S4** build | 7,300–11,500 pages/s on 12 laptop threads | peak memory 4.9 GB at 14M pages |
| **S4** bisection | 5–6 minutes per 1M pages; cost per page grows slowly with chunk size | |

**Two things to watch:**
- **Time per page keeps falling as shards grow,** because latency grows slower than the shard: about n^0.7.
- **The local slope creeps up** (0.66 → 0.70), so the fall slows. Extrapolated to 100M-page shards, as built, the fit gives 0.17 ns/page [0.14, 0.19]. That is 7x beyond the data; Phase 3 measures it on a real server.

**Measurement notes:**
- An index must be in memory to be timed. The first 10M-page measurement ran 3.5x slow because the index was still on disk, so it was discarded. The ladder now pre-reads each index and times a second, warm run.
- The 10M point was not rebuilt.
- These are laptop cores. Server cores are faster.

### What this means for the cost claim

Phase 2 replaces two inputs of [cost_model.py](cost_model.py):

| Input | Phase 1 | Phase 2 | Basis |
|---|---:|---:|---|
| ns per page scored | 0.60 | **0.337** | 0.293 measured at 14M pages as built, +15% for the hybrid codec. Conservative: production shards are bigger and pruned |
| Index bytes per page | 415 | **347** | production setting at 1M pages; bytes fall with shard size |

**Base: $19,479/month** (Phase 1: $23,884). The index fleet is storage-bound again (26 AX102s), which is why the hybrid codec is the production pick.

| | Phase 1 | Phase 2 |
|---|---:|---:|
| ns per page at break-even | 0.86 | 0.86 (2.6x headroom) |
| Fraction of the corpus scored at break-even (base 5%) | 7.2% | 12.8% |
| Queries/s at break-even | 144 | 256 |
| Hardware price rise at break-even | 1.26x | 1.54x |
| Pages at break-even | 133B | 180B |
| P(under $30k), all ranges sampled | 29% | **71%** |
| ...if the learned router halves the fraction scored | 78% | **98%** |

The in-shard work budget is a further lever, and the base does not take it: 16 of 64 ranges cuts CPU per query 2.7x at −0 to −2 pts. While the fleet is storage-bound it would not lower the bill; it adds headroom against the CPU risk.

## Phase 1: our lexical engine (17 Dec 2026)

**Setup:** same laptop as Phase 0 (Intel i5-12450H, 12 threads; WSL2 with 7.7 GB RAM). Our engine `se` ([crates/se](crates/se)):
- **Text processing:** Porter2 stemming and Lucene's English stopwords.
- **Scoring:** BM25F (k1 0.9; body b 0.4; URL field weight 10, b 0.75), stored as 8-bit impacts.
- **Index layout:** SIMD-BP128 blocks of 128 postings with per-block maximum scores.
- **Query algorithm:** block-max MaxScore.
- **Not yet applied:** doc ids are in crawl order (no reordering) and nothing is pruned. Both come in Phase 2.
- **Build:** the indexer writes sorted runs of at most 2 GB, then merges them.

One command reproduces everything: `bash scripts/phase1.sh` → [runs/phase1-20261217-150100/summary.json](runs/phase1-20261217-150100/summary.json).

PISA (commit 180d5a8, 5 Dec 2026) used the same text processing and BM25, SIMD-BP128 blocks, and 64-posting block-max data: [scripts/pisa-baseline.sh](scripts/pisa-baseline.sh).

### Exit criteria

| Criterion | Result |
|---|---|
| nDCG@10 within 1 point of PISA and Anserini on TREC DL | **Met.** DL19 0.506 (PISA 0.505, Anserini 0.506). DL20 0.477 (0.8 points below PISA, 0.3 below Anserini) |
| Demo over 10M pages on the laptop | **Partly met.** Ran at 6M pages: 2.7 ms mean latency, web UI working. 10M is waiting on the download ([below](#demo-at-6m-pages-10m-pending-download)) |

### Quality (MS MARCO passages, BM25 k1 0.9, b 0.4)

| Test | Engine | nDCG@10 | MRR@10 | Recall@1000 |
|---|---|---:|---:|---:|
| TREC DL 2019 | **se** | **0.5057** | 0.7140 | 0.7634 |
| | PISA | 0.5050 | 0.7024 | 0.7647 |
| | Anserini (published) | 0.5058 | | 0.7501 |
| TREC DL 2020 | **se** | **0.4769** | 0.6514 | 0.7867 |
| | PISA | 0.4851 | 0.6800 | 0.7896 |
| | Anserini (published) | 0.4796 | | 0.7863 |
| MS MARCO dev (6,980 queries) | **se** | 0.2305 | **0.1842** | 0.8572 |
| | PISA | 0.2303 | 0.1856 | 0.8604 |
| | Anserini (published) | | 0.1840 | 0.8526 |

Phase 0's untuned Tantivy baseline scored 0.456 and 0.486 nDCG@10.

**Correctness:** 14 tests pass. On 1,000 MS MARCO dev queries, MaxScore and block-max MaxScore return exactly the same top 100 as scoring every page (`se verify`).

### Speed (top-10, one thread)

MS MARCO passages, 8.8M, 6,980 dev queries:

| Engine and algorithm | Mean | p50 | p99 | ns per page |
|---|---:|---:|---:|---:|
| se, MaxScore | **1.81 ms** | 0.86 | 12.61 | **0.205** |
| se, block-max MaxScore | 1.94 ms | 0.96 | 13.24 | 0.220 |
| se, scoring every page | 12.34 ms | 7.57 | 68.61 | 1.395 |
| PISA, MaxScore | 2.39 ms | 1.53 | 11.72 | 0.270 |
| PISA, block-max MaxScore | 3.29 ms | 2.11 | 17.12 | 0.373 |
| PISA, block-max WAND | 2.73 ms | 1.35 | 20.13 | 0.309 |

How the two engines were timed:
- PISA times only the query evaluation. Our times also include parsing the query and looking up its terms.
- Both ran while a dataset download was going on in the background.
- On these short passages, block-max data does not pay for its lookups, in either engine.

1M FineWeb web pages, with the same 6,980 questions:

| | se | Tantivy (Phase 0) |
|---|---:|---:|
| Mean latency | **0.60 ms** | 3.45 ms |
| p99 | 3.91 ms | 17.56 ms |
| ns per page | **0.60** | 3.45 |
| Throughput, 12 threads | 8,634 QPS | 1,560 QPS |
| Navigational hit@1, 249 Tranco homepages | 0.888 | 0.859 |
| Index bytes per page | 415 | 448 |

The URL field weight was tuned on the same 249 navigational queries: weight 2 gives 0.735, weight 5 gives 0.855, weight 10 gives 0.888. A held-out navigational set comes with the crawl in Phase 6.

### Index size and build

| Corpus | Postings per page | Bytes per page | By component | Build, 12 threads | Peak memory |
|---|---:|---:|---|---|---:|
| FineWeb 1M | 199 | **415** | doc ids 197 (7.9 bits each), impacts 152 (6.1 bits each), block tables 33, term dictionary 25, doc table 8 | 9,445 pages/s | 2.4 GB |
| MS MARCO 8.8M | 30 | 76 | doc ids 40, impacts 24, block tables 3.5, dictionary 1.3, doc table 8 | 80,926 pages/s | 1.8 GB |
| PISA, MS MARCO | | 80 | postings 51, block-max data 12, lexicons 17 | 1,125 s in total (we take 109 s); its parser had to be limited to 4 threads to fit in memory | |

Plan budget (section 3 of [PLAN.md](PLAN.md)): doc ids 98 bytes and impacts 56 bytes per page, after recursive graph bisection (4.34 bits per id) and pruning. Today's 415 bytes is with neither applied. Phase 2 does both.

### Text store bake-off

1M FineWeb pages, 3,148 bytes of text and URL per page on average. Every 20th page compressed on its own and read back at random:

| Codec | Dictionary | Bytes per page | Ratio | Compress, MB/s per core | Decode, µs per page |
|---|---:|---:|---:|---:|---:|
| gzip level 6 (baseline) | none | 1,471 | 2.12 | 22.7 | 19.7 |
| zstd level 3 | none | 1,496 | 2.08 | 73.4 | 6.1 |
| zstd level 19 | none | 1,436 | 2.17 | 2.7 | 6.0 |
| zstd level 3 | 1 MB trained | 1,235 | 2.52 | 63.3 | 6.9 |
| **zstd level 9** | **1 MB trained** | **1,099** | **2.84** | **8.7** | **5.9** |
| zstd level 19 | 1 MB trained | 1,025 | 3.04 | 0.6 | 5.2 |
| zstd level 19 | 4 MB trained | 998 | 3.12 | 0.2 | 8.5 |
| zstd level 9 | 56 MB sampled raw | 1,128 | 2.76 | 3.2 | 16.0 |
| RLZ | 14 MB sampled | 1,295 | 2.41 | 0.2 | 37.2 |
| RLZ | 56 MB sampled | 1,186 | 2.63 | 0.1 | 16.2 |

**Pick: zstd level 9 with a 1 MB trained dictionary.** The whole 1M-page store measures 1,115 bytes per page and builds in 67 s.
- At 100B pages the crawl brings in about 26 MB/s of text, which this compresses on 3 cores.
- RLZ lost on size, speed and decode time. Our RLZ stores positions at a fixed width and needs a suffix-array search per page; the RLZ papers (N01) entropy-coded positions, so they were not directly comparable.
- The plan had assumed 3,100 bytes per page before Phase 1, and an RLZ estimate of 2.0 KB.

### What this means for the cost claim

Phase 1 replaces three inputs of [cost_model.py](cost_model.py) with measurements:

| Input | Was | Now | Effect |
|---|---:|---:|---|
| Text bytes per page | 3,100 | 1,115 | −$3.6k |
| ns per page scored | 0.2 (assumed) | 0.60 (1M web pages) | The index fleet becomes CPU-bound: 38 AX102 instead of 22, +$5.9k |
| Index bytes per page | 300 (budget) | 415 (unpruned) | None while CPU-bound: 38 servers have more than enough disk |

**Base: $23,884/month, still under $30k.** The margin is thinner:

| | Before Phase 1 | Now |
|---|---:|---:|
| CPU time per query, base (fraction scored × pages × ns per page) | 1.0 core-s | 3.0 core-s |
| CPU time per query at break-even | 3.5 core-s | 4.3 core-s (0.86 ns per page at 5% scored, or 7.2% scored at 0.60 ns) |
| Queries/s at break-even | 352 | 144 |
| Hardware price rise at break-even | 1.39x | 1.26x |
| P(under $30k), sampling all ranges | 55% | **29%** |

| Scenario | P(under $30k) | Median | 90th percentile |
|---|---:|---:|---:|
| Phase 1 as measured | 29% | $36.0k | $56.2k |
| The learned router halves the fraction scored (AI-2, Phase 5) | 78% | $25.5k | $34.4k |
| ...and time per page halves | 98% | $23.0k | $27.1k |

**CPU time per query is now the risk that decides the claim, as Phase 0 warned.** Three things should lower the 0.60 ns, and each is measured next:
- **Shard size.** It was measured on a 1M-page index; a production shard holds about 100 times more. The top-k threshold rises with more pages, so pruning skips more: the 10M demo and the Phase 2 ladder measure this.
- **Server CPU.** The laptop core is slower than the Ryzen cores in an AX102 (Phase 3).
- **Doc-id reordering** (Phase 2). Published results show it speeds up pruning.

The fraction scored per query falls only through the router (Phase 5) and the per-query work budget (Phase 2).

### Demo at 6M pages (10M pending download)

`PAGES=6000000 bash scripts/demo.sh` → [runs/demo-6000000-20261217-154659](runs/demo-6000000-20261217-154659). It took 25 minutes end to end on the laptop, starting from parquet files: conversion, index, text store, measurements, then the web UI at http://localhost:8080.

**Why 6M and not 10M:** the download slowed from 4.5 MB/s to 0.66 MB/s and stalled twice, so only 6 of the 10 FineWeb files arrived. `bash scripts/demo.sh` runs the full 10M once the files are downloaded. Nothing in the engine changes at 10M: it already handled 6M pages in 9 sorted runs.

| | 1M pages | 6M pages |
|---|---:|---:|
| Index bytes per page | 415 | **397** (2.38 GB) |
| Text store bytes per page | 1,115 | 1,110 |
| Build, pages/s on 12 threads | 9,445 | 9,695 |
| Mean latency, top 10, MS MARCO dev questions | 0.60 ms | 2.72 ms |
| p99 latency | 3.91 ms | 17.39 ms |
| **ns per page** | 0.60 | **0.45** |
| Throughput, 12 threads | 8,634 QPS | 3,110 QPS |
| Navigational hit@1 | 0.888 (249 homepages, URL weight tuned on them) | 0.813 (1,000 homepages, at most 249 seen in tuning) |

**First per-shard scaling evidence.** With 6x the pages, latency grew only 4.5x: about N^0.84, so the time per page fell 25%. The other per-shard numbers:
- Bytes per page also fall slightly, as the term dictionary is shared by more pages.
- Peak memory was 4.7 GB, inside the 16 GB design limit and the laptop's 7.7 GB.
- Two points are not a law; Phase 2 fits S1–S4 from 10K to 100M pages.

At the 6M-page values (0.45 ns, 397 bytes, 1,110 bytes of text), the cost model gives **$20,943/month**. The base in the cost model stays at the more conservative 1M-page value until the Phase 2 ladder measures the trend.

Quality caveat seen in the demo: plain BM25 has no page-quality or spam signal, so for health questions low-quality pages can outrank reputable ones. Page quality (AI-1) and the learned ranker (AI-5) come in Phase 4.

## Phase 0: baseline (17 Dec 2026)

**Setup:** laptop (Intel i5-12450H, 12 threads; WSL2 with 7.7 GB RAM). Tantivy 0.22 BM25 over body + URL fields, doc ids and term frequencies, no positions, no doc-id reordering, no pruning, default tokenizer (no stemming). One merged segment. Run: `bash scripts/phase0.sh` → `runs/phase0-20261217-121447/summary.json`.

### Size and build

| Corpus | Pages | Bytes/page | Build |
|---|---:|---:|---|
| FineWeb sample-10BT (first 1M) | 1,000,000 | **448** (postings 397, term dictionary 40, other 11) | 39 s + 13 s merge (~26k pages/s) |
| MS MARCO passages | 8,841,823 | 76 | 48 s + 30 s merge (~184k passages/s) |

Plan: design budget 300 bytes/page, target 234, break-even 768. The untuned baseline is already under break-even.

### Latency and throughput (top-10, single thread; throughput on 12 threads)

| Queries | Index | Mean | p50 | p99 | Throughput |
|---|---|---:|---:|---:|---:|
| 6,980 MS MARCO dev questions | FineWeb 1M | 3.45 ms | 2.09 ms | 17.56 ms | 1,560 QPS |
| 249 one-word navigational | FineWeb 1M | 0.03 ms | 0.02 ms | 0.36 ms | 67,251 QPS |
| 43 TREC DL 2019 questions | MS MARCO 8.8M | 50.8 ms | 54.3 ms | 132.9 ms | 90 QPS |
| 54 TREC DL 2020 questions | MS MARCO 8.8M | 38.2 ms | 41.3 ms | 84.9 ms | 84 QPS |

### Quality

| Test | nDCG@10 | MRR@10 | Recall@1000 |
|---|---:|---:|---:|
| TREC DL 2019 passages | 0.456 | 0.582 | 0.712 |
| TREC DL 2020 passages | 0.486 | 0.625 | 0.753 |
| Navigational, 249 Tranco homepages in the sample | hit@1 0.859 | | |

For reference, Anserini's published BM25 regressions report about 0.51 (DL 2019) and 0.48 (DL 2020) nDCG@10. The DL 2019 gap is expected: the baseline has no stemming and uses default BM25 parameters. Phase 1's exit requires closing it.

### What this means for the cost claim

The cost model's largest uncertainty is CPU time per page in the part of the index a query visits. The plan assumed **0.2 ns per page**. Measured on this baseline:

| Query type | ns per page visited |
|---|---:|
| Question-style (MS MARCO dev, on FineWeb) | **3.45** |
| Long questions (TREC DL, on MS MARCO) | 4.3-5.7 |
| One-word navigational | 0.03 |

At 3.45 ns/page the 100B-page bill depends on how much of the index a query visits:

| ns/page | Share of index visited | Monthly total | Index servers |
|---:|---:|---:|---:|
| 3.45 | 5% (plan base) | $92.8k | 216 |
| 3.45 | 1% | $29.7k | 44 |
| 1.0 | 5% | $37.0k | 64 |
| 1.0 | 2% | $23.0k | 26 |
| 0.5 | 5% | $25.2k | 32 |

**So the risk the plan ranked first is real.** On this baseline the claim holds only if queries visit about 1% of the index, or the engine gets several times faster per page. Expected to help, each to be measured:
- Web queries are shorter than these question sets (the one-word set is 100x cheaper).
- Recursive graph bisection ordering speeds up dynamic pruning (published work: ~1.7x for score-at-a-time on ClueWeb09B, B08).
- Our own MaxScore / block-max engine instead of the baseline, and a server CPU instead of a laptop.
- The per-query work budget caps the cost by construction; Phase 2 measures what that costs in quality.
- The learned router (AI-2) targets visiting 1-2% of the index.

The plan's base case stays at 0.2 ns/page until our engine is measured in Phase 2; this table is the honest view of where things stand today.

### Environment notes

- PyTorch 2.15 is installed but cannot use the GPU: the NVIDIA driver (537.70) is older than this build needs. Update the driver before Phase 4.
- WSL has 7.7 GB of the laptop's 16 GB. The 100M-page ladder rung in Phase 2 may need more (`.wslconfig`).
