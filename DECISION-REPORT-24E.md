# Decision report 24E: routing budget and judge depth on comparable evidence

Directive: [docs/astra-directive-2026-12-24e.md](docs/astra-directive-2026-12-24e.md). Registry: [E26.md](E26.md) and [docs/e26.json](docs/e26.json), committed in 6220315 before any measurement. The depth lock (224) was committed in b1d82e5, before any evaluation-set outcome.

## 1. Which claims changed after the equal-depth and cost audits?

| Claim (24D) | Old value | New value |
|---|---|---|
| Q+3 + depth 320 "within about 0.01 of the whole shard" on v2 | DL21 0.650 vs 0.660, DL22 0.495 vs 0.503 (against H/160) | **Retracted for DL22.** At equal depth, H/320 − Q+3/320 is DL22 **+0.0466 [+0.016, +0.081]** and DL21 +0.0135 [−0.008, +0.037] (e26v2, complete cohorts). The coverage bounds had already excluded parity (+0.031 to +0.057). |
| Additivity of budget and depth | implied by adding D7 and D8 | measured interaction: DL21 +0.0031 [−0.008, +0.016], DL22 −0.0015 [−0.009, +0.007]. Small and not significant; that does not prove independence. |
| v1 routing gain | "dev +0.0125" | dev1k only, on 14 shards (Q 0.3290). Full-dev results: §2. |
| Q+3 cost | "free at 50 q/s" | +36-39% shallow CPU, +28% reads, +34-47% p99. Free **only** at 50 q/s nominal, where storage sets the fleet. At 75 q/s the Q+3 premium is $6,607, at 100 q/s $8,076. |
| Capacity 76.3 / 59.4 q/s | "serves up to" | maximum average rates on **resized** fleets under $30k. The fixed 46+7 fleet carries **53.39** q/s (Q, Q+1, Q+2; judge-bound) and **50.04** q/s for Q+3 (view A, CPU-bound). |
| K = 320 per-shard CPU | +20% (assumed) | **+0% measured** on the shallow pass (Q+3 0.990×). Reply rows +27%, exact B0 +11%. |
| Depth-320 judge queue | 160-row tables with arrivals × 2 (proxy) | per-parent queue with two children, validated against E20 at 160. Measured chunk service: §4. |
| View B disk scenarios | the 24D grid changed only view A's disk | one explicit disk parameter through both views, with tests at 2/3/4/6 GB/s |
| Builder capacity | "~10,000 pages/s per AX102" | withdrawn. Shown as 2×/3×/4× sensitivity to the 1,472 pages/s runner control. |
| Ledger 24D | mixed counts in drafts | **37/52 held, 15 missed; cumulative 207/290** at the end of 24D. |

## 2. Q through Q+3 and H at each depth, on identical qids

All cells use exact global pools: merged local top 320 cut to each depth, complete cohorts, one judge backend per set. v1 uses 14 shards on the laptop GPU; v2 runs on CPU runners. 95% intervals come from 10,000 paired draws (seed 2406).

**v1 dev MRR@10** (cohorts: full 6,980 / dev1k / complement 5,980):

| Arm | 160 | 192 | 224 | 256 | 320 |
|---|---|---|---|---|---|
| Q | 0.3404 / 0.3290 / 0.3423 | 0.3432 | 0.3461 | 0.3471 | 0.3504 |
| Q+1 | 0.3455 / 0.3345 / 0.3474 | 0.3480 | 0.3508 | 0.3526 | 0.3557 |
| Q+2 | 0.3498 / 0.3403 / 0.3513 | 0.3522 | 0.3545 | 0.3567 | 0.3600 |
| Q+3 | 0.3520 / 0.3415 / 0.3537 | 0.3544 | 0.3572 | 0.3593 | 0.3625 |
| H | 0.3739 / 0.3624 / 0.3759 | 0.3786 | 0.3798 | 0.3825 | 0.3855 |

**nDCG@10 at 160 / 224 / 320:**

| Arm | DL19 | DL20 | DL21 | DL22 |
|---|---|---|---|---|
| Q | 0.6973 / 0.7054 / 0.7086 | 0.6478 / 0.6528 / 0.6642 | 0.6062 / 0.6175 / 0.6209 | 0.4643 / 0.4790 / 0.4905 |
| Q+1 | 0.7027 / 0.7075 / 0.7113 | 0.6573 / 0.6621 / 0.6717 | 0.6125 / 0.6233 / 0.6313 | 0.4632 / 0.4819 / 0.4928 |
| Q+2 | 0.7041 / 0.7079 / 0.7104 | 0.6634 / 0.6671 / 0.6739 | 0.6313 / 0.6389 / 0.6502 | 0.4609 / 0.4777 / 0.4883 |
| Q+3 | 0.7129 / 0.7148 / 0.7193 | 0.6660 / 0.6724 / 0.6793 | 0.6318 / 0.6415 / 0.6496 | 0.4669 / 0.4793 / 0.4916 |
| H | 0.7435 / 0.7454 / 0.7470 | 0.6968 / 0.7079 / 0.7133 | 0.6615 / 0.6607 / 0.6631 | 0.5027 / 0.5122 / 0.5382 |

**Prespecified contrasts:**

| Contrast | full dev | complement | DL19 | DL20 | DL21 | DL22 |
|---|---:|---:|---:|---:|---:|---:|
| Q+3/160 − Q/160 | **+0.0116** [+.0085, +.0149] | +0.0114 | +0.0155 | +0.0182 | +0.0256 | +0.0026 [−.012, +.016] |
| Q+3/320 − Q+3/160 | **+0.0106** [+.0079, +.0133] | +0.0108 | +0.0064 | +0.0134 | +0.0178 | **+0.0247** |
| Q+2/160 − Q+3/160 | −0.0022 [−.0040, −.0006] | −0.0024 | −0.0088 | −0.0025 | −0.0005 | −0.0059 |
| Q+1/160 − Q/160 | +0.0051 | +0.0050 | +0.0054 | +0.0095 | +0.0063 | −0.0011 |
| Interaction (Q+3 vs Q depth gains) | +0.0006 [−.0010, +.0022] | +0.0009 | −0.0048 | −0.0030 | +0.0031 | −0.0015 |
| **Own-ranker gap H/d − Q+3/d** at 160 / 224 / 320 | .0220 / .0226 / .0230 | .0221 / .0228 / .0225 | .0306 / .0306 / .0277 | .0308 / .0355 / .0340 | .0296 / .0191 / .0135 | .0358 / .0330 / **.0466** |

**Single-index layout**, the deployed control (Q / Q+3 / H at 160):

| Set | Q | Q+3 | H | Q+3 − Q |
|---|---:|---:|---:|---:|
| dev | 0.3274 | 0.3437 | 0.3739 | +0.0163 |
| DL19 | 0.7099 | 0.7427 | 0.7424 | +0.0328 |
| DL20 | 0.6250 | 0.6609 | 0.6963 | +0.0358 |

On that layout Q+3 reaches own-ranker parity on DL19.

**Scale check** (descriptive, judged-enriched ladder; slopes per decade over 3M, 10M and 138M):
- Q+3 − Q on DL21: +0.009 → +0.026, slope +0.0085;
- the 224-depth gain on DL22: +0.004 → +0.012, slope +0.0045;
- DL22's H − Q+3 gap at 160: +0.007 → +0.036, slope +0.018.

## 3. How did shallow CPU, reads, I/O, payload, repairs and p99 change with K?

These are E26a measurements on the merged 104.9M shard: three alternating repetitions at 2,946 MiB, plus one pass at 2,906 and 2,615 MiB.

| Metric (K320 / K160, paired median) | Q | Q+1 | Q+2 | Q+3 |
|---|---:|---:|---:|---:|
| Shallow CPU | 1.020 | 1.017 | 1.015 | **0.990** |
| Physical reads | 1.023 | 1.015 | 1.016 | 1.018 |
| Device read I/Os | 1.023 | 1.015 | 1.016 | 1.018 |
| p99 | 0.995 | 0.999 | 0.984 | 0.973 |
| Reply rows before aggregation | 1.261 | 1.264 | 1.267 | 1.270 |

**Per query:** shallow evaluated documents, certificates and the first 160 retained ids and scores are **identical on 1000/1000 queries** for every policy. At fixed m the m-heap sets the pruning threshold, and K only sizes the retained heap.

**At the 46-host cap and at 90% RAM**, Q+3's K320/K160 CPU is 0.981× and 0.989×.

**Repairs:**
- Exact B0 at K = 320 costs **+11%** (10.62 vs 9.56 ms), which repair replays would pay.
- The proven-shard count bound rises 40 → 56 → 64 → 80 (K 160/224/256/320; a count, not CPU).
- The randomized planner is exact at all four depths (10,000 cases each).

**I/O accounting:**
- On dm-on-NVMe runners io.stat reports 4 KiB I/Os, so 2.27 MB becomes 554 per query.
- On plain block devices I/Os merge to 35-39 KB, about 60-83 per query.
- I/O counts are layer-dependent and are not an IOPS capacity.

**How much of the assumed 20% was real:** none of it on the shallow pass. The real K-dependent costs are reply payload (+27%), exact replay (+11%) and the judge.

## 4. How many judge GPUs meet the parent-request queue check?

**What is measured and what is modelled:**
- **Measured:** chunk service on the laptop RTX 3050 (E16-opt, E13g inputs from a 320-row trace on the 105M shard), and the coordinator decode and selection at 320 rows (13.5 ms per request, about 0.042 ms per row; it scales linearly with depth).
- **Projected:** the GEX45 service (E16's method, with its three transfer assumptions).
- **Simulated:** the queue (python/e26_queue.py: two children 160 and d − 160, central FIFO or serial, E20's coordinator and transfer stages, 1,800 s, H2 c² = 4, one billed GPU down, seeds 7-11, every seed p99 < 250 ms, stable, offered utilization < 1).
- **Validation:** at depth 160 the queue reproduces E20 within about 1 ms per seed and within 2% in capacity. Children and a different partition give bit-identical logits.

**Billed GPUs for 60 peak parent misses/s** (50 average q/s at a 40% cache), better schedule (FIFO fan-out):

| Depth | full transfer | half | none |
|---|---:|---:|---:|
| 160 | **7** (62.7/s) | 8 | 9 |
| 224 | **10** (69.7/s) | 11 | 12 |
| 320 | **14** (65.6/s) | 15 | 17 |

Full tables are in runs/phase24e/service/parent-*.json.

**Every seed at the registered C4 cell** (320, full transfer, 60/s, 12 billed, FIFO): 331.9, 341.6, 343.0, 338.1, 332.6 ms. It is stable, and fails the 250 ms SLO, so 12 GPUs are not enough at depth 320.

**Not built:** the two-child E20 frame in Rust (generation, CRC, deadlines, retries) and a two-worker single-device replay. The queue models the parent semantics; the frame code is the next engineering step.

## 5. Which configuration at 50, 75 and 100 average q/s?

All prices are the fixed-model profile, with one physical fleet satisfying both cost views. Quality is measured against Q/160 on identical qids.

| Load | Nominal choice | Price (fleet) | Measured gain over Q/160 | Worst degradation | Under combined stress |
|---|---|---:|---|---|---|
| **50 q/s** | **Q+3/160** (promoted by §7.2) | **$26,697 (46+7)**, the same as Q | dev +0.0116, DL19 +0.0155, DL20 +0.0182, DL21 +0.0256, DL22 +0.0026 | DL22 interval reaches −0.012 | Q+1/160 at $28,768 (50+9; dev +0.0051). With 46 hosts as a hard limit, only Q/160 fits ($27,299, 46+9). |
| 50 q/s, quality option | Q+3/320 | $29,539 (48+14) | + dev +0.0106, DL21 +0.0178, DL22 +0.0247 over Q+3/160 | none observed | $36,616 (64+18) |
| **75 q/s** | **Q/160** (the only policy under $30k there) | $29,502 (52+9) | 0 | | $37,012 (70+12) |
| 75 q/s, quality | Q+1 / Q+3 at 160 | $31,704 / $36,109 | dev +0.0051 / +0.0116 | | |
| **100 q/s** | **Q/160** | $37,012 (70+12) | 0 | | $45,991 (92+15) |
| 100 q/s, quality | Q+3/160 | $45,088 (92+12) | dev +0.0116 | | |

**Fixed hardware (46+7, no resizing):**
- Q, Q+1 and Q+2 at 160 carry 53.39 average q/s; the judge binds in both views.
- Q+3/160 carries 50.04 in view A, where CPU binds.
- Depth 224 carries 33.2 and depth 320 carries 18.6.

**Resized fleets** (maximum average q/s under $30k, view A / B):

| Config | Max q/s |
|---|---:|
| Q/160 | 76.0 / 109.4 |
| Q+3/160 | 58.7 / 87.6 |
| Q+3/320 | 50.6 / 71.3 |

**Cost per million queries at 50 q/s:**

| Config | $/M |
|---|---:|
| Q/160 or Q+3/160 | $206 |
| Q+3/320 | $228 |

**What each increment of work buys** (v1 full dev, MRR@10):

| Step | Gain | Cost at 50 q/s |
|---|---:|---|
| Q → Q+1 | +0.0051 | free at 50 nominal; CPU ×1.11 (Q+1 7.20 against Q 6.49 ms) |
| Q+1 → Q+2 | +0.0043 | free; CPU ×1.12 |
| Q+2 → Q+3 | +0.0022 | free; CPU ×1.12 |
| Q+3: 160 → 320 judged | +0.0106 | +7 GPUs, +$2,842/month |

The H − Q+3 own-ranker gap is still 0.022-0.047 across the sets.

## 6. What is still unproven at web scale?

- **The 100B service is modelled.** Per-shard costs are measured on one 104.9M shard on 4-vCPU runners. The AX102 index host, the GEX45 judge and 953-way network fan-out are projections.
- **Not built:**
  - the Tier B instrumented live loop;
  - the two-child E20 frame implementation in Rust (the queue models it, and two-chunk scoring equals unsplit scoring per row);
  - spam and quality filtering;
  - near-duplicate removal;
  - online updates;
  - snippets;
  - some navigation fields.
- **Repairs at 953 shards:** exact and bounded in count, but the repair rate at real fan-out is a stress-simulation scenario only.
- **Quality at 100B:** the ladder's judged enrichment means slopes over 3M, 10M and 138M are descriptive, not a production extrapolation. DL22's gap to the whole shard grows with size (+0.007 → +0.036 at depth 160).
- **The 44-host layout** stays conditional.

**Next research question:** can a judge-depth increase be spent only where it matters? A per-query depth from a train2k-fitted cutoff on round-one scores could recover most of the 320 gain at the 224 bill. It must be tested against a fixed-224 control.

**Misses this round:** none of the 17 registered 24E forecasts missed (A1-A5, B1-B6, C1-C4: 17/17 held). Cumulative ledger: 224 held of 307.

**Stopped or retired:** E23b selection, E20b splitting, the 44-host promotion and the intermediate-depth (224) frontier slot, each by its own rule.

**Pending jobs:** none.

**Latest verified commit:** the 24E commit recorded in LEDGER.md rows 291-307. CI covers the cost tests (python/test_costs.py, including the 24E disk, rounding and depth regressions).

## Correction (24 Dec 2026, AUDIT-24F)

The tables above are kept as published. [AUDIT-24F.md](AUDIT-24F.md) reconciles them.

1. **§4's half and no-transfer cells were a transcription error.** The committed parent tables give 7/8/8 (160), 10/10/11 (224) and 14/15/16 (320) GPUs at 60 peak misses/s for full / half / no transfer. No price used the wrong cells.
2. **Depth 160 was priced on E20's queue tables, 224/320 on E26's.**
   - On E26 at every depth with direct boundaries, the 46+7 judge limit at 160 is 52.72 q/s at the crossing and 52.25 robust, not 53.39.
   - Q+3/160 still carries 50.04 q/s, CPU-bound.
3. **Direct all-seed tests at the decision rates** give:
   - 11 GPUs, not 12, for Q/160 at 100 q/s ($36,711), but not robustly. 12 is kept as the recommendation.
   - 23, not 22, for depth 320 at 100 q/s.
4. **Arms that certify 320 and judge 224** now pay 80 repairs at 10.62 ms, not 56 at 9.56 ms: +2 hosts at 75 and 100 q/s.
5. **No 50 q/s decision changes.** Q+3/160 at $26,697 (46+7), Q+3/320 at $29,539 (48+14) and Q+1/160 under stress at $28,768 (50+9) all stand.
