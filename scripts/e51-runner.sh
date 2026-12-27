#!/usr/bin/env bash
# E51 (27B, REGISTRY-27B.md) runner B, evidence-only: physical reads of the final evidence fetch (the 20 E13h 240-token
# prefix stores, retained copies of run 51557427656) on the archived E24 Q+C2 trace (requests-q.tsv.gz, global page
# ids in E13h's merge order). The mixed index + evidence job was not run (peak storage of index parts + merged shard
# + stores is not established on one standard runner); these are proxies, not the all-in disk requirement.
#   e51-runner.sh prep | check | cells
# Shapes from the identical multiset: depth 160 (original rows), batches of 8 (each row split in order), singletons.
# Parents 1-200 warm up, 201-1,000 are measured. Every cell: fresh memory group (2,906 MiB, swap 0; singletons also at
# 512 MiB) after drop_caches; leaf-device io.stat snapshots after the warm-up and after settlement.
set -euo pipefail
SE=${SE:-$PWD/target/release/se}
R=${R:-$PWD/results}
P=${P:-/home/runner/pfx}
W=${W:-$HOME/w51}
mkdir -p "$R/cells" "$W"
log() { echo "$(date -u +%T) $*" | tee -a "$R/stages.log"; }

prep() {
  { lscpu; echo; free -b; echo; uname -a; df -h / /mnt 2>/dev/null; lsblk -o NAME,SIZE,TYPE,ROTA,MODEL 2>/dev/null || true
    cat /sys/block/*/queue/read_ahead_kb 2>/dev/null || true; cat /sys/fs/cgroup/cgroup.controllers; git rev-parse HEAD; } > "$R/machine.txt" 2>&1
  python3 python/e24_store.py manifest runs/phase24-dec/store/run1/order.txt "$P" "$W/copy" "$W/manifest.json"
  python3 - "$W/manifest.json" runs/phase24-dec/store/run1/digests.tsv runs/phase24-dec/store/run1/pages.json "$SE" "$R/stores.json" <<'PY'
import hashlib, json, subprocess, sys
m = json.load(open(sys.argv[1]))
want = {l.split("\t")[1]: l.split("\t")[2] for l in open(sys.argv[2])}
pages_want = json.load(open(sys.argv[3]))
rows, ok = [], True
for s in m["stores"]:
    h = hashlib.sha256()
    with open(s["path"], "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    pages = json.loads(subprocess.check_output([sys.argv[4], "prefix-stats", "--store", s["path"]]))["pages"]
    same = h.hexdigest() == want[s["name"]] and pages == pages_want[s["id"]]
    ok &= same
    rows.append({"id": s["id"], "name": s["name"], "pages": pages, "sha256_matches_e24": h.hexdigest() == want[s["name"]],
                 "pages_match_e24": pages == pages_want[s["id"]]})
json.dump({"stores": rows, "all_match": ok, "total_pages": sum(r["pages"] for r in rows)}, open(sys.argv[5], "w"), indent=1)
print(json.dumps({"all_match": ok, "total_pages": sum(r["pages"] for r in rows)}))
assert ok, "stores do not match the E24 generation"
PY
  python3 - runs/phase24-dec/store/requests-q.tsv.gz "$W" "$R/stores.json" "$R/trace.json" <<'PY'
import gzip, json, sys
src, W, st, out = sys.argv[1:5]
total = json.load(open(st))["total_pages"]
rows = [l.rstrip("\n").split("\t") for l in gzip.open(src, "rt")]
assert len(rows) == 1000, len(rows)
ids = [[int(x) for x in r[1].split()] for r in rows]
assert all(0 <= d < total for v in ids for d in v), "page id outside the generation"
def write(name, part):
    with open(f"{W}/{name}.tsv", "w") as f:
        for k, (q, v) in enumerate(part):
            f.write(f"{q}\t{' '.join(map(str, v))}\n")
for tag, sl in (("warm", slice(0, 200)), ("meas", slice(200, 1000))):
    par = list(zip([r[0] for r in rows[sl]], ids[sl]))
    write(f"{tag}-160", par)
    write(f"{tag}-8", [(f"{q}#{j}", v[j:j + 8]) for q, v in par for j in range(0, len(v), 8)])
    write(f"{tag}-1", [(f"{q}#{j}", [d]) for q, v in par for j, d in enumerate(v)])
meas = ids[200:1000]
json.dump({"parents": 1000, "warm": 200, "measured": 800, "measured_page_fetches": sum(len(v) for v in meas),
           "measured_distinct_pages": len({d for v in meas for d in v}), "per_parent": sorted({len(v) for v in ids})},
          open(out, "w"), indent=1)
print(open(out).read())
PY
  log "e51 prep done"
}

check() {   # untimed: decode and order check of every shape against the monolithic stores
  for s in 160 8 1; do
    $SE e24-fetch --manifest "$W/manifest.json" --requests "$W/meas-$s.tsv" --control --verify --out "$R/check-$s.json" > /dev/null
    log "check $s: $(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['checked'], 'checked,', d['mismatches'], 'mismatches,', d['pages'], 'pages,', d['requests'], 'requests')" "$R/check-$s.json")"
  done
}

cell() {   # NAME CAP SHAPE
  local name=$1 cap=$2 s=$3
  local sh="$R/cells/$name.sh"
  {
    echo "set -euo pipefail"
    echo 'CG=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)'
    echo "{ echo max \$(cat \$CG/memory.max); echo swapmax \$(cat \$CG/memory.swap.max 2>/dev/null); } > $R/cells/$name.cg"
    echo "$SE e24-fetch --manifest $W/manifest.json --requests $W/warm-$s.tsv --control --out $R/cells/$name.warm.json > /dev/null"
    echo "sleep 1; cat \$CG/io.stat > $R/cells/$name.io0; cat \$CG/cpu.stat > $R/cells/$name.cpu0; cat /proc/diskstats > $R/cells/$name.ds0"
    echo "/usr/bin/time -f '%e %U %S %F %R %M' -o $R/cells/$name.time $SE e24-fetch --manifest $W/manifest.json --requests $W/meas-$s.tsv --control --out $R/cells/$name.json > /dev/null"
    echo "sleep 1; cat \$CG/io.stat > $R/cells/$name.io1; cat \$CG/cpu.stat > $R/cells/$name.cpu1; cat /proc/diskstats > $R/cells/$name.ds1; cat \$CG/memory.peak > $R/cells/$name.mempeak 2>/dev/null || true; cat \$CG/memory.events > $R/cells/$name.memevents"
  } > "$sh"
  sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
  local t0=$SECONDS
  sudo systemd-run --scope --quiet -p MemoryMax=${cap}M -p MemorySwapMax=0 --uid="$(id -u)" --gid="$(id -g)" \
    --setenv=PATH="$PATH" bash "$sh" || { log "cell $name FAILED"; echo "$name" >> "$R/failed-cells.txt"; return 0; }
  log "cell $name done in $((SECONDS - t0)) s"
}

cells() {   # three cyclic rotations of (160, 8, 1) at 2,906 MiB, each followed by the 512 MiB singleton sensitivity
  local rot=1
  for order in "160 8 1" "8 1 160" "1 160 8"; do
    for s in $order; do cell "B$s-r$rot" 2906 "$s"; done
    cell "B1x512-r$rot" 512 1
    rot=$((rot + 1))
  done
  python3 python/e51_account.py "$R" | tee "$R/e51-summary.json"
}

case ${1:-} in
  prep) prep ;;
  check) check ;;
  cells) cells ;;
  *) echo "usage: $0 prep|check|cells"; exit 2 ;;
esac
