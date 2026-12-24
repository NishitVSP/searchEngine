# searchEngine

A web search engine designed to serve **100 billion pages for under $30,000/month**, with the scaling laws that show it.

**Start with [REPORT.md](REPORT.md)**: the claim, the scaling laws, the bill, and what is and is not shown. [docs/calculator.html](docs/calculator.html) is an interactive version of the bill: download it and open it in a browser.

Status: **Phase 3 (GitHub part) done: 105M pages on 20 free runners.** Numbers in [RESULTS.md](RESULTS.md):
- **Phase 1:** our own engine in Rust matches Anserini and PISA quality on TREC DL, and serves a web UI.
- **Phase 2 index work:** graph bisection, static pruning and a hybrid Elias-Fano/SIMD codec. Anytime ranking caps the work per query.
- **Per-shard laws:** measured from 10K to 14M pages. Latency grows as n^0.69, so time per page falls to 0.29 ns at 14M pages.
- **Phase 3:** 105M pages as 20 shards on free GitHub runners, in 43 minutes. The laws hold on server CPUs, and waiting for the slowest shard raises p99 only 1.19x. Navigational search broke at this scale (hit@1 0.13).
- **Navigation fixed at scale:** a separately scored homepage field with site popularity puts the homepage first for 97% of site-name queries over 105M pages. On real Bing queries, link text is what works (MRR@10 2.4x, ordinary queries unharmed). See [NAVIGATION.md](NAVIGATION.md).

**Update, 24 Dec 2026 (24F follow-up: accounting audit)** ([DECISION-REPORT-24F.md](DECISION-REPORT-24F.md), [AUDIT-24F.md](AUDIT-24F.md)):
- **24F's gates did not run:** its original directive was never received. The corrected 24E choices stand: $26,697 (46+7) at 50 q/s with Q+3/160.
- **Queue, one definition at every depth:** the fixed 46+7 judge limit is 52.3-52.7 q/s (was 53.4). Q+3 still carries 50.0 q/s, CPU-bound.
- **Direct all-seed tests at every decision rate:** the feasibility edge is a band about 1.5 misses/s wide. 100 q/s needs 11-12 GPUs at depth 160 and 23 at depth 320.
- **Repairs:** charged at certified K.
- **Coordinator:** measured on 1,000 requests at 128-320 rows. It scales at 0.94-0.97 of d/160 and never binds.
- **Preserved:** the 105M-page Stage 5 and E13h stores, for 90 days.

**Update, 24 Dec 2026 (directive 24E)** ([DECISION-REPORT-24E.md](DECISION-REPORT-24E.md)):
- **Bill and default:** $26,697/month for 100B pages at 50 q/s on 46 AX102 + 7 GEX45, with the promoted Q+3 routing (E21-Q + 3 ranges).
- **Quality (complete cohorts):** v1 full dev +0.0116 MRR@10 [+0.0085, +0.0149], DL19 +0.016, DL20 +0.018, DL21 +0.026, DL22 +0.003.
- **Depth 320:** a further +0.011 dev / +0.025 DL22 for $29,539 (48+14).
- **Capacity:** the fixed 46+7 fleet carries 50.0 average q/s with Q+3 and 53.4 with the rollback Q.
- **Measured costs:** K = 320 costs the shard nothing; parent-request judge queues were measured.
- **Remaining gap:** the whole-shard ranker still leads Q+3 by 0.022-0.047.

**Update, 24 Dec 2026 (directive 24D)** ([DECISION-REPORT-24D.md](DECISION-REPORT-24D.md)):
- **Bill:** the measured pipeline never calls the 6 page-encoder or 2 navigation GPUs, nor the GPU training line, that the legacy bill carried. With them removed (a code fact, checked by tests), E21-Q m4+C2 costs **$26,697 a month (46 AX102 + 7 GEX45) at 50 q/s**. The legacy bill is $29,826.
- **Capacity:** the fixed 46+7 fleet's judge limit is about 53.4 average q/s (40% cache); fleets *resized* below $30k reach up to 76.3 average q/s (view A; 109.4 in view B; 57.4 under combined stress). Routing work and repairs are charged explicitly.
- **Correction (24 Dec, 24E):** the later "Q+3 + depth 320 within about 0.01 of the whole shard" comparison was against H at depth 160; at equal depth 320 the whole shard still leads on DL22 by at least 0.031. The v1 routing gains are dev1k on 14 shards. Details: DECISION-REPORT-24D.md (correction).
- **Not yet adopted:** a 44-host layout with independent evidence copies ($25,963) waits on its store-path test.
- **Quality:** unchanged this round. The DL22 decline with corpus size is candidate-side, and largely an artefact of the judged-enriched ladder.

**Where the claim stood (23 Dec 2026, directive 23c)** ([DECISION-REPORT-23C.md](DECISION-REPORT-23C.md)): **under budget at 50 q/s with every constraint enforced, in both cost views. Not robust, and not at own-ranker parity.**

**The design:** E13g + E17 (certified shallow retrieval) + E21-Q (routing under the measured production envelope) + E20 (a separate coordinator process).

**The bill:** **$29,826 a month for 100B pages: 46 AX102 + 7 GEX45** at 50 q/s. Highest nominal load under $30k: 53.4 q/s.

**Quality** (8.8M): dev MRR@10 0.3272, DL19 0.7094, DL20 0.6251. At 138M on v2: DL21 0.6059, DL22 0.4647.

**Measured on the production shard** (104.9M pages under the RAM cap):
- the CPU and disk of every routing policy;
- E17's ratios;
- the RAM floor;
- the coordinator's real preparation;
- the two-stage judge queue.

**Not met:**
- a 30% cache needs $31,595, because of disk;
- no transfer of E16's speedup needs $30,127;
- the gap to the same judge over the whole index is 0.03-0.07.

**Rejected at production size:** E19's broader routing, whose quality transfers but which needs about 102 servers ($50k) for its disk reads.

**Where the claim stands (23 Dec 2026)** ([DECISION-REPORT.md](DECISION-REPORT.md), [SCALING.md](SCALING.md), [CAPACITY.md](CAPACITY.md)): **$127 over budget with every constraint enforced, and under it in one secondary reading.**

**The best design:** E13g plus three measured improvements:
- **E15** adaptive routing budgets: +0.024 MRR@10 on all 6,980 dev queries at 1.01× CPU.
- **E16** compiled judge serving: 1.27× on held-out web requests.
- **E17** certified shallow distributed retrieval: exact on 10,000 / 10,000 real-partition query-cases, at **0.52× the first-stage CPU**.

**The bill at 50 q/s,** with whole-shard placement, the RAM floor, both cost views, and the frozen judge queue rule (2× bursty peak, one GPU down, p99 < 250 ms):
- 46 AX102 + 8 GPUs = **$30,127**.
- Under the rule's secondary reading (selection done by the coordinator): $29,826.
- Highest average q/s under $30k: **47.9** (53.4 under the secondary reading).
- With GPUs by the cost model's billing rule alone: $29,525.

**Corrected this round:**
- A reported 218 B/page evidence store was a 192-token truncation artifact. The real 240-token store over all 104.9M pages is 258.34 B/page.
- Aggregate storage arithmetic hid a whole-shard placement limit. 46 servers fit with the index measured at 105M (79 GB headroom), not with the cost model's estimate.

**Not met:**
- own-ranker parity: the gap to the same judge over the whole index is 0.08-0.10;
- robustness to 90% usable RAM in the frozen view.

The rest of this section is the 22 Dec state, kept for the record.

**Where the claim stands (22 Dec 2026, late)** ([REPORT.md](REPORT.md), [COSTS.md](COSTS.md)): **a nominal, model-projected pass at $29,525/month, not yet a robust one.** The quality bar is search within 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev.

**The design, E13g:**
- BM25's top 160 from 1/16 of the index.
- Re-ranked by a 22M-parameter cross-encoder (MiniLM).
- For a long page the cross-encoder reads its first 64 tokens plus the 127-token span, within the first 240 stored tokens, that best matches the query.
- Those 240 tokens are stored losslessly in 257.94 B/page with a 255-context code.
- At 50 queries/s: 46 AX102 index servers + 6 judge GPUs.

**Measured:**
- Quality passes on DL19/DL20 documents as a point estimate, narrowly: DL20 is +0.0019 over the gate. Its 95% interval against W480 on DL20 is −0.027 to +0.009, so non-inferiority is not shown statistically.
- On passages it equals W192, which passed every passage gate.
- Store size and exact decoding on a never-used 100,000-page sample.
- Rust decoding and query-time selection: identical to the reference on 14,080 / 14,080 pairs, about 5 ms of CPU per query.
- First-stage time with fresh queries at production RAM: 10.5 ms per 105M pages.
- The prediction record: 89 of 115 held ([LEDGER.md](LEDGER.md)).

**Projected, not measured:**
- Server GPU speed: 2,143 pairs/s, scaled from the laptop's 1,601.
- The 40% result cache, cited from query-log studies.
- SMT gain on the AX102.
- NVMe bandwidth under this load.
- Every speed on Hetzner hardware itself.

**Unresolved:**
- It is not robust. A 30% cache or SMT 1.15 breaks the frozen CPU reading ($31.7-32.0k).
- The bursty peak with one judge GPU down needs 9 GPUs ($30,428).
- At 100 queries/s it costs $34,400.

**The engines it replaces:**
- Routed BM25: $37,629 frozen, $34,693 on current measurements.
- FINAL (BM25 + 1-bit vectors): $32,226-32,960.
- Both are over budget, and disk bandwidth nearly binds them at peak.

**Page vectors (E7, [REPRESENTATIONS.md](REPRESENTATIONS.md)):** a small embedding model beats BM25 by 0.16-0.22 nDCG@10 on all 8.8M MS MARCO passages, and re-ranking BM25's candidates with stored page vectors matches it without a vector index.
- 1-bit vectors (48 bytes a page) re-ranking BM25's top 100 over 1/16 of the index beat *exhaustive* BM25 on every set, for $27,256/month at 50 queries/s, less than the base case.
- Read like for like (routed vs the same ranker over the whole index), the hybrid costs $48.5k.
- On 138M real passages (MS MARCO v2, E7f-E7g) it still beats BM25 by 0.16-0.19 nDCG@10, and re-ranking the top 200 keeps its lead above the pre-set bar out to 100B. Built into the engine (`se search --sketch`), it costs **$31,492/month at 50 queries/s** for 1/16 of the index: 5% over budget, and under $30k to 46 queries/s.

Learned term weights score better (+0.10 nDCG@10 on TREC DL19 documents) at 0.43x the index bytes, but their query time grows faster with shard size (E4e), so they are not in the base case. The crawl inputs are now measured from Common Crawl ([CRAWL.md](CRAWL.md)): 50 KB per fetch, 80 outlinks and 180 bytes of link text per page, and parsing far from a bottleneck. Phase 4 ([LEARNED.md](LEARNED.md)):
- Published learned sparse models (E4a) run in our engine.
- Encoder throughput (E4b) is measured: web-page-length pages need 6 encoder GPUs, not 4.
- An inference-free encoder (E4c) reads only a page's first 512 tokens. On real web pages with human judgments (E4d), it beats BM25 over the whole page by +0.10 nDCG@10 on TREC DL19.
  - Pruned to 40%, it takes 0.43x BM25's index bytes and at most 0.58x its query time on FineWeb, URL field included.

The 40M-page laptop shard confirms the per-shard law to 40M pages in the production layout (0.16 ns/page). Development costs $0: laptop, free GitHub runners, free Colab GPUs. See [PLAN.md](PLAN.md).

## Documents

| File | What it is |
|---|---|
| [PLAN.md](PLAN.md) | The plan: claim, cost model, architecture, AI layer, scaling laws, phases |
| [RESULTS.md](RESULTS.md) | Measured numbers, phase by phase |
| [DECISIONS.md](DECISIONS.md) | Final design choices with the evidence behind each |
| [LITERATURE.md](LITERATURE.md) | 189 peer-reviewed papers the design rests on ([literature.csv](literature.csv)) |
| [cost_model.py](cost_model.py) | Monthly cost at 100B pages from live prices and measured inputs |
| [REPRESENTATIONS.md](REPRESENTATIONS.md) | Embeddings, eigenvectors (LSI), static embeddings and hybrids tested on MS MARCO (E7) |
| [RESEARCH.md](RESEARCH.md) | Earlier storage review (partly preprints) |
| [OVERNIGHT-REPORT.md](OVERNIGHT-REPORT.md) | The 22 Dec overnight report: architecture, quality, economics, systems, ledger, next steps |
| [COSTS.md](COSTS.md) | Every design priced in the frozen view and on current evidence, with the binding resource |
| [LEDGER.md](LEDGER.md) | Every pre-registered prediction since E10, with outcome and commits |
| [E13.md](E13.md), [E13-RESULTS.md](E13-RESULTS.md), [E14.md](E14.md) | Evidence selection for the judge, context coding of stored tokens, robustness |
| [E10-RESULTS.md](E10-RESULTS.md), [E12.md](E12.md) | W's stages, Stage 5 and V5-V7 timing, lossless prefix storage |

## Layout

```
crates/se         the engine (Rust): external-memory indexer, BM25F with quantized impacts,
                  SIMD-BP128 posting blocks, block-max MaxScore, text store, web UI, `se` CLI
crates/se-bench   Phase 0 baseline harness on Tantivy
python/           data preparation, scoring (ir-measures), PISA inputs, reports
scripts/          setup, one-command phase benchmarks, PISA baseline, demo
runs/             benchmark summaries
```

The `se` command:

| Command | What it does |
|---|---|
| `se index --corpus pages.jsonl.zst --out IDX` | Build a segment from JSONL `{"id", "text", "url"}` |
| `se search --index IDX --queries q.tsv --run out.trec` | Latency, throughput and a TREC run |
| `se verify --index IDX --queries q.tsv` | Check pruned top-k equals exhaustive top-k |
| `se store-build --corpus ... --out STORE --codec zstd-dict --level 9` | Compressed page text for snippets |
| `se store-bench --corpus ...` | Text codec bake-off |
| `se serve --index IDX --store STORE` | Web UI at http://localhost:8080 and `/api/search?q=` |
| `se rewrite --index IDX --out NEW --order bp --prune 0.95 --codec hybrid` | Reorder (graph bisection, URL), prune, re-quantize, re-encode |
| `se search ... --ranges 64 --budget 16` | Anytime ranking with a per-query work budget |
| `se route-features --index IDX --queries q.tsv --out f.jsonl` | Per-range bounds and score mass, for routers |
| `se search ... --times q.times` | Also write each query's latency, to compose shard fan-out |
| `se index ... --field home:0.25:0:exact --field homet:0.25:0:sep` | Separately scored fields: a site's name on its homepage ([NAVIGATION.md](NAVIGATION.md)) |
| `se search ... --concat --sep-weight home=2` | Also match a query's words joined (`homedepot`); size of the homepage boost |
| `se prefix-build --context-model M --tokens T.setk --out S.sepx` | Lossless stored-token store (static Huffman, or the 255-context code) |
| `se prefix-check` / `se prefix-bench` | Verify every page decodes exactly; time random 160-page gathers |
| `se e13-select --store S --vocab V --qterms Q --requests R --out O` | Query-time lead + evidence selection for the judge, timed |

## Quick start (Windows + WSL Ubuntu)

Builds, data and indexes live on the Linux filesystem inside WSL; the repo can live on Windows.

```bash
# once, as root: compilers and tools
sudo apt-get install -y build-essential pkg-config libssl-dev cmake clang lld python3-venv python3-pip python3-dev curl unzip zstd pigz jq
# once, as your user: Rust + Python environment
bash scripts/setup-wsl.sh
# Phase 0 benchmark: downloads ~4 GB, indexes 1M FineWeb pages and 8.8M MS MARCO passages
bash scripts/phase0.sh
# PISA baseline (optional, ~15 min to build): clones and builds PISA under ~/pisa
bash scripts/pisa-build.sh
# Phase 1 benchmark: our engine on MS MARCO and FineWeb, PISA comparison, text store bake-off
bash scripts/phase1.sh
# Phase 2 (several hours): bisection, pruning, codecs, work budget, shard-size ladder to 14M pages
bash scripts/phase2.sh
# Phase 3 (on GitHub, not the laptop): 100M pages as 20 shards on free runners, ~3-4 hours
#   gh workflow run phase3 -f shards=2 -f limit=50000    # smoke test first, ~15 minutes
#   gh workflow run phase3                                # full run; results in the phase3-results artifact
# Navigational search (NAVIGATION.md): MS MARCO documents + ORCAS clicks, one runner per configuration
#   gh workflow run navexp                                                  # E1
#   gh workflow run navexp -f configs='["nav","anchornav","anchornav10"]'   # E1b
#   gh workflow run phase3 -f shards=4 -f site_fields=2 -f fields=... -f dev_variants=...  # E2c (NAVIGATION.md, 9)
# Demo: index the first 10M FineWeb pages (~20 GB download), then search at http://localhost:8080
# (PAGES=6000000 for a smaller run; needs ~5 GB RAM)
bash scripts/demo.sh
```
