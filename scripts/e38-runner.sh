#!/usr/bin/env bash
# E38 (26A, REGISTRY-26A.md): the live request handler (se e38-serve, engine u) against the direct bench on the merged
# 104.9M-page shard; open loop at .60/.85; the SMT experiment (X11). Reuses e31-runner.sh for prep, exactness and
# bench cells. Every cell: a fresh memory group (MemoryMax, swap 0) after drop_caches; server and client both inside.
#   e38-runner.sh prep | pairs | openloop | smt | correctness
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
I=${I:-$HOME/m}
W=${W:-$HOME/w}
mkdir -p "$R/cells" "$R/serve"
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }

prep() {
  bash scripts/e31-runner.sh prep
  log "e38 prep: streaming generation digests (once per runner, untimed)"
  $SE e38-verify --index "$I" --manifest "$I/e31-manifest.json" --stamp "$W/stamp.json" | tee "$R/e38-verify.json"
  python3 - "$W" "$R" <<'PY'
import json, re, sys
W, R = sys.argv[1], sys.argv[2]
qs = [l.rstrip("\n").split("\t", 1) for l in open(f"{W}/q.tsv", encoding="utf-8")]
norm = lambda t: " ".join(re.findall(r"[0-9a-z]+", t.casefold()))
read = lambda n: [l.rstrip("\n").split("\t", 1) for l in open(f"{W}/{n}.tsv", encoding="utf-8")]
measure, warm, cwarm, confirm = read("measure"), read("warm"), read("cwarm"), read("confirm")
taken_ids = {q for q, _ in measure + warm + cwarm}
taken_txt = {norm(t) for _, t in measure + warm + cwarm}
load, id_coll, txt_coll = [], 0, 0
for q, t in confirm:
    if q in taken_ids:
        id_coll += 1; continue
    if norm(t) in taken_txt:
        txt_coll += 1; continue
    load.append((q, t)); taken_txt.add(norm(t)); taken_ids.add(q)
for q, t in qs[5000:]:                     # deterministic fill from unused dev queries in source order
    if len(load) >= 2000:
        break
    if q in taken_ids or norm(t) in taken_txt:
        continue
    load.append((q, t)); taken_ids.add(q); taken_txt.add(norm(t))
with open(f"{W}/load.tsv", "w", encoding="utf-8") as f:
    for q, t in load:
        f.write(f"{q}\t{t}\n")
route = {}
for l in open(f"{W}/q.route"):
    q, rs = l.rstrip("\n").split("\t"); route[q] = [int(x) for x in rs.split(",") if x]
for bud in ("Q", "Q3"):
    bf = f"{W}/budgets-E21-Q.tsv" if bud == "Q" else f"{W}/budgets-E21-Q3.tsv"
    B = dict((l.split()[0], int(l.split()[1])) for l in open(bf))
    for coh in ("measure", "warm", "load", "cwarm"):
        rows = read(coh)
        with open(f"{W}/req-{coh}-{bud}.jsonl", "w", encoding="utf-8") as f:
            for i, (q, t) in enumerate(rows):
                f.write(json.dumps({"ord": i, "q": t, "route": route.get(q, []), "budget": B.get(q, 4)}) + "\n")
json.dump({"load_size": len(load), "confirm_id_collisions": id_coll, "confirm_text_collisions": txt_coll}, open(f"{R}/load-cohort.json", "w"))
print(open(f"{R}/load-cohort.json").read())
PY
}

# serve NAME CAP BUD COHORT MODE   (MODE closed:4 or open:FILE)
serve() {
  local name=$1 cap=$2 bud=$3 coh=$4 mode=$5
  local warm=warm; [ "$coh" = load ] && warm=cwarm
  local s="$R/serve/$name.sh"
  {
    echo "set -euo pipefail"
    echo "export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32"
    echo "cd $PWD"
    echo "python3 python/e38_load.py run --server '$SE e38-serve --index $I --floor --engine u --manifest $I/e31-manifest.json --stamp $W/stamp.json --workers 4 --summary $R/serve/$name.srv.json' --requests $W/req-$coh-$bud.jsonl --warm $W/req-$warm-$bud.jsonl --mode $mode --out $R/serve/$name.tsv --summary $R/serve/$name.json --summary-in $R/serve/$name.srv.json"
  } > "$s"
  sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
  local t0=$SECONDS
  sudo systemd-run --scope --quiet -p MemoryMax=${cap}M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
    --setenv=PATH="$PATH" bash "$s" > "$R/serve/$name.log" 2>&1 || { log "serve $name FAILED"; echo "$name" >> "$R/failed-cells.txt"; return 0; }
  log "serve $name done in $((SECONDS - t0)) s: $(tail -1 "$R/serve/$name.log" | cut -c1-240)"
  echo "$name" >> "$R/emitted-cells.txt"
}

pairs() {   # three alternating paired repetitions, closed loop, four workers, measure cohort
  for rep in 1 2 3; do
    if [ $((rep % 2)) = 1 ]; then
      bash scripts/e31-runner.sh cells B-U3-$rep,2906,U,4,Q3,measure; serve S-U3-$rep 2906 Q3 measure closed:4
      serve S-UQ-$rep 2906 Q measure closed:4; bash scripts/e31-runner.sh cells B-UQ-$rep,2906,U,4,Q,measure
    else
      serve S-U3-$rep 2906 Q3 measure closed:4; bash scripts/e31-runner.sh cells B-U3-$rep,2906,U,4,Q3,measure
      bash scripts/e31-runner.sh cells B-UQ-$rep,2906,U,4,Q,measure; serve S-UQ-$rep 2906 Q measure closed:4
    fi
  done
}

openloop() {   # .60 / .85 of the slower matched four-worker closed-loop throughput, seeds 38111-38113, load cohort
  local base
  base=$(python3 - "$R" <<'PY'
import json, statistics, sys
R = sys.argv[1]
b = [json.load(open(f"{R}/cells/B-U3-{i}.json")) for i in (1, 2, 3)]
s = [json.load(open(f"{R}/serve/S-U3-{i}.json")) for i in (1, 2, 3)]
rb = statistics.median(x["requests"] / (x["wall_ns"] / 1e9) for x in b)
rs = statistics.median(x["req_per_s"] for x in s)
print(min(rb, rs))
PY
)
  log "open loop base $base req/s"
  local n; n=$(wc -l < "$W/load.tsv")
  for frac in 0.85 0.60; do
    for seed in 38111 38112 38113; do
      python3 - "$frac" "$seed" "$base" "$n" "$W/arr-$frac-$seed.txt" <<'PY'
import sys
sys.path.insert(0, "python")
from queue25a import common_parents
frac, seed, base, n, out = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
lam = frac * base
t = [a / lam for a, _ in common_parents(seed, max_rate=1.0, seconds=int(n * 1.3) + 200)][:n]
assert len(t) == n
open(out, "w").write("\n".join(f"{x:.9f}" for x in t) + "\n")
PY
      if [ "$seed" = 38112 ]; then
        serve S-open-$frac-$seed 2906 Q3 load open:$W/arr-$frac-$seed.txt
        bash scripts/e31-runner.sh cells B-open-$frac-$seed,2906,U,4,Q3,load,--arrivals,$W/arr-$frac-$seed.txt
      else
        bash scripts/e31-runner.sh cells B-open-$frac-$seed,2906,U,4,Q3,load,--arrivals,$W/arr-$frac-$seed.txt
        serve S-open-$frac-$seed 2906 Q3 load open:$W/arr-$frac-$seed.txt
      fi
    done
  done
}

smt() {   # X11: topology, then pinned configurations, capped service and hot compute, three rotated repetitions
  # every probe is optional: a missing file must not end the step (26A attempt 1 stopped here on cgroup cpu.max)
  { lscpu -e=CPU,CORE,SOCKET,ONLINE 2>/dev/null || true; for c in /sys/devices/system/cpu/cpu[0-9]*; do
      echo "$(basename $c) siblings=$(cat $c/topology/thread_siblings_list 2>/dev/null || true) core=$(cat $c/topology/core_id 2>/dev/null || true)"; done
    cat /sys/fs/cgroup/cpu.max 2>/dev/null || echo "cpu.max: none"; nproc || true; taskset -p $$ || true; } > "$R/topology.txt" 2>&1
  local cfg
  cfg=$(python3 - <<'PY'
import glob, re
sib = {}
for p in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*/topology/thread_siblings_list")):
    c = int(re.search(r"cpu(\d+)", p).group(1))
    s = open(p).read().strip()
    parts = []
    for x in s.split(","):
        a, _, b = x.partition("-")
        parts += list(range(int(a), int(b or a) + 1))
    sib[c] = sorted(parts)
pairs = sorted({tuple(v) for v in sib.values() if len(v) == 2})
if len(pairs) >= 2:
    (a, a2), (b, b2) = pairs[0], pairs[1]
    print(f"one:{a} sib:{a},{a2} spread:{a},{b} four:{a},{a2},{b},{b2}")
else:
    print("none")
PY
)
  echo "$cfg" > "$R/smt-config.txt"
  if [ "$cfg" = none ]; then log "smt: sibling topology hidden; vCPU concurrency only"; cfg="one:0 sib:0,1 spread:0,2 four:0,1,2,3"; fi
  for rep in 1 2 3; do
    local order="$cfg"; [ $rep = 2 ] && order=$(echo $cfg | tr ' ' '\n' | tac | tr '\n' ' '); [ $rep = 3 ] && order=$(echo $cfg | tr ' ' '\n' | sed -n '2p;4p;1p;3p' | tr '\n' ' ')
    for c in $order; do
      local nm=${c%%:*} cpus=${c#*:}; local nw; nw=$(echo "$cpus" | tr ',' '\n' | wc -l); local cp=${cpus//,/+}
      bash scripts/e31-runner.sh cells SMT-cap-$nm-$rep,2906,U,$nw,Q3,measure,--cpus,$cp
      bash scripts/e31-runner.sh cells SMT-hot-$nm-$rep,12000,U,$nw,Q3,hot,--cpus,$cp
    done
  done
}

correctness() {   # exactness on the load cohort (V/R/S/U, stored vs direct bounds, single-shard plan + repair)
  $SE e31-check --index "$I" --queries "$W/load.tsv" --route "$W/q.route" --budgets "$W/budgets-E21-Q3.tsv" --m 4 --k 160 --floor \
    --manifest "$I/e31-manifest.json" --out "$R/check-Q3-load.jsonl" > "$R/check-Q3-load.json"
  log "check Q3/load: $(cat "$R/check-Q3-load.json")"
  gzip -f "$R/check-Q3-load.jsonl"
}

case ${1:-} in
  prep) prep ;;
  pairs) pairs ;;
  openloop) openloop ;;
  smt) smt ;;
  correctness) correctness ;;
  *) echo "usage: $0 prep|pairs|openloop|smt|correctness"; exit 2 ;;
esac
