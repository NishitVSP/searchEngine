# Registry 26A: recovering what routing missed without a second neural pass (E38-E40)

Registered 26 Dec 2026, 14:10 UTC, before any 26A measurement. The parent commit is 5be6f1d (the research memo). The
handoff from Astra is kept outside the repository, as it instructs. The machine-readable twin is
[docs/registry-26a.json](docs/registry-26a.json).

**Relation to 25D.** No 25D directive was received or run in this checkout, so 26A is standalone and 25D stays
unopened.

The ledger starts from 378 evaluated, 281 held, 97 missed. Proofs, identities, synthetic fixtures, reproductions of
known rows and dollar cross-checks are checks, not forecasts.

## Kickoff

| Item | Value |
|---|---|
| Start | 2026-12-26 13:59:40 UTC (19:29 IST) |
| Window | 8 h, to 21:59 UTC; the last 70 min are reserved for the report |
| HEAD | 5be6f1d = origin/main, clean tree, no live job |
| Stage 5 index | run 51557419962: 20 `s5idx-*` parts, not expired |
| v1 inputs | 14 v1 shards at ~/se-runs/e23b-v1/p0-13; t2ktrain 1,600 and t2kval 400; train2k qrels; judge cache of 748,362 pairs (MiniLM-L6 fbf9045, fp32) |
| Disks | D: physical free 10.2 GB with the WSL virtual disk at 130.2 GB. New laptop writes are capped at 5 GB: below the 8 GB target because physical space is short. |

## Forecasts (Astra's 26A §5, unchanged; inclusive)

| ID | Endpoint | Forecast |
|---|---|---:|
| A01 | E38 U-Q+3 serialized service / direct p99 ratio at .85 offered load | 1.00-1.25 |
| A02 | E38 U-Q+3 serialized service / direct mean CPU per completed request at .85 | 1.00-1.14 |
| A03 | E38 two sibling workers vs one, same physical core, saturated hot compute throughput ratio | 1.02-1.40 |
| A04 | E38 physical MB/request of the four-worker U-Q+3 first wave, fresh paired control | 3.15-4.80 |
| A05 | E38 healthy C0 46+7 Q+3, g=1, worst through-judge p99 on five new center seeds (original CPU-only kernel and judge) | 320-900 ms |
| A06 | E38 C0 46+8 Q+3, g=1, hottest first-bank host lost: successful center seeds | 4-5 of 5 |
| A07 | E39 14-way micro reach among eligible H-only train positives from the top 8 judged seeds of the first 80 of R | .25-.70 |
| A08 | E39 mean O(H∪R) − O(R) over all training queries (binary positive-pool coverage) | .010-.090 |
| A09 | E39 reduced local-neighbour pilot on 400 training queries, MRR change vs split R | −.020 to +.008 |
| A10 | E40 training queries with no R positive but ≥ 1 positive among the eight-per-shard proposals | 2-45 of 1,600 |
| A11 | E40 N − R training net positive-bearing pools after exact completion and merge | −4 to +18 |
| A12 | E40 mean newly admitted off-domain lexical hits in the final 160, training | 1-22 |
| A13 | E40 N − R training MRR@10 | −.003 to +.009 |
| A14 | E40 105M-shard first-wave CPU with sidecar and nomination / plain U-Q+3 (no offline build, no second wave) | 1.005-1.15 |
| A15 | E40 N − R full dev MRR@10 | −.002 to +.008 |
| A16 | E40 N − R DL19 nDCG@10 | −.010 to +.016 |
| A17 | E40 N − R DL20 nDCG@10 | −.011 to +.019 |
| A18 | E40 N − C full dev MRR@10 | −.002 to +.003 |

## Endpoint conventions

- **A01-A04, A14.** First valid primary runner, 2,906 MiB, three paired repetitions; medians of within-pair ratios
  (pass means for A04). The service boundary for A01-A02 runs from request read (line framing at the server) through
  parse, queue, first-wave U and response written. Client time is charged separately. The direct control is
  `se e31-bench` U over the same requests, with arrivals fixed before each pair. A03 needs verified sibling placement
  and saturation, otherwise it is unavailable. A14 times loading and generating the proposals from a prebuilt sidecar.
- **A05-A06.** The frozen 25B traces (U Q+3 and REP-Q3, the 980-way join) on 25C's C0 schedule, 60 misses/s, one judge
  down, SMT 1.31, full transfer, screening seeds 38201-38205. Gates are the original judge and CPU-queue gates only.
  The first bank's hottest owner is chosen by maximum assignment count, ties to the smallest ordinal. A disk-inclusive
  column is shown separately.
- **A07-A08.** The full training 1,600 (t2ktrain), binary positive labels. A07 is untested if its denominator is
  zero. A08 includes zero changes.
- **A09.** Never uses validation. It runs only if its gates and time allow.
- **A10-A13.** Density-scaled short cutoff ceil(4096 · n / 104,938,071) and the true accepted pre-repair T0 from the
  frozen route. If the discovery gate fails, A10 is recorded and A11-A13 stay untested.
- **A15-A18.** The exact locked selection and every assessed query of full dev, DL19 and DL20.

## Controls, seeds and rules (from the handoff, fixed now)

- **Layout.** R = Q+3/160 exact on its routed domain; H = whole domain/160 on the same 14-shard v1 layout; K is
  global depth. R and H are reproduced before any new comparison.
- **E40 arms.**
  - N: need ordering, 64 exact checks per parent request, 8 proposals per shard, 4 champions + 5th impact per term and
    range.
  - C: lower-bound ordering, otherwise identical.
  - P: Q+4/160.
  - An unguided backfill matched on the number of completed documents, training only.
  - The Q+3/320 judge row is descriptive only.
- **E40 stop rules, in order** (any failure stops the branch):
  1. ≥ 8 R-negative queries rescuable and ≥ 20 missing targets observed; ≤ 5% scratch fallback; no proof or exactness
     failure.
  2. N − R ≥ +5 net positive-bearing pools on the 1,600, with no lexical-overlap violation.
  3. Judge cache reuse validated: ≥ 300 pairs and 100 full lists, max logit error ≤ 1e-4, identical top ten.
  4. Training MRR N − R ≥ .003; on the locked 400, N − R ≥ −.002 and N − C ≥ −.002.
  5. Production gates: ≤ 1.05× mean paid CPU, ≤ 1.05× physical read bytes, ≤ 1.10× paired p99, no memory failure, ≤ 1.0
     extra persistent B/page.
  6. Held-out screen: dev N − R ≥ +.005 with one-sided paired 95% lower bound > 0; DL19 and DL20 each ≥ −.003 and their
     mean ≥ +.005; N − C dev ≥ +.001 with lower bound > 0 for the ordering claim; N against P as in the handoff.
     Inference uses 20,000 paired whole-query bootstrap draws, seed 40051, fixed hierarchical order (N vs R, N vs C,
     then P).
- **E39 gates.** The pilot needs ≥ 20 training queries with a positive in M and ≥ 8 with a positive accessible from the
  best eight seeds. A local-only graph is not proposed for the fleet if the 953-way median accessible fraction from 80
  seeds is below .25. Salts are 39001-39064. The pilot runs only after E40's cheap screen, with ≥ 75 unreserved
  minutes.
- **E38 pass.** No correctness mismatch, no unresolved normal request, no unintended fallback, the same timing
  boundaries, and p99 service/direct at .85 ≤ 1.25 with ≥ .95 throughput and ≤ 1.10 CPU per request: the median of
  three paired ratios, all three valid. Open-loop seeds are 38111-38113. Replay seeds are screening 38201-38205 and
  confirmation 38301-38305.
- **Guarded rows** need complete, duplicate-free 41 rate ticks × 5 seeds.
- **Untested by design tonight.** Full graph builds; new embeddings; an eight-shard repartition; X6, X7, X8, X10; v2
  rebuilds; a 10k distillation set; external calls; any 50B-online product claim beyond the known-item design.

## Corrections accepted from the review (dated 26 Dec 2026; the memo itself is unchanged)

- **29.44 B/page is an allocation, not a measured minimum.** Storage placement also forces 46 hosts. CPU savings did
  matter at 50 q/s (50 → 46 under U).
- **A within-shard graph** of 8 × u32 (32 B/page) exceeds the 15.71 B/page spare of the fullest 46-host owner, so it
  needs ≥ 48 hosts.
- **Graph reach across 953 shards is conditional:** about 8.06% under uniform placement from 80 seeds.
- **The selector's economics are stale.** E33 excluded flattening, and the current 160 path has no selector.
- **Disk.** The mmap figure is unverified for this workload, and evidence reads are omitted from the 25B disk check.

## Results (appended 26 Dec 2026, after measurement; everything above is unchanged)

Full report: [DECISION-REPORT-26A.md](DECISION-REPORT-26A.md). Numbers: [runs/phase26a/summary.json](runs/phase26a/summary.json).

| ID | Interval | Measured | Status |
|---|---|---:|---|
| A01 | 1.00-1.25 | 0.951 | missed (below) |
| A02 | 1.00-1.14 | 1.038 | held |
| A03 | 1.02-1.40 | 1.265 | held (attempt-2 runner, Intel 8573C) |
| A04 | 3.15-4.80 | 3.83 MB | held |
| A05 | 320-900 ms | 493 ms | held |
| A06 | 4-5 of 5 | 5 of 5 | held |
| A07 | .25-.70 | .336 | held |
| A08 | .010-.090 | .067 | held |
| A09 | −.020 to +.008 | −.0028 | held |
| A10 | 2-45 | 44 | held |
| A11 | −4 to +18 | +24 | missed (above) |
| A12 | 1-22 | 8.82 | held |
| A13 | −.003 to +.009 | +.0061 | held |
| A14 | 1.005-1.15 | 1.020 | held |
| A15 | −.002 to +.008 | +.0085 | missed (above) |
| A16 | −.010 to +.016 | +.0171 | missed (above) |
| A17 | −.011 to +.019 | +.0121 | held |
| A18 | −.002 to +.003 | +.0001 | held |

14 held, 4 missed. Gates and stop rules:
- **Pass:**
  - the E38 pass rule;
  - E40 stop rules 1-4;
  - the held-out N vs R screen;
  - 46+8 with the hottest owner lost (guarded 205/205).
- **Fail:**
  - E40 rule 5, on production cost: reads 1.065 at Q+3, CPU 1.069 at Q;
  - the N vs C attribution, so the need ordering is retired;
  - the E39 pilot's viability;
  - C0 46+7 with one host lost, at the judge.
- **N vs P:** relevance pass, with no efficiency claim.

**Failed attempts:**
- The first E38 SMT step stopped on a topology probe and was rerun once.
- The first `e40v1` launch used a wrong subcommand name.
- An over-strict cache-validation design was replaced before any score.
- The E40 production hedge was cancelled unread once the first run completed, as fixed before any result.

$0 spent.
