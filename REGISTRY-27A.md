# Registry 27A: recover missed pages and measure the cost of serving them (E41-E46)

Registered 26 Dec 2026, before any 27A endpoint is measured. Parent commit 074db75 (the post-26A research memo). The
handoff from Astra is kept outside the repository, as it instructs; this file restates its operative protocol in our
own words with the primary sources it cites. The machine-readable twin is [docs/registry-27a.json](docs/registry-27a.json).
The standard-library reference fixtures quoted from the protocol are in [python/e27a_ref.py](python/e27a_ref.py) (all
pass at registration).

The ledger starts from 396 evaluated, 295 held, 101 missed. Proofs, identities, fixtures, reproductions of published
rows and dollar arithmetic are checks, not forecasts.

## Kickoff and envelope

| Item | Value |
|---|---|
| Start | 2026-12-26 18:37:23 UTC |
| Window | 8 h, to 02:37 UTC; the last 70 min (from 01:27) are for the report, reproducibility and CI |
| HEAD | 074db75 = origin/main, clean tree, no live job |
| Baseline checks | `verify.py --claims-only` 53/53; `test_e40.py` passes; `cargo test e40_sidecar` passes; ledger 396/295/101 |
| Stage 5 index | run 51557419962: 20 `s5idx-*` parts, 34,635,422,499 B, none expired (expire 24 Mar 2027) |
| E13h evidence | run 51557427656: `e13prefix-*` parts present (each ~1.33 GB) |
| Laptop | D: 9.7 GB free, WSL disk 130.65 GB. New laptop space ≤ 3 GB and D: ≥ 6 GB free. One heavy WSL task at a time, ≤ 5 GiB; GPU peak ≤ 3.5 GiB; offline model loading only; at most 1 GPU-hour |
| Runners | free standard public runners only: at most two planned production jobs (A: E42; B: E44 repairs + E45 SMT matrix), ≤ 330 min each, ≤ 10 runner-hours in total; one infrastructure-only retry within that total |
| Money | $0. No rentals, paid APIs, Colab, new corpora or model downloads |

Statuses are kept apart: measured, missing input, timeout, skipped (gate or time), conditional-not-triggered, invalid.
Any material change after a result has been inspected is a dated amendment plus a freshly labelled experiment; no miss
is overwritten.

## Decisions taken as given (27A §1)

- **Reference policies unchanged.** U, Q+3, depth 160 at 50 q/s; Q/160 as the separate high-throughput policy. The
  conditional failover reference is 46 index hosts + 8 billed judges at about $26,998/month; 46+7 at $26,697 is the
  healthy comparison. Neither is a measurement of a 100B-page fleet.
- **No E40 promotion in 27A.** Passing E42 can only qualify an implementation for further testing.
- **SMT convention.** Primary: one-thread-per-physical-core work W1 and a same-machine throughput multiplier h per
  component. The 25B/26A replay convention is kept as a named sensitivity. A cloud VM cannot settle production transfer.
- **Quality claims.** Observed parity needs each of the three original per-set point gaps ≤ .010 against the same full
  ranker H; non-inferiority and equivalence are separate one-sided / two-sided tests (below). Dev MRR@10 stays primary;
  dev nDCG@10 is added as secondary.
- **Failover.** The eighth judge stays. A 128-depth emergency mode is a separate degraded tier at most.
- **Price.** $301.08 marginal per judge GPU including contingency once (($249 + $1.90) × 1.20). The $301.26 printed in
  26A is corrected by a dated erratum.

## E41 · what the proof covers (audit of the archived v1 outputs)

Definitions follow 26A: key = (−integer score × published unit, logical shard, internal doc), smaller first; R = proved
repaired Q+3 lexical top 160; H = whole-domain top 160; C = eight proposals per shard, at most 64 completed globally by
descending lower then upper bound, ties by shard and doc; N = historical need ordering; P = Q+4.

1. **Strict join.** The audit merge uses `zip_longest` with a unique sentinel and checks every row against an independent
   ordered query manifest (the set's query file): all 14 unique shards, exact ordinals, query identity, domain ranges,
   score units. Duplicate keys, conflicting external IDs and corrupt records raise explicit errors (not `assert`).
2. **Fallback coverage.** A shard on scratch fallback (> 16 lists or > 32,768 off-route triples) gives no proposals and
   no unseen ceiling, which is unknown coverage, not an empty complement. Keep R on that shard and set the global
   certified prefix to 0 whenever a fallback shard has a nonempty omitted domain. Count parent queries and shard-queries.
3. **Threshold.** T0 = the 160th accepted shallow key, else an explicit open threshold; shallow hits must be distinct
   valid documents. The proof uses each arm's own leftovers (N for N, C for C). A missing exact completion is an error.
4. **Prefix check.** Every claimed certified prefix is compared with H's ordered keys position by position, including
   the 160th and the last tie. Each H positive outside R that a proposal represents and that is completed must be in
   the merged lexical top 160 (the subtle proof); a violation is a correctness failure.
5. **Sidecar identity.** A new immutable external manifest binds format version, endianness, generation, docs, range
   geometry, list order, cutoff and the digests of postings, range table, mapping and sidecar (the repo's
   `content_digest`). It is verified before serving; a stale or same-length swapped sidecar must fail closed or roll
   back to verified U. Startup verification is priced separately and never used to warm an arm.

Exactness allows zero mismatches. If a historical number changes, publish old, corrected, cause and affected claims,
and stop dependent promotion while a defect is open.

## E42 · reduce first-wave cost without changing C (runner A)

**Arms** (new opt-in flags; defaults unchanged): `--nomination off|legacy|defer|stream` (off = U; legacy = 26A's E with
per-proposal external ID lookups; defer = the same allocation and sort with internal IDs only; stream = deferred IDs plus
the exact fixed-size streaming selection), `--champion-io normal|random|pread-random`, `--champion-detail
off|phases|verify`, `--champion-manifest PATH`. All active arms materialize the same C wire frame (version u8, flags u8,
count u16, unseen bound u32, unseen doc u32, then count × (doc, lo, hi) u32; 108 B at eight records), and the same
encoding sink is inside the timing fence.

**Streaming selection.** Per omitted range, c[t] = weighted fifth impact (0 on short lists), S = Σ c[t]; a doc's upper
bound is L + (S − B) with B the caps of its observed terms; keep the eight best by (−L, −U, doc); every evicted or losing
doc folds (−U, doc) into the best unseen key; fold (−S, range start) when S > 0. Checked arithmetic. `mmap random`
applies `Advice::Random` to the sidecar mapping only; `pread-random` opens the sidecar separately with
`POSIX_FADV_RANDOM` and reads each 1,088-byte list record with `read_exact_at`. No advice on postings or docs, no kernel
tuning.

**Cohorts** (frozen before timing, from the 26A prep): pilot = the first 300 of the 1,000 measured ordinals; primary =
the other 700; confirmation = the 2,000-request E38 load manifest. Warm-up disjoint by ID and normalized text.

1. **Oracle and isolation.** All active arms equal the E40 oracle (full nominee records, order, fallback, unseen key) on
   1,000 Q+3 and 1,000 Q cases, outside the measured cache epoch. Zero differences or no timing.
2. **Attribution pilot (300).** Two rotations per route of U, legacy, defer, stream-normal, stream-random,
   stream-pread-random (forward then reverse).
3. **Selection (one rule).** Among valid stream arms, minimize max over Q and Q+3 of (median paired CPU / 1.04, read
   ratio / 1.03, p99 ratio / 1.10); within 0.01 of the minimum prefer normal, then random, then pread. The choice and its
   input hash are saved before the 700 are run.
4. **Confirmation.** On the 700 at 2,906 MiB, five adjacent U/treatment pairs per route (Q+3 UT, TU, UT, TU, UT; Q the
   reverse); then two reversed pairs each for Q+3 at 2,615 MiB and Q+3 on the 2,000 confirmation requests. Group
   statistic: median of within-pair ratios (mean for two pairs) of process CPU per request, settled physical read bytes
   per request and nearest-rank service p99.
5. **Rule 5 replication** (every group, conjunctive): CPU ≤ 1.05, reads ≤ 1.05, p99 ≤ 1.10, no OOM or swap or
   unresolved proof, cap applied, ≤ 1.0 incremental persistent B/page including metadata, and all 2,000 oracle cases
   exact. **Engineering target** (separate): both five-pair groups with reads ≤ 1.02 and CPU ≤ 1.04, and ≥ 4 of 5 pairs
   meeting the original CPU and read rules.
6. **Served check** (only if time remains): E38 handler, seeds 38111-38113 at .85 of the slower closed-loop capacity;
   median p99 ≤ 1.25×, CPU ≤ 1.10×, throughput ≥ .95×, all seeds valid, rollback exact.

## E43 · find the missing pages (laptop, training 1,600 only)

Validation, dev, DL19/DL20 and v2 stay closed to new variants. First reproduce C on the 1,600 (R, C, H means within
1e−8; 110 targets; 107 H-positive/R-negative queries). Targets are joined to qrels only after routes and records exist;
tracing must leave the scorer's lists byte-identical.

**Waterfall** (first blocking event per missed H-positive page): invalid (stop) → uncovered (fallback) → **W** (no
observed posting on any matching list in that omitted range) → **S** (observed, local proposal rank > 8) → **K** (sent,
passes T0, global C rank > 64) → recovered (judge rank 1 / 2-10 / > 10 shown apart). Branch counts use the 107 original
queries, each assigned the furthest stage any of its H-positive targets reaches; a query already holding a beyond-H
positive in C is reported and excluded.

**Branch** = the largest exclusive bucket among W, S, K (ties W, S, K); fewer than 8 queries → stop. Lexical screen
before any judging: ≥ 5 net additional positive-bearing queries over C, no decrease in total H intersection, ≤ 5%
fallback, no new uncovered positive query, zero proof violations.
- **W:** coordinated fifth posting (index-time pairing of fringe ranks 5-12 across long lists, protocol §5.3, fixture
  `fifth_slots`) against the plain width-five control; 21 B per range (0.88249 B/page at production size).
- **S:** local send 8 → 16, completions 64, width 4.
- **K:** ceiling with all surviving proposals first; then 96 vs 64 completions.

**Scoring gate** (only if the lexical screen passes): the reused logits are validated on the 100 fixed training R
lists (16,000 pairs, ≥ 300 cache hits, max |Δlogit| ≤ 1e−4, identical ordered top tens). Advance to a future
registration only if the candidate beats C by ≥ .003 MRR@10 on the 1,600 with paired lower 5th percentile > 0 (seed
270043); for W also ≥ .001 over plain width five with lower 5th percentile > 0 and ≥ 2 net positive-bearing queries
over width five.

**T7** (diagnostic): per query, an H-membership oracle that picks each shard's ranges holding the most H docs under the
original budgets (ties by router position, then range); its positive-count analogue labelled as seeing judgments; the
number of omitted ranges whose verified upper key could beat the exact global 160th. Screens are descriptive only.

## E44 · the cost of returning to a shard (runner B)

Same shard, isolated 2,906 MiB group, four workers, the 2,000 load requests; Q+3 and Q separately. Control: first wave
with the same bookkeeping; treatment: the same plus follow-ups released after 16 intervening shard requests (0 and 64 as
Q+3 sensitivities if time remains).
- **True local check:** repair only ranges needing it under the exact local accepted threshold; differential against
  exhaustive scoring of the routed domain.
- **Controlled probes:** ordinal i uses the j-th accepted local shallow key, j = [1, 4, 16, open][i mod 4], as a
  hypothetical global cutoff; exact certificate plan and filtered response. Three AB/BA/AB pairs per route; one
  full-domain zero-floor proxy pair per route.
- **Estimator:** (settled read bytes of B − A) / count of nonempty B follow-ups (decimal MB), per pair and median; weak
  if < 100 nonempty probes or two of three signs disagree.
- **Sparse check:** 84 of the 2,000 ordinals from `Random(27044).sample`, three reversed Q+3 pairs (descriptive).
- **Completion** (if E41 passes and time remains): stream-normal C, exact local first proposal and first eight,
  release lag 16, three AB/BA/AB pairs on the Q+3 2,000 cohort.
- **Evidence:** measured only if the E13h generation matches and runner disk allows it; otherwise unresolved (never 0).

**Placement screen:** `e34_plan.e24_pairs`, all 46 single losses, per-host loads, the protocol's `disk_row` fixture;
0/40/80 repairs, 3/4.5/6/7.5 GB/s, 0/10% background reserve, adversarial concentration labelled as such.

## E45 · CPU accounting, queues and price

**T2 matrix (runner B):** topology, quota and sibling IDs recorded (no h estimate without verified siblings); 1,000
measured ordinals, U-Q+3; one worker / two siblings / two cores / four workers on two pairs; three rotated repeats; hot
compute-only (0 timed physical reads, ≥ 90% utilization) and capped 2,906 MiB service. h1 = X_sib / X_one, h2 =
X_four / X_spread; a common h is used only if hot throughput-vs-CPU identity holds within 5% and h1 vs h2 within 10%.
One-thread-per-core W1 is collected for U-Q+3, U-Q, policy/scoring and a representative repair.

**Replay:** reproduce the original 26A center rows from the frozen traces first (same seeds, decisions, p99 within
0.1 ms); a failed reproduction blocks revised fleet claims. New screens at seeds 45101-45105 (Q+3 50 q/s: 46+7 healthy,
46+7 losses 0/23/10, 46+8 healthy and the same losses; Q at 75 on 46+9 and 100 on 60+12); fixed-worker guard 59-61 by
.05 at seeds 45201-45205 for 46+8 loss 0 first. Gates: finite outputs, no drops, utilizations < 1, no queue growth,
judge p99 < 250 ms, through-judge p99 ≤ 1,000 ms, billed − 1 judges in guarded scenarios. Sensitivities only after the
core checks.

**Price:** $301.08 per judge GPU and $367.08 per AX102 marginal (contingency once); 46+8 = $26,998.11 from the $26,697.03
row; a regression checks both to the cent.

## E46 · depth 128 as a degraded tier (cached, laptop)

R and C at 160 / 144 / 128 in lexical input order (slice before sorting by logit), against each arm's own 160 on the same
queries; full 160 reproduced within 1e−8. A scheduling pilot runs only if R's all-query loss at 128 is ≤ .003 dev and
≤ .005 on each DL set and a paired 128/160 service trace exists; otherwise timing stays untested. Even a pass is a
separate incident mode; the eighth judge stays.

## Relevance claims and inference

Dev MRR@10 (6,980, grade ≥ 1) and DL19/DL20 nDCG@10 (trec linear gains, whole-query ideal) stay primary; dev nDCG@10 is
secondary. For a candidate X against H on each set: observed parity |mean(H − X)| ≤ .010; non-inferiority one-sided 95%
upper loss ≤ .010; equivalence additionally the 5th percentile ≥ −.010. Paired whole-query bootstrap, 20,000 draws,
xorshift32 as in `paired_delta`, seed 270037 per set (270043 for training gates). The historical 26A statistics keep
their original PRNG and seed. Post hoc analyses of published scores are excluded from the ledger.

**Disclosed 26A sequencing deviation.** 26A's registration put the production test before the held-out screen; the
held-out judging had finished before the production result existed. The estimates stand; the comparison with P after the
failed N vs C test is descriptive.

## Forecasts (Astra's 27A §10, inclusive, full precision)

| ID | Endpoint | Forecast |
|---|---|---:|
| 27A-F01 | Dev parents with an E40 fallback on ≥ 1 of 14 shards, archived trace | 1-4 |
| 27A-F02 | Old fully certified dev N lists that lose full certification under E41 (all 6,980) | 0-3 |
| 27A-F03 | E42 pilot, Q+3, mean paired legacy − defer settled read MB/request, two rotations | −.04 to +.24 |
| 27A-F04 | E42 pilot, Q, median paired stream-normal / defer paid CPU ratio | .92-1.02 |
| 27A-F05 | E42 pilot, Q+3, median paired stream-random / stream-normal physical read ratio | .94-1.04 |
| 27A-F06 | Chosen stream / U, Q+3, 2,906 MiB, 700, median of five CPU ratios | 1.000-1.040 |
| 27A-F07 | Same group, median of five physical read ratios | .985-1.045 |
| 27A-F08 | Same group, median of five service p99 ratios | .85-1.17 |
| 27A-F09 | Chosen stream / U, Q, 2,906 MiB, 700, median of five CPU ratios | 1.000-1.050 |
| 27A-F10 | Same Q group, median of five physical read ratios | .98-1.05 |
| 27A-F11 | Chosen stream / U, Q+3, 2,000 confirmation, mean of two read ratios | .98-1.06 |
| 27A-F12 | E43 exclusive W count among the original 107 after the beyond-H exclusion | 25-66 |
| 27A-F13 | Same, exclusive S count | 5-40 |
| 27A-F14 | E43 selected primary branch − C, net positive-bearing queries on the 1,600 | −3 to +10 |
| 27A-F15 | Same, MRR@10 after the lexical gate and cache validation | −.002 to +.004 |
| 27A-F16 | Only if W is scored: coordinated fifth − ordinary fifth, training MRR@10 | −.0015 to +.0020 |
| 27A-F17 | E44 Q+3 keyed mixed-threshold probe, median incremental read MB per nonempty contact, three dense pairs | −.10 to 3.80 |
| 27A-F18 | E44 Q, same estimator | −.10 to 3.30 |
| 27A-F19 | Runner B matched hot U-Q+3 h2, median four / spread throughput ratio | 1.05-1.40 |
| 27A-F20 | Runner B delayed Q+3 eight-nominee completion, median incremental physical MB per nonempty batch, three pairs | −.05 to .90 |
| 27A-F21 | T7 training, Σ(overlap_oracle − overlap_R) / Σ(len(H) − overlap_R), before champions | .35-.90 |
| 27A-F22 | Fixed-worker E45 46+8 loss-0 center, matched B reference g1 = 1, Q+3, 40 old proxy repairs, passing seeds of five | 0-4 |
| 27A-F23 | Same row, through-judge p99 on seed 45101 (ms), if stable | 320-1,200 |
| 27A-F24 | Cached C lexical-prefix 128 − C160 dev MRR@10, only if the full archive is available | −.008 to −.001 |

A forecast is evaluated only when its comparison is complete and valid; stopped, not-triggered, absent-hardware and
invalid cells are excluded from both held and evaluated counts.

## Deferred and not authorized

T8 (variable depth), T9 (io_uring), T10 (graph), new encoders, v2 rebuilds, 25D work, a 27B launch, hardware purchase,
judge replacement and any production promotion.

## File map

New files as planned by the protocol: `crates/se/src/e42.rs`, `e43.rs`, `e44.rs`; `python/e41_audit.py`,
`e42_account.py`, `e43_waterfall.py`, `e44_reads.py`, `e45_replay.py`, `e46_depth.py`; `scripts/e42-runner.sh`,
`e44-runner.sh`, `reproduce_27a.py`; `.github/workflows/e42-prod.yml`, `e44-read.yml`; `runs/phase27a/`; plus
`python/e27a_ref.py` (the quoted fixtures). Any adaptation is recorded in the report.

## Results (appended 27 Dec 2026, after measurement; everything above is unchanged)

Full report: [DECISION-REPORT-27A.md](DECISION-REPORT-27A.md); numbers: [runs/phase27a/summary.json](runs/phase27a/summary.json).

| ID | Forecast | Measured | Status |
|---|---|---:|---|
| F01 | 1-4 | 1 | held |
| F02 | 0-3 | 1 | held |
| F03 | −.04 to +.24 | +0.121 | held |
| F04 | .92-1.02 | 0.983 | held |
| F05 | .94-1.04 | 1.047 | missed (above) |
| F06 | 1.000-1.040 | 0.998 | missed (below) |
| F07 | .985-1.045 | 1.004 | held |
| F08 | .85-1.17 | 0.932 | held |
| F09 | 1.000-1.050 | 0.997 | missed (below) |
| F10 | .98-1.05 | 1.009 | held |
| F11 | .98-1.06 | 1.000 | held |
| F12 | 25-66 | 25 | held |
| F13 | 5-40 | 44 | missed (above) |
| F14 | −3 to +10 | +1 | held |
| F15, F16 | | | not triggered (the lexical screen failed; no judging) |
| F17 | −.10 to 3.80 | 0.984 | held |
| F18 | −.10 to 3.30 | 0.703 | held |
| F19 | 1.05-1.40 | 1.292 | held |
| F20 | −.05 to .90 | 0.846 | held |
| F21 | .35-.90 | 0.938 | missed (above) |
| F22 | 0-4 | 5 | missed (above) |
| F23 | 320-1,200 | 384.6 | held |
| F24 | −.008 to −.001 | −.0040 | held |

16 held, 6 missed; F15 and F16 not triggered.
- **Runners:** A 51992569628 (Intel 8573C, 114 min) and B 51993926812 (EPYC 9V45, 81 min); 3.25 runner-hours, no
  retries.
- **Analysis correction:** the first E41 audit pass mishandled the open-threshold convention; this was fixed before any
  conclusion.
- **Money:** $0 spent.
