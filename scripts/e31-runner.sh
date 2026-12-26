#!/usr/bin/env bash
# E31 (25B §3, REGISTRY-25B.md): the concurrent production-shard run on one disposable GitHub VM.
#   e31-runner.sh prep          merge the 20 Stage 5 parts, tables, manifest, queries, routes, policies, digests
#   e31-runner.sh check         untimed exactness (V/R/S/U, stored vs direct bounds, single-shard plan + repair)
#   e31-runner.sh cells LIST    run the named cells in order (one memory group each, page cache dropped first)
# Cells (name = arm-rows@cap/workers/budget-file/cohort); every cell: warm-up on its cohort's warm set, then one
# measured pass in the same process. Progress: one line per cell in results/stages.log.
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
I=${I:-$HOME/m}
W=${W:-$HOME/w}
mkdir -p "$R/cells" "$W"
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }

prep() {
  {
    lscpu; echo; free -b; echo; uname -a; grep -m1 -E "^flags" /proc/cpuinfo | cut -c1-400; echo
    cat /sys/devices/system/clocksource/clocksource0/current_clocksource; df -h /; mount | grep " / "
    lsblk -o NAME,SIZE,TYPE,ROTA,MODEL 2>/dev/null || true; cat /sys/fs/cgroup/cgroup.controllers
    rustc -V; cargo -V; echo "RUSTFLAGS=${RUSTFLAGS:-}"; git rev-parse HEAD
    python -c "import ir_datasets, numpy, lightgbm; print('ir_datasets', ir_datasets.__version__, 'numpy', numpy.__version__, 'lightgbm', lightgbm.__version__)"
  } > "$R/machine.txt" 2>&1
  log "prep: queries"
  python -I - "$W" <<'PY'
import hashlib, json, re, sys, ir_datasets
W = sys.argv[1]
qs = [(q.query_id, q.text) for q in ir_datasets.load("msmarco-passage/dev/small").queries_iter()]
norm = lambda t: " ".join(re.findall(r"[0-9a-z]+", t.casefold()))
measure, warm, confirm, cwarm, spare = qs[:1000], qs[1000:2000], qs[2000:4000], qs[4000:5000], qs[5000:]
def fix(warmset, against, used):
    seen = {norm(t) for _, t in against}
    out, coll = [], 0
    for qid, t in warmset:
        if norm(t) in seen:
            coll += 1
            while True:                       # the next unused spare entry, in dataset order
                nq, nt = spare[used[0]]; used[0] += 1
                if norm(nt) not in seen:
                    out.append((nq, nt)); break
        else:
            out.append((qid, t))
    return out, coll
used = [0]
warm2, c1 = fix(warm, measure, used)
cwarm2, c2 = fix(cwarm, confirm, used)
cross = len({norm(t) for _, t in measure} & {norm(t) for _, t in confirm})
def wr(name, rows):
    with open(f"{W}/{name}.tsv", "w", encoding="utf-8") as f:
        for qid, t in rows:
            f.write(f"{qid}\t{t}\n")
wr("measure", measure); wr("warm", warm2); wr("warm-orig", warm); wr("confirm", confirm); wr("cwarm", cwarm2)
wr("q", qs)
order = hashlib.sha256("\n".join(q for q, _ in qs).encode()).hexdigest()
rep = {"dataset": "msmarco-passage/dev/small", "queries": len(qs), "qid_order_sha256": order,
       "warm_collisions_replaced": c1, "confirm_warm_collisions_replaced": c2, "measure_confirm_text_overlap": cross,
       "spares_used": used[0], "ir_datasets": ir_datasets.__version__}
json.dump(rep, open(f"{W}/queries.json", "w"), indent=1); print(json.dumps(rep))
PY
  cp "$W/queries.json" "$R/"
  cut -f1 "$W/measure.tsv" > "$R/measure-qids.txt"; cut -f1 "$W/confirm.tsv" > "$R/confirm-qids.txt"
  : > "$W/empty.tsv"
  log "prep: merge"
  srcs=(); for d in /home/runner/big/s5idx-*; do srcs+=("$d"); done
  [ ${#srcs[@]} -eq 20 ] || { echo "expected 20 parts, got ${#srcs[@]}"; exit 1; }
  printf '%s\n' "${srcs[@]}" > "$R/merge-order.txt"
  $SE merge --index "${srcs[@]}" --out "$I" --codec hybrid > "$R/index.json"
  rm -rf /home/runner/big
  log "prep: tables"
  $SE kth --index "$I" --k 10 > /dev/null; $SE kth --index "$I" --k 200 > /dev/null
  $SE range-stats --index "$I" --ranges 64 --min-df 4096 > /dev/null
  log "prep: manifest (every stored maximum checked against its list)"
  $SE e31-manifest --index "$I" --ranges 64 > "$R/manifest.json"
  python3 - "$I/meta.json" "$R/manifest.json" <<'PY'
import json, sys
m, man = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
assert m["docs"] == 104_938_071, m["docs"]
assert man["mismatches"] == 0 and man["verified_entries"] == man["lists"], man
print("docs", m["docs"], "score_unit", m.get("score_unit"), "table lists", man["lists"])
PY
  log "prep: routes and policies"
  $SE route-features --index "$I" --queries "$W/q.tsv" --ranges 64 --out "$W/q.feat.jsonl" --threads 4 > /dev/null
  $SE e10-analyze --index "$I" --queries "$W/q.tsv" --out "$W/q.qt.jsonl"
  cp runs/phase10-e10/router/router.lgb "$I/meta.json" "$W/"
  python python/e19b.py policies "$W" > "$R/policies-stdout.json"
  for n in 1 2 3; do awk -v n=$n '{print $1 "\t" $2 + n}' "$W/budgets-E21-Q.tsv" > "$W/budgets-E21-Q$n.tsv"; done
  cp "$W/policies.json" "$R/"
  log "prep: digests"
  (cd "$I" && ls -l > "$R/index-files.txt" && sha256sum * > "$R/index-sha256.txt")
  (cd "$W" && sha256sum q.route budgets-E21-Q*.tsv measure.tsv confirm.tsv warm.tsv cwarm.tsv | sed 's/  /\t/' > "$R/inputs-sha256.txt")
  du -sh "$I" | tee -a "$R/machine.txt"
  log "prep: policy CPU (one thread, inline) and stem df analysis (composed)"
  python python/e31_policy.py "$W" "$W/measure.tsv" "$R/policy-measure.tsv" > "$R/policy-measure.json"
  python python/e31_policy.py "$W" "$W/confirm.tsv" "$R/policy-confirm.tsv" > "$R/policy-confirm.json"
  TF="%e %U %S %F %R"
  $SE e10-analyze --index "$I" --queries "$W/measure.tsv" --out /dev/null
  /usr/bin/time -f "$TF" -o "$R/time-analyze-measure.txt" $SE e10-analyze --index "$I" --queries "$W/measure.tsv" --out /dev/null
  /usr/bin/time -f "$TF" -o "$R/time-analyze-empty.txt" $SE e10-analyze --index "$I" --queries "$W/empty.tsv" --out /dev/null
  log "prep done"
}

check() {
  for spec in "Q3:measure" "Q:measure" "Q3:confirm"; do
    b=${spec%%:*}; c=${spec##*:}
    bf="$W/budgets-E21-Q.tsv"; [ "$b" = Q ] || bf="$W/budgets-E21-$b.tsv"
    $SE e31-check --index "$I" --queries "$W/$c.tsv" --route "$W/q.route" --budgets "$bf" --m 4 --k 160 --floor \
      --manifest "$I/e31-manifest.json" --out "$R/check-$b-$c.jsonl" > "$R/check-$b-$c.json"
    log "check $b/$c: $(cat "$R/check-$b-$c.json")"
  done
  gzip -f "$R"/check-*.jsonl
}

# cell NAME CAP_MIB ARM WORKERS BUDGET COHORT [EXTRA...]   BUDGET in Q Q1 Q2 Q3 fixed4; COHORT in measure confirm
cell() {
  local name=$1 cap=$2 arm=$3 wk=$4 bud=$5 coh=$6; shift 6
  local warm=warm; { [ "$coh" = confirm ] || [ "$coh" = load ]; } && warm=cwarm
  local qf=$coh; [ "$coh" = hot ] && { qf=measure; warm=measure; }   # 26A X11: compute-only, inputs pre-warmed
  local extra="$*"; extra=${extra//+/,}                                   # 26A: '+' separates CPU ids inside a spec
  local B=""
  case $bud in
    fixed4) B="--budget 4" ;;
    Q) B="--budgets $W/budgets-E21-Q.tsv" ;;
    Q1|Q2|Q3) B="--budgets $W/budgets-E21-$bud.tsv" ;;
  esac
  local s="$R/cells/$name.sh"
  {
    echo "set -euo pipefail"
    echo "export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32"
    echo 'CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)'
    echo "{ echo max \$(cat \$CG/memory.max); echo swapmax \$(cat \$CG/memory.swap.max 2>/dev/null); } > $R/cells/$name.cg"
    echo "/usr/bin/time -f '%e %U %S %F %R %M' -o $R/cells/$name.time $SE e31-bench --index $I --queries $W/$qf.tsv --warm $W/$warm.tsv --route $W/q.route $B --m 4 --k 160 --floor --arm $arm --workers $wk --manifest $I/e31-manifest.json --out $R/cells/$name.tsv $extra > $R/cells/$name.json"
  } > "$s"
  sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
  local t0=$SECONDS
  sudo systemd-run --scope --quiet -p MemoryMax=${cap}M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
    --setenv=PATH="$PATH" bash "$s" || { log "cell $name FAILED"; echo "$name" >> "$R/failed-cells.txt"; return 0; }
  python3 - "$R/cells/$name.json" "$name" "$cap" <<'PY' | tee -a "$R/stages.log"
import json, sys
d = json.load(open(sys.argv[1]))
n = d["requests"]
print(f"  {sys.argv[2]}: {n} req, cpu {d['process_cpu_ns']/n/1e6:.3f} ms/req, threads {d['sum_request_thread_ns']/n/1e6:.3f}, "
      f"wall {d['wall_ns']/1e9:.2f} s ({n/(d['wall_ns']/1e9):.1f} req/s), retried {d['retried']}, bypass {d['bypass']}, "
      f"unproven {d['unproven_final']}, reuse {d['u_reuse_rejected']}")
PY
  log "cell $name done in $((SECONDS - t0)) s (cap ${cap}M)"
  echo "$name" >> "$R/emitted-cells.txt"
}

# The E26 bridge (L): the same e17-shard cells as e26-depth, 2,946 MiB, setup twin subtracted by e19b report.
bridge() {
  local cap=2946 TF="%F %I %M %U %S %e"
  for c in fixed4-b0 E21-Q3-m4; do
    local only=shallow m=4 B
    case $c in
      fixed4-b0) only=b0; m=16; B="--budget 4" ;;
      *) B="--budget 4 --budgets $W/budgets-E21-Q3.tsv" ;;
    esac
    local A="--index $I --route $W/q.route --ranges 64 $B --m $m --k 160 --floor"
    local s="$R/bridge-$c.sh"
    {
      echo "set -euo pipefail"
      echo "export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32"
      echo "$SE e17-shard $A --queries $W/warm-orig.tsv --reps 1 --only $only --out /dev/null > /dev/null"
      echo "/usr/bin/time -f '$TF' -o $R/time-$c-setup.txt $SE e17-shard $A --queries $W/measure.tsv --reps 0 --only $only --out /dev/null > /dev/null"
      echo "/usr/bin/time -f '$TF' -o $R/time-$c.txt $SE e17-shard $A --queries $W/measure.tsv --reps 1 --only $only --out $R/bridge-out-$c.jsonl > /dev/null"
    } > "$s"
    sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
    sudo systemd-run --scope --quiet -p MemoryMax=${cap}M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" --setenv=PATH="$PATH" bash "$s"
    log "bridge $c: $(cat "$R/time-$c.txt") (setup $(cat "$R/time-$c-setup.txt"))"
  done
  python python/e19b.py report "$R" > "$R/bridge-report.txt" || true
  gzip -f "$R"/bridge-out-*.jsonl
}

# Open-loop schedules (25B §3.6): H2 c^2 = 4 arrivals (queue25a.common_parents) at FRAC x base, first 2,000.
arrivals() {
  local frac=$1 seed=$2 out=$3
  python3 - "$R" "$frac" "$seed" "$out" <<'PY'
import json, statistics, sys
sys.path.insert(0, "python")
from queue25a import common_parents
R, frac, seed, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
rate = lambda c: (lambda d: d["requests"] / (d["wall_ns"] / 1e9))(json.load(open(f"{R}/cells/{c}.json")))
rR = [rate(f"R-{i}") for i in (1, 2, 3)]; rU = [rate(f"U-{i}") for i in (1, 2, 3)]
base = min(statistics.median(rR), statistics.median(rU))
lam = frac * base
m = common_parents(seed, max_rate=1.0, seconds=2600)   # a unit-rate H2 stream, scaled by 1/lam
t = [a / lam for a, _ in m][:2000]
assert len(t) == 2000
open(out, "w").write("\n".join(f"{x:.9f}" for x in t) + "\n")
print(json.dumps({"base_req_per_s": base, "frac": frac, "rate": lam, "seed": seed, "span_s": t[-1]}))
PY
}

case ${1:-} in
  prep) prep ;;
  check) check ;;
  bridge) bridge ;;
  cells) shift; for spec in "$@"; do IFS=, read -r -a a <<< "$spec"; cell "${a[@]}"; done ;;
  openloop)
    for spec in "0.60:31041" "0.85:31042"; do
      f=${spec%%:*}; sd=${spec##*:}
      arrivals "$f" "$sd" "$W/arr-$f.txt" | tee "$R/arrivals-$f.json"
      for a in R U; do cell "open-$a-$f" 2906 "$a" 4 Q3 confirm --arrivals "$W/arr-$f.txt"; done
    done ;;
  *) echo "usage: $0 prep|check|bridge|cells SPEC...|openloop"; exit 2 ;;
esac
