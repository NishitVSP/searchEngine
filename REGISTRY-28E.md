# REGISTRY 28E · Replicate D, finish Tall, reduce disk traffic (E68, coverage extension, burst budget)

Registered 2026-12-30 before any E68 pilot observation, coverage-extension cell or new burst-budget statistic. Campaign
clock unchanged: T0 2026-12-29 17:47:58 UTC; all experiments end by 2027-01-02 17:47:58 UTC; hard stop 2027-01-03
17:47:58 UTC. Machine copy: `docs/registry-28e.json`. Nothing here changes an earlier gate, sample, forecast or
exclusion. The A1 replication (run 52684038337, dispatched 05:06:18 UTC at 03fb4cb) runs under its original
registration.

## Coverage audit (done before registering; excluded from the ledger)

The A2 band's 2,870 archived cells all have billed = 8 and no explicit active count. `e34_replay.cell` then uses
active = billed − 1 = 7. So A2 covered **seven active judges only**, C0 and (conditional) spread, healthy and lost
0/10/23. It never tested eight active judges, or the static worst loss (host 13 on 46 hosts). The A2 result stays as
recorded, with that literal coverage.

## Coverage extension (fleet replay with conservative replicated inputs)

**Inputs.** First-wave MB = the maximum absolute cohort median D MB over both complete jobs. Process ratio = the maximum
of the within-job cohort median D/B process ratios. The ratio applies to the U first-wave arm term only.

**Rows.** 58 q/s on 46+8 first. 75 q/s on 48+10 and 100 q/s on 50+12 only if their static disk and CPU checks pass on
the same inputs (otherwise a recorded static failure).

**States per row.**
- Active judges: all billed, and one down (explicit `active`).
- CPU views: historical and matched.
- Placements: C0 healthy, lost 0, lost 10, lost 23, plus the static worst loss if distinct (13 at 46 hosts; recomputed
  per fleet).
- Every combination, so simultaneous judge and index outages are included.
- 41 ticks ±1 miss/s in .05 steps × seeds 49201-49205 = 205 per state; pass = 205/205 in every state.

At 46+8 that is 2 × 2 × 5 × 205 = 4,100 cells. An archived A2 cell may be reused only with an identical configuration
and trace hash; with new inputs, none are. The Python `e34_replay.cell` path is used. An accelerated kernel may replace
it only after matching the oracle at the center and end ticks for each configuration (decisions equal, numeric error
≤ 1e−8).

## Burst budget (parameterized E56 extension; the original e56_disk stays the oracle)

1. Reproduce the A2 certificate at 58 q/s (3.597444096 MB): lower bounds 0-196 against 1,240 on seeds 49101-05, and
   the 27C control failures at 3.89 MB.
2. Static limit per fleet (affine solve over healthy and every single-owner loss at the upper tick, 6,000 MB/s).
   Constants are read from frozen sources: Q3 contact .9843580491 MB, 40 keyed contacts, evidence .0033273695 MB/doc
   × 160 docs by the owner rule.
3. E56 exclusion at center and upper tick (69.6/70.6, 90/91, 120/121 misses/s) for C0 healthy and the worst loss,
   seeds 49101-05, with 0.5-30 s windows and the original non-overlap rule. FIFO sensitivity is kept separate.
4. The largest f the exclusion test still permits, per state. A bisection is used only after a monotonicity check on
   a 21-point grid. Otherwise the finite grid is reported as the sensitivity. Resolution ≤ .005 MB. The engineering
   target is the stricter of the static and certified limits.

## E68 · reduce disk demand without changing R3 results

**Pilot** (14 local v1 shards, training 1,600, R3 U Q+3 served path, untimed trace, no labels):
- **Avoidable fraction.** Among all multi-block (range, list-occurrence) initializations in the eager path, the share
  initially nonessential at range entry that never reach a completion `next_geq` before the pass ends. First and retry
  passes are reported separately and combined. Requested bytes are a secondary diagnostic.
- **Near-boundary refill** (under F). Among non-initial positive-length refills, the share where the decoder offset is
  in [old_ahead − 255, old_ahead] with legal bytes remaining. Also reported: the share of shard requests with at least
  one such refill.

**Branch rule (fixed now).**
- Lazy eligible: avoidable fraction ≥ .15 over the roster, 0 semantic mismatches, original tests pass.
- Early-refill eligible: near fraction ≥ .30, requests with near ≥ .10, 0 mismatches; a zero denominator fails.
- Arms: both → B, D, F, W, L. Early only → B, D, F, W. Lazy only → B, D, Ld. Neither → no E68 job.

**Mechanisms.**
- **W** = F with a low-water refill: refill when remaining coverage ≤ 4 KiB, target off + 8 KiB, never a skipped gap.
- **L** = W with lazy opening of initially nonessential multi-block streams: metadata-only bounds, materialized at the
  first completion probe.
- **Ld** = D with the same lazy component.

Exactness is checked before performance: the semantic event hash, plus mutants for a missing materialization and an
off-by-one range end.

**Job 3 (screen).** E65 protocol. Williams design for n arms (pattern [0, 1, n−1, 2, n−2, …]; cyclic relabelings;
reversals for odd n; n = 4 uses two cycles, the second reversed; load reversed).

| n | Blocks per cohort | Cells | Responses |
|---:|---:|---:|---:|
| 5 | 10 | 100 | 150,000 |
| 4 | 8 | 64 | 96,000 |
| 3 | 6 | 36 | 54,000 |

**Gates.**
- **Systems** (each cohort): reads ≤ .90, paid CPU ≤ 1.03, client p99 ≤ 1.10 vs B, strictly lower reads in
  ≥ ceil(2 × blocks / 3) blocks, 0 reply, proof, retry, audit or invalid-cell faults.
- **W tail recovery:** W/F load p99 ≤ .90 and W/F reads ≤ 1.05 in both cohorts.
- **Lazy:** L/W (or Ld/D) reads ≤ .95 in each cohort, paid CPU ≤ 1.05, p99 ≤ 1.10.

**Job 4 (independent confirmation of exactly one winner).**
- Eligible: a candidate that passes its systems and mechanism gates, beats D's same-job read ratio in both cohorts, and
  passes the 75 (or 100) static and E56 checks on its actual inputs.
- Selection order: 100 first, then 75, then the lowest max(disk, CPU utilization) at 100, then lower paid CPU, then
  W, Ld, L order.
- Same schedule and gates on a fresh VM; no retuning; no fifth job.

## Rate ladder (only if 100 q/s fails on the final inputs)

60, 65, …, 95 q/s on 48+10 and 50+12. Cheap necessary screens (static disk and CPU, E56) first. Then full verification
of the highest eligible point per fleet, descending on failure. The highest verified **grid point** is reported, with
no interpolation. 50+13 is used only under the original judge-only activation rule.

## Forecasts (inclusive; `runs/phase28e/summary.json`; conditional ones are untriggered when their parent is blocked)

| ID | Path | Unit | Interval |
|---|---|---|---|
| N02 | pilot.avoidable_fraction | fraction of multi-block starts | [.05, .40] |
| N03 | pilot.near_fraction | fraction of F non-initial refills | [.30, .98] |
| N04 | pilot.requests_with_near | fraction of shard requests | [.10, .85] |
| N05 | pilot.semantic_mismatches | count | [0, 0] |
| N06 | screen.W.measure.read_over_B | ratio | [.69, .95] |
| N07 | screen.W.load.p99_over_F | ratio | [.68, 1.15] |
| N08 | screen.W.load.paid_over_B | ratio | [.72, 1.03] |
| N09 | screen.lazy.measure.read_over_parent | L/W or Ld/D | [.80, 1.01] |
| N10 | screen.lazy.load.p99_over_parent | ratio | [.85, 1.35] |
| N11 | screen.lazy.load.paid_over_parent | ratio | [.85, 1.15] |
| N12 | screen.max_reply_mismatches | count | [0, 0] |
| N13 | confirmation.winner_worst_MB | MB per shard request | [2.55, 3.30] |
| N14 | confirmation.winner_read_ratio_drift | absolute | [0, .12] |
| N15 | confirmed_D.band58.worst_total_s | s, mandatory C0 grid | [.32, .98] |
| N16 | confirmed_D.band58.worst_judge_s | s | [.16, .2499] |

E67 T11 (`tall.share_one` = Σ(R1 − R0) / Σ(R7 − R0)) is in `docs/registry-28d-e67-a2.json`, forecast [.25, 1.00].
