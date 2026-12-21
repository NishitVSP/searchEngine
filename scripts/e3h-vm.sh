#!/usr/bin/env bash
# E3h (ROUTING.md), on the Azure VM. `setup`: local NVMe disk, Rust, the engine. `bench`: unzip the
# shard indexes, join them, measure the disk with fio, then time the dev questions uncapped and with
# the search process capped at 8 GB and 4 GB (page cache counts against the cap).
set -euo pipefail
W=/mnt/nvme
case "$1" in
setup)
  sudo apt-get update -q && sudo DEBIAN_FRONTEND=noninteractive apt-get install -yq build-essential pkg-config git unzip time fio
  # the local NVMe disk: the largest whole disk with no partitions and no mount
  dev=$(lsblk -dbpno NAME,SIZE,TYPE | awk '$3=="disk"{print $1, $2}' | while read d s; do
          if [ -z "$(lsblk -no MOUNTPOINT "$d" | tr -d '[:space:]')" ] && [ "$(lsblk -no NAME "$d" | wc -l)" = 1 ]; then echo "$s $d"; fi
        done | sort -n | tail -1 | cut -d' ' -f2)
  echo "local disk: ${dev:-none raw}"; lsblk -o NAME,SIZE,MODEL,MOUNTPOINT
  if [ -n "$dev" ]; then
    sudo mkfs.ext4 -q -F "$dev" && sudo mkdir -p $W && sudo mount "$dev" $W
  else
    # older sizes: the local resource disk is already mounted at /mnt
    mountpoint -q /mnt && sudo mkdir -p $W
  fi
  sudo chown "$USER" $W; df -h $W
  curl -sSf https://sh.rustup.rs | sh -s -- -y -q --profile minimal
  . "$HOME/.cargo/env"
  git clone -q https://github.com/NishitVSP/searchEngine $W/src
  cd $W/src && cargo build --release -q -p se
  echo setup done ;;
bench)
  . "$HOME/.cargo/env"
  SE=$W/src/target/release/se OUT=$W/results
  mkdir -p $OUT
  { lscpu | grep -E "^Model name|^CPU\(s\)|Thread|MHz"; free -g | head -2; df -h $W | tail -1; lsblk -o NAME,SIZE,MODEL; } > $OUT/machine.txt
  cd $W && for z in zips/*.zip; do n=$(basename "$z" .zip); mkdir -p big/$n && unzip -q -o "$z" -d big/$n && rm "$z"; done
  srcs=(); for i in $(seq 0 19); do srcs+=("$W/big/idx-$i"); done
  /usr/bin/time -v $SE merge --index "${srcs[@]}" --out $W/m20 > $OUT/m20-index.json 2> $OUT/merge.time
  rm -rf $W/big
  du -sh $W/m20 > $OUT/index-size.txt
  # the disk alone: 4 KB random reads, one at a time, direct I/O
  fio --name=qd1 --filename=$W/m20/postings.bin --rw=randread --bs=4k --iodepth=1 --direct=1 --ioengine=psync \
      --runtime=30 --time_based --readonly --output-format=json > $OUT/fio-qd1.json
  for cap in none 8G 4G; do
    sync; sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
    prefix=(); [ "$cap" != none ] && prefix=(sudo systemd-run --scope --quiet -p MemoryMax=$cap --uid="$(id -u)" --gid="$(id -g)")
    "${prefix[@]}" bash -c "$SE search --index $W/m20 --queries $W/dev.tsv --threads 4 --k 10 > /dev/null; /usr/bin/time -v $SE search --index $W/m20 --queries $W/dev.tsv --threads 4 --k 10 > $OUT/cap-$cap.json 2> $OUT/cap-$cap.time"
    echo "$cap done"
  done
  python3 - $OUT <<'PY'
import json, re, sys
from pathlib import Path
d = Path(sys.argv[1]); docs = json.loads((d / "m20-index.json").read_text())["docs"]; n = 6980 * 2
f = json.loads((d / "fio-qd1.json").read_text())["jobs"][0]["read"]
out = {"fio_qd1_mean_ms": f["clat_ns"]["mean"] / 1e6, "fio_qd1_iops": f["iops"], "caps": {}}
for cap in ("none", "8G", "4G"):
    j = json.loads((d / f"cap-{cap}.json").read_text()); t = (d / f"cap-{cap}.time").read_text()
    mf = int(re.search(r"Major .*?: (\d+)", t).group(1))
    out["caps"][cap] = {"mean_ms": j["mean_ms"], "ns_per_page": j["mean_ms"] * 1e6 / docs, "throughput_qps": j["throughput_qps"], "faults_per_query": mf / n}
a, b = out["caps"]["none"], out["caps"]["4G"]
out["ms_per_extra_read"] = (b["mean_ms"] - a["mean_ms"]) / max(b["faults_per_query"] - a["faults_per_query"], 1e-9)
print(json.dumps(out, indent=1)); (d / "summary.json").write_text(json.dumps(out, indent=1))
PY
  echo bench done ;;
esac
