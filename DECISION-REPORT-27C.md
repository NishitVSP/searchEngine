# DECISION REPORT 27C: does better routing earn its place in the engine?

Round 27C (REGISTRY-27C.md, registered at 00e7740 before any measurement; inputs.sha sha256 095f4f4e…). Kickoff
2026-12-28 05:05:21 UTC (IST 10:35). Code measured at b7f2ed6 (runner run 52233019733); results are committed with this
report. Spend: $0 (two standard free runner jobs, the laptop, under 0.1 GPU-hours).

Labels used below: **measured** (a run on real data), **simulated** (the 25B trace replay), **analytical** (an owner
or placement model), **assumed** (a borrowed factor), **unverified** (not tested).

## One screen

- **I0 qualifies for the next stage; I3 does not; R3 stays deployed.**
  - I0 is the stable interval router (E48-I, 41 features) at the smaller Q budget.
  - On held-out data it beats today's route R3 (E21-Q+3, which visits more ranges):
    - dev MRR@10 **+.0114** (p2.5 +.0073);
    - DL19 nDCG@10 **+.0203**;
    - DL20 nDCG@10 **+.0275**.
  - On the 104.9M-page shard it costs **0.723×** R3's paid CPU and **0.772×** its physical reads (**measured**).
  - Against R0, the same-budget static route, it gains +.0230 on dev (p2.5 +.0183) for 1.033× the CPU.
  - All eight registered I0 economy inequalities pass.
  - I3 (the same router at Q+3) fails its price gate: on the 2,000-query load cohort its paid CPU is 1.0229 against
    1.020 and its Rust CPU 1.0238 against 1.020. It was therefore never judged on held-out data.
- **Where the gain comes from.**
  - On dev, I0 closes 52% of the R3 → whole-domain (H) gap (C: 38%), 66% on DL19 and 89% on DL20.
  - It adds value over the archived complement C: dev +.0030, p5 +.0002 > 0.
  - Most of the gain is also reached by the simpler witness router W0: dev +.0094 of I0's +.0114 over R3.
  - The interval counts add +.0020 over W0 (p2.5 +.0001).
  - I0 is still .0106 (dev) and .0103 (DL19) below H, so own-ranker parity (±.010) narrowly fails on those two sets.
- **Disk deadline (E56, analytical bound on the simulated release stream).** A necessary late-parent bound rules out a
  one-second p99 for C0 with one host lost:
  - at 75 Q in 3/5 seeds;
  - at 58 Q+3 in 2/5 seeds.
  - Every spread row is positive but inconclusive.
  - FIFO at 75 Q spread lost 0 gives a disk-only p99 of 2.90 s (median of five seeds).
- **Frontier (E57: analytical, plus one simulated band).** No billed machine is removed and the monthly bill is unchanged
  ($26,998.11 for 46+8).
  - I0's lower reads would move the 58 q/s C0 worst-loss owner from 6.11 to an estimated 4.80 GB/s, under the 6 GB/s limit.
  - The optional queue screen for I0 on 46+8 passes 40/40 center cells at 50 and 58 q/s.
  - The full 205-cell band also passes: 2,870/2,870 cells, seven states, both views.
  - Headroom only: no higher supported rate or lower bill is announced.
- **Ledger:** 467 evaluated (+30), 350 held (+26), 117 missed (+4: F08 below; F25, F26 and F27 above, because I0 gained
  more than forecast). F18 and F20-F24 were not triggered (I3 closed).

## 1 · Which arms qualified, and what stays deployed?

**I0 qualifies** (`runs/phase27c/e55-heldout.json`, `qualification_I0`; every check measured):

| I0 economy inequality | Result |
|---|---|
| E54 prices (paid, Rust ≤ .900; reads ≤ .950; p99 ≤ 1.10; ≥ 4/5 pairs ≤ .95; both cohorts) | measure .7228 / .7129 / .7718 / .8153, 5/5 pairs; load .7280 / .7184 / .7838 / .8618 |
| dev I0 − R3 ≥ −.002 | +.01139 |
| dev L = p2.5(I0 − R3) ≥ −.005 | +.00727 |
| DL19 I0 − R3 ≥ −.005 | +.02027 |
| DL20 I0 − R3 ≥ −.005 | +.02749 |
| dev positive-hit loss vs R3 ≤ .005 | −.0288 (a gain: .6852 vs .6564) |
| dev I0 − R0 ≥ +.005 | +.02305 |
| dev p2.5(I0 − R0) > 0 | +.01831 |

**I3 failed.** The exact failing inequalities (`runs/phase27c/e54-A.json`, measured on AMD EPYC 9V74):
- load cohort, mean of two pairs: paid CPU 1.02295 > 1.020 and Rust CPU 1.02379 > 1.020.
- Everything else passes: measure paid 1.0141 and Rust 1.0146 (≤ 1.020), reads 1.0033 / 1.0074 (≤ 1.020), p99 1.0185 /
  1.0151 (≤ 1.10), 5/5 measure pairs ≤ 1.05.
- Limits were not adjusted after timing. I3 and its diagnostic W3 stayed closed for t2kval, dev, DL19 and DL20.

**Deployed: unchanged.** The serving default is still R3, the frozen E21-Q+3 U route. The directive authorizes no
promotion this round; I0's qualification advances it to the next registered stage only (§7).

## 2 · Ties, budget rescoring, W and C

- **Stable ties (E53).** Recomputing the two rank columns over all n ranges, with ties ordered by range ID, changed every
  one of the 22,400 training rank vectors (747,488 of 1,432,359 rows).
  - The stable I3 selects a different domain from 27B's I3 on **958 of 22,400** shard-queries.
  - Out-of-fold G(I3) goes from .4738 (27B) to .4744.
  - A real Rust sign bug was found and fixed: an empty sum wrote −0.0 into column 28 (443 rows).
- **Budget rescoring at Q.** Rescoring with column 12 set to the realized Q size, instead of truncating the Q+3 scores:
  - changes 24,940 rows' scores, 1,163 shard-queries' range order and **111 shard-queries' selected domain**;
  - leaves training H coverage identical: .85096 both ways, difference 0.0 (F04). The 222 differing rows carry 32 H hits
    on each side.
- **How much of I's gain W also gets.**
  - Training out of fold: G(W3) .4515 vs G(I3) .4744 (I − W +.0229, p5 +.0174). At Q, G(W) .3815 vs G(I) .4042.
  - Held out at Q: W0 gets dev +.0094 over R3, 82% of I0's +.0114. I0 − W0 is +.0020 (p2.5 +.0001), DL19 −.0005,
    DL20 +.0044. The interval-attribution screen holds, narrowly.
- **C and H.**
  - I0 − C: dev +.0030 (p5 +.0002), DL19 +.0032, DL20 +.0154. The added-value screen holds.
  - R3 → H gap closed:

    | Arm | dev | DL19 | DL20 |
    |---|---:|---:|---:|
    | I0 | 52% | 66% | 89% |
    | W0 | 43% | 68% | 75% |
    | C | 38% | 56% | 39% |

  - Signed gap to H for I0: dev −.0106, DL19 −.0103, DL20 −.0033. Parity (≤ .010) holds only on DL20.

## 3 · Production pairs (E54, measured, 104,938,071-page shard, run 52233019733)

- Two standard free jobs, one per question; no third job, no rerun, no runner selection.
- Job A ran on AMD EPYC 9V74 and job B on Intel Xeon Platinum 8573C, so absolute milliseconds differ between jobs. Every
  gate is a within-job paired ratio.
- Cells: U path, 4 workers, m = 4, K = 160, `--floor`, 2,906 MiB cgroup, swap 0, dropped caches, cohorts of 1,000
  (measure) and 2,000 (load).
- These are **direct shard calls** (`se e31-bench`, the routed U engine with the learned route inside each request).
  Coordinator, network and judge are not included. The correctness check (`se e48-check`) exercises the **served reply**
  path: route, proof, certified prefix and every returned hit's score.

| Job A pair | ref Rust ms | I Rust ms | Rust ratio | paid ratio | ref read MB | I read MB | read ratio | ref p99 ms | I p99 ms | p99 ratio | retries ref / I |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| measure p1 (R3 vs I) | 9.921 | 9.873 | 0.9952 | 0.9954 | 3.776 | 3.860 | 1.0222 | 142.9 | 136.0 | 0.9516 | 5 / 0 |
| measure p2 (R3 vs I) | 9.840 | 9.984 | 1.0146 | 1.0141 | 3.777 | 3.781 | 1.0011 | 449.7 | 123.6 | 0.2750 | 5 / 0 |
| measure p3 (R3 vs I) | 9.763 | 9.921 | 1.0162 | 1.0155 | 3.779 | 3.792 | 1.0033 | 117.0 | 167.6 | 1.4326 | 5 / 0 |
| measure p4 (R3 vs I) | 9.856 | 9.986 | 1.0131 | 1.0126 | 3.759 | 3.789 | 1.0078 | 130.1 | 349.3 | 2.6853 | 5 / 0 |
| measure p5 (R3 vs I) | 9.666 | 10.032 | 1.0379 | 1.0364 | 3.905 | 3.783 | 0.9687 | 123.4 | 125.7 | 1.0185 | 5 / 0 |
| load p1 (R3 vs I) | 10.023 | 10.321 | 1.0298 | 1.0287 | 3.903 | 3.990 | 1.0223 | 151.6 | 162.6 | 1.0723 | 5 / 0 |
| load p2 (R3 vs I) | 10.152 | 10.333 | 1.0178 | 1.0172 | 3.960 | 3.931 | 0.9926 | 125.3 | 120.0 | 0.9579 | 5 / 0 |

Job A aggregate (median of five measure pairs; mean of two load pairs): measure paid 1.0141, Rust 1.0146, reads 1.0033, p99 1.0185, throughput 0.9850; load paid 1.0229, Rust 1.0238, reads 1.0074, p99 1.0151. Common CPU (policy thread mean + stem analysis): measure 0.3925 ms, load 0.3691 ms.
Correctness (1000 requests, untimed): clean True; route fast 0.1119 ms wall vs reference 3.3966 ms; 40,673 hits re-scored inside the exact top 160 and 46,505 outside; 2,704 certified-prefix hits; 4,335 long lists classified; route changed the domain on 982 of 1,000 requests.

| Job B pair | ref Rust ms | I Rust ms | Rust ratio | paid ratio | ref read MB | I read MB | read ratio | ref p99 ms | I p99 ms | p99 ratio | retries ref / I |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| measure p1 (R3 vs I) | 12.689 | 9.056 | 0.7137 | 0.7236 | 3.783 | 2.920 | 0.7718 | 191.6 | 156.2 | 0.8153 | 5 / 0 |
| measure p2 (R3 vs I) | 12.890 | 9.078 | 0.7043 | 0.7144 | 3.786 | 2.917 | 0.7705 | 194.6 | 154.0 | 0.7912 | 5 / 0 |
| measure p3 (R3 vs I) | 12.716 | 9.039 | 0.7109 | 0.7208 | 3.786 | 3.062 | 0.8089 | 192.4 | 162.6 | 0.8452 | 5 / 0 |
| measure p4 (R3 vs I) | 12.776 | 9.109 | 0.7129 | 0.7228 | 3.793 | 3.064 | 0.8077 | 191.4 | 166.0 | 0.8671 | 5 / 0 |
| measure p5 (R3 vs I) | 12.743 | 9.139 | 0.7172 | 0.7269 | 3.915 | 2.914 | 0.7443 | 197.5 | 158.8 | 0.8043 | 5 / 0 |
| load p1 (R3 vs I) | 13.206 | 9.342 | 0.7074 | 0.7172 | 3.904 | 3.061 | 0.7841 | 199.4 | 171.9 | 0.8622 | 5 / 0 |
| load p2 (R3 vs I) | 12.766 | 9.312 | 0.7294 | 0.7388 | 3.876 | 3.037 | 0.7835 | 199.4 | 171.7 | 0.8615 | 5 / 0 |
| diag measure p1 (R0 vs I0) | 8.621 | 8.916 | 1.0342 | 1.0325 | 3.076 | 3.060 | 0.9950 | 170.5 | 165.7 | 0.9719 | 9 / 0 |
| diag measure p2 (R0 vs I0) | 8.604 | 8.903 | 1.0347 | 1.0330 | 3.071 | 3.060 | 0.9965 | 171.1 | 166.7 | 0.9745 | 9 / 0 |
| diag load p1 (R0 vs I0) | 8.900 | 9.232 | 1.0373 | 1.0355 | 3.053 | 3.084 | 1.0101 | 171.2 | 172.3 | 1.0062 | 13 / 0 |
| diag load p2 (R0 vs I0) | 8.957 | 9.435 | 1.0533 | 1.0507 | 3.079 | 3.102 | 1.0073 | 170.7 | 170.9 | 1.0011 | 13 / 0 |

Job B aggregate (median of five measure pairs; mean of two load pairs): measure paid 0.7228, Rust 0.7129, reads 0.7718, p99 0.8153, throughput 1.2958; load paid 0.7280, Rust 0.7184, reads 0.7838, p99 0.8618. Common CPU (policy thread mean + stem analysis): measure 0.4547 ms, load 0.4571 ms.
Correctness (1000 requests, untimed): clean True; route fast 0.1328 ms wall vs reference 0.9441 ms; 40,385 hits re-scored inside the exact top 160 and 43,189 outside; 2,707 certified-prefix hits; 4,335 long lists classified; route changed the domain on 921 of 1,000 requests.
Native Q tax I0/R0 (two diagnostic measure pairs): paid 1.0327; reads 0.9957.

- **Retries.** Local retries on the same requests: R3 5 per 1,000, I3 and I0 0, R0 9 per 1,000 (measure) and 13 per
  2,000 (load). These are local re-runs on this shard. Global repair demand across 953 shards is not measured here.
- **Router counters.** 2 × requests (warm + timed) router calls in every I cell; 0 empty routes. Fallback lists:
  1 of 2,000 calls (0.05%, limit 1%).
- **Sidecar overhead (measured, job A prep).**
  - 74,967,680 bytes (0.7144 B/page) plus an 813-byte manifest.
  - Built in 281 s wall (144 s CPU) at 15.1 GB peak RSS.
  - Model file 90,998 bytes.
  - The champion manifest verified on load.
- **Proof coverage.** 0 unproven first or final waves and 0 bypasses in every cell.
- **Route time.** The optimized route step takes **0.112 ms** (A) and **0.133 ms** (B) wall on 1,000 requests, vs
  3.40 / 0.94 ms for the reference path. Both are under the 0.164 ms flag; forecast F08 (.130-.350) missed below.

## 4 · Quality on every split (MiniLM-L6 fbf9045, fp32, E13g 240-token assembly)

| Split (queries) | Metric | R3 | C | H | R0 | I0 | W0 | I0 − R3 [p2.5, p97.5] | I0 − R0 [p2.5, p97.5] |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| Train (1,600) | MRR@10 | .33561 | .34170 | .35495 | .31903 | .34142 | .33734 | +.0058 [−.0020, +.0135] | +.0224 [+.0131, +.0318] |
| t2kval (400) | MRR@10 | .31351 | .32744 | .33578 | .30626 | .32673 | .31969 | +.0132 [−.0023, +.0300] | +.0205 [+.0036, +.0390] |
| Dev (6,980) | MRR@10 | .35199 | .36039 | .37394 | .34033 | .36338 | .36137 | +.0114 [+.0073, +.0155] | +.0230 [+.0183, +.0278] |
| DL19 (43) | nDCG@10 | .71285 | .72992 | .74346 | .69734 | .73312 | .73360 | +.0203 [−.0017, +.0471] | +.0358 [+.0097, +.0686] |
| DL20 (54) | nDCG@10 | .66596 | .67803 | .69678 | .64781 | .69345 | .68903 | +.0275 [+.0061, +.0537] | +.0456 [+.0170, +.0809] |

- **Bootstrap.**
  - Training: xorshift32 seed 48051.
  - Held out: NumPy PCG64 seeds 55001-55004; 20,000 whole-query draws in blocks of 64; nearest-rank percentiles.
  - DL intervals are reported for orientation only; the DL rules are point screens.
- **Wins / ties / losses, I0 vs R3:** dev 378 / 6,236 / 366, DL19 9 / 27 / 7, DL20 17 / 30 / 7.
- **Positive-hit rate at 160 (dev):** R3 .6564, C .6755, H .7155, R0 .6305, I0 .6852, W0 .6832.
- **Macro recall@160 (dev, per-query mean):** R3 .6476, I0 .6767, H .7068. 26A's .641 is the pooled definition.
- **judged@10 (dev):** R3 .0584, I0 .0608.
- **H coverage of I0 at depth 1 / 10 / 40 / 80 / 160 (dev):** .940 / .918 / .889 / .869 / .846. R3: .886 / .862 / .835 /
  .818 / .800.
- **New positives relative to R3 (dev):** I0 329 inside H and 25 beyond H; W0 304 / 28; C 186 / 4.
- **Controls reproduce.** R3, C and H reproduce 26A's unrounded means to 1e−10 on t2kval, dev, DL19 and DL20, with
  identical archived lists.
- **Judge cache validation.**
  - Each held-out set's first min(100, N) R3 lists were rescored fresh with no cache: max |Δlogit| 1.8e−5 (dev), every
    top ten identical.
  - New pairs scored: t2kval 7,918, dev 145,985, DL19 725, DL20 1,148, at batch 32, no OOM, peak 204 MB of GPU memory.
- **Exposure history.**
  - The training 1,600 fitted the models (27B, refit here).
  - t2kval 400 is the earlier locked screen, reused, so it is not new evidence of a gain.
  - Dev, DL19 and DL20 controls were evaluated in 24E and 26A. **I0 and W0 had never been run on them.**
  - The dev/DL lists and logits were hashed and committed (14daa4b) before any judgment was read, and evaluated once
    (eaebbdf).
- **Closed arms.** I3 and W3, by the job A price gate (§1).

## 5 · Does the disk bound rule out a one-second p99? (E56, analytical bound on the simulated release stream)

- **Inputs.** The release stream of E49: queue25a arrivals, E31 repairs, E34 schedules, E24 placement, served f, keyed
  repair MB, E51 evidence at 3.327 kB per page, 46 hosts, 40% cache, 6 GB/s per host.
- **Test.** The necessary late-parent lower bound D is computed over disjoint windows (widths 0.5-30 s, 0.5 s
  boundaries, maximum over hosts). A p99 ≤ 1 s is ruled out when D > N − ceil(.99 N).
- **Results.**

  | Row | Parents N | Limit | D over 5 seeds (fraction of N) | Rules out |
  |---|---:|---:|---|---:|
  | 75 Q C0 lost 0 | 160,436 | 1,604 | 1,407-2,139 (.0088-.0132) | **3/5** |
  | 58 Q+3 C0 lost 0 | 124,066 | 1,240 | 950-1,485 (.0077-.0118) | **2/5** |
  | 58 Q+3 spread lost 0/10/23 | 124,066 | 1,240 | 279-592 | 0/5, inconclusive |
  | 75 Q spread lost 0/10/23 | 160,436 | 1,604 | 440-723 | 0/5, inconclusive |
  | 75 Q C0 healthy | 160,436 | 1,604 | 309-512 | 0/5, inconclusive |
  | 58 Q+3 C0 healthy | 124,066 | 1,240 | 197-438 | 0/5, inconclusive |
  | 50 Q+3 (all states) | 106,913 | 1,069 | 0-5 | 0/5 |

- **Example window.** For 75 Q C0 lost 0, seed 49101, 38 disjoint windows are selected, e.g. 7.5-37.5 s on host 27 and
  141-171 s on host 23. The hottest host averages 6.06 GB/s.
- **FIFO sensitivity (simulated).** 75 Q spread lost 0 gives a disk-only p99 of 2.63-3.46 s (median 2.90 s), with 23-45%
  of parents late. A one-second deadline on that row is not met by FIFO, and the certificate cannot rule it out either.
- **Spread's contact cost stays visible.** 27B's spread remedy failed its contact gate (+21-22% first-wave contacts per
  parent, limit 15%). Nothing here changes that.

## 6 · Did anything remove a machine, buy headroom or expose a bottleneck? (E57)

**Prices (historical SKUs, vintage fixed, reproduced to the cent; analytical):**
- 46+8 $26,998.11: $208.32 per million searches at 50 q/s, $179.59 at 58 (the 58 figure assumes the conditional spread
  scenario).
- 46+9 $27,299.19.
- Stress 50+10 $29,068.59 (50 q/s, 50 servers, ten billed judges).
- 100 Q 60+12 $33,341.55.
- q/s per $1,000: 1.85 (50 on 46+8), 2.15 (58 on 46+8), 2.75 (75 Q on 46+9), 3.00 (100 Q on 60+12).
- **Monthly savings: $0. Fleet counts are unchanged.**

**Storage (analytical, E24 placement).**
- Charging the sidecar on each lexical copy (0.714 B/page, 142.9 GB for two copies at 100B pages) raises the fullest of
  46 hosts from 2.7736 to 2.7768 TB (96.75% of usable), still feasible.
- The 90,998-byte model and the 813-byte manifest are negligible.
- Startup reads one 75 MB sidecar per shard. Recovery rebuilds it in 281 s per shard (measured on the runner).

**CPU (analytical, static hottest-owner first-wave utilization).**
- The measured Rust ratio is inserted on the arm term only. Policy and analysis are kept apart. No whole-bill scaling.
- Utilization for C0 with the worst single loss at λ + 1:

| Row | View | R3 | I0 | I0 +10% adverse |
|---|---|---:|---:|---:|
| 50 q/s, 40% cache | historical | .541 | .391 | .428 |
| 58 q/s, 40% | historical | .626 | .452 | .495 |
| 60 q/s, 40% | historical | .648 | .467 | .512 |
| 50 q/s, 30% | historical | .630 | .455 | .498 |
| 58 q/s, 40% | matched | .563 | .407 | .445 |
| 58 q/s, 40% | conservative (policy + analysis unscaled) | .571 | .415 | .453 |

**Disk (analytical, E49 owner model + E51 evidence; read estimates are labeled).**
- Until a served I0 path exists, I0's first-wave bytes are **estimated**:
  - served R3 × measured I0/R3 direct ratio = 3.002 MB (F34);
  - served R0 × native I0/R0 = 3.047 MB.
- The worse estimate (3.047) is priced, plus a 10% adverse case (3.352). Repairs stay at the original matched policy,
  with a 2× keyed-repair stress shown alongside.
- Hottest owner, C0 worst single loss, at λ + 1:

| q/s, cache | R3 served (3.89 MB) | I0 worse estimate | +10% adverse | 2× keyed repair (worse) | Break-even MB (ratio to R3 served) |
|---|---:|---:|---:|---:|---:|
| 50, 40% | 5.28 GB/s | 4.15 | 4.55 | 4.20 | 4.43 (1.139) |
| 58, 40% | **6.11** | 4.80 | 5.27 | 4.86 | 3.82 (0.982) |
| 60, 40% | **6.32** | 4.96 | 5.45 | 5.03 | 3.69 (0.950) |
| 50, 30% | **6.14** | 4.83 | 5.30 | 4.89 | 3.80 (0.977) |
| 75 Q, 40% (R0 → I0 at Q) | **6.19** (R0) | 6.16 | — | 6.22 | 2.97 (0.970) |

**What this means (analytical, conditional).**
- I0 moves the C0 worst-loss rows at 58 and 60 q/s and at 30% cache under 6 GB/s without the spread schedule.
- The next binding resource on those rows is the hottest-owner disk at about 4.8-5.5 GB/s, then the judges.
- At 75 Q the I0 route reads as much as R0 (ratio .996), so it does **not** fix the 75 Q disk row.
- **The judge count is not lowered.** The route changes which shards are visited, not the 160 candidates each query sends
  to the judge. With 8 billed judges, one unavailable leaves 7 serving.
- Still unverified: served I0 bytes, the network, storage on the target SKU, repair demand under I0, and the CPU transfer
  factor.

**Queue screen and band (simulated, 25B traces, E49 routines).**
- Only the declared first-wave input changes: the U3 arm term × 0.7129, job B's median measured Rust ratio. Config
  sha256 5b71aa73….
- The center screen at 46+8, C0, losses 0/10/23, historical view, passes 40/40. At 58 q/s lost 0: mean p99 353 ms,
  judge p99 200 ms, host utilization .540. 27B's R3 at 58 q/s healthy was 614 ms.
- F35 = 5/5 and F36 = 5/5 (held).

| Band state (58 q/s, 46+8, ±1 miss/s × 5 seeds) | Historical: pass, mean / worst p99 ms, util | Matched: pass, mean / worst p99 ms, util | First-wave contacts |
|---|---|---|---:|
| healthy C0 | 205/205, 324 / 339, 0.523 | 205/205, 272 / 282, 0.462 | 23.00 |
| lost 0 C0 | 205/205, 351 / 370, 0.546 | 205/205, 294 / 312, 0.482 | 34.00 |
| lost 10 C0 | 205/205, 352 / 372, 0.546 | 205/205, 295 / 311, 0.482 | 34.00 |
| lost 23 C0 | 205/205, 353 / 375, 0.548 | 205/205, 296 / 312, 0.483 | 34.00 |
| lost 0 spread | 205/205, 355 / 374, 0.528 | 205/205, 298 / 313, 0.466 | 41.20 |
| lost 10 spread | 205/205, 355 / 374, 0.528 | 205/205, 300 / 314, 0.466 | 41.30 |
| lost 23 spread | 205/205, 355 / 373, 0.528 | 205/205, 299 / 312, 0.466 | 41.49 |

- **The full band passes:** 2,870/2,870 simulated cells. Config sha256 fad0b3f6…; traces sha256 43b7fa68….
  - 27B's comparable R3 band (58 q/s 46+8 with spread under a loss) also passed 205/205, so the band does not separate
    I0 from R3 on the CPU and judge queue.
  - What I0 adds is the disk margin in the table above: C0 fits 6 GB/s without spread, under the read estimate.
- **The spread contact cost is unchanged:** 41.2-41.5 vs 34.0 first-wave contacts per parent (+21-22%), above the 15%
  remedy limit.
- Still conditional: it is a simulation on 25B traces with an estimated read input, not a supported capacity.

## 7 · The one next experiment

**Recommendation.** Register I0 for a production-path stage at equal judge depth: the exact chosen implementation
(stable 41-feature model I-full fnv 7f75aef7eec26979, fast exact router) **under real served routing**. That means
measuring served I0 first-wave bytes and CPU in the coordinator path, with the 953-shard keyed repair demand matched
under I0, and one judge unavailable. Follow it with an independent v2 transfer test of the same frozen model.

**Why this one.** Every frontier gain above rests on two borrowed numbers:
- I0's served bytes, estimated from direct-call ratios;
- the CPU transfer factor to the target server.

Measuring served bytes is the single assumption that would most change the conclusion. If served I0 reads exceed
0.982 × R3 served at 58 q/s, the disk headroom disappears.

I have not started this follow-up.

## 8 · Forecasts, ledger and accounting

**Forecasts (36 registered at 00e7740).** 26 held and 4 missed; 6 were not triggered.

| Status | Forecasts |
|---|---|
| Held | F01 .4744, F02 +.0229, F03 .8510, F04 0.0, F05 +.0124, F06 +.0058, F07 +.0019, F09 1.0141, F10 1.0033, F11 1.0185, F12 .7228, F13 .7718, F14 .8153, F15 1.0327, F16 +.0742, F17 +.0195, F19 +.0132, F28 +.0230, F29 +.0020, F30 5/5, F31 0/5, F32 0/5, F33 2.90 s, F34 3.002 MB, F35 5/5, F36 5/5 |
| Missed | F08 .1119 ms (below .130); F25 dev +.0114 (above +.008); F26 DL19 +.0203 (above +.020); F27 DL20 +.0275 (above +.021) |
| Not triggered | F18, F20-F24 (I3 closed by its price gate) |

- Excluding F34 (correlated with F13), 25 of 29 held.
- **Ledger:** before, 437 evaluated / 324 held / 113 missed; now **467 / 350 / 117** (rows 438-467).

**Accounting.**
- Elapsed: kickoff 05:05 UTC to handoff about 10:20 UTC (T+5:15); the last experiment (the E57 band) started at 08:16 and ended at 10:07.
- Runner jobs: 2 standard free jobs, 87 min (A) and 107 min (B), 194 of 510 reserved minutes.
- Peak RAM: 15.1 GB on the runner's sidecar build. Laptop processes ran under a 5 GiB cap; the replay pool used 481 MB.
- Peak GPU memory 204 MB.
- Disk: minimum D: free 6.70 GB (the stop line was 6.451); WSL virtual disk unchanged at 133.64 GB; C: scratch peaked
  near 1.3 GB (cap 3.0).
- **$0 spent.**
- Workflow: [run 52233019733](https://github.com/NishitVSP/searchEngine/actions/runs/52233019733).
- Active jobs at handoff: none.
- Protocol deviations, temporal overlaps and failed attempts are in `runs/phase27c/attempts.json`:
  - the −0.0 sign fix;
  - one unrepresented dev query;
  - the E40 cache-merge rule;
  - a short reporting script that ran while the band simulation used two cores.

**One command per headline:**

| Headline | Command that would falsify it |
|---|---|
| I0 qualifies, I3 fails prices | `python3 python/test_e27c.py` (recomputes both price gates from the pair cells and the eight I0 inequalities) |
| Held-out gains and their intervals | `python3 scripts/reproduce_27c.py --replay` (PCG64 bootstrap from the anonymized per-query rows) |
| Controls reproduce 26A | `python3 scripts/reproduce_27c.py --check` (verify.py claims and the 27C aggregates) |
| Production correctness | `se e48-check` in `scripts/e54-runner.sh check` on the shard (runner) |
| E56 certificate | `python3 python/e56_disk.py run OUT --rows all` (deterministic from the committed 25B trace) |
| E57 frontier | `python3 python/e57_frontier.py OUT runs/phase27c/e54-A.json runs/phase27c/e54-B.json` |
| Queue screen and band | `python3 python/e57_screen.py OUTDIR [--band]` (WSL) |
