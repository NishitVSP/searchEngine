# Registry 28L: E78, the live S issuer's grant-to-ACK loop in the coupled replay

Registered 2027-01-02 03:10 UTC, before any E78 measurement. Anchor: results `a94b06a`, registration `3b01843`. The
machine-readable copy with every input hash is [docs/registry-28l.json](docs/registry-28l.json). The 28J registry,
outputs, ledger rows and hashes stay unchanged.

## Question

The E76 replay releases parent j at u_j = max(e_j, u_(j−1) + S). It advances history at the previous **ideal**
release. The live issuer (`scripts/e77_dispatch.rs`, unchanged) writes GRANT. The client then dispatches the shallow
wave and ACKs, and the gate commits at the ACK receipt. A backlogged issuer therefore pays o = write − earliest and
h = ack − write on every interval:

```text
ack_j − ack_(j−1) = S + o_j + h_j      whenever earliest_j = ack_(j−1) + S
```

E78 measures (o, h) against two real `se e38-serve` shards on the generated E77 fixture. It then charges them in the
frozen coupled replay at the three 28J rows. These are laptop timings on a 2 × 8,192-row fixture, not the speed of a
953-shard host.

| Row | Fleet | Input | S (ms) | Upper-tick misses/s | Slack 1000/λ − S (ms) | Worst loss | Bill / 30 d |
|---|---|---|---:|---:|---:|---:|---:|
| D32_50 | 46+8 | D32 (one VM) | 11.141758 | 61 | 5.251685 | 13 | $26,998.11 |
| A1_50 | 46+8 | A1 | 13.611053 | 61 | 2.782390 | 13 | $26,998.11 |
| D32_70 | 52+9 | D32 | 9.875697 | 85 | 1.889009 | 26 | $29,501.67 |

## Live protocol

- There is one isolated process per (row, seed). Each process overrides `e77_live` PLAN, RATE and EPOCH, verifies the
  issuer's returned plan, and uses a fresh generation per launch.
- Seeds are 78101, 78102 and 78103. The row order rotates by seed.
- Open-loop S and F run on the identical SCV-4 stream at the upper tick: 100 warm-ups plus 2,000 timed parents. F is
  a correctness control only and is not compared with S for speed.
- The backlogged S loop starts with 32 tickets queued, then enqueues one more after each GRANT's ACK until 2,100 have
  been issued. It never sleeps.
- A busy timing trace is rejected if more than 1% (20) of its timed tickets found the queue empty at the nominal
  release.
- Record checks:
  - unique, consecutive ordinals;
  - queued ≤ earliest ≤ write ≤ ack;
  - earliest = max(queued, previous ACK + S), with the last warm-up's ACK validating the first timed release.
- A trace is disqualified by any record fault, missing reply, duplicate reply, invalid reply, backpressure, early
  grant, protocol error, reply unequal to F by original ordinal, or missing drain. No seed is replaced.
- An independent checker must rebuild every write and ACK exactly from the queued times, (o, h) and S.
- Client-clock intervals (enqueue → dispatch, dispatch → done, intended → dispatch) are reported separately. No
  timestamps from different processes are ever subtracted.
- Only sanitized busy (o, h) pairs are exported. They carry no ids, epochs, messages or paths. Raw vectors stay in
  private scratch; their sha256 is recorded.

## Replay

- The replay uses the unchanged `e76_replay` and `e75_gate.issuer` (50 µs service, 0.5 ms hop) with the 28J E73
  kernel binary.
- For each row, the three valid busy captures are concatenated in seed order (6,000 pairs). Replay seed s starts at
  offset (7919·s + 97) mod 6000, the same across views, losses, judge counts and ticks.
- The primary boundary is the ACK; the alternate is the write. Both advance history at the ACK.
- Gate load is λ·(S + mean b) < 1 inside the E76 pass rule.
- Parity: zeroed deltas reproduce the 28J S schedule bitwise. Twelve archived band cells (4 per band, both views ×
  both judge counts) must match with p99 error ≤ 1e−8 s and equal decisions.
- Screen: per row and per boundary, 80 cells (historical and matched × healthy and worst loss × G and G−1 judges ×
  ticks 0 and +1 × seeds 49101–49105), plus ideal S on the same cells.
- Sensitivities: upper tick, historical, worst loss, one GPU down. Each single busy stream is replayed alone, plus a
  300 µs upstream issuer-service control.
- Band: a row gets one if its ACK screen passes 80/80 and no utilization reaches 1. It reuses the exact 28J grid:
  4,100 cells, order D32_50, A1_50, D32_70. It stops at the first failing cell.
- A positive band needs all 4,100 cells, no growth flag, every gate load < 1, p99 ≤ 1.000 s from the offered
  arrival, judge p99 < .250 s, unchanged work, and the original external gates.
- A band starts only if now + 65 min ≤ 08:25 UTC. The budget ends at 08:58:36 UTC and the experiment cutoff is
  17:47:58 UTC. An incomplete band has no verdict.

## Rules

1. Reject a row if any of its three valid busy captures has upper-tick λ·(S + mean b) ≥ 1.
2. A row with fewer than three valid busy captures is blocked. Nothing is substituted: not the T overshoot, and no
   invented jitter.
3. ACK and write are two proxy scenarios, not bounds on total p99. Agreement across both needs every cell passing on
   both.

## Forecasts (inclusive; no statistical confidence attached; a miss in either direction counts)

| ID | Path in runs/phase28l/summary.json | Quantity | Forecast |
|---|---|---|---|
| L01 | busy.D32_50.worst_mean_ms | largest per-seed mean b, ms | [.03, 1.60] |
| L02 | busy.A1_50.worst_mean_ms | same | [.03, 1.60] |
| L03 | busy.D32_70.worst_mean_ms | same | [.03, 1.60] |
| L04 | panel.D32_50.total_ratio | ACK / ideal S, median paired p99 | [1.00, 1.65] |
| L05 | panel.A1_50.total_ratio | same | [1.00, 2.30] |
| L06 | panel.D32_70.total_ratio | same | [1.00, 2.60] |
| L07 | panel.D32_50.ack_pass_cells | of 80 | [76, 80] |
| L08 | panel.A1_50.ack_pass_cells | of 80 | [35, 80] |
| L09 | panel.D32_70.ack_pass_cells | of 80 | [30, 80] |
| L10 | band.D32_50.pass | 1 pass / 0 rejection / null | [1, 1] |
| L11 | band.A1_50.pass | same | [0, 0] |
| L12 | band.D32_70.pass | same | [0, 0] |

## Deviations known at registration

- The 28J fixture indexes were deleted as regenerable scratch. They were rebuilt with the unchanged generator; the
  corpus hashes are equal to `e77-live.json`.
- One unregistered smoke capture (seed 78199, 10 + 60 parents) was run before the freeze to exercise the code path.
  It was discarded and is listed in `runs/phase28l/attempts.json`.
- The section 1 record corrections are written while the live runs execute, not before them.
