# Results

Measured numbers, phase by phase. Each feeds [cost_model.py](cost_model.py) once our own engine produces it.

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
