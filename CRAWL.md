# Phase 6: crawler measurements

The cost model's crawl lines rest on five inputs that are still assumptions: bytes per fetch, extra fetches per indexed page, outlinks per page, link text per page, and the link-sorting rate. The crawlers are also priced by bandwidth alone, which holds only if one core can parse pages faster than the network delivers them. E6a measures all six from Common Crawl's public files, without crawling anyone.

## 1. What the cost model needs

| Input | Base | Swing over its range | Where it comes from now |
|---|---:|---:|---|
| `fetch_bytes`, compressed HTML + headers per fetch | 43,000 | $1.3k | assumed |
| `fetch_overhead`, fetches per new indexed page | 1.3 | $0.7k | assumed |
| `links_per_page`, outlinks per fetched page | 80 | $0 (sorting stays one server) | assumed |
| `anchor_bytes`, link text per page, compressed | 150 | $0.9k | assumed |
| `link_sort_rate`, link records/s per AX102 | 2M | $0.4k | assumed |
| Parse speed per core | not modeled | - | the crawler line assumes bandwidth is the limit |

At base the fleet fetches 8,359 new pages/s × 1.3 = 10,900 fetches/s on 10 AX42s (8 cores each). For bandwidth to stay the limit, one core must parse at least 136 pages/s.

## 2. E6a: replaying Common Crawl (CC-MAIN-2026-51, December 2026)

- **Bytes per fetch.** Common Crawl stores each page decoded, with the wire encoding kept in `X-Crawler-Content-Encoding`. A fetch is counted as its HTTP headers plus the payload as sent: raw when the server did not compress, else gzip level 6 of the raw payload (brotli and zstd send less, so this leans high).
- **Extra fetches.** Row counts of the crawl's own index: successful captures (`warc`), redirects and errors (`crawldiagnostics`), and `robotstxt` fetches. Exact duplicates (same payload digest) within each WARC file come on top, since a duplicate is fetched but not indexed. Files are written per fetch task, so a file holds many pages of the same hosts; duplicates across files are missed, so this share is a lower bound.
- **Links and link text.** Every `<a href>` and `<area href>` in an HTML page, resolved against the page URL. Self-links, fragments, `javascript:` and `mailto:` are dropped. Per page: links, unique targets, the share pointing to another host, and the text of each unique (target, text) pair.
  - Link text is compressed with zstd level 3 over the file's anchors sorted by target, which is how the link-text builder stores them.
  - Repeated menu links across a site's pages collapse further in the real builder. The per-page figure here only dedups within a page, so it leans high.
- **URLs discovered per page (law C3).** Unique link targets in a file divided by its pages.
- **Parse speed.** One core, single thread, on a free GitHub runner. Timed separately:
  - reading: gunzip and WARC/HTTP parsing;
  - HTML: tokenizing ([lol_html](https://github.com/cloudflare/lol-html)), links, URL resolution, visible text and a 64-bit SimHash.
  - The HTML step stands in for a live crawler's work per page. TLS and decompressing the response are not included; the reading step is a rough stand-in for the latter.
- **Link sorting.** An in-memory parallel sort of 16-byte link records (target hash, source page, text offset) on the runner's 4 vCPUs.
- **Sample:** 16 WARC files drawn with a fixed seed from the crawl's 100,000 (about 0.5M pages), one per free runner, plus a job that reads the index's parquet footers.

## 3. Predictions (fixed 20 Dec 2026, before the run)

| Prediction | Value | Basis |
|---|---|---|
| Bytes per successful fetch, mean | 20,000-40,000 | HTTP Archive: median HTML transfer 34 KB on home pages (p75 77 KB); inner pages are smaller |
| HTML share of successful fetches | 90-99% | |
| Fetches per successful capture, from the index (warc + crawldiagnostics + robotstxt over warc) | 1.25-1.7 | |
| Exact duplicates within a file, share of HTML pages | 0.5-5% | |
| Unique link targets per HTML page, mean | 60-140 | Common Crawl reports 500B+ links over 3B captures, but that counts every link type |
| Share of those on another host | 15-35% | |
| Link text per page, raw (unique target + text pairs) | 800-2,500 bytes | |
| Link text per page, zstd | 200-800 bytes | |
| URLs discovered per page within a file | 3-15 | Common Crawl: 25B unique URLs from 3B captures in a month |
| HTML step on one runner core | 200-800 pages/s | |
| Link sort on a 4-vCPU runner | ≥ 20M records/s | |

A 1,500-page smoke test of the tool ran on the laptop after this table was written and before it was committed; the table was not changed.

**Decision rule, fixed now:**
- `fetch_bytes`, `links_per_page`, `anchor_bytes` and `link_sort_rate` (scaled from 4 vCPUs to 16 cores at 2x, not 4x) take the measured values.
- `fetch_overhead` becomes the index ratio × 1/(1 - duplicate share).
- The crawler line gets a CPU bound: crawlers = max(by bandwidth, by cores at the measured HTML-step speed with 50% headroom). If the HTML step is below 136 pages/s per core, CPU sets the crawler count.
