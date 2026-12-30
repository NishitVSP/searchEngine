# DECISION REPORT 28E · replicate D, finish Tall, reduce disk traffic

- **Campaign clock.** T0 2026-12-29 17:47:58 UTC; experiments end 2027-01-02 17:47:58 UTC; hard stop 2027-01-03 17:47:58 UTC.
- **Registration.** baf95da (coverage extension, burst budget, E68 pilot and branch rule, job designs, ladder, N02–N16;
  E67 amendment A2 / T11 before any Tall statistic). Job-3 registration 2759f1c. Earlier: 28D 1271586, E67 34cff13.
- **Jobs.** Job 1 (E65) 52583073108; job 2 (A1) [52684038337](https://github.com/NishitVSP/searchEngine/actions/runs/52684038337);
  job 3 (E68 screen) [52690020082](https://github.com/NishitVSP/searchEngine/actions/runs/52690020082). Cap four.
- **Spend.** $0: free standard runners and the laptop.
- Labels: **measured** (timed on a runner), **simulated** (queue replay of frozen traces), **analytical** (static
  arithmetic), **projected** (100B pages). R3's replies are unchanged on every audited request; the fleet is a projection.

## Best verified result and the binding inequality

**R3 with D (exact list-end hints, range clipping, direct-start cursors) serves 58 q/s on 46+8 for $26,998.11 per 30
days ($179.59 per million searches)**, with byte-identical R3 replies:
- D's CPU and read ratios to B replicated on three standard runners (paid CPU .74–.84, reads .90–.92; 0 reply
  differences in 222,000 timed responses across the three jobs);
- the queue replay passes all 4,100 cells of the mandatory 20-state grid at 58 (worst p99 .494 s, judge .218 s);
- static disk (5.65 GB/s at the worst loss), static CPU (.53) and the E56 one-second test pass at 58.

It is a projection to 100B pages: measured engine ratios, simulated queue, analytical disk. It assumes storage that
reads like jobs 1–2's; on job 3's storage stack the same engine reads 2.07× the bytes and no row passes.

**Not met:** 100 q/s under $30,000 (50+12 at $29,670.75 needs ≤ 2.377 MB first-wave reads per shard request; D reads
3.597, a 33.9% gap) and the 75 q/s / $28,500 milestone (48+10 at $28,334.43 needs ≤ 3.098 MB; 13.9% gap). The binding
resource at both is the hottest index host's disk, in sustained windows. Lazy opening (Ld) cut D's reads by ~4%; it
passes the systems gates against B on one job but not its own registered mechanism gate, and was not confirmed.

**Ladder:** 65 q/s on 50+12 is the highest verified grid point ($29,670.75; $176.11 per million searches): static,
E56, judge guard and the full 4,100-cell band all pass. 60 q/s on 48+10 passed its screens; its band is unfinished.

## A1 · D replicated (measured, job 2)

Fresh standard runner (AMD EPYC 9V45, job 1 ran on a 9V74), source 03fb4cb, BD DB BD DB BD measure and BD DB load,
14 timed cells, 18,000 timed responses: 0 capture, audit or retry mismatches, no invalid cell.

| Within-block median D/B | Paid CPU | Process CPU | Physical reads | Client p99 | Blocks with lower paid CPU |
|---|---:|---:|---:|---:|---:|
| Job 1 measure (10 blocks) | .80476 | .79724 | .91810 | .95188 | 10/10 |
| Job 1 load (10 blocks) | .81592 | .80991 | .90436 | .79570 | 10/10 |
| **Job 2 measure (5 blocks)** | **.84208** | .83719 | .90773 | .94318 | **5/5** (≥ 3 required) |
| **Job 2 load (2 blocks)** | **.81221** | .80722 | .90203 | .92121 | **2/2** (≥ 2 required) |

Gates (paid ≤ .85, reads ≤ 1.00, p99 ≤ 1.10, both cohorts of both jobs) all pass; the separate replication predicate
(`python/e28e_a1.py`, keyed by each job's arm manifest) passes. The job-2 measure paid ratio .842 is the closest margin
(.008 below the gate). Two load pairs are limited evidence. D remains a CPU-only survivor (no systems survivor: reads
are .90–.92 of B, not ≤ .90 with the block rule).

**Conservative frontier inputs** (used for every new fleet row): first-wave reads **3.597444096 MB** per shard request
(the larger of the four absolute cohort medians: job 1 load; job 2 measure/load 3.441/3.589) and process ratio
**.83719** (job 2 measure; the others .797/.810/.807). The ratio multiplies only the first-wave U search term.

## Coverage of the A2 band (audit)

All 2,870 archived A2 cells have billed = 8 and no explicit active count, so `e34_replay.cell` ran them with **7 active
judges**: C0 and spread, healthy and lost 0/10/23, both CPU views. No cell had 8 active judges; none tested the static
worst loss (host 13 of 46). A2 stands as recorded with that literal coverage; spread earns no deployment credit.

## Coverage extension at 58 q/s on 46+8 (simulated queue, frozen traces)

Registered at baf95da before any cell. Conservative replicated inputs (3.5974 MB, process ratio .83719 on the U
first-wave term only); every cell carries an explicit active-judge count; Python `e34_replay.cell` path; config sha256
ce489cde…, traces 43b7fa68… (the frozen 25B traces). 20 states × 205 cells (41 ticks ±1 miss/s in .05 steps × seeds
49201–49205) = **4,100 cells: 4,100 pass, every state 205/205.**

| Judges active | CPU view | Placements (C0) | Worst p99 | Worst judge p99 | Max host utilization |
|---|---|---|---:|---:|---:|
| 8 of 8 | historical | healthy, lost 0/10/13/23 | 470.6 ms | 158.2 ms | .624 |
| 8 of 8 | matched | healthy, lost 0/10/13/23 | 355.2 ms | 158.5 ms | .552 |
| 7 of 8 | historical | healthy, lost 0/10/13/23 | **493.6 ms** (lost 23) | **218.2 ms** | .624 |
| 7 of 8 | matched | healthy, lost 0/10/13/23 | 384.0 ms | 213.6 ms | .552 |

One judge down and one index host lost at the same time is included (7-of-8 rows with a loss). The static worst loss
(host 13) is now covered. Spread placement is not part of the deployment claim. N15 (.494 s in [.32, .98]) and N16
(.218 s in [.16, .2499]) held. **58 q/s on 46+8 is the highest verified grid point, now on replicated inputs and the
full mandatory grid** (simulated queue; static disk and E56 analytical; the storage-stack caveat below applies).

## Burst budget (analytical E56 extension; the original e56_disk stays the oracle)

The parameterized extension (`python/e28e_burst.py`) reproduces the A2 certificate exactly (D at 3.597444096 MB, 58 q/s,
lower bounds 0–196 against 1,240) and the 27C control (3.89 MB: 2 of 5 seeds excluding C0 lost 0). The original
`e56_disk` hard-codes 46 hosts, so it validates the extension only at 46 hosts.

| Row | E56 at D's 3.597 MB (upper tick, all states) | Largest MB the test permits (healthy / worst loss) | Static break-even | Engineering target | Cut needed |
|---|---|---:|---:|---:|---:|
| 58 q/s, 46+8 | 0/5 seeds exclude (late-parent lower bounds ≤ 254 vs limits ≥ 1,240) | 3.992 / **3.801** (loss 13) | 3.821 | 3.801 (E56) | none |
| 75 q/s, 48+10 | 5/5 exclude in every state | 3.289 / 3.125 (loss 0) | **3.098** | 3.098 (static) | **13.9%** |
| 100 q/s, 50+12 | 5/5 exclude in every state | 2.555 / 2.422 (loss 26) | **2.377** | 2.377 (static) | **33.9%** |

The exclusion predicate is monotone on every 21-point grid, so the bisection (to < .005 MB) is valid. Passing E56 is
necessary only; it is not a latency guarantee.


## Fleet, price and limits (analytical static stage; conservative replicated D inputs)

Inputs: 3.597444096 MB first-wave reads per shard request and process ratio .83719 (A1); 40% cache; 6 GB/s per host;
two replicas; R3 unchanged (frozen E21-Q+3, E31 U, m = 4, depth 160, E13g judge). Bills are the 27A marginal quotes per
30 days; dollars per million searches = bill / (2.592 × q).

| q/s | Fleet | Bill / 30 days | $ per million | q/s per $1,000 | Peak misses/s | Hottest-host disk (worst loss) | Break-even MB | Static CPU max | Static |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 50 | 46+8 | $26,998.11 | 208.32 | 1.852 | 61.0 | 4.88 GB/s (loss 13, owner 23) | 4.429 | .456 | pass |
| 58 | 46+8 | $26,998.11 | 179.59 | 2.148 | 70.6 | 5.65 GB/s (loss 13, owner 23) | 3.821 | .528 | pass |
| 75 | 48+10 | $28,334.43 | 145.75 | 2.647 | 91.0 | **6.95 GB/s** (loss 0, owner 24) | 3.098 | .649 | **fail** |
| 100 | 50+12 | $29,670.75 | 114.47 | 3.370 | 121.0 | **9.03 GB/s** (loss 26, owner 1) | 2.377 | .842 | **fail** |

Stress rows (static only; hottest-host GB/s and break-even MB): at **58** a 30% cache (6.58 GB/s, 3.28 MB), 4.5 GB/s
disks (2.86 MB) and the joint stress (6.66 GB/s, 2.41 MB) all fail; doubled repair bytes pass (5.72 GB/s, 3.78 MB). At
**50** a 30% cache passes (5.68 GB/s) but 4.5 GB/s disks fail (3.31 MB). The no-GPU-transfer row changes judge
latency only (no disk term); it is covered by the judge guard, not here. Explicit disk-queue sensitivity is not added
to the completion-time replay (no double charge).

**Why 75 and 100 fail.** Physical reads at the hottest index host, not CPU (.65 / .84) and not judges (10 billed pass
the 25A J1 guard at 75; 12 at 100). At 75 the binding state is index host 0 lost with owner 24 at the upper tick: D
must read 13.9% fewer bytes per shard request (3.597 → 3.098 MB). At 100 it is host 26 lost, owner 1: 33.9% fewer
(→ 2.377 MB). Ld's job-3 ratio (−4.1% vs D) covers neither. On job 3's storage stack every row fails, 50 included.

Window diagnostic (`runs/phase28e/windows.json`; E56 extension, upper tick, worst loss, seeds 49101–05, 0.5–30 s
windows): the share of windows in which some host demands more than 6 GB/s is **.434–.454 at 75** (picked windows mostly
on host 24, then 25–31) and **.644–.650 at 100** (hosts 0 and 1), against .002–.014 at 58, where the late-parent lower
bounds (81–253) stay far below the p99 limits (≈ 1,260). The 75 and 100 misses are sustained overloads of a few owners,
not rare bursts. Adding hosts helps slowly: at D's bytes the static disk check first passes at **58 index hosts for 75
q/s ($32,005.23 with 10 judges)** and **74 for 100 q/s ($38,480.67 with 12)**, both over $30,000 and neither verified
beyond static disk and CPU (`runs/phase28e/fleet-static-larger.json`). Within budget, the bytes per request must fall.

## Rate ladder (registered at baf95da; 100 failed on the final inputs)

Final inputs = the conservative replicated D inputs (no job-3 candidate qualified). Static screen of 60, 65, …, 95 q/s:

| Fleet | Static pass | First static failure | Highest eligible | E56 (centre and upper) | Judge guard | Full band |
|---|---|---|---|---|---|---|
| 50+12 ($29,670.75) | 60, 65 | 70 (6.34 GB/s) | **65** | 0/5 seeds in every state (lower bounds ≤ 838 vs ≥ 1,389) | passes (max p99 99 ms) | **4,100/4,100; worst p99 .439 s, judge .111 s** |
| 48+10 ($28,334.43) | 60 | 65 (6.04 GB/s) | 60 | 0/5 seeds in every state (≤ 171 vs ≥ 1,284) | passes (max p99 121 ms) | **not finished**: the 3,280-cell band was running when the laptop had to sleep (restart: `python3 python/e28e_ladder.py band 60 48 10 OUT`) |

The 65 band covers 12 and 11 active judges, both CPU views, C0 healthy and lost 0/10/23 plus the static worst loss
(host 26): 20 states, every one 205/205, max host utilization .650. **65 q/s on 50+12 is the highest verified grid
point**: $29,670.75 per 30 days, $176.11 per million searches, 2.19 q/s per $1,000 (simulated queue, analytical disk,
projected; same storage caveat). No maximum is interpolated between 65 and 70.

## E67 Tall · the attainable gain of moving ranges (training 1,600, offline oracle, no speed credit)

Tall = every balanced action vector that moves at most one range in or out of each shard (up to 616,227 vectors per
query; 985,518,750 in all). Sealed at 03fb4cb before any score or label; labels opened after the seal.

| Family | Oracle − B (MRR@10) | Uniform − B | Queries improved | New positive-bearing |
|---|---:|---:|---:|---:|
| X (2^14 masks) | +.00586 | −.00277 | | 9 |
| T1 (one pair) | +.00609 | −.00027 | | 13 |
| **Tall** | **+.00794** (p2.5–p97.5 .00526–.01096) | **−.00137** | **49** | 18 |

**T11 (registered at baf95da):** with R_m the best RR@10 using at most m moved receivers, the mean gain over B is
.00609, .00696, .00774, .00792, .00794 for m = 1…5 and flat after. One moved range captures **share .767** of the Tall
gain (whole-query bootstrap p5 .601, 0 undefined resamples). The registered claim rule (share ≥ .80 and p5 ≥ .75)
**fails**: we do not say one move captures most of the opportunity. 1,551 of 1,600 queries gain nothing from any move;
35 need exactly one.

**Validation.** The dense DP (`python/e67_dp.py`) equals brute force on 300 synthetic cases (edit-capped too); on the real
queries the T1 subset of Tall equals direct T1 enumeration on all 1,600 queries, and full enumeration of all 616,227
vectors equals the DP histogram on two queries. Runtime 7 m 50 s on two laptop threads. `python/test_e67.py` refuses a dropped pivot-owner check, a reversed tie and an admitted unbalanced vector;
`python/test_e28e.py` checks the brute-force mass at m ≤ 2 against an independent combinatorial T1 count on 200
cases and refuses a false T1 sum.

**Interpretation.** An oracle that knew the labels could gain at most +.0079 MRR@10 by moving ranges at fixed budget; a
blind uniform mixture loses .0014. A learned mover would have to recover a large share of a small, label-dependent
gain. This is an upper bound on a training set, not a policy.

## E68 · lazy opening (pilot measured locally; screen on job 3)

**Pilot** (14 v1 shards × 1,600 training queries = 22,400 requests, untimed trace): of 1,053,168 multi-block range
cursor starts, **.1789 were initially nonessential and never reached by a completion probe** (first pass .179, retry
.132) → lazy opening **eligible** (≥ .15, 0 reply mismatches). F made **no non-initial refill** on these shards (its 8 KiB
range-clamped head covers every visited span), so the near-boundary fraction is undefined and early refill is
**ineligible** (registered rule: a zero denominator fails). Branch "lazy only": job 3 runs **B, D, Ld**. W (code
present, mode `W`) is not run; N06–N08 are not triggered.

**Ld** = D plus: a multi-block stream that is nonessential at its range's entry threshold is created metadata-only (its
maximum and block maxima answer exactly as the eager cursor would) and decodes its first block only at its first
completion probe; a stream nonessential at the pass's initial floor gets no speculative head hint. Exactness before
dispatch: Ld equals B on all 22,400 requests (traced and untraced); a skipped-seek mutant gives 17,039 mismatches and an
off-by-one mutant 14,262; 555,119 cursors were deferred, 188,402 never materialized, 29,271 head hints skipped; a seeded
op-trace test (≥ 600 cases, three codecs) checks deferred = eager cursor under every probe sequence.

**Job 3** ([52690020082](https://github.com/NishitVSP/searchEngine/actions/runs/52690020082), source 1aa6d31, Intel Xeon
6975P-C; B, D, Ld in the registered Williams order, 6 blocks per cohort, 36 cells, 54,000 timed responses): 0 capture,
audit or retry mismatches, no invalid cell.

| Within-block median | Reads / B | Paid CPU / B | p99 / B | Blocks with lower reads | Reads / D | Paid / D | p99 / D |
|---|---:|---:|---:|---:|---:|---:|---:|
| D measure | .92099 | .76024 | .93432 | 6/6 | | | |
| D load | .91620 | .74407 | .94563 | 6/6 | | | |
| **Ld measure** | **.87598** | .75334 | .90755 | 6/6 | .95852 | .99403 | .98443 |
| **Ld load** | **.88225** | .74015 | .91169 | 6/6 | .96342 | .99424 | .96096 |

- **Ld is a systems survivor against B** (reads ≤ .90, paid ≤ 1.03, p99 ≤ 1.10, lower reads in ≥ 4 of 6 blocks, both
  cohorts). It is the first systems survivor of 28D–28E, on one job only.
- **Ld fails its registered mechanism gate against D** (reads ≤ .95 in each cohort): .959 and .963. Lazy opening lowers
  reads in all 12 blocks, by about 4%, with unchanged CPU (.994) and a slightly lower tail; that is below the bar we set.
- **Job 4 is conserved.** Eligibility needs the systems and mechanism gates and the 75 (or 100) static and E56 checks on
  actual inputs; Ld fails the mechanism gate, and its bytes (6.93 MB on this runner; 3.47 MB if scaled to jobs 1–2's
  storage) exceed 75's 3.098 MB. Ld stays a provisional, unreplicated systems survivor. No replacement candidate.
- **D replicates a third time** (reads .92, paid CPU .74–.76, p99 .93–.95).

**Absolute bytes depend on the runner's storage stack.** Job 3's root filesystem was `/dev/mapper/cow-root`
(device-mapper copy-on-write) on an Intel Xeon; jobs 1–2 ran on `/dev/root` on AMD EPYC. The same 1,000 B requests read
7.83 GB instead of 3.79 GB (2.07×); D read 7.22 MB per request against 3.60. The block-device readahead was not
recorded, so the mechanism is not proven; within-job ratios are unaffected. The registered frontier input stays the
maximum over jobs 1–2 (3.597 MB). On job 3's bytes the fleet fails static disk at every row, including 50 q/s on 46+8
(9.75 GB/s; `runs/phase28e/fleet-storage-sensitivity.json`). **Every disk-bound claim below assumes storage that reads
like jobs 1–2's; that is the largest unverified assumption in the projection.**

## Related work and what is new here

- **Inherited.** MaxScore's essential/nonessential split (Turtle and Flood, *Information Processing & Management* 1995)
  and block-max bounds (Ding and Suel, SIGIR 2011; Mallia et al., SIGIR 2017) are the basis of the scorer. Range
  routing over a document-ordered index is close to anytime ranking on document-ordered indexes (Mackenzie, Petri and
  Moffat, arXiv:2104.08976, TOIS 2022), which orders topical segments by a score estimate; block-range filtering and
  sorting in BMP (Mallia, Suel and Tonellotto, arXiv:2405.01117) and superblock pruning (Carlson et al.,
  arXiv:2504.17045) are related range-level bounds. Shard and resource selection follows selective search (Kulkarni and
  Callan, TOIS 2015); tail-tolerant replication trade-offs are studied by Kraus, Carmel and Keidar (arXiv:1707.07426).
- **Lazy opening is not a new idea in itself.** Not advancing nonessential lists until a candidate needs them is what
  MaxScore already does for scoring; deferring the *decode and the readahead* of those lists is an implementation
  choice. Our contribution is the measurement: how many multi-block starts are avoidable on a production-size shard
  (.179), whether deferring them changes physical reads, CPU and the tail on the served path with byte-identical replies,
  and an exactness proof by equivalence tests and mutants.
- **The E67 counter** (an exact histogram of the first-positive rank over all balanced move vectors, by a pivot/target
  DP) is a standard dynamic program over a product of per-shard choices; the result we add is the measured attainable
  gain and its concentration (T11) on a real routed system, not the algorithm.
- Classic venue papers above are cited from the published record; the arXiv items were checked in the research index
  this round.

## Appendix A · the E67 exact counter (methods)

**Object.** For one query, each of the shards chooses one action (keep its rows, move one range in, move one out; Tall
allows at most one ±1 per shard), subject to a conserved budget (the deltas sum to zero). A vector's head is the K
documents with the smallest lexical keys L in the union of the chosen rows; the fixed reranker orders the head by its
key V; the outcome is the reranked rank of the first judged positive (1..J, below J, or none). We need the exact
histogram of that outcome, by number of edits m, over all legal vectors (up to 616,227 per query).

**Unique pivot and winner.** Keys are distinct, so every legal vector has exactly one *pivot* p, the K-th document of
its head: the chosen rows hold exactly K documents with L ≤ L_p, and p's own shard chose an action that contains p.
Given p, the vector has at most one *target* t, the head positive with the smallest V: t is in the head (L_t ≤ L_p and
its shard's action holds it), and no head positive has a smaller V. Then the rank of t is 1 + the number of head
documents with V < V_t. Fixing (p, t) turns every per-shard choice into an independent option carrying (delta, edit,
documents at or below the pivot, documents better than the target), so a dynamic program over shards on the state
(balance, edits, count, better) counts every vector with that pivot and target exactly once. Summing over p and t (and a
separate no-positive pass per pivot) gives the histogram; the totals are checked against the number of balanced vectors.

**Implementations and checks.** `python/e67_count.py` is the pure-Python dict DP; `python/e67_dp.py` is the dense numpy
version (int64, exact: a query has at most 3^14 vectors). Both equal brute-force enumeration on seeded synthetic cases
(500 and 300, including edit caps). On the real training panel, an independent vectorized enumerator
(`e67_tall.enumerate_all`) reproduces the DP histogram over all 616,227 vectors of two queries, and the T1 subset of
Tall equals direct T1 enumeration on all 1,600 queries. Mutants refused: a dropped pivot-owner filter, a reversed tie
inside V, an admitted unbalanced vector (`python/test_e67.py`), and a false T1 sum against an independent combinatorial
count (`python/test_e28e.py`). Runtime: the full Tall count took 7 m 50 s on two laptop threads under a 5 GB memory cap;
the T1 seal held 292,761 vectors and Tall 985,518,750. Labels were opened only after the score-safe unions were sealed
(03fb4cb, 278,599 documents).
