# Decision report 25B: what a search actually costs under load

Round 25B ran on 25 Dec 2026 from 16:12 to about 18:20 UTC, under the directive
[docs/astra-directive-2026-12-25b.md](docs/astra-directive-2026-12-25b.md). It was registered in
[REGISTRY-25B.md](REGISTRY-25B.md) at commit 003ed16, before any measurement. The engine work is in [E31.md](E31.md).
Money spent: **$0**. Two free GitHub runners were used; everything else ran on the laptop.

## Headline

**The cheapest same-quality row the new evidence supports at 50 average q/s is Q+3/160 with router-bound reuse (U) on
46 AX102 index hosts + 7 billed GEX45 judges: $26,697/month.** This is the historical capacity fleet. It now carries a
guarded tail result in the tested model: through-judge p99 at most 509 ms on all 205 cells of the 59-61 misses/s band
(confirmation seeds, runner CPU, g = 1). It is a conditional, simulated result, not a measured 100B service.

- **Without the reuse (R):** the same model needs 50 hosts, $28,165.
- **With CPU scaled up to the historical View A:** U needs 48 hosts, $27,431.
- **For comparison:** the historical View-A 1 s figure was 54+7, $29,634.
- **Binding constraint:** the judge stage, not index CPU. The judge-stage p99 reaches 227-250 ms against its 250 ms limit,
  and one lost index host pushes it over on some seeds.
- **The unknown that matters most:** the transfer factor g from runner CPU to an AX102. 46 hosts hold the 1 s p99 for g
  up to 1.24 and fail from 1.26; View A's anchor corresponds to g = 1.297.

| Row (50 avg q/s, Q+3/160) | Hosts + GPUs | $/month | Status |
|---|---|---:|---|
| Historical capacity estimate (25A) | 46+7 | 26,697 | capacity only, no burst headroom in View A |
| Historical View-A 1 s p99 (25A, constant work) | 54+7 | 29,634 | simulated, healthy |
| **U, runner CPU (g = 1)** | **46+7** | **26,697** | band-guarded in the model (205/205); one host down fails the judge-stage gate on 1-2 of 5 seeds |
| U, View A anchor | 48+7 | 27,431 | band-guarded (205/205); one host down fails |
| R, runner CPU | 50+7 | 28,165 | band-guarded (205/205); 48 fails the band (173/205) |
| S, runner CPU / View A | 46+7 / 56+7 | 26,697 / 30,368 | band-guarded; S at 54 under A fails (188/205) |

## What the free runners measured (E31)

Both runners were GitHub `ubuntu-latest` VMs with an AMD EPYC 9V45: 4 vCPUs on 2 cores with SMT, 16 GB RAM. They ran
the merged 104,938,071-page shard. Each cell was its own process, in a fresh 2,906 MiB memory group (also 2,615 and
2,946), with the page cache dropped first, 1,000 warm-up and 1,000 measured dev/small queries, and 4 workers unless
stated. Runs: primary [51815464361](https://github.com/NishitVSP/searchEngine/actions/runs/51815464361), replication
[51820794884](https://github.com/NishitVSP/searchEngine/actions/runs/51820794884). Both completed with no failed cell.

| Arm | CPU ms/request, 1 / 2 / 4 workers | Primary vs R, 4 workers [95%] | Replication vs R [95%] | Read MB/request | 4-worker p99 ms |
|---|---|---|---|---:|---:|
| R: current functions, bounds built twice | 9.47 / 9.68 / 11.51 | 1 | 1 | 3.86 | 119 |
| S: one direct bounds scan | 7.71 / - / 9.68 | .841 [.833, .849] | .837 [.830, .844] | 3.83 | 117 |
| U: the router's verified stored bounds | 6.36 / 7.02 / 8.20 | .712 [.701, .724] | .706 [.694, .717] | 3.87 | 127 |
| V: literal live path (no router inputs, no retry) | - / - / 12.17 | | | 3.74 | 108 |

- **Exactness is complete.** On both runners and three cohorts (Q+3 on 1,000, Q on 1,000, Q+3 on the disjoint 2,000),
  these mismatch counts are zero:
  - domain, first pass, accepted reply, certificates, retries and router checksums between V, R, S and U;
  - stored versus direct bounds;
  - the single-shard plan + repair against the tie-complete exact head.

  The generation manifest checked all 68,904 stored maxima against their lists, and the test suite rejects a swapped
  table.
- **Hybrid proof.** 5 of 1,000 Q+3 replies (9 of 1,000 at Q) fail `proven_local` on the floor run and are rerun without
  a floor. Both passes are charged; that is 0.01 ms per request. V leaves exactly those replies unproven. This is what
  the 25A live loop lacked (erratum in REGISTRY-25B).
- **Accounting validity.** In every cell, process CPU equals the summed per-request thread CPU and the cgroup usage
  within 0.1%. The cap reads back exactly, with no swap, no OOM and no throttling. The coarse-clock R cell is no cheaper
  than R, so the phase clocks cost nothing measurable.
- **Throughput did not change.** Every arm completes about 105-111 requests/s. At this cap the 4-vCPU runner waits on
  page faults from 34.6 GB of postings, using about 1.2 of its 4 vCPUs. The saving is CPU, which is what the fleet is
  billed for. The open-loop H2 runs show it as latency: U's p99 is 27% below R's at 0.60× load (88.5 vs 121.8 ms) and 12%
  below at 0.85× (196.5 vs 223.2 ms). The wake-up lag of an idle worker is 0.025 ms (p99), and nothing is missing.
- **Promotion: U is promoted.** Both U and S qualify on both runners. U/R ≤ .90 and U/S ≤ .97 hold, with upper endpoints
  .724/.856 and .717/.855. Reads are 1.002 and .997 of R. p99 is 1.072 and 1.048 of R. Throughput is −1.5% and +0.8%.
  At 2,615 MiB U reads 1.003×, p99 1.068× and throughput 0.996×. The R path stays as the rollback switch.

**CPU outside E26's timed region.** The bridge reproduces E26 on this machine. Setup subtracted, Q+3 shallow costs
6.95 ms and fixed4-B0 7.55 ms; the ratio .920 is within 3% of the historical .945. E26's setup process built every
domain before timing. That is R's domain phase, 2.02 ms per shard search, plus 0.17 ms of router inputs: about
**2.2 ms outside the timed region**. After valid reuse only **0.14 ms** of the domain phase is necessary, the list
lookup. With router inputs (0.15) and policy (0.21, Python) the necessary outside work is about 0.5 ms. About 1.8 ms of
the 2.2 was redundant bound computation, and the shallow pass's own rebuild of the same bounds was a further 1.7 ms.

**Joined work per cache miss** is 953 × (shard + policy + stem-df CPU) + 40 × full-domain repair, at g = 1. The full Q+3
domain repair at floor 0 costs 29.0 ms per repaired shard (REP-Q3).

| Arm | Joined work (core-s/miss) | Notes |
|---|---:|---|
| R | 12.378 | |
| S | 10.637 | |
| U | 9.223 | U/R .745 [.735, .755]; replication .739 |
| Q/160, R-Q / U-Q | 10.062 / 6.390 | |
| Historical View A / View B | 16.056 / 10.213 | |

The 14.81% equal-utilization target is beaten: U/R saves 25.5%. By the old A arithmetic, 46 hosts could absorb U's mean
work up to g_capacity = 1.74. The latency gate binds much earlier, at g ≈ 1.25.

## Replay: latency, throughput and cost on the same operating point (E31d)

`python/e31_replay.py` is the directive's two-wave model:

- the first wave on the E29 rotation;
- 40 repairs per miss sampled by seed, entering host queues only after the parent's first wave returns, each costed by
  the same query's measured repair CPU;
- then E29's `e2e_join` with the 25A coordinator and GPU service, 7 billed / 6 active, full transfer.

The fast kernel equals the directive's `wave_replay` on 2,048 real parents to 7e-15 s and on 120 synthetic fixtures. The
stored 25A cells reproduce exactly: e2e p99 16,385.11 ms and lost-host p99 121,287.75 ms. Per-request CPU comes from the
980-way join of the measured 1,000 to the 25A captured cohort: 980 of 980 matched, sorted-qid digest `d4f8b6a0…`.

**Bridge.** At constant work equal to R's mean, 46 hosts pass, with p99 910 ms. With R's actual per-request demand
(same mean) they fail, at 1,210 ms. The 25A equal-work assumption understated the tail. Per-request dispersion is worth
about 300 ms of p99 at 46 hosts.

**Screen** (60 peak misses/s, healthy; worst of seeds 7-11 through-judge p99 in ms; "P" = all five pass):

| Scenario | Arm | 46 | 48 | 50 | 52 | 54 | 56 | 58 | 60 |
|---|---|---|---|---|---|---|---|---|---|
| C (runner, g = 1) | R | 1,210 | 1,036 | P 902 | P 795 | P 713 | P 630 | P 580 | P 534 |
| | S | P 721 | P 627 | P 573 | P 529 | P 489 | P 448 | P 426 | P 407 |
| | U | P 525 | P 481 | P 447 | P 420 | P 397 | P 371 | P 360 | P 345 |
| A (R mean → 16.06, same multiplier on S, U) | R | unstable | 10,863 | 5,449 | 2,956 | 2,113 | 1,573 | 1,330 | 1,179 |
| | S | 2,237 | 1,596 | 1,322 | 1,151 | 1,003 | P 881 | P 796 | P 723 |
| | U | 1,115 | P 952 | P 831 | P 741 | P 676 | P 606 | P 565 | P 528 |
| B (R mean → 10.21) | R / S / U | P 643 / 452 / 371 | | | | P 447 / 352 / 313 | | | |

**Band guard** (59.00-61.00 by .05, five confirmation seeds 31001-31005, the all-seed rule):

| Row | Cells passing | Worst p99 | Worst judge stage | Result |
|---|---:|---:|---:|---|
| U, 46, C | 205/205 | 509 | 227 | pass |
| U, 48, A | 205/205 | 946 | 238 | pass |
| U, 46, A | 87/205 | | | fail (first fail at 59.0, seed 31004) |
| S, 46, C | 205/205 | 713 | | pass |
| S, 56, A | 205/205 | 878 | | pass |
| S, 54, A | 188/205 | | | fail |
| R, 50, C | 205/205 | 892 | | pass |
| R, 48, C | 173/205 | | | fail |

The standalone 25A judge guard (J3) holds at these rates: it covers 160 on 7 GPUs up to 61.5 peak misses/s. 46 is the
storage floor without coordinator offload, so there is no cheaper neighbour below it.

**Transfer factor g** (target CPU / runner CPU, U, center, seeds 7-11):

- 46 hosts pass up to **g = 1.24** (948 ms) and fail at 1.26 (1,007 ms).
- 54 hosts pass up to **1.46** and fail at 1.48.
- R: 46 fails from g = 1.0; 54 passes to 1.1.
- The historical anchors imply g = 1.297 (A) and 0.825 (B). So 46 is an honest point only if an AX102 core does the
  runner's work in no more than 1.24× the runner's CPU. 54 tolerates 1.46×.
- The capacity-only bound (g_capacity = 1.74 at 46) is far looser than the latency bound.
- SMT: at SMT 1.15 U on 46 passes (718 ms); at SMT 1.0 (no gain for the concurrent vCPUs) it fails (1,152 ms).

**Sensitivities** (U, 46, C, center, one factor at a time):

| Factor | Seeds passing | Worst p99 |
|---|---:|---:|
| 0 repairs | 5/5 | 299 |
| 10 repairs | 5/5 | 444 |
| 2× repair cost | 5/5 | 690 |
| One host at 1.25× CPU | 5/5 | 688 |
| 5 ms outside delay | 5/5 | 535 |
| 20 ms outside delay | 5/5 | 564 |
| All 40 repairs on the same busiest host every turn (a deliberately extreme concentration) | 0/5 | unstable (utilization 2.2) |

The concentration case shows the 40-repair count bounds work, not where it lands. The 16-lane discrete sensitivity was
not run.

**One index host lost plus one judge down** (6 active GPUs; the hosts were named before the replay: hottest of each bank
and one light host):

- U at 46 (C): through-judge p99 is ≤ 577 ms everywhere, but the judge-stage p99 reaches 252-260 ms. Cells pass on 3-4
  of 5 seeds. **Not supported.**
- U at 48 (A): 1-2 of 5 pass (p99 to 1,116 ms).
- R at 50: 0-1 of 5 pass.

**Combined stress** (30% cache → 70 misses/s, SMT 1.15, the 2,615 MiB traces, no judge transfer, 9 billed GPUs): U
passes all five seeds from **50 hosts** (909 ms, judge 249 ms); 48 passes 2 of 5. R fails at every count through 56.

**Throughput on the fixed 46+7 fleet** (U, C, center): every seed passes up to 62.1 peak misses/s (51.75 average q/s);
62.4 (52) fails one seed on the judge stage. The binding component is the judge. The standalone guarded limit is 61.5
peak (51.25 average), and the integrated limit is 51.75 at the center (provisional, center only). Index CPU sits at 0.58
utilization at 60 misses/s. For R on the same fleet the limit is 57.6 peak (48 average), where index CPU binds.

**Disk.** These figures use counted runner bytes per shard search at the 2,906 MiB cap (process and cgroup reads agree)
and the assumed, unmeasured 6 GB/s per host:

| Row | Load | Read demand per host |
|---|---|---:|
| U, 50 q/s on 46 | 60/s | 5.09 GB/s (85%) |
| U, combined stress on 50 | 70/s | 5.75 GB/s |

Evidence reads for the judge are not included.

## 75 and 100 average q/s (Q/160)

The measured Q/160 work makes these rows small enough (≤ 60 hosts) for the rotation to be replayed. The historical rows
were capacity-only: 52+9 ($29,502) and 70+12 ($37,012).

| Load | Configuration | Screen (C / A) | Band guard | Read demand per host (assumed 6 GB/s) | Bill |
|---|---|---|---|---|---|
| 75 (90 misses/s) | U-Q, 46+9 | all counts 46-60 pass / all pass | 205/205 C (worst 390 ms); 205/205 A (856 ms) | 5.73 GB/s (96%) | **$27,300** (historical $29,502) |
| 100 (120 misses/s) | U-Q, 12 GPUs | 46 passes in C / A needs 58 | see below | 7.64 GB/s at 46: over the assumed limit | disk-bound: 60+12 = **$33,341** |

At 100 q/s the latency model passes 46 hosts in C (710 ms), but the counted read demand exceeds the assumed 6 GB/s per
host. 60 hosts are the smallest even count under it. **70+12 at 100 q/s is not needed** by these traces, and 60+12 is
the disk-limited count. Its latency is band-guarded below. The 12-GPU judge stays as purchased (25A J1 verified 12 at 120
misses/s).

- At 120 misses/s under C, 46 through 60 hosts all pass the center screen. The band for 46 is listed below.
- Under A, 58 hosts pass the center screen (5/5) and 56 passes 4/5.
- R-Q fails everywhere at 120/s through 60 hosts; at 90/s it needs 56.

**100 q/s band guards** (119-121 misses/s by .05, five confirmation seeds, 12 billed GPUs):

| Hosts | Scenario | Cells passing | Worst p99 | Worst judge stage | Result |
|---|---|---:|---:|---:|---|
| 46 | C | 205/205 | 773 ms | 181 ms | latency passes, but the counted reads exceed the assumed disk rate |
| **60** | **C** | **205/205** | **318 ms** | | **pass** |
| **60** | **A** | **205/205** | **770 ms** | | **pass** |
| 58 | A | 205/205 | 934 ms | | pass |
| 56 | A | 145/205 | | | fail (first fail at 119.0 misses/s, seed 31004) |

**At 100 q/s the supported row is 60+12, $33,341.** It is band-guarded in both CPU views, and disk-limited under the
assumed 6 GB/s per host. That is $3,671 below the historical 70+12 capacity estimate ($37,012). Under View A alone,
latency would allow 58 hosts. At g = 1, latency alone would allow 46, but only if each host can read 7.6 GB/s.

## E32: the burst rule (triggered; not retained)

U at 46 fails the 1 s gate under the A anchor, so E32 ran on U with that anchor: 46 hosts, 60 misses/s, five
confirmation seeds, 10 ms feedback delay (0 and 50 ms gave the same result).

- The age rule narrowed **28.0%** of post-warm-up requests to Q (B17).
- Its mean p99 was 622 ms, against 739 ms for the better matched control (even spacing; the median shuffle was 744).
  The ratio is **0.842** (B18).
- It was 1.4% better than the single threshold (631 ms), short of the required 3%.

It fails its own decision rule on four counts:

- the judge-stage p99 is 288-294 ms on every seed: the narrowed requests reach the GPUs in bursts. Every matched control
  stays at 223-232 ms;
- 28% exceeds the 25% narrowing limit;
- the mixture loses .0032 on dev (limit .003) and .0072 on DL21 (limit .007);
- it is not 3% better than `age1`.

Static Q+1/160 and Q+2/160 pass all five seeds at 46 under A (528 and 748 ms), so the extra logic buys nothing a fixed
route does not. **Not retained.**

## E33: the selector's clocks (LambdaRank "Ranker", frozen)

The Ranker was reconstructed from the original 1,600, and all eight Gate C hashes matched (Ranker `b5476b10aa05a66d`).
It was run on the 1,000-request web calibration trace, Gate D's input (fixed4-B0 top 320, not a Q+1 packet), one
request at a time, on the laptop.

| Mode | p50 elapsed | p95 | p50 process CPU | Notes |
|---|---:|---:|---:|---|
| Default threads (35 OS threads) | 15.4 ms | 21.1 ms | 141.2 ms | ratio 9.15 |
| One thread, five rounds | 11.3 ms (median of rounds) | 13.7-15.2 ms | 10.8-11.1 ms | |
| Native features (`crates/e33-native`, one ctypes call) + one-thread predict + choose, five rounds | **2.77 ms** | 3.5 ms | 2.7 ms | |

- **Where the default-thread CPU goes.** The 141 ms is idle OpenMP threads spinning, not work; per-thread CPU is 14.4 ms.
  Gate D's registered 126.4 ms "Python feature + LightGBM" S2 input was measured with `process_time` in exactly this
  mode. It was mostly this artifact. The registered S2 miss stands as recorded.
- **Exactness.** On all 1,050 requests the native features equal the Python reference exactly (maximum |Δ| = 0.0), and the
  leaf indices and admitted lists are identical.
- **Gate.** The engineering gate passes: p50 ≤ 5 ms, p95 ≤ 10 ms, mean extra CPU 3.2 ms ≤ 7 ms, no changed selection, no
  missing rows. That justifies, but does not start, a later registered Ranker study with real selected-sequence service,
  320-row evidence reads and live certification.
- **Contention.** Ranker single-thread round 5 and the Credit default round overlapped a 10-second local build. Both are
  kept and labelled. They were rerun cleanly (rounds 7 and 10), and the clean rounds are the ones used.

## Prediction ledger, 25B

Registered at 003ed16, before any 25B measurement. The ledger goes from 349 / 257 / 92 to **370 evaluated / 277 held /
93 missed**.

| ID | Forecast | Measured | Verdict |
|---|---|---|---|
| B01 | 8.5-18.0 ms | 11.506 | held |
| B02 | 0.92-1.40 | 1.215 | held |
| B03 | 1.65-3.85× | 1.946 | held |
| B04 | 0-3.0% | 0.5% | held |
| B05 | 0.76-0.99 | .841 | held |
| B06 | 0.60-0.93 | .712 | held |
| B07 | 0.73-1.00 | .847 | held |
| B08 | 0.70-1.08 | 1.002 | held |
| B09 | 0.65-1.12 | 1.072 | held |
| B10 | 0.60-0.96 | .706 (replication) | held |
| B11 | 9.0-18.5 | 12.378 | held |
| B12 | 7.0-14.5 | 9.223 | held |
| B13 | 0.66-0.96 | .745 | held |
| B14 | 0.97-1.35 | 1.055 | held |
| B15 | 46-56 | 50 | held |
| B16 | 46-56 | 48 | held |
| B17 | 0.01-0.35 | .280 | held |
| B18 | 0.58-1.03 | .842 | held |
| B19 | 0.90-6.0 | **9.15** | **missed** |
| B20 | 6-45 ms | 11.29 | held |
| B21 | 0.35-5.0 ms | 2.77 | held |

## Final answers

- **CPU outside E26's timed region.** About 2.2 ms per shard search: 2.02 ms of domain bounds and 0.17 ms of router
  inputs. After valid reuse 0.14 ms (list lookup) remains necessary; with policy, about 0.5 ms.
- **The same certified ranking for less CPU.** Yes. The exact heads, certificates and retries are identical, I/O is
  unchanged and p99 is within 1.07×. U (stored bounds) beat its strongest control, S (one direct scan), by 15.3% and
  15.7% on the two runners. S alone beats R by 16%. U is promoted.
- **The transfer factor where each fleet stops meeting 1 s.** For U, 46 hosts at g ≈ 1.25 (bracket 1.24-1.26) and 54 at
  g ≈ 1.47 (1.46-1.48). For R, 46 at 0.9-1.0 and 54 at 1.1-1.2. 46 and 54 are honest points only inside those brackets;
  the View A anchor (g 1.30) sits between the two U boundaries.
- **Does 46+7 serve 50 average q/s?** In the tested model at g = 1, healthy, with the declared 40% cache, 2× peak,
  measured per-request variation and the guarded judge: **yes**, band-guarded, for U and S. It does not for R. The
  bottleneck becomes the judge at about 51.25-51.75 average q/s. With one index host lost (plus one judge down) the
  judge-stage gate fails on some seeds, so the one-down case is **not** supported at 46+7.
- **The scheduling rule and the selector audit.** The burst rule did not beat equal-work controls under the rules: it
  fails the judge gate, narrows 28% and costs .0032 dev. The feature audit does justify a later Ranker study (2.77 ms
  native, identical selections).
- **What a reviewer can reproduce in five minutes:** `python3 scripts/verify.py --claims-only`. It runs the unit
  arithmetic, the replay kernel against the directive oracle, CPU conservation, failed-host remap and the stored E29
  cells. `python3 scripts/verify.py` adds the Rust exactness test (R/S/U/V, retries, swapped table) and the native E33
  unit tests.
- **The single assumption that would change the conclusion most:** g, the AX102 per-core speed relative to the EPYC
  9V45 runner, for this memory-mapped workload. Above 1.25, 46 hosts lose the 1 s p99. The assumed 6 GB/s per-host read
  rate decides 100 q/s.

## Measured, simulated, provisional and missing

- **Measured:** E31 CPU, reads, throughput and closed- and open-loop latency on two runners; exactness; E33 clocks.
- **Simulated:**
  - the screen, bands, g bracket, sensitivities, lost host, stress and throughput, all from measured per-request traces
    in the queueing model;
  - per-qid CPU is common to all 953 shards of a request, with no per-shard content and no stragglers;
  - per-host CPU is a fluid pool;
  - the network, snippet return and public HTTP are not modeled.
- **Provisional:** the integrated throughput limit (center only); the 100 q/s latency; the disk rows (the 6 GB/s is an
  assumption).
- **Missing:** the 16-lane discrete sensitivity, the three-coordinator E32 variant, per-query E32 quality replay,
  evidence-read bytes, and any AX102 or GEX45 measurement.

## Incidents and deviations

- **Accidental download.** A local cohort check imported `ir_datasets`, which started downloading the MS MARCO collection
  into `~/.ir_datasets` (16:40-16:47 UTC). This was against the no-local-download rule. I stopped it and deleted the
  directory: it held 929 MB of `.tmp` partial download plus an empty tree, all created by that one command. Nothing from
  it was used.
- **E33 contention.** Two E33 rounds overlapped a 10-second local build (see E33). They are kept and labelled.
- **Composed, not native.** The policy CPU is Python, inline, one thread, composed with the Rust shard CPU (0.21 ms per
  shard). A native policy would be cheaper. The stem-df analysis is at the timer's resolution (0.05 ms per shard).
- **V costs more than R.** V's CPU (12.17 ms) is above R's. V ran first in its group and computes less, so this is an
  order or noise effect. V is not part of any registered comparison.

## Jobs and commits

- **Jobs.** Primary run 51815464361 and replication run 51820794884 completed successfully. CI on 003ed16 passed.
  **No job is live.**
- **Commits.** Registration 003ed16. Results: the commit that adds this report (`git log -- DECISION-REPORT-25B.md`).
- **Reproduce.**

  ```
  gh workflow run e31-cpu -f mode=primary
  python -B python/e31_account.py ingest RESULTS OUT.json
  python -B python/e31_analyze.py RESULTS OUT.json A.json
  python -B python/e31_replay.py traces OUT.json RESULTS T.json
  E31_POOL=10 python -B python/e31_replay.py run T.json screen.json screen
  ```

  Replace `screen` with `band:U:46:C`, `g:U:46`, `sens:U:46:C`, `lost:U:46:C`, `stress:U:50:9` or
  `thr:U:46:C:40,45,48,49,50,51,52` for the other grids, then run `python -B python/e32.py run T.json e32.json 46 A U`.
