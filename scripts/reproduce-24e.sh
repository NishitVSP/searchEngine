#!/usr/bin/env bash
# Reproduce directive 24E (E26.md, DECISION-REPORT-24E.md). Laptop steps need WSL with ~/se-data/msmarco, the frozen
# router and the E23b v1 14-shard layout (scripts/e23b-v1-pilot.sh builds it); runner steps use public workflows.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== hashes"
sha256sum runs/phase10-e10/router/router.lgb runs/phase21-e21/policies-e21.json docs/e26.json E26.md
echo "judge: cross-encoder/ms-marco-MiniLM-L6-v2 @ fbf9045f293a58fa68636213c5e0cb8a2de5d45e (fp32)"
echo "== cost tests (seconds)"
python -B -m unittest python/test_costs.py
python -B python/test_cost.py
cat <<'TXT'
== runner workflows (public run URLs in E26.md / DECISION-REPORT-24E.md)
gh workflow run e26-depth -f configs="..."      # E26a K sweep (runs 51498542967 smoke, 51501799946 first pass, 51507538286 second)
gh workflow run e26-trace -f depth_run=RUN -f config=CONFIG   # E13g inputs for the 320-row finalist trace (51507384497)
gh workflow run e26v2                            # E26b v2 matrix (51500186535)
gh workflow run e26ladder                        # scale check (51512329478)
== laptop
bash scripts/e26-depthsel.sh                     # depth lock on train2k validation (224)
bash scripts/e26-v1.sh                           # v1 matrix, full dev + DL19 + DL20, plus single-index control
wsl python -B python/e23_repair.py exhaustive K 10000   # K = 160, 224, 256, 320
bash scripts/e26-service.sh                      # judge service per chunk, projection, validation, parent queue tables
python -B python/frontier_24e.py runs/phase24e/depth/sweep/summary.json runs/phase24e/frontier PARENT-224.json PARENT-320.json
TXT
