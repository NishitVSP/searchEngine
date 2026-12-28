#!/usr/bin/env bash
# E58 on a single generation. Only the sanitized aggregate directory leaves the VM.
set -euo pipefail
export R=${R:-"$PWD/results"} W=${W:-"$HOME/w"} I=${I:-"$HOME/m"} SE=${SE:-"$PWD/target/release/se"}
export MODEL=${MODEL:-"$PWD/runs/phase27c/models/I-full.txt"} ARM=I0
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
OUT="$R/e58"
mkdir -p "$OUT" "$W/private"
case "${1:-}" in
prep)
  bash scripts/e54-runner.sh prep
  python3 python/e58_account.py prep "$R"
  ;;
cell)
  tag=$2; a=$3; coh=$4; b=Q3; warm=warm
  if [ "$coh" = load ]; then warm=cwarm; fi
  srv="$SE e38-serve --index $I --floor --engine u --manifest $I/e31-manifest.json --stamp $W/stamp.json --workers 4 --summary $W/private/$tag.srv"
  if [ "$a" = I0 ]; then
    b=Q
    srv="$srv --route-model $MODEL --champion-manifest $I/rc40-64.manifest.json --champion-io random"
  fi
  python3 python/e38_load.py run --server "$srv" --mode closed:4 --requests "$W/req-$coh-$b.jsonl" \
    --warm "$W/req-$warm-$b.jsonl" --out "$W/private/$tag.tsv" --summary "$W/private/$tag.json" \
    --summary-in "$W/private/$tag.srv" --capture "$W/private/$tag.wire" > "$W/private/$tag.log"
  ;;
measure|load)
  coh=$1
  orders=(RI IR RI IR RI)
  if [ "$coh" = load ]; then orders=(RI IR); fi
  j=0
  for order in "${orders[@]}"; do
    j=$((j+1))
    for x in "${order:0:1}" "${order:1:1}"; do
      a=R3; if [ "$x" = I ]; then a=I0; fi
      tag=$coh-$j-$a
      echo "$(date -u +%T) $tag"
      sync
      sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
      sudo systemd-run --scope --quiet -p MemoryMax=2906M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
        --setenv=PATH="$PATH" --setenv=R="$R" --setenv=W="$W" --setenv=I="$I" --setenv=SE="$SE" --setenv=MODEL="$MODEL" \
        bash "$PWD/scripts/e58-runner.sh" cell "$tag" "$a" "$coh"
      python3 python/e58_account.py cell "$R" "$W/private" "$tag"
    done
  done
  ;;
audit)
  coh=$2
  for a in R3 I0; do
    b=Q3; opt=()
    if [ "$a" = I0 ]; then
      b=Q; opt=(--route-model "$MODEL" --champion-manifest "$I/rc40-64.manifest.json")
    fi
    "$SE" e58-audit --index "$I" --manifest "$I/e31-manifest.json" --stamp "$W/stamp.json" "${opt[@]}" \
      --requests "$W/req-$coh-$b.jsonl" --replies "$W/private/$coh-1-$a.wire" > "$OUT/audit-$coh-$a.json"
    cat "$OUT/audit-$coh-$a.json"
  done
  ;;
summary) python3 python/e58_account.py summarize "$R" ;;
*) exit 2 ;;
esac
