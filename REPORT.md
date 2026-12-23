> **Update, 23 Dec 2026 (directive 23c):** see [DECISION-REPORT-23C.md](DECISION-REPORT-23C.md).
> - **The bill:** $29,826 (46 AX102 + 7 GEX45) at 50 q/s in both cost views, with every constraint enforced. It uses E21-Q routing and E20's separate coordinator, measured on the 104.9M-page shard under the production RAM cap.
> - **Quality:** dev MRR@10 0.327.
> - **Not robust:** a 30% cache costs $31,595.

> **Update, 23 Dec 2026:** see [DECISION-REPORT.md](DECISION-REPORT.md).
> - **The bill:** with every constraint enforced, including the frozen judge queue rule and whole-shard placement, the best measured design (E13g + E15 + E16 + E17) costs **$30,127** at 50 q/s (46 + 8 GPUs). That is $127 over the budget. Under the queue rule's secondary reading it costs $29,826.
> - **Storage:** the evidence store measured over all 104.9M pages is 258.34 B/page (the 218 B/page figure was a truncation artifact, retracted).
> - **E17** cuts first-stage CPU to 0.52× with exact results on real partitions.
> - **Scaling laws** with held-out errors are in [SCALING.md](SCALING.md).
> - The text below is the 22 Dec report.

# A web search engine for 100 billion pages: scaling laws and cost

Report as of 22 December 2026, late (E13g, Rust selection, V7, robustness and cost reconciliation added). Every number links to the experiment that measured it; each experiment's predictions and decision rule were committed before it ran.

## The claim and where it stands

**Task:** build a search engine, derive its scaling laws, and show it can serve 100 billion web pages for under $30,000 a month of infrastructure.

**Quality target** (set by the project owner): search quality within an absolute 0.01 nDCG@10 of exhaustive search on TREC DL 2019, DL 2020 and MS MARCO dev.

**Design load:** 50 queries/s on average, about 4.3 million searches a day.
- The fleet keeps 50% CPU headroom, so busy hours up to 100 queries/s are covered.
- That is a launch-stage search API. Established engines are about 20x busier: Brave Search reported about 2.4 billion searches a month (~930/s), and DuckDuckGo 102 million on 11 Jan 2021 (~1,180/s).

**Where it stands (22 Dec 2026, late): a nominal, model-projected pass, not a robust one.**

**The design: E13g.** It is quality-valid and projects under $30k at 50 queries/s in both cost views ([COSTS.md](COSTS.md)).
- BM25's top 160 from 1/16 of the index, re-ranked by MiniLM.
- For each long page MiniLM reads the first 64 tokens plus the 127-token span, within the first 240 stored tokens, that best matches the query.
- The stored tokens are kept losslessly in 257.94 B/page with a 255-context code.
- **$29,525 a month: 46 AX102 index servers + 6 judge GPUs.**

**What is measured:**
- Quality on DL19/DL20 documents passes the 0.01 gate, but narrowly: DL20 is +0.0019 over the line.
- The gate is a point-estimate rule. The paired 95% interval of E13g − W480 on DL20 is −0.027 to +0.009, so non-inferiority within 0.01 is not shown statistically. W192, the rejected design, has an interval of −0.033 to −0.001.
- On passages it equals W192, which passed every passage gate.
- The store size is measured on a never-used sample, and every page decodes exactly.
- The Rust decoder and query-time selection are built. Selection is identical to the Python reference on all 14,080 test pairs, at 1.4-2.6 ms decode + 2.4-2.9 ms selection per query.
- First-stage time comes from fresh queries under the production RAM share (V7).

**What is projected:**
- Server-class GPU speed (2,143 pairs/s, scaled from the laptop's measured 1,601).
- The 40% result cache.
- SMT gain on the AX102.
- Disk bandwidth.

**Why it is not robust** ([E13-RESULTS.md](E13-RESULTS.md), robustness):
- Under the frozen CPU reading, a 30% cache or an SMT gain of 1.15 adds 6 servers ($31.7-32.0k).
- At the bursty 2× peak with one judge GPU down, the queue saturates (p99 5.2 s). 9 GPUs are needed: $30,428.
- A robust version costs about $30.4k (current evidence) to $32.6k (frozen reading).
- At 100 queries/s the bill is $34,400.

The base engine is routed BM25 over 5/16 of the index. Its cost for 100B pages:

| Average load | Searches a day | Cost for 100B pages | Per 1,000 searches |
|---:|---:|---:|---:|
| 30 queries/s | 2.6M | $27,351/month | $0.35 |
| **50 queries/s (design load)** | **4.3M** | **$37,629** | **$0.29** |
| 100 queries/s | 8.6M | $64,793 | $0.25 |
| 300 queries/s | 25.9M | $172,715 | $0.22 |
| ~930 queries/s (Brave-scale) | 80.4M | $514,099 | $0.21 |

**The base engine is over $30k at the design load.** It stays under $30k up to 35 queries/s. Across the uncertainty ranges, the chance of staying under $30k at 50 queries/s is 11% (median $41.9k).
- **Why the base moved from $28,819:** Stage 5 timed it on 105M web pages in the production layout, with RAM capped at production's share (29.7 B per page). It made 54 disk reads per query, and the time per page became 0.489 ns, not 0.322 ([E10-RESULTS.md](E10-RESULTS.md), Stage 5). The earlier RAM test (E3e) let its measured pass use up to twice its cap.
- **Its quality margin is also zero:** with one of the three routers used in the project, it misses the 0.01 target on DL19 by 0.0008.

**Every design, both cost views** (full table and method in [COSTS.md](COSTS.md)):
- W designs take BM25's top 160 from 1/16 of the index and re-rank them with a small cross-encoder (MiniLM) on each page's stored tokens.
- View A is the frozen rules. View B is current evidence: V7 query times, with fleet size, RAM per page and disk bandwidth solved together.

| Design | View A, 50 q/s | View B, 50 q/s | View B, 100 q/s | Quality |
|---|---:|---:|---:|---|
| **E13g: lead + evidence within 240 stored tokens, 255-context code (257.94 B/page)** | **$29,525** | **$29,525** | $34,400 | passes (DL20 +0.0019); nominal |
| W192 prefixes, Huffman (237.70 B/page) | $29,525 | $29,525 | $34,400 | not adopted: −0.016 to W480 on DL20 documents |
| W208-W256 plain prefixes, Huffman | $29,525-31,595 | $29,525-31,595 | $34,701-35,604 | all fail DL20 |
| W96 (fixed width) | $28,922 | $27,454 | $33,195 | rejected: −0.042 on long documents |
| E13b: lead + evidence within 480 stored tokens | $34,664 | $34,664 | $35,868 | passes (DL20 +0.017 vs W480) |
| W480 prefixes, Huffman (453.17 B/page) | $36,470 | $36,470 | $39,481 | the gate's reference |
| FINAL (BM25 + 1-bit sketch) | $32,226 | $32,960 | $45,441 | valid on passages; long documents untested |
| Base (BM25, 5/16) | $37,629 | $34,693 | $56,717 | margin at the limit, router-dependent |

**W's costs:**
- **Its first stage is cheap:** 10.5 ms per 105M pages with fresh queries at production RAM, against the base's 26.0 ms. It reads 1/16 of the index instead of 5/16, and 4 times fewer bytes from disk.
- **What it pays for is storage, RAM and judge GPUs.** Every W fleet in view B is storage-bound, so prefix bytes move the price and code speed does not.
- E13g's store has 5.3 B/page of margin before the next server pair (263.2 B).

**What the last two days established:**
- **Plain prefixes cannot pass.** Every prefix of 192-256 body tokens fails DL20 documents. Long pages need the part that matches the query, not more of the start (E13a).
- **Query-time evidence works.** Showing the judge the lead plus the best-matching span passes. Over 480 stored tokens it beats W480 itself; over 240 tokens it passes narrowly (E13b, E13f, E13g).
- **A stored, query-independent evidence span does not pass** (E13c).
- **Context coding saves 7-9% over Huffman losslessly** (E14, E14b): 257.94 B/page at 240 tokens with 255 contexts, exact on 100,000 pages.
- **Disk bandwidth, newly priced, binds the BM25 designs:**
  - base and FINAL need 92-94% of two NVMe drives at peak;
  - W needs 45%.
- **The prediction record is 89 of 115 held** ([LEDGER.md](LEDGER.md)), 46 of 50 from E13 on. Every miss since E13 was a result better for the design than predicted.

**Other cost facts:**
- **W scales with load far better than the base:** at 100 queries/s, W192 is $34.4k against the base's $64.8k.
- **Indexing, storing and crawling 100 billion pages fit easily:** under $10k of any bill.
- **Inputs:** measured on our own engine and data, on free hardware (a laptop and GitHub's free runners), plus one Azure VM paid from student credits.
- **Not measured:**
  - The result cache (40% of queries) is cited from published query-log studies. Without it the base costs $56.0k at 50 queries/s.
  - GPU and server speeds are projected from the laptop and the runners.

## The engine

Written from scratch in Rust ([crates/se](crates/se)).
- **Matches the reference engines:** Anserini and PISA on TREC DL (DL19 nDCG@10 0.506, PISA 0.505). Faster than PISA on MS MARCO dev: MaxScore at 1.81 ms against PISA's 2.39 ms per query ([RESULTS.md](RESULTS.md), Phase 1).
- **Index:** BM25F over text and URL, quantized impacts, recursive graph bisection for doc order, and a per-block hybrid of SIMD-BP128 and Elias-Fano. 367 bytes per page unpruned, plus 22 for navigation fields.
- **Query processing:**
  - block-max MaxScore with a safe starting threshold (each list's 10th-largest impact; [E3f](ROUTING.md));
  - anytime search over 64 topical doc-id ranges, visited in a learned router's order ([E5d](ROUTING.md)).
- **Navigation:** a separately scored homepage field with site popularity puts the homepage first for 97% of site-name queries over 105M pages ([NAVIGATION.md](NAVIGATION.md)).
- **Tooling:** `se merge` joins shard indexes; a Common Crawl replay tool measures the crawler ([crates/crawl](crates/crawl)).

## The scaling laws

| Law | Measured | Range | Where |
|---|---|---|---|
| Latency vs shard size (S3) | ~ n^0.69 | 10K-40M pages, laptop | [RESULTS.md](RESULTS.md), Phases 2-3 |
| Same, on server CPUs | ~ n^0.80 (0.205 ns/page at 105M), flattening past 52M | 5.3M-105M pages | [E3c](ROUTING.md) |
| Time per page vs share of the index in RAM | 1.09x at 27%, 1.48x at 13% (runner); 1.96x and 2.87x (Azure D4ds_v4) | 105M pages | [E3e, E3h](ROUTING.md) |
| Share of the corpus a query must score (X5), learned router | 95% of the exhaustive top 10: 35% (MS MARCO) to 53% (FineWeb), ∝ R^-0.05..-0.07 in the number of ranges | 64-1,024 ranges | [E5b](ROUTING.md) |
| Same, at the quality target | 5/16 of the corpus, at 0.55x exhaustive time | 64 ranges | [E5c, E5d](ROUTING.md) |
| Learned sparse index latency vs size | ~ n^0.89 (BM25: n^0.61) | 0.5M-4M pages | [LEARNED.md](LEARNED.md) section 14 |
| Fan-out tail over 20 shards | p99 1.19x the median shard | 105M pages | [RESULTS.md](RESULTS.md), Phase 3 |
| Query time vs candidate depth | top 100: 1.70x the top 10; top 1,000: 2.97x (whole index) | 8.8M passages | [E7b](REPRESENTATIONS.md) |
| Share needed when vectors re-rank | 8/16 for the same 0.01 target (BM25 alone: 5/16) | 64 ranges | [E7b](REPRESENTATIONS.md) |

## Beyond word matching: page vectors (E7)

The project owner asked whether other representations (embeddings, eigenvectors, file formats) would make a better index. Each was tested on all 8.8M MS MARCO passages ([REPRESENTATIONS.md](REPRESENTATIONS.md)):
- **A small embedding model (bge-small, 33M parameters) beats BM25 by 0.16-0.22 nDCG@10.**
- **BM25 finding candidates and page vectors re-ranking them matches it** without a vector index. The word index stays the only index, and each page also stores a vector.
- **Eigenvector methods (LSI) fail at this size** (0.003). **Static embeddings** fall below BM25. **Protocol Buffers** is a file format, not a retrieval method.

**What it does to the bill depends on what the quality target compares against.**

| Reading of the target | Cheapest setting | Quality (DL19 / DL20 / dev) | $/month at 50 q/s |
|---|---|---|---:|
| Routed vs the same ranker over the whole index (the rule used so far) | BM25 alone, 5/16 of the index (the base case) | 0.495 / 0.474 / 0.177 | 28,819 (37,629 after Stage 5) |
| Same, with vectors re-ranking | int8 vectors, top 100, 8/16 | 0.707 / 0.647 / 0.318 | 48,547 |
| Not worse than exhaustive BM25 by more than 0.01 | **1-bit vectors (48 B), top 100, 1/16 of the index** | **0.559 / 0.510 / 0.230** | **27,256** |

The third row is better than exhaustive BM25 on every set and cheaper than the base case, because a narrow search plus a re-ranker beats a wide search without one. A run with predictions fixed first (E7d) confirmed it.

**But it is not shown to hold at web scale (E7e).** The hybrid's gain over BM25 shrinks by 0.024-0.033 for every 10x more passages (0.3M to 8.8M). By the rule fixed before that run, its dev line reaching -0.006 at 100B marks it unsupported. That straight line is itself shaky on dev: on the same line, BM25's own score would go below zero at about 45M passages, and in relative terms the hybrid's lead there grows.

**On 138M real passages (MS MARCO v2, E7f-E7g), the hybrid still wins clearly.** Our sharded BM25 matches Anserini's published scores, and the hybrid gains:
- **Top 100 (E7f):** +0.16 nDCG@10 on TREC DL21 and +0.17 on DL22. The gain shrinks with size: DL22's line reads +0.014 at 100B, under the +0.02 bar.
- **Top 200 (E7g):** +0.16 and +0.19. The lines read +0.115 and +0.070 at 100B, so by the rule fixed before that run the hybrid is supported at web scale from the top 200.

Over 1/16 of the index it beats exhaustive BM25 on DL19, DL20 and dev. Measured end to end in the engine, it costs **$32,395/month at 50 queries/s** (see the final engine below). An earlier estimate of $29,459 compared timings from different sessions.

Whether it replaces the base case depends on the reading of the target: it does under "not worse than exhaustive BM25", and does not under like-for-like. Routing at 138M is not yet tested.

## The final engine: words + a 1-bit page sketch (E7-E8)

**One encoder pass per page gives a 48-byte sketch:** the sign of each of bge-small's 384 dimensions.
- **Storage:** the engine keeps it in `sketch.bin`, next to the word index (`se sketch`).
- **Search:** `se search --sketch` re-ranks BM25's top 200 by the query vector's dot product with the sketch, fused with a quarter of the BM25 score. One table lookup per byte; the re-rank takes about 0.07 ms per query.

On all 8.8M MS MARCO passages, inside the Rust engine ([runs/final-engine](runs/final-engine), [scripts/final-engine.sh](scripts/final-engine.sh)):

| Pipeline | DL19 | DL20 | dev | Query time (ref. units, 5 interleaved runs) |
|---|---:|---:|---:|---:|
| BM25, whole index | 0.506 | 0.477 | 0.184 | |
| BM25, top 10, 5/16 of the index (the base case) | 0.495 | 0.474 | 0.177 | 0.494 |
| BM25 + sketch, whole index | **0.704** | **0.635** | **0.306** | 1.982 |
| **BM25 + sketch, 1/16 of the index** | **0.574** | **0.516** | **0.234** | **0.510** |

- **At 138M passages** (MS MARCO v2, E7g), the same re-rank of the top 200 beats BM25 by 0.16 (DL21) and 0.19 (DL22), and its lead holds to 100B by the rule fixed before the run.
- **A new encoding was also built and tested (E8): concept terms.** A balanced sparse autoencoder turns each page into weighted concepts, indexed next to the words in one pass. It adds +0.10 to the first stage, but loses on DL19 after the re-rank, so it is not part of the final format ([CONCEPTS.md](CONCEPTS.md)).

**Its bill at 50 queries/s is $31,492/month,** 5% over the budget. It is under $30k up to 46 queries/s. (First priced at $32,395; E9b then measured the page encoder at 317 web pages/s on the laptop GPU, not the 209 assumed, so it needs 10 GPUs, not 13.)
- **Query CPU:** 1.08x the base's. The base also starts from a safe score threshold, which exists only for the top 10.
- **GPUs:** four more, to encode every page.
- **Base for comparison:** BM25 alone cost $28,819 before Stage 5 ($37,629 after), at much lower quality.
- **A safe threshold for the top 200 (E9a)** gives exact results at 0.961x the time. That would make the bill $31,661, but the rule fixed beforehand required 0.95x, so the price stays $32,395.
- **Encoding only a page's first 256 tokens** would cost $31,191; its quality is unmeasured.
- **Next (E10, [E10.md](E10.md)):** a re-ranker that reads each candidate's first 96 tokens replaces per-page encoding, plus a new query-word exchange rule. It is pre-registered with stopping rules ([E10-ADDENDUM.md](E10-ADDENDUM.md)).

## Best so far: W, BM25 + a small re-ranker on page prefixes (E10, provisional)

An outside design review (E10, [E10.md](E10.md)) proposed a new word-exchange rule for the first stage, and a cross-encoder judge. Both were pre-registered with stopping rules.
- **The exchange stopped at its first gate:** only 39 of 100 proposed word swaps kept the query's meaning.
- **The judge alone, "W", is now the working architecture:**
  - BM25 returns its top 160;
  - MiniLM-L6 (22M parameters) reads the query with each page's first 96 tokens, stored next to the index;
  - no page is ever neural-encoded.

> **At 8.8 million passages, routed W exceeds exhaustive BM25 by 0.091-0.104 across three evaluation sets. Routing reduces relevance by 0.097-0.145 relative to exhaustive W, exceeding the project's 0.01 approximation tolerance. The projected infrastructure cost is $28,922/month at 50 queries/s, pending web-scale timing validation.**

| 8.8M passages | DL19 | DL20 | dev | $/month at 50 q/s (100B pages) |
|---|---:|---:|---:|---:|
| BM25 alone (routed base) | 0.495 | 0.474 | 0.177 | 28,819 (37,629 after Stage 5) |
| FINAL: BM25 + 1-bit sketch (routed) | 0.574 | 0.516 | 0.234 | 31,492 |
| **W (routed 1/16)** | **0.597** | **0.581** | **0.275** | **28,922** |
| W, whole index | 0.742 | 0.691 | 0.372 | |

**The two readings of the 0.01 target give different answers for W:**
- **Against exhaustive BM25 (one-sided):** non-inferior, by +0.09 to +0.10.
- **Against its own whole-index run:** not met; routing costs 0.097-0.145.

**At larger scale:** W beats FINAL at every corpus size measured, 0.3M to 138M passages, on all five query sets. At 138M (MS MARCO v2) it scores 0.659 / 0.502 on DL21 / DL22, against FINAL's 0.605 / 0.440 and BM25's 0.430 / 0.259.

**Routed at 138M** with a fresh router, W scores 0.599 / 0.439, against routed FINAL's 0.553 / 0.362. The bootstrap lower bounds of its lead are +0.019 / +0.052 ([E10-RESULTS.md](E10-RESULTS.md), Test 2).

**The review's follow-up idea, E11,** re-picks the last 32 of the 160 judged pages, using words that pages from other shards put near the query words. It was retired at its first gate: recall rose only +0.004 / +0.001, and a simpler variant without the cross-shard rule did better.

**Routed, across 3M-138M passages**, W leads routed FINAL at every size. But its lead over exhaustive BM25 shrinks by 0.070 per 10× on DL22: extended linearly, it would be −0.021 at 100B, below the −0.010 bar ([E10-RESULTS.md](E10-RESULTS.md)).

**On long web pages, 96 tokens are not enough.** On judged MS MARCO documents (Test 1), 96-token prefixes lose 0.042 nDCG@10 to longer ones on DL20; 192 tokens pass. By the frozen rule, the $30k claim for W is suspended. W192 costs $33,195/month at 50 q/s, because its stored prefixes make the index fleet storage-bound, so FINAL stays the default.

**Its formal verdict:** E10's own pre-registered gates (D3) did not pass W: own-ranker parity fails, and its lead over BM25 shrinks with size on three of eight series. The review ([E10-REVIEW.md](E10-REVIEW.md)) keeps that verdict, and makes W the working architecture with deployment adoption withheld until three tests pass:
1. 96-token prefixes are enough on judged long documents;
2. routed W holds at 138M;
3. its cost holds with production's share of the index in RAM.

## The bill at the design load (50 queries/s): the base engine

[cost_model.py](cost_model.py), Hetzner list prices of 21 Dec 2026. The tables in [PLAN.md](PLAN.md) and the interactive [docs/calculator.html](docs/calculator.html) are generated from it, and CI checks they are current.

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 74 | 22,637 |
| Page text + link text, 2 copies | SX135 | 2 | 1,062 |
| URL frontier, seen-set | SX135 | 1 | 531 |
| Crawlers | AX42 | 11 | 1,330 |
| Page encoder GPUs | GEX45 | 6 | 1,505 |
| Generative navigational index | GEX45 | 2 | 502 |
| Model retraining | rented GPUs | - | 600 |
| Index builders, link sorting, routers, staging | AX102 | 7 | 2,142 |
| Off-site copy, monitoring | B2, cloud | - | 1,050 |
| Contingency 20% | | | 6,272 |
| **Total** | | | **37,629** |

Query CPU = queries/s × (1 − cache hit rate) × time vs exhaustive × pages × time per page. With the measured values: 50 × 0.6 × 0.526 × 10^11 × 0.4888 ns = 771 core-seconds per second, and twice that in cores (1,543) for headroom. Before Stage 5 the time per page was 0.322 ns and the total $28,819.

**Measured inputs:**

| Input | Value | Source |
|---|---|---|
| Time per page | 0.4888 ns | Stage 5 (base at 29.7 B of RAM per page, 105M web pages, production layout), E3g read time |
| Query time vs exhaustive | 0.526 | E5d, E3f |
| Hyperthreading gain per core | 1.31x | E3d |
| Index | 367.2 bytes/page | Phase 2, E5d, + 0.2 for the router's range table (Stage 5) |
| Page text | 1,115 bytes/page | Phase 1 |
| Link text | 180 bytes/page | E6b |
| Bytes per fetch | 50,354 | E6a |
| Fetches per indexed page | 1.225 | E6a |
| Parse speed | 1,661 pages/s per core | E6a |
| Page encoder | 1,500 pages/s per server GPU | E4b, scaled by spec |

## What is not shown, and how it could be

- **More load under $30k.** 100 queries/s on average needs time per page of 0.173 ns, about half of what is measured.
  - The rest likely lies in the production server itself: the AX102's Zen 4 cores at up to 5.7 GHz with a 128 MB cache, and datacenter NVMe. The free runners and the student subscription's VMs are older and slower.
  - A few hours on one AX102, or any Zen 4 server with local NVMe, would settle it.
- **The result cache's hit rate** is cited (Mele et al., arXiv 2001.03010: 47% on AOL and 55% on MSN logs at 1M entries), not measured. No public web query log is available without an account.
- **Not built:** a live crawler, the fresh tier, and the AI navigational model (Phase 7). Their cost lines are priced, not measured.

## What did not work (all recorded)

| Experiment | Result |
|---|---|
| Learned term weights (E4d-E4e) | +0.10 nDCG@10 on DL19 at 0.43x the bytes, but 1.30x BM25's time at 14M-page shards: not adopted |
| Keeping 95% of the exhaustive top 10 (E5b) | needed 35-53% of the corpus per query; replaced by the judged-quality target |
| Static pruning at 95% (E5d) | misses the quality target on DL19 alone and saves no time; the index is unpruned |
| Block skipping in MaxScore (E3i) | 1.16-1.21x slower; reverted |
| Lazy impact decoding (E3j) | no change; reverted |
| Disk-read cost from page-fault counts (E3g, E3h) | not portable between machines |
| LSI, eigenvectors of the word-page matrix (E7a) | 0.003 nDCG@10 on DL19: 128 topics too coarse for 8.8M passages |
| Static embeddings (E7a) | 0.447 on DL19, below BM25's 0.506 |
| Fusing BM25 and dense rankings, RRF (E7a) | 0.05-0.09 below letting the vectors decide |
| Codes under 384 bytes for full-depth re-ranking (E7a) | int4, PCA-256 and 1 bit lose 0.015-0.039 |

## Reproducing

- **Requirements:** a Linux machine with Rust and Python, or WSL. `scripts/` holds one script per experiment, and `.github/workflows/` the runs on free GitHub runners (`gh workflow run <name>`).
- **Data:** FineWeb (Hugging Face), MS MARCO and TREC DL through `ir_datasets`, Common Crawl.
- **Results and the plan:** results are in `runs/`. The phase plan and the model's assumptions are in [PLAN.md](PLAN.md) and [DECISIONS.md](DECISIONS.md).
