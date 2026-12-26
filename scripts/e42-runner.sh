#!/usr/bin/env bash
# E42 (27A, REGISTRY-27A.md), runner A: first-wave champion nomination on the merged 104.9M-page shard.
#   e42-runner.sh prep | check | pilot | select | confirm
# Reuses the 26A preparation (e38-runner.sh prep = e31 prep + generation stamp + the E38 load cohort) and e31-runner.sh
# cells (fresh memory group per cell, cache dropped first). Cohorts are frozen in prep: pilot = the first 300 of the
# 1,000 measured ordinals, primary = the other 700, confirmation = the E38 2,000-request load manifest.
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
I=${I:-$HOME/m}
W=${W:-$HOME/w}
mkdir -p "$R/cells" "$R/fincore"
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }
MAN="$I/rc40-64.manifest.json"

prep() {
  bash scripts/e38-runner.sh prep
  python3 - "$W" "$R" <<'PY'
import hashlib, json, re, sys
W, R = sys.argv[1], sys.argv[2]
norm = lambda t: re.sub(r"\s+", " ", t.strip().lower())
read = lambda n: [l.rstrip("\n").split("\t", 1) for l in open(f"{W}/{n}.tsv", encoding="utf-8")]
measure, warm, load, cwarm = read("measure"), read("warm"), read("load"), read("cwarm")
pilot, primary = measure[:300], measure[300:]
assert len(measure) == 1000 and len(pilot) == 300 and len(primary) == 700 and len(load) == 2000, "cohort sizes"
ids = lambda s: {q for q, _ in s}
txt = lambda s: {norm(t) for _, t in s}
checks = {"pilot_primary_ids": len(ids(pilot) & ids(primary)), "pilot_primary_text": len(txt(pilot) & txt(primary)),
          "measure_warm_ids": len(ids(measure) & ids(warm)), "measure_warm_text": len(txt(measure) & txt(warm)),
          "load_cwarm_ids": len(ids(load) & ids(cwarm)), "load_cwarm_text": len(txt(load) & txt(cwarm)),
          "measure_load_ids": len(ids(measure) & ids(load)), "measure_load_text": len(txt(measure) & txt(load))}
assert all(v == 0 for k, v in checks.items() if not k.startswith("measure_load")), checks
for n, s in (("pilot", pilot), ("primary", primary)):
    with open(f"{W}/{n}.tsv", "w", encoding="utf-8") as f:
        for q, t in s:
            f.write(f"{q}\t{t}\n")
h = lambda n: hashlib.sha256(open(f"{W}/{n}.tsv", "rb").read()).hexdigest()
json.dump({"sizes": {"pilot": 300, "primary": 700, "load": 2000, "warm": len(warm), "cwarm": len(cwarm)}, "collisions": checks,
           "sha256": {n: h(n) for n in ("measure", "pilot", "primary", "load", "warm", "cwarm")}},
          open(f"{R}/cohorts.json", "w"), indent=1)
print(open(f"{R}/cohorts.json").read())
PY
  /usr/bin/time -f "%e %U %S %M" -o "$R/time-sidecar.txt" $SE e40-sidecar --index "$I" --ranges 64 | tee "$R/sidecar.json"
  $SE e42-manifest --index "$I" | tee "$R/champion-manifest-write.json"
  $SE e42-manifest --index "$I" --verify | tee "$R/champion-manifest-verify.json"
  cp "$MAN" "$R/champion-manifest.json"
  log "prep done"
}

check() {   # oracle once per request and route, every implementation compared in the same pass (not timed)
  for b in Q3 Q; do
    $SE e42-check --index "$I" --queries "$W/measure.tsv" --route "$W/q.route" --budgets "$W/budgets-E21-$b.tsv" \
      --manifest "$I/e31-manifest.json" | tee "$R/e42-check-$b.json"
  done
  python3 - "$R" <<'PY'
import json, sys
R = sys.argv[1]
bad = {b: d for b in ("Q3", "Q") for d in [json.load(open(f"{R}/e42-check-{b}.json"))] if any(d["different"].values()) or d["legacy_ext_or_caps_mismatch"]}
if bad:
    print("E42 oracle differences: no timing", bad); sys.exit(3)
print("E42 oracle check: 0 differences on both routes")
PY
  log "check passed"
}

fin() {  # page-cache residency of the three files after a cell (fincore; residency is not physical traffic)
  { for f in rc40-64.bin docs.bin postings.bin; do echo "$f $(fincore --bytes --noheadings --output RES "$I/$f" 2>/dev/null || echo NA)"; done; } > "$R/fincore/$1.txt"
}

arm_spec() {   # NAME CAP ROUTE COHORT ARM -> e31-runner cell spec
  local name=$1 cap=$2 bud=$3 coh=$4 arm=$5
  case $arm in
    U) echo "$name,$cap,U,4,$bud,$coh" ;;
    legacy|defer) echo "$name,$cap,E,4,$bud,$coh,--nomination,$arm,--champion-manifest,$MAN" ;;
    stream-normal) echo "$name,$cap,E,4,$bud,$coh,--nomination,stream,--champion-io,normal,--champion-manifest,$MAN" ;;
    stream-random) echo "$name,$cap,E,4,$bud,$coh,--nomination,stream,--champion-io,random,--champion-manifest,$MAN" ;;
    stream-pread-random) echo "$name,$cap,E,4,$bud,$coh,--nomination,stream,--champion-io,pread-random,--champion-manifest,$MAN" ;;
    *) echo "bad arm $arm" >&2; exit 2 ;;
  esac
}

run() { bash scripts/e31-runner.sh cells "$(arm_spec "$@")"; fin "$1"; }

pilot() {
  local arms=(U legacy defer stream-normal stream-random stream-pread-random)
  for b in Q3 Q; do
    for a in "${arms[@]}"; do run "P-$b-r1-$a" 2906 $b pilot $a; done
    for ((i=${#arms[@]}-1; i>=0; i--)); do run "P-$b-r2-${arms[$i]}" 2906 $b pilot "${arms[$i]}"; done
  done
  log "pilot done"
}

select_() {
  python3 python/e42_account.py select "$R" | tee "$R/selection.json"
  log "selection: $(python3 -c "import json; print(json.load(open('$R/selection.json'))['chosen'])")"
}

confirm() {
  local T; T=$(python3 -c "import json; print(json.load(open('$R/selection.json'))['chosen'])")
  # Q+3: UT TU UT TU UT; Q: the reverse
  local i=1
  for o in UT TU UT TU UT; do
    for x in $(echo $o | grep -o .); do [ $x = U ] && run "C-Q3-p$i-U" 2906 Q3 primary U || run "C-Q3-p$i-T" 2906 Q3 primary "$T"; done
    i=$((i+1))
  done
  i=1
  for o in TU UT TU UT TU; do
    for x in $(echo $o | grep -o .); do [ $x = U ] && run "C-Q-p$i-U" 2906 Q primary U || run "C-Q-p$i-T" 2906 Q primary "$T"; done
    i=$((i+1))
  done
  i=1
  for o in UT TU; do
    for x in $(echo $o | grep -o .); do [ $x = U ] && run "C2615-p$i-U" 2615 Q3 primary U || run "C2615-p$i-T" 2615 Q3 primary "$T"; done
    i=$((i+1))
  done
  i=1
  for o in UT TU; do
    for x in $(echo $o | grep -o .); do [ $x = U ] && run "CL-p$i-U" 2906 Q3 load U || run "CL-p$i-T" 2906 Q3 load "$T"; done
    i=$((i+1))
  done
  log "confirm done"
}

case ${1:-} in
  prep) prep ;;
  check) check ;;
  pilot) pilot ;;
  select) select_ ;;
  confirm) confirm ;;
  *) echo "usage: $0 prep|check|pilot|select|confirm"; exit 2 ;;
esac
