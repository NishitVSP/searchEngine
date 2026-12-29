"""E7f on free GitHub runners: MS MARCO v2 passages split by the tar's 70 files, one group per runner.

usage:
  e7f_runner.py members URL OUT.json
      the tar's members (name, data offset, size) from their 512-byte headers, by HTTP range requests
  e7f_runner.py shard URL MEMBERS.json FIRST COUNT TOPICS_DIR OUT_DIR SIZES...
      fetch members FIRST..FIRST+COUNT-1 by range, write OUT_DIR/part.jsonl.zst (every passage, ids packed
      as in e7_v2.py) and OUT_DIR/sub-<N>.jsonl.zst for each N: the judged passages of this part plus each
      other passage with probability (N - judged) / (138,364,198 - judged), so the parts add up to about N
"""

import gzip
import json
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e7_v2  # noqa: E402


def fetch(url, start, length):
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + length - 1}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def members(url, out):
    rows, off = [], 0
    while True:
        h = fetch(url, off, 512)
        if h == b"\0" * 512:
            break
        ti = tarfile.TarInfo.frombuf(h, "utf-8", "surrogateescape")
        assert ti.type in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE), (ti.name, ti.type)
        if ti.isfile():
            rows.append({"name": ti.name, "offset": off + 512, "size": ti.size})
        off += 512 + (ti.size + 511) // 512 * 512
    Path(out).write_text(json.dumps(rows, indent=1))
    print(f"{len(rows)} members, {off:,} bytes", flush=True)


def shard(url, members_json, first, count, topics, out, sizes):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ms = json.loads(Path(members_json).read_text())[first:first + count]
    # A full-corpus rebuild requires no judgments. Only sampled subsets need them.
    j = e7_v2.judged(topics) if sizes else set()
    probs = {n: (n - len(j)) / (e7_v2.TOTAL - len(j)) for n in sizes}
    rng = np.random.default_rng(17 + first)
    full, ff = e7_v2.zwriter(out / "part.jsonl.zst")
    subs = {n: e7_v2.zwriter(out / f"sub-{n}.jsonl.zst") for n in sizes}
    counts = {"part": 0, **{n: 0 for n in sizes}}
    for m in ms:
        curl = subprocess.Popen(["curl", "-sS", "--retry", "5", "-r", f"{m['offset']}-{m['offset'] + m['size'] - 1}", url],
                                stdout=subprocess.PIPE)
        for line in gzip.open(curl.stdout, "rt", encoding="utf-8"):
            d = json.loads(line)
            x = e7_v2.pack(d["pid"])
            rec = (json.dumps({"id": x, "text": d["passage"]}, ensure_ascii=False) + "\n").encode()
            full.stdin.write(rec)
            counts["part"] += 1
            r = rng.random()
            for n in sizes:
                if x in j or r < probs[n]:
                    subs[n][0].stdin.write(rec)
                    counts[n] += 1
        assert curl.wait() == 0, m["name"]
        print(f"{m['name']}: {counts}", flush=True)
    for z, f in [(full, ff), *subs.values()]:
        z.stdin.close()
        z.wait()
        f.close()
    (out / "counts.json").write_text(json.dumps({str(k): v for k, v in counts.items()}))


if __name__ == "__main__":
    if sys.argv[1] == "members":
        members(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "shard":
        shard(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7],
              [int(x) for x in sys.argv[8:]])
    else:
        sys.exit(__doc__)
