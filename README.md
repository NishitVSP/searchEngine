# searchEngine

A web search engine designed to serve **100 billion pages for under $30,000/month**, with the scaling laws that show it.

Status: **Phase 1 done.** Numbers in [RESULTS.md](RESULTS.md):
- Our own engine in Rust matches Anserini and PISA quality on TREC DL.
- It searches 1M web pages at 0.60 ns per page, 5.7x faster than the Tantivy baseline.
- It serves a web UI.

With these measurements the modeled bill for 100B pages is **$23,884/month**. Next: Phase 2, a smaller index, a bounded work budget per query, and the per-shard scaling laws. See [PLAN.md](PLAN.md).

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
# Demo: index the first 10M FineWeb pages (~20 GB download), then search at http://localhost:8080
# (PAGES=6000000 for a smaller run; needs ~5 GB RAM)
bash scripts/demo.sh
```
