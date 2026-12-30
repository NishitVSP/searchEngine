# DECISION REPORT 28F/28G · storage accounting, readahead and memory on job 4; exact admission study

- **Clock.** T0 2026-12-29 17:47:58 UTC; experiments end 2027-01-02 17:47:58 UTC; hard stop 2027-01-03 17:47:58 UTC.
- **Registration.** 28F at cb99cb9 (REGISTRY-28F.md, docs/registry-28f.json; sha256 51d6514a…), pushed before job 4
  and before any E70 output. Results batch 28G.
- **Jobs.** 4 of 4 used: 52583073108, 52684038337, 52690020082 and job 4
  [52797239322](https://github.com/NishitVSP/searchEngine/actions/runs/52797239322) (one dispatch, no rerun).
- **Spend.** $0. Labels: measured (runner), simulated (queue replay), analytical (static disk), projected (100B).

## Best verified result and the binding inequality

**Highest verified grid point (unchanged headline): 65 q/s on 50+12, $29,670.75 per 30 days, $176.11 per million
searches**, on the jobs-1–2 input (3.597 MB of reported cgroup reads per shard request); full 4,100-cell band, burst
test and judge guard pass. The cheaper verified point is **58 q/s on 46+8, $26,998.11**. Both are projections.

**New this round, one VM, unreplicated:** lowering the filesystem's automatic readahead from 128 KiB to 32 KiB cut
D's bottom-layer reads by 24% with identical replies, lower tail and higher throughput. On that input (2.937 MB, worst
of both memory caps) **75 q/s on 48+10 ($28,334.43) passes the static disk check: 5.69 GB/s against 6**.
The burst test, judge guard and the full 3,280-cell band then pass as well (worst p99 .746 s). 100 q/s still fails (needs
19.1% fewer bytes: 7.39 GB/s).

**What weakens the claim:** with a 10% RAM reserve per shard copy (2,615 MiB), D at the default 128 KiB reads 3.834 MB
and both verified points lose their disk margin (58: 6.02 GB/s; 65: 6.28 GB/s). Job 3's doubled bytes stay
unattributed. Every disk number assumes 6 GB/s per host; none of the 75/100 rows survives 4.5 GB/s.

## The 60 q/s handoff (28E ladder, registered at baf95da)

The band that was running at the 28E close-out finished in the same process after a laptop sleep: **60 q/s on 48+10
passes 3,280/3,280 cells** (16 states: judges 10 and 9 active, historical and matched, C0 healthy and lost 0/10/23;
the static worst loss is host 0, already named). Worst p99 .426 s, judge .134 s, utilization .615; 205 unique cells
per state; inputs equal A1. It is more expensive per search ($182.19 per million) than 58 on 46+8 or 65 on 50+12, so
it does not change the cheapest eligible row.

## Historical audit and RAM audit

- The old metric sums `rbytes` over every device record in the cell's cgroup `io.stat` (mark → after, server-side
  `e31::counters()`). No per-device record, `lsblk`, readahead or diskstats survived from jobs 1–3; only `df -h /`
  (`/dev/root` on jobs 1–2, `/dev/mapper/cow-root` on job 3). **Job 3's 2.07× cannot be attributed and is not halved.**
  From 28F on, the historical bytes are "the sum of reported cgroup device reads".
- Timed responses in jobs 1–3: 222,000 across all arms; **57,000 for D** (30,000 + 9,000 + 18,000); 30,000 rescored
  independently by `e58-audit` (9,000 of them D), the rest checked by matching full normalized wire digests.
- RAM (128,000,000,000 B per host, max copies ceil(953 / (H/2))): 2,906 MiB per copy is a no-reserve fit at 46 hosts
  (42 copies, 19,202,048 B left) and optimistic for a 10% reserve at 46, 48 and 50 hosts (2,615 / 2,746 / 2,817 MiB).
  Table in REGISTRY-28F.md; 128 GiB is a sensitivity only.

## E69 · job 4 (measured, one standard runner)

**Machine.** Intel Xeon Platinum 8370C, kernel 7.0 (Azure), 4 vCPU; the index filesystem is ext4 on a partition of
one disk (major 8), **plain: no device-mapper layer**; native readahead 128 KiB at start and end. Topology status ok.

**Calibration (valid).** Three aligned direct reads of a 256 MiB incompressible file: leaf (and guest) within 0.25%
of 268,435,456 bytes, ~550 operations each; the sequential mmap walk: leaf 1.0001× the file, leaf/guest 0.02%; idle
controls 0–8 KiB. Legacy/leaf = 1.000 in every probe. **On this VM the all-device sum equals the single physical
layer** (S04 held: 1.00); it does not explain job 3, whose stack was different and is gone.

**Readahead control.** `e69_ra.py` initialized on the one filesystem-facing gendisk; 64/128/256 sectors set and read
back in both units, native restored after every cell, on exit and in the `always()` step (final readback 256 sectors /
128 KiB). Branch: **controlled** (72 cells, 108,000 timed responses).

**Integrity.** 0 capture, audit or retry differences; no invalid cell; 18,000 responses rescored by `e58-audit`
(one capture per arm and cohort), 90,000 checked by full digests. Every cell settled at both boundaries; leaf and guest
agreed within 0.75% in every cell. Primary accounting valid.

| Within-block median (6 blocks) | Leaf reads | Paid CPU | Client p99 | Throughput | Blocks lower |
|---|---:|---:|---:|---:|---:|
| **D1/B1** 32 vs 128 KiB, 2,906 MiB — measure / load | **.759 / .759** | .954 / .947 | .792 / .760 | 1.326 / 1.323 | 6/6, 6/6 |
| **F1/E** 32 vs 128 KiB, 2,615 MiB | **.755 / .766** | .949 / .942 | .774 / .762 | 1.329 / 1.315 | 6/6, 6/6 |
| C/B1 64 vs 128 KiB (dose, diagnostic) | .869 / .866 | .962 / .976 | .920 / .871 | 1.155 / 1.157 | 6/6, 6/6 |
| E/B1 2,615 vs 2,906 MiB at 128 KiB | 1.071 / 1.066 | 1.025 / 1.030 | 1.071 / 1.049 | .934 / .934 | 0/6, 0/6 |
| F1/D1 2,615 vs 2,906 MiB at 32 KiB | 1.066 / 1.076 | 1.013 / 1.017 | 1.064 / 1.049 | .935 / .929 | 0/6, 0/6 |
| B1/A D vs B at 128 KiB (CPU diagnostic) | .901 / .902 | .752 / .741 | .951 / .944 | 1.114 / 1.110 | 6/6, 6/6 |

Absolute medians (MB per shard request, leaf): B 3.87 / 3.99; D at 128 KiB 3.53 / 3.60 (2,906) and 3.78 / 3.83
(2,615); D at 64 KiB 3.07 / 3.13; D at 32 KiB 2.68 / 2.73 (2,906) and 2.86 / 2.94 (2,615).

- **Primary joint gate passes** in all four cap × cohort comparisons (reads ≤ .86 with ≥ 4/6 lower, paid ≤ 1.03,
  p99 ≤ 1.10, throughput ≥ .95). Readahead was worth changing on this VM. It is one VM and stays unreplicated; no new
  default is made from it (registered rule).
- **Memory penalty is material:** both caps comparisons exceed 1.05 in leaf bytes in both cohorts (6.6–7.6% more
  reads at 2,615 MiB).
- **D's CPU advantage replicates a fourth time** (paid .75 / .74 of B at 128 KiB), now on Intel as well as AMD.
- **Dose:** 64 KiB sits between (reads .87); diagnostic only.

![job 4 ratios](runs/phase28f/fig4-job4-ratios.png)

## Fleet (analytical static stage; four named input scenarios, never averaged)

Process ratio .8372 in every scenario (the matched job-4 ratios .69–.71 are below the frozen floor). Reproduction of
the frozen 28E values: 3.0978426 MB at 75 and 2.3769787 MB at 100 (to 1e−5). Hottest index host GB/s at the upper
tick, worst single loss; pass = ≤ 6 GB/s and CPU < 1.

| Row | Bill / $ per M | Jobs 1–2 sum 3.597 | Job 3 sum 7.220 | Job 4 D 128 KiB (reserve) 3.834 | Job 4 D 32 KiB (reserve) 2.937 |
|---|---|---:|---:|---:|---:|
| 50 on 46+8 | $26,998.11 / 208.32 | 4.88 pass | 9.74 fail | 5.20 pass | 4.00 pass |
| 58 on 46+8 | $26,998.11 / 179.59 | 5.65 pass | 11.28 fail | **6.02 fail** (0.3%) | 4.63 pass |
| 60 on 48+10 | $28,334.43 / 182.19 | 5.58 pass | 11.13 fail | 5.94 pass | 4.57 pass |
| 65 on 50+12 | $29,670.75 / 176.11 | 5.89 pass | 11.76 fail | **6.28 fail** (4.5%) | 4.83 pass |
| 75 on 48+10 | $28,334.43 / 145.75 | 6.95 fail (13.9%) | 13.88 fail | 7.41 fail (19.2%) | **5.69 pass** |
| 100 on 50+12 | $29,670.75 / 114.47 | 9.03 fail (33.9%) | 18.01 fail | 9.61 fail (38.0%) | 7.39 fail (19.1%) |

Percentages are the read reductions required (not the amount over the cap). The 2,906 MiB-only inputs are 3.600 MB
(128 KiB) and 2.731 MB (32 KiB). Stress (static): only the 32 KiB scenario keeps 58, 60 and 65 through a 30% cache;
no row except 50 at 32 KiB survives 4.5 GB/s disks; doubled repair bytes keep the passing rows. The implied first-wave
read rate at the binding host is 120,000–275,000 reads/s on these inputs (from job 4's average request size); repair
and evidence IOPS are not measured. 6 GB/s and the IOPS budget are assumptions, not measurements.

![owner load](runs/phase28f/fig3-owner-load.png)

**Bands (at most two registered).** *Original-goal check, 50 q/s on 46+8* (registered at cb99cb9; no explicit 50 band existed): screens first
(E56 0/5 seeds in every state at both ticks; judge guard with 8 billed passes, max p99 154 ms), then the full band on
the A1 inputs: **4,100/4,100 cells** (20 states: 8 and 7 active judges, historical and matched, C0 healthy and lost
0/10/13/23), worst p99 .386 s, judge .170 s, utilization .540. **The original goal (50 average q/s, 100 per second at
peak, under $30,000 per 30 days for 100B pages) is met in projection at $26,998.11**, on the jobs-1–2 storage input.
*75 q/s on 48+10 on the 32 KiB scenario* (triggered by the joint primary pass; 100 was not eligible): screens first
(E56 0/5 seeds in every state at both ticks, late-parent bounds ≤ 220 against limits ≥ 1,604; judge guard with 10 billed
passes, max p99 171 ms), then the full band with process ratio .8372: **3,280/3,280 cells** (16 states; the static worst
loss is host 0, already named), worst p99 .746 s, judge .188 s, utilization .766. **The 75 q/s / $28,500 milestone is
met in projection at $28,334.43 ($145.75 per million), conditional on the single-VM, unreplicated 32 KiB readahead
input** (2.937 MB, worst of both memory caps). It is not a replicated configuration and not a deployment default.

## E70 · does exact admission stability reorder the head better? (training 1,600; no deployment credit)

Phase 1 (labels blocked by code; 3 minutes): roster and Tall union hashes, 292,761 T1 and 985,518,750 Tall vectors and
278,599 union entries reproduced; on the two previously enumerated queries every local-presence and global-inclusion
numerator equals streamed enumeration (616,227 vectors, 2,324 and 2,319 documents) and Σ A = 160 Z; 500 synthetic
cases (seed 70029) equal brute force; mutants (≤ for <, no owner test, no balance, merged identical actions) caught.
The four orderings were sealed write-once (sha256 5c3d80d7…) at 17:09:17 UTC before the labels process ran once.

| Arm | MRR@10 | − J | vs Global |
|---|---:|---:|---|
| J (logit) | .34142 (= E67 all-stay, exact) | | |
| Rank (logit − .25 × lexical rank) | **.34317** | +.00175 | Global − Rank −.00157 (p2.5 −.0042, p97.5 +.0010); 42 wins, 58 losses |
| Local (log M/Z) | .34158 | +.00016 | Global − Local +.00001 (1 query differs) |
| Global (log A/Z) | .34159 | +.00018 (p5 −.0010) | 12 wins, 9 losses vs J |

2.63% of head entries are ever displaced at the global cutoff; Global changes the ordered top ten against Local on 25
queries and moves the first positive against J on 34. **The continue rule fails** (Global − J < .0010, p5 < 0, no gain
over Local): the global admission feature is retired. The simple lexical-rank control did best on this reused training
set; it was a control, so it earns no claim beyond that.

**Contribution boundary.** Anytime ordering of document-ordered segments (Mackenzie, Petri and Moffat, arXiv
2104.08976), expected reranker performance under stochastic retrieval (Zamani et al., UMass CIIR report 1452: the PDF could not be
retrieved this round, so its exact title is unverified), deeper reranking eventually hurting (Jacob et al., *Drowning
in Documents*, arXiv 2411.11767), page-cache I/O cost models for disk-based learned indexes (Shi et al., arXiv
2606.21924) and compact learned-sparse indexes (Nardini et al., arXiv 2610.12300; both other index families, whose
numbers do not transfer) are prior work; the DP is a standard counting technique. What is added is a measured
null result for one specific exact feature under balanced one-step plan changes, with a control that subsumes it.

## Forecasts and ledger

24 registered: **20 held, 2 missed (both favourable), 2 not triggered**. S09 missed below (32 KiB p99 .79, forecast ≥ .95);
S16 missed above (75 fits static on the 32 KiB input, forecast 0). S05 (stacked) and S15 (native) not triggered.
Ledger 540 → **562 evaluated, 440 held, 122 missed**.

## Corrections to earlier statements (dated 2026-12-30)

- 28E: "58 q/s is the highest verified grid point" is scoped to 46+8; across fleets the highest is 65 on 50+12.
- 28E: "13.9% / 33.9%" are required read reductions (3.597 → 3.098 / 2.377 MB), not amounts above the cap.
- 28E: "physical reads" for jobs 1–3 means the sum of reported cgroup device reads (not a validated device layer).

## Accounting

`runs/phase28f/attempts.json`: job 4 dispatched once; the 60 band resumed after sleep; E70 phase 2's constant Q01
field replaced by the log-derived value in the summary; the 50 q/s band briefly started before its screens (stopped
within seconds, no result read, restarted in order); the layer verdict changed to a median of per-cell ratios before
any job-4 result was visible. Scratch ≤ 2.1 GB on C:; D: ≥ 6.69 GB free; no VHDX growth.
