#!/usr/bin/env bash
# 27C E54 (REGISTRY-27C.md): one production cost question per job on the merged 104,938,071-page Stage 5 shard.
#   ARM=I3 (job A: I3 vs R3 at Q+3) or ARM=I0 (job B: I0 vs R3, plus R0/I0 diagnostic pairs after the main checkpoints)
#   e54-runner.sh prep | check | primary | load | qdiag | qload | summary
# Prep reuses e42-runner.sh prep (26A prep, cohorts, sidecar, champion manifest write + full verify), then policy CPU for
# the load cohort and three interleaved stem-analysis pairs per cohort. Every cell: e31-runner.sh (fresh memory group,
# 2,906 MiB, swap 0, dropped caches) followed by e54_account.py validate-cell; a failed validation fails the stage.
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
I=${I:-$HOME/m}
W=${W:-$HOME/w}
MAN="$I/rc40-64.manifest.json"
: "${ARM:?ARM=I3 or ARM=I0}"
: "${MODEL:?absolute path of the frozen 27C refit}"
case "$ARM" in I3) IB=Q3 ;; I0) IB=Q ;; *) echo "ARM must be I3 or I0"; exit 2 ;; esac
mkdir -p "$R/cells" "$R/e54"
export SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }

prep() {
  bash scripts/e42-runner.sh prep
  python3 - "$I" "$MODEL" "$R/e54/meta.json" <<'PY'
import hashlib, json, sys
I, M, out = sys.argv[1:4]
m = json.load(open(f"{I}/meta.json"))
n = m["docs"]
rl = -(-n // 64)
b = open(M, "rb").read()
h = 0xcbf29ce484222325
for x in b:
    h = ((h ^ x) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
res = {"docs": n, "range_len": rl, "ranges": -(-n // rl), "last_range_docs": n - (-(-n // rl) - 1) * rl,
       "model_sha256": hashlib.sha256(b).hexdigest(), "model_fnv64": f"{h:016x}", "model_bytes": len(b)}
assert n == 104938071 and res["ranges"] == 64, res
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res))
PY
  log "e54 prep: policy CPU for the load cohort, stem analysis pairs"
  python3 python/e31_policy.py "$W" "$W/load.tsv" "$R/policy-load.tsv" > "$R/policy-load.json"
  for coh in measure load; do
    $SE e10-analyze --index "$I" --queries "$W/$coh.tsv" --out /dev/null
    for k in 1 2 3; do
      /usr/bin/time -f "%e %U %S" -o "$R/e54/stem-$coh-full-$k.txt" $SE e10-analyze --index "$I" --queries "$W/$coh.tsv" --out /dev/null
      /usr/bin/time -f "%e %U %S" -o "$R/e54/stem-$coh-empty-$k.txt" $SE e10-analyze --index "$I" --queries "$W/empty.tsv" --out /dev/null
    done
  done
  python3 - "$W" "$R/e54/exposure.json" <<'PY'
import json, re, sys
W, out = sys.argv[1:3]
norm = lambda t: " ".join(re.findall(r"[0-9a-z]+", t.casefold()))
read = lambda n: [l.rstrip("\n").split("\t", 1) for l in open(f"{W}/{n}.tsv", encoding="utf-8")]
m, l = read("measure"), read("load")
json.dump({"measure": len(m), "load": len(l), "measure_load_ids": len({q for q, _ in m} & {q for q, _ in l}),
           "measure_load_text": len({norm(t) for _, t in m} & {norm(t) for _, t in l}),
           "source": "msmarco-passage/dev/small (all timing queries are dev queries; no judgment is read here)"}, open(out, "w"), indent=1)
PY
  log "e54 prep done ($ARM)"
}

check() {
  timeout 4500 $SE e48-check --index "$I" --queries "$W/measure.tsv" --route "$W/q.route" --budgets "$W/budgets-E21-$IB.tsv" \
    --ref-budgets "$W/budgets-E21-Q3.tsv" --model "$MODEL" --manifest "$I/e31-manifest.json" --champion-io random --route-impl fast \
    --web 256 --progress "$R/e54/check-progress.json" > "$R/e54/check.json" 2> "$R/e54/check-progress.log"
  python3 - "$R/e54/check.json" "$R/e54/meta.json" <<'PY'
import json, sys
c, m = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
ok = c["clean"] and c["requests"] == 1000 and c["model_fnv64"] == m["model_fnv64"] and c["counters"].get("rows_checked", 0) > 0
print(json.dumps({"clean": c["clean"], "requests": c["requests"], "fast_ms": c["fast_wall_ms_mean"], "web": c["web"]}))
sys.exit(0 if ok else 4)
PY
  log "e54 check passed ($ARM)"
}

cell27c() {   # TAG KIND COHORT
  local tag=$1 kind=$2 cohort=$3 b=Q3 extra=""
  case "$kind" in
    R3) ;;
    R0) b=Q ;;
    I) b=$IB; extra=",--route-model,$MODEL,--champion-io,random,--champion-manifest,$MAN,--route-impl,fast" ;;
    *) return 2 ;;
  esac
  bash scripts/e31-runner.sh cells "$tag,2906,U,4,$b,$cohort$extra"
  python3 python/e54_account.py validate-cell --root "$R" --name "$tag" --cohort "$cohort" --kind "$kind" --budget "$b" \
    --model-fnv "$(python3 -c "import json; print(json.load(open('$R/e54/meta.json'))['model_fnv64'])")"
}

series27c() {   # COHORT REF GROUP ORDER...
  local cohort=$1 ref=$2 group=$3 j=0 order x
  shift 3
  for order in "$@"; do
    j=$((j+1))
    for x in "${order:0:1}" "${order:1:1}"; do
      if [ "$x" = R ]; then cell27c "$ARM-$group-p$j-$ref" "$ref" "$cohort"; else cell27c "$ARM-$group-p$j-I" I "$cohort"; fi
    done
  done
}

case ${1:-} in
  prep) prep ;;
  check) check ;;
  primary) series27c measure R3 primary RI IR RI IR RI; log "primary done" ;;
  load) series27c load R3 load RI IR; log "load done" ;;
  qdiag) [ "$ARM" = I0 ] || exit 0; series27c measure R0 qdiag IR RI; log "qdiag done" ;;
  qload) [ "$ARM" = I0 ] || exit 0; series27c load R0 qload IR RI; log "qload done" ;;
  summary) python3 python/e54_account.py summarize --root "$R" --arm "$ARM" --out "$R/e54/summary.json" ;;
  *) echo "usage: $0 prep|check|primary|load|qdiag|qload|summary"; exit 2 ;;
esac
