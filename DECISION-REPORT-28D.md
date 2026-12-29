# DECISION REPORT 28D · day 1 checkpoint (E65, E66, E67 X)

- **Campaign clock.** T0 2026-12-29 17:47:58 UTC (IST 23:17:58); hard stop 2027-01-03 17:47:58 UTC.
- **Commits.** Registration 1271586 (E65, E66), 34cff13 (E67), code 210dee1. Production job [52583073108](https://github.com/NishitVSP/searchEngine/actions/runs/52583073108), one of four, AMD EPYC 9V74, 2 h 13 min.
- **Spend.** $0: free runner, laptop.

## Best verified result and the binding inequality

**D (exact list-end hints, range clipping and direct-start cursors) is the only survivor: a CPU-only survivor with
byte-identical R3 replies.** On the production-size shard it pays **.805 (measure) / .816 (load)** of B's CPU per request.
Its physical reads are .918 / .904 and its client p99 .95 / .80. That is a replication candidate, not a deployment.

**Nothing tested reaches 75 or 100 q/s.**

- The binding resource is the hottest index host's disk at the upper tick:

  | Row | D's measured 3.597 MB/request | Limit | Break-even |
  |---|---:|---:|---:|
  | 100 q/s on 50+12 | 9.03 GB/s | 6 | 2.377 MB (D ×.661) |
  | 75 q/s on 48+10 | 6.96 GB/s | 6 | 3.098 MB (D ×.861) |

- **58 q/s on 46+8 with R3 and D is now a verified grid point** (simulated queue, analytical disk; amendment A2,
  registered before the run):
  - static disk 5.65 GB/s and CPU .51 at the worst single loss;
  - the 205-cell band passes 2,870/2,870 across 14 states (historical and matched, healthy and lost 0/10/23, C0 and
    spread): worst p99 463 ms, judge p99 ≤ 223 ms, utilization ≤ .607;
  - the E56 one-second certificate cannot rule out p99 ≤ 1 s (lower bounds 0-196 against 1,240; with R3's bytes in 27C
    it ruled it out for C0 lost 0 in 2/5 seeds).
  - It is not yet replicated: the registered replication of D's CPU ratio runs on day 2.
- **Highest verified grid point so far: 58 q/s on 46+8** ($26,998.11; $179.59 per million; 2.15 q/s per $1,000), pending
  the D replication. The 100 q/s
  target ($29,670.75 on 50+12; $114.47 per million) and the 75 q/s milestone ($28,334.43 on 48+10) are both **not met**.

## E65 · R3 posting reads, identical replies (measured)

- **Code finding confirmed at scale (untimed trace, first 128 measure requests plus warmups).**
  - B's hints *asked for* 4.64 TB of byte ranges. 14,140 of its 289,780 hints ran past their list's end into the rest of
    the 35 GB postings map.
  - C asked for 9.19 GB with no overrun, D for 4.89 GB and F for 2.83 GB, with no madvise errors.
  - Requested spans are not physical reads (the kernel caps readahead per call). The cgroup counters below are the
    physical bytes.

| Paired median of 10 blocks vs B (measure / load) | Reads | Paid CPU | Client p99 | Blocks with fewer reads | Gate |
|---|---|---|---|---|---|
| C list-end hints | .980 / .994 | 1.005 / 1.004 | .916 / 1.408 | 7 / 9 | none |
| R + MADV_RANDOM | .872 / .900 | .995 / 1.029 | **2.038 / 1.553** | 10 / 10 | none (tail) |
| D range-clipped, direct start | .918 / .904 | **.805 / .816** | .952 / .796 | 10 / 10 | **CPU-only survivor** |
| F as D at 8 KiB | **.764 / .749** | .821 / .836 | .923 / **1.367** | 10 / 10 | none (load p99) |

- **B absolute** (median of 10 blocks): measure 3.861 MB/request, 11.74 ms paid, p99 291 ms; load 3.970 MB, 12.33 ms,
  p99 350 ms.
- **Correctness.** 0 violations over 150,000 timed responses: every capture byte-identical to B's, retries equal, and
  one full capture per arm and cohort audited by the original unoptimized R3 (`e58-audit`, no mode flag) with 0
  mismatches. No invalid cell; every server reported the requested mode, window and advice.
- **Design.** Reduced Williams design (P blocked at registration): 100 cells, 10 blocks per cohort, two-thirds rule
  = 7.
- **Pre-release checks.**
  - ≥ 2,000 cursor fixtures, plus `payload_len` equal to the next list on every list of all 14 v1 shards (about 305,000
    lists each, 97% single-block).
  - 200 training queries × 14 shards × 4 modes: 0 digest mismatches.
- **What it means.** Exact list boundaries alone barely move physical reads: the kernel already bounded the absurd
  requests. Range clipping and starting cursors at their first block cut CPU by about 19%. Smaller windows cut reads a
  further 15-17%, but at 2,000 requests the tail grows 37%. MADV_RANDOM doubles the measure tail.

## E66 · fleet calculation (analytical; queue bands not yet run)

- **Reproduction.** The 28A R3 worst-owner disk at 58 q/s on 46 hosts reproduces exactly (5.98671 measure, 6.25456
  load). Bills reproduce: 50+12 $29,670.75, 48+10 $28,334.43.
- **Break-even first-wave MB per shard-query at 6 GB/s.** Each is an exact affine solve over every owner and every
  single-host loss, re-checked by re-evaluation:

  | Row | Break-even MB | Forecast |
  |---|---:|---|
  | 100 q/s on 50 hosts | 2.377 | D16 held |
  | 75 q/s on 48 hosts | 3.098 | D17 held |
  | 58 q/s on 46 hosts | 3.821 | |
  | 50 q/s on 46 hosts | 4.429 | |

- **Static rows** (worst single loss, upper tick):

  | Row | E58 B | D | F |
  |---|---:|---:|---:|
  | 100 q/s 50+12, disk | 9.99 GB/s (D18 held) | 9.03 | 7.53 |
  | 100 q/s 50+12, CPU | 1.00 | .82 | |
  | 75 q/s 48+10, disk | 7.70 | 6.96 | 5.80, the only pass, but F failed its own gate |
  | 58 q/s 46+8, disk | 6.25 | 5.65 (pass) | |

- **Standalone judge guard.** 12 billed pass at 100 q/s with one unavailable (25A J1; 11 fail). 10 billed pass at 75
  q/s (235 cells; 9 fail). The judges are not the binding resource.
- **Run for 58 only:** the band and the E56 certificate (above). Every other row fails its static disk check for the
  surviving arm, which is a valid failure without a band. Stress rows are not yet run.

## E67 · first relevant result under the X family (training 1,600; offline oracle, no speed credit)

- **Validity.** Unions were sealed before scoring (cb21056), then 2,839 new pairs were scored.
  - Exact histograms over all 2^14 masks per query, by an independent vectorized enumerator.
  - The pivot/target DP equals it on the four registered queries, and equals brute force on 500 synthetic cases, with
    all injected bugs detected.
  - Controls: B MRR .34142 and the nine-rescue count both reproduce 28C.
- **Results** (paired xorshift bootstrap, descriptive):

  | Quantity | Value |
  |---|---|
  | Oracle (best of 16,384 legal routes) minus B | **+.00586** [p2.5 +.00331, p97.5 +.00890] |
  | Uniform route minus B | **−.00277** [−.00535, −.00039] |
  | One-swap oracle (X1) minus B | +.00410 |
  | Queries where some route beats B | 40 |
  | Routes that beat / tie / lose against B | 1.07% / 97.7% / 1.22% |

- **The finding.** **50% of the oracle gain comes from queries that already had a positive.** There the route
  removes a distractor on another shard rather than admitting a relevant page. This is exactly what a positive-count
  bound misses.
- **T1 (conserved budget; amendment E67-A1).**
  - Two extra exact replays (b − 1 and b + 1 on the I-ordered routes) realize every registered domain, with no key
    conflicts.
  - Every T1 vector is enumerated directly: 292,761 vectors, 183 per query (no move, or one donor/receiver pair). The
    union was sealed before scoring; 1,068 new pairs were scored.
  - Results:

    | Quantity | Value |
    |---|---|
    | Oracle minus B | **+.00609** [p2.5 +.00345, p97.5 +.00920] |
    | Uniform minus B | −.00027 |
    | Queries newly reaching a positive | 13 (F04 held) |
    | Queries where some route beats B | 40 |
    | Vectors that beat / lose against B | .22% / .23% |
    | Share of the oracle gain from already-positive queries | 43% |

  - Moving one range between shards matches the whole X family's oracle with 183 candidates instead of 16,384.
  - Tall (616,227 vectors per query) still needs a compiled DP.

## Accounting

- **Forecasts.** 16 evaluated, **16 held**, 0 missed. D09-D15 blocked (P); five E67 Tall endpoints not triggered.
- **Ledger** 508 / 390 / 118 → **524 / 406 / 118**.
- **Resources.** Runner jobs used 1 of 4. Minimum D: free 7.188 GB, WSL virtual disk unchanged. Scratch peaked at
  about 1.5 GB (the Cargo target), cap 3.
- **Mistakes:** one Clippy finding, fixed before release. B shares the binary with the other modes, adding two
  OnceLock reads per cursor (disclosed in `runs/phase28d/attempts.json`).

## Next (day 2, registered as 28D-A1)

1. Replicate D against an exact B on a fresh standard runner: BD DB BD DB BD on measure, BD DB on load. Same gates;
   ≥ 3/5 and 2/2 blocks with lower CPU.
2. Day 3's one new mechanism must attack disk bytes at R3. The gap is ×.66 for 100 q/s and ×.86 for 75. Smaller
   windows alone hurt the tail.
3. E67 Tall with a compiled DP (T1 and X are done).
