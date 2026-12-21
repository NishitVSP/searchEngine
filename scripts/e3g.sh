#!/usr/bin/env bash
# E3g (ROUTING.md): cost of a disk read on the laptop's local SSD. The MS MARCO bisected index is
# searched with the process capped (systemd-run --user, cgroup v2) at 64 MB + 47/27/13% of the index.
#   bash scripts/e3g.sh OUT_DIR
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f "$HOME/.cargo/env" ]; then . "$HOME/.cargo/env"; fi
export DATA="${DATA:-$HOME/se-data}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/se-target}"
OUT=$1; mkdir -p "$OUT"
cargo build --release -q -p se
SE="$CARGO_TARGET_DIR/release/se"
IDX="$DATA/idx/p2-mm-bp"
Q="$DATA/msmarco/dev.tsv"
S=$(du -sb "$IDX" | cut -f1)
evict() { python3 -c '
import os, sys
for f in os.listdir(sys.argv[1]):
    fd = os.open(os.path.join(sys.argv[1], f), os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)' "$IDX"; }
run() {  # name, cap in bytes (0 = none)
  evict
  local cmd="$SE search --index $IDX --queries $Q --threads 4 --k 10 > /dev/null; /usr/bin/time -v $SE search --index $IDX --queries $Q --threads 4 --k 10 > $OUT/$1.json 2> $OUT/$1.time"
  if [ "$2" = 0 ]; then bash -c "$cmd"; else systemd-run --user --scope --quiet -p MemoryMax="$2" -p MemorySwapMax=0 bash -c "$cmd"; fi
  echo "$(date -u +%T) $1 done" | tee -a "$OUT/stages.log"
}
run none 0
for p in 47 27 13; do run "cap$p" $(( 67108864 + S * p / 100 )); done
python3 - "$OUT" <<'PY' | tee "$OUT/summary.md"
import json, sys, re
from pathlib import Path
d = Path(sys.argv[1]); n = 6980 * 2
rows = {}
for name in ("none", "cap47", "cap27", "cap13"):
    j = json.loads((d / f"{name}.json").read_text()); t = (d / f"{name}.time").read_text()
    mf = int(re.search(r"Major .*?: (\d+)", t).group(1))
    rows[name] = {"mean_ms": j["mean_ms"], "faults_per_query": mf / n, "throughput_qps": j["throughput_qps"]}
base = rows["none"]
print("| Run | Mean ms | Disk reads per query | Extra ms per extra read | Latency vs none |\n|---|---:|---:|---:|---:|")
for k, r in rows.items():
    ef = r["faults_per_query"] - base["faults_per_query"]
    per = (r["mean_ms"] - base["mean_ms"]) / ef if ef > 0.5 else float("nan")
    r["ms_per_extra_read"] = per
    print(f"| {k} | {r['mean_ms']:.3f} | {r['faults_per_query']:.2f} | {per:.3f} | {r['mean_ms'] / base['mean_ms']:.3f} |")
(d / "summary.json").write_text(json.dumps(rows, indent=1))
PY
