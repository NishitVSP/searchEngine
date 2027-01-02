# Decision report 28L: can the live S pacer supply the dispatch times the simulation assumed?

Registration `fec7251` (committed 03:08:04Z, before the first capture at 03:08:34Z); results in the 28L results commit.
Anchor: 28J/28K results `a94b06a`, registration `3b01843`. Everything here is $0 local work: no workflow, rental,
download or hardware change. The 28J record is unchanged; its corrections are in
[docs/CORRECTIONS-28L.md](docs/CORRECTIONS-28L.md).

**Answer.** Partly. The real issuer adds about 0.7–0.8 ms of grant-to-ACK service to every backlogged interval on
this laptop fixture. Charged inside the frozen coupled replay, that cost has the following effect:

- the 50 q/s D32 row keeps passing its 80-cell screen and its full 4,100-cell band (worst p99 .454 s);
- the 50 q/s A1 row no longer passes;
- the 70 q/s D32 row no longer passes.

The 28J full bands for A1 and 70 q/s assumed ideal dispatch. They stand as ideal-dispatch simulations only.

## First screen

**1. Full simulated pass vs screen.** Before 28L, all three rows below had full 4,100-cell bands under **ideal S**. Here
S is the row's gap, 6 GB/s per host, 40% cache and the frozen demand.

| Row | S (ms) | Input | Failure states | Bill / 30 d | 28J ideal band | 28L ACK screen (80) | 28L ACK band |
|---|---:|---|---|---:|---|---|---|
| 50 avg / 100 peak, 46+8 | 11.141758 | D32 (one VM) | healthy, 0, 10, 13, 23; 8 and 7 judges | $26,998.11 | 4,100/4,100, .399 s | 80/80, worst .471 s | **4,100/4,100**, worst .454 s, judge .117 s |
| 50 avg / 100 peak, 46+8 | 13.611053 | A1 | healthy, 0, 10, 13, 23; 8 and 7 judges | $26,998.11 | 4,100/4,100, .868 s | **48/80**, worst 1.291 s | not run (screen failed) |
| 70 avg / 140 peak, 52+9 | 9.875697 | D32 | healthy, 0, 10, 23, 26; 9 and 8 judges | $29,501.67 | 4,100/4,100, .704 s | **56/80**, worst 1.212 s | not run (screen failed) |

On the same 80 cells, ideal S passes 80/80 in every row (worst .409, .776 and .667 s). The write boundary gives the
same counts as the ACK boundary (80, 48, 56) and p99 within 1 ms of it. Every failing cell fails on total p99 > 1 s
from offered arrival. Judge p99 stays ≤ .12 s, no growth flag is raised, and gate load stays below 1 (at most .727,
.874 and .900). Failures appear at both ticks, both CPU views, healthy and worst loss, and both judge counts. The
first failing A1 cell is historical, healthy, center tick (60/s), seed 49105: p99 1.026 s, admission p99 .898 s.

**2. Elapsed grant-to-ACK cost, separate from CPU.** This is the backlogged S loop on the issuer clock: 3 seeds × 2,000
timed tickets per row, with 0 empty-queue tickets and 0 record faults.

| Row | Mean b = o + h (ms), worst of 3 seeds | Combined mean / p99 / max (ms) | o mean (timer) | h mean (round trip) | λ·(S + b) worst | Issuer CPU |
|---|---:|---:|---:|---:|---:|---:|
| D32_50 | .813 | .774 / 2.267 / 5.743 | .181 | .593 | .729 | 1.5–2.6% of wall |
| A1_50 | .818 | .713 / 1.693 / 3.308 | .192 | .521 | .880 | |
| D32_70 | .780 | .714 / 1.910 / 3.285 | .172 | .542 | .906 | |

- The cost is elapsed time, not issuer CPU. o is the timer overshoot past the nominal release. h covers the GRANT
  write, the client reading it, the two shard writes, the ACK write and the issuer's receipt. On the client clock,
  grant receipt → ACK written averages .17–.22 ms; the rest of h is pipe and scheduler transit.
- The recurrence identity ack_j − ack_(j−1) = S + o_j + h_j held on every backlogged ticket. An independent checker
  rebuilt every timed write and ACK exactly: 0 mismatches over 36,000 timed issuer records. All 37,800 records,
  warm-ups included, passed the record checks.
- Charging b against the next grant changes the conclusion. At 50 q/s A1 the paired p99 rises by a median ×1.391 (five
  seeds ×1.291–1.674). At 70 q/s D32 it rises ×1.457 (×1.346–1.817). At 50 q/s D32 it rises only ×1.129.
- The mechanism is the admission queue. Adding ~.7 ms to an 11–14 ms service near 85–90% load lengthens the SCV-4
  burst queues; the A1 admission p99 goes from .637 s to 1.160 s.
- The sensitivities are consistent. Replaying each single busy stream alone, or using the 300 µs upstream issuer
  control, keeps D32_50 at 5/5 and A1 and 70 q/s at 1–4 of 5.
- All requests were served, and clocked from intended arrival:
  - live: 9 captures × 3 arms × 2,100 parents, 0 missing, 0 invalid, 0 duplicate, 0 rejected;
  - normalized replies equal to F for all 18,900 S and 18,900 backlogged parents (18,000 + 18,000 timed);
  - replay: latency from offered arrival, with the same observation period and denominators as 28J.

**3. How this differs from a 953-shard deployment.**

- The fixture has 2 shards of 8,192 rows, one issuer, one Python client and WSL2 scheduling on a laptop.
- A real first wave writes to hundreds of shard connections, not two. If the ACK still follows the fan-out, h would be
  larger, not smaller.
- The kernel's disk rate is still the 6 GB/s assumption.
- There is no believable $0 route to the missing hardware inputs: sustained read rate with 37–42 distinct full-size
  shard copies per host, and a second independent host. The issuer loop itself can be measured for free, and was.

**4. J27.** The saved T overshoot pools 6,300 grants, warm-ups included (3 seeds × 2,100; 300 warm-ups). By the
removal bound, X[k] ≤ Y[k] ≤ X[k+300]. The timed p99 rank is 5940, so:

```text
.329997 = X[3150] ≤ Y[5940] ≤ X[6240] ≤ X[6300] = 2.746160 ms
```

The whole interval is inside the registered [.01, 8], so the classification "held" is implied. The exact timed-only
value was never retained; 2.446959 ms is the pooled p99. Reporting: historical 28/30 with one interval-certified;
strict direct measurement 27 held, 2 missed, 1 not retained exactly.

**5. Target replication readiness: no.** The project has 1 full-size shard (104,938,071 pages) of the 37–42 distinct
copies a host needs, 0 of 2 target-class hosts, no price quote and no spending authorization. The experiment stays
unexecuted; see [docs/TARGET-HOST-READINESS-28L.md](docs/TARGET-HOST-READINESS-28L.md).

**6. Spend, work and forecasts.**

- Spend: $0.
- Measurement workflows: 0.
- Commits: registration `fec7251` and this results commit.
- Forecasts L01–L12: 10 held, 0 missed, 2 untriggered (L11 and L12: their bands were not run because the screens failed; a screen rejection is not counted as a fulfilled band forecast). Ledger 622 / 491 / 131 (rows 613–622).

**Supportable headline:** in the coupled CPU, disk and judge simulation, with 6 GB/s per host assumed, a first-wave
pacer charged with the measured live grant-to-ACK loop keeps 50 average / 100 peak searches per second at 100B pages
on 46 index hosts + 8 judge GPUs for $26,998.11 per 30 days on the one-VM D32 input (all 4,100 band cells, worst p99 .454 s, judge .117 s). On the original
A1 input, and at 70 q/s, the measured loop breaks the 28J simulated pass.

**Unverified:** target-host read rate and occupancy, fan-out cost of a real first wave, the one-VM D32 byte counts,
and any hardware result. All rows above are simulations, apart from the issuer loop, which is a laptop measurement.

## What was measured

E78 used five captures per (row, seed):

- open-loop S and F on the identical SCV-4 stream at the row's upper tick (61, 61, 85 misses/s), 100 warm-ups plus
  2,000 timed parents;
- then a continuously backlogged S loop: 32 tickets up front, one more after each GRANT's ACK.

Captures used seeds 78101–78103 with the row order rotated by seed. Each ran in its own process with the plan
verified from the issuer's own stats and a fresh generation per launch. The issuer was `scripts/e77_dispatch.rs`,
unchanged, against two `se e38-serve` shards rebuilt from the unchanged E77 generator (corpus hashes equal to 28J).

- All 9 captures and all 18 S traces passed every record check. Those checks: unique, consecutive ordinals;
  queued ≤ earliest ≤ write ≤ ack; earliest = max(queued, previous ACK + S), with the last warm-up's ACK validating
  the first timed release.
- Also zero across all captures: early grants, backpressure, protocol errors, missing drains, and replies unequal to
  F.
- Open-loop S was backlogged on 1,742–1,928 of 2,000 timed tickets. Its mean b, .50–.89 ms, is close to the busy
  loop's.
- Only the sanitized busy (o, h) pairs are committed: `runs/phase28l/e78-busy-deltas.json.gz`, in integer ns, with
  no ids, epochs, messages or paths. Raw vectors stayed in private scratch; their sha256 is in each capture record.

## Replay

The replay used the unchanged E73/E76 kernel and `e75_gate.issuer` (50 µs, 0.5 ms) with the recurrence:

```text
earliest = max(e, prev_ack + S);  write = earliest + o;  ack = write + h;  history advances at ACK
```

- The three busy captures are concatenated (6,000 pairs) and cycled from (7919·s + 97) mod 6000 for replay seed s.
  That offset is the same for every cell of a seed. It is a deterministic trace reuse, not 100,000 independent clock
  observations.
- Gate load is λ·(S + mean b) and is part of the E76 pass rule.
- Parity: zeroed deltas reproduce the 28J S schedule bitwise. Twelve archived band cells (4 per band, both views ×
  both judge counts) matched with p99 error 0.0 s and equal decisions.
- Work: the total executed disk MB and CPU seconds of every ACK and write cell equal the ideal cell's to ≤ 2.8e−16
  relative (registered tolerance 1e−8). On the five paired ratio cells of each row (15 cells), per-host disk and CPU busy time, executed disk MB and first-wave MB under the ACK boundary equal ideal S to ≤ 4.1e−16 relative, with equal parent counts (`runs/phase28l/e78-work-perhost.json`).

## Forecasts

| ID | Quantity | Forecast | Value | Status |
|---|---|---|---:|---|
| L01 | busy.D32_50.worst_mean_ms | [.03, 1.60] | .8134 | held |
| L02 | busy.A1_50.worst_mean_ms | [.03, 1.60] | .8185 | held |
| L03 | busy.D32_70.worst_mean_ms | [.03, 1.60] | .7800 | held |
| L04 | panel.D32_50.total_ratio | [1.00, 1.65] | 1.1285 | held |
| L05 | panel.A1_50.total_ratio | [1.00, 2.30] | 1.3907 | held |
| L06 | panel.D32_70.total_ratio | [1.00, 2.60] | 1.4573 | held |
| L07 | panel.D32_50.ack_pass_cells | [76, 80] | 80 | held |
| L08 | panel.A1_50.ack_pass_cells | [35, 80] | 48 | held |
| L09 | panel.D32_70.ack_pass_cells | [30, 80] | 56 | held |
| L10 | band.D32_50.pass | [1, 1] | 1 | held |
| L11 | band.A1_50.pass | [0, 0] | null | untriggered (screen 48/80; band not run) |
| L12 | band.D32_70.pass | [0, 0] | null | untriggered (screen 56/80; band not run) |

The intervals were broad hypotheses with no confidence level. L11 and L12 are not scored: the A1 and 70 q/s rows were
rejected at the screen, which is a stronger negative than the band forecast asked for, but is not the band itself.

## Deviations

- The 28J fixture indexes had been deleted as regenerable scratch. They were rebuilt with the unchanged generator;
  corpus hashes are equal.
- One unregistered smoke capture (seed 78199, 10 + 60 parents) was run before the freeze; it was discarded.
- The registry text says "registered 03:10Z". The registration commit is 03:08:04Z and the first capture started
  03:08:34Z.
- The section 1 corrections were written during the live runs.
- The screen's per-cell `work_sig` (an exact hash of the per-host float arrays) differs between ideal and paced cells
  in 236 of 240 comparisons. This comes from floating-point summation order under different timing. The registered
  comparison is relative 1e−8 on totals: it passes (≤ 2.8e−16). A per-host recheck on 15 paired cells after the screens also passes (≤ 4.1e−16).
- The disk monitor stopped once when WSL idled (03:09:40) and was restarted at 03:10 before the first screen.

## Resources

- Spend $0; measurement workflows 0; jobs 0.
- Live captures 03:08:34Z–03:22:03Z; screens 03:22–03:34Z; D32_50 band 03:34:36Z–04:30:12Z (55.6 min); per-host check 04:31Z.
- D: free minimum 7.166 GB (≥ 6.0 GB); C: scratch peak 1.988 GiB including the retained 28J scratch (≤ 3 GiB); VHDX unchanged at 143,492,382,720 bytes; 142 monitor samples at 30 s.
- One heavy group at a time under `systemd-run --user --scope -p MemoryMax=5G`, two compute threads (E31_POOL=2).
- Raw issuer and client vectors stay in private scratch (sha256 in each capture record); nothing inherited was removed.

## Next

Nothing else is scheduled. The measurement points at the issuer loop: the 28J pass assumed that history advances at
the ideal release. A design that commits the gate at the nominal release, or ACKs before the fan-out, would be a new
mechanism with its own registration. It is not started here.
