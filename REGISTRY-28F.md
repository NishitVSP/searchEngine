# REGISTRY 28F · E69 storage accounting and readahead (job 4); E70 exact admission study

Registered 2026-12-30 before any E69 measurement and before any E70 real-data output. Machine-readable copy:
`docs/registry-28f.json` (designs, arms, gates, forecasts). Clock unchanged: experiments end 2027-01-02 17:47:58 UTC,
hard stop 2027-01-03 17:47:58 UTC. R3 stays the deployment default. Ld is not rerun; the 28E job-4 confirmation stays
untriggered. This is a newly registered use of the unused fourth slot within the same four-job cap.

## Historical audit (done before registering; not a prediction)

- The E54/E65/E68 metric (`e54_account.io`) sums `rbytes` over **every** device record of the cell's cgroup `io.stat`
  between the server's mark and after snapshots (`e31::counters()`, read in `e38.rs` at the mark line and after the
  last request). The published cells keep only that scalar.
- No per-device `io.stat`, `lsblk`, readahead or diskstats record survives in any aggregate artifact or log of jobs
  1–3. The only storage evidence is the `df -h /` line: `/dev/root` on jobs 1–2 (AMD EPYC), `/dev/mapper/cow-root` on
  job 3 (Intel Xeon). **Job 3's 2.07× cannot be attributed from history**; it is not halved anywhere. From 28F on, the
  old bytes are called "sum of reported cgroup device reads" pending independent evidence.
- Timed responses: 222,000 across all arms of jobs 1–3; **57,000 for D** (30,000 + 9,000 + 18,000). Independently
  rescored by `e58-audit`: 30,000 (one full capture per arm and cohort; 9,000 of them D). All others were checked by
  matching full normalized wire digests, not rescored.

## RAM audit (arithmetic, not a prediction)

128,000,000,000 bytes per host (the inherited decimal convention); max lexical copies per host = ceil(953 / (H / 2)).

| Index hosts | Max copies | MiB per copy, no reserve | 5% | 10% | 15% |
|---:|---:|---:|---:|---:|---:|
| 46 | 42 | 2,906 | 2,761 | 2,615 | 2,470 |
| 48 | 40 | 3,051 | 2,899 | 2,746 | 2,593 |
| 50 | 39 | 3,130 | 2,973 | 2,817 | 2,660 |

At 46 hosts, 42 × 2,906 MiB leaves 19,202,048 bytes outside the caps: the 2,906 MiB cap is a no-reserve fit at 46 and
optimistic for a 10% reserve at all three fleet sizes. 128 GiB per host would give 3,120 MiB per copy at 46 (no
reserve); it is a sensitivity, never the headline. A 2,615 MiB cell is an equal-slice capacity probe for a 10% reserve,
not a simulation of a shared host cache or of production locality.

## E69 (job 4)

**Instrumentation** (`python/e69_io.py`, opt-in hook in `python/e38_load.py`, `scripts/e69-runner.sh`,
`.github/workflows/e69-storage.yml`). Topology of the single filesystem holding every mapped index file (`findmnt -T`,
`st_dev`, recursive sysfs `slaves` walk; partitions mapped to their gendisk; cycles, loop backing, cross-filesystem data
and mixed parent/partition terminals make the boundary **unresolved**). Per cell, besides the untouched server mark
and after counters: client snapshots of the same cgroup immediately before the mark and after the last reply, and
settled snapshots (two equal relevant snapshots 250 ms apart, at most 5 s) before the mark and after the server has
exited. Settlement never enters first-send to last-receive latency or the server's counters (fake-server test).
Metrics per timed request (decimal MB): **legacy** (all-device sum, settled window), **legacy_server** (the old
mark/after metric), **top** (gendisk of the mounted device), **leaf** (distinct whole disks at the bottom),
**guest** (diskstats sectors × 512 on those disks), amplification = legacy / leaf, crosscheck = |guest − leaf| / leaf.

**Calibration** (same filesystem as the index): a fresh 256 MiB incompressible regular file; idle control; three
aligned direct reads (`dd iflag=direct,fullblock`) in fresh scopes; one sequential read-only mmap page walk after a
cache drop; idle control. **Primary accounting valid** = topology ok, every direct read's leaf within ±5% of
268,435,456 bytes and guest within ±10%, mmap leaf/guest within 10%, every planned cell present and settled, and per
arm/cohort ≥ 90% of cells with leaf/guest within 10% and every cell within 20%. Never the lowest device by choice.

**Duplicated accounting on job 4** needs a verified stacked topology, positive reads at both layers, direct probes
legacy/leaf in [1.8, 2.2] with calibrated leaf, and both B1 cohort medians legacy/leaf in [1.8, 2.2] with top/leaf in
[.90, 1.10]. A plain stack with all ratios in [.95, 1.05] supports single-layer reporting there. Anything else:
unresolved. Whatever happens, job 3 is never divided by two without its own layer evidence.

**Readahead control** (`python/e69_ra.py`, run with sudo): ephemeral GitHub-hosted Linux runner only; exactly one
gendisk (the filesystem-facing one, resolved from the mapped files); values 64, 128, 256 sectors (32, 64, 128 KiB) and
the saved native value only; fixed `blockdev` executable, argument list, numeric validation; readback in both units
(sectors and `read_ahead_kb`); native restored after every cell, on any failure, on exit (trap) and in an
`if: always()` workflow step. Settings are applied before each cell's fresh mappings. Engine hints unchanged
(`SE_POSTINGS_ADVICE=lookahead-heads`, `SE_LOOKAHEAD_KB=32`).

**Branch (automatic, before any timed cell):** calibration fails → `native_incomplete` (BH, DH; 8 cells; integrity and
accounting diagnostics only, no performance point). Calibration valid and readahead control verified → `controlled`.
Calibration valid, control not established → `native` (BH, DH, DL, BL at native readahead; 64 cells, 96,000 responses;
memory and accounting only, no readahead claim).

**Controlled design** (Williams, rows from [0,1,5,2,4,3] and its cyclic relabelings; load = rows and within-row order
reversed; measure 1,000, load 2,000; 72 cells, 108,000 timed responses):

| ID | Code | Readahead | Cap MiB | Role |
|---|---|---:|---:|---|
| A | B | 128 KiB | 2906 | reference for the CPU ratio |
| B1 | D | 128 KiB | 2906 | same-run comparator |
| C | D | 64 KiB | 2906 | dose diagnostic only |
| D1 | D | 32 KiB | 2906 | primary treatment |
| E | D | 128 KiB | 2615 | reserved-RAM comparator |
| F1 | D | 32 KiB | 2615 | reserved-RAM treatment (E65 mode D, never mode F) |

**Gates** (per cohort, medians of within-block ratios). Integrity first: generation, caps, swap 0, no OOM, complete
ordinals, plan mode = arm code, no unproven/bypass/fallback/errors, identical retries, wire equality by ordinal across
all cells, one capture per arm and cohort rescored by `e58-audit`. **Primary joint pass** (D1/B1 and F1/E, both
cohorts, all four): leaf reads ≤ .86 with ≥ 4 of 6 blocks strictly lower, paid CPU ≤ 1.03, client p99 ≤ 1.10,
throughput ≥ .95, primary accounting valid, settings verified in every row. No new default and no replicated
configuration from job 4. **Memory:** E/B1 and F1/D1 material only if both cohorts exceed 1.05 in leaf bytes or 1.10 in
p99 (same metric). **Diagnostics:** C/B1 (dose), B1/A (CPU; A1 stays as recorded). Whole-block bootstrap within cohort,
seed 69029, 20,000 draws, 2.5/97.5 percentiles, descriptive only.

**Fleet use.** Per setting: the worst of the four absolute median leaf MB (cap × cohort) and process ratio
max(matched worst vs A, .8371938116641807), U first-wave term only; all other lines frozen. The jobs-1–2 scenario and
the job-3 adverse scenario stay frozen. Reproduce `e66_capacity` and `e28e_burst` first (3.0978426 MB at 75, 2.3769787 at
100, within 1e−5). New full bands only after integrity, accounting and the joint primary pass (75 first, then 100; at
most two); otherwise the original-goal check at 50 q/s on 46+8 under the frozen 28E method if no explicit 50 band
exists.

**Time budget** (from job 3's step times): setup and prep 31 min, calibration 6, cells ≤ 49 with settlement, audits 6:
≤ 92 of the 235-minute limit. Dispatch once; no rerun even on infrastructure failure.

## E70 (training 1,600; local; ≤ 90 active minutes; no new judgments or inference)

On the E67 I-order / Q all-stay head H (K = 160) of each query, over Ω = all balanced Tall vectors (equal weight):
Z = |Ω|; M(d) = vectors whose owner action contains d; A(d) = vectors with d in the global lexical top 160 (earlier hits
counted with `bisect_left` on the exact key L, owner restricted to actions containing d, integer DP over (balance,
count < 160)); 1 ≤ A ≤ M ≤ Z. Validation before scoring: roster hash, 292,761 T1 and 985,518,750 Tall vectors, 278,599
union entries reproduced; ≥ 500 synthetic cases (seed 70029) equal exhaustive enumeration; on the two Tall queries
already enumerated, every numerator matches streamed enumeration and Σ A over the full union = 160 Z; mutants (≤ for <,
no owner test, no balance, merged identical actions) caught. Two phases: a labels-disabled process writes all four
orderings and a sealed digest, then a separate labels process evaluates once.

| Arm | Score (z = cached raw MiniLM logit; r = lexical rank 1..160) |
|---|---|
| J | z |
| Rank | z − 0.25 × (r − 1) / 159 |
| Local | z + 0.75 × log(M / Z) |
| Global | z + 0.75 × log(A / Z) |

RR units 2520 / r for r ≤ 10; J must reproduce the E67 all-stay control exactly. Whole-query bootstrap, sorted ids,
seed 48051, 20,000 draws. **Continue only as a future candidate** if Global − J ≥ .0010 MRR@10 with paired p5 > 0,
Global − Local ≥ .0005, Global − Rank ≥ .0005 and Global changes the ordered top ten relative to Local on ≥ 20 queries.
A pass earns a future held-out experiment only.

## Forecasts (inclusive; paths relative to `runs/phase28f/summary.json`; "worst" = maximum)

| ID | Endpoint | Unit | Interval |
|---|---|---|---|
| S01 | calibration.max_direct_leaf_rel_error | fraction, three probes | [0, .05] |
| S02 | calibration.max_mmap_leaf_guest_rel_error | fraction | [0, .10] |
| S03 | accounting.max_integrity_faults | count | [0, 0] |
| S04 | accounting.plain_legacy_over_leaf | max B1 cohort median, plain stack only | [.95, 1.05] |
| S05 | accounting.layered_legacy_over_leaf | max B1 cohort median, stacked only | [1.75, 2.25] |
| S06 | reference.d128_worst_leaf_MB | decimal MB, B1 | [3.0, 4.6] |
| S07 | reference.d128_worst_paid_over_B | B1/A | [.70, .90] |
| S08 | treatment.d32_read_over_d128 | worst of D1/B1, F1/E | [.68, .98] |
| S09 | treatment.d32_p99_over_d128 | worst | [.95, 1.70] |
| S10 | treatment.d32_paid_over_d128 | worst | [.94, 1.15] |
| S11 | treatment.d64_read_over_d128 | worst C/B1 | [.78, 1.02] |
| S12 | memory.d128_low_over_high | worst E/B1 reads | [1.00, 1.20] |
| S13 | memory.d32_low_over_high | worst F1/D1 reads | [1.00, 1.25] |
| S14 | treatment.d32_worst_leaf_MB | max of D1, F1 cohort medians | [2.55, 3.95] |
| S15 | native.d_low_over_high | native fallback only, worst DL/DH reads | [.98, 1.25] |
| S16 | treatment.d32_static75 | 1 if 75 static fits | [0, 0] |
| S17 | treatment.d32_static100 | 1 if 100 static fits | [0, 0] |
| Q01 | quality.reference_differences | count | [0, 0] |
| Q02 | quality.share_displaced | fraction of 256,000 head entries with A < M | [.005, .25] |
| Q03 | quality.changed_global_local | queries, ordered top ten | [5, 220] |
| Q04 | quality.global_minus_J | MRR@10 | [−.0030, .0025] |
| Q05 | quality.global_minus_Local | MRR@10 | [−.0015, .0015] |
| Q06 | quality.global_minus_Rank | MRR@10 | [−.0030, .0025] |
| Q07 | quality.wins_global_J | queries | [1, 45] |

S04 and S05 are mutually exclusive; native-only arms cannot fill controlled endpoints; a missing accounting boundary
blocks byte-dependent endpoints. Unmet preconditions are recorded as blocked or not triggered, never as hits.
