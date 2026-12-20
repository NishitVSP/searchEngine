"""E6b (CRAWL.md section 5): fetch up to CAP HTML pages of hosts drawn in proportion to their size.

usage: python cc_hosts.py CRAWL PART DRAWS CAP OUT.warc.gz > hosts.json

PART is a 1-based index into the crawl's `subset=warc` index files (sorted by host). DRAWS random
captures pick their hosts; up to CAP HTML captures of each host are fetched by byte range from the
WARC files and written as one gzip-member WARC file, grouped by host.
"""

import concurrent.futures as cf
import gzip
import json
import random
import sys
import time
import urllib.request

import pyarrow.compute as pc
import pyarrow.parquet as pq

BASE = "https://data.commoncrawl.org/"
UA = {"User-Agent": "searchengine-research/0.1 (cost study; byte-range reads)"}


def get(url, rng=None, tries=8, pause=0.0):
    for i in range(tries):
        time.sleep(pause)
        try:
            h = dict(UA)
            if rng:
                h["Range"] = rng
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(min(60, 2 ** i))


def main(crawl, part, draws, cap, out):
    paths = gzip.decompress(get(f"{BASE}crawl-data/{crawl}/cc-index-table.paths.gz")).decode().split()
    path = [p for p in paths if "/subset=warc/" in p][part - 1]
    local = "index-part.parquet"
    with open(local, "wb") as f:
        f.write(get(BASE + path))
    cols = ["url_host_name", "warc_filename", "warc_record_offset", "warc_record_length", "content_mime_detected"]
    t = pq.read_table(local, columns=cols)
    mime = t.column("content_mime_detected")
    t = t.filter(pc.or_(pc.equal(mime, "text/html"), pc.equal(mime, "application/xhtml+xml")))
    host = t.column("url_host_name").to_pylist()
    rng = random.Random(6)
    drawn = {}
    for i in rng.sample(range(len(host)), draws):
        drawn[host[i]] = drawn.get(host[i], 0) + 1
    rows = {}
    for i, h in enumerate(host):
        if h in drawn:
            rows.setdefault(h, []).append(i)
    jobs = []
    for h in sorted(rows):
        idx = rows[h] if len(rows[h]) <= cap else sorted(rng.sample(rows[h], cap))
        jobs += [(h, i) for i in idx]
    fn, off, ln = (t.column(c).to_pylist() for c in ("warc_filename", "warc_record_offset", "warc_record_length"))

    # Common Crawl's server refuses bursts (403), so: two connections, a pause before each request,
    # and a record that still fails after retries is skipped and counted.
    def fetch(job):
        _, i = job
        try:
            return get(BASE + fn[i], f"bytes={off[i]}-{off[i] + ln[i] - 1}", tries=6, pause=0.2)
        except Exception:
            return None

    failed = 0
    with open(out, "wb") as f, cf.ThreadPoolExecutor(2) as ex:
        for k, blob in enumerate(ex.map(fetch, jobs)):
            if blob is None:
                failed += 1
                if failed > 50 and failed > 0.2 * (k + 1):
                    raise SystemExit(f"too many failed fetches: {failed} of {k + 1}")
            else:
                f.write(blob)
    print(json.dumps({
        "index_file": path, "html_captures_in_part": len(host), "draws": draws, "hosts": len(rows),
        "host_draws": drawn, "host_captures_in_part": {h: len(v) for h, v in rows.items()},
        "fetched": len(jobs) - failed, "failed": failed, "cap": cap,
    }, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
