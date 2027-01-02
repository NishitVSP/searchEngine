# searchEngine

**A Rust web search engine, measured on 104.9 million pages.**

**Reviewers, start here: [docs/REVIEWER-100B.md](docs/REVIEWER-100B.md)**: the one-command check, what was measured, and what the model implies under each named storage input. The original goal, 50 q/s on 46+8 at $26,998.11 per 30 days (projected), passes the legacy checks (CPU queue replay, static disk at 6 GB/s, burst test) but **fails a stricter 28H test** that queues each host's disk reads at 6 GB/s (p99 1.03–1.74 s). So do 65 q/s on 50+12 ($29,670.75) and 75–80 q/s on the one-VM 32 KiB-readahead input. 100 q/s is excluded below $30,000 by a conservation bound (≥ 58 hosts and 9 judges, $31,704). The technical write-up is [docs/MANUSCRIPT-28H.md](docs/MANUSCRIPT-28H.md). **28K follow-up (simulated):** pacing the first-wave fan-out with one ordered issuer makes 50 q/s on 46+8 ($26,998.11) pass the full 4,100-cell disk-queue band on the original input (worst p99 .868 s) and on the 32 KiB input, and 70 q/s on 52+9 ($29,501.67) pass on the 32 KiB input; unchanged dispatch fails both 50 q/s rows ([DECISION-REPORT-28J.md](DECISION-REPORT-28J.md), [docs/MANUSCRIPT-28J.md](docs/MANUSCRIPT-28J.md)). **28L check of the live pacer ($0):** the real issuer's grant-to-ACK loop (measured .7–.8 ms per grant on a laptop fixture), charged in the same replay, keeps 50 q/s on 46+8 passing its full band on the 32 KiB input (worst p99 .454 s) but breaks the original-input 50 q/s row and the 70 q/s row at the screen ([DECISION-REPORT-28L.md](DECISION-REPORT-28L.md), [corrections](docs/CORRECTIONS-28L.md)). **Round 29 ($0, simulated with measured laptop timing):** a bounded grant clock that keeps the real ACK but absorbs up to S/3 of delay, driven by a real 953-assignment owner fan-out, confirms full bands at 50 q/s on 46+7 ($26,697.03) and 46+8 (both inputs), 70 q/s on 52+9 and 75 q/s on 52+10 with the E34 Spread schedule ($29,802.75); the strict clock fails the same A1 and 70 q/s inputs; an all-window replica table is valid in all 149 states but no faster than its shuffled control; 100 q/s stays excluded by conservation ([DECISION-REPORT-29.md](DECISION-REPORT-29.md), [note](docs/MANUSCRIPT-29.md), `python3 scripts/demo_29.py`).

I built the index, query processor and retrieval experiments. I measured one 104.9M-page web shard, and evaluated relevance separately on up to 138.4M benchmark passages (judged subsets, not every passage). At 100 billion pages, the cost model's quote is **$26,697/month at 50 average queries/s, about $206 per million requests** (two replicas, 40% cache hits, projected production hardware). The fleet replay bills 46+8 at $26,998.11. Whether a real host's disk sustains that load under bursts is the open question; the 100B fleet has not been deployed.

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
| Shard CPU and reads | the full priced request (router inputs, domain, certified shallow pass, hybrid proof and retry, reply) on 4-vCPU runners, two machines: 11.5 ms per shard search, 8.2 ms with the router's stored bounds reused (25B, exact on every request); the same path through the live handler `se e38-serve` gives identical replies at 1.01-1.04× the CPU (26A) | AX102 hosts |
| Judge | per-request service on a laptop RTX 3050 | GEX45 GPUs |
| Bill at 50 q/s | | $26,697/month (46 index hosts + 7 judge GPUs), healthy; $26,998 with an eighth judge GPU, which a lost host needs (26A, [DECISION-REPORT-26A.md](DECISION-REPORT-26A.md)); $29,935 with 30% cache; combined stress needs the Q+1 route, $28,768 (50 + 9) |
| Latency | live 14-shard path with the real judge (8.8M passages, one laptop): p99 0.29-0.51 s at 5 requests/s with the priced fp16 judge; local loopback API p95 0.78 ms (256 pages) | simulated through-judge p99 at 46 hosts from measured per-request traces: ≤ 0.51 s across the 59-61 misses/s band if an AX102 core matches the runner's CPU (g = 1); 46 hosts keep 1 s up to g = 1.24 (see the scope note) |

**Scope note: burst latency.** 25B ([DECISION-REPORT-25B.md](DECISION-REPORT-25B.md)) measured what one shard search actually costs on the production-size shard and removed redundant bound computation: 9.2 core-seconds per cache miss instead of 12.4, with identical results. Replaying those per-request costs through the two-wave queue model (40 repairs per miss, the guarded judge) gives 46+7 a through-judge p99 of at most 0.51 s at 59-61 misses/s, but only if an AX102 core does the runner's work within 1.24× its CPU time; the historical view A corresponds to 1.30×, where 48 hosts are needed ($27,431). One lost index host still fails the judge-stage limit at 46. Larger fleets and failed hosts (25C, [DECISION-REPORT-25C.md](DECISION-REPORT-25C.md)) keep the simple schedule: alternating replica banks with redirection beat flow-balanced and packed schedules in the replay. End-to-end latency at 100B is unmeasured.

The index and judge counts above exclude the ancillary roles (coordinators, builders, backups) that the bill also prices ([COSTS.md](COSTS.md), [cost_model.py](cost_model.py), [docs/calculator.html](docs/calculator.html)).

**Quality gap.** Exhaustive search over all ranges (H) still leads the routed default by .022 dev MRR@10 and .031 DL19/DL20 nDCG@10. Judging 320 instead of 160 rows adds .011 dev for +$2,842/month. 26A's range champions (E40) close 39% of the dev gap at the same judge depth (dev +.0085, DL19 +.017, DL20 +.012, held-out). They are exact on the production shard, but are not adopted: they add 6.5% reads at Q+3 and 6.9% CPU at Q, over the 5% limit. 27B's interval router (E48) recovers 47% of the whole-domain pages the route misses at the same budget (training cross-validation; training MRR@10 +.012 over the route, +.006 over the champions); its production cost is not yet measured and it is not adopted (DECISION-REPORT-27B.md).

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
