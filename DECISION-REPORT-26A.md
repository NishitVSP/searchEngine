# Decision report 26A (E38-E40): the live serving path, graph reach, and range champions

Round 26A ran on 26 Dec 2026 from 13:59 to 16:45 UTC. It was registered at 8a361e7, before any new endpoint was looked
at ([REGISTRY-26A.md](REGISTRY-26A.md), [docs/registry-26a.json](docs/registry-26a.json)). Code: 6cbea08 (E38),
296f032 (E40, E39 reach, replay panel), 2911c51 (E39 pilot, accounting, demo, fixtures), 1aa1b91 (the production check size input). $0 spent: free GitHub runners
and the laptop (RTX 3050). Numbers are in [runs/phase26a/](runs/phase26a/).

## Answer

- **E38 passes. The measured U path now runs through the live request handler.**
  - On the merged 104.9M-page shard, `se e38-serve --engine u` served 18,000 requests with no error, no missing
    reply and no digest difference from the direct bench.
  - At .85 of closed-loop throughput, served/direct is 0.951 for p99, 1.038 for CPU per request and 1.00 for
    throughput (medians of three paired seeds). The pass rule needed ≤ 1.25, ≤ 1.10 and ≥ .95.
- **The 46-host fleet survives the C0 replay, but a lost host needs the eighth judge.**
  - Healthy 46+7 at 50 q/s passes every screening seed (worst p99 493 ms) and 205/205 guarded cells.
  - With one host lost and 7 judges, 2 of 15 cells miss the 250 ms judge gate.
  - 46+8 passes every named loss and 205/205 guarded cells with the hottest owner lost. That is $26,998 a month
    against $26,697.
  - The CPU margin is thin: the healthy break-even transfer factor is 1.24-1.27, and 1.20-1.24 with a host lost.
- **The graph idea is limited by same-shard reach.** Only 8.2% of the routed-out relevant pages share a shard with one
  of 80 seeds under the fleet's 953-way placement. A local lexical neighbour graph lowered MRR on 400 training queries
  (−.0028). It is not proposed.
- **E40 recovers routed-out relevant pages at the same judge depth.** Held-out results on the 14-shard v1 layout:
  - full dev MRR@10 +.0085 (95% [.0056, .0115]);
  - DL19 nDCG@10 +.0171;
  - DL20 nDCG@10 +.0121.

  This closes 39%, 56% and 39% of the gap to whole-domain search. Every held-out rule passes.
- **The "need ordering" claim is retired.** Ordering by lower bound gives the same lists (dev N − C +.0001). The gain
  comes from the champion candidates, not from the ordering.
- **Production cost of nomination:** Nomination is exact on the production shard and adds 0.71 B/page.
  - At Q+3 it adds 2.0% first-wave CPU (A14 held) but 6.5% physical reads.
  - At Q it adds 6.9% CPU.

  Rule 5 allows 5% each, so it fails on cost. E40 is a measured relevance gain, not a promoted change.

## 1 · E38: the live handler on the 104.9M-page shard

Runner [51959197251](https://github.com/NishitVSP/searchEngine/actions/runs/51959197251) ran at commit 6cbea08 on an
AMD EPYC 7763 with 4 vCPUs (2 cores × 2 threads).
- **Setup.** Each cell gets a fresh memory group (2,906 MiB, no swap) after a cache drop. The server runs 4 workers
  with a bounded queue of 256.
- **Boundary.** The server boundary runs from the request line read to the reply written. Client latency is reported
  separately, counted from the intended arrival.

**Which command serves U.**
- `se e38-serve --engine u --manifest M --stamp S` (multi-worker) and `se e17-serve --engine u` both go through
  `e38::Server::handle`, which calls `Index::e31_request` with U, proof and one no-floor retry.
- Strict U refuses to start without a manifest. It also rejects a stale generation, a route outside 0..64 and malformed
  fields.
- **Older paths.** `se e17-serve` with its default `--engine legacy` is kept only to replay 25A. `se serve` is the old
  interactive demo.

**Exactness.** `e31-check` found zero mismatches on four cohorts: Q+3 on 1,000, Q on 1,000, Q+3 on the 2,000
confirmation set and Q+3 on the held-out 2,000 load set. It compares domain, first pass, accepted reply, bounds,
features and single-shard plan + repair.
- Retries were 5/1,000 (Q+3) and 9/1,000 (Q). All were proven after the retry.
- Every served digest equals the direct bench digest for the same ordinal: 6 closed-loop cells of 1,000 and 6
  open-loop cells of 2,000.
- **Load cohort.** 2,000 queries, taken from the confirmation set after removing 0 ID and 1 normalized-text collision,
  then filled from unused dev queries.
- **Generation stamp.** Every generation file was streamed and recorded. The 25B manifest has no per-file digests, so
  the stamp records them (`checked_against_manifest: false`). The manifest itself re-verified all 68,904 stored range
  maxima.

| Closed loop, 4 workers (3 alternating pairs) | Throughput served/direct | CPU/request served/direct | Read MB/request direct / served |
|---|---:|---:|---:|
| U-Q+3 | 0.990 | 1.011 | 3.83 / 3.89 |
| U-Q | 0.995 | 1.019 | 3.01 / 3.06 |

| Open loop (load cohort, 2,000) | Seed | p99 served / direct (ms) | Ratio | CPU ratio | Throughput ratio |
|---|---|---|---:|---:|---:|
| .85 × 107.1 req/s | 38111 | 473.9 / 436.5 | 1.086 | 1.038 | 1.002 |
| | 38112 | 222.9 / 234.4 | 0.951 | 1.036 | 1.004 |
| | 38113 | 346.7 / 581.1 | 0.597 | 1.042 | 1.000 |
| .60 × 107.1 req/s | 38111-38113 | median ratio 0.967 | | 1.049 | 1.00 |

- **Open-loop p99 is dominated by burst queueing.** Its run-to-run spread is larger than the served-versus-direct
  difference. A01 (forecast 1.00-1.25) is therefore a miss below the interval, not evidence that the server is faster.
- **CPU cost of the handler.** It adds 1-5% per request (parse, queue, reply), within A02.

**A demonstration a reviewer can run** (`python3 scripts/serve_demo.py`, local v1 shard 0, 1,600 training requests):
- 1,600 served, 0 errors, 5 retried; ordinal 0 is a normal reply and ordinal 109 a retried one;
- 1,600 of 1,600 digests equal the direct path, and `e31-check` finds 0 mismatches;
- a stale generation is rejected (`stale generation deadbeef`), as is route 99 (`route names a range outside 0..64`);
- strict U without a manifest refuses to start.

Without the local inputs, the command prints the list it needs and exits 0. Nothing is downloaded.

**SMT (A03, X11).** The attempt-2 runner was
[51966356537](https://github.com/NishitVSP/searchEngine/actions/runs/51966356537), an Intel Xeon Platinum 8573C with
4 vCPUs; siblings 0-1 and 2-3 were verified and no CPU quota was set. U-Q+3 ran on the same 1,000 requests with pinned
workers, three rotated repetitions.

| Pinned workers | Hot compute (in RAM, 0 MB read) req/s | CPU ms/req | Capped service (2,906 MiB) req/s | CPU ms/req |
|---|---:|---:|---:|---:|
| one CPU | 194.6 | 5.13 | 51.9 | 7.34 |
| two siblings, one core | 246.3 | 8.12 | 93.2 | 9.23 |
| two cores, one thread each | 393.8 | 5.08 | 99.2 | 7.66 |
| four (both pairs) | 489.4 | 8.03 | 105.7 | 9.54 |

- **The SMT gain.** A busy core's throughput gain is h = 246.3 / 194.6 = **1.265 (A03 held)**. The identity
  h ≈ 2c1/c2 gives 1.264. Four workers over two spread cores give 1.243, and the same identity 1.264.
  Repetitions vary ≤ 1.2%.
- **Capped service is I/O-bound.** The second worker hides fault latency (1.80×), and four workers add only 6.6% over
  two cores.
- **The runner CPU differs between runs.**
  - The E38 pairs ran on an AMD EPYC 7763: 14.3 ms of CPU per Q+3 request at 2,906 MiB, 6.0 s of it system time.
  - The SMT run used an Intel 8573C (9.5 ms at four workers).
  - The frozen 25B traces came from EPYC 9V45 runners (8.2 ms).

  The transfer factor g is therefore defined relative to the 25B runner, and a different runner type can move the
  per-request CPU by up to 1.7×.
- **Which SMT denominator applies.** The replay divides 25B's four-worker work (8.20 ms) by 16 × 1.31. Those four
  workers were not fully occupying their siblings (about 1.2 of 4 vCPUs busy in 25B), so the directive's model B
  (W2 / 32) does not apply.
  - **Model A** starts from 25B's one-worker work (6.36 ms) with the measured h = 1.265. It needs 0.80× the replay's
    host time. Under it, the healthy break-even would be g ≈ 1.54-1.58 and the lost-host one 1.49-1.54.
  - The two hardware sources differ, so this alternative is indicative. The report keeps the replay as run, which is
    conservative.

## 2 · Fleet rows on the C0 replay (laptop, frozen 25B traces)

**Inputs.** U Q+3 with REP-Q3 repairs, 25C's C0 schedule, 60 misses/s, 1,800 s burst arrivals, SMT 1.31, full judge
transfer and 40 repairs. Screening seeds are 38201-38205; the guard uses 41 rate ticks × confirmation seeds
38301-38305. The gates are the original judge-stage p99 < 250 ms, through-judge p99 ≤ 1 s, utilizations < 1 and no
queue growth.

| Row (50 q/s unless stated) | Passing seeds | Worst p99 ms | Worst judge p99 ms | First failing resource |
|---|---:|---:|---:|---|
| 46+7 healthy, g=1 (A05) | 5/5; guard 205/205 | 493 | 210 | - |
| 46+7, g=1.24 | 5/5 | 939 | 224 | - |
| 46+7, g=1.27 / 1.30 / 1.33 | 3/5 / 1/5 / 0/5 | 1,052 / 1,180 / 1,330 | ≤ 236 | search CPU (p99 > 1 s) |
| 46+7, bank-0 hottest lost / bank-1 hottest / light host | 4/5 / 5/5 / 4/5 | 558 / 552 / 560 | 253 / 237 / 254 | judge |
| 46+8, each of those losses (A06: hottest) | 5/5 each; guard 205/205 | 529 | 175 | - |
| 46+8 hottest lost, g=1.20 / 1.24 | 5/5 / 2/5 | 965 / 1,121 | 185 | search CPU |
| 48+7 at the historical A transfer | 5/5 | 933 | 224 | - |
| 75 q/s Q, 46+9 | 5/5 | 384 | 219 | - |
| 100 q/s Q, 60+12 | 5/5 | 309 | 164 | - |
| 46+7, cache 30% / 0% | 0/5 / 0/5 | 703 / unstable | 318 / - | judge |
| 46+7, repairs 0 / 80 | 5/5 / 5/5 | 266 / 632 | ≤ 204 | - |
| 46+7, SMT 1.15 / 1.0 (g=1) | 5/5 / 1/5 | 697 / 1,228 | ≤ 229 | search CPU |

- **One factor.** The CPU result moves with the combined factor g × 1.31 / SMT. SMT 1.15 at g=1.15 reproduces SMT 1.0
  at g=1 exactly (p99 1,227.6 ms in both), so A03's sibling measurement decides how much of g is left.
- **Judge speed sweep, 0.60-1.20 × the device service time.** The smallest number of billed GPUs that passes 5/5:

  | Load | Full transfer, factor .6/.7/.8/.9/1.0/1.1/1.2 | No transfer |
  |---|---|---|
  | 50 | 6/6/6/7/7/8/8 | 6/6/7/8/8/-/- (none ≤ 8) |
  | 75 | 9 at every factor up to 1.0; none ≤ 9 above | 9 up to .8 |
  | 100 | 12 up to 1.1 | 12 up to .9 |

- **Disk-inclusive check** (the directive's hot-owner formula, decimal MB, f = E38's measured 3.83 MB per Q+3 shard
  request, 3.01 for Q). The first wave alone needs this much on the hottest owner:

  | Row | Need | Headroom per miss at 6 GB/s, for repairs, evidence and E40 |
  |---|---:|---:|
  | 50 q/s 46+7 | 4.83 GB/s | 19.5 MB |
  | 50 q/s 46+8, one host lost | 5.06 GB/s | 15.7 MB |
  | 75 q/s 46+9 | 5.70 GB/s | 3.4 MB |
  | 100 q/s 60+12 | 5.79 GB/s | 1.8 MB |

  Every row fails at 3 and 4.5 GB/s and fits at 7.5. Repair and evidence reads are unmeasured, so no all-in disk claim
  is made. The 100 q/s row is the tightest: its first failing resource is likely disk.
- **Bills under matched assumptions** (25B prices; $367.08 per index host, $301.26 per judge GPU):
  - 50 q/s: 46+7 $26,697 healthy only; 46+8 $26,998 with failover; 48+7 $27,431.
  - 75 q/s Q: 46+9 $27,300.
  - 100 q/s Q: 60+12 $33,341.

## 3 · E39: graph reach and the neighbour pilot

**Opportunity before any graph score** (training 1,600, binary labels):
- 109 queries have a whole-domain positive that R misses (110 targets).
- Coverage: O(H ∪ R) − O(R) = .067 (A08).
- **Same-shard reach.** From the best 8 judged seeds of R[:80], 37 of 110 targets share one of the 14 v1 shards
  (A07 = .336). Under the fleet's 953-way placement the median accessible fraction from 80 seeds is .082 (64 salts;
  uniform model .081). That is below the .25 needed to propose a local-only graph.

**Reduced two-wave pilot** (first 400 training queries, never validation).
- **Neighbours.** Each seed's five terms come from its first 240 tokens on its own shard, by (1+ln tf) ×
  ln((N+1)/(df+1)). Its neighbours are the top 8 hits of those terms.
- **Lists.** Up to 64 neighbours are added after R[:80], and the rest of R completes the 160.

| Arm (400 train) | MRR@10 | − R [95%] | Positive pools | New positives in H / beyond H |
|---|---:|---|---:|---|
| R (judged in two waves of 80; a pointwise judge, so equal to single-pass R) | .3450 | - | 277 | - |
| R80: judged prefix 80, then R[80:] in original order | .3378 | −.0072 | 277 | - |
| L: local neighbours (A09) | .3422 | −.0028 [−.0102, +.0035] | 276 | 2 / 4 |
| G: same terms on all 14 shards | .3540 | +.0091 [−.0067, +.0257] | 293 | 13 / 10 |
| H: whole domain | .3675 | +.0226 [+.0050, +.0411] | 301 | - |

- **The local pilot is not viable.** It needed ≥ 2 net pools and +.005 MRR: it lost one pool and .0028.
- **Edges.**
  - 15% of local edges repeat a seed-wave page, and 21% are already in R's 160.
  - 84% of the merged 14-shard top 9 (24,056 of 28,800 slots for 3,200 seeds) live on another shard than their seed.

  So a page's lexical neighbours are mostly not co-located with it.
- **Cost.** It scored 29,310 second-wave pairs. Medians per seed were 22 µs extraction, 25 µs term selection and 59 µs
  local query. A global query took 44 µs per shard on the 631k-page shards.
- **Construction proxy** (631k-page shard, 1,024 random pages, seed 39080): 0.145 CPU ms per page single-threaded
  (3,128 pages/s cold) and 34,233 pages/s on 4 workers warm.
  - By the directive's formula that is 0.35 host-months for 100B pages.
  - It does not transfer: lists on a 104.9M-page shard are about 166× longer, and the query step dominates.

**Answer to "what limited the graph":** same-shard reach. The 14-shard version hints at a gain but is not significant
on 400 queries, and its neighbours sit on other shards. A 953-way fleet would need cross-shard edges, which is the
expensive case.

## 4 · E40: range champions

**Mechanism.** For every range the router left out, each long list keeps its four highest-impact pages and the fifth
impact as a cap. Short lists (df below the density-scaled 4,096) are exact.
- Each shard sends its 8 best proposals by lower bound, with upper bounds from the caps.
- The coordinator completes up to 64 proposals exactly, ordered by need (the number of caps needed to cross the
  160th accepted key T0) or, in control C, by lower bound.
- It merges them with R by the canonical key and certifies a prefix.
- The judge (MiniLM-L6 fbf9045, fp32) reranks the same 160.

| Set (queries) | R | N | N − R [95%] | One-sided lower | C | P (Q+4) | H | Gap to H closed |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Training (1,600) | .3356 | .3417 | +.0061 [+.0003, +.0122] | +.0011 | .3417 | .3374 | .3549 | 31% |
| Locked (400) | .3135 | .3274 | +.0139 [+.0026, +.0275] | | .3274 | .3133 | .3358 | 63% |
| Dev (6,980) MRR@10 | .3520 | .3605 | +.0085 [+.0056, +.0115] | +.0060 | .3604 | .3558 | .3739 | 39% |
| DL19 (43) nDCG@10 | .7129 | .7299 | +.0171 [+.0042, +.0342] | +.0056 | .7299 | .7215 | .7435 | 56% |
| DL20 (54) nDCG@10 | .6660 | .6780 | +.0121 [−.0004, +.0293] | +.0008 | .6780 | .6692 | .6968 | 39% |

R and H reproduce the 24E values exactly (dev .35199 / .37394, DL19 .71285 / .74346, DL20 .66596 / .69678).
- **Against the 320-page reference.** Q+3/320, which doubles the judge's work, gives dev .3625, DL19 .7193 and DL20
  .6793. N at 160 matches it on DL20, beats it on DL19 and is .002 below it on dev.

**Recovery or exchange? Both.**
- **Recall@160 of known positives rises** on dev from .641 to .660 (H .699). 134 more queries have a positive in their
  pool (4,582 → 4,716, H 4,994).
- **Where the new positives come from.** Of the 191 new positive pages on dev, 187 are also in H's 160 and 4 are beyond
  it.
- **There is also exchange.** On dev, 205 queries gain and 212 lose: the completed champions displace some R pages
  from the 160, or outrank the relevant page in the judge's order. The mean gain comes from the size of the wins.
  DL19 has 9 wins and 3 losses; DL20 has 10 wins and 5 losses.
- **Overlap and fallback.** No lexical-overlap violation. H − R inside the routed domain is 0. The scratch fallback hit
  14 of 97,720 shard-queries.
- **Certified prefix.** The merged list proves its first 18.3 positions on average; 552 dev queries are certified to
  160.

**Controls.**
- **C (lower-bound ordering).** It differs from N on 2 of 6,980 dev queries. A18 held, but the attribution rule
  (N − C ≥ +.001 with lower bound > 0) fails, so the need-ordering claim is retired.
- **P (Q+4/160, one more range).** It gains about half as much. N − P on dev is +.0047 [+.0017, +.0077], which clears
  the ≥ .002 bar. P's production cost was not measured, so there is no efficiency claim against P.
- **B (unguided backfill matched on completed documents).** This is the training control. It gains +.0036 on training
  against N's +.0061. It is also emitted for held-out sets; those values (dev .3560, DL19 .7300, DL20 .6738) are
  descriptive and were not a registered comparison.

**Judge reuse validation.**
- **Training.** 100 full R lists, 16,000 pairs, max |Δlogit| 1.0e-5, ordered top ten identical in 100/100.
- **Dev.** 100 lists, 16,000 pairs, max 9e-6, 100/100.
- **New pairs scored.** 67,952 for training, 17,616 for the locked set and 18,465 for dev; DL19 and DL20 were small.

**Production (A14 and rule 5).** Runner [51962088594](https://github.com/NishitVSP/searchEngine/actions/runs/51962088594)
ran on an Intel Xeon Platinum 8370C with 4 vCPUs, at commit 296f032, on the merged shard. The rule fixed before any
result was: use the first complete run, and the 100-query hedge only if it fails. The first run completed, so the hedge
([51972696889](https://github.com/NishitVSP/searchEngine/actions/runs/51972696889)) was cancelled unread.

- **Sidecar.** 128 + 68,904 lists × 64 ranges × 17 B = 74,967,680 B, or 0.714 persistent B/page. The co-located
  placement still fits 46 hosts.
  - It was built in one streaming pass: 172 s wall, 162 s CPU (134 user, 28 system), uncapped.
  - The 11.2 GiB maximum RSS is mostly mapped postings.
- **Nomination is exact.** Sidecar plus kept short lists equals the oracle (cutoff 4,096) on 1,000 of 1,000 requests
  at Q+3 and at Q, with 0 fallbacks.
  - Each shard request sends 8.0 proposals, a 214 B message.
  - U's own first-wave reply is unchanged in every paired cell: the digests are identical.
- **Paired cost (E / U),** four workers, memory-capped, alternating order:

  | Condition | Rounds | Paid CPU/request | Physical reads/request | p99 service |
  |---|---:|---:|---:|---:|
  | Q+3, 2,906 MiB | 3 | **1.020** (A14) | **1.065** | 1.045 |
  | Q, 2,906 MiB | 3 | **1.069** | 1.000 | 0.959 |
  | Q+3, 2,615 MiB | 1 | 1.045 | 1.055 | 1.031 |
  | Q+3, held-out confirmation 2,000 | 1 | 1.035 | 1.072 | 1.086 |

  There was no OOM, and peaks equal the caps.
- **Rule 5 fails on cost only:** reads at Q+3 (1.065) and CPU at Q (1.069) exceed 1.05. p99, memory and persistent
  bytes pass.
- **Likely causes, unverified and left for a registered round:**
  - The sidecar is mapped with default readahead, so a cold 1,088-byte list record can fault in up to 128 KiB. The
    excess at Q+3 is +0.22 MB per request.
  - At Q the router leaves more ranges out, so nomination scans more records: +0.62 ms per request, against +0.21 at
    Q+3.
- **Fleet effect of the measured overhead.**
  - **CPU.** +2% first-wave CPU at Q+3 sits inside the g margin.
  - **Disk.** The first-wave need rises from 4.83 to 5.14 GB/s healthy and from 5.06 to 5.39 with a host lost. That
    leaves 14.3 and 10.2 MB per miss at 6 GB/s for repairs, evidence and completions.
- **Not measured:** a production completion batch (the no-network worst local batch) and its reads. The completion
  price below is a CPU-conservative replay only.

**Fleet effect.** Even charging each of the 64 completions as a full repair contact (40 → 104 contacts per parent),
46+7, 46+8 with the hottest owner lost and 48+7 all pass 5/5 on C0 at g=1, worst p99 880 ms. With 8 shards × 8
completions (48 contacts), the worst p99 is 560 ms. This is conservative for CPU, because a completion scores 8 pages
where a repair re-runs a shard. The completion reads are unmeasured and count against the disk headroom above.

## 5 · Forecasts (registered at 8a361e7)

| ID | Forecast | Measured | Status |
|---|---|---|---|
| A01 | 1.00-1.25 | 0.951 | missed (below) |
| A02 | 1.00-1.14 | 1.038 | held |
| A03 | 1.02-1.40 | 1.265 | held |
| A04 | 3.15-4.80 MB | 3.83 | held |
| A05 | 320-900 ms | 493 | held |
| A06 | 4-5 of 5 | 5 | held |
| A07 | .25-.70 | .336 | held |
| A08 | .010-.090 | .067 | held |
| A09 | −.020 to +.008 | −.0028 | held |
| A10 | 2-45 | 44 | held |
| A11 | −4 to +18 | +24 | missed (above) |
| A12 | 1-22 | 8.82 | held |
| A13 | −.003 to +.009 | +.0061 | held |
| A14 | 1.005-1.15 | 1.020 | held |
| A15 | −.002 to +.008 | +.0085 | missed (above) |
| A16 | −.010 to +.016 | +.0171 | missed (above) |
| A17 | −.011 to +.019 | +.0121 | held |
| A18 | −.002 to +.003 | +.0001 | held |

## 6 · Stop rules and gates (in order)

1. Discoverability: 44 rescuable (≥ 8) and 110 missing targets (≥ 20); fallback 0% on training; no proof or exactness
   failure. **Pass.**
2. Net positive-bearing pools N − R +24 (≥ 5) with no overlap violation. **Pass.**
3. Judge reuse: 16,000 pairs and 100 lists, max error 1.0e-5, identical top ten. **Pass.**
4. Training N − R +.0061 (≥ .003); on the locked 400, N − R +.0139 and N − C 0 (each ≥ −.002). **Pass.**
5. Production: Paid CPU 1.020 at Q+3, but 1.069 at Q (fail); reads 1.065 at Q+3 (fail), 1.000 at Q; p99 1.045 and
   0.959; no memory failure; 0.714 persistent B/page; nomination equals the oracle on 2,000 requests. **Fail, on cost
   only.** The v1 relevance result stands separately, and the held-out judging had finished before this result
   existed.
6. Held-out, in the fixed order:
   - N vs R: dev +.0085 with a one-sided lower bound of +.0060; DL19 +.0171 and DL20 +.0121, each ≥ −.003, mean
     +.0146 ≥ .005. **Pass.**
   - N vs C: +.0001 with a lower bound of 0. **Fail:** the need ordering is retired.
   - N vs P: +.0047 ≥ .002, with P's cost unmeasured. **Relevance pass, no efficiency claim.**

- **E38 pass rule: pass.** No mismatch, no unresolved request, no fallback, the same boundaries, and ratios at .85 of
  0.951 for p99, 1.038 for CPU and 1.00 for throughput, all three seeds valid.
- **E39 pilot viability: fail.** There is no graph adoption.

**Promotion.** E40 is a candidate, not the default. The handoff requires these before replacing the default: v2 at
equal depth, a production-layout document check, both economic views, one-GPU-down queues, the exact implementation and
a measured rollback.

## 7 · Measured, simulated, projected

- **Measured on the 104.9M-page shard (free runner):**
  - the serving handler, the direct bench, reads, exactness and (on the attempt-2 runner) SMT;
  - the sidecar build and the first-wave nomination cost.
- **Measured on the laptop, 14-shard v1 (8.8M passages):**
  - all relevance numbers, judge validation and the pilot;
  - the construction proxy on the 631k-page shard.
- **Simulated:** the C0 replay of 953 shards on 46-60 hosts, from frozen 25B per-query traces.
- **Projected:**
  - runner CPU to the target server (g) and the judge device time (transfer);
  - disk bandwidth (3-7.5 GB/s);
  - the 40% result cache (cited from published query-log studies);
  - prices.
- **Not done:** no 953-way service was run, and no 100B-page fleet exists.

## 8 · Reproduce

```bash
python3 scripts/verify.py --claims-only    # fixtures, mutations, placement, disk, cohorts, bootstrap, ledger, claims
python3 python/test_e40.py                 # the directive's three fixtures + negative mutations (stdlib only)
python3 scripts/serve_demo.py              # the live handler on a local shard, or the list of inputs it needs
gh workflow run e38                        # E38 on the 104.9M shard (add -f only=smt for the SMT cells)
gh workflow run e40-prod                   # E40 sidecar, production nomination check and paired cost cells
```

The laptop steps are in `scripts/` and `python/`: e40v1 per shard, then `e40_eval.py merge`,
`e40_judge.py prep/validate/score`, `e39_reach.py`, `e39_pilot.py`, `e38_replay.py run TRACES OUT panel|gpu|gsweep|
gloss|e40load|guard:NAME` and `e26a_summary.py`.

## 9 · Misses, failed attempts, exposure

- **Misses:**
  - A01 is below its interval (open-loop p99 noise).
  - A11, A15 and A16 are above theirs: E40 did better than forecast.
  - Failed gates:
    - production rule 5 (cost);
    - the N − C attribution (need ordering retired);
    - the pilot's viability;
    - 46+7 with one host lost (judge).
  - A03's runner CPU (Intel 8573C) differs from the E38 pairs' (EPYC 7763).
- **Failed attempts:**
  - The first E38 SMT step stopped on a topology probe: a `cat` of a missing cgroup file under `set -e`. No SMT cell
    ran. The probe was made tolerant and only that step was rerun
    ([51966356537](https://github.com/NishitVSP/searchEngine/actions/runs/51966356537)), as attempt 2.
  - The first `e40v1` launch used the wrong subcommand name and printed usage.
  - A first cache-validation design was too strict (10 lists qualified) and was replaced by the registered
    direct-rescore check before any score was read.
- **Exposure to test labels.** The locked 400 had been used before (treated as previously used). Dev and DL19/DL20
  were scored once, after every training and locked gate had passed. Nothing was tuned on them. The pilot used training
  only.
- **Resources.** About 4.2 runner-hours. The laptop used 0.9 GB of new files (D: free stayed ≥ 9.7 GB; the WSL disk
  grew 0.4 GB). GPU peak was under 1 GiB. Nothing was downloaded.

## 10 · Next decision

The largest remaining uncertainty is the CPU transfer factor. A single factor g × 1.31 / SMT decides whether 46 hosts
hold with a host lost (break-even 1.20-1.24). Three runner models in one night gave 8.2, 9.5 and 14.3 ms per Q+3 request, so the runner is not a
stable unit.

**Decision for the owner:** either buy one short session on the target server to measure g and h for this workload
(about €130 with setup, outside the $0 budget), or keep the 50 q/s bill labelled conditional: 46+8 at $26,998 while
g × 1.31 / h ≤ 1.20.

The engineering follow-up within $0 is E40's cost: random-access advice on the sidecar and a bounded record scan at Q,
registered and re-measured on a runner before any default change.

## Erratum (27 Dec 2026, from the 27A price audit)

- **The judge GPU price.** §2 gives "$301.26 per judge GPU". The cost model prices a GEX45 at ($249 + $1.90 IPv4) ×
  1.20 contingency = **$301.08**, and that is the marginal figure every bill used. The 46+8 bill is unchanged:
  $26,697.03 + $301.08 = **$26,998.11**.
- **The 75 and 100 q/s rows.** They were derived from rounded anchors ($29,502 and $37,012). From the unrounded
  frontier components they are **$27,299.19** (75 q/s Q, 46+9; printed $27,299.52) and **$33,341.55** (100 q/s Q, 60+12;
  printed $33,341.20). The regression is `python/test_e45.py`.
