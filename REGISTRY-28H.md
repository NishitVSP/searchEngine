# REGISTRY 28H · E71 capacity economics and grid, E72 all-interval late-parent bound, E73 coupled CPU and disk queue

Registered 2026-12-31 from `c25ea82` (CI green), before any E71 grid output and before any E72 or E73 output on real
traces. Machine-readable copy: `docs/registry-28h.json`; where the two differ, the JSON rules. Only the E71 analytic
regression arithmetic (`runs/phase28h/e71-analytic.json`, values the directive already stated) and unit tests ran
before this registration. Clock unchanged: experiments and confirmations end 2027-01-02 17:47:58 UTC, hard stop
2027-01-03 17:47:58 UTC. **Local work only**: frozen traces and committed aggregates, no measurement workflow (all four
production jobs are used), no rented hardware, no fetch of corpora or models, $0. R3 stays the deployment default.
E70 stays retired. No ranking variants, training, index rebuilds or relevance evaluations.

Compute: the owner's laptop under WSL2 (7.7 GB visible), one heavy process group at a time under
`systemd-run --user --scope -p MemoryMax=5G`, at most two compute threads, numerical libraries single-threaded, Rust
built with standalone `rustc -O` in C: scratch (no crates), C: scratch ≤ 3 GB in total, D: ≥ 6.0 GB free.

## Inputs (sha256 in the JSON)

| Name | First-wave MB per shard-query | What it is |
|---|---:|---|
| treatment_d32 | 2.937204736 | calibrated leaf reads, D at 32 KiB, worst of four job-4 cohort/cap medians (one VM, unreplicated) |
| historical_jobs12 | 3.597444096 | sum of reported cgroup device reads, jobs 1–2 (A1 conservative input) |
| calibrated_d128 | 3.834343424 | calibrated leaf reads, D at 128 KiB with the 10% reserve probe (job 4) |
| adverse_job3 | 7.219605504 | sum of reported cgroup device reads, job 3, layers unknown |

The process ratio .8371938116641807 applies to the U first-wave arm term only. Constants: Q3 repair .9843580491 MB per
contact, 40 repairs, evidence .0033273695320745866 MB per document, 160 documents, 953 shards, cache .40, 6,000 MB/s
per host, bill = 7,703.79 + 367.08 H + 301.08 G USD per 30 days (integer cents; checked against `e49_replay.bill` at
every q breakpoint; three routers for every q ≤ 100). Upper tick λ = 2q(1 − c) + 1.

## E71 — what can the purchased machines carry

**Analytic (regression, unscored).** W = 953f + 40r + 160z MB per miss; H_min = 1 + ⌈λW / 6000⌉; f_max(H, q) =
((H − 1)·6000/λ − 40r − 160z)/953; a first-wave-only variant; G_min = ⌊λ·E[s]⌋ + 2 (one judge unavailable, strict
stability), with E[s] the mean per-parent judge seconds of the 25B trace and of the 25A guard cohort (the larger G_min
is used). One-assumption-at-a-time changes at 100 q/s on 50+12 (bytes, bandwidth, hosts, cache, the identical
first-wave fraction that perfect balancing would need removed), and the analytic price envelope over all (H, G) below
$30,000. This is a conditional capacity statement about the unchanged all-shards architecture, not about web search.

**Grid.** q ∈ {75, 80, 85, 90, 95, 100}, H ∈ {46, 48, …, 60}, G ∈ {8, …, 13}, treatment_d32 only. Cheap checks: bill
< 3,000,000 cents (75: < 2,850,000), aggregate λW/(H − 1) ≤ 6,000 MB/s, G ≥ G_min, a placement exists. Static checks:
E66 hottest-owner disk at the upper tick ≤ 6 GB/s healthy and after **every** single index-host loss, and E66 static
CPU < 1 in every view (memoized by H, q). Eligible = cheap and static pass. Order within a q: bill, then worst owner
GB/s, then H.

**Screen per pair, in order, stopping at the first failure:** (1) bound screen, memoized by (H, q): archived float E56
(`e28e_burst.state_rows`, all arrivals) **and** E72 on the scored suffix, at the center and upper tick, seeds
49101–49105, C0 healthy and lost 0, 10, 23 and the static worst loss if distinct; pass = no excluding seed in either;
(2) the standalone judge guard `queue25a.guard(160, full, center λ, G, .40)`, memoized by (q, G); (3) the E34 endpoint
screen: `e34_replay.cell` with **explicit** active G and G − 1, historical and matched views, the same five states,
seeds 49101–49105, ticks center − 1, center, center + 1 (300 cells), pass = every cell.

**Order and freeze.** q descending (100, 95, 90, 85, 80), at each q up to the first three eligible pairs, the rest
labelled unscreened; then 75, where the 48+10 anchor is always screened, plus up to three cheaper eligible 75 pairs. No
monotonicity is inferred. Frozen: the highest q with a passing pair and, there, the lowest-bill passing pair. Alternate:
the next passing pair at that q, else the lowest-bill passing pair at the next lower q with one. The screen manifest is
hashed and written once before any confirmation output. **Exception (H04):** the guard at 80 with 10 billed is computed
whenever 52+10 at 80 passes the cheap and static checks, even if cheaper pairs pass.

**Confirmation** (only if the frozen pair is not the already-confirmed 75/48+10): the complete 28E band — active G and
G − 1 as typed fields, both views, C0 healthy, lost 0/10/23 and the worst loss if distinct, 41 ticks (−1 … +1 by .05)
× seeds 49201–49205, 205/205 per state, p99 ≤ 1,000 ms, judge p99 < 250 ms, every utilization < 1, no growth, stored
configuration and trace hashes, requested and actual parent counts, unique seed/tick keys. The alternate runs only if
the first fails. At most two new legacy bands. Screens are exploratory; the confirmation seeds are a frozen simulation
test set, not hardware replication.

## E72 — an all-interval lower bound for late fan-out requests

**Work.** Integer bytes per (host, parent): ⌊c·f + k·r + e_h⌋ in exact rational decimals, c the first-wave copies of
the parent's C0 turn on h, k its keyed Q3 repairs on h (the same `e31_replay.repairs` draws), e_h = (160/953)·z × the
shards whose live evidence copy is on h. Capacity coordinates at B = 6,000,000,000 bytes/s: begin_i = ⌊B·t_i⌋,
finish_j = ⌈B·(t_j + 1)⌉, exact on the binary64 times (outward rounding makes the model slightly easier).

**Bound.** For interval [i, j] and host h with clipping level a (each distinct positive work level of h):
L = max_h max_a ⌈(P_ha(j) − P_ha(i − 1) − (finish_j − begin_i)) / a⌉⁺; D[j] = max(D[j − 1], max_i D[i − 1] + L(i, j)),
summed only over disjoint parent-index intervals, computed by the prefix recurrence S_ha(j) = max_{i ≤ j}
(a·D[i − 1] − P_ha(i − 1) + begin_i), updated from the old P and D[j − 1] before w_jh is added. Ties: carry first,
then smaller host, smaller level, earlier start. Allowed late = N − ⌈99N/100⌉ exactly; exclusion iff D > allowed.

**Populations.** Primary: the **scored suffix** (parents with index ≥ n // 10 of the full stream, after the stream,
ordinals, turns and repair draws are reconstructed on the full stream). Also all arrivals (the historical E56
population), a first-wave-only optimistic variant and an aggregate-cut secondary variant (one virtual resource, demand
summed over live hosts, rate = live hosts × B).

**Verification.** ≥ 1,000 toy fixtures (seed 72031; N 1–28, 1–6 hosts, ties, zero hosts, spans over 30 s, one giant
arrival, exact capacity and one byte over): the Python and Rust recurrences equal a quadratic all-interval oracle; on
≥ 100 fixtures with N ≤ 10, D ≤ the minimum omissions of the per-host preemptive relaxation by subset enumeration. Six
mutants must each be caught by a constructed counterexample: current-state update order, a level set missing the
witness, floor for ceiling, doubled counts across hosts, a restarted repair stream after the trim, rejection at
equality. Witness chains are re-verified by an independent direct routine. **Matched control:** selected-width E56
(0.5 s bins, widths 1–60 bins, capacity B(w/2 + 1)) on the same integer work and population; E72 must dominate it.
The archived float E56 is reproduced separately.

**States.** Primary: 75 q/s, 48+10, treatment_d32, λ = 91, C0 lost 0 (the static worst loss of this row), seeds
49101–49105, scored suffix; also λ = 90, C0 healthy and lost 0, 10, 23. Controls at the upper tick and the worst loss:
50 on 46+8 and 65 on 50+12 (historical_jobs12), 80 and 100 on 50+12 (treatment_d32).

**Claims.** Algorithm verification only with perfect oracle and witness agreement and zero dominance violations.
Empirical tightening only if the primary median E72 − matched E56 ≥ max(10 parents, 10% of the matched median) and
positive on ≥ 4 of 5 seeds. A new exclusion only where matched E56 ≤ allowed < E72 on identical work. No scheduling,
service-guarantee or priority claim.

## E73 — disk work on the critical path (a modeled sensitivity)

One parent stream (queue25a master, `at_rate`, the E34 trace ids and repair draws). Each live index host has a CPU FIFO
(process CPU, the E34 historical or matched conversion) and a fluid disk FIFO at B MB/s; a host's completion for one
parent stage is the later of the two (optimistic overlap; a resource with zero work never waits). Stages: first wave →
40 keyed repairs on the same turn → evidence (disk only) → `e29_fleet.e2e_join` with the same coordinator, one-way and
GPU arrays. Event ties: released repair, then evidence, then arrival, then ordinal. Evidence: fractional per-host shares
as `e28e_burst.parts` (primary); sampled whole documents (160 shards uniform with replacement, splitmix64 keyed by
(73073, seed, ordinal), owner = live evidence copy); an omitted case if a source term already contains evidence waits.
Gates: the E34 gates on the E34 scored suffix and growth intervals, plus max disk work / 1800 < 1. f is constant per
shard-query in the primary; two correlation stress constructions (u = .5 + .5x/mean(x), x the first-wave CPU term
clipped to its cohort 10th–90th percentiles, normalized to mean one on the stream; and u permuted with seed 73031).

**Validation.** With disk = 0, agreement with `e34_replay.cell` (completion order, total and judge p99 within 1e−8 s,
utilizations within 1e−8, identical pass flags) on 48 cells: 50 on 46+8 and 75 on 48+10, center and both endpoints,
both views, healthy and lost 0, both active counts, seed 49101. ≥ 300 synthetic cases (seed 73030) against an
independent slow event simulation; mutants with serialized CPU + disk or a skipped repair barrier must fail. Work
totals N·953f, N·40r, N·160z; no work on lost owners; E72 ≤ the coupled late count on matched fractional runs.

**Tree.** Mandatory screens (center and ±1, C0 healthy and the static worst loss, seeds 49101–49105, active G and
G − 1, both views; 120 cells each): 50 on 46+8 historical_jobs12, 50 on 46+8 calibrated_d128, 65 on 50+12
historical_jobs12, 75 on 48+10 treatment_d32, and the frozen E71 winner if above 75. **Primary panel:** 75 on 48+10
treatment_d32, historical CPU, lost 0, 9 active, λ = 91, seeds 49101–49105, paired CPU-only vs coupled, plus sampled
evidence, correlated, permuted and 4,500 MB/s. If the primary fails at 6,000 MB/s: the smallest of 4,500, 6,000,
7,500, 9,000 MB/s passing it (sensitivity only). **Bands** (205 cells per state, E28E states, seeds 49201–49205): 75
first if its primary panel and mandatory screens pass under fractional evidence; then 50/46+8 historical_jobs12 if its
screens pass (first if 75 failed); then the E71 winner if its screens passed and time remains; at most three. A band
stops at its first failing cell (which rejects that criterion), never early on a pass. Conclusions are classed as
replayed legacy gate, analytical exclusion, new scenario screen, complete new scenario band, or unresolved.

## Forecasts (paths in `runs/phase28h/summary.json`)

| ID | Path | Interval | Definition |
|---|---|---|---|
| H01 | grid.static_highest_q | [80, 85] q/s | highest q with price, placement, CPU and static disk only |
| H02 | grid.screen_highest_q | [75, 80] q/s | highest q passing all new E71 screens incl. the 75 control (0 only if completed with none) |
| H03 | grid.q80_50_12.worst_gbps | [5.7, 6.1] | 80, 50+12, upper tick, max static C0 owner GB/s |
| H04 | grid.q80_52_10.judge_pass | [0, 0] | guard at 80 with 10 billed; untriggered if 52+10 fails cheap/static |
| H05 | bound.ref_errors | [0, 0] | integer differences over the complete toy suite |
| H06 | bound.primary.max_levels | [3, 28] | max distinct positive levels of one host, any primary seed |
| H07 | bound.primary.median_gain_parents | [1, 350] | median of per-seed E72 − matched E56 |
| H08 | bound.primary.excluding_seeds | [0, 1] | primary seeds with E72 > allowed |
| H09 | bound.primary.longest_s | [1, 300] s | longest selected interval in any primary witness, 0 if none |
| H10 | bound.control100.excluding_seeds | [5, 5] | 100 on 50+12 treatment_d32, upper, worst loss, scored suffix |
| H11 | coupled.regression_errors | [0, 0] | zero-disk regression differences above tolerance |
| H12 | coupled.primary.median_p99_s | [.55, 2.50] s | median of five primary coupled total p99 |
| H13 | coupled.primary.median_delta_s | [.03, 1.50] s | median paired coupled − CPU-only total p99 |
| H14 | coupled.primary.max_judge_s | [.12, .40] s | max judge-stage p99 of the five primary coupled cells |
| H15 | coupled.primary.failed_seeds | [0, 3] | primary seeds failing any coupled gate |
| H16 | coupled.orig50.screen_worst_s | [.25, .90] s | max p99 over the 120 mandatory 50 historical coupled screen cells |
| H17 | coupled.orig50.screen_pass | [1, 1] | all of those pass |
| H18 | coupled.primary.positive_corr_delta_s | [−.05, .55] s | median paired correlated − constant f |
| H19 | coupled.primary.random_ev_delta_s | [−.15, .15] s | median paired sampled − fractional evidence |
| H20 | coupled.primary.at4500_failed | [5, 5] | primary seeds failing at 4,500 MB/s |

One row per ID at full precision; blocked, untriggered and evaluated are listed separately; a valid adverse outcome
outside its interval is a miss. Earlier misses stay as scored. Unscored regression checks: W ≈ 2,839.063 MB and
λW ≈ 343.527 GB/s at 100 q/s; H_min 59 / 60 (two banks) / 58 (first wave only); f_max(50, 100) ≈ 2.508 MB; the bills
listed in the JSON; three routers.

## Batches

28H (this commit, `[skip ci]`): protocol, machine registry, input hashes, branch rules, forecasts, the E71 analytic
code and its tests. E72 and E73 code is completed after this commit against the locked specification; each source
file's sha256 is appended to `runs/phase28h/attempts.json` before its first real-trace endpoint is observed. 28I: the
results, code, negative tests, regenerated manifest, manuscript and reports, in one commit.
