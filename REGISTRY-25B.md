# Registry 25B: what a search costs under load (E31-E33)

Registered 25 Dec 2026, 16:40 UTC, before any 25B measurement on project data. The parent commit is f0c7ea7. The
directive is [docs/astra-directive-2026-12-25b.md](docs/astra-directive-2026-12-25b.md). It holds the 25B overnight
cover and the frozen 25B original. The original after its marker restores to 72,746 bytes with SHA-256
`f2d30e6dccd82072d6ea3b0dec18523bc9923bf1984a4a5ceee17cb69ff567e1`; `python -B python/verify_sources.py` checks this. The
committed copy names the addressee "[the implementer]", the repository's rule.

The machine-readable twin is [docs/registry-25b.json](docs/registry-25b.json), with forecasts, definitions, planned cells,
bootstrap and replay settings. The design and code are in [E31.md](E31.md). The ledger starts from the verified 25A totals:
349 evaluated, 257 held, 92 missed. Arithmetic, reproductions and unit tests are checks, not forecasts.

## Kickoff

| Item | Value |
|---|---|
| Kickoff | 2026-12-25 16:12:31 UTC (21:42 IST) |
| Window | 8 h, until 00:12 UTC; the last 35 min are reserved for checks and the handoff |
| HEAD | f0c7ea7 = origin/main, clean tree, no live job (last run: ci 51668411985, success) |
| Stage 5 index | run 51557419962: 20 `s5idx-*` parts present, 1.717-1.741 GB each, not expired (expire 2027-03-24) |

## E31 forecasts (directive §7, unchanged)

All intervals are inclusive and use unrounded measurements. Primary means Q+3, C2, m 4, K 160, 2,906 MiB, 4 workers, the
first 1,000 dev/small queries, the first valid production runner. Replication means the confirm-mode runner.

| ID | Quantity | Forecast | Operational definition |
|---|---|---:|---|
| B01 | R shard CPU per request | 8.5-18.0 ms | Mean over qids of each qid's mean over rounds R-1..3. Each request's thread CPU is scaled by its pass's process/summed-thread ratio. |
| B02 | R 4-worker / 1-worker CPU per request | 0.92-1.40 | mean(R-1..3) / R-w1, process CPU per request |
| B03 | R throughput 4 vs 1 worker | 1.65-3.85× | median(R-1..3 req/s) / R-w1 req/s |
| B04 | R share with a no-floor retry | 0-3.0% | Share of the 1,000 qids whose first pass fails `proven_local` |
| B05 | S/R shard CPU | 0.76-0.99 | Ratio of paired means over qids |
| B06 | U/R shard CPU | 0.60-0.93 | Same |
| B07 | U/S shard CPU | 0.73-1.00 | Same |
| B08 | U/R physical read bytes per request | 0.70-1.08 | Pass means of the `/proc/self/io` read_bytes delta. cgroup io.stat is the cross-check. |
| B09 | U/R service p99, 4 workers | 0.65-1.12 | Per round, p99(U)/p99(R) of finish − start; the median of the 3 rounds |
| B10 | U/R shard CPU, independent runner | 0.60-0.96 | As B06 on the confirm runner |
| B11 | R joined work, g=1 | 9.0-18.5 core-s/miss | Mean over qids of (953 × (R shard + policy + stem-df analysis CPU) + 40 × REP-Q3 CPU)/1000 |
| B12 | U joined work, g=1 | 7.0-14.5 core-s/miss | Same with U |
| B13 | U/R joined work | 0.66-0.96 | B12/B11 |
| B14 | U 2,615 / 2,906 MiB read bytes per request | 0.97-1.35 | U-2615 / mean(U-1..3) |
| B15 | Smallest center-only host count passing, R, g=1 | 46-56 | Healthy, ideal pool, SMT 1.31, 60/s, seeds 7-11. A miss if no count in 46..56 passes. |
| B16 | Same for U, A-anchored paired | 46-56 | U joined work × 16.05643 / mean R joined work |
| B17 | E32 share switched to Q | 0.01-0.35 | Mean of the five confirmation-seed fractions; only if E32 triggers |
| B18 | E32 p99 / better matched control | 0.58-1.03 | Ratio of mean p99s; only if E32 triggers |
| B19 | E33 default Python p50 process CPU / p50 elapsed | 0.90-6.0 | Gate D web calibration requests if they exist, else unavailable |
| B20 | E33 single-thread Python p50 elapsed | 6-45 ms | Same requests |
| B21 | E33 native p50 elapsed | 0.35-5.0 ms | Only if triggered (Python single-thread p50 > 5 ms) |

## Execution notes resolved before observation (cover §2)

1. **Exactness before speed, per arm.** The untimed `se e31-check` runs on the runner before any cell. It covers Q+3 on
   the 1,000, Q on the 1,000 and Q+3 on the confirmation 2,000. It compares V/R/S/U domains, first passes, accepted
   replies, certificates, retry decisions and router checksums. It also compares stored with direct bounds, and checks the
   single-shard plan + repair against the tie-complete exact head. A mismatch vetoes only the affected arm; R measured
   valid stays usable. The 2,615 MiB S cell, the confirmation cohort and the full 2,906 MiB triples are in the first
   submission. Planned cells are in docs/registry-25b.json. The runner writes `emitted-cells.txt` and `failed-cells.txt`.
2. **One W for one bill.** CPU, service wall and throughput are separate columns. W = 953 × first-wave shard CPU + 40 ×
   repair CPU, multiplied by peak misses/s once. Measured policy and analysis CPU is charged once per shard. The 0.512
   ms allowance is not added on top; it is a separate sensitivity only. No .911, .322, replica or SMT factor is
   applied to runner CPU. The 25A standalone judge guard and the downstream judge test on the simulated index
   completions both stay.
3. **Model and denominator attached.** CPU forecasts use the 1,000. The pipeline replay uses the 980-way join to the 25A
   captured cohort, keyed by qid, checked one-to-one, with the sorted-ID digest logged. Rows are published by ordinal
   only. Qids are public dataset identifiers and appear only in the join lists.
4. **Critical path.** Arrivals, host/turn counts, repair draws and service vectors are built once per seed at the
   largest rate. Prefixes are kept when the rate changes. The 25B rotation is restricted to half² ≤ 953, so the count
   search stops at 60. An analytically impossible mean is published as arithmetic, not as a tested p99.
5. **Replay order.** Repairs enter host queues only after the parent's first wave returns. Ready repairs go before a new
   arrival at the same instant, and simultaneous repair completions are ordered by parent ordinal. The last response
   stays in the denominator. Stage percentiles are never added.
6. **Traces.** Fixed-Q R and U (R-Q, U-Q), the Q full-domain repair proxy (REP-Q), Q+1 and Q+2 R/U, the Q+3 B0 and repair
   proxies are all in the primary submission. The 100 q/s estimate uses Q/160 traces only.

## E31 protocol

- **Arms.** V (literal live path, no router inputs, no retry, proof failures counted); R (router inputs, then the current
  `e17_domain` and shallow pass separately, E23 hybrid retry); S (one direct `range_bounds` shared by domain and pass);
  U (the router's verified stored bounds reused for both). B0 / REPAIR are proxies over a precomputed domain. NOOP is
  the clocks-only instrumentation bound. "R-coarse" is R with per-request clocks only.
- **Generation binding.** `se e31-manifest` checks every stored range maximum against its own list (weight 1). It
  records the table digest, meta digest, file sizes and dimensions. A bench process re-hashes the table and meta and
  compares sizes and dimensions, outside timing. A mismatch disables reuse: U uses the direct bounds, counts a bypass,
  and its cell is rejected. The test suite swaps in a foreign table with identical dimensions and checks the
  rejection.
- **Process.** One process per cell. A fresh systemd scope with MemoryMax = the cap and MemorySwapMax = 0 is started
  after `drop_caches`. Inside it: the index is opened, the warm set is run with the same arm and worker count, then the
  measured pass. Workers pull an atomic ticket in ordinal order; rows are kept in per-worker vectors and gathered after
  timing. There is no stdout or JSON in the timed core.
- **Clocks.** `CLOCK_THREAD_CPUTIME_ID` per request and phase. `CLOCK_PROCESS_CPUTIME_ID`, getrusage, `/proc/self/io` and
  cgroup cpu/io/memory/pressure files are read around the measured interval. Per-request wall is from `Instant`.
- **Validity.** Exact counts and ordinals. No OOM or swap (memory.events). The cap is read back from memory.max. If the
  per-request thread sum differs from process CPU by more than 5%, or cgroup usage from process CPU by more than 10%,
  the cell is reconciled or gated out of absolute pricing. With throttling above 5% of the interval, throughput and
  latency are marked hardware-confounded.
- **Policy CPU.** `python/e31_policy.py` sets one thread before imports and times, per query: the router model,
  `features_of`, the 7 `xrow`s, both boosters and `e21.choose`. It checks every route and budget against the files the
  Rust arms read. Stem df analysis is `se e10-analyze` on the 1,000 minus an empty run (composed). These are
  labelled "composed".
- **Bridge L.** The E26 `e17-shard` fixed4-B0 and E21-Q3 shallow cells at 2,946 MiB, with setup twins, the original warm
  set, and once each. If the same-run Q+3/fixed4 ratio departs from 9.03/9.555 by more than 20%, build, runner and data
  are investigated. A slower machine is not rejected.
- **Open loop.** 0.60 and 0.85 × min(median R, median U req/s from rounds 1-3). H2 c² = 4 arrivals
  (`queue25a.common_parents`, seeds 31041 and 31042); the first 2,000 on the confirmation cohort, the same schedule for
  R and U. The cell is invalid for transfer if wake-up lag p99 exceeds 5 ms or any completion is missing.
- **Statistics.** A paired qid bootstrap: 10,000 draws, seed 31050, each qid's full vector of arms and rounds kept
  together, 2.5-97.5% intervals. Results are per machine and the worst valid machine is reported. Machines are never
  pooled.
- **Promotion.** As directive §7. S: S/R ≤ .95 with the upper endpoint < 1 on primary and replication. U: U/R ≤ .90 and
  U/S ≤ .97 with both upper endpoints < 1 on each runner. For either: read bytes ≤ 1.05 × R, p99 ≤ 1.10 × R,
  throughput loss ≤ 3% on both runners, and the 2,615 MiB check on the primary. U is preferred, then S, then R.
- **Replication.** The confirm-mode runner is dispatched once the primary's exactness, caps, capture and the three
  primary rounds pass validity, whatever the direction of the effect. Rounds are U S R / R U S / S R U, then the
  confirmation cohort and the two repair proxies.

## E31d replay protocol

`python/e31_replay.py` reproduces E29 first, with the old functions, seeds and inputs. W is within 1e-5 core-s; one healthy
p99 and one lost-host first-stage cell are within 0.1 ms. Then come equal work at the R mean, same-mean per-qid demand,
and actual per-qid demand for R, S and U. The two-wave model (`wave_replay` and `repairs` from the directive) is the
oracle. A faster loop must match it on 2,048 parents to 1e-8 s.

Arrivals are 60 peak misses/s, H2 c² = 4, 1,800 s, with a 10% warm-up and nearest-rank p99. Screening uses seeds 7-11.
Confirmation uses 31001-31005; 25001-25005 serve reproduction only. Even host counts 46..60 are tested. Each miss gets 40
repairs drawn by seed and costed by the same qid's REP-Q3 CPU. Sensitivities are 0, 10, 2× cost, the busiest host first,
one host at 1.25×, 5 and 20 ms outside delay, and 16 discrete lanes.

The pipeline is `e2e_join` with coordinator and GPU service from the 980-way join: 7 billed and 6 active GPUs, full
transfer, coordinator workers from `coord_workers(50, .40)`. A cell passes only if:

- all parents complete;
- the hottest host, coordinator and GPU utilization are each below 1;
- the E29 growth check is false;
- the judge-stage p99 is below 250 ms and the standalone 25A guard holds;
- the through-judge p99 is at most 1,000 ms on every seed. The 500 ms figure is reported too.

Scenarios: C is g=1 on the runner; A and B rescale R's mean to 16.05643 and 10.21332, with the same multiplier on S and U.
The g grid runs .6-1.8 by .1, refined to .02 at the first failure, at 46 and 54 hosts. The band test is 59.00-61.00 by .05,
on all five confirmation seeds, for the cheapest screened count and its lower neighbour.

Lost host plus one judge down, and combined stress (30% cache, 1.15 SMT, 90% RAM, no judge transfer), are reported
separately. The lost hosts are named before the replay from placement counts, lowest ID breaking ties: the hottest host
in each bank and one light host.

## E32 and E33

- **E32** triggers only if Q+3 at 46 fails the 1 s gate in C or in the A-anchored scenario, and both Q and Q+3 traces
  are valid. Otherwise it is gated off. The rules, controls and decision are as in directive §5, unchanged. Feedback
  delay is 10 ms, with 0 and 50 ms sensitivities.
- **E33** runs locally while E31 is remote: at most 90 min and 0 GPU-hours, on cached inputs only, or it is skipped. The
  Ranker is reconstructed from the original 1,600 with the Gate C hash prefix `b5476b10aa05a66d`. It is measured with
  default threads, then fresh single-thread processes, five interleaved rounds, one request at a time. The native
  helper runs only if the single-thread median exceeds 5 ms. The engineering gate is p50 ≤ 5 ms, p95 ≤ 10 ms, mean
  extra CPU ≤ 7 ms, no changed selection and no missing rows. No billed selector this round.

## 25A erratum (dated 25 Dec 2026)

`python/live160.py` (the 25A live 160 path) applies the keyed repair test, but it has no `proven_local` check and no
no-floor retry. Its 4,800/4,800 exact heads stand as measured on the 14 v1 shards with Q+1. The ≤40-repaired-shards
guarantee of E23 requires the hybrid proof. The path priced in 25B (`se e31-bench` R/S/U) implements it: proof, a full
no-floor rerun on failure, a recheck, and both passes charged. The live Q+1 14-shard results are not modeled Q+3 at 100B.

## Results (25 Dec 2026, 18:25 UTC; details in DECISION-REPORT-25B.md)

- **Runs.** Primary 51815464361 and replication 51820794884: both succeeded, both on AMD EPYC 9V45 VMs. The emitted
  cells equal the planned cells, and no cell failed.
- **Exactness.** Zero mismatches of every registered kind, on both runners and all three cohorts.
- **Promotion.** U is promoted; S also qualifies. R stays as the rollback switch.
- **Forecasts.** B01-B18, B20 and B21 held; **B19 missed** (9.15 against 0.90-6.0). The ledger goes to 370 evaluated,
  277 held, 93 missed.
- **E32.** Triggered (U fails 46 under the A anchor). Not retained: it fails the judge-stage gate on every seed,
  narrows 28% of requests and exceeds the quality limits.
- **E33.** The engineering gate passes: native p50 2.77 ms, with identical selections on 1,050 requests.
- **Deviations.** An accidental partial MS MARCO download on the laptop, stopped and deleted, never used. Two E33 rounds
  overlapped a build; they are kept, labelled and rerun. The 16-lane sensitivity, the three-coordinator E32 variant and
  the per-query E32 quality replay were not run.
