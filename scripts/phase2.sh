#!/usr/bin/env bash
# Phase 2 in one command (several hours on a laptop):
#   1. MS MARCO: graph bisection, static pruning, impact bits, hybrid codec, work-budget curve
#   2. FineWeb ladder: 10K .. 6M pages with bisection + pruning, then 10M and 14M as built
#   3. Fit the per-shard laws S1-S4
#   bash scripts/phase2.sh          (needs Phase 1's MS MARCO index and the FineWeb corpus)
set -euo pipefail
cd "$(dirname "$0")/.."
. "$HOME/venvs/se/bin/activate"
export DATA="${DATA:-$HOME/se-data}"
python -I python/prepare.py --data "$DATA" --pages 14000000 --skip-msmarco
bash scripts/phase2-msmarco.sh runs/phase2-msmarco
STAGE=combos bash scripts/phase2-msmarco.sh runs/phase2-msmarco
python -I python/phase2_msmarco_report.py runs/phase2-msmarco
SIZES="10000 30000 100000 300000 1000000 3000000 6000000 10000000 14000000" bash scripts/phase2-ladder.sh runs/phase2-ladder
python -I python/fit_laws.py runs/phase2-ladder
