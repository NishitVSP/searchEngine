# Registry 29: a faster, more defensible search service (E79–E84)

This is a new owner-requested round. It has its own clock and does not reopen the five-day campaign or the 28J/28L
records. Registered before any new measured output. The machine-readable copy, with every threshold, seed, path and
input hash, is [docs/registry-29.json](docs/registry-29.json); where this page and the JSON differ, the JSON is
authoritative.

- **T29** 2027-01-02 05:14:45 UTC (10:44:45 IST) at `ea815dc`. New long computation must finish by 2027-01-04
  00:44:45 UTC (T29 + 43h30). The round ends by 05:14:45 UTC that day (T29 + 48h).
- **Limits:**
  - $0; no rental, cloud, paid API, new corpus, measurement workflow or rerun; all four production jobs stay spent.
  - The deployed default and the retrieval path stay frozen: R3, E21-Q+3, U, m = 4, depth 160, MiniLM, E13g evidence.
  - One heavy group at a time under a 5 GiB memory scope, with two compute threads.
  - D: free ≥ 6.0 GB; C: scratch ≤ 3 GiB including the retained scratch; no virtual-disk growth.
  - A Windows-side monitor samples every 30 s; a stale heartbeat blocks the next heavy launch.

## Rows

| ID | Avg / peak | H + G | Input | C0 gap S (ms) | B = ⌊S/3⌋ (ms) | C gap (ms) | Upper misses/s | USD / 30 d |
|---|---|---|---|---:|---:|---:|---:|---:|
| D50 | 50 / 100 | 46+8 | D32 | 11.141758 | 3.713919 | 10.441758 | 61 | 26,998.11 |
| A50 | 50 / 100 | 46+8 | A1 | 13.611053 | 4.537017 | 12.911053 | 61 | 26,998.11 |
| D70 | 70 / 140 | 52+9 | D32 | 9.875697 | 3.291899 | 9.175697 | 85 | 29,501.67 |
| D75 | 75 / 150 | 52+9 | D32 | 9.875697 | 3.291899 | 9.175697 | 91 | 29,501.67 |
| D75b | 75 / 150 | 52+10 | D32 | same | same | same | 91 | 29,802.75 |

The two 75 rows test the general < $30,000 question. They cannot satisfy the separate original 75 milestone
(< $28,500), whose earlier miss stands; $30,235.83 (54+9) is never rounded into budget.

Fallbacks, in registered order:
1. 65, then 60 q/s on 52+9 (D32).
2. A50 on 48+8 as the single A1 fallback.
3. One lower-price challenge at 50 on 46+7 ($26,697.03): guard and price first.
4. 77.5, then 80 q/s on a confirmed D75 fleet and plan.
5. 75 on 48+10, low priority.

There is no 100 q/s replay, only its analytical exclusion.

## E79: bounded recovery from ACK delay

All times are integer ns on the issuer clock. e is the eligible time, r the earliest allowed write, w the GRANT write,
a the ACK, o = w − r, h = a − w.

| Arm | Rule | Role |
|---|---|---|
| F | immediate, unpaced | diagnostic |
| I | ideal S, no o or h | optimistic reference |
| A | previous ACK + S | exact 28L baseline (V with B = 0) |
| C | previous ACK + max(1, S − 700 µs) | fixed compensation |
| W | max(e, previous ACK, previous write + S) | wall-clock control |
| V | r = max(e, v + S); on ACK v = max(r, a − B) | primary |

**Proof obligations (tested):**
- Any later write is ≥ (j − i)S − B after any earlier ACK.
- r equals the O(n²) history maximum.
- 0 ≤ a − v ≤ B.
- The telescoping step is S + max(0, b − B).
- B = 0 gives A; zero noise gives the ideal schedule.
- The worked example with S = 12, B = 4 holds, as does the idle-gap burst case.

**Test suites:**
- ≥ 5,000 property cases (seed 79021).
- Exhaustive length ≤ 4 series.
- Rust debug and release builds bitwise equal to Python.
- 8 mutants, each with a saved minimal counterexample.

**Pilot (frozen 28L pairs):**
- Grid: the 28L 80-cell screen grid per row, ACK boundary.
- Gate load: rate × the arm's saturated interval. Those intervals are:
  - A: S + mean b;
  - C: S − 700 µs + mean b;
  - V: S + mean max(0, b − B);
  - W: mean of max(S, h_prev) + o.
- Reproduction first: A must reproduce all 240 of the 28L ACK cells (equal flags, |Δp99| ≤ 1e−8 s) before any new arm
  is read.

**Advance and selection:**
- V advances only if all of these hold:
  - its proofs and tests are clean;
  - D50 passes 80/80;
  - either A50 and D70 each win ≥ 4/5 primary cells versus A at a median ratio ≤ .90, or A50 or D70 passes all 80.
- Otherwise the first eligible of W, C, A is selected: D50 80/80, stable, never early, exact recurrence.

**Attribution gate:** V/C and V/W median ≤ .95 with ≥ 4/5 wins each on the A50 primary five, zero output differences,
and a full A50 confirmation.

## E80: live two-server correctness

- A new issuer, `scripts/e80_dispatch.rs` (protocol v2: HELLO with version, generation, policy, S, B, queue depth;
  rows include v), with the `python/e80_live.py` driver.
- Rows D50, A50 and D70 at 61, 61 and 85 misses/s, seeds 80101–80103, rotated by seed; 100 warm-ups + 2,000 timed.
- Open-loop arms F, A, the challenger and V; backlogged (depth 32) arms A, the challenger and V.
- Replies are checked against F. A busy capture is rejected if more than 1% of its tickets find the queue empty.
- The fault matrix has 13 cases: the E77 faults plus the 100 ms pauses before a grant and before an ACK. See the JSON.

## E81: an all-window replica table

- Quota: d[t,j] = ((t+1)N + j)//m − (tN + j)//m per turn over sorted survivors, period L = 2m.
- Each turn is realized by an integral Dinic flow on the actual E24 pairs, with forced edges for the lost host, the
  registered tie policy, and the pre-split fallback recorded.
- There are 149 states (H = 46, 48, 52; healthy and every single loss).
- The independent checker covers every cyclic window and 500 tiny exhaustive cases (seed 81011), with cut witnesses
  re-verified and 8 mutations.
- The gap is S_plan = ⌈1e9 × 1.02 × max over states and hosts of w_h / 6000⌉, exact.
- Controls: C0, Spread, Packed and Shuffle (seed 81029 + 1000H + (lost + 1 or 0)).
- **Ordering claim gate (D75, primary five, matched timing):** Quota's median ratio must be ≤ .95 with ≥ 4/5 wins
  against both Spread and Shuffle, with no judge-tail regression > 5% and a full measured-transport band.

## E82: the real fan-out

- `scripts/e82_fanout.rs` runs one poll() loop: the issuer control pipe, one pre-opened UnixStream pair per owner, and
  the event-driven receivers. It is driven by `python/e82_capture.py`; the issuer runs in its own process.
- Frames use synthetic profile v1:
  - a 40-byte header, 96 common bytes and 80 bytes per shard;
  - 76,240 record bytes per parent, seed 82001;
  - a doubled-record sensitivity.
- The receiver validates coverage against the plan table.
- Captures use seeds 82101–82103 (100 + 2,000, depth 32), in priorities 1–5; open-loop cross-checks use seeds
  82201–82203.
- Other parts: a receipt-residual sensitivity, an 11-case fault matrix, repair affinity, and a CPU and network cost
  audit.

## E83: schedule-aware replay, screens, seals and bands

- Plans are explicit objects serialized into the unchanged E73 kernel. Repairs go to the original parent's row.
- **Correctness:**
  - 300 toy cases (seed 83001) against an independent slow simulator;
  - a trace discriminator;
  - work reconciliation at 1e−8;
  - the plan-aware E72/E56 bound, against brute force on 500 tiny cases (seed 83002).
- **Gates:**
  - p99 ≤ 1.000 s from the offered arrival, judge p99 < .250 s;
  - no growth flag, every load < 1;
  - both G and G − 1 active;
  - price < $30,000;
  - plan-aware static disk and CPU checks, E71, the judge guard, and the E72/E56 bounds.
- **Search tree A–E and grids:**
  - pilot five;
  - 80-cell anchor;
  - extended screen, plus an all-loss sweep at seed 49103;
  - replication screen (seeds 83101–83105);
  - seal;
  - confirmation: 41 ticks × 49201–49205 × the extended states × 2 views × 2 GPU states.
- At most 8 band attempts, in the order D50, A50, D70, D75, then backups, then one lower-cost or lower-rate option.

## E84: margins

- **Fixed-dispatch sensitivities:**
  - disk 4.5–6.25 GB/s;
  - f × .95–1.20;
  - cache 30/35/40%;
  - correlated demand;
  - SCV 1/4/7;
  - timing (each capture alone, rotation by 997, blocks of 128 sorted by descending mean, +.25/1/3 ms);
  - service (sampled evidence, 2× repair, no judge transfer, 25% lost overlap);
  - one combined-pressure case.
- Recalibration at 5.0, 5.5 and 6.0 GB/s and at +10% f.
- The 100 q/s decomposition: W(f) = 953f + 40r + 160z, λW ≤ (H − 1)R.

## Disclosures at registration

- **Written before the freeze (toy tests only):** `python/e79_gate.py`, `crates/se/src/ack_gate.rs`,
  `scripts/e79_gate.rs`, `python/e81_quota.py`, `python/e81_check.py`.
- **The E81 mutation suite built two real 46-host tables** (losses 13 and 14) as fixtures; both were feasible.
- **Written after registration:** E80, E82, E83, E84, the driver, the demo and the verifier pieces. Their hashes are
  logged before each real run in `runs/phase29/code-log.json`.

## Forecasts (inclusive, raw values, below `runs/phase29/summary.json`; judgment estimates, not confidence intervals)

| ID | Path | Prediction | ID | Path | Prediction |
|---|---|---|---|---|---|
| P01 | gate.reference_errors | [0, 0] | P20 | wire.D50.c0.mean_b_ms | [.10, 2.80] |
| P02 | gate.bracket_errors | [0, 0] | P21 | wire.D75.quota.mean_b_ms | [.15, 3.50] |
| P03 | pilot.D50.v_pass | [80, 80] | P22 | wire.D75.quota.mean_bytes | [80000, 92000] |
| P04 | pilot.A50.v_pass | [74, 80] | P23 | wire.D75.quota.max_mean_excess_ms | [0, .45] |
| P05 | pilot.D70.v_pass | [72, 80] | P24 | wire.logical_errors | [0, 0] |
| P06 | pilot.A50.v_over_a | [.53, .86] | P25 | order.D75.quota_over_spread | [.82, 1.16] |
| P07 | pilot.D70.v_over_a | [.52, .88] | P26 | order.D75.quota_over_shuffle | [.93, 1.07] |
| P08 | pilot.A50.v_over_c | [.89, 1.14] | P27 | order.D75.specific_pilot | [0, 0] |
| P09 | pilot.A50.v_over_w | [.72, 1.08] | P28 | screen.D50.c0_successes | [78, 80] |
| P10 | pilot.A50.v_specific | [0, 0] | P29 | screen.A50.c0_successes | [60, 80] |
| P11 | live.real_reply_errors | [0, 0] | P30 | screen.D70.c0_successes | [55, 80] |
| P12 | live.D50.v_mean_b_ms | [.12, 1.85] | P31 | screen.D75.quota_upper_p99_s | [.56, 1.30] |
| P13 | live.D70.v_overshoot_p99_ms | [.01, 3.50] | P32 | band.D50.primary_pass | [1, 1] |
| P14 | live.silent_faults | [0, 0] | P33 | band.A50.primary_pass | [1, 1] |
| P15 | geometry.valid_states | [149, 149] | P34 | band.D70.primary_pass | [1, 1] |
| P16 | geometry.max_window_excess_calls | [0, 0] | P35 | band.D75.primary_pass | [0, 0] |
| P17 | geometry.H52.gap_ms | [9.44, 9.50] | P36 | stress.D50.disk45_successes | [0, 2] |
| P18 | geometry.H46.gap_ms | [13.07, 13.15] | P37 | stress.D50.cache30_successes | [3, 5] |
| P19 | geometry.H52.healthy_contact_ratio | [1.99, 2.01] | P38 | stress.D50.ack3_successes | [0, 3] |

- **Validation IDs**, reported apart from performance: P01, P02, P11, P14, P16, P24.
- **Analytical IDs:** P19, P22.
- **Band codes:** 1 = complete pass; 0 = triggered and rejected; null = not run. A screen rejection never counts as a
  band result.
- **Ledger rows** start at 623.
