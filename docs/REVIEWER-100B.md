# Reviewer guide: a 100-billion-page search engine on a $0 research budget

I built a Rust search engine with a cross-encoder judge and measured it on a 104.9-million-page web shard, on free
cloud runners. Every optimization returned byte-identical replies (330,000 timed responses). A model of 953 such shards
(100 billion pages) meets the original goal, **50 queries per second on 46 index hosts and 8 judges at a projected
$26,998.11 per 30 days**, under the legacy checks: a CPU queue replay, a static disk check at 6 GB/s per host, and a
burst test. **A stricter test added in 28H fails it.** The test puts each host's disk reads in an explicit 6 GB/s queue
on the same request stream, and then p99 rises to 1.03–1.74 s (all 120 screen cells fail; all 120 CPU-only twins
pass). Every higher rate fails that test too. On the input another runner reported (twice the bytes), even 50 fails the
static check. 100 q/s is excluded below $30,000 by a conservation bound before any queue is modelled.

> **28K update (2027-01-01, simulated, [DECISION-REPORT-28J.md](../DECISION-REPORT-28J.md)).** The stricter test above
> assumed every query fans out the moment it arrives. With one ordered issuer that spaces first-wave fan-outs by half the
> placement's pair gap (13.6 ms on 46 hosts; an ordinary uniform pacer, experimental and opt-in), **50 q/s on 46+8 at
> $26,998.11 passes all 4,100 cells of the same coupled band on the original input (worst p99 .868 s, judge .102 s) and on
> the 32 KiB input (.399 s)**; without pacing it needs 52+10 ($29,802.75) on the original input. 70 q/s on 52+9
> ($29,501.67) also passes; 75 q/s has no passing row under $30,000. A two-gap rule derived from the replica banks is
> provably the earliest schedule in its envelope but no faster than the plain pacer. The margin on the original input is
> thin: +10% first-wave bytes, 30% cache or 4.5 GB/s per host break it. The live dispatcher ran against real
> `se e38-serve` processes on a generated fixture with identical replies; that is a correctness check, not a speed
> claim. Check: `python3 scripts/reproduce_28j.py --check`; page: [reviewer/dispatch-replay.html](reviewer/dispatch-replay.html).

> **28L review (2027-01-02, $0, [DECISION-REPORT-28L.md](../DECISION-REPORT-28L.md)).** The 28K replay advanced the
> pacer at its ideal release. The real issuer commits at the ACK, so each backlogged grant also pays the measured
> grant-to-ACK loop (.71–.77 ms mean on the laptop fixture; issuer CPU under 3%). Charged in the same replay, **50 q/s on
> 46+8 still passes all 4,100 cells on the 32 KiB input (worst p99 .454 s)**. The original-input 50 q/s row (48/80 screen
> cells, 1.29 s) and 70 q/s on 52+9 (56/80, 1.21 s) no longer pass; their 28K bands stand as ideal-dispatch simulations.
> The FIFO fleets 52+10 and 46+9 were screen survivors, not confirmed minima; the live test counts 48,000 timed shard
> responses. Corrections: [CORRECTIONS-28L.md](CORRECTIONS-28L.md); host readiness: [TARGET-HOST-READINESS-28L.md](TARGET-HOST-READINESS-28L.md).
> Check: `python3 -B python/test_e28l.py && python3 -B python/e28l_summary.py --check`.

> **Round 29 (2027-01-02, $0, [DECISION-REPORT-29.md](../DECISION-REPORT-29.md)).**
> - **The clock.** A bounded grant clock (V: a virtual timestamp committed at the real ACK, tolerance B = S/3, proved
>   sender envelope) replaces the strict ACK rule. It is driven by timing measured on this laptop through a real
>   953-assignment owner fan-out (46–52 local sockets, 79–83 KB per parent).
> - **Confirmed bands (simulated, 6 GB/s per host assumed):**
>   - **50 q/s** on 46+7 ($26,697.03; .425 s) and on 46+8 with the D32 input (.401 s) and the A1 input (.870 s);
>   - **70 q/s** on 52+9 (.705 s);
>   - **75 q/s** on 52+10 with the E34 Spread schedule ($29,802.75; 4,920/4,920, .823 s).
> - **Controls.** The strict clock fails A1 50 and 70 q/s (8/80 screen cells each), and 77.5 q/s fails its screen.
> - **The replica table.** An all-window table is valid in all 149 states but ties its own shuffled rows: that speed
>   claim is retired.
> - **Margins.** Only the D32 50 q/s row has real margin: it passes down to 5.25 GB/s, at +10% bytes and at 30% cache.
>   A1 50 and 75 q/s need the full 6 GB/s.
> - **100 q/s** needs 11.1% fewer first-wave bytes or 6.74 GB/s per host, at any price under $30k.
> - **Check:** `python3 scripts/reproduce_29.py --check`. Demo: `python3 scripts/demo_29.py`. Page:
>   [reviewer/interval-schedule.html](reviewer/interval-schedule.html).

> **What would disprove this estimate.** (1) A fully occupied target host (42 distinct shard copies on one NVMe
> server) that reads more than 4.43 MB per shard request at the bottom layer (the 50 q/s row's static break-even;
> job 3's 7.22 MB would exceed it). (2) A device whose service under bursts is no better than a fluid FIFO at 6 GB/s: then no advertised rate
> holds, as the stricter test shows. (3) A judge GPU slower than the measured .0635 s per parent, a cache hit rate below
> 40%, or correlated host failures. Conversely, about 9 GB/s of sustained per-host reads would make 75 q/s pass the
> stricter test. None of these was measured on the priced hardware. The protocol is
> [TARGET-HOST-REPLICATION.md](TARGET-HOST-REPLICATION.md).

Nothing here was deployed at 100B pages. The fleet numbers are an analytical disk model plus queue replays of measured
per-request costs. 6 GB/s per host, 40% cache hits, the CPU transfer to target servers, judge throughput on the target
GPU and failure independence are assumptions, not measurements.

## 1. Check it yourself

```bash
python3 scripts/verify.py --claims-only     # every claimed number re-read from its committed file and hash, the cost
                                            # replay, and the accounting, band, forecast and mutation tests (28D-28H)
python3 docs/reviewer/e72_example.py        # the all-interval late-parent bound on 5 parents, no dependencies
python3 docs/reviewer/e69_accounting_example.py   # the storage-accounting ambiguity (a constructed illustration)
python3 scripts/reproduce_28h.py --check    # 28H validators, nine mutations refused, summary recomputed
```

Needs Python 3 and the repository; no account, corpus, GPU or network. With numpy and rustc, the verifier also runs the
E72 suite (1,000 fixtures against a quadratic oracle in three implementations) and the E73 kernel suite. The timed
shard measurements need a GitHub runner (workflows `e65-served`, `e68-served`, `e69-storage`). Relevance labels are not
redistributed.

**The accounting ambiguity, as a constructed example** (`docs/reviewer/e69_accounting_example.py`): the old metric
summed reads over every device in the cell's cgroup. On a stacked device one 1 MiB read could be reported at both
layers. On a plain disk two real reads give the same 2 MiB. Measured on job 4 (a plain VM): legacy/leaf = 1.00, single
layer. Job 3's doubled bytes cannot be attributed from its data and are never halved. Calibrated counters are
guest-visible backing-device reads.

## 2. What a query does, and where it is exact

```mermaid
flowchart LR
  Q[query] --> R[router: per-shard range budget\nfrozen E21-Q+3]
  R --> S1[shard 1: shallow certified top-k\nand a retained list over its routed ranges]
  R --> S2[shard ...]
  R --> S3[shard 953]
  S1 & S2 & S3 --> C[coordinator: merge;\nmay require 40 keyed repairs;\nevidence for 160 documents]
  C -. repair requests .-> S1
  C --> J[MiniLM cross-encoder\njudge, depth 160]
  J --> A[top 10]
```

- **Exact within the routed domain.** Each shard's result over the ranges it is asked to search is certified (a bound
  proves no unvisited document in those ranges can enter). Every optimization returned byte-identical replies to the
  unoptimized path. Jobs 1–3 gave 222,000 timed responses (57,000 of arm D) and job 4 gave 108,000 (90,000 of D arms):
  330,000 in all, repetitions of a fixed request population. Of these, 48,000 were independently rescored and 282,000
  were compared through normalized reply digests. The digest covers routed ranges, hit ids and scores, and
  certificates; only the two elapsed clocks are dropped.
- **Not exact against the whole index.** Routing skips ranges, so "exactly equal to the exhaustive whole corpus" is
  false. Deployed default R3 against searching every range at the same judge depth (H):

| Set | R3 | H | H − R3 |
|---|---:|---:|---:|
| MS MARCO v1 dev MRR@10 | .3520 | .3739 | .0219 |
| DL19 nDCG@10 | .7129 | .7435 | .0306 |
| DL20 nDCG@10 | .6660 | .6968 | .0308 |
| DL21 nDCG@10 (v2) | .6318 | .6615 | .0297 |
| DL22 nDCG@10 (v2) | .4669 | .5027 | .0358 |

  Readahead and queueing change bytes and time, never replies, so no quality was gained or lost from them.

## 3. Scaling: what was fitted, where, and where it failed

| Variable | Range measured | Response | Fit (95% interval) | Test outside the fit |
|---|---|---|---|---|
| Pages per shard n (final layout) | 300K–6M, FineWeb | search latency | ∝ n^0.68 [0.67, 0.70] | 6M → 40M on a server: n^0.686, **held** (RESULTS.md) |
| Pages per shard n (built layout) | 300K–14M | search latency | ∝ n^0.69 [0.62, 0.75] | 40M point **1.5× above the fit** (n^1.08 from 14M to 40M), unexplained, **missed** |
| Pages per shard n | 10K–14M | index bytes per page | 639 − 21.3 ln n (final) | production 347 B/page at 1M (hybrid codec); interval not recorded |
| Ranges searched (16 of 64) | 5M–40M pages | latency, overlap with exhaustive top 10 | 2.3× faster at 40M; overlap .77 → .71 as n grows | falls with shard size: routing costs quality on bigger shards |
| Corpus size (v1 0.3M–8.8M, v2 3M–138M) | MS MARCO / TREC | reranked gain over BM25 | slopes per 10× (E10) | pre-registered scale gate **failed** on 3 of 8 sets; 6 of 8 slope predictions held |

These are per-shard laws. The 100B estimate uses 953 shards of the measured 104.9M-page size and models the fleet
(placement, repairs, two replicas, losses, queues) separately.

## 4. Cost and throughput (projected bill per 30 days; analytical disk, simulated queues)

$ per million searches = monthly $ / (2.592 × average q/s). Peak is twice the average. Cache misses at the upper tick
are 2q(1 − .4) + 1 per second. Two input scenarios, never averaged: **jobs 1–2** (3.597 MB per shard request, sum of
reported cgroup reads) and **job 4 at 32 KiB readahead** (2.937 MB, calibrated, one VM, unreplicated).

| Average q/s | Fleet | Bill | Input | Legacy gates (CPU-only replay, static disk, burst test) | Stricter: per-host disk queue at 6 GB/s (E73) |
|---:|---|---:|---|---|---|
| 50 | 46 + 8 | $26,998.11 | jobs 1–2 | **pass** (full 4,100-cell band, worst p99 .386 s) | **fails**: 0/120 screen cells, p99 1.03–1.74 s |
| 58 | 46 + 8 | $26,998.11 | jobs 1–2 | pass (4,100 cells, .494 s) | not run (50 already fails on the same fleet and input) |
| 60 | 48 + 10 | $28,334.43 | jobs 1–2 | pass (3,280 cells, .426 s) | not run |
| 65 | 50 + 12 | $29,670.75 | jobs 1–2 | pass (4,100 cells, .439 s): the highest completed 28E grid point on this input | fails: p99 to 11.4 s |
| 75 | 48 + 10 | $28,334.43 | job 4, 32 KiB | pass (3,280 cells, .746 s), conditional on one VM | fails: p99 3.8–6.0 s; passes only at 9 GB/s per host |
| 80 | 50 + 10 | $29,068.59 | job 4, 32 KiB | full 4,100-cell band passes (worst p99 .808 s) | fails: p99 to 12.2 s |
| 85 | 52 + 8 to 10 | from $29,200.59 | job 4, 32 KiB | **excluded** by the all-interval bound (E72) | — |
| 100 | ≥ 58 + 9 | ≥ $31,704.15 | job 4, 32 KiB | **excluded** analytically: perfect balancing needs 58 hosts and 9 judges | — |

The least costly supported point is 50 q/s on 46+8; the highest tested passing rate is 65 q/s on the jobs-1–2 input and
80 q/s on the 32 KiB input, under the legacy gates only. With a 10% RAM reserve per shard copy (128 KiB readahead,
3.834 MB), 58 and 65 lose their static disk margin. On job 3's reported bytes (7.22 MB), every row fails, 50 included.
The 32 KiB throughput gain (1.33×) is for the four-outstanding served-shard benchmark on job 4, not fleet throughput.

![disk limits](../runs/phase28h/fig5-disk-limits.png)

![coupled p99](../runs/phase28h/fig6-coupled-p99.png)

The $0 is the research budget (free GitHub runners and a laptop). The dollar figures are the projected service bill.

## 5. What I changed and tested

- **A stricter test that overturned the headline (E73).** The legacy replay queued CPU and checked disk statically,
  which admits a busiest disk at up to 100% utilization. Putting disk reads in a per-host 6 GB/s queue on the same
  parents (validated: zero-disk runs reproduce the old replay bit for bit on 48 cells) makes every advertised rate fail.
  The arrivals are bursty and each parent waits for the slowest disk it touches.
- **A sharper deadline certificate (E72).** The old test counted unavoidable late requests in half-second bins. The new
  one scans every contiguous interval of arrivals with clipped per-request demand, in O(N × levels) time. It equals a
  quadratic oracle on 1,000 fixtures (Python, numpy, Rust debug and release) and doubles the certified late count
  (median +153 on the primary panel). It excluded 85 q/s on 52 hosts and 75 q/s on 46 hosts, which the old test passed.
  This is a necessary bound, not a scheduler, and I claim no priority for it.
- **An exactness test that caught a real bug:** CI failed on a debug-build overflow in single-block posting lists
  (6baeb33); fixed in d1108ad. Lazy opening was checked against two injected mutants (17,039 and 14,262 reply
  mismatches) before any timing.
- **A repeated CPU win:** D (range-clipped read hints, direct-start cursors) paid .74–.84 of the baseline CPU with
  identical replies on three runners.
- **Missed thresholds, reported as missed:** lazy opening cut reads ~4% beyond D, short of its registered 5%. The exact
  admission feature (E70) did not beat simpler controls and is retired. In 28H, seven forecasts missed, six of them
  because the disk queue was much worse than predicted.
- **Prediction ledger:** 582 pre-registered forecasts scored, 453 held and 129 missed, every miss in
  [LEDGER.md](../LEDGER.md).

**Correction (2026-12-31).** The 28F report cited an unverified "UMass CIIR report 1452"; the fetch had failed. The
verified paper is Zamani, Bendersky, Metzler, Zhuang and Wang, *Stochastic Retrieval-Conditioned Reranking*, ICTIR '22,
pp. 81–91, doi:10.1145/3539813.3545141. It analyzes expected reranking effectiveness conditional on first-stage
retrieval. E67's balanced actions and E70's admission counter are not drawn from it.

**The next measurement that would decide it:** a fully occupied target host (42 distinct shard copies on one NVMe
server, its real page cache and readahead), measuring bottom-layer bytes, IOPS and the service curve under bursts at
80–95% load. See [TARGET-HOST-REPLICATION.md](TARGET-HOST-REPLICATION.md) and the manuscript
[MANUSCRIPT-28H.md](MANUSCRIPT-28H.md).
