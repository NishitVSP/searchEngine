"""E6a (CRAWL.md): fetch counts of a Common Crawl crawl from its index table's parquet footers.

usage: python cc_index.py CC-MAIN-2026-51 > index.json

Each of the 900 index files (300 per subset: warc, crawldiagnostics, robotstxt) is read only at
its footer (two HTTP range requests), which holds its row count. Two crawldiagnostics files are
also read for their fetch_status column, to split redirects from errors.
"""

import collections
import concurrent.futures as cf
import gzip
import io
import json
import struct
import sys
import time
import urllib.request

import pyarrow.parquet as pq

BASE = "https://data.commoncrawl.org/"
UA = {"User-Agent": "searchengine-research/0.1 (cost study; reads index footers only)"}


def get(url, rng=None, tries=6):
    for i in range(tries):
        try:
            h = dict(UA)
            if rng:
                h["Range"] = rng
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def rows(path):
    url = BASE + path
    tail = get(url, "bytes=-8")
    n = struct.unpack("<I", tail[:4])[0]
    footer = get(url, f"bytes=-{n + 8}")
    return pq.read_metadata(io.BytesIO(b"PAR1" + footer)).num_rows


def main(crawl):
    paths = gzip.decompress(get(f"{BASE}crawl-data/{crawl}/cc-index-table.paths.gz")).decode().split()
    by_subset = collections.defaultdict(list)
    for p in paths:
        sub = next(x.split("=", 1)[1] for x in p.split("/") if x.startswith("subset="))
        by_subset[sub].append(p)
    counts = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for sub, ps in by_subset.items():
            counts[sub] = sum(ex.map(rows, ps))
    status = collections.Counter()
    for p in by_subset["crawldiagnostics"][:2]:
        t = pq.read_table(io.BytesIO(get(BASE + p)), columns=["fetch_status"])
        status.update(t.column("fetch_status").to_pylist())
    total = sum(status.values())
    groups = collections.Counter()
    for code, n in status.items():
        groups[f"{code // 100}xx"] += n
    out = {
        "crawl": crawl,
        "files": {k: len(v) for k, v in by_subset.items()},
        "rows": counts,
        "fetches_per_capture": sum(counts.values()) / counts["warc"],
        "crawldiagnostics_status_share_2_files": {k: v / total for k, v in sorted(groups.items())},
        "crawldiagnostics_top_status_2_files": {str(k): v / total for k, v in status.most_common(8)},
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
