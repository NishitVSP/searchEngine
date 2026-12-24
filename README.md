# searchEngine

**A Rust web search engine, measured on 104.9 million pages.**

I built the index, query processor and retrieval experiments. I measured one 104.9M-page web shard, and evaluated relevance separately on up to 138.4M benchmark passages (judged subsets, not every passage). At 100 billion pages, my model projects **$26,697/month at 50 average queries/s, about $206 per million requests**. It assumes two replicas, 40% cache hits and projected production hardware. The 100B fleet has not been deployed.

Run the local check below. It searches a small generated corpus, traces each result to its source offsets, applies an update and rolls it back, and reproduces the cost calculation from saved measurements:

```bash
python3 scripts/verify.py                # claims + local index/search/serve/update (Python 3 and Rust; no account, corpus or GPU)
python3 scripts/verify.py --claims-only  # the evidence manifest and the cost replay only
```

CI runs it on every push. One real response from the generated fixture, not web data:

```json
{"query": "velmora observatory founding year", "generation": "g1",
 "hit": {"rank": 1, "id": 7, "url": "https://fixture.test/observatory/7",
  "evidence": " narrow old northern narrow quiet narrow. Visitors note the observatory path near marker 49. The founding year of Velmora observatory is 1874.",
  "evidence_start": 264, "evidence_end": 406, "offset_unit": "utf8_bytes"}}
```

After an update to that page (crawler parse, then build, then swap), the same query answers 1921 within about 0.1 s on the fixture. That is a small full-snapshot replacement, not a continuous 100B updater.

| | Observed (measured) | Projected (modelled) |
|---|---|---|
| Index | one 104,938,071-page FineWeb shard, built on free runners | 953 such shards for 100B pages |
| Relevance (MiniLM judge over routed BM25, Q+3/160) | v1 dev MRR@10 .352, DL19 .713, DL20 .666 (14 shards, 8.8M passages); DL21 .632, DL22 .467 (138.4M passages) | not extrapolated to the open web |
| Shard CPU and reads | per-query K sweeps on 4-vCPU runners | AX102 hosts |
| Judge | per-request service on a laptop RTX 3050 | GEX45 GPUs |
| Bill at 50 q/s | | $26,697/month (46 index hosts + 7 judge GPUs); $29,935 with 30% cache; combined stress needs the Q+1 route, $28,768 (50 + 9) |
| Latency | live 14-shard path with the real judge (8.8M passages, one laptop): p99 0.29-0.51 s at 5 requests/s with the priced fp16 judge; local loopback API p95 0.78 ms (256 pages) | simulated end-to-end p99 at 46 hosts: 0.23-0.26 s in one CPU view, 6-16 s in the other (see the scope note) |

**Scope note: burst latency.** The bill sizes index CPU at the 2× design peak. Under the cost model's view A that leaves no queueing headroom: the fleet runs at 99.9% of its CPU at the peak. A per-host queue simulation (E29, [DECISION-REPORT-25A.md](DECISION-REPORT-25A.md)) then gives multi-second p99s at 46 hosts; a 1 s end-to-end p99 needs 54 hosts (+$2,937/month). Under view B, 46 hosts reach 0.23-0.26 s. End-to-end latency at 100B is unmeasured.

The index and judge counts above exclude the ancillary roles (coordinators, builders, backups) that the bill also prices ([COSTS.md](COSTS.md), [cost_model.py](cost_model.py), [docs/calculator.html](docs/calculator.html)).

**Quality gap.** Exhaustive search over all ranges (H) still leads the routed default by .022 dev MRR@10 and .031 DL19/DL20 nDCG@10. Judging 320 instead of 160 rows adds .011 dev for +$2,842/month.

**What failed, and changed the design:**
- The DL22 "near parity" at depth 320 was retracted: at equal depth, H leads by .047 (DECISION-REPORT-24E §1).
- A new two-span evidence selector lost to plain BM25 windows and was retired (E30).
- A new learned selector for which 128 rows the judge reads (24F "Credit") lost to a preselected LambdaRank control on held-out dev, and its Python feature step broke the latency budget (E27).
- A deeper-candidate reserve with an exact stopping bound won on training but tied plain BM25 on the locked 400 (E28).
- The registered live-loop forecast assumed a judge that keeps up at 5 requests/s; the fp32 reference judge does not (L2 missed). The priced fp16 judge does, at −.0004 MRR@10.
- Every prediction, held or missed, is in [LEDGER.md](LEDGER.md).

These are separate claims: navigation ([NAVIGATION.md](NAVIGATION.md)), relevance ([RESULTS.md](RESULTS.md), the DECISION-REPORTs), serving latency (above), and fresh indexing (the fixture update only). The project's history is in [docs/HISTORY.md](docs/HISTORY.md), and the full report in [REPORT.md](REPORT.md).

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
