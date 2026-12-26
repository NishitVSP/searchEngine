#!/usr/bin/env bash
# E44 + E45 T2 (27A, REGISTRY-27A.md), runner B on the merged 104.9M-page shard.
#   e44-runner.sh prep | check | smt | w1 | follow
# smt: the 26A X11 pinned matrix (one / two siblings / two cores / four; hot and capped; three rotations).
# w1: one-thread-per-core capped work for U-Q and the old REPAIR proxy (U-Q+3 comes from smt cap-one).
# follow: control (same job order, plan only) vs treatment (follow-ups executed) on the 2,000 load requests,
#   probes AB/BA/AB per route, one proxy pair and one true-local pair per route, lag 0 / 64 Q+3 sensitivities,
#   the sparse 84-ordinal stream (three reversed Q+3 pairs), completions of the first one / eight nominees.
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
I=${I:-$HOME/m}
W=${W:-$HOME/w}
mkdir -p "$R/cells"
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }
MAN="$I/rc40-64.manifest.json"

prep() {
  bash scripts/e38-runner.sh prep
  python3 -c "import random; print('\n'.join(map(str, sorted(random.Random(27044).sample(range(2000), 84)))))" > "$W/sparse-ords.txt"
  sha256sum "$W/sparse-ords.txt" | cut -c1-64 > "$R/sparse-ords.sha256"
  $SE e40-sidecar --index "$I" --ranges 64 | tee "$R/sidecar.json"
  $SE e42-manifest --index "$I" | tee "$R/champion-manifest-write.json"
  log "prep done"
}

check() {
  head -500 "$W/load.tsv" > "$W/load500.tsv"
  for b in Q3 Q; do
    $SE e44-check --index "$I" --queries "$W/load500.tsv" --route "$W/q.route" --budgets "$W/budgets-E21-$b.tsv" \
      --manifest "$I/e31-manifest.json" | tee "$R/e44-check-$b.json"
  done
  python3 - "$R" <<'PY'
import json, sys
R = sys.argv[1]
for b in ("Q3", "Q"):
    d = json.load(open(f"{R}/e44-check-{b}.json"))
    if d["probe_mismatch"] or d["local_plan_mismatch"] or d["completion_mismatch"]:
        print("E44 exactness failure", b, d); sys.exit(3)
print("E44 exactness: 0 mismatches")
PY
  log "check passed"
}

smt() { bash scripts/e38-runner.sh smt; log "smt done"; }

w1() {
  local c; c=$(cut -d' ' -f1 "$R/smt-config.txt" | cut -d: -f2)
  [ -z "$c" ] && c=0
  for rep in 1 2 3; do
    bash scripts/e31-runner.sh cells "W1-UQ-$rep,2906,U,1,Q,measure,--cpus,$c" "W1-REP-$rep,2906,REPAIR,1,Q3,measure,--cpus,$c"
  done
  log "w1 done"
}

fcell() {  # NAME BUDGET ARM KIND NOOP(0/1) [LAG] [ORDS]
  local name=$1 bud=$2 arm=$3 kind=$4 noop=$5 lag=${6:-16} ords=${7:-}
  local x="--followup,$kind,--followup-lag,$lag,--followup-out,$R/cells/$name.f.tsv"
  [ "$noop" = 1 ] && x="$x,--followup-noop"
  [ -n "$ords" ] && x="$x,--followup-ords,$ords"
  [ "$arm" = E ] && x="$x,--nomination,stream,--champion-io,normal,--champion-manifest,$MAN"
  bash scripts/e31-runner.sh cells "$name,2906,$arm,4,$bud,load,$x"
}

pair() {  # PREFIX BUDGET ARM KIND ORDER [LAG] [ORDS]
  local p=$1 b=$2 a=$3 k=$4 o=$5 lag=${6:-16} ords=${7:-}
  for x in $(echo "$o" | grep -o .); do
    if [ "$x" = A ]; then fcell "$p-A" "$b" "$a" "$k" 1 "$lag" "$ords"; else fcell "$p-B" "$b" "$a" "$k" 0 "$lag" "$ords"; fi
  done
}

follow() {
  for b in Q3 Q; do
    pair "F-probe-$b-1" $b U probe AB; pair "F-probe-$b-2" $b U probe BA; pair "F-probe-$b-3" $b U probe AB
    pair "F-proxy-$b-1" $b U proxy AB
    pair "F-local-$b-1" $b U local BA
  done
  log "probes, proxy, local done"
  pair "F-complete8-Q3-1" Q3 E complete8 AB; pair "F-complete8-Q3-2" Q3 E complete8 BA; pair "F-complete8-Q3-3" Q3 E complete8 AB
  pair "F-complete1-Q3-1" Q3 E complete1 AB; pair "F-complete1-Q3-2" Q3 E complete1 BA; pair "F-complete1-Q3-3" Q3 E complete1 AB
  log "completions done"
  pair "F-sparse-Q3-1" Q3 U probe BA 16 "$W/sparse-ords.txt"; pair "F-sparse-Q3-2" Q3 U probe AB 16 "$W/sparse-ords.txt"
  pair "F-sparse-Q3-3" Q3 U probe BA 16 "$W/sparse-ords.txt"
  pair "F-lag0-Q3-1" Q3 U probe AB 0; pair "F-lag64-Q3-1" Q3 U probe BA 64
  log "follow done"
}

case ${1:-} in
  prep) prep ;;
  check) check ;;
  smt) smt ;;
  w1) w1 ;;
  follow) follow ;;
  *) echo "usage: $0 prep|check|smt|w1|follow"; exit 2 ;;
esac
