#!/bin/bash
# E48 (27B): all-range interval features for the training 1,600 on the 14 v1 shards (laptop, WSL).
#   scripts/e48-local.sh export [SHARDS...]   features per shard -> ~/se-runs/e48/feat-S.bin (+ .json header)
#   scripts/e48-local.sh again                second build of shard 0 into feat-0.again.bin (digest check)
# No label file is an input of the export.
set -euo pipefail
source "$HOME/.cargo/env" 2>/dev/null || true
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
export RAYON_NUM_THREADS="${RAYON_NUM_THREADS:-4}"
SE="$CARGO_TARGET_DIR/release/se"
R="$HOME/se-runs"; O="$R/e48"; mkdir -p "$O"
cut_of() { python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['cutoff'])" "$R/e40/t2ktrain-$1.json"; }
case "${1:-export}" in
  export)
    shift || true
    for s in ${@:-$(seq 0 13)}; do
      d=0; [ "$s" = 0 ] && d=30
      "$SE" e48-export --index "$R/e23b-v1/p$s/idx" --queries "$R/e27/t2ktrain.tsv" --cutoff "$(cut_of "$s")" \
        --out "$O/feat-$s.bin" --dump "$d" --dump-out "$O/dump-$s.jsonl" | python3 -c "import json,sys; h=json.load(sys.stdin); print($s, h['fallback'], round(h['wall_s'],1), h['fnv64'])"
    done ;;
  again)
    "$SE" e48-export --index "$R/e23b-v1/p0/idx" --queries "$R/e27/t2ktrain.tsv" --cutoff "$(cut_of 0)" --out "$O/feat-0.again.bin" >/dev/null
    cmp "$O/feat-0.bin" "$O/feat-0.again.bin" && echo identical ;;
esac
# Gate 3 (appended): the archived e40v1 invocation with an arm's out-of-fold route (scripts/e48-local.sh g3 ARM)
if [ "${1:-}" = g3 ]; then
  A="$2"; D="$O/g3/$A"
  export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
  for s in $(seq 0 13); do
    I="$R/e23b-v1/p$s/idx"
    n=$(python3 -c "import json;print(json.load(open('$I/meta.json'))['docs'])")
    cut=$(( (4096*n + 104938070) / 104938071 ))
    "$SE" e40v1 --index "$I" --queries "$R/e27/t2ktrain.tsv" --route "$D/route-$s.route" \
      --budgets "$R/e27/t2ktrain/w/$s/budgets-q3.tsv" --floor --cutoff "$cut" --out "$D/t2ktrain-$s.jsonl.gz" > "$D/t2ktrain-$s.json"
    echo "$(date -u +%T) $s $(cat "$D/t2ktrain-$s.json")"
  done
fi
