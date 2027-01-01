# Delayed fan-out for a replicated search index: a two-gap admission rule, its simpler controls, and what a coupled CPU, disk and judge replay says about 50 q/s at 100B pages

*28J/28K technical addendum to `docs/MANUSCRIPT-28H.md`. Registered in `REGISTRY-28J.md` before any result. Every
capacity number below is a **simulation** of the E73 coupled queue model (6,000 decimal MB/s per surviving host is an
assumption, not a measurement); the live numbers in §6 come from a real `se e38-serve` process on a small generated
index and say nothing about web-scale speed.*

## 1. Question and answer

The 28H/28I record closed with every advertised rate failing a per-host 6 GB/s disk queue: a query's shallow first wave,
its 40 keyed repairs and its evidence reads each re-enter the same FIFO disks, and a burst of cache misses pushes many
parents through the same slow owner at all three barriers. 28J asked whether delaying the start of a fan-out, with no
loss of work and the wait kept on the end-to-end clock, rescues the original target, **50 average / 100 peak searches per
second at 100B pages under $30,000 per 30 days**, and which scheduling rule earns the credit.

**Answer (simulated).** Yes, with an ordinary pacer. On the original failing input (A1, 3.597 MB per shard-query),
one ordered issuer that spaces first-wave grants by ⌈G/2⌉ = 13.611 ms (S) makes **50 q/s on 46 index hosts + 8 judge
GPUs ($26,998.11 per 30 days) pass a complete 4,100-cell band** (worst p99 .868 s, worst judge p99 .102 s), where
immediate dispatch needs 52+10 ($29,802.75). On the job-4 32 KiB input (D32) the same fleet passes its band too (worst
.399 s), where immediate dispatch needs one more judge GPU. The highest complete rate under $30,000 is **70 q/s on 52+9 D32 ($29,501.67, 4,100 / 4,100, worst p99 .704 s)**, still with S. The two-gap rule T is provably the earliest
schedule inside its envelope, but it is not measurably faster than S or than two credits per gap (T/S .9944, T/K 1.0000
on the primary panel), so its performance claim is retired. 75 q/s has no passing row under $30,000 and 100 q/s stays
excluded by conservation.

| Row | Fleet | USD / 30 days | Schedule | Band | Worst p99 | Worst judge p99 |
|---|---|---:|---|---:|---:|---:|
| 50 q/s, A1 | 46+8 | 26,998.11 | S | 4,100 / 4,100 | .868 s | .102 s |
| 50 q/s, D32 | 46+8 | 26,998.11 | S | 4,100 / 4,100 | .399 s | .125 s |
| 70 q/s, D32 | 52+9 | 29,501.67 | S | 4,100 / 4,100 | .704 s | .128 s |

All rows: 41 ticks around the purchased peak-miss center (λ = 2q · .6, ±1 miss/s), seeds 49201–49205, healthy and losses
0, 10, 23 and the static worst, historical and matched CPU views, all judges and one unavailable; latency from the offered
arrival; a row passes only if every cell passes every gate (p99 ≤ 1 s, judge p99 < 250 ms, utilizations < 1, no growth of
latency or admission wait, gate load < 1).

## 2. The rule and its guarantee

**Setting.** 953 logical shards, each on two hosts of alternating replica banks (C0). Parent j (a cache miss, in
original arrival order) sends its first wave to the owners of turn t(j) = j mod 2. Owner h serves c_ht first-wave shards
on turn t. With f MB per shard-query, r MB per keyed repair contact (40 per parent), z MB per evidence document (160 per
parent) and e_h the evidence MB owned by h, the predicted work of one parent on h is
w_ht = c_ht (f + 40r/953) + e_h. At the reserved service rate B = 6,000 MB/s with a fixed 2% margin,
x_ht = ⌈10⁹ · 1.02 · w_ht / B⌉ ns, and b_h = max(x_h0, x_h1). The plan takes the healthy placement and every single
index-owner loss; all quantities are exact rationals rounded once per owner-turn.

**Requirement (phase-independent envelope).** A release schedule u (nondecreasing, u_j ≥ e_j, the eligibility after the
issuer) is *admissible* when, for every block of consecutive parents i…j, every modeled owner h and **either** starting
turn p, the nominal work the block puts on h is at most b_h + u_j − u_i:

  ⌈m/2⌉ x_h,p + ⌊m/2⌋ x_h,1−p ≤ b_h + (u_j − u_i),   m = j − i + 1.

**Rule T.** G = max_h (x_h0 + x_h1), δ = max_h min(x_h0, x_h1), and u_j = max(e_j, u_(j−1) + δ, u_(j−2) + G).

**Theorem.** (i) Every admissible schedule satisfies u_j ≥ u_(j−1) + δ and u_j ≥ u_(j−2) + G. (ii) T is admissible.
(iii) T is componentwise earliest among admissible schedules.

*Proof.* (i) For m = 2 the requirement reads x_h0 + x_h1 − b_h = min(x_h0, x_h1) ≤ u_j − u_(j−1) for each h; take the
owner attaining δ. For m = 3 starting on the heavier turn it reads 2b_h + min − b_h = x_h0 + x_h1 ≤ u_j − u_(j−2); take
the owner attaining G. (ii) For m = 2k + 1 the left side minus b_h is at most k(x_h0 + x_h1) ≤ kG, and T's pair gaps
chain to u_j − u_i ≥ kG. For m = 2k it is at most (k − 1)(x_h0 + x_h1) + min(x_h0, x_h1) ≤ (k − 1)G + δ, and T chains
k − 1 pair gaps and one adjacent gap. m = 1 is trivial. This holds for every owner and both phases at once. (iii) Let v be
admissible. By (i), v_j ≥ max(e_j, v_(j−1) + δ, v_(j−2) + G). If v_(j−1) ≥ u_(j−1) and v_(j−2) ≥ u_(j−2) then
v_j ≥ u_j; induction on j. ∎

The maxima for G and δ may come from different owners; the even-block bound (k − 1)G + δ can then exceed the exact
requirement, yet T is still earliest, because its two local constraints are each necessary (i) and together sufficient
(ii). **What the theorem does not say.** It bounds the *predicted average* work per turn. A parent's real keyed repairs are
drawn later and can land on one owner; evidence and repairs re-enter the disk after the first wave; the theorem says
nothing about end-to-end p99, and an earlier release can lengthen a downstream queue. Earliest release under a traffic
envelope is established regulator theory (Le Boudec, *A Theory of Traffic Regulators for Deterministic Networks with
Application to Interleaved Regulators*, 2018); the only candidate contribution here is the reduction of this placement's
owner × interval × phase inequalities to two scalars, and it is tested against two simpler controls:

- **S** (uniform spacing ⌈G/2⌉, an ordinary pacer at the same nominal capacity, RFC 3290 Appendix A style shaping), and
- **K** (two credits per pair gap, u_j = max(e_j, u_(j−1), u_(j−2) + G), which can release two parents together).

**Worked example.** Owners (9, 1) and (4, 4): G = 10, δ = 4. Six parents eligible at 0: T 0, 4, 10, 14, 20, 24;
S 0, 5, 10, 15, 20, 25; K 0, 0, 10, 10, 20, 20. K's first two releases put 4 + 4 = 8 units on the second owner with an
allowance of 4 and no elapsed time: K violates the envelope. T is the earliest schedule that does not.

**Verification** (`runs/phase28j/e75-tests.json`): the recurrence equals an independent O(n² · owners · 2) all-interval
oracle on 2,000 synthetic cases (seed 75011, 1–7 owners, 1–35 parents); on 120 tiny cases an exhaustive enumeration of
every ordered integer schedule within a horizon finds T feasible and componentwise minimal; the Rust core
(`crates/se/src/admission.rs`) in debug and release builds matches the Python reference bitwise on 8,000 schedules; seven
mutants (no δ, no G, state means, min of maxima, single phase, reset at the scoring cut, max of maxima) are all caught,
classified as unsafe or too slow; changing any future arrival leaves the issued prefix identical.

**Production reading.** One designated issuer per fleet on an existing coordinator; receipt → sequencer → grant is one
logical queue for every ingress. The replay charges 50 µs of serialized issuer service per miss and a 0.5 ms fixed hop in
every paced arm (and in the overhead-only control O). The gate commits the *actual* dispatch instant, so a pause or late
wake-up is followed by spacing from what happened, never by a burst of expired slots; after a fenced restart the gate
waits one pair gap (half of it for S). No distributed leader protocol is claimed.

## 3. Why pacing helps here

The mechanism is repeated waiting, not sustained overload. In the worst 1% of M0 parents (50 q/s, 46+8, A1, upper tick,
host 13 lost, one judge down) immediate dispatch spends 599 ms in the first wave, 584 ms in repairs and 512 ms in evidence
reads, then 172 ms after the index: the busiest disk runs at .82, but bursts of later first waves queue ahead of an older
parent's repairs and evidence, and the index then releases clumps of 51–71 completions in 10 ms to seven judges. With S
the same parents wait 722 ms once, in the admission queue, then 39, 24 and 18 ms at the three disk barriers and 72 ms after
the index (`runs/phase28j/fig8-tail-stages.png`). The median parent is faster too (−142 ms). Where load is sustained the
pacer cannot help: at 75 q/s on 48+10 the gate runs at .968 of its capacity, its backlog reaches 294 parents and p99 stays
at 1.9–2.7 s (S/F .507, still failing). The overhead-only control O (issuer and hop, no spacing) equals F.

**Robustness (paired, five seeds, never primary rows).** On D32 at 50 q/s the pacer keeps all five seeds under every
perturbation tried except a slower disk (4.5 GB/s: p99 2.93 s): +2 ms issuer hop, 300 µs issuer service (the measured
E77 process CPU), one fewer coordinator worker, +1 ms oversleep on every tenth grant, a 100 ms pause, delivery jitter,
sampled or correlated evidence and bytes, +10% realized bytes, 30% cache, doubled repairs, no judge speed transfer and
SCV 7 bursts. On A1 the margin is thin: +10% realized bytes (2.47 s), 30% cache (2.42 s) and SCV 7 (1.09 s, 1 of 5)
fail, and 4.5 GB/s is excluded by conservation. Removing repair or evidence disk work entirely (unpriced counterfactuals)
leaves immediate dispatch failing at 50 q/s (1.17 / 1.15 s) and does not move the pacer (.77 / .75 s).

## 4. Relation to prior work

Shaping a stream to an arrival envelope and releasing each packet at its earliest conforming instant is classical
(token and leaky buckets, RFC 3290 Appendix A; minimal interleaved regulators, Le Boudec 2018). Breakwater (OSDI 2020)
admits requests with server-driven credits and queueing-delay feedback; Rajomon (NSDI 2025) prices overload across
microservice call graphs. Neither is used here: the issuer has no feedback from the repair and evidence path and every
committed parent completes its original computation. Mackenzie et al. (2017) motivate measuring efficiency together with
effectiveness in multi-stage retrieval; here the retrieved domain, candidate depth and judge are held fixed and only the
schedule changes, so search outputs are identical (E77 checks this on real processes). What this addendum adds is a
measured negative result for the placement-specific rule (T ≈ S ≈ K) and a positive, reproducible result for the
ordinary pacer under a coupled CPU, disk and judge model. No novelty is claimed for FIFO pacing.

## 5. Threats to validity

Everything except E77 is a simulation: 6,000 MB/s per surviving host, the trace's CPU and judge service times and the
one-VM first-wave byte counts are inputs, not measurements of a target host. The gap plan is calibrated to nominal
average work; real keyed repairs concentrate. The issuer is one process on one coordinator: its failover, fencing and
clock behaviour are only tested in virtual time and on a laptop. The fixture in E77 is 16,384 generated rows: it checks
semantics, protocol and dispatch, not speed. The target-host protocol (`docs/TARGET-HOST-REPLICATION.md`) remains
unexecuted.

## 6. Reproducibility

`python3 scripts/reproduce_28j.py --check` (registry inputs unchanged, summary recomputed, 16 validator mutations, the
gate's worked fixture through the Rust core, the hand queue fixtures in both kernels); `--cell "M0 S 49101"`,
`--band-cell d32_50:2049` and `--panel M0` rerun saved cells in a scratch directory (one saved cell of each band and one
failed arm were reproduced exactly from a clean directory). `SE_BIN=... python3 scripts/demo_28j.py` runs the live
dispatcher on the generated fixture in under two minutes. The verifier (`scripts/verify.py`) runs all of it in CI.
