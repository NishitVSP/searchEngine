#!/usr/bin/env bash
# 28E E68 job 3 (REGISTRY-28E.md): a fork of e65-runner.sh with multi-character modes (B, D, Ld), design from
# E65_REG (default docs/registry-28e-job3.json). Only the sanitized aggregate directory leaves the VM.
set -euo pipefail
export R=${R:-"$PWD/results"} W=${W:-"$HOME/w"} I=${I:-"$HOME/m"} SE=${SE:-"$PWD/target/release/se"}
export MODEL=${MODEL:-"$PWD/runs/phase27c/models/I-full.txt"} ARM=I0
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
OUT="$R/e65"   # the same aggregate layout as E65 (accounting by python/e68_account.py)
mkdir -p "$OUT" "$W/private"
REG=${E65_REG:-docs/registry-28e-job3.json}
rows() { python3 -c "import json,sys; d=json.load(open(sys.argv[2]))['E65']['design'][sys.argv[1]]; print('\n'.join(' '.join(r) for r in d))" "$1" "$REG"; }
arms() { python3 -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['E65']['arms']))" "$REG"; }
serve() { echo "$SE e38-serve --index $I --floor --engine u --manifest $I/e31-manifest.json --stamp $W/stamp.json --workers 4 --summary $1"; }
case "${1:-}" in
prep)
  bash scripts/e54-runner.sh prep
  mkdir -p "$R/e58"
  python3 python/e58_account.py prep "$R"
  python3 python/e68_account.py prep "$R"
  ;;
cell)
  tag=$2; mode=$3; coh=$4; warm=warm
  if [ "$coh" = load ]; then warm=cwarm; fi
  if [ "$mode" = B ]; then unset SE_E65_MODE; else export SE_E65_MODE=$mode; fi
  python3 python/e38_load.py run --server "$(serve "$W/private/$tag.srv")" --mode closed:4 --requests "$W/req-$coh-Q3.jsonl" \
    --warm "$W/req-$warm-Q3.jsonl" --out "$W/private/$tag.tsv" --summary "$W/private/$tag.json" \
    --summary-in "$W/private/$tag.srv" --capture "$W/private/$tag.wire" > "$W/private/$tag.log"
  ;;
trace)
  # untimed: the first 128 measure requests per mode with hint tracing (not a timed cell)
  head -128 "$W/req-measure-Q3.jsonl" > "$W/req-trace-Q3.jsonl"
  for mode in $(arms); do
    if [ "$mode" = B ]; then unset SE_E65_MODE; else export SE_E65_MODE=$mode; fi
    SE_E65_TRACE=1 python3 python/e38_load.py run --server "$(serve "$W/private/trace-$mode.srv")" --mode closed:4 \
      --requests "$W/req-trace-Q3.jsonl" --warm "$W/req-warm-Q3.jsonl" --out "$W/private/trace-$mode.tsv" \
      --summary "$W/private/trace-$mode.json" --summary-in "$W/private/trace-$mode.srv" --capture "$W/private/trace-$mode.wire" \
      > "$W/private/trace-$mode.log"
    python3 -c "import json,sys; s=json.load(open(sys.argv[1])); print(json.dumps({'mode': sys.argv[2], 'e65': s['e65']}))" \
      "$W/private/trace-$mode.srv" "$mode" >> "$OUT/trace.jsonl"
  done
  unset SE_E65_MODE
  cat "$OUT/trace.jsonl"
  ;;
measure|load)
  coh=$1; j=0
  while read -r row <&3; do   # rows on fd 3: the cell commands cannot consume them
    j=$((j+1))
    for mode in $row; do
      tag=$coh-$j-$mode
      echo "$(date -u +%T) $tag"
      sync
      sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
      if [ "$mode" = B ]; then envm=""; else envm="$mode"; fi
      sudo systemd-run --scope --quiet -p MemoryMax=2906M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
        --setenv=PATH="$PATH" --setenv=R="$R" --setenv=W="$W" --setenv=I="$I" --setenv=SE="$SE" --setenv=MODEL="$MODEL" \
        --setenv=SE_E65_MODE="$envm" bash "$PWD/scripts/e68-runner.sh" cell "$tag" "$mode" "$coh"
      python3 python/e68_account.py cell "$R" "$W/private" "$tag" "$mode"
    done
  done 3< <(rows "$coh")
  ;;
audit)
  # the original unoptimized R3 (no SE_E65_MODE) verifies one full capture per mode and cohort
  coh=$2
  unset SE_E65_MODE
  for mode in $(arms); do
    "$SE" e58-audit --index "$I" --manifest "$I/e31-manifest.json" --stamp "$W/stamp.json" \
      --requests "$W/req-$coh-Q3.jsonl" --replies "$W/private/$coh-1-$mode.wire" > "$OUT/audit-$coh-$mode.json"
    cat "$OUT/audit-$coh-$mode.json"
  done
  ;;
summary) python3 python/e68_account.py summarize "$R" ;;
*) exit 2 ;;
esac
