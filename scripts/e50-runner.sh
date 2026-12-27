#!/usr/bin/env bash
# 27B runner A (REGISTRY-27B.md) on the merged 104.9M-page Stage 5 shard:
#   E50  the exact E42 champion frame served by `se e38-serve --engine c`: direct-vs-served equality (Q+3 and Q on the
#        1,000), completion shapes, rejected / retryable requests, closed and open-loop U/C pairs, U->C->U rollback;
#   E48  Gate 5: the all-1,600 refit router (runs/phase27b/e48-I-all.txt) in the U path: serving features against an
#        independent decode, served replies against an exhaustive run on its own domain, local top-1/4/16 coverage
#        on 256 web queries, and five U/I pairs on the 1,000 plus two on the 2,000 load cohort.
#   e50-runner.sh prep | e48check | e50check | e48pairs | e50pairs | rollback
# Prep reuses e42-runner.sh prep (26A prep, cohorts, sidecar, champion manifest write + verify). Every timed cell runs
# in a fresh memory group (MemoryMax, swap 0) after drop_caches.
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
I=${I:-$HOME/m}
W=${W:-$HOME/w}
MAN="$I/rc40-64.manifest.json"
MODEL="$PWD/runs/phase27b/e48-I-all.txt"
mkdir -p "$R/cells" "$R/serve" "$R/e50" "$R/e48"
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }
rlen() { python3 -c "import json,sys; n=json.load(open(sys.argv[1]))['docs']; print(-(-n//64))" "$I/meta.json"; }

prep() {
  bash scripts/e42-runner.sh prep
  sha256sum "$MODEL" | tee "$R/e48/model.sha256"
  log "e50 prep done (range length $(rlen))"
}

e48check() {   # untimed correctness of the router on the production shard, Q+3 on the 1,000 (+ Q for reference)
  for b in Q3 Q; do
    $SE e48-check --index "$I" --queries "$W/measure.tsv" --route "$W/q.route" --budgets "$W/budgets-E21-$b.tsv" \
      --model "$MODEL" --manifest "$I/e31-manifest.json" --champion-io random --web 256 | tee "$R/e48/check-$b.json"
  done
  log "e48 check: $(cut -c1-300 "$R/e48/check-Q3.json")"
}

direct() {     # BUD -> the private direct frames of the 1,000
  $SE e50-direct --index "$I" --queries "$W/measure.tsv" --route "$W/q.route" --budgets "$W/budgets-E21-$1.tsv" \
    --manifest "$I/e31-manifest.json" --champion-manifest "$MAN" --champion-io random --out "$W/direct-$1.jsonl" \
    | tee "$R/e50/direct-$1.json"
}

csrv() { echo "$SE e38-serve --index $I --floor --engine c --manifest $I/e31-manifest.json --stamp $W/stamp.json --champion-manifest $MAN --champion-io random --logical-shard 0 --workers ${1:-1}"; }
usrv() { echo "$SE e38-serve --index $I --floor --engine u --manifest $I/e31-manifest.json --stamp $W/stamp.json --workers ${1:-1}"; }

e50check() {
  local L; L=$(rlen)
  for b in Q3 Q; do
    direct $b
    python3 python/e50_client.py equal --server "$(csrv 1)" --requests "$W/req-measure-$b.jsonl" --direct "$W/direct-$b.jsonl" \
      --range-len "$L" --out "$R/e50/equal-$b.json"
  done
  python3 python/e50_client.py complete --server "$(csrv 1)" --requests "$W/req-measure-Q3.jsonl" --direct "$W/direct-Q3.jsonl" \
    --range-len "$L" --out "$R/e50/complete-Q3.json"
  python3 python/e50_client.py selftest --server "$(csrv 1)" --requests "$W/req-measure-Q3.jsonl" --range-len "$L" \
    --out "$R/e50/selftest.json"
  log "e50 check: equal $(python3 -c "import json; print([json.load(open('$R/e50/equal-'+b+'.json'))['pass'] for b in ('Q3','Q')])") complete $(python3 -c "import json; print(json.load(open('$R/e50/complete-Q3.json'))['pass'])") selftest $(python3 -c "import json; print(json.load(open('$R/e50/selftest.json'))['pass'])")"
}

cell() { bash scripts/e31-runner.sh cells "$1"; }

e48pairs() {   # five adjacent pairs U/I, I/U, U/I, I/U, U/I on the 1,000 (Q+3); two opposite pairs on the 2,000 load cohort
  local X="--route-model,$MODEL,--champion-io,random,--champion-manifest,$MAN"
  local i=1
  for o in UI IU UI IU UI; do
    for x in $(echo $o | grep -o .); do
      if [ $x = U ]; then cell "G5-p$i-U,2906,U,4,Q3,measure"; else cell "G5-p$i-I,2906,U,4,Q3,measure,$X"; fi
    done
    i=$((i+1))
  done
  i=1
  for o in UI IU; do
    for x in $(echo $o | grep -o .); do
      if [ $x = U ]; then cell "G5L-p$i-U,2906,U,4,Q3,load"; else cell "G5L-p$i-I,2906,U,4,Q3,load,$X"; fi
    done
    i=$((i+1))
  done
  log "e48 pairs done"
}

# serve NAME CAP BUD COHORT MODE ENGINE   (MODE closed:4 or open:FILE)
serve() {
  local name=$1 cap=$2 bud=$3 coh=$4 mode=$5 eng=$6
  local warm=warm; [ "$coh" = load ] && warm=cwarm
  local srv cflag=""
  if [ "$eng" = c ]; then srv=$(csrv 4); cflag="--c-shard 0"; else srv=$(usrv 4); fi
  local s="$R/serve/$name.sh"
  {
    echo "set -euo pipefail"
    echo "export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32"
    echo "cd $PWD"
    echo 'CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)'
    echo "cat \$CG/io.stat > $R/serve/$name.io0 2>/dev/null || true"
    echo "python3 python/e38_load.py run --server '$srv --summary $R/serve/$name.srv.json' --requests $W/req-$coh-$bud.jsonl --warm $W/req-$warm-$bud.jsonl --mode $mode --out $R/serve/$name.tsv --summary $R/serve/$name.json --summary-in $R/serve/$name.srv.json $cflag"
    echo "cat \$CG/io.stat > $R/serve/$name.io1 2>/dev/null || true; cat \$CG/memory.peak > $R/serve/$name.mempeak 2>/dev/null || true; cat \$CG/memory.events > $R/serve/$name.memevents 2>/dev/null || true"
  } > "$s"
  sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
  local t0=$SECONDS
  sudo systemd-run --scope --quiet -p MemoryMax=${cap}M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
    --setenv=PATH="$PATH" bash "$s" > "$R/serve/$name.log" 2>&1 || { log "serve $name FAILED"; echo "$name" >> "$R/failed-cells.txt"; return 0; }
  log "serve $name done in $((SECONDS - t0)) s: $(tail -1 "$R/serve/$name.log" | cut -c1-200)"
}

e50pairs() {   # three alternating closed-loop pairs on the 1,000 (Q+3), then three open-loop pairs on the 2,000
  for rep in 1 2 3; do
    if [ $((rep % 2)) = 1 ]; then serve SC-U-$rep 2906 Q3 measure closed:4 u; serve SC-C-$rep 2906 Q3 measure closed:4 c
    else serve SC-C-$rep 2906 Q3 measure closed:4 c; serve SC-U-$rep 2906 Q3 measure closed:4 u; fi
  done
  local base
  base=$(python3 - "$R" <<'PY'
import json, statistics, sys
R = sys.argv[1]
m = lambda e: statistics.median(json.load(open(f"{R}/serve/SC-{e}-{i}.json"))["req_per_s"] for i in (1, 2, 3))
print(min(m("U"), m("C")))
PY
)
  log "e50 open loop base $base req/s (slower median closed throughput)"
  local n; n=$(wc -l < "$W/load.tsv")
  for seed in 50101 50102 50103; do
    python3 - 0.85 "$seed" "$base" "$n" "$W/arr50-$seed.txt" <<'PY'
import sys
sys.path.insert(0, "python")
from queue25a import common_parents
frac, seed, base, n, out = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
lam = frac * base
t = [a / lam for a, _ in common_parents(seed, max_rate=1.0, seconds=int(n * 1.3) + 200)][:n]
assert len(t) == n
open(out, "w").write("\n".join(f"{x:.9f}" for x in t) + "\n")
PY
    if [ "$seed" = 50102 ]; then
      serve SO-C-$seed 2906 Q3 load open:$W/arr50-$seed.txt c; serve SO-U-$seed 2906 Q3 load open:$W/arr50-$seed.txt u
    else
      serve SO-U-$seed 2906 Q3 load open:$W/arr50-$seed.txt u; serve SO-C-$seed 2906 Q3 load open:$W/arr50-$seed.txt c
    fi
  done
  log "e50 pairs done"
}

rollback() {
  mkdir -p "$W/badman"
  python3 - "$MAN" "$W/badman/rc40-64.manifest.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
s = json.dumps(m)
# flip one hex digit of the first digest-like value (a synthetic corrupted copy; the real generation is untouched)
import re
k = re.search(r'"[0-9a-f]{16}"', s)
assert k, "no digest field"
i = k.start() + 1
s = s[:i] + ("0" if s[i] != "0" else "1") + s[i + 1:]
open(sys.argv[2], "w").write(s)
PY
  local bad="$SE e38-serve --index $I --floor --engine c --manifest $I/e31-manifest.json --stamp $W/stamp.json --champion-manifest $W/badman/rc40-64.manifest.json --champion-io random --logical-shard 0 --workers 1"
  python3 python/e50_client.py rollback --server "$(usrv 1)" --c-server "$(csrv 1)" --c-bad-server "$bad" \
    --requests "$W/req-measure-Q3.jsonl" --out "$R/e50/rollback.json"
  log "rollback: $(cut -c1-300 "$R/e50/rollback.json")"
}

case ${1:-} in
  prep) prep ;;
  e48check) e48check ;;
  e50check) e50check ;;
  e48pairs) e48pairs ;;
  e50pairs) e50pairs ;;
  rollback) rollback ;;
  *) echo "usage: $0 prep|e48check|e50check|e48pairs|e50pairs|rollback"; exit 2 ;;
esac
