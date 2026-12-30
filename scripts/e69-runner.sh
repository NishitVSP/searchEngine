#!/usr/bin/env bash
# 28F E69 job 4 (REGISTRY-28F.md): storage accounting, calibration and the readahead / memory design on the served
# shard path. Forked from e68-runner.sh; the E65/E68 runners stay unchanged. Only sanitized aggregates leave the VM.
set -euo pipefail
export R=${R:-"$PWD/results"} W=${W:-"$HOME/w"} I=${I:-"$HOME/m"} SE=${SE:-"$PWD/target/release/se"}
export MODEL=${MODEL:-"$PWD/runs/phase27c/models/I-full.txt"} ARM=I0
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
OUT="$R/e69"
mkdir -p "$OUT/calibration" "$W/private"
REG=${E69_REG:-docs/registry-28f.json}
PY=python3
RA() { sudo --preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT,RUNNER_OS E69_RA_STATE=/run/e69-ra.json "$(command -v python3)" python/e69_ra.py "$@"; }
branch() { $PY -c "import json; print(json.load(open('$OUT/branch.json'))['branch'])"; }
rows() { $PY -c "import json,sys; r=json.load(open(sys.argv[1])); print('\n'.join(' '.join(x) for x in r['E69']['branches'][sys.argv[2]]['design'][sys.argv[3]]))" "$REG" "$(branch)" "$1"; }
arms() { $PY -c "import json,sys; r=json.load(open(sys.argv[1])); print(' '.join(r['E69']['branches'][sys.argv[2]]['arms']))" "$REG" "$(branch)"; }
field() { $PY -c "import json,sys; print(json.load(open(sys.argv[1]))['E69']['arms'][sys.argv[2]][sys.argv[3]])" "$REG" "$1" "$2"; }
serve() { echo "$SE e38-serve --index $I --floor --engine u --manifest $I/e31-manifest.json --stamp $W/stamp.json --workers 4 --summary $1"; }
scope() {  # a fresh cgroup with the given memory cap and no swap; the command runs as the runner user
  local cap=$1; shift
  sudo systemd-run --scope --quiet -p MemoryMax="${cap}M" -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
    --setenv=PATH="$PATH" --setenv=R="$R" --setenv=W="$W" --setenv=I="$I" --setenv=SE="$SE" --setenv=MODEL="$MODEL" \
    --setenv=SE_E65_MODE="${ENVM:-}" --setenv=SE_E69_DIAG="${DIAG:-}" --setenv=SE_E69_TOPOLOGY="$W/topology.json" "$@"
}
drop() { sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'; }
case "${1:-}" in
prep)
  bash scripts/e54-runner.sh prep
  mkdir -p "$R/e58"
  $PY python/e58_account.py prep "$R"
  ;;
topology)
  find "$I" -type f | sort > "$W/mapped.txt"
  $PY python/e69_io.py topology --paths $(cat "$W/mapped.txt") --out "$W/topology.json"
  $PY python/e69_account.py sanitize-topology "$W/topology.json" "$OUT/topology.json"
  { uname -r; getconf PAGESIZE; stat -fc %T /sys/fs/cgroup; } > "$OUT/system.txt"
  ;;
calibrate)
  PROBE="$HOME/e69-probe.bin"
  avail=$(df --output=avail -B1 "$HOME" | tail -1)
  [ "$avail" -gt 2000000000 ] || { echo "not enough space for the probe" >&2; exit 2; }
  head -c 268435456 /dev/urandom > "$PROBE"; sync
  $PY python/e69_io.py topology --paths "$PROBE" --out "$W/probe-topology.json"
  $PY python/e69_account.py same-filesystem "$W/topology.json" "$W/probe-topology.json"
  drop; DIAG= scope 2906 $PY python/e69_io.py probe --kind idle --file "$PROBE" --topology "$W/topology.json" --out "$OUT/calibration/idle-1.json"
  for k in 1 2 3; do
    drop; DIAG= scope 2906 $PY python/e69_io.py probe --kind direct --file "$PROBE" --topology "$W/topology.json" --out "$OUT/calibration/direct-$k.json"
  done
  drop; DIAG= scope 2906 $PY python/e69_io.py probe --kind mmap --file "$PROBE" --topology "$W/topology.json" --out "$OUT/calibration/mmap-1.json"
  drop; DIAG= scope 2906 $PY python/e69_io.py probe --kind idle --file "$PROBE" --topology "$W/topology.json" --out "$OUT/calibration/idle-2.json"
  rm -f "$PROBE"
  $PY python/e69_account.py calibration "$OUT"
  ;;
preflight)
  # readahead control: init (saves native), then each registered value and native, read back in both units; no search
  ok=1
  RA init "$W/topology.json" > "$OUT/ra-init.json" || ok=0
  if [ $ok = 1 ]; then for v in 64 128 256; do RA set "$v" >> "$OUT/ra-preflight.jsonl" || ok=0; RA restore >> "$OUT/ra-preflight.jsonl" || ok=0; done; fi
  $PY python/e69_account.py branch "$OUT" "$ok"
  cat "$OUT/branch.json"
  ;;
cell)
  tag=$2; arm=$3; coh=$4; warm=warm
  if [ "$coh" = load ]; then warm=cwarm; fi
  $PY python/e38_load.py run --server "$(serve "$W/private/$tag.srv")" --mode closed:4 --requests "$W/req-$coh-Q3.jsonl" \
    --warm "$W/req-$warm-Q3.jsonl" --out "$W/private/$tag.tsv" --summary "$W/private/$tag.json" \
    --summary-in "$W/private/$tag.srv" --capture "$W/private/$tag.wire" > "$W/private/$tag.log"
  ;;
measure|load)
  coh=$1; j=0
  b=$(branch)
  if [ "$b" = controlled ]; then trap 'RA restore >> "$OUT/ra-restore.jsonl" || true' EXIT; fi
  while read -r row <&3; do
    j=$((j+1))
    for arm in $row; do
      tag=$coh-$j-$arm
      code=$(field "$arm" code); cap=$(field "$arm" cap_mib); ra=$(field "$arm" ra_sectors)
      echo "$(date -u +%T) $tag $code ra=$ra cap=$cap"
      if [ "$b" = controlled ]; then RA set "$ra" > "$W/private/$tag.ra-set.json"; else echo '{}' > "$W/private/$tag.ra-set.json"; fi
      drop
      if [ "$code" = B ]; then ENVM=""; else ENVM="$code"; fi
      ENVM=$ENVM DIAG="$W/private/$tag.e69.json" scope "$cap" bash "$PWD/scripts/e69-runner.sh" cell "$tag" "$arm" "$coh"
      if [ "$b" = controlled ]; then RA restore > "$W/private/$tag.ra-restore.json"; else echo '{}' > "$W/private/$tag.ra-restore.json"; fi
      $PY python/e69_account.py cell "$R" "$W/private" "$tag" "$arm"
    done
  done 3< <(rows "$coh")
  ;;
audit)
  # the original unoptimized R3 (no SE_E65_MODE) rescores one full capture per arm and cohort (block 1)
  coh=$2
  unset SE_E65_MODE
  for arm in $(arms); do
    "$SE" e58-audit --index "$I" --manifest "$I/e31-manifest.json" --stamp "$W/stamp.json" \
      --requests "$W/req-$coh-Q3.jsonl" --replies "$W/private/$coh-1-$arm.wire" > "$OUT/audit-$coh-$arm.json"
  done
  ;;
summary)
  $PY python/e69_io.py topology --paths $(head -3 "$W/mapped.txt") --out "$W/topology-end.json" > /dev/null
  $PY -c "import json,sys; a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2])); print(json.dumps({'read_ahead_kb_start': a['read_ahead_kb'], 'read_ahead_kb_end': b['read_ahead_kb']}))" \
    "$W/topology.json" "$W/topology-end.json" > "$OUT/ra-native-ends.json"
  $PY python/e69_account.py summarize "$R"
  ;;
*) exit 2 ;;
esac
