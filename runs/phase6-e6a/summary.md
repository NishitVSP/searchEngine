## E6a: Common Crawl replay (16 WARC files, 375,770 fetches, 370,288 HTML pages)

| Measure | Measured | Predicted |
|---|---:|---:|
| Bytes per successful fetch, mean (headers + payload as sent) | 50,354 | 20,000-40,000 |
| HTML pages: bytes on the wire, mean / median of files | 41,559 / 23,972 |  |
| HTML pages: decoded payload, mean | 194,220 |  |
| HTML share of successful fetches | 98.5% | 90-99% |
| Fetches per successful capture (index) | 1.218 | 1.25-1.7 |
| Exact duplicates within a file, share of HTML pages | 0.58% | 0.5-5% |
| Near-duplicates within a file (SimHash ≤ 3 bits) | 1.13% |  |
| Links per HTML page, all / unique targets | 121.1 / 80.0 | 60-140 unique |
| Share of unique targets on another host | 13.4% | 15-35% |
| Link text per page, raw (unique target + text) | 2,012 | 800-2,500 |
| Link text per page, other hosts only, raw | 214 |  |
| Link text per page, zstd | 1,070 | 200-800 |
| URLs discovered per page within a file | 74.4 | 3-15 |
| HTML step, pages/s on one runner core | 1,661 | 200-800 |
| Reading + HTML step, pages/s on one core | 1,025 |  |
| Link sort, records/s on the runner | 68,935,105 (4 threads) | ≥ 20M |

Wire encodings: (with 0.0%, aws-chunked 0.0%, br 32.9%, gzip 47.5%, identity 8.7%, identity, compress 0.0%, none 0.0%, text/htm 0.0%, utf-8 0.0%, zstd 10.8%; truncated 0.23%

Index rows: crawldiagnostics 430,809,803, robotstxt 83,275,495, warc 2,362,232,526
crawldiagnostics status (2 files): 2xx 0.0%, 3xx 70.4%, 4xx 28.6%, 5xx 0.9%

fetch_overhead = 1.218 / (1 - 0.0058) = 1.225
HTML step per file (pages/s): [1306, 2160, 1593, 1860, 1691, 1902, 1617, 1473, 1447, 1319, 1836, 2151, 1941, 2060, 1803, 1253]
