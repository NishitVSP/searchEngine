# Reviewer guide: a 100-billion-page search engine on a $0 research budget

I built a Rust search engine and measured it on a 104.9-million-page web shard. With the lower observed storage-demand
profile, a model of 100 billion pages supports 65 average queries per second at a projected $29,671 per 30 days. A
different runner reported roughly twice the read traffic. Under that input, even the 50-query target fails the disk
budget. The storage measurement and its limits are central to the estimate.

A fourth, controlled measurement (job 4, one runner with a plain disk) found that the old per-request byte count equals
the bottom disk layer there, so it is not double-counted on that machine; what doubled the bytes on the other runner
remains unknown. On the same machine, lowering the filesystem's automatic readahead from 128 KiB to 32 KiB cut
bottom-layer reads by 24% with identical results, a lower tail and 32% more throughput. On that single, unreplicated
input, 75 queries per second on 48 index hosts and 10 judges ($28,334 per 30 days) passes the static disk check
and the burst test, judge guard and full queue band (worst p99 .75 s); 100 queries per second still needs 19% fewer bytes.

Nothing here was deployed at 100B pages. The fleet numbers are an analytical disk model plus a queue replay of
measured per-request costs; 6 GB/s per host, 40% cache hits, the CPU transfer to target servers, judge throughput on
the target GPU and failure independence are assumptions, not measurements on rented hardware.

## 1. Check it yourself (one command)

```bash
python3 scripts/verify.py --claims-only     # 181 checks: the evidence manifest (each claimed number
                                            # re-read from its committed file and hash), the cost replay, and the
                                            # accounting, band, forecast and mutation tests for 28D-28F
python3 docs/reviewer/e69_accounting_example.py   # the storage-accounting ambiguity in 32 lines (below)
```

Needs Python 3 and the repository; no account, corpus, GPU or network. The full `python3 scripts/verify.py` also
builds the Rust engine and serves a small generated corpus. What needs a GitHub runner or private data: the timed
shard measurements (workflows `e65-served`, `e68-served`, `e69-storage`, which rebuild the 104.9M-page generation from
release artifacts), and anything that opens relevance labels (MS MARCO / TREC judgments are not redistributed).

**The accounting ambiguity, in one example** (`docs/reviewer/e69_accounting_example.py`, code `python/e69_io.py`,
tests `python/test_e69.py`): the old metric summed reads over every device in the cell's cgroup. On a stacked device
(device-mapper over a disk) one 1 MiB read is reported at both layers, so the sum says 2 MiB; on a plain disk, two real
1 MiB reads also say 2 MiB. Only the bottom layer (and the guest disk counter) separates them:

```
stacked, one real read   legacy 2.0 MiB  top 1.0  leaf 1.0  guest 1.0  legacy/leaf 2.00
plain, two real reads    legacy 2.0 MiB  top 2.0  leaf 2.0  guest 2.0  legacy/leaf 1.00
```

## 2. What a query does

```mermaid
flowchart LR
  Q[query] --> R[router: per-shard range budget\nfrozen E21-Q+3]
  R --> S1[shard 1: safe top-k over\nits routed ranges]
  R --> S2[shard ...]
  R --> S3[shard 953]
  S1 & S2 & S3 --> C[coordinator: merge,\n40 keyed repair contacts,\nevidence for 160 documents]
  C --> J[MiniLM cross-encoder\njudge, depth 160]
  J --> A[top 10]
```

- **Exact within the routed domain.** Each shard's top-k over the ranges it is asked to search is certified (a
  bound proves no unvisited document in those ranges can enter), and every optimization in 28D–28F returned
  byte-identical replies to the unoptimized path: 0 differences in 222,000 timed responses (30,000 independently
  rescored by `e58-audit`, the rest by full reply digests).
- **Not exact against the whole index.** Routing skips ranges. Quality of the deployed default R3 (routed BM25 +
  MiniLM at depth 160, `DECISION-REPORT-24E.md`): v1 (14 shards, 8.8M passages) dev MRR@10 .3520, DL19 nDCG@10 .7129,
  DL20 .6660; v2 (138.4M passages) DL21 .6318, DL22 .4669. Searching every range at the same judge depth (H): .3739,
  .7435, .6968, .6615, .5027. The routing gap is .022 dev MRR@10 and about .03 nDCG@10.
- **The single-shard test** times one 104.9M-page shard (the per-shard search, repairs and evidence reads charged in
  bytes); it does not time the coordinator, network, or the judge GPU, which come from separate measurements.

## 3. Scaling: what was fitted, where, and where it failed

| Variable | Range measured | Response | Fit (95% interval) | Test outside the fit |
|---|---|---|---|---|
| Pages per shard n (final layout) | 300K–6M, FineWeb | search latency | ∝ n^0.68 [0.67, 0.70] | 6M → 40M on a server: n^0.686, **held** (RESULTS.md) |
| Pages per shard n (built layout) | 300K–14M | search latency | ∝ n^0.69 [0.62, 0.75] | 40M point **1.5× above the fit** (n^1.08 from 14M to 40M), unexplained, **missed** |
| Pages per shard n | 10K–14M | index bytes per page | 639 − 21.3 ln n (final) | production 347 B/page at 1M (hybrid codec); interval not recorded |
| Ranges searched (16 of 64) | 5M–40M pages | latency, overlap with exhaustive top 10 | 2.3× faster at 40M; overlap .77 → .71 as n grows | falls with shard size: routing costs quality on bigger shards |
| Corpus size (v1 0.3M–8.8M, v2 3M–138M) | MS MARCO / TREC | reranked gain over BM25 | slopes per 10× (E10) | pre-registered scale gate **failed** on 3 of 8 sets; 6 of 8 slope predictions held |

These are per-shard laws. The 100B estimate does not extend one exponent to 100B pages: it uses 953 shards of the
measured 104.9M-page size, and the fleet (placement, repairs, two replicas, losses, queues) is modelled separately.

## 4. Cost and throughput frontier (projected bill, 30 days; analytical disk, simulated queue)

$ per million searches = monthly $ / (2.592 × average q/s). Peak = twice the average; cache misses at the upper tick =
2q(1 − .4) + 1 per second. Inputs: first-wave reads 3.597 MB per shard request (jobs 1–2), process CPU ratio .837.

| Average q/s | Fleet (index + judge) | Bill | $/M | Status |
|---:|---|---:|---:|---|
| 50 | 46 + 8 | $26,998.11 | 208.32 | **original goal met (projected):** static, burst test, judge guard and full 4,100-cell band pass (worst p99 .386 s) |
| 58 | 46 + 8 | $26,998.11 | 179.59 | static, burst test and full 4,100-cell band pass (worst p99 .494 s) |
| 60 | 48 + 10 | $28,334.43 | 182.19 | static, burst test and full 3,280-cell band pass (worst p99 .426 s) |
| 65 | 50 + 12 | $29,670.75 | 176.11 | **highest verified point:** static, burst test and full 4,100-cell band pass (worst p99 .439 s) |
| 75 | 48 + 10 | $28,334.43 | 145.75 | **fails** on the 3.597 MB input (6.95 GB/s; needs ≤ 3.098 MB). **Passes** static, burst test, judge guard and the full 3,280-cell band on job 4's 32 KiB-readahead input (2.937 MB; worst p99 .746 s): conditional on one unreplicated VM |
| 100 | 50 + 12 | $29,670.75 | 114.47 | **fails**: 9.03 GB/s on 3.597 MB, 7.39 GB/s on 2.937 MB (needs ≤ 2.377 MB) |

On job 3's reported bytes (7.22 MB) every row fails, 50 included. ![owner load](../runs/phase28f/fig3-owner-load.png)

![job 4 ratios](../runs/phase28f/fig4-job4-ratios.png)

The $0 is the research budget (free GitHub runners and a laptop). The dollar figures are the projected service bill.

## 5. What I changed and tested

- **An exactness test that caught a real bug:** CI failed on a debug-build overflow in single-block posting lists
  (6baeb33); fixed in d1108ad, and the corrective CI run passed. The lazy-opening change was checked against two injected
  mutants (a skipped seek: 17,039 reply mismatches; an off-by-one: 14,262) before any timing.
- **A repeated CPU win:** D (range-clipped read hints, direct-start cursors) paid .74–.84 of the baseline CPU with
  identical replies on three runners (two vendors).
- **A missed threshold, reported as missed:** lazy opening cut reads ~4% beyond D (all 12 blocks), short of the
  pre-registered 5%; it was not confirmed and not adopted.
- **A bound on routing gains:** an exact counter over 985,518,750 balanced range moves shows a label oracle could gain
  at most +.0079 MRR@10 at fixed budget; a blind mixture loses .0014.
- **A tempting quality idea that failed:** an exact count of how often each candidate survives the global top-160
  cut under every balanced range move did not reorder results better than simpler controls on training queries
  (+.0002 MRR@10 over the reranker alone, paired 5th percentile −.0010; a plain lexical-rank tiebreak did better). The
  feature is retired (DECISION-REPORT-28F.md).
- **Prediction ledger:** 562 pre-registered forecasts scored, 440 held and 122 missed; every miss stays in
  [LEDGER.md](../LEDGER.md).

**The next measurement that would decide it:** a fully occupied target host (42 shard copies on one NVMe server, its
real page cache and readahead), measuring bottom-layer reads, IOPS and throughput per request. It decides whether the
binding input is 3.6 MB, 7.2 MB, or something else, and therefore whether 65 q/s fits under $30,000.
