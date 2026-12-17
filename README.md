# searchEngine

A web search engine designed to serve **100 billion pages for under $30,000/month**, with the scaling laws that show it.

Status: **Phase 0 done**: environment, data and a one-command benchmark (`bash scripts/phase0.sh`). Numbers in [RESULTS.md](RESULTS.md). Next: Phase 1, our own lexical engine. See [PLAN.md](PLAN.md).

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
crates/se-bench   benchmark harness (Rust): build an index, bytes/page by component, latency, throughput, TREC runs
python/           data preparation and evaluation
scripts/          setup and one-command benchmark runs
runs/             benchmark summaries
```

## Quick start (Windows + WSL Ubuntu)

Builds, data and indexes live on the Linux filesystem inside WSL; the repo can live on Windows.

```bash
# once, as root: compilers and tools
sudo apt-get install -y build-essential pkg-config libssl-dev cmake clang lld python3-venv python3-pip python3-dev curl unzip zstd pigz jq
# once, as your user: Rust + Python environment
bash scripts/setup-wsl.sh
# Phase 0 benchmark: downloads ~4 GB, indexes 1M FineWeb pages and 8.8M MS MARCO passages
bash scripts/phase0.sh
```
