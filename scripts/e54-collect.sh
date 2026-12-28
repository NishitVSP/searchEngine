#!/usr/bin/env bash
# 27C E54: copy the allowlisted result files into upload/ (empty matches are fine; nothing else leaves the runner).
#   e54-collect.sh STAGE
set -uo pipefail
shopt -s nullglob
STAGE=${1:-final}
rm -rf upload; mkdir -p upload/cells upload/e54
cd results 2>/dev/null || { echo "no results"; exit 0; }
echo "$STAGE $(date -u +%FT%TZ)" > ../upload/stage.txt
for f in run.txt machine.txt stages.log failed-cells.txt emitted-cells.txt cohorts.json sidecar.json champion-manifest*.json load-cohort.json policy-*.json inputs-sha256.txt index-files.txt time-*.txt; do cp "$f" ../upload/; done
for f in e54/*.json e54/*.txt e54/*.log; do cp "$f" ../upload/e54/; done
for f in cells/*.json cells/*.valid.json cells/*.time cells/*.cg cells/*.sh; do cp "$f" ../upload/cells/; done
for f in cells/*.tsv policy-*.tsv; do gzip -c "$f" > "../upload/$f.gz"; done
cd ..; du -sh upload; ls upload | head -40
