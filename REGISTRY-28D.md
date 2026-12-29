# REGISTRY 28D · Five days to double throughput at unchanged ranking quality (E65, E66)

Registered 2026-12-29 before any 28D measurement, from main at c757aeadf5a85b0d9e8a30d0948d9062cf7338b1 (clean, no running
job). **T0 2026-12-29 17:47:58 UTC (IST 23:17:58); hard stop 2027-01-03 17:47:58 UTC.** The production index (run
51557419962, 20 `s5idx` partitions, 1.717-1.741 GB each) expires 2027-03-24. Machine copy: `docs/registry-28d.json`.

**Target (a measured-input fleet projection, not a live test):** 100 average / 200 peak searches/s at 100B pages,
< $30,000 per 30-day month (2,592,000 s), R3 ranking unchanged (frozen E21-Q+3, E31 U, m = 4, depth 160, original R3
routes, E13g judge), integrated p99 ≤ 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone 75 / 150 under
$28,500 with the same R3. A win must return exactly the reference's deterministic output.

## E65 · R3 posting reads with identical returned bytes

Hypotheses motivated by c757aea code review (not yet measurements): (1) `PostingList::parse` gives a single-block list the
rest of the postings map as `data`, and `prefetch_from` hints all of it; multi-block hints clip to the same suffix, not
the list end; (2) `SE_POSTINGS_ADVICE=lookahead-heads` never applies `MADV_RANDOM` to the postings map (the match in
`Index::open` covers `random` and `lookahead` only), so the C2 baseline runs with normal kernel readahead; (3) every
ranged pass builds each cursor at block 0 (a decode and a 32 KiB hint from the list start) and walks forward.

| Arm | Implementation (opt-in `SE_E65_MODE`, process-level, logged in the server summary; B = no flag) |
|---|---|
| B | c757aea R3 C2 unchanged: `lookahead-heads`, 32 KiB, normal mapping, normal cursor |
| C | B with exact **list** boundaries (`payload_len` from block metadata) on head and cursor hints |
| R | C plus `MADV_RANDOM` on the postings map (success logged) |
| D | C plus range clipping of head and refill hints, direct-start cursors (binary search to the first block whose last doc ≥ lo, one decode), head coverage reused by the first refill; normal mapping, 32 KiB |
| F | D with 8 KiB head and refill hints |
| P | **blocked at registration**: the threshold-dependent schedule (§4 E65c) cannot be built and verified safely within tonight's window; D09-D15 are blocked |

No index byte, score, heap, proof, retry, tie or hit-order change. Exhausted direct starts fall back to the original
constructor (identical state). Before release: ≥ 2,000 deterministic cursor fixtures (seed 65017) against the original
constructors, byte spans against serialized offsets on a concatenated fixture with a suffix sentinel, and
`payload_len` equal to the next list's start on every list of a real v1 shard; a 200-query training smoke test on the v1
shards with zero reply mismatches in every mode.

**Production run (one standard free job, ≤ 255 min).** Same 104,938,071-page generation, R3 Q3 requests, E38 live U
path, m = 4, K = 160, 4 workers, 4 outstanding; E58's measure 1,000 and load 2,000 with their warmups; fresh cgroup per
cell, 2,906 MiB, swap 0, dropped caches. Reduced Williams design for n = 5 (pattern [0,1,4,2,3], five cyclic relabelings
plus their reversals; load = reversed rows with reversed sequences): 10 blocks per cohort, 100 cells, frozen in
`docs/registry-28d.json`. Every reply compared with B by capture digest; one full capture per arm and cohort audited by
`e58-audit` running the original unoptimized R3 (no `SE_E65_MODE`). Metrics as E58: paid CPU (process + unchanged common),
process CPU, cgroup read bytes, client and server p99, req/s, retries; per cohort the median of the 10 within-block
arm/B ratios.

**Gates.** Systems survivor (both cohorts): 0 correctness violations, read ≤ .90, paid CPU ≤ 1.03, client p99 ≤ 1.10, and
reads reduced in ≥ 7 of 10 blocks (the two-thirds rule). CPU-only survivor: paid CPU ≤ .85, reads ≤ 1.00, p99 ≤ 1.10, full
correctness. A survivor earns independent replication (day 2), not deployment. Replication candidate among survivors:
pass at 100, then 75, then the smaller max(worst-owner disk / 6, first-wave CPU utilization) at 100, then lower paid CPU,
then the simpler arm in B, C, R, D, F order (exploratory).

## E66 · fleet calculation (analysis of the same experiment, historical conventions)

Rows (e49_replay.bill): 50 q/s 46+8 $26,998.11; 58 46+8; 75 48+10 $28,334.43 (milestone); 100 50+12 $29,670.75 (primary);
100 50+13 $29,971.83 only if the primary fails on the judge alone; historical 100 Q 60+12 $33,341.55 (narrower Q, a price
check only). 40% cache: 2q(1 − .4) misses/s, band ±1 in .05 steps, upper tick +1. Steps: reproduce E58/E60 (R3 upper
worst owner at 58 on 46 hosts ≈ 5.98671 measure, 6.2546 load GB/s); static disk with the E49 owner model, 953 shards, two
replicas, C0, every single index-host loss, 40 keyed repairs at the Q3 rate, E51 evidence 3.3273695320745866 kB/document;
break-even first-wave MB per shard-query at 6 GB/s by an affine solve per owner and state (verified by re-evaluation);
static CPU; the E56 one-second certificate; the standalone judge guard with one judge unavailable; then the 205-cell
bands only for rows whose static conditions pass. Inputs: the larger of the two cohorts' absolute median MB/request;
process CPU ratio = the higher cohort median (B = 1). Stress (reported, not primary): 30% cache, no judge transfer,
4.5 GB/s, double repair cost, combined.

## Forecasts (inclusive; `runs/phase28d/summary.json`)

| ID | Path | Unit | Interval | Status at registration |
|---|---|---|---|---|
| D01 | audit.semantic_mismatches | replies | [0, 0] | |
| D02 | measure.B.absolute_MB | MB/request | [2.9, 5.3] | |
| D03 | measure.C.read | C/B | [.68, 1.02] | |
| D04 | measure.R.read | R/B | [.45, .99] | |
| D05 | measure.R.p99 | R/B | [.90, 2.20] | |
| D06 | measure.D.cpu | paid D/B | [.67, .98] | |
| D07 | measure.D.read | D/B | [.62, .98] | |
| D08 | measure.F.read | F/B | [.50, .90] | |
| D09-D15 | P endpoints | | as directed | blocked (P not built) |
| D16 | capacity.primary.break_even_MB | 50 hosts, 121 misses/s | [1.85, 2.70] | |
| D17 | capacity.milestone.break_even_MB | 48 hosts, 91 misses/s | [2.45, 3.35] | |
| D18 | capacity.primary.B58_worst | GB/s, E58 larger cohort, 50 hosts, 121 misses/s | [8.0, 11.5] | |

D01 is scored only on complete timed cohorts with valid reference audits. States: held, missed, blocked, not_triggered.

## Limits

$0, standard free public ubuntu-latest; tonight at most one production job (campaign cap four) plus serial CI. Local: one
heavy group under `systemd-run --user --scope -p MemoryMax=5G`, ≤ 2 threads; scratch
`C:\Users\LENOVO\AppData\Local\Temp\se-28d-c757aea` < 3 GB (warn 2.5); D: ≥ 6 GB free (7.188 at kickoff); WSL virtual
disk unchanged (143,493,431,296 bytes); logged every 30 s. No dev/DL grades, no new corpus, no new model. Amendments are
dated, precede the measurement they affect and go to `runs/phase28d/attempts.json`.

## Amendment 28D-A1 (2026-12-29, after E65, before any replication is dispatched)

Independent replication of the only E65 survivor, D (CPU-only), against an exact B on a fresh standard runner, design and
gates in `docs/registry-28d-a1.json`: BD DB BD DB BD on measure 1,000, BD DB on load 2,000 (14 cells), same cells,
audits and accounting (`E65_REG=docs/registry-28d-a1.json`). Gates: paid CPU ≤ .85, reads ≤ 1.00, client p99 ≤ 1.10,
0 correctness violations on both cohorts, and lower paid CPU in ≥ 3/5 measure and 2/2 load blocks; the same median-ratio
gates must hold on both jobs. The worse cohort and the more conservative job enter E66. Job 2 of 4.

## Day 1 results (2026-12-29/30; sections above unchanged)

E65 (run 52583073108): 0 correctness violations over 150,000 replies; D is a CPU-only survivor (paid .805 / .816, reads
.918 / .904, p99 .952 / .796); no systems survivor (C reads .98 / .99, R p99 2.04 / 1.55, F load p99 1.37). E66: 100 q/s
on 50 hosts needs ≤ 2.377 MB/request (D 3.597), 75 q/s on 48 needs ≤ 3.098; D passes 58 q/s on 46+8 statically.
Forecasts D01-D08 and D16-D18 held; D09-D15 blocked. Details: `DECISION-REPORT-28D.md`, `runs/phase28d/summary.json`.
