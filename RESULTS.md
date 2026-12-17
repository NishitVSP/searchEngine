# Results

Measured numbers, phase by phase. Each feeds [cost_model.py](cost_model.py) once our own engine produces it.

## Phase 1: our lexical engine (17 Dec 2026)

**Setup:** same laptop as Phase 0 (Intel i5-12450H, 12 threads; WSL2 with 7.7 GB RAM). Our engine `se` ([crates/se](crates/se)):
- **Text processing:** Porter2 stemming and Lucene's English stopwords.
- **Scoring:** BM25F (k1 0.9; body b 0.4; URL field weight 10, b 0.75), stored as 8-bit impacts.
- **Index layout:** SIMD-BP128 blocks of 128 postings with per-block maximum scores.
- **Query algorithm:** block-max MaxScore.
- **Not yet applied:** doc ids are in crawl order (no reordering) and nothing is pruned. Both come in Phase 2.
- **Build:** the indexer writes sorted runs of at most 2 GB, then merges them.

One command reproduces everything: `bash scripts/phase1.sh` → [runs/phase1-20261217-150100/summary.json](runs/phase1-20261217-150100/summary.json).

PISA (commit 180d5a8, 5 Dec 2026) used the same text processing and BM25, SIMD-BP128 blocks, and 64-posting block-max data: [scripts/pisa-baseline.sh](scripts/pisa-baseline.sh).

### Exit criteria

| Criterion | Result |
|---|---|
| nDCG@10 within 1 point of PISA and Anserini on TREC DL | **Met.** DL19 0.506 (PISA 0.505, Anserini 0.506). DL20 0.477 (0.8 points below PISA, 0.3 below Anserini) |
| Demo over 10M pages on the laptop | **Partly met.** Ran at 6M pages: 2.7 ms mean latency, web UI working. 10M is waiting on the download ([below](#demo-at-6m-pages-10m-pending-download)) |

### Quality (MS MARCO passages, BM25 k1 0.9, b 0.4)

| Test | Engine | nDCG@10 | MRR@10 | Recall@1000 |
|---|---|---:|---:|---:|
| TREC DL 2019 | **se** | **0.5057** | 0.7140 | 0.7634 |
| | PISA | 0.5050 | 0.7024 | 0.7647 |
| | Anserini (published) | 0.5058 | | 0.7501 |
| TREC DL 2020 | **se** | **0.4769** | 0.6514 | 0.7867 |
| | PISA | 0.4851 | 0.6800 | 0.7896 |
| | Anserini (published) | 0.4796 | | 0.7863 |
| MS MARCO dev (6,980 queries) | **se** | 0.2305 | **0.1842** | 0.8572 |
| | PISA | 0.2303 | 0.1856 | 0.8604 |
| | Anserini (published) | | 0.1840 | 0.8526 |

Phase 0's untuned Tantivy baseline scored 0.456 and 0.486 nDCG@10.

**Correctness:** 14 tests pass. On 1,000 MS MARCO dev queries, MaxScore and block-max MaxScore return exactly the same top 100 as scoring every page (`se verify`).

### Speed (top-10, one thread)

MS MARCO passages, 8.8M, 6,980 dev queries:

| Engine and algorithm | Mean | p50 | p99 | ns per page |
|---|---:|---:|---:|---:|
| se, MaxScore | **1.81 ms** | 0.86 | 12.61 | **0.205** |
| se, block-max MaxScore | 1.94 ms | 0.96 | 13.24 | 0.220 |
| se, scoring every page | 12.34 ms | 7.57 | 68.61 | 1.395 |
| PISA, MaxScore | 2.39 ms | 1.53 | 11.72 | 0.270 |
| PISA, block-max MaxScore | 3.29 ms | 2.11 | 17.12 | 0.373 |
| PISA, block-max WAND | 2.73 ms | 1.35 | 20.13 | 0.309 |

How the two engines were timed:
- PISA times only the query evaluation. Our times also include parsing the query and looking up its terms.
- Both ran while a dataset download was going on in the background.
- On these short passages, block-max data does not pay for its lookups, in either engine.

1M FineWeb web pages, with the same 6,980 questions:

| | se | Tantivy (Phase 0) |
|---|---:|---:|
| Mean latency | **0.60 ms** | 3.45 ms |
| p99 | 3.91 ms | 17.56 ms |
| ns per page | **0.60** | 3.45 |
| Throughput, 12 threads | 8,634 QPS | 1,560 QPS |
| Navigational hit@1, 249 Tranco homepages | 0.888 | 0.859 |
| Index bytes per page | 415 | 448 |

The URL field weight was tuned on the same 249 navigational queries: weight 2 gives 0.735, weight 5 gives 0.855, weight 10 gives 0.888. A held-out navigational set comes with the crawl in Phase 6.

### Index size and build

| Corpus | Postings per page | Bytes per page | By component | Build, 12 threads | Peak memory |
|---|---:|---:|---|---|---:|
| FineWeb 1M | 199 | **415** | doc ids 197 (7.9 bits each), impacts 152 (6.1 bits each), block tables 33, term dictionary 25, doc table 8 | 9,445 pages/s | 2.4 GB |
| MS MARCO 8.8M | 30 | 76 | doc ids 40, impacts 24, block tables 3.5, dictionary 1.3, doc table 8 | 80,926 pages/s | 1.8 GB |
| PISA, MS MARCO | | 80 | postings 51, block-max data 12, lexicons 17 | 1,125 s in total (we take 109 s); its parser had to be limited to 4 threads to fit in memory | |

Plan budget (section 3 of [PLAN.md](PLAN.md)): doc ids 98 bytes and impacts 56 bytes per page, after recursive graph bisection (4.34 bits per id) and pruning. Today's 415 bytes is with neither applied. Phase 2 does both.

### Text store bake-off

1M FineWeb pages, 3,148 bytes of text and URL per page on average. Every 20th page compressed on its own and read back at random:

| Codec | Dictionary | Bytes per page | Ratio | Compress, MB/s per core | Decode, µs per page |
|---|---:|---:|---:|---:|---:|
| gzip level 6 (baseline) | none | 1,471 | 2.12 | 22.7 | 19.7 |
| zstd level 3 | none | 1,496 | 2.08 | 73.4 | 6.1 |
| zstd level 19 | none | 1,436 | 2.17 | 2.7 | 6.0 |
| zstd level 3 | 1 MB trained | 1,235 | 2.52 | 63.3 | 6.9 |
| **zstd level 9** | **1 MB trained** | **1,099** | **2.84** | **8.7** | **5.9** |
| zstd level 19 | 1 MB trained | 1,025 | 3.04 | 0.6 | 5.2 |
| zstd level 19 | 4 MB trained | 998 | 3.12 | 0.2 | 8.5 |
| zstd level 9 | 56 MB sampled raw | 1,128 | 2.76 | 3.2 | 16.0 |
| RLZ | 14 MB sampled | 1,295 | 2.41 | 0.2 | 37.2 |
| RLZ | 56 MB sampled | 1,186 | 2.63 | 0.1 | 16.2 |

**Pick: zstd level 9 with a 1 MB trained dictionary.** The whole 1M-page store measures 1,115 bytes per page and builds in 67 s.
- At 100B pages the crawl brings in about 26 MB/s of text, which this compresses on 3 cores.
- RLZ lost on size, speed and decode time. Our RLZ stores positions at a fixed width and needs a suffix-array search per page; the RLZ papers (N01) entropy-coded positions, so they were not directly comparable.
- The plan had assumed 3,100 bytes per page before Phase 1, and an RLZ estimate of 2.0 KB.

### What this means for the cost claim

Phase 1 replaces three inputs of [cost_model.py](cost_model.py) with measurements:

| Input | Was | Now | Effect |
|---|---:|---:|---|
| Text bytes per page | 3,100 | 1,115 | −$3.6k |
| ns per page scored | 0.2 (assumed) | 0.60 (1M web pages) | The index fleet becomes CPU-bound: 38 AX102 instead of 22, +$5.9k |
| Index bytes per page | 300 (budget) | 415 (unpruned) | None while CPU-bound: 38 servers have more than enough disk |

**Base: $23,884/month, still under $30k.** The margin is thinner:

| | Before Phase 1 | Now |
|---|---:|---:|
| CPU time per query, base (fraction scored × pages × ns per page) | 1.0 core-s | 3.0 core-s |
| CPU time per query at break-even | 3.5 core-s | 4.3 core-s (0.86 ns per page at 5% scored, or 7.2% scored at 0.60 ns) |
| Queries/s at break-even | 352 | 144 |
| Hardware price rise at break-even | 1.39x | 1.26x |
| P(under $30k), sampling all ranges | 55% | **29%** |

| Scenario | P(under $30k) | Median | 90th percentile |
|---|---:|---:|---:|
| Phase 1 as measured | 29% | $36.0k | $56.2k |
| The learned router halves the fraction scored (AI-2, Phase 5) | 78% | $25.5k | $34.4k |
| ...and time per page halves | 98% | $23.0k | $27.1k |

**CPU time per query is now the risk that decides the claim, as Phase 0 warned.** Three things should lower the 0.60 ns, and each is measured next:
- **Shard size.** It was measured on a 1M-page index; a production shard holds about 100 times more. The top-k threshold rises with more pages, so pruning skips more: the 10M demo and the Phase 2 ladder measure this.
- **Server CPU.** The laptop core is slower than the Ryzen cores in an AX102 (Phase 3).
- **Doc-id reordering** (Phase 2). Published results show it speeds up pruning.

The fraction scored per query falls only through the router (Phase 5) and the per-query work budget (Phase 2).

### Demo at 6M pages (10M pending download)

`PAGES=6000000 bash scripts/demo.sh` → [runs/demo-6000000-20261217-154659](runs/demo-6000000-20261217-154659). It took 25 minutes end to end on the laptop, starting from parquet files: conversion, index, text store, measurements, then the web UI at http://localhost:8080.

**Why 6M and not 10M:** the download slowed from 4.5 MB/s to 0.66 MB/s and stalled twice, so only 6 of the 10 FineWeb files arrived. `bash scripts/demo.sh` runs the full 10M once the files are downloaded. Nothing in the engine changes at 10M: it already handled 6M pages in 9 sorted runs.

| | 1M pages | 6M pages |
|---|---:|---:|
| Index bytes per page | 415 | **397** (2.38 GB) |
| Text store bytes per page | 1,115 | 1,110 |
| Build, pages/s on 12 threads | 9,445 | 9,695 |
| Mean latency, top 10, MS MARCO dev questions | 0.60 ms | 2.72 ms |
| p99 latency | 3.91 ms | 17.39 ms |
| **ns per page** | 0.60 | **0.45** |
| Throughput, 12 threads | 8,634 QPS | 3,110 QPS |
| Navigational hit@1 | 0.888 (249 homepages, URL weight tuned on them) | 0.813 (1,000 homepages, at most 249 seen in tuning) |

**First per-shard scaling evidence.** With 6x the pages, latency grew only 4.5x: about N^0.84, so the time per page fell 25%. The other per-shard numbers:
- Bytes per page also fall slightly, as the term dictionary is shared by more pages.
- Peak memory was 4.7 GB, inside the 16 GB design limit and the laptop's 7.7 GB.
- Two points are not a law; Phase 2 fits S1–S4 from 10K to 100M pages.

At the 6M-page values (0.45 ns, 397 bytes, 1,110 bytes of text), the cost model gives **$20,943/month**. The base in the cost model stays at the more conservative 1M-page value until the Phase 2 ladder measures the trend.

Quality caveat seen in the demo: plain BM25 has no page-quality or spam signal, so for health questions low-quality pages can outrank reputable ones. Page quality (AI-1) and the learned ranker (AI-5) come in Phase 4.

## Phase 0: baseline (17 Dec 2026)

**Setup:** laptop (Intel i5-12450H, 12 threads; WSL2 with 7.7 GB RAM). Tantivy 0.22 BM25 over body + URL fields, doc ids and term frequencies, no positions, no doc-id reordering, no pruning, default tokenizer (no stemming). One merged segment. Run: `bash scripts/phase0.sh` → `runs/phase0-20261217-121447/summary.json`.

### Size and build

| Corpus | Pages | Bytes/page | Build |
|---|---:|---:|---|
| FineWeb sample-10BT (first 1M) | 1,000,000 | **448** (postings 397, term dictionary 40, other 11) | 39 s + 13 s merge (~26k pages/s) |
| MS MARCO passages | 8,841,823 | 76 | 48 s + 30 s merge (~184k passages/s) |

Plan: design budget 300 bytes/page, target 234, break-even 768. The untuned baseline is already under break-even.

### Latency and throughput (top-10, single thread; throughput on 12 threads)

| Queries | Index | Mean | p50 | p99 | Throughput |
|---|---|---:|---:|---:|---:|
| 6,980 MS MARCO dev questions | FineWeb 1M | 3.45 ms | 2.09 ms | 17.56 ms | 1,560 QPS |
| 249 one-word navigational | FineWeb 1M | 0.03 ms | 0.02 ms | 0.36 ms | 67,251 QPS |
| 43 TREC DL 2019 questions | MS MARCO 8.8M | 50.8 ms | 54.3 ms | 132.9 ms | 90 QPS |
| 54 TREC DL 2020 questions | MS MARCO 8.8M | 38.2 ms | 41.3 ms | 84.9 ms | 84 QPS |

### Quality

| Test | nDCG@10 | MRR@10 | Recall@1000 |
|---|---:|---:|---:|
| TREC DL 2019 passages | 0.456 | 0.582 | 0.712 |
| TREC DL 2020 passages | 0.486 | 0.625 | 0.753 |
| Navigational, 249 Tranco homepages in the sample | hit@1 0.859 | | |

For reference, Anserini's published BM25 regressions report about 0.51 (DL 2019) and 0.48 (DL 2020) nDCG@10. The DL 2019 gap is expected: the baseline has no stemming and uses default BM25 parameters. Phase 1's exit requires closing it.

### What this means for the cost claim

The cost model's largest uncertainty is CPU time per page in the part of the index a query visits. The plan assumed **0.2 ns per page**. Measured on this baseline:

| Query type | ns per page visited |
|---|---:|
| Question-style (MS MARCO dev, on FineWeb) | **3.45** |
| Long questions (TREC DL, on MS MARCO) | 4.3-5.7 |
| One-word navigational | 0.03 |

At 3.45 ns/page the 100B-page bill depends on how much of the index a query visits:

| ns/page | Share of index visited | Monthly total | Index servers |
|---:|---:|---:|---:|
| 3.45 | 5% (plan base) | $92.8k | 216 |
| 3.45 | 1% | $29.7k | 44 |
| 1.0 | 5% | $37.0k | 64 |
| 1.0 | 2% | $23.0k | 26 |
| 0.5 | 5% | $25.2k | 32 |

**So the risk the plan ranked first is real.** On this baseline the claim holds only if queries visit about 1% of the index, or the engine gets several times faster per page. Expected to help, each to be measured:
- Web queries are shorter than these question sets (the one-word set is 100x cheaper).
- Recursive graph bisection ordering speeds up dynamic pruning (published work: ~1.7x for score-at-a-time on ClueWeb09B, B08).
- Our own MaxScore / block-max engine instead of the baseline, and a server CPU instead of a laptop.
- The per-query work budget caps the cost by construction; Phase 2 measures what that costs in quality.
- The learned router (AI-2) targets visiting 1-2% of the index.

The plan's base case stays at 0.2 ns/page until our engine is measured in Phase 2; this table is the honest view of where things stand today.

### Environment notes

- PyTorch 2.15 is installed but cannot use the GPU: the NVIDIA driver (537.70) is older than this build needs. Update the driver before Phase 4.
- WSL has 7.7 GB of the laptop's 16 GB. The 100M-page ladder rung in Phase 2 may need more (`.wslconfig`).
