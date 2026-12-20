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

## 4. E6a result (measured 20 Dec 2026)

- **What was run:** [run 50557305693](https://github.com/NishitVSP/searchEngine/actions/runs/50557305693), 16 WARC files of CC-MAIN-2026-51 on 16 free runners (AMD EPYC 9V74), plus the index footers of the whole crawl. Took 7 minutes.
- **Results:** [runs/phase6-e6a/summary.md](runs/phase6-e6a/summary.md); per-file JSON in the same folder.

| Measure | Predicted | Measured | Verdict |
|---|---|---|---|
| Bytes per successful fetch, mean | 20,000-40,000 | 50,354 (HTML pages: 41,559; median file 23,972) | Missed |
| HTML share of successful fetches | 90-99% | 98.5% | Met |
| Fetches per successful capture (index) | 1.25-1.7 | 1.218 | Missed |
| Exact duplicates within a file | 0.5-5% | 0.58% | Met |
| Unique link targets per HTML page | 60-140 | 80.0 (121 links with repeats) | Met |
| Share on another host | 15-35% | 13.4% | Missed |
| Link text per page, raw | 800-2,500 | 2,012 | Met |
| Link text per page, zstd | 200-800 | 1,070 | Missed |
| URLs discovered per page within a file | 3-15 | 74.4 | Missed |
| HTML step, one runner core | 200-800 pages/s | 1,661 (1,253-2,160 by file) | Missed |
| Link sort, 4-vCPU runner | ≥ 20M records/s | 68.9M | Met |

**Findings:**
- **Pages are heavier than assumed.** A fetch averages 50 KB on the wire (43 KB assumed), though the median HTML page is 24 KB.
  - Decoded HTML averages 194 KB. A few large pages and PDFs (1.5% of fetches) pull the mean up.
  - Servers compressed 91% of responses: gzip 48%, brotli 33%, zstd 11%. gzip stands in for all three here, so the figure leans high.
- **Extra fetches are fewer than assumed: 1.225 per indexed page (1.3 assumed).**
  - Common Crawl's December index has 2.36B successful captures, 0.43B redirects and errors, and 0.08B robots.txt fetches. In two of the index files, 70% of the redirects and errors are 3xx and 29% 4xx.
  - Exact duplicates add 0.6% within a file. Duplicates across files are not counted.
  - Timeouts and DNS failures are not in the index; the range's high end (1.6) covers them.
- **Outlinks: 80 unique targets per page, exactly the assumed 80.** Only 13% point to another host.
- **Link text is 7x the assumption: 1,070 bytes per page compressed (150 assumed).**
  - Most of it is a site's own menus, repeated on every page. Text from other hosts is 214 bytes raw, about 11% of the total.
  - The builder dedups per target across pages, so this leans high. Keeping only other hosts' text plus one copy of each internal text would bring it near 120. At 120 the bill would be $16,289.
  - The cost model takes the measured 1,070, as the rule says: 218 TB of page and link text per copy, 4 HDD servers instead of 2, and a bigger off-site copy.
- **Parsing is not the bottleneck.** One core tokenizes, extracts and hashes 1,661 pages/s; with reading and gunzip, 1,025.
  - The fleet fetches 10,240 pages/s, which takes 2 crawlers' CPUs at 50% headroom. Bandwidth needs 11, so bandwidth still sets the count.
  - TLS and response decompression are not measured. The CPU range's expensive end (500 pages/s per core) still needs only 6 crawlers' CPUs.
- **Link sorting is far from a limit:** 69M records/s in memory on a runner, against 0.67M/s needed. The line stays one server.
- **The C3 measure was mis-specified.** Unique targets within a file (74 per page) are not new URLs for the crawl's frontier: most are already known from other pages. Common Crawl's own 25B unique URLs per 3B captures is the better frontier figure; measuring it needs a whole crawl's links.
- **Cost model:**
  - Base **$18,355/month** (was $16,169), from link text storage (+$1.7k) and one more crawler.
  - P(< $30k) **84%**, median $24.0k (was 89% and $22.6k).
  - With BM25 alone: $22,760 and 53%.

## 5. E6b: link text after deduplicating within a site (predictions fixed 20 Dec 2026, before the run)

E6a counted each page's link text separately, so a menu repeated on 1,000 pages of a site counted 1,000 times. The link-text builder keeps, for each target page, the distinct texts pointing to it, so a repeated (target, text) pair is stored once. E6a's 16 files cannot show this: they mix hosts (74 of each page's 80 targets are unique within its file).
- **Sample:** one part of the crawl's index (part 150 of 300, about 8M captures, sorted by host). 150 captures are drawn at random, which picks their hosts with probability proportional to size. Up to 50 HTML pages of each such host are fetched by byte range from the WARC files, politely (two connections; a first try with 16 drew 403s from Common Crawl's server, before any result).
- **Measure:** link text bytes per page, with (target, text) pairs deduped over each host's sampled pages, averaged over hosts. Text from other hosts is deduped only within its source host, so repeats across sites still count.
- Capping a host at 50 pages understates the repeats on big sites, so the result leans high.
- **Control:** the same pages with E6a's within-page dedup only.

| Prediction | Value |
|---|---|
| Control, raw link text per page | 1,500-2,500 bytes |
| Deduped within the site, raw | 300-1,000 bytes |
| Deduped within the site, zstd | 150-500 bytes |
| Share of link text left after deduping | 15-50% |

**Decision rule:** `anchor_bytes` takes the deduped zstd value. E6a's 1,070 stays as the range's high end.

## 6. E6b result (measured 20 Dec 2026)

- **What was run:** [run 50562742256](https://github.com/NishitVSP/searchEngine/actions/runs/50562742256), one free runner. 150 draws from index part 150 picked 149 hosts; 7,026 HTML pages were fetched by byte range, with none failing.
- **Results:** [runs/phase6-e6b/summary.md](runs/phase6-e6b/summary.md), dollars in [runs/phase6-e6b/cost.md](runs/phase6-e6b/cost.md).

| Measure (mean over hosts) | Predicted | Measured | Verdict |
|---|---|---|---|
| Control, raw link text per page | 1,500-2,500 | 1,768 | Met |
| Deduped within the site, raw | 300-1,000 | 449 | Met |
| Deduped within the site, zstd | 150-500 | 180 | Met |
| Share left after deduping | 15-50% | 25.4% | Met |

**Findings:**
- **Three quarters of a page's link text repeats elsewhere on its site.** Storing each (target, text) pair once per site keeps 25%: 449 raw bytes per page, 180 compressed.
- **This still leans high.** 87% of the sampled hosts have more than 50 pages in the index part (median 477), and only 50 were read. With all of a site's pages, menus are shared by more pages.
  - Repeats across sites (the same text pointing to the same external page) are not deduped either.
- **Compression alone gets close when anchors are grouped by target.** zstd over the same pages without the dedup gives 222 bytes per page. The builder sorts anchors by target, so either way link text stays small.
- **Cost model:** `anchor_bytes` = 180, range 120-1,070. Page text and link text fit on 2 HDD servers again.
  - Base **$16,339/month** (E6a alone: $18,355). P(< $30k) **87%**, median $23.1k.
  - With BM25 alone: $20,744 and 58%.
