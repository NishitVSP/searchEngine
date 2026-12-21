# Phase 5: how much of the corpus a query must score

The cost model's largest uncertainty is `probe_frac`, the share of the corpus a query scores. The base case assumes 5%, and the claim breaks at 10.7%. A 2x change moves the chance of staying under $30k from 58% to 91%. Phase 5's first experiment measured 64 topical ranges of MS MARCO: the learned router kept 89% of the exhaustive top 10 at 25% of the corpus, and 78% at 12.5%. Those numbers are well above 5%.

Selective search on topical shards ([Kulkarni & Callan], D08) reports quality close to exhaustive while searching a few percent of hundreds of shards. If finer partitions concentrate a query's results, the share needed falls as the number of shards grows (law X5). Production would have thousands of topical shards.

## E5b: share scored vs number of topical ranges (predictions fixed 21 Dec 2026, before the run)

- **Indexes:** the bisected MS MARCO passage index (8.8M) and the bisected 1M-page FineWeb index from Phase 2, each cut into 64, 256 and 1,024 doc-id ranges. Bisection makes neighbouring documents share terms, so the ranges stand in for topical shards.
- **Routers:**
  - **bound:** score upper bound, the engine's own anytime order;
  - **learned:** a LightGBM ranker over the same index statistics as in Phase 5, trained on 20,000 MS MARCO training questions labelled with the ranges holding their exhaustive top 10.
- **Measures:**
  - **Recall:** the share of each query's exhaustive top 10 inside the first f of the ranges visited, for f from 1/256 to 1/2, on MS MARCO dev questions (6,980) for both indexes.
  - **Judged quality (MS MARCO only):** dev MRR@10 and TREC DL19/DL20 nDCG@10 when the search is cut at 1/32, 1/16 and 1/8 of the ranges.
- **Run:** [scripts/e5b.sh](scripts/e5b.sh), on the laptop.

| Prediction | Value |
|---|---|
| MS MARCO, learned, share scored for 90% recall: 64 / 256 / 1,024 ranges | 25-35% / 12-30% / 8-30% |
| MS MARCO, learned, share scored for 95% recall: 64 / 256 / 1,024 ranges | 35-50% / 20-45% / 15-45% |
| The learned router needs less than bound order at every range count | yes |
| FineWeb, learned, share for 90% recall at 1,024 ranges | 5-30% |
| MS MARCO, learned, 1,024 ranges, 1/16 of the corpus: dev MRR@10 vs exhaustive (0.184) | within 0.015 |

A smoke test (64 ranges, 2,000 training questions) ran after this table was written and before it was committed; the table was not changed.

**Decision rule:**
- `probe_frac` becomes the share at which the learned router keeps 95% of the exhaustive top 10 at the largest range count, taking the larger of MS MARCO and FineWeb. That is the plan's quality target.
- The base value moves only to measured numbers. If finer ranges lower the share, the trend sets the range's low end, not the base.

## E5b result (measured 21 Dec 2026)

- **What was run:** [scripts/e5b.sh](scripts/e5b.sh) on the laptop, 10 minutes.
- **Results:** [runs/phase5-e5b/summary.md](runs/phase5-e5b/summary.md), dollars in [runs/phase5-e5b/cost.md](runs/phase5-e5b/cost.md).

**Share of the corpus scored to keep 90% / 95% of the exhaustive top 10** (6,980 MS MARCO dev questions)

| Corpus | Ranges | Score-bound order | Learned router |
|---|---:|---:|---:|
| MS MARCO (8.8M passages) | 64 | 39.0% / 54.7% | 27.8% / 42.8% |
| | 256 | 39.3% / 55.4% | 23.5% / 39.0% |
| | 1,024 | 44.2% / 60.4% | 20.0% / 35.4% |
| FineWeb (1M pages) | 64 | 65.2% / 80.6% | 44.8% / 60.5% |
| | 256 | 73.2% / 85.9% | 40.0% / 56.3% |
| | 1,024 | 80.9% / over 87.5% | 36.6% / 53.1% |

**MS MARCO, 1,024 ranges, learned router: judged quality and time when the search stops early**

| Share scored | Dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | Dev time vs exhaustive |
|---:|---:|---:|---:|---:|
| 1/32 | 0.154 | 0.459 | 0.428 | 26% |
| 1/16 | 0.163 | 0.493 | 0.440 | 36% |
| 1/8 | 0.173 | 0.516 | 0.446 | 54% |
| all (exhaustive) | 0.184 | 0.506 | 0.478 | 100% (1.62 ms) |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| MS MARCO, learned, 90%: 64 / 256 / 1,024 ranges | 25-35% / 12-30% / 8-30% | 27.8% / 23.5% / 20.0% | Met |
| MS MARCO, learned, 95%: 64 / 256 / 1,024 ranges | 35-50% / 20-45% / 15-45% | 42.8% / 39.0% / 35.4% | Met |
| The learned router needs less than bound order everywhere | yes | yes, at every range count on both corpora | Met |
| FineWeb, learned, 90% at 1,024 ranges | 5-30% | 36.6% | Missed |
| MS MARCO, 1,024 ranges, 1/16: dev MRR@10 within 0.015 of exhaustive | ≥ 0.169 | 0.163 | Missed |

**Findings:**
- **Keeping 95% of the exhaustive top 10 takes a third to a half of the corpus, not 5%.**
  - The learned router needs 35.4% on MS MARCO and 53.1% on FineWeb at 1,024 ranges. Bound order needs 60% and more.
  - FineWeb is harder: a question's best web pages are spread over more ranges than its best MS MARCO passages.
- **More ranges help only slowly.** From 64 to 1,024 ranges, the share for 95% falls as R^-0.07 on MS MARCO and R^-0.05 on FineWeb. At 100,000 ranges that would still be about 26% and 43%.
- **Judged quality is more forgiving than overlap with the exhaustive top 10.** At 1/8 of the corpus:
  - DL19 is at the exhaustive level (0.516 vs 0.506);
  - dev MRR@10 loses 0.011 and DL20 0.032.
- **Time does not fall in proportion to the share.** At 1/8 of the corpus a routed query takes 54% of exhaustive time (35% at 64 ranges).
  - Exhaustive search already skips most pages: it fully scores 1.3% of them.
  - The router sends a query to the ranges where competition is hardest.
- **The cost model takes the rule's value: `probe_frac` 0.531 (range 0.354-0.75).**
  - **$105,172/month at 100 queries/s; P(< $30k) 0%.**
  - The claim holds up to 20 queries/s, or at 100 queries/s if time per scored page falls to 0.078 ns (5x below the 14M-page measurement).
- **What could bring it back (not priced; each needs its own measurement):**
  - **Larger shards.** Time per page falls as n^-0.31 (law S3, measured from 10K to 40M pages). If that holds to one 7.1B-page shard per server, routed search at 53% would cost $24.4k and exhaustive search $36.2k. That is a 175x extrapolation.
  - **Better routers.** This router sees only per-range score statistics. Query-text features, or a central sample index (ReDDE-style), are untested.
  - **A judged-quality target** instead of 95% of the exhaustive top 10: 1/8 of the corpus costs $33.2k. That is still over $30k, before counting that time falls slower than the share.

## E3c: time per page in a 105M-page shard (predictions fixed 21 Dec 2026, before the run)

The other factor in query CPU is time per scored page. It falls as shards grow (law S3: latency ~ n^0.69, measured from 10K to 40M pages), and the cost model takes it at 14M pages. If it keeps falling, larger shards cut the bill: at one 7.1B-page shard per server, routed search would cost about $24k. E3c measures it 2.6x beyond the largest shard so far, on server CPUs.
- **Run:** [.github/workflows/bigshard.yml](.github/workflows/bigshard.yml).
  - 20 free runners build Phase 3's production-layout shards (about 5.25M FineWeb pages each) and upload them.
  - One runner joins them with `se merge` into indexes of 21M, 52M and 105M pages. Each 5M block keeps its own bisection and statistics.
  - It times the 6,980 MS MARCO dev questions on one shard and on each joined index: four threads, after one warm-up pass, with 16 GB of RAM against indexes of up to about 29 GB.

| Prediction | Value |
|---|---|
| Mean latency exponent, 5.25M to 105M pages | 0.57-0.80 (law S3: 0.686) |
| Time per page at 105M vs at 5.25M | 0.35x-0.60x |
| Index bytes per page, joined vs one shard | within 5% |

A test of the script on two small laptop indexes (100K and 400K pages) ran after this table was written and before it was committed; the table was not changed.

**Decision rule:** `ns_per_doc` takes the time per page measured at 105M on the runner, which is the largest measured shard. Extrapolating the fitted law to billion-page shards sets the range's low end, not the base.

## E5c: the share that keeps nDCG@10 within 0.01 of exhaustive (predictions fixed 21 Dec 2026, before the run)

On 21 Dec 2026 the quality target was set: routed search must stay within an absolute 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev. It replaces 95% of the exhaustive top 10. E5b measured judged quality only up to 1/8 of the corpus, where DL20 was still 0.032 short.
- **Run:** [scripts/e5c.sh](scripts/e5c.sh), on the laptop. MS MARCO bisected index at 64, 256 and 1,024 ranges; learned router (as in E5b) and bound order. Searches stop at 1/8, 3/16, 1/4, 3/8, 1/2, 5/8, 3/4 and all of the ranges.
- **Measure:** nDCG@10 on DL19, DL20 and dev at each share, and the dev questions' mean time against exhaustive search timed in the same run.

| Prediction | Value |
|---|---|
| Smallest share meeting the target, learned router, best range count | 1/4-1/2 |
| Time at that share vs exhaustive | 0.55-0.90 |
| Bound order needs a larger share than the learned router at every range count | yes |

**Decision rule:** `probe_frac` takes the time ratio (routed vs exhaustive) at the cheapest range count and share that meets the target. Time, not share, is what the CPU line prices. If no share below all of the ranges meets it, `probe_frac` = 1.0.

## E3c result (measured 21 Dec 2026)

- **What was run:** [run 50705336626](https://github.com/NishitVSP/searchEngine/actions/runs/50705336626) on 21 free runners. The joining and timing ran on one runner: Xeon Platinum 8573C, 4 vCPUs, 15 GB of RAM. `se merge` joined 105M pages in 6 minutes.
- **Results:** [runs/phase3-e3c/summary.md](runs/phase3-e3c/summary.md).

| Index | Pages | Bytes/page | Mean ms | p99 ms | ns per page | Local latency exponent |
|---|---:|---:|---:|---:|---:|---:|
| one shard | 5.3M | 318.8 | 1.93 | 15.4 | 0.366 | |
| 4 joined | 21.1M | 311.9 | 5.37 | 45.3 | 0.255 | 0.74 |
| 10 joined | 52.6M | 308.9 | 11.06 | 97.0 | 0.210 | 0.79 |
| 20 joined | 104.9M | 306.3 | 21.47 | 181.6 | 0.205 | 0.96 |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| Latency exponent, 5.25M to 105M | 0.57-0.80 | 0.797 (fit; 0.806 first to last) | Met, at the edge |
| Time per page at 105M vs 5.25M | 0.35-0.60x | 0.56x | Met |
| Bytes per page, joined vs one shard | within 5% | -3.9% | Met |

**Findings:**
- **Time per page keeps falling to 52M pages, then nearly stops.** The local exponent rises from 0.74 to 0.79, then to 0.96 between 52M and 105M.
  - At 105M the index is 32 GB against 15 GB of RAM, so part of each query reads from SSD. At 52M (16 GB) most of it was cached.
  - Production servers would hold about 5% of their index in RAM. The flattening is more likely the rule than the exception there.
- **For the cost model:** `ns_per_doc` = 0.205 measured at 105M on a server CPU, × 1.15 for the hybrid codec = **0.235 ns** (was 0.388 at 14M).
  - Extrapolating the fitted law to one 7.1B-page shard per server gives 0.100 ns. That is the range's low end, by the rule.
  - The flattening says the low end is optimistic. The range keeps 0.7 ns at the high end for an index mostly on SSD.

## E5c result (measured 21 Dec 2026)

- **What was run:** [scripts/e5c.sh](scripts/e5c.sh) on the laptop, 20 minutes. Exhaustive: DL19 0.5059, DL20 0.4777, dev 0.2300 nDCG@10, 1.64 ms.
- **Results:** [runs/phase5-e5c/summary.md](runs/phase5-e5c/summary.md), dollars in [runs/phase5-e5c/cost.md](runs/phase5-e5c/cost.md).

**Smallest share within 0.01 nDCG@10 on all three sets, and its time vs exhaustive**

| Ranges | Learned router | Bound order |
|---:|---:|---:|
| 64 | **3/8, 0.56x** | 1/2, 0.64x |
| 256 | 3/8, 0.65x | 5/8, 0.82x |
| 1,024 | 3/8, 1.10x | 5/8, 1.50x |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| Smallest share meeting the target, learned, best range count | 1/4-1/2 | 3/8 | Met |
| Its time vs exhaustive | 0.55-0.90 | 0.56 | Met |
| Bound order needs a larger share at every range count | yes | yes | Met |

**Findings:**
- **Within 0.01 nDCG@10, a query still has to score 3/8 of the corpus**, with the learned router at any range count.
  - At 64 ranges that takes 0.56x the time of exhaustive search: routing saves 44% of the CPU, not 95%.
  - The margin is thin: DL19 and DL20 have 43 and 54 queries, and 1/4 of the corpus missed by 0.016.
- **More ranges cost more than they save.** At 1,024 ranges a routed search is slower than exhaustive from 3/8 of the corpus on (2.1x at all ranges): every range visited costs a seek per query term.
- **Cost model by the rule:** `probe_frac` = 0.56 (the time ratio). With E3c's 0.235 ns per page:
  - **$71,401/month at 100 queries/s**, P(< $30k) 0%;
  - under $30k up to 31.6 queries/s.

## E5d: routing on a pruned index, within the target (predictions fixed 21 Dec 2026, before the run)

E5c routed over the unpruned index. Production uses the 95%-pruned layout, which E3c timed. On MS MARCO, 95% pruning alone loses 0.0195 nDCG@10 on DL19 (Phase 2). So the production layout itself is outside the target, before any routing.
- **Run:** [scripts/e5d.sh](scripts/e5d.sh), on the laptop.
  - The bisected MS MARCO index unpruned, and pruned to 99%, 98% and 95% of each page's impact.
  - Each gets 64 ranges with its own learned router, cut at 1/4, 5/16, 3/8, 1/2, 5/8, 3/4 and all of the ranges.
- **Measure:** nDCG@10 against unpruned exhaustive search, and time against the 95%-pruned exhaustive search (E3c's layout), all in one session.

| Prediction | Value |
|---|---|
| 99%-pruned, exhaustive: within 0.01 on all three sets | yes |
| Cheapest setting within the target: pruning | unpruned or 99% |
| Cheapest setting within the target: share | 3/8-1/2 |
| Its time vs 95%-pruned exhaustive | 0.5-0.8 |
| Bytes per page at 99% vs 95% pruning | 1.05-1.15x |

**Decision rule:**
- `probe_frac` becomes the cheapest setting's time against 95%-pruned exhaustive search. `ns_per_doc` stays E3c's measurement of that layout.
- `index_bytes` is scaled by the chosen pruning's bytes per page against 95%.

## E3d: how many query threads a server's cores are worth (predictions fixed 21 Dec 2026, before the run)

The cost model divides the CPU need by 16 per AX102, its physical cores. Time per page (E3c) was measured on a 4-vCPU runner with 4 queries at a time. If those vCPUs are hyperthreads, each measured "core" is half a physical core under full load, and an AX102 (16 cores, 32 threads) is worth 32 of them.
- **Run:** [.github/workflows/threads.yml](.github/workflows/threads.yml): on one free runner, `lscpu`, then a 1M-page FineWeb index in the production layout, timed with the MS MARCO dev questions at 1, 2 and 4 threads (throughput in queries/s).

| Prediction | Value |
|---|---|
| The runner's 4 vCPUs are 2 cores with 2 threads each | yes |
| Throughput, 2 threads vs 1 | 1.8-2.0x |
| Throughput, 4 threads vs 2 (the second thread on each core) | 1.1-1.4x |

**Decision rule:**
- If the vCPUs are hyperthreads, an AX102 counts as 32 measured units. Its faster cores are not counted.
- Otherwise it counts as 16 × the measured gain from a second thread per core.

## E3d result (measured 21 Dec 2026)

- **What was run:** [run 50722568857](https://github.com/NishitVSP/searchEngine/actions/runs/50722568857), one free runner (Xeon 6975P-C). Results in [runs/phase3-e3d](runs/phase3-e3d).

| Threads | Queries/s | Per physical core |
|---:|---:|---:|
| 1 | 1,832 | 1,832 |
| 2 (one per core) | 3,440 (1.88x) | 1,720 |
| 4 (two per core) | 4,785 (1.39x over 2) | 2,392 |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| 4 vCPUs = 2 cores × 2 threads | yes | yes | Met |
| 2 threads vs 1 | 1.8-2.0x | 1.88x | Met |
| 4 threads vs 2 | 1.1-1.4x | 1.39x | Met |

**Findings:**
- **The decision rule rested on a wrong premise.** E3d's design said E3c timed 4 queries at a time. In fact `se search` reports latency from one query at a time on an otherwise idle machine; only its throughput figure runs queries in parallel.
  - So every time per page in the cost model is one full core's single-thread speed, not a hyperthread's.
  - The rule's first branch (32 units per AX102) does not apply. Its second does: **16 cores × the measured gain**.
- **With every core busy and both threads per core in use, a core serves 1.31x the queries of one thread on an idle machine** (2,392 vs 1,832). That already includes the 6% lost when all cores run at once.
- **Cost model:** a new input `smt_gain` = 1.31, range 1.15-1.45 (the AX102's Zen 4 cores are not measured). An AX102 counts as 20.9 single-thread cores.


## E5d result (measured 21 Dec 2026)

- **What was run:** [scripts/e5d.sh](scripts/e5d.sh) on the laptop, 17 minutes.
- **Results:** [runs/phase5-e5d/summary.md](runs/phase5-e5d/summary.md), dollars in [runs/phase5-e5d/cost.md](runs/phase5-e5d/cost.md).

**Cheapest share within 0.01 nDCG@10 of unpruned exhaustive search, per pruning level (64 ranges, learned router)**

| Pruning | Exhaustive: worst gap | Cheapest share within 0.01 | Its time vs 95%-pruned exhaustive | Bytes vs 95% |
|---|---:|---:|---:|---:|
| none | 0 | 5/16 | **0.55** | 1.057 |
| 99% | 0.003 | 1/2 | 0.58 | 1.052 |
| 98% | 0.006 | 5/8 | 0.64 | 1.038 |
| 95% | 0.018 | none | - | 1.000 |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| 99%-pruned exhaustive within 0.01 | yes | yes (worst gap 0.003) | Met |
| Cheapest setting: pruning | none or 99% | none | Met |
| Cheapest setting: share | 3/8-1/2 | 5/16 | Missed (smaller) |
| Its time vs 95%-pruned exhaustive | 0.5-0.8 | 0.55 | Met |
| Bytes at 99% vs 95% | 1.05-1.15x | 1.052x | Met |

**Findings:**
- **Pruning costs quality and saves no time here.** Exhaustive search takes the same time unpruned as at 95% (1.00x), and 95% pruning alone misses the target on DL19.
  - Pruned indexes also route worse: the router needs a larger share for the same quality.
- **The unpruned index routed at 5/16 of the corpus is the cheapest setting within the target: 0.55x.** Its margin is thin (worst gap 0.0094, on DL19).
- **Cost model by the rule:**
  - `probe_frac` = 0.55;
  - `index_bytes` = 347 × 1.057 = 367 (unpruned);
  - with E3d's hyperthreading gain and the cited cache: **$37,629/month at 100 queries/s**.

## Where the claim stands (21 Dec 2026, after E3c, E3d and E5d)

Quality is held within 0.01 nDCG@10 of exhaustive search on TREC DL19, DL20 and MS MARCO dev in every priced setting.

| Scenario | $/month | Status |
|---|---:|---|
| **100 queries/s, all inputs as now** | **37,629** | measured, plus a published cache hit rate (40%) |
| 70 queries/s | 29,554 | same inputs |
| 100 queries/s without the result cache | 55,983 | measured only |
| 100 queries/s, time per page 0.165 ns (needed for $30k) | 29,554 | 30% below the 105M-page measurement |
| 100 queries/s, E3c's law extrapolated to one 2.9B-page shard per server (0.12 ns) | 24,414 | extrapolated 28x; the law flattened once the index outgrew RAM |

**What decides 100 queries/s now:** time per page, 0.235 ns measured at 105M pages with half the index in RAM.
- A compute-bound fleet of 74 servers holds about 12% of its index in RAM, which could make pages slower, not faster.
- **Next measurement:** time per page in the 105M-page index with RAM capped at 12% of it, which matches production.
- **Next lever:** per-page speed of the engine itself, profiled on the same benchmark.

## E3e: time per page with production's RAM share (predictions fixed 21 Dec 2026, before the run)

E3c measured 0.205 ns per page at 105M pages with about half the index in RAM. A compute-bound fleet of 74 AX102s holds about 1.1 TB of index per server against 128 GB of RAM: 12% in RAM.
- **Run:** [.github/workflows/ramcap.yml](.github/workflows/ramcap.yml).
  - One free runner joins E3c's 20 shard indexes again (kept from run 50705336626) into the 105M-page index.
  - It times the MS MARCO dev questions, one at a time (latency) and four at a time (throughput), inside a cgroup capped at no limit, 8 GB (25%) and 4 GB (12%). Page cache counts against the cap. Caches are dropped and the run warmed up before each timing.
- The runner's disk is a network-attached SSD, slower than an AX102's local NVMe, so capped timings lean high.

| Prediction | Value |
|---|---|
| Time per page with a 4 GB cap vs no cap (single query at a time) | 1.0-2.0x |
| With an 8 GB cap vs no cap | 1.0-1.5x |
| Throughput (4 at a time) with a 4 GB cap vs no cap | 0.5-1.0x |

**Decision rule:** `ns_per_doc` takes the 4 GB-cap time per page (× 1.15 for the hybrid codec). The disk difference is stated, not corrected for.

## E3f: a safe starting threshold (predictions fixed 21 Dec 2026, before the run)

Top-10 pruning starts from a threshold of 0 and raises it as results come in. A list holding 10 pages with impact at least v proves that the query's 10th best score is at least v (× the term's weight). So the largest weighted 10th impact among a query's lists is a safe starting threshold (Kane & Tompa, SIGIR 2018, store such per-term thresholds).
- **Implementation:** `se kth` stores each list's 10th-largest impact, one byte per term, in a sidecar for this test; production would put it in the list header. `se search --floor` starts pruning from it.
  - Routed searches keep it only if the visited ranges hold 10 pages above it; otherwise the query runs again without it. Results are identical either way, which a test checks.
- **Run:** [scripts/e3f.sh](scripts/e3f.sh) on the laptop. MS MARCO unpruned bisected index: exhaustive, and learned routing at 64 ranges and 5/16 of the corpus. FineWeb 1M bisected index: exhaustive. Each with and without the floor, same session.

| Prediction | Value |
|---|---|
| Exhaustive (block-max MaxScore), time with the floor vs without, MS MARCO | 0.77-0.95 |
| Same, FineWeb 1M | 0.77-0.95 |
| Learned routing at 5/16, time with the floor vs without | 0.80-1.00 |
| Routed queries that run again without the floor | 0-20% |
| Results identical with and without the floor | yes, every query |

**Decision rule:** `probe_frac` is multiplied by the routed time ratio (5/16, with the floor vs without). `ns_per_doc` is unchanged, because the two are applied together.

## E3f result (measured 21 Dec 2026)

- **What was run:** [scripts/e3f.sh](scripts/e3f.sh) on the laptop, 15 minutes. Results in [runs/phase3-e3f](runs/phase3-e3f).

| Search (6,980 dev questions) | Without (ms) | With the floor (ms) | Ratio | Ran again | Results |
|---|---:|---:|---:|---:|---|
| MS MARCO, exhaustive | 1.596 | 1.442 | 0.904 | 0% | identical |
| FineWeb 1M, exhaustive | 0.446 | 0.408 | 0.915 | 0% | identical |
| MS MARCO, learned routing at 5/16 | 0.836 | 0.800 | 0.957 | 1.6% | identical |
| MS MARCO, learned routing, all ranges | 1.344 | 1.261 | 0.939 | 0% | identical |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| Exhaustive, MS MARCO | 0.77-0.95 | 0.904 | Met |
| Exhaustive, FineWeb 1M | 0.77-0.95 | 0.915 | Met |
| Routed at 5/16 | 0.80-1.00 | 0.957 | Met |
| Queries that ran again | 0-20% | 1.6% | Met |
| Results identical | every query | every query | Met |

**Findings:**
- **The floor cuts exhaustive search by 9-10% at no cost in quality.** It scores 11-13% fewer pages, and it costs one byte per term.
- **Routed search gains less, 4%.** The router already sends a query to the ranges where its best pages are, so its threshold rises quickly anyway.
- **Cost model by the rule:** `probe_frac` = 0.55 × 0.957 = 0.526. **$36,895/month at 100 queries/s**; under $30k up to 73 queries/s, or at 100 queries/s with time per page of 0.173 ns.

## E3e result (measured 21 Dec 2026)

- **What was run:** [run 50724694564](https://github.com/NishitVSP/searchEngine/actions/runs/50724694564), one free runner (AMD EPYC 7763, 15 GB of RAM). The 105M-page index is 30 GB. Results in [runs/phase3-e3e](runs/phase3-e3e).

| RAM for the search process | Share of the index | Mean ms | ns per page | p99 ms | Throughput (4 threads) | Disk reads per query |
|---|---:|---:|---:|---:|---:|---:|
| no cap (15 GB machine) | ~47% | 21.4 | 0.204 | 185 | 103 q/s | 6.5 |
| 8 GB | 27% | 23.3 | 0.222 | 191 | 104 q/s | 10.1 |
| 4 GB | 13% | 31.7 | 0.302 | 213 | 78 q/s | 35.8 |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| Time per page, 4 GB cap vs none | 1.0-2.0x | 1.48x | Met |
| 8 GB cap vs none | 1.0-1.5x | 1.09x | Met |
| Throughput, 4 GB cap vs none | 0.5-1.0x | 0.76x | Met |

**Findings:**
- **Uncapped, this runner reproduces E3c on another CPU:** 0.204 ns per page against 0.205.
- **At a quarter of the index in RAM, search barely slows (1.09x). At an eighth, it is 1.48x slower.**
  - The extra time is disk reads: 29 more per query at 0.35 ms each.
  - That is the speed of the runner's network-attached SSD. Local NVMe reads take about 0.09 ms, which would put the 12% case near 0.229 ns (×1.15 = 0.263). That is an estimate, not a measurement.
- **Cost model by the rule:** `ns_per_doc` = 0.302 × 1.15 = **0.347** (was 0.235).
  - **$49,376/month at 100 queries/s.** Under $30k up to 50 queries/s, or at 100 queries/s with time per page of 0.173 ns.
  - The rule ignores two effects that both lower the cost:
    - **Disk speed:** with NVMe-speed reads, about $39.8k.
    - **More RAM with more servers:** the 106 servers this base implies hold 15% of the index in RAM, not 12%.
- **RAM share is now a design variable.** Between 12% and 27% of the index in RAM, time per page changes by 1.36x.
  - Servers with more RAM per core, or an index small enough for a quarter of it to stay cached, are worth pricing.

## E3g: what a disk read costs on a local SSD (predictions fixed 21 Dec 2026, before the run)

E3e's slowdown at 12% RAM came from disk reads at 0.35 ms each on the runner's network-attached SSD. An AX102 reads from local NVMe. The laptop has a local NVMe SSD, behind WSL's virtual disk.
- **Run:** [scripts/e3g.sh](scripts/e3g.sh). The MS MARCO bisected index (692 MB), with the search process capped by `systemd-run --user` at 64 MB plus 47%, 27% and 13% of the index, and uncapped.
  - The index is evicted from the page cache before each run (`posix_fadvise`). A warm-up pass and the timed pass run in the same cgroup.
- **Measure:** mean latency, major page faults, and from them the time per extra fault against the uncapped run.

| Prediction | Value |
|---|---|
| Time per extra disk read on the laptop's local SSD | 0.03-0.20 ms (the runner: 0.35) |
| Latency at 13% vs uncapped | 1.02-1.40x |

**Decision rule:** if the local read time is below the runner's, `ns_per_doc` is recomputed from E3e as uncapped time plus E3e's extra reads per query at the local read time (× 1.15). Otherwise it stays.

## E3g result (measured 21 Dec 2026)

- **What was run:** [scripts/e3g.sh](scripts/e3g.sh) on the laptop, 3 minutes. Results in [runs/phase3-e3g](runs/phase3-e3g).

| Cap (64 MB + share of the 692 MB index) | Mean ms | Disk reads per query | ms per extra read | Latency vs uncapped |
|---|---:|---:|---:|---:|
| none | 1.633 | 0.0 | | 1.00 |
| 47% | 2.321 | 2.4 | 0.282 | 1.42 |
| 27% | 3.046 | 5.3 | 0.267 | 1.87 |
| 13% | 3.715 | 7.7 | 0.272 | 2.28 |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| Time per extra read, local SSD | 0.03-0.20 ms | 0.27 ms | Missed |
| Latency at 13% vs uncapped | 1.02-1.40x | 2.28x | Missed |

**Findings:**
- **A read from the laptop's local SSD, through WSL's virtual disk, costs 0.27 ms: barely faster than the runner's network-attached 0.35 ms.** Each page fault is a separate small read that waits, so latency per read matters more than bandwidth.
- **The small index suffers more from a cap than the 105M one:** 2.28x at 13% against E3e's 1.48x. Its queries touch a larger share of it.
- **Cost model by the rule:** `ns_per_doc` = (21.4 ms + 29.4 reads × 0.272 ms) / 105M pages × 1.15 = **0.322**. **$46,439/month at 100 queries/s; under $30k up to 54 queries/s.**
- **What stays unmeasured is the production server itself.** An AX102 reads from datacenter NVMe without a virtual disk in between, and its Zen 4 cores at up to 5.7 GHz are likely faster than a runner's. None of the free machines here can show either.

## E3h: a disk read on a datacenter local SSD (predictions fixed 21 Dec 2026, before the run)

E3e and E3g priced disk reads at 0.35 ms (network SSD) and 0.27 ms (local SSD behind WSL). An AX102 reads from datacenter NVMe.
- **First plan, not run:** a Zen 4 VM (`Standard_D4ads_v6`). The student subscription allows five regions, and in all of them it has no quota for any Zen 4 or Zen 3 family.
- **Run:** [scripts/e3h-azure.sh](scripts/e3h-azure.sh) on one Azure VM paid from the user's student credits: `Standard_D4ds_v4` in Korea Central, Intel Xeon (Cascade Lake), 4 vCPUs, 16 GB of RAM, a 150 GB local SSD, about $0.27 an hour. The VM is deleted at the end.
  - E3c's 20 shard indexes are copied in through short-lived signed links and joined into the 105M-page index on the local SSD.
  - [scripts/e3h-vm.sh](scripts/e3h-vm.sh) measures 4 KB random reads one at a time with fio, then times the dev questions uncapped and capped at 8 GB and 4 GB, as in E3e.
- Its cores are older than the free runners', so only its disk-read time is used.

| Prediction | Value |
|---|---|
| fio, 4 KB random read, one at a time | 0.05-0.20 ms |
| Time per extra disk read during search (4 GB cap vs none) | 0.05-0.25 ms |
| Time per page at a 4 GB cap vs uncapped, on this VM | 1.05-1.40x |

**Decision rule:** if this VM's time per extra read is below E3g's 0.272 ms, `ns_per_doc` is recomputed as in E3g: E3e's uncapped time plus its 29.4 extra reads per query at this read time, × 1.15.

## E3h result (measured 21 Dec 2026)

- **What was run:** [scripts/e3h-azure.sh](scripts/e3h-azure.sh), 2.5 hours on one `Standard_D4ds_v4` (Xeon Platinum 8272CL) in Korea Central, from the student credits. The VM and its resource group were deleted at the end.
- **Results:** [runs/phase3-e3h](runs/phase3-e3h). The 105M-page index (30 GB) was on the 150 GB local SSD.

| RAM for the search process | Share of the index | Mean ms | ns per page | vs uncapped | Page faults per query |
|---|---:|---:|---:|---:|---:|
| no cap (16 GB machine) | ~47% | 41.0 | 0.391 | 1.00 | 2.7 |
| 8 GB | 27% | 80.5 | 0.768 | 1.96 | 4.9 |
| 4 GB | 13% | 117.6 | 1.120 | 2.87 | 6.7 |

fio, 4 KB random reads one at a time on the local SSD: 0.144 ms (6,827 reads/s).

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| fio read, one at a time | 0.05-0.20 ms | 0.144 ms | Met |
| Time per extra read during search | 0.05-0.25 ms | 19 ms (not a disk time; see below) | Missed |
| 4 GB cap vs uncapped | 1.05-1.40x | 2.87x | Missed |

**Findings:**
- **Page-fault counts do not measure the disk wait on this machine.** Four extra faults per query cannot cost 76 ms at 0.144 ms each.
  - Readahead brings pages in without counting a major fault, and threads then wait on reads in flight.
  - So "time per extra read" is not portable between machines, and E3g's 0.27 ms (also from fault counts) is suspect for the same reason.
- **On this machine search slows much more under a RAM cap than on the runner:** 1.96x at a quarter of the index in RAM and 2.87x at an eighth, against the runner's 1.09x and 1.48x.
  - Its local SSD reads faster one at a time than the runner's network disk, so the difference is not the disk alone. The older CPU, the kernel and readahead settings differ too.
- **Its cores are slow, as expected:** 0.391 ns per page uncapped, against 0.204 on the runners.
- **The decision rule leaves `ns_per_doc` at 0.322:** its measured "time per read" is not below E3g's.
  - The cost stays $46,439/month at 100 queries/s.
- **What this shows about the claim:** time per page at production's RAM share depends on the machine more than expected, from 1.48x to 2.87x of the uncapped time. The gap to $30k at 100 queries/s cannot be closed without measuring on the production server type itself.

## E3i: block skipping in MaxScore (predictions fixed 21 Dec 2026, before the run)

Our block-max MaxScore uses block maxima only to stop scoring a candidate early. Every candidate the essential lists produce is still visited.
- **The change:** at a candidate, if the block maxima of all of the query's lists sum to at most the top-k threshold, no document can enter until the earliest of those blocks ends, so the essential lists jump past it. A failed check is not repeated until that block end is passed or the threshold rises. The bounds are upper bounds, so results are exact; the exactness tests pass.
- **Run:** [scripts/e3i.sh](scripts/e3i.sh) on the laptop. The old and new builds are interleaved three times on 6,980 MS MARCO dev questions with the safe starting threshold on, as in production. The median of each is taken and the results compared.
  - MS MARCO bisected (unpruned), exhaustive and learned routing at 64 ranges and 5/16;
  - FineWeb 1M bisected, exhaustive.

| Prediction | Value |
|---|---|
| New vs old time, MS MARCO exhaustive | 0.60-0.95 |
| New vs old time, FineWeb 1M exhaustive | 0.60-0.95 |
| New vs old time, MS MARCO routed at 5/16 | 0.70-1.00 |
| Results identical | yes, every query |

**Decision rule:** `probe_frac` is multiplied by the routed ratio (new vs old at 5/16), as in E3f.

## E3i result (measured 21 Dec 2026): slower, reverted

- **What was run:** [scripts/e3i.sh](scripts/e3i.sh) on the laptop. Results in [runs/phase3-e3i](runs/phase3-e3i).

| Search | Old ms (median of 3) | New ms | New vs old | Pages scored, old / new | Results |
|---|---:|---:|---:|---:|---|
| MS MARCO, exhaustive | 1.543 | 1.859 | 1.21 | 105,921 / 104,754 | identical |
| FineWeb 1M, exhaustive | 0.428 | 0.501 | 1.17 | 21,080 / 20,367 | identical |
| MS MARCO, routed at 5/16 | 0.816 | 0.948 | 1.16 | 49,826 / 49,520 | different |

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| MS MARCO exhaustive | 0.60-0.95 | 1.21 | Missed |
| FineWeb 1M exhaustive | 0.60-0.95 | 1.17 | Missed |
| Routed at 5/16 | 0.70-1.00 | 1.16 | Missed |
| Results identical | every query | exhaustive yes, routed no | Missed |

**Findings:**
- **Block skipping saved almost nothing: about 1% fewer pages scored.**
  - MaxScore with the safe starting threshold already leaves few candidates that a sum of block maxima can rule out.
  - Checking the sum at every block boundary of every list cost 16-21% more time.
- **The routed results also differed from the old build's, so the change had a bug in the anytime path.** The change was reverted, so the engine and the cost model are as before E3i. The bug was not traced.
- **What this says about the engine:** with the floor in place, the candidates it scores are mostly ones that need scoring. Further gains need cheaper scoring per candidate (decoding, memory layout), not more skipping.

## E3j: decode impacts only when a score is read (predictions fixed 21 Dec 2026, before the run)

A cursor decodes a block's doc ids and impacts together. In MaxScore, the non-essential lists jump to each candidate and often miss it, and the impacts they decoded go unused.
- **The change:** decode a block's impacts on the first `score()` call in it. Results are unchanged by construction; the exactness tests check.
- **Run:** [scripts/e3i.sh](scripts/e3i.sh) as in E3i (old and new builds interleaved three times, with the floor). MS MARCO exhaustive and routed at 5/16, FineWeb 1M exhaustive.

| Prediction | Value |
|---|---|
| New vs old, MS MARCO exhaustive | 0.85-0.98 |
| New vs old, FineWeb 1M exhaustive | 0.85-0.98 |
| New vs old, routed at 5/16 | 0.85-0.98 |
| Results identical | yes |

**Decision rule:** if all three ratios are below 1.0 and the results are identical, keep the change and multiply `probe_frac` by the routed ratio. Otherwise revert it.

## E3j result (measured 21 Dec 2026): no change, reverted

| Search | Old ms (median of 3) | New ms | New vs old | Results |
|---|---:|---:|---:|---|
| MS MARCO, exhaustive | 1.493 | 1.482 | 0.993 | identical |
| FineWeb 1M, exhaustive | 0.408 | 0.421 | 1.033 | identical |
| MS MARCO, routed at 5/16 | 0.786 | 0.786 | 0.999 | identical |

Results in [runs/phase3-e3j](runs/phase3-e3j). 1 of 4 predictions met (results identical); the time ratios were predicted at 0.85-0.98.

**Findings:**
- **Decoding impacts is not where query time goes.** Skipping the impact decode for blocks that are only probed changes nothing measurable. By the rule the change was reverted.
- **The engine spends about 14 ns per scored candidate** (MS MARCO: 1.49 ms for 105,921 candidates), and E3i showed few candidates can be skipped safely.
  - That is a few cache misses per candidate: little left to gain from code changes of this kind.
- **What remains for 100 queries/s** is the server, not the code: core speed, cache size and storage latency of the production machine (E3e, E3h).
