# Scaling laws

How each cost and quality term of the engine changes with collection size, and which of them are measured, fitted or projected. Generated numbers: [runs/scaling/scaling.json](runs/scaling/scaling.json), from [python/fit_scaling.py](python/fit_scaling.py). Fleet search: [runs/phase16-e16/frontier.json](runs/phase16-e16/frontier.json), from [python/capacity_frontier.py](python/capacity_frontier.py).

## The scaling argument in one paragraph

**The design fixes the shard size.** At 100B pages, the index is 953 logical shards of 104.9M pages, two copies each. Every per-shard quantity was therefore measured at the production shard size, on real web pages (Stage 5, V5-V7, E13h, E17a):
- index bytes per page;
- evidence-store bytes per page;
- query CPU per shard;
- RAM per page;
- disk reads per query.

**Growing from 105M to 100B adds shards; it does not change them.** What scales with N is the number of shards S(N) = ⌈N / 104.9M⌉, so storage, CPU work per query and fan-out are linear in S.

**What is extrapolated, and is not measured:**
1. how ranking quality changes as the collection grows, which is fitted on ladders up to 138M and extrapolated 2.86 decades;
2. cross-shard effects, which are modelled from measured per-shard terms:
   - the coordinator merge over 953 shards;
   - tail latency across many servers;
   - E17's repair rate at 953 shards.

## 1. Storage

**Measured at the production shard size** (104,938,071 FineWeb pages):

| Component | Bytes/page | Source |
|---|---:|---|
| BM25 index, text + URL, unpruned, bisected, 8-bit impacts, hybrid codec | 345.12 | Stage 5 (run 51045355503): doc ids 159.6, impacts 147.6, list metadata 22.5, dictionary 6.8, doc table 8.0, k-th tables 0.5, range table 0.2 |
| E13g evidence store (240 tokens, 255-context code) | 258.34 | E13h re-run (51286933606), all 104.9M pages, exact |
| Navigation fields | 22 | modelled (NAVIGATION.md: +9 on FineWeb 105M, +13 link text on MS MARCO) |
| Head tier (5B pages × 200 B, spread) | 10 | modelled |
| **Total** | **635.46** | (the cost model's own index estimate, 367.2, gives 657.54) |

**Storage equation:** `Bytes(N) = 2 × N × 635.46` (two copies), held in whole shards. Each server holds at most ⌈2 S(N) / servers⌉ shard copies, and that many must fit in 3.84 TB × 75%.
- At 100B this is 127.1 TB. It fits 46 AX102 with 79 GB of headroom on the fullest server ([placement.json](runs/phase16-e16/placement.json)).
- It does not fit 44, nor 46 with the cost model's index estimate (2.898 TB > 2.880 TB).
- Partition-to-partition spread is tiny (CV 0.17% index, 0.08% store). +5% bytes breaks 46 servers.

**Within-shard size law (S1)** on the Phase 2 FineWeb ladder (10k-14M pages): `b(n) = a + c ln n`.

| Layout | Fit on 10k-3M: a, c | Held out: 6M | 14M | Phase 3 runner shards, 5.25M |
|---|---|---|---|---|
| As built | 700.0, −20.56 | −4.6% | −7.4% | −4.1% |
| Final (bisected, pruned, 6-bit, BP128) | 660.3, −23.28 | −6.9% | n/a | −6.3% |
| Hybrid codec | 643.6, −24.42 | −8.2% | n/a | −7.4% |

The log law is inside the 10% storage target for one decade out, but it always under-predicts, and the error grows with distance. It must not be used to extrapolate to 100B. Fixed 105M shards remove the need to: their bytes per page are measured.

## 2. Query CPU

**Within-shard latency law (S3)**, one thread, top 10: `L(n) = a n^β`.
- Fitted on 300k-3M:
  - as built β = 0.714, held-out error +2.7% at 6M and +11.8% at 14M;
  - final layout β = 0.674, −2.3% at 6M.
- Inside the 25% CPU target.
- Sub-linear: per page, a larger shard is cheaper (ns/page falls from 3.3 at 10k to 0.29 at 14M).

**At the production shard size** (V7, 104.9M pages):
- W (4/64 ranges, top 160, `--floor`) costs 10.47 ms per shard-query at 29.44 B/page RAM, 9.71 at 43.52 and 9.35 uncapped.
- RAM pressure is a separate effect from data size: V6 measured W flat down to 26.50 B/page.

**Depth law** (E17a, 20 real 5.25M partitions): `T(k) / T(160) ≈ 0.84 (k / 160)^0.21`.

| Local depth k | 2 | 4 | 8 | 16 | 32 | 160 |
|---|---:|---:|---:|---:|---:|---:|
| T(k) / T(160) | 0.34 | 0.39 | 0.46 | 0.52 | 0.61 | 1 |

Local depth is the cheapest lever in the first stage, which is what E17 uses.

**Budget law** (E15, 8.8M v1, all 6,980 dev queries):
- CPU: `T(b) / T(4) = (b / 4)^0.46`;
- quality: `MRR@10(b) = 0.167 + 0.071 ln b`.
- Each doubling of the ranges searched adds 0.049 MRR@10 for 37% more first-stage CPU.

**Distributed CPU per uncached query:**

```
CPU_total(N) = S(N) × T_shard(105M, K = 160, b = 4, R) + T_router + T_coordinator + T_prefix
             = S(N) × 10.47 ms + 0.126 ms + 2.41 ms + (2.64 + 2.91) ms   (V7 and Rust measurements)
with E17:    = S(N) × T_shard(m(S)) + E[repairs] + T_coordinator,  m(S) = max(4, ⌈2K / S⌉)
```

**E17's measured opportunity** (E17a, 20 partitions, m = 16):
- 0.534× the first-stage CPU of local-160 retrieval, conservatively, with 2.4% of shards repaired.
- At 953 shards m = 4, and the depth law gives 0.39 before repairs. Repairs are bounded by ⌊K / m⌋ = 40 shards (4.2%).
- That 953-shard figure is a projection.
- E17c measures the real implementation ([E17.md](E17.md)).

## 3. Disk and network

**Disk.** V7 measured disk reads per shard-query against the RAM per page.
- At 46 servers and the 2× peak, each server reads 2.70 GB/s at a 40% cache hit rate and 3.15 GB/s at 30%.
- The limit used is 6 GB/s per server: two NVMe drives, a third-party mixed-workload figure.
- Equation: `disk_GB/s per server = S(N) × read_per_shard_query × 2 × q × (1 − cache) / servers`.

**Network.** Per uncached query, each serving index server returns at most K = 160 candidate rows after merging its own shards locally.
- That is about 23 servers × 160 × 12 B ≈ 44 KB per query.
- At the 2× peak of 60 misses/s, that is about 2.7 MB/s into the coordinator, plus 160 evidence fetches (≈ 41 KB).
- Without server-local merging, 953 × 160 rows would be 1.83 MB per query, about 110 MB/s at peak: most of a 1 Gbit/s link.
- **Server-local merging is therefore required**, and assumed.
- E17's second round adds one threshold message per server, and repairs for at most 40 shards.

## 4. Quality

From E10-RESULTS.md (paired bootstrap over queries, the same queries at every size):

| Ladder | Sizes | Series | Slope per decade (95% CI) | Value at the largest size |
|---|---|---|---|---|
| v1 passages | 0.3M-8.8M | W full − FINAL full (DL19 / DL20 / dev) | +0.003 / −0.014 / +0.008 | +0.038 / +0.056 / +0.066 |
| v1 | 0.3M-8.8M | W routed − FINAL routed | −0.003 / +0.010 / +0.004 | +0.023 / +0.065 / +0.041 |
| v2 passages | 3M-138M | W routed − BM25 full, DL21 | −0.009 (−0.044, +0.022) | +0.170 |
| v2 | 3M-138M | W routed − BM25 full, DL22 | **−0.070 (−0.095, −0.045)** | +0.179 |

**Extrapolated to 100B** (2.86 decades beyond 138M; three sizes; a passage ladder applied to web pages): W routed − BM25 full = +0.143 (−0.007, +0.271) on DL21, **−0.023 (−0.122, +0.076)** on DL22.

**Reading:**
- The DL22 decline is statistically clear.
- Its value at 100B is not, and the negative line is a risk signal, not a measurement.
- Against the same ranker over the whole index (the stricter reading), the gap at 8.8M is 0.08-0.10 with fixed 4/64 routing. E15's adaptive budgets give 0.076-0.103; fixed 12 ranges give 0.03.

## 5. Throughput

```
QPS_max = min( QPS_CPU, QPS_disk, QPS_network, QPS_judge, QPS_coordinator ),
          each = capacity / (demand per miss × (1 − cache) × peak multiplier 2)
```
The final value must also pass the frozen queue rule on the judge fleet: 2× peak, bursty arrivals, one GPU down, p99 < 250 ms.

[capacity_frontier.py](python/capacity_frontier.py) searches discrete fleets with every constraint:
- whole-shard placement;
- the RAM floor;
- compute and disk in both cost views;
- the queue rule.

Results are in [E16.md](E16.md) and [COSTS.md](COSTS.md).

## 6. Cost against N

At 50 q/s with view B inputs and judge GPUs by the billing rule. The frozen queue rule adds 3 GPUs (+$903) at 50 q/s with today's judge, whatever N is.

| Pages | Logical shards | Index TB (2 copies) | Index servers | Judge GPUs (rule) | Monthly | Collection |
|---:|---:|---:|---:|---:|---:|---|
| 300K | 1 | 0.00 | 2 | 6 | $8,333 | measured (v1 ladder) |
| 1M | 1 | 0.00 | 2 | 6 | $8,333 | measured |
| 3M | 1 | 0.00 | 2 | 6 | $8,333 | measured |
| 8.8M | 1 | 0.01 | 2 | 6 | $8,333 | measured (all of v1) |
| 10M | 1 | 0.01 | 2 | 6 | $8,333 | measured (v2 ladder) |
| 104.9M | 1 | 0.13 | 2 | 6 | $8,334 | measured (FineWeb, Stage 5) |
| 138M | 2 | 0.18 | 2 | 6 | $8,334 | measured (all of v2) |
| 1B | 10 | 1.27 | 2 | 6 | $8,343 | projected |
| 10B | 96 | 12.71 | 6 | 6 | $10,054 | projected |
| 100B | 953 | 127.09 | 46 | 6 | $29,158 | projected |

Below 10B pages, the bill is mostly the parts that do not grow with N: judge GPUs, routers and crawl infrastructure at the same 50 q/s. The index fleet is linear in N from about 10B pages.

## 7. What would falsify the 100B projection

1. A **different web mix** whose pages are about 5% larger (bytes per page). The fleet goes from 46 to 48 servers.
2. **Query CPU per 105M shard** above about 11.5 ms under production RAM: the frozen view is already compute-bound.
3. A **real cross-shard p99** well above the queue model, from stragglers across 23 serving servers. Not simulated yet beyond the GPU queue.
4. A **cache hit rate** under 30% or an SMT gain under 1.15: both break the frozen view.
5. **DL22-like decline** continuing beyond 138M at −0.07 per decade: W routed would fall below exhaustive BM25 before 100B.
6. A **GEX45** slower than its projection (2,143 pairs/s from the laptop's 1,601).
7. **Network:** server-local merging not done, or a coordinator link below 1 Gbit/s.

## 8. Laws measured at production shard size under the production RAM cap (23 Dec 2026, directive 23c)

**Basis.** All values are on the merged 104,938,071-page FineWeb shard, in a 2,946 MB memory group (29.44 B/page), with 1,000 fresh dev queries, warmed on others, net of setup. Data: [runs/phase19-e19/e19b](runs/phase19-e19/e19b), [runs/phase19-e19/e19b-budgets](runs/phase19-e19/e19b-budgets) and [runs/phase17-e17/e17io105](runs/phase17-e17/e17io105).

**Routing budget (B0), CPU and physical reads against the budget b:**
- CPU(b) / CPU(4) = 1.006 (b/4)^0.669 (fitted on b ∈ {4, 16, 24, 32, 48}). Memory-resident at 8.8M, the exponent was 0.46.
- Physical reads (memory group, readahead included): R(b) = 1.06 × 3.07 MB × (b/4)^0.747.
- With E17 m = 16, **reads and CPU reach their 46-server ceilings at about the same budget, b ≈ 7**:
  - the disk ceiling of 4.83 MB per shard-query (at a 40% cache) at b ≈ 7.3;
  - the 1.04× CPU ceiling at b ≈ 7.2.
  - Measured at fixed 8: 1.068× CPU and 5.22 MB, both just over.

**E17 (certified shallow), against B0 at the same budget:**

| m | CPU, budget 4 | CPU, budget 16 | reads, budget 4 | reads, budget 16 |
|---|---:|---:|---:|---:|
| 16 | 0.698 | 0.740 | 0.944 | 0.898 |
| 4 | 0.635 | 0.643 | 0.781 | 0.801 |

The priced ratio is 0.698 + 0.024 (repairs). Memory-resident at 20 partitions it was 0.522: much of E17's saving is CPU that stops mattering once the work waits on page faults.

**Quality against the budget** (E19, judged, 8.8M v1, dev): MRR@10 ≈ 0.182 + 0.061 ln b. It is concave: the residuals change sign at both ends and saturate above b = 16.

**RAM.** W's time is flat from 29.44 down to 24.99 B/page (V8: 1.00-1.03×), so the RAM floor is 24.99 B/page.

**Serving (E20).** The judge stage needs ⌈the rate passing the measured two-stage queue⌉ GPUs: 7 billed at 60 uncached requests/s, with one down and bursty arrivals. Table: [runs/phase20-e20/run/queue.json](runs/phase20-e20/run/queue.json).

**Consequence for the cost law at 100B pages** (corrected pricing, [runs/phase23c/frontier](runs/phase23c/frontier/frontier.md)):
- With E20 serving, routing that stays within ≈ 1.04× CPU and ≈ 4.8 MB reads per shard-query costs **$29,826 at 50 q/s** in both views (D; E21-Q pending its production check).
- E-level routing (mean budget 21) needs about 102 index servers, roughly $50k, because of disk bandwidth.

**Quality against corpus size for the deployed routing** (E19V2.md section 6; v2 at 3M, 10M and 138M):
- E21-Q's nDCG@10 changes by −0.017 per decade on DL21 and −0.072 on DL22. The judge's whole-index ceiling changes by −0.016 and −0.053; exhaustive BM25 is flat.
- At 100B pages (2.86 decades beyond 138M), E21-Q projects to about 0.56 on DL21 and 0.26 on DL22. On DL22 that is level with BM25 (0.259).
- This is the main quality risk of the 100B claim. It comes mostly from the judge's own ceiling, not from routing: E's gap to the whole index stays 0.006-0.024.
