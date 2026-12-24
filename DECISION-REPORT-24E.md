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
- **Quality at 100B:** the ladder's judged enrichment means slopes over 3M, 10M and 138M are descriptive, not a production extrapolation.
