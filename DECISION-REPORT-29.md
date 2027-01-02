# Decision report 29: bounded ACK recovery, real owner fan-out, all-window replica tables

**Status:** registered at `ef52ddd` (2027-01-02 05:26:13 UTC) before any new measured output. Round clock T29 =
05:14:45 UTC at `ea815dc`. Everything is $0 local work: laptop WSL2, no rental, no workflow dispatch, no cloud. Every
band below is a **simulation** driven by measured laptop timing, inherited one-VM byte inputs and an assumed 6,000
MB/s per live index host. No row is a hardware or production measurement.

**In the coupled CPU, disk and judge simulation with 6 GB/s per host assumed, the bounded grant clock V, driven by measured laptop owner fan-out timing, passes full confirmation bands at 50 average / 100 peak q/s on 46+7 ($26,697.03) and on 46+8 with both storage inputs ($26,998.11), at 70 / 140 on 52+9 ($29,501.67), and at 75 / 150 on 52+10 with the E34 Spread replica schedule ($29,802.75).** The strict 28L clock fails the same A1 and 70 q/s inputs (8/80 screen cells each). The new all-window Quota table is valid in all 149 states but does not beat its own shuffled rows. 77.5 q/s fails its screen, and 100 q/s is excluded by aggregate conservation. Nothing here was measured on target hardware.

## One screen

| Row | Fleet | USD / 30 d | Timing source | Band | Worst p99 | Judge p99 | Thinnest tested margin |
|---|---|---:|---|---|---:|---:|---|
| 50 / 100, D32 | 46+7 | 26,697.03 | V, C0, owner transport | **4,100/4,100** | .425 s | .172 s | cheapest confirmed 50 |
| 50 / 100, D32 | 46+8 | 26,998.11 | V, C0, owner transport | **4,100/4,100** | .401 s | .125 s | passes to 5.25 GB/s, +10% bytes, 30% cache, +3 ms/grant |
| 50 / 100, A1 | 46+8 | 26,998.11 | V, C0, owner transport | **4,100/4,100** | .870 s | .102 s | needs 6.0 GB/s; fails +5% bytes, 30–35% cache |
| 70 / 140, D32 | 52+9 | 29,501.67 | V, C0, owner transport | **4,100/4,100** | .705 s | .128 s | (no margin panel) |
| 75 / 150, D32 | 52+10 | 29,802.75 | V, Spread, owner transport | **4,920/4,920** | .823 s | .118 s | needs 6.0 GB/s; fails +5% bytes, 35% cache, SCV 7, +3 ms |
| 77.5 / 155, D32 | 52+10 | 29,802.75 | V, Spread | screen 79/80, extended 353/360 | 1.004 s | — | rejected at screen |
| 75 / 150, D32 | 52+9 | 29,501.67 | — | judge guard fails (251 ms) | — | — | ineligible |

Details of every question the directive asks are in [docs/MORNING-29.md](docs/MORNING-29.md).

## E79: the grant clock

V keeps a virtual timestamp committed at the real ACK: r = max(e, v + S), v = max(r, a − B), with B = ⌊S/3⌋. The
proofs and tests:

- **Closed form and envelope.** The sender envelope (any later write ≥ (j − i)S − B after any earlier ACK), the
  O(n²) closed form, the residual a − v ∈ [0, B] and the telescoping step all hold:
  - on 5,000 property cases (seed 79021);
  - on all 222,300 exhaustive series of length ≤ 4;
  - with Rust release and debug builds bitwise equal to Python on 2,000 streams.

  Reference errors 0 (P01); bracket errors 0 (P02).
- **Mutants.** All 8 registered mutants were caught, each with a saved minimal counterexample.

### Frozen-pair pilot

The pilot reused the unmodified 28L two-server (o, h) pairs on the 28L 80-cell grid. Policy A first reproduced all
240 of the 28L ACK cells exactly: 0.0 s error, equal flags, the archived failures included.

| Row | S (ms) | B (ms) | I | A (28L) | C | W | V | F | V/A median (wins) | Load A → V |
|---|---:|---:|---|---|---|---|---|---|---|---|
| D50 | 11.141758 | 3.713919 | 80 | 80 (.471 s) | 80 | 80 | **80** (.410 s) | 55 | .888 (5/5) | .727 → .680 |
| A50 | 13.611053 | 4.537017 | 80 | 48 (1.291 s) | 80 | 80 | **80** (.777 s) | 0 | .720 (5/5) | .874 → .830 |
| D70 | 9.875697 | 3.291899 | 80 | 56 (1.212 s) | 80 | 80 | **80** (.669 s) | 0 | .688 (5/5) | .900 → .839 |

- **Advance rule:** clean tests, D50 80/80, and both clauses. V is the selected issuer.
- **No V-specific speed claim.** On A50, V/C = .958 and V/W = .921; the registered bar is ≤ .95 against both with
  ≥ 4/5 wins (P10 = 0). C and W also pass every pilot cell.
- **Why V is chosen anyway:** it is the only control with a proved all-window sender envelope. This is an
  engineering choice. V's saturated interval equals the ideal S on A50 and D70 because the measured b stays below B.

## E80: live two-server correctness

**Captures.** Each (row, seed) ran in an isolated process. The rows were D50, A50 and D70 at 61, 61 and 85
misses/s, with seeds 80101–80103. The arms were open-loop F, A and V, and backlogged A and V, each with 100 warm-ups
and 2,000 timed parents.

**Correctness results:**
- 0 normalized reply differences against F (P11);
- 0 missing replies, 0 duplicates, 0 record faults;
- 0 envelope violations at the client's actual send boundaries;
- 0 depleted busy tickets.

**Timing (issuer clock, busy V).** Mean b per seed was 1.01–1.25 ms. The worst D50 seed was 1.164 ms (P12). The
pooled overshoot p99 on D70 over 6,000 timed tickets was .716 ms (P13). Issuer CPU was 1.7–2.9% of wall time.

**Fault matrix (13 cases).** Every case failed explicitly, with 0 silent partial successes (P14):
- stale generation, a second leader, a duplicate ACK;
- an out-of-order ordinal, a malformed length, a truncated frame, a version mismatch, an incompatible definition;
- the queue at capacity (5 rejects), a restart without a fence, DRAIN with in-flight work;
- a killed shard, and a zero-progress timeout;
- 100 ms pauses before writes and before an ACK: all records and envelopes were valid.

Two harness defects were found and fixed during the round (details under Deviations).

**True replica check.** Two separately built copies of one generated shard (generations 8f3be22bd196f519 and d72aa9cc578e67da) answered 100/100 identical normalized requests equally; after copy A (a child this harness started) was stopped, all 100 redirected requests were answered by copy B, 0 invalid. This checks semantics on two copies of one 8,192-row index, not production occupancy.

## E81: all-window replica tables

**Tables.** All 149 states (H = 46, 48 and 52; healthy and every single loss) were built by integral flow on the
actual E24 pairs. The independent checker found all 149 valid (P15) and 0 window excess (P16).

**Builder tests:**
- 500 tiny cases (seed 81011): 4,144 turns agree with exhaustive enumeration;
- all 2,548 infeasible turns came with a cut witness that re-verified independently;
- 8 table mutations were refused.
- The pre-split tie policy fell back to the unconstrained graph on 2,708 turns; each fallback is recorded.

**Calibrated gaps (exact, outward rounding).**

| State | Quota (= Spread) | C0 (equals its registered E75 gap exactly) |
|---|---:|---:|
| H52 D32 | 9.463668 ms (P17) | 9.875697 ms |
| H46 A1 | 13.102435 ms (P18) | 13.611053 ms |

**Contacts and cache risk:**
- Healthy first-wave owners per parent double at every H (Quota/C0 = 2.0, P19, analytical); Spread adds 10–16%.
- Hot-copy share: up to .979 in the worst state; median ≤ .511.
- No shard is ever sent to only one live copy.
- The longest single-copy run is 53 turns.

### D75 geometry panel

Setting: 52+9, the primary five, one judge down, matched Quota timing.

| Schedule | Gap | Pass | Worst p99 |
|---|---:|---|---:|
| C0 | 9.876 ms | 4/5 | 1.130 s |
| Quota at C0's gap | 9.876 ms | 4/5 | 1.093 s |
| Quota | 9.464 ms | 5/5 | .735 s |
| Spread | 9.464 ms | 5/5 | .782 s |
| Shuffle | 9.464 ms | 5/5 | .734 s |

- **The ordering claim fails (P27 = 0).** Quota/Spread is .911 (P25) and Quota/Shuffle .999 (P26). Quota is no
  better than its own shuffled rows.
- **The gain comes from the shorter equalized gap.** Quota at its own gap over Quota at C0's gap is .738. Spread,
  the E34 method, already has that gap.

The all-window theorem holds and is useful as a certified count bound. Its specific speed claim is retired.

## E82: the real owner fan-out

**Setup.** One poll() loop frames each parent's 953 assignments into one validated message per contacted owner over
46–52 pre-opened local sockets. The issuer runs in its own process.

**Captures.** 87 captures, all valid, 0 logical errors (P24). That is 75 registered, plus 12 for envelope states
added under the registered transfer rule.

**Frames:**
- C0 healthy: 23–26 owners, 79,368–79,776 bytes per parent.
- Quota: 51–52 owners, 83,176–83,312 bytes (P22, analytical).
- Spread: 30–46 owners.

**Timing (busy V):**
- Mean b per seed is 1.10–1.27 ms. D50 C0 healthy worst seed 1.156 ms (P20); D75 Quota healthy 1.148 ms (P21).
- Mean excess over B is ≤ .0013 ms in every D75 Quota state at its own gap (P23), and ≤ .018 ms in any of the 66 busy V streams. b has p99 ≤ 2.03 ms; the largest single value was a 39.4 ms scheduler stall.
- First-to-last local write takes .14–.21 ms.
- The last receipt after the ACK has p99 .79–1.23 ms.

**Transport faults.** Every case failed explicitly, with 0 partial successes:
- delayed reads (25 and 100 ms) and a half-fan-out pause completed correctly;
- a duplicate assignment, a wrong turn and a stale generation were each rejected by the receiver;
- a dropped ACK timed out; a stale reply was rejected;
- a receiver killed mid-frame was detected.

**Repair affinity.** 23,680 repairs went to the owner that served the same (parent, shard), on both C0 and Quota.
The head was identical across copies, and a corrupted copy was detected.

**Cost audit.** Per offered miss, the fan-out process spends 883–1124 µs of CPU (sender 165–203 µs, receiver decode 347–499 µs across all owners). The issuer spends about 314 µs. At the guarded peak that adds 0.073 (D50) to 0.124 (D75b) coordinator cores, all-additive. Egress is 4.9–7.5 MB/s (2074–4199 frames/s); the busiest recipient gets ≤ 0.28 MB/s. As an all-additive sensitivity, the measured fan-out plus issuer CPU was added to every coordinator service: the primary five still pass 5/5 on D50, A50 and D75b. No extra coordinator is charged, and the bill is unchanged. These are local-socket numbers, not a datacenter network.

## E83: confirmations

**Static checks:**
- The judge guard rejects 75 q/s on 52+9 (p99 251 ms at 9 GPUs). D75 52+9 is ineligible, so P35 is untriggered.
- The guard passes 75 on 52+10 (171 ms) and 50 on 46+7 (233 ms).
- The plan-aware E72/E56 bounds pass for C0, Quota and Spread at 75 q/s. C0 certifies at most 13 late parents;
  Quota and Spread certify 0.

**Anchor screens under owner-transport timing (V).**

| Row | Screen (80) | Strict A, same input |
|---|---|---|
| D50 | 80/80 (.410 s, P28) | 80/80 (.502 s) on V's pairs |
| A50 | 80/80 (.777 s, P29) | 8/80 (1.684 s) |
| D70 | 80/80 (.668 s, P30) | 8/80 (2.011 s) |
| D75b, 52+10 | C0 66/80; **Spread 80/80** (.772 s); Quota 80/80 (.730 s) | — |
| 46+7 D32 | 80/80 (.431 s) | — |

P31: the median Quota upper p99 on D75 52+9 is .671 s.

**Pre-confirmation screens (every finalist, all cells passed):**

| Finalist | Extended | All-loss sweep | Replication |
|---|---|---|---|
| D50 | 300 | 46 | 40 |
| A50 | 300 | 46 | 40 |
| D70 | 300 | 52 | 40 |
| D75b Spread | 360 | 52 | 40 |
| D75b Quota (sealed backup) | 360 | 52 | 40 |
| 46+7 | 300 | 46 | 40 |

The Spread extended screen first stopped at the transfer rule. Two uncaptured loss states exceeded the captured
contact envelope, so Spread's losses 0, 10, 23 and the highest-contact loss 42 were captured (3 seeds each) before it
was re-screened.

**Confirmation bands** (41 ticks × seeds 49201–49205 × the extended states × 2 CPU views × 2 judge counts; sealed
before any confirmation seed was read):

| Band | Fleet | States | Cells | Worst p99 | Worst judge | Max gate load | Max disk / CPU util |
|---|---|---|---:|---:|---:|---:|---|
| D50, V, C0 | 46+8 | healthy, 0, 10, 13, 23 | 4,100/4,100 | .401 s | .125 s | .680 | .671 / .540 |
| A50, V, C0 | 46+8 | healthy, 0, 10, 13, 23 | 4,100/4,100 | .870 s | .102 s | .830 | .820 / .540 |
| D70, V, C0 | 52+9 | healthy, 0, 10, 23, 26 | 4,100/4,100 | .705 s | .128 s | .839 | .828 / .664 |
| D75b, V, Spread | 52+10 | healthy, 0, 4, 10, 23, 26 | 4,920/4,920 | .823 s | .118 s | .861 | .850 / .682 |
| 50 on 46+7, V, C0 | 46+7 | healthy, 0, 10, 13, 23 | 4,100/4,100 | .425 s | .172 s | .680 | .671 / .540 |

Five of the eight allowed band attempts were used, and all five passed (P32–P34 held). The Quota backup for D75b was
sealed with its screens but not needed. The 77.5 q/s extension was rejected at its screen, so no band was spent on it.
D50 also passes every single-host loss at five seeds (230/230, worst .412 s), which is optional stronger outage
evidence and not a replacement band.

**"Restored" statement.** Against the same inputs, the strict A clock fails: 8/80 on A50 and 8/80 on D70. That is a
failed screen for the control, not a control band, so no savings claim is made.

## E84: margins and the 100 q/s gap

| Sensitivity (primary five, fixed pacing) | D50 | A50 | D75b |
|---|---|---|---|
| 4.5 GB/s | 0/5 | excl. | excl. |
| 5.0 | 0/5 | 0/5 | excl. |
| 5.25 | 5/5 | 0/5 | 0/5 |
| 5.5 | 5/5 | 0/5 | 0/5 |
| 5.75 | 5/5 | 1/5 | 1/5 |
| f +5% | 5/5 | 0/5 | 0/5 |
| f +10% | 5/5 | 0/5 | 0/5 |
| f +20% | 0/5 | 0/5 | excl. |
| cache 30% | 5/5 | 0/5 | 0/5 |
| 35% | 5/5 | 1/5 | 0/5 |
| SCV 7 | 5/5 | 1/5 | 1/5 |
| +3 ms/grant | 5/5 | 5/5 | 0/5 |
| 25% lost overlap | 5/5 | 0/5 | 0/5 |
| no judge transfer | 5/5 | 5/5 | 5/5 |
| receipt residual | 5/5 | 5/5 | 5/5 |
| coordinator additive | 5/5 | 5/5 | 5/5 |
| combined | 0/5 | 0/5 | excl. |

All other registered variants pass 5/5 on every panel: SCV 1 and 4, correlated demand, each capture alone, rotation by 997, blocks of 128 sorted by descending mean, +.25 and +1 ms, sampled evidence and 2× repair.

- **First all-pass bandwidth:** D50 5.25 GB/s (preceding failure 5.0); A50 6.0 (preceding 5.75); D75b 6.0 (preceding 5.75). No reversals. These are tested points, not thresholds.
- **"excl."** means the aggregate necessary condition λW/(H − 1) ≤ R already fails, so no queue simulation was run.
- **Recalibrated gaps** (S and B recomputed by the frozen rule, transport deltas held): D50 5000 5/5, 5500 5/5, 6000 5/5, f110 5/5; A50 5000 0/5, 5500 0/5, 6000 5/5, f110 0/5; D75b 5000 excl., 5500 0/5, 6000 5/5, f110 0/5.
- **Where 100 q/s fails, unchanged inputs:** W(f) = 953f + 40r + 160z = 2839.063 MB per parent, and λ_upper = 121/s. At 52 hosts with one down, each survivor would need 6735.8 MB/s even with perfect balancing. At 6,000 MB/s, f would have to fall to 2.6118 MB per shard request (11.08% below the one-VM D32 measurement) before any tail margin, guard or judge constraint. At least 9 GPUs are needed. No (H, G) under $30,000 satisfies conservation: the largest is 52+9, and 54+9 costs $30,235.83. The gap needs fewer bytes or faster disks, not a better schedule.

## Forecasts

P01–P38: **36 held, 1 missed, 1 untriggered.**

- **The miss:** P38 (+3 ms per grant on D50: 5/5 passed, forecast 0–3), in the favourable direction.
- **Untriggered:** P35 (a 52+9 D75 band), because the judge guard excludes 52+9 at 75 q/s.
- **Validation IDs** P01, P02, P11, P14, P16 and P24 held; the analytical IDs P19 and P22 held.
- **Ledger:** rows 623–659; totals 659 evaluated, 527 held, 132 missed.

| ID | Status | Value | Forecast | ID | Status | Value | Forecast |
|---|---|---:|---|---|---|---:|---|
| P01 | held | 0 | [0, 0] | P20 | held | 1.156 | [0.1, 2.8] |
| P02 | held | 0 | [0, 0] | P21 | held | 1.148 | [0.15, 3.5] |
| P03 | held | 80 | [80, 80] | P22 | held | 8.331e+04 | [80000, 92000] |
| P04 | held | 80 | [74, 80] | P23 | held | 0.001319 | [0, 0.45] |
| P05 | held | 80 | [72, 80] | P24 | held | 0 | [0, 0] |
| P06 | held | 0.7197 | [0.53, 0.86] | P25 | held | 0.9106 | [0.82, 1.16] |
| P07 | held | 0.6877 | [0.52, 0.88] | P26 | held | 0.9987 | [0.93, 1.07] |
| P08 | held | 0.9579 | [0.89, 1.14] | P27 | held | 0 | [0, 0] |
| P09 | held | 0.9205 | [0.72, 1.08] | P28 | held | 80 | [78, 80] |
| P10 | held | 0 | [0, 0] | P29 | held | 80 | [60, 80] |
| P11 | held | 0 | [0, 0] | P30 | held | 80 | [55, 80] |
| P12 | held | 1.164 | [0.12, 1.85] | P31 | held | 0.671 | [0.56, 1.3] |
| P13 | held | 0.7157 | [0.01, 3.5] | P32 | held | 1 | [1, 1] |
| P14 | held | 0 | [0, 0] | P33 | held | 1 | [1, 1] |
| P15 | held | 149 | [149, 149] | P34 | held | 1 | [1, 1] |
| P16 | held | 0 | [0, 0] | P35 | untriggered | None | [0, 0] |
| P17 | held | 9.464 | [9.44, 9.5] | P36 | held | 0 | [0, 2] |
| P18 | held | 13.1 | [13.07, 13.15] | P37 | held | 5 | [3, 5] |
| P19 | held | 2 | [1.99, 2.01] | P38 | missed | 5 | [0, 3] |

## Deviations and disclosures

- **Pre-registration work:** two real 46-host Quota tables were built by the E81 mutation suite (losses 13 and 14).
  Toy tests of E79 and E81 also ran before the freeze.
- **Unregistered smoke runs (discarded):** E80 seed 80199 (60 parents) and E82 seed 82199 (200 parents).
- **E80 fault harness:**
  - run 1 crashed on the issuer's fail-closed exit (BrokenPipe); it was fixed to record an explicit failure;
  - run 2 scored queue capacity against a wrong expectation (6 rejects instead of the correct 5);
  - a scratch path was stripped from the output; run 3 is the recorded result.
- **E82 fault harness:**
  - `kill_receiver` did not trigger (an exact frame count skipped by batched reads); it became a one-shot ≥ 100
    condition, was rebuilt and rerun;
  - the affinity corruption check compared only heads; it now compares every shard's digest.
- **Extension prerequisites:** the 77.5 q/s check crashed on a float Fraction in `static_disk` (integer rates were
  unaffected). It was fixed and rerun.
- **Envelope captures:** 12 captures outside the original 75 were added under the registered transfer rule.
- **`crates/se/src/ack_gate.rs`** was reformatted by rustfmt after all runs (whitespace only), so CI's `cargo fmt --check` passes. The runs used the pre-format source, whose hash is in the run log; the tests pass on both.
- **Code finished after registration:** E80, E82, E83, E84, the driver, the demo, the validator, the page and the
  verifier pieces. Their source hashes are logged before every run (`runs/phase29/runlog-sources.json`).

## Resources

- **Spend and workflows:** $0; 0 measurement workflows; 0 production jobs.
- **Runs:** 168 guarded runs, one heavy group at a time in a 5 GiB scope, two compute threads. The largest scope peak was 1.48 GiB.
- **Disk:** D: free minimum 7.16 GB (limit ≥ 6.0). C: scratch peak 2.84 GiB including the retained 28J/28L scratch (limit 3 GiB; the final verifier's cargo rebuild inside the retained target); this round's own scratch peaked at 164 MiB. The WSL virtual disk is unchanged at 143,492,382,720 bytes.
- **Monitor:** a Windows-side monitor sampled every 30 s (1201 samples, 0 breaches).
- **Timeline (UTC):**
  - T29 05:14:45;
  - registration 05:26:13;
  - pilot 05:29–05:52;
  - E80 05:58–06:22;
  - E82 06:23–06:54, plus envelope captures 11:04 and 11:29;
  - screens 06:55–07:52;
  - bands 07:54–14:05;
  - extension screens 14:10–14:25;
  - E84 14:33–14:48.
