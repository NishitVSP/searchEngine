# Decision report · 28J/28K · delayed fan-out under the coupled CPU, disk and judge replay

Registered at `3b01843` (REGISTRY-28J.md, `docs/registry-28j.json`) before any E74–E77 endpoint; results in the 28K
commit. J0 = 2027-01-01 12:17:02 UTC. **$0**: no measurement workflow, no rental, no fetch; all capacity numbers are
simulations of the E73/E76 coupled queue model with 6,000 decimal MB/s per surviving host **assumed**; E77 ran real
processes on a small generated fixture. Deployment defaults (R3, the engine's dispatch) are unchanged; the regulator is
opt-in experimental code.

## 0. The strongest fully supported claim

In the coupled CPU, disk and judge replay (6 GB/s per surviving host assumed), **an ordinary first-wave pacer, one
ordered issuer spacing fan-outs by half the placement's pair gap, makes the original target, 50 average / 100 peak
searches per second at 100B pages, pass every one of 4,100 cells on 46 index hosts + 8 judge GPUs for $26,998.11 per
30 days, on the original failing storage input (A1) and on the 32 KiB input (D32).** Unchanged FIFO fails both
(A1: needs 52+10, $29,802.75; D32: 94 of 120 screen cells pass, and its full band on the same fleet fails 3 of its first 400 cells, stopping there).
The highest complete rate under $30,000 is 70 q/s on 52+9 ($29,501.67, D32). The placement-specific two-gap rule is
correct but no faster than the simple pacer, so it gets no credit.

| Fleet | USD / 30 days | Offered avg / peak | Storage input | Schedule | Cells complete / required | Worst p99 | Worst judge p99 | Classification |
|---|---:|---|---|---|---:|---:|---:|---|
| 46 + 8 | 26,998.11 | 50 / 100 | A1 (3.597 MB, jobs 1–2) | S | 4,100 / 4,100 | .868 s | .102 s | full simulated pass |
| 46 + 8 | 26,998.11 | 50 / 100 | D32 (2.937 MB, job 4, one VM) | S | 4,100 / 4,100 | .399 s | .125 s | full simulated pass |
| 46 + 8 | 26,998.11 | 50 / 100 | D32 | F (unchanged) | 400 / 4,100, stopped at first failure | .573 s | .251 s | band rejected |
| 46 + 9 | 27,299.19 | 50 / 100 | D32 | F | extended 300 / 300 | .656 s | .230 s | screen passed only |
| 52 + 10 | 29,802.75 | 50 / 100 | A1 | F | extended 300 / 300 | .893 s | .218 s | screen passed only |
| 52 + 9 | 29,501.67 | 70 / 140 | D32 | S | 4,100 / 4,100 | .704 s | .128 s | full simulated pass |
| 54 + 8 | 29,934.75 | 75 / 150 | D32 | S | pre-screen 5 / 5, judge guard fails | .901 s | .201 s | screen rejected |

## 1. Did unchanged 50/46+8 D32 pass?

**No.** The 28H disk-queue study never tested the job-4 32 KiB input (D32, 2.937204736 MB per shard-query) at 50 q/s;
its 50 q/s rows used A1 (3.597444096 MB) and D128 (3.834343424 MB). E74 ran the missing 120-cell screen with the
unchanged E73 kernel (ticks 59/60/61 × healthy and static worst loss 13 × historical and matched CPU × seeds
49101–49105 × 8 and 7 active judges): **94 of 120 pass**. All 26 failures are judge p99 ≥ 250 ms, all with one judge
unavailable (historical lost: 4/15 pass; matched lost: 6/15; healthy: 12/15 each). Worst integrated p99 .678 s (inside the
1 s gate), worst judge p99 .268 s. First failing key: historical CPU, host 13 lost, tick −1 (59/s), seed 49105, 7 active.
The busiest disk ran at .669. The tail is not disk-bound: up to 40–68 parents finish the index inside 10 ms (against 8–9
arrivals per 10 ms), and the seven judges absorb each clump as a queue.

The direct controls the 28H screens did not contain both reject: **58 q/s 46+8 A1** 5/5 upper cells fail (p99 up to
7.12 s, judge up to .69 s) and **60 q/s 48+10 A1** 5/5 fail (p99 up to 5.62 s). Neither was inferred from a neighbour.
The 24 registered archived cells plus an 8-cell disclosed supplement (all five old points) reproduce with zero difference.

## 2. Did a scheduler restore 50 q/s on the same A1 disk workload?

**Yes, in the coupled model, on the original failing input.** On M0 (50 q/s, 46+8, A1, upper tick 61/s, host 13 lost,
seven of eight judges, historical CPU) immediate dispatch F has median p99 1.672 s and judge p99 .40 s (0/5 seeds pass).
The uniform pacer S (one grant every ⌈G/2⌉ = 13.611 ms from one issuer, 50 µs issuer service and 0.5 ms hop charged)
gives .771 s and .100 s (5/5). The same arrivals, requests, repairs, evidence and per-host work are replayed (executed
disk and CPU per host identical across arms to 1e−8), and latency is measured from the **offered** arrival, so admission
wait is inside every number.

*What the admission delay cost.* In the worst 1% of parents the admission wait averages 722 ms (median over seeds;
admission p99 537–637 ms per seed, backlog up to 79 parents), yet the median latency fell by 142 ms and the tail mean by
1.0 s (1,866 → 862 ms). *Which later queues got shorter:* first wave 599 → 39 ms, repairs 584 → 24 ms, evidence 512 →
18 ms, post-index 172 → 72 ms. Each parent now waits once, in one FIFO, instead of at three disk barriers behind bursts of
later fan-outs; index completions no longer clump (10 ms bursts 51–71 → 8–10), so the seven judges see a smoother stream
(judge p99 .40 → .10 s). The association diagnostic does not discriminate: on the critical owner a later unfinished first
wave is present for 100% of tail parents under F and under S alike (J06 held at 1.0, but it is not evidence of cause; the
interventions are).

*Was an equally cheap standard control as good?* S **is** the standard control and it is the one that works; T and K are
within 0.6% of it. The claim rests on a complete band: **50 q/s on 46+8 A1 with S passes 4,100 of 4,100 cells**
(41 ticks × seeds 49201–49205 × healthy and losses 0, 10, 13, 23 × both CPU views × 8 and 7 judges): worst p99 .868 s,
worst judge .102 s, worst p99.9 1.204 s, busiest disk .820, admission p99 ≤ 720 ms. The same-input FIFO counterexample is
M0 itself (0/5) and the anchor ladder: F fails the pre-screen at 46+8, 46+9, 48+8, 48+9, 48+10, 50+9 and 50+10, and first
passes the extended screen at **52+10 ($29,802.75)**, 300/300 (worst .893 s). Pacing therefore replaces **6 index hosts
and 2 judge GPUs, $2,804.64 per 30 days**, on this input. On D32 the same comparison is one judge GPU: FIFO needs 46+9
($27,299.19, 300/300 extended, worst .656 s), S passes 46+8.

## 3. Did the two-gap rule T survive its two controls?

**The theorem holds; the performance claim does not.** G and δ come out at 27.222 ms and 1.239 ms for 46 hosts on A1
(22.284 / 1.015 ms on D32); both maxima come from the same (lost 13, owner 23) pair. The recurrence equals the independent
all-interval oracle on 2,000 cases, is the componentwise minimum on 120 exhaustively enumerated tiny cases, matches the
Rust core bitwise in debug and release, and catches all seven mutants; a future suffix never changes the issued prefix.
On M0 the paired medians are **T/S = .9944 and T/K = 1.0000** (registered requirement ≤ .95 for each). Because δ is tiny
next to G/2, T and K differ only in a handful of adjacent grants, and T's 0.6% edge over S is noise-sized. T's specific
gate fails, the extra-performance claim is retired, and S, the ordinary uniform pacer, is frozen as the challenger by the
registered rule (S/F = .459, 5/5 seed wins, median p50 −142 ms, all tail gates passed, zero work differences). The
overhead-only control O changes nothing (O/F = 1.000 on M0 and 1.001 on M1): the gain is the spacing, not the issuer.

| Row | F median p99 (s) | S | K | T | S/F | T/S | T/K |
|---|---:|---:|---:|---:|---:|---:|---:|
| M0 50 q/s 46+8 A1 | 1.672 (0/5) | 0.771 (5/5) | 0.765 (5/5) | 0.765 (5/5) | 0.459 | 0.9944 | 1.0000 |
| M1 50 q/s 46+8 D32 | 0.639 (0/5) | 0.402 (5/5) | 0.399 (5/5) | 0.399 (5/5) | 0.621 | 0.9931 | 1.0000 |
| M2 50 q/s 46+8 D128 | 2.487 (0/5) | 1.126 (1/5) | 1.122 (1/5) | 1.122 (1/5) | 0.453 | 0.9960 | 1.0000 |
| M3 60 q/s 48+10 D32 | 0.932 (0/5) | 0.498 (5/5) | 0.495 (5/5) | 0.495 (5/5) | 0.534 | 0.9924 | 1.0000 |
| M4 75 q/s 48+10 D32 | 4.602 (0/5) | 2.430 (0/5) | 2.423 (0/5) | 2.423 (0/5) | 0.507 | 0.9978 | 1.0000 |

Medians of five within-seed values (seeds 49101–49105), upper tick, static worst loss, historical CPU, one judge unavailable; (passing seeds under the registered E76 rule). M2 (D128) and M4 (75 q/s) fail under every arm: pacing halves their p99 but cannot remove sustained load (M4's gate runs at .968 of its capacity and its admission backlog reaches 294 parents).

## 4. The cheapest complete 50 q/s row and the highest complete q/s row under $30,000

**Cheapest complete 50 q/s row: 46+8 at $26,998.11 per 30 days, with S, on either input.** Both sealed bands pass every
cell: A1 (4,100 / 4,100, worst p99 .868 s, judge .102 s) and D32 (4,100 / 4,100, worst .399 s, judge .125 s). Cost per
million offered searches: $26,998.11 × 10⁶ / (30 × 86,400 × 50) = **$208.32**. Without pacing the cheapest rows that pass
the extended screen are 46+9 on D32 ($27,299.19) and 52+10 on A1 ($29,802.75); neither was banded (registered priority).
The D128 input (3.834 MB) fails at 46+8 even paced (M2: 1 of 5 seeds); it was not screened further (registered scope:
pilot plus the chosen D32 fleet, which is the same fleet).

**Highest complete rate under $30,000: 70 q/s on 52+9, D32, S, $29,501.67 (4,100 / 4,100; worst p99 .704 s, judge
.128 s, p99.9 1.032 s, busiest disk .828, admission p99 ≤ 548 ms; $162.60 per million offered searches).** The throughput
search went from the top: every eligible 80 q/s row fails its five-cell pre-screen (F p99 ≥ 3.4 s; S is unstable on
50 hosts, gate load 1.007, and fails at 52–54 hosts, best 1.65 s); at 75 q/s the single row whose S pre-screen passes
(54+8, worst .901 s) fails the standalone judge guard with eight GPUs, and nine GPUs exceed $30,000 (54+9 = $30,235.83);
at 70 q/s S first survives on 52+8 (judge guard rejects 8 GPUs) and then on 52+9, whose 300-cell extended screen
(300 / 300, worst .667 s), fresh seeds 74101–74105 (40 / 40) and sealed band all pass. One extended screen of the six
allowed was used; rows below 70 q/s were not screened (the search stops at the first pass). F never survives a pre-screen
above 50 q/s (best at 70: 1.375 s on 52+9). This is a tested maximum on the registered grid, not a global one.

**75 q/s below $28,500: no.** No 75 q/s row passes under $30,000 at all; the milestone stays missed. The sealed selection
manifests are `runs/phase28j/e76-selection-{d32_50,a1_50,d32_above50}.json` (sha256 alongside), each written before its
first confirmation cell.

**Most limiting unresolved hardware assumption:** the 6,000 MB/s sustained per-host read rate under this burst pattern
(28H: 4.5 GB/s diverges at 75 q/s; 9 GB/s is the smallest passing tested rate without pacing), together with the one-VM
first-wave byte count (D32 is a single unreplicated VM).

## 5. What ran in a real process

**Executed against real processes.** `scripts/e77_dispatch.rs` (the same `crates/se/src/admission.rs` core) ran as a
first-wave permit issuer over pipes; `python/e77_live.py` drove two `se e38-serve` processes (the existing release
binary, strict U, `--floor`, one worker each, `SE_POSTINGS_ADVICE=lookahead-heads SE_LOOKAHEAD_KB=32` for every arm) on
two disjoint generated 8,192-row shards (synthetic tokens, `.invalid` URLs, equal-score duplicates, no-match terms), each
built with `se index`, `kth` 10/200, `range-stats` 64/4,096, `e31-manifest` and `e38-verify`. One parent = one grant (F:
none) + one shallow request to each shard; keyed repairs and evidence never ask again. Gap plan: 50 q/s, 46+8, D32
(G = 22.284 ms, δ = 1.015 ms). Three streams (seeds 77101–77103) at the upper tick 61/s, 100 warm-up + 2,000 timed
parents each, the leading arm rotated by seed.

| Arm | Parents completed | p50 ms | p99 ms | admission p99 ms | early grants at the dispatch boundary |
|---|---:|---:|---:|---:|---:|
| F | 6,300 | 2.54 | 6.74 | 5.19 | 0 |
| S | 6,300 | 49.05 | 292.99 | 291.98 | 0 |
| K | 6,300 | 34.46 | 229.74 | 228.63 | 0 |
| T | 6,300 | 33.51 | 221.88 | 220.52 | 0 |

**24,000 timed parents (25,200 with warm-up), 50,400 shard replies, 0 missing, 0 invalid, 0 duplicate;
normalized replies (only `us` and `cpu_ns` removed) identical across F, S, K and T for all 18,900 parent × arm
comparisons.** No paced grant violated its integer constraints at the client's dispatch boundary. T's grant overshoot
(write − earliest, issuer clock, 6,300 grants): p50 .330 ms, p95 2.151 ms, p99 2.447 ms, max 2.746 ms. On this tiny index
there is no disk queue to shorten, so pacing only adds admission delay (the hand fixture's second case): the live run is
evidence about semantics and dispatch mechanics, not about speed.

*Costs.* The gate decision alone: median 3.46 ns raw, 2.6 ns over an empty loop (1,000,000 tickets × nine runs,
checksummed). The issuer process used 257–300 µs of CPU per grant including spin-waits and wake-ups (10 ms tick
resolution), above the 50 µs serialized-service assumption; that overrun is reported and the work-conserving issuer
sensitivity is run at 300 µs; the +2 ms hop sensitivity covers the measured p99 overshoot.

*Virtual time* (100,000 tickets per policy, four ingress sources into one sequencer, repeated timestamps, +1 ms oversleep
on every tenth grant, one 100 ms stall, a fenced owner epoch, cancelled tickets): 0 envelope violations, no burst after
the stall, the fence's quiet period honoured, a cancelled ticket leaves the gate unchanged.

*Injected faults* (each must fail explicitly; none may return a successful partial reply): stale generation, duplicate
ordinal, out-of-order submit, wrong ACK, unknown policy, impossible gap pair, over-long frame, EOF before DRAIN,
backpressure (5 REJECTs at a 4-ticket limit), shutdown with a full channel, and a fixture child killed mid-run
(50 parents incomplete, 0 partial successes): **0 silent successes**. DRAIN with work pending drains all five and counts
exactly. Reproduce: `SE_BIN=/path/to/se python3 scripts/demo_28j.py` (100 parents, under two minutes after the build;
not a registered timing) and `python3 -B python/e77_live.py run SE DIR ISSUER OUT 2000 100`.

## 6. Adverse results and limits of transfer

Bounded paired sensitivities (historical CPU, static worst loss, one judge down, upper tick, seeds 49101–49105; median
p99 in s and passing seeds; never promoted to primary rows):

| Perturbation | A1 46+8 F | A1 46+8 S | D32 46+8 F | D32 46+8 S |
|---|---:|---:|---:|---:|
| registered base | 1.672 (0/5) | 0.771 (5/5) | 0.639 (0/5) | 0.402 (5/5) |
| +2 ms issuer hop | 1.672 (0/5) | 0.773 (5/5) | 0.639 (0/5) | 0.404 (5/5) |
| issuer service 300 µs (measured E77 CPU) | 1.672 (0/5) | 0.771 (5/5) | 0.639 (0/5) | 0.402 (5/5) |
| one fewer coordinator worker | 1.672 (0/5) | 0.771 (5/5) | 0.639 (0/5) | 0.402 (5/5) |
| +1 ms oversleep every tenth grant | 1.672 (0/5) | 0.801 (5/5) | 0.639 (0/5) | 0.405 (5/5) |
| one 100 ms issuer pause at 900 s | 1.672 (0/5) | 0.771 (5/5) | 0.639 (0/5) | 0.402 (5/5) |
| 0–1 ms endpoint delivery jitter | 1.673 (0/5) | 0.772 (5/5) | 0.639 (0/5) | 0.403 (5/5) |
| sampled evidence (160 draws) | 1.672 (0/5) | 0.771 (5/5) | 0.639 (0/5) | 0.402 (5/5) |
| CPU-correlated first-wave bytes | 1.701 (0/5) | 0.852 (5/5) | 0.664 (0/5) | 0.428 (5/5) |
| permuted first-wave bytes | 1.725 (0/5) | 0.864 (5/5) | 0.668 (0/5) | 0.432 (5/5) |
| realized bytes +10%, gate calibrated to nominal | 3.332 (0/5) | 2.474 (0/5) | 0.926 (0/5) | 0.607 (5/5) |
| 30% cache (70 misses/s upper tick) | 4.835 (0/5) | 2.423 (0/5) | 1.101 (0/5) | 0.560 (5/5) |
| 4.5 GB/s service, 6 GB/s gaps | conservation excluded | conservation excluded | 3.046 (0/5) | 2.934 (0/5) |
| repair bytes × 2 | 1.773 (0/5) | 0.774 (5/5) | 0.666 (0/5) | 0.404 (5/5) |
| no judge speed transfer | 1.735 (0/5) | 0.784 (5/5) | 0.693 (0/5) | 0.438 (5/5) |
| combined demand stress | conservation excluded | conservation excluded | conservation excluded | conservation excluded |
| SCV 1 (Poisson) | 0.527 (5/5) | 0.332 (5/5) | 0.317 (5/5) | 0.283 (5/5) |
| SCV 4 (registered) | 1.672 (0/5) | 0.771 (5/5) | 0.639 (0/5) | 0.402 (5/5) |
| SCV 7 | 2.472 (0/5) | 1.089 (1/5) | 0.975 (0/5) | 0.504 (5/5) |

**Strongest adverse results.** On A1 the pacer's margin is thin: a gate calibrated to nominal bytes while the realized
first wave is 10% larger fails (2.47 s), 30% cache (70 misses/s) fails (2.42 s), and SCV 7 arrivals fail on 4 of 5 seeds
(1.09 s; J30: SCV 7 / SCV 4 = 1.426); 4.5 GB/s is excluded outright by conservation (4,701 MB/s needed per surviving
host). On D32 the pacer survives every perturbation except 4.5 GB/s (2.93 s). The timing realism checks (hop, measured
issuer CPU, oversleep, pause, jitter, one fewer coordinator worker) cost at most 30 ms. Counterfactuals on M0 (unpriced):
removing repair disk work or evidence disk work leaves F failing (1.17 s, 1.15 s) and S unchanged (.77 s, .75 s): the pacer
has already removed the repeated-waiting penalty; at 75 q/s F improves to 2.60/3.05 s and S stays at 2.42 s, so sustained
load, not re-entry, is the limit there.

**Limits of transfer.** Simulation only; 6 GB/s sustained per host under this burst pattern is assumed; D32 is one VM;
the gate is calibrated to average work and a real host's bytes vary; the issuer is one process (failover untested beyond
virtual time); E77 ran on a 16,384-row generated fixture. **What would reverse the headline:** a target host whose
sustained read rate under these bursts is materially below 6 GB/s, or first-wave bytes more than about 10% above the
calibration on the A1 input. The target-host protocol (`docs/TARGET-HOST-REPLICATION.md`) is the way to find out; it is
not executed here.

## 7. Forecasts, ledger and bookkeeping

**Forecasts J01–J30** (registered at `3b01843`; values in `runs/phase28j/summary.json`): **28 held, 2 missed, 0 unscored**.
Capacity and mechanism: 20 held, 2 missed; validation (J09–J11, J25–J29): 8 held. Both misses are favourable: J16 (T's
median judge p99 .102 s, below [.12, .29]) and J24 (the above-50 D32 band was forecast to fail; 70 q/s on 52+9 passed
4,100 / 4,100). **Ledger 612 evaluated, 481 held, 131 missed** (rows 583–612).

| ID | Value | Interval | | ID | Value | Interval | |
|---|---:|---|---|---|---:|---|---|
| J01 | 94 | [60, 120] | held | J16 | 0.1018 | [0.12, 0.29] | missed |
| J02 | 0.6776 | [0.48, 1.4] | held | J17 | 0 | [0, 0] | held |
| J03 | 0.2684 | [0.16, 0.36] | held | J18 | 0.6122 | [0.32, 1.05] | held |
| J04 | 5 | [4, 5] | held | J19 | 0.5313 | [0.25, 0.95] | held |
| J05 | 5 | [4, 5] | held | J20 | 0.5053 | [0.18, 0.9] | held |
| J06 | 1 | [0.35, 1] | held | J21 | 1 | [1, 1] | held |
| J07 | 27.22 | [24, 32] | held | J22 | 1 | [1, 1] | held |
| J08 | 1.239 | [0.05, 4] | held | J23 | 1 | [1, 1] | held |
| J09 | 0 | [0, 0] | held | J24 | 1 | [0, 0] | missed |
| J10 | 0 | [0, 0] | held | J25 | 0 | [0, 0] | held |
| J11 | 0 | [0, 1e-08] | held | J26 | 0 | [0, 0] | held |
| J12 | 0.4588 | [0.23, 0.78] | held | J27 | 2.447 | [0.01, 8] | held |
| J13 | 0.9944 | [0.9, 1.16] | held | J28 | 3.458 | [1, 250] | held |
| J14 | 1 | [0.9, 1.14] | held | J29 | 0 | [0, 0] | held |
| J15 | 0.765 | [0.3, 1.1] | held | J30 | 1.426 | [1.08, 4.5] | held |

**Deviations (all in `runs/phase28j/attempts.json`).** The registered 24-cell reproduction rule covered only two of the
five old points; an 8-cell disclosed supplement covers all five (32 cells, 0 differences). Kernel temp files moved to
RAM (`/dev/shm`) after the anchors (never D:). The throughput row screen ran the pre-screen before the judge guard and
E72 bound (both remain necessary). The issuer's process CPU per grant (257–300 µs with spin) overran the 50 µs
assumption; the sensitivity ran at 300 µs. J27 pools all 6,300 T grants, including 300 warm-up grants (the registration
named 6,000 timed parents; the timed-only subset was not kept separately). The fourth band used the registered
"matched policy control at the best winning row" (F on 50/46+8 D32), because no earlier band failed.

**Jobs and spend.** Measurement workflows dispatched: **0** (all four production jobs stay spent). Spend: **$0**. Compute:
the laptop only, one heavy group at a time under a 5 GiB scope, two workers. Scratch peak 2.02 GiB (cap 3 GiB, including
retained 28A–28I scratch); D: free minimum 7.17 GB (floor 6.0); WSL virtual disk unchanged (143,492,382,720 bytes).
Elapsed: J0 12:17:02 UTC to the 28K commit (see the morning note). Commits: registration `3b01843`, results 28K. CI: the
ordinary serial workflow on the final push.

## 8. One next experiment

**Next experiment (not run): replicate the D32 bytes and the 6 GB/s service curve on one target-class host under the
paced arrival pattern.** Falsifier: on the target host, with the recorded 50 q/s upper-tick paced grant sequence replayed
against one shard group, the measured first-wave bytes exceed 2.937 MB × 1.10 per shard-query or the device's sustained
service under those bursts falls below 6,000 MB/s, either of which takes the A1 margin away (the +10% and 4.5 GB/s
sensitivities fail). Cost: one rented AX102-class host for about a day (order of $10), outside this $0 campaign; it needs
the owner's authorization and follows `docs/TARGET-HOST-REPLICATION.md`.
