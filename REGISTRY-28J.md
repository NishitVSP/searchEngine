# REGISTRY 28J · E74 FIFO controls and tail diagnostic, E75 two-gap first-wave regulator, E76 paced coupled replay, E77 live dispatcher

Registered 2027-01-01 from `de331d0` (28I close, CI green), before any E74–E77 endpoint, before any value of the gate
gaps G and δ and before any paced replay. Machine-readable copy: `docs/registry-28j.json` (input sha256, gates, the 30
forecasts); where the two differ, the JSON rules. This is a separate follow-up requested by the owner after the
five-day campaign closed; the 28A–28I record stays as committed. Only the Rust gate core
(`crates/se/src/admission.rs`, four unit tests on synthetic numbers) exists before registration. Source written later is
hashed into a private append-only run log before its first real output and published as sanitized metadata in 28K.

**Clock.** J0 = 2027-01-01 12:17:02 UTC. Work budget 15 h (to 2027-01-02 03:17:02 UTC). Measurements end at
01:32:02 UTC (the last 105 minutes are close-out only); the campaign's experiment cutoff (2027-01-02 17:47:58 UTC) and
hard stop (2027-01-03 17:47:58 UTC) are later and unchanged. **$0, local only**: no measurement workflow dispatch or
rerun (all four production jobs are spent), no rental, Colab, corpus or model fetch, no host or block-device changes.
R3 stays the deployment default; E70 stays retired; the judge, depth, domain, route, ties and cache are unchanged; no
request is dropped, shed or deferred. Compute: WSL2 (7.7 GB), one heavy group under
`systemd-run --user --scope -p MemoryMax=5G`, at most two compute threads, C: scratch ≤ 3 GiB combined, D: ≥ 6.0 GB.

## Workload and prices (unchanged)

One stream of cache misses, 1,800 s, `queue25a.common_parents` (hyperexponential, SCV 4), center λ = 2q(1 − .40),
ticks λ − 1, λ, λ + 1; the first 10% of parents by original arrival order warm up. 953 shards, 40 keyed repairs of
.9843580491 MB, 160 evidence documents of .0033273695320745866 MB, C0 turns tied to the original ordinal, 6,000 MB/s per
surviving host, D's process ratio .8371938116641807 on the U first-wave arm only. First-wave inputs (MB per
shard-query): **A1** 3.597444096, **D128** 3.834343424, **D32** 2.937204736 (one VM, unreplicated), **J3** 7.219605504
(static stress only). Bill 770,379 + 36,708 H + 30,108 G cents per 30 days; rows need < 3,000,000 cents; the 75 q/s
milestone needs < 2,850,000.

## E74 — the comparisons 28H did not run

1. Reproduce 24 archived E73 cells (sorted strata, round-robin, rule in the JSON) to ≤ 1e−8 s with identical
   decisions; 50/A1 first, 75/D32 second.
2. **First new endpoint: 50 q/s, 46+8, D32, FIFO, 6 GB/s**, the unchanged E73 kernel, 120 cells (ticks 59/60/61 ×
   healthy and static worst loss × historical and matched CPU × seeds 49101–49105 × 8 and 7 active judges).
3. Direct controls at the upper tick, static worst loss, historical CPU, one judge down, five seeds: **58 q/s 46+8 A1**
   and **60 q/s 48+10 A1**. If all five pass, the 120-cell screen is completed before it is called passed. No failure is
   inferred from a neighbouring rate.
4. Parent-level diagnostic: e − a = (u − a) + (b − u) + (c − b) + (d − c) + (e − d) (offered, dispatch, first wave,
   repairs, index/evidence, final); for the exact worst 1% (ties by ordinal) the mean of each term and the late count per
   barrier; the fraction whose repair or evidence stage found, on its last-finishing owner, an unfinished first wave of a
   later parent (association only); inter-completion gaps and 10/50 ms bursts at four boundaries.

## E75 — the two-gap regulator

For each (H, scenario): c_ht = first-wave shards of owner h on C0 turn t (`e34_replay.schedules(H, lost)["C0"]`),
e_h = evidence MB (`e73_replay.evidence_maps`), w_ht = c_ht (f + 40r/953) + e_h in exact rationals,
x_ht = ⌈10⁹ · 1.02 · w_ht / 6000⌉ ns, **G = max (x_h0 + x_h1)** and **δ = max min(x_h0, x_h1)** over the healthy plan and
every single owner loss, frozen per row. Release rules (ns, one ordered issuer, first wave only):

| Arm | Rule |
|---|---|
| F | u_j = a_j (E73 times, no ns conversion) |
| O | issuer overhead only: p_j = max(a_j, p_(j−1)) + 50 µs, e_j = p_j + 0.5 ms, u_j = e_j |
| S | u_j = max(e_j, u_(j−1) + ⌈G/2⌉) |
| K | u_j = max(e_j, u_(j−1), u_(j−2) + G) |
| T | u_j = max(e_j, u_(j−1) + δ, u_(j−2) + G) |

Stability before any run: S needs λ_upper·⌈G/2⌉ < 10⁹, K and T need λ_upper·max(G/2, δ) < 10⁹ ns/s; a failing arm is
rejected for that row and the 1.02 margin is never reduced. Proof obligations (necessity, sufficiency, earliest release)
and tests: ≥ 2,000 synthetic cases (seed 75011) against an independent all-interval oracle, ≥ 100 tiny brute-force
cases, Rust debug and release, six mutants, prefix causality, and the worked fixture (owners (9, 1) and (4, 4): G = 10,
δ = 4; six arrivals at 0 give T 0,4,10,14,20,24, S 0,5,…,25, K 0,0,10,10,20,20). Earliest release under an envelope is
established regulator theory (Le Boudec 2018); the candidate contribution is only the reduction of this placement's
owner/interval/phase constraints to two scalars, tested against simpler controls.

## E76 — paced coupled replay, panel, grid and bands

Paced release times replace only the kernel's arrival times; `e73.finish` keeps the **original offered times** as the
latency origin; every offered request is admitted and drains after the window. A cell passes when the E73 gates pass
(p99 ≤ 1,000 ms, judge p99 < 250 ms, utilizations < 1, no growth, disk < 1), admission wait does not grow (same test) and
the gate bound is < 1. Work recomputed from executed events must be identical across arms.

**Mechanism panel** (historical CPU, static worst loss, one judge down, upper tick, seeds 49101–49105; F, S, K, T on every
row, O on M0 and M1): M0 50/46+8 A1, M1 50/46+8 D32, M2 50/46+8 D128, M3 60/48+10 D32, M4 75/48+10 D32.
*Operational gate (M0)*: median paired p99 ratio vs F ≤ .80, ≥ 4/5 seed wins, median p50 increase ≤ 75 ms, zero
correctness changes, both tail gates on all five seeds. *T gate*: operational, T/S ≤ .95 and T/K ≤ .95, ≥ 4/5 wins
against each, median judge p99 ≤ 1.02 × each. Challenger: T if its gate passes, else S, else K if operational, else S as a
labeled diagnostic.

**Grid**: 50 anchors on D32 and A1 (46+8, 46+9, 48+8, 48+9, 48+10, 50+9, 50+10, 52+10, ascending bill); throughput
q ∈ {55, 58, 60, 65, 70, 75, 80} × H ∈ {46, …, 54} × G ∈ {8, …, 12} on D32 under $30,000 (75 milestone < $28,500).
Analytic screens → five-seed upper-tick pre-screen (F and challenger) → extended screen (240/300 cells) → fresh seeds
74101–74105 (reported, never used to select) → write-once selection manifest → bands (41 ticks × seeds 49201–49205 ×
states × views × judge counts, 3,280/4,100 cells, all must pass). At most four new bands, in the JSON's priority order;
fallback 45 then 40 q/s if no 50 band passes. Sensitivities (timing, spatial, demand, burstiness, counterfactual) are
never promoted to primary rows.

## E77 — a real process

`scripts/e77_dispatch.rs` (the same `admission.rs` core) is a first-wave permit issuer with a newline protocol over
pipes; `python/e77_live.py` drives two generated 8,192-row shards served by the existing release `se e38-serve`. Positive
test: three streams (seeds 77101–77103) at 61/s, 2,000 timed parents + 100 warmups each, arms F/S/K/T on identical
inputs, normalized reply equality by original ordinal; fault tests refuse every injected error with no successful
partial reply; a ≥ 1,000,000-ticket nine-run microbenchmark. Synthetic timing on a small index is never a web-scale
speed claim.

## Forecasts (prospective guesses, separate from the gates)

| ID | Path | Prediction | ID | Path | Prediction |
|---|---|---|---|---|---|
| J01 | fifo.d32_50.pass_cells | [60, 120] | J16 | m0.t_judge_s | [.12, .29] |
| J02 | fifo.d32_50.worst_total_s | [.48, 1.40] | J17 | m0.t_specific_pass | [0, 0] |
| J03 | fifo.d32_50.worst_judge_s | [.16, .36] | J18 | m1.t_over_f | [.32, 1.05] |
| J04 | fifo.a1_58.upper_fail_count | [4, 5] | J19 | m3.t_over_f | [.25, .95] |
| J05 | fifo.a1_60.upper_fail_count | [4, 5] | J20 | m4.t_over_f | [.18, .90] |
| J06 | m0.f_overtaken_fraction | [.35, 1] | J21 | screen.d32_50_46_8.any_pass | [1, 1] |
| J07 | gate.a1_46.pair_ms | [24, 32] | J22 | confirm.d32_50.first_sealed_pass | [1, 1] |
| J08 | gate.a1_46.adjacent_ms | [.05, 4] | J23 | confirm.a1_50.first_sealed_pass | [1, 1] |
| J09 | gate.oracle_disagreements | [0, 0] | J24 | confirm.d32_above50.first_sealed_pass | [0, 0] |
| J10 | gate.prefix_causality_errors | [0, 0] | J25 | live.reply_errors | [0, 0] |
| J11 | replay.native_max_abs_s | [0, 1e−8] | J26 | live.dispatch_early_count | [0, 0] |
| J12 | m0.s_over_f | [.23, .78] | J27 | live.t_overshoot_p99_ms | [.01, 8] |
| J13 | m0.t_over_s | [.90, 1.16] | J28 | live.core_raw_ns | [1, 250] |
| J14 | m0.t_over_k | [.90, 1.14] | J29 | live.silent_fault_successes | [0, 0] |
| J15 | m0.t_total_s | [.30, 1.10] | J30 | stress.m0_scv7_over4 | [1.08, 4.5] |

Values go to `runs/phase28j/summary.json` at these paths; inclusive intervals on raw values; ledger rows from 583.
J09–J11 and J25–J29 are software-validation predictions, reported apart from the capacity and mechanism rows. A count is
scored only on its full denominator; an untriggered band is unscored; an interrupted band is incomplete.
