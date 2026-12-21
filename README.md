# searchEngine

A web search engine designed to serve **100 billion pages for under $30,000/month**, with the scaling laws that show it.

**Start with [REPORT.md](REPORT.md)**: the claim, the scaling laws, the bill, and what is and is not shown. [docs/calculator.html](docs/calculator.html) is an interactive version of the bill: download it and open it in a browser.

Status: **Phase 3 (GitHub part) done: 105M pages on 20 free runners.** Numbers in [RESULTS.md](RESULTS.md):
- **Phase 1:** our own engine in Rust matches Anserini and PISA quality on TREC DL, and serves a web UI.
- **Phase 2 index work:** graph bisection, static pruning and a hybrid Elias-Fano/SIMD codec. Anytime ranking caps the work per query.
- **Per-shard laws:** measured from 10K to 14M pages. Latency grows as n^0.69, so time per page falls to 0.29 ns at 14M pages.
- **Phase 3:** 105M pages as 20 shards on free GitHub runners, in 43 minutes. The laws hold on server CPUs, and waiting for the slowest shard raises p99 only 1.19x. Navigational search broke at this scale (hit@1 0.13).
- **Navigation fixed at scale:** a separately scored homepage field with site popularity puts the homepage first for 97% of site-name queries over 105M pages. On real Bing queries, link text is what works (MRR@10 2.4x, ordinary queries unharmed). See [NAVIGATION.md](NAVIGATION.md).

**Where the claim stands (21 Dec 2026)** ([ROUTING.md](ROUTING.md)), with search quality held within 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev:
- **Indexing, storing and crawling 100B pages fit easily:** under $10k/month of the bill.
- **At 100 queries/s the modeled bill is $46,439/month; it is under $30k up to 54 queries/s.**
  - A query scores 5/16 of an unpruned index through a learned router, at 0.55x exhaustive time (E5d). A safe starting threshold takes 4% more off, with identical results (E3f).
  - Time per page is 0.322 ns: measured in a 105M-page shard, plus the disk reads it needs with 12% of it in RAM, as in production (E3c, E3e). Each read costs 0.27 ms on a local SSD (E3g).
  - A server core does 1.31x more with hyperthreading (E3d).
  - A result cache answers 40% of queries: a published rate, not measured here.
- **Under $30k at 100 queries/s needs time per page of 0.173 ns, 54% of the measured value.** What remains unmeasured is the production server itself: datacenter NVMe without a virtual disk, and Zen 4 cores likely faster than the free runners'. No free machine can show either.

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
| [RESEARCH.md](RESEARCH.md) | Earlier storage review (partly preprints) |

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
