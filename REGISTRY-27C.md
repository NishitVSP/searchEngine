# REGISTRY-27C: does better routing earn its place in the engine?

Registered 2026-12-28 05:25 UTC (IST 10:55) before any 27C measurement. Kickoff T0 = 2026-12-28 05:05:21 UTC (IST 10:35).
Milestones: registration T+0:25, model and tested code T+2:15, dispatch T+2:30 (07:35 UTC), timing and E56 T+5:00, judgment
and accounting T+6:50 (11:55 UTC, no new experiment after it), last 70 minutes for verification, commits, CI and handoff;
window end 13:05 UTC.

Anchors: 27B at 9ec892e (registration 5e69b62). `scripts/reproduce_27b.py --check` reproduces 88 checks at kickoff;
ledger 437 evaluated = 324 held + 113 missed. No earlier registration, outcome or predictor file is edited. Input
fingerprints: `runs/phase27c/inputs.sha` (457 lines; sha256 of the committed file is printed in the registration commit
message and in docs/registry-27c.json). The serving default stays U at Q+3/160; nothing in 27C changes it.

## Arms

| Arm | Realized budget | Order |
|---|---|---|
| R3 | E21-Q+3 (budget = E21-Q + 3, the archived convention) | frozen U route |
| I3 | exactly R3's realized size on every shard-query | stable E48-I (full refit for held-out sets, out-of-fold for training) |
| R0 | E21-Q | frozen U route |
| I0 | exactly R0's realized size | the same stable I model, column 12 (realized size / n) recomputed at Q |
| W3, W0 | matched to I3, I0 | stable 29-feature E48 Witness |
| C | archived 26A complement (8 per shard, 64 global) | existing C |
| H | all ranges, 14-way layout, top 160 | existing H |

All judged arms use the 26A MiniLM-L6 fbf9045 fp32 E13g 240-token pipeline. Priority: I0.

## Split exposure (declared before any new outcome)

- Model fitting: the training 1,600 (t2ktrain) only. Folds: the 27B five groups of 320 (digest 44583e84...f3).
- t2kval 400: the historically used locked screen (26A, 27A); opened only after E53/E54 eligibility (E55 step 1).
- dev 6,980 / DL19 43 / DL20 54: historical results exist for older methods; held out from this fit; sealed until E55
  step 2. Their judgments and any new dev/DL retrieval-quality outcome stay unread until then.
- Timing cohorts on the runners are MS MARCO dev/small queries (measure = the first 1,000, load = 2,000 from
  positions 2,000-4,000 plus fills): they overlap dev text and IDs by construction (counts recorded in
  runs/phase27c/exposure.json). No judgment is read on the runners; nothing is optimized on a timing query.

## E53: one stable, transferable model

- Stable features: columns 1 and 3 (the router's rank of ub and of mass) recomputed on all n ranges with ties by range
  ID (`stable11` of the directive), before removing ub = 0 rows; every other column unchanged; column 12 = realized
  size / n from `frozen_domain(ub, route, raw budget).len()` at the arm's budget (zero budget = unbounded).
- Inputs: t2ktrain.tsv, per-shard q.route, q.feat.jsonl, budgets-q3.tsv, budgets-E21-Q.tsv, E40 records, the 27B
  feature exports (fnv64 checked against runs/phase27b/e48-export-headers.jsonl, else regenerated one shard at a time).
- Fits: M (cols 0-12), W (0-28), I (0-40) at Q+3 with the unchanged 27B PARAMS (LightGBM 4.7.0, Poisson, 48 rounds,
  seed 48011, depth 5, 15 leaves, lr .075, deterministic col-wise, 2 threads); one model per fold reused at both
  budgets; one full-training I and one full-training W, frozen (sha256 in runs/phase27c/e53-manifest.json) before any
  production comparison or held-out scoring.
- Reproduction (blocking): 1,600 queries, 22,400 shard-queries, 1,432,359 eligible rows, 256,000 H slots, missing
  47,252 (R3) and 64,034 (R0), visits 322,971 / 255,792, 4,300,800 local containment tests.
- Screens per budget (G = Σ(overlap(I) − overlap(R native)) / Σ(|H| − overlap(R native)); 20,000 grouped draws,
  xorshift32 seed 48051): G ≥ .300, p5 > 0, ≥ 4/5 positive folds, fallback ≤ 1%, global top-10 and local top-1
  coverage loss ≤ .002 vs the native R; I0 additionally exceeds R3's overall H coverage by ≥ .010 with p5 > 0.
- Mechanism (attribution only): G(I) − G(M) ≥ .030 and G(I) − G(W) ≥ .015, paired p5 > 0.
- Training retrieval (before any t2kval judgment): Rust e40v1 replay of the out-of-fold orders at each budget with the
  overlap identity on every query; I3: ≥ +10 net positive-bearing queries over R3 and ≥ C's count, MRR gain ≥ .006 over
  R3 with p5 > 0 and ≥ .001 over C with p5 ≥ −.001; I0: positive-bearing count ≥ R3's and MRR − R3 ≥ −.003.
- Parity: Python stable matrix = Rust reconstruction (1,600 × shard 0, both budgets) exactly (≤ 1 f32 ULP only for
  platform log rounding with no branch, score or order change); raw LightGBM vs `se e48-predict` |Δ| ≤ 1e−10 and
  identical permutations; fast extractor = stable reference on every summary, count, margin, row, score and order.

## E53 fast exact path

Streaming per-range summary (one pass over sorted (doc, term, impact) rows; scalar L, covered caps, distinct terms, top
two contributions; ≤ 16 unused IDs at S), bounded sorted arrays of 16 packed keys ((u32::MAX − score) << 32 | doc),
shared outside competitors (best 32 tagged keys from per-range heads, 64-bit owner masks; unmarked ranges reuse the
common first 16), counts and margins exactly as the reference. A reference/fast comparison harness and property tests
against the directive's oracle; frozen by commit hash before dispatch; no switch after timing data.

## E54: two production measurements (104,938,071-page Stage 5 shard, run 51557419962 parts)

- Job A: I3 vs R3. Job B: I0 vs R3, plus R0/I0 diagnostic pairs (two on measure, two on load) after the primary
  checkpoints. Each job ≤ min(255 min, time to T+6:45); total ≤ 510 runner minutes; no third job, no rerun.
- One 1,000-query correctness check per job (budget 75 min): independent decoder vs stable reference vs fast extractor
  (fallback codes, summaries, counts, 41-column rows, raw scores, domain order and size vs the native R); E17 proof,
  certified prefix and an independently recomputed score for every returned hit (in and out of the exact top 160);
  web top-1/4/16 coverage of R3, R0 and the I route on the first 256; long-list classification vs the sidecar.
- Cells: U, 4 workers, m = 4, K = 160, --floor, 2,906 MiB, fresh cgroup, swap 0, dropped caches, measure 1,000 and load
  2,000, five measure pairs RI IR RI IR RI and two load pairs RI IR. Metrics: rust_ms, paid_ms = rust + common
  (policy thread mean + stem analysis), read_MB, p99, throughput; ratios I/R per pair, median of five (measure), mean of
  two (load).
- Price gates (both cohorts): I3/R3 paid and Rust CPU ≤ 1.020, reads ≤ 1.020, p99 ≤ 1.10, ≥ 4/5 pairs with both CPU
  ≤ 1.05; I0/R3 paid and Rust CPU ≤ 0.900, reads ≤ 0.950, p99 ≤ 1.10, ≥ 4/5 pairs ≤ 0.95; zero unproved, bypass, invalid,
  wrong size or score, OOM, swap; fallback ≤ 1%. Missing, negative or double-zero counters invalidate.

## E55: judged opening (survivors only)

Eligibility JSON committed before t2kval. t2kval 400: I3 forward at ΔMRR ≥ 0 vs R3 and ≥ −.015 vs C; I0 at ≥ −.010 vs
R3 and ≥ 0 vs R0; each loses ≤ .010 positive-hit rate vs R3. Then dev, DL19, DL20 once, lists frozen before reading
any aggregate. Bootstrap: 20,000 whole-query draws, numpy PCG64 seeds 55001-55004 (val, dev, DL19, DL20), blocks of
64, nearest-rank p2.5/p5/p95/p97.5; L = p2.5 for the dev decisions. Qualification:
- I3: prices pass; dev gain over R3 ≥ +.005 and L > 0; each DL delta ≥ −.003 and their mean ≥ +.005; dev positive-hit
  rate ≥ R3.
- I0: prices pass; dev vs R3 ≥ −.002 and L ≥ −.005; both DL ≥ −.005; dev positive-hit loss ≤ .005; vs R0 dev ≥ +.005
  with L > 0.
- Descriptive: added value over C (dev ≥ +.001 with p5 > 0, each DL ≥ −.003); interval attribution (I − W dev ≥ +.001
  with p2.5 > 0, neither DL below W by > .003); own-ranker parity |I − H| ≤ .010.

## E56: necessary one-second deadline certificate (existing replay inputs only)

Release stream of E49 (queue25a arrivals, E31 repairs, E34 schedules, E24 placement, served f, keyed repair MB, 160
evidence pages at 3.3273695320745866 kB/page). Rows 50 Q+3, 58 Q+3, 75 Q at 40% cache, 46 hosts, seeds 49101-49105, C0
healthy, C0 lost 0, spread lost 0, full 1,800 s, 6 decimal GB/s (4.5 / 7.5 and 30%-cache stress secondary). Per window
[a, b) the fewest late parents on a host is the smallest number of largest parent demands covering
W − B(b − a + 1); the bound D is the best disjoint-window sum (dynamic programming on 0.5 s boundaries, widths 0.5, 1,
2, 5, 10, 20, 30 s; max over hosts per window). D > N − ceil(.99 N) rules out a ≤ 1 s p99 under the stated byte model;
otherwise inconclusive. Optional FIFO disk scenario afterwards.

## E57: conditional frontier accounting

Historical SKUs and prices (46+8 $26,998.11, 46+9 $27,299.19, 50+10 $29,068.59, 60+12 $33,341.55); sidecar bytes on
every copy; measured Rust costs inserted apart from common policy/analysis; read estimates from served R × matched
ratios; no announcement of a higher supported rate or lower default bill.

## Forecasts (inclusive, full precision; units and endpoint paths in docs/registry-27c.json)

| ID | Endpoint | Range |
|---|---|---:|
| 27C-F01 | Stable five-fold training G(I3) | .440 to .500 |
| 27C-F02 | Stable training G(I3) − G(W3) | +.012 to +.033 |
| 27C-F03 | Stable I0 at Q, fraction of all H slots covered | .830 to .870 |
| 27C-F04 | Training coverage, actually rescored I0 minus truncating stable I3 at Q | −.004 to +.004 |
| 27C-F05 | Training out-of-fold I3 − R3 MRR@10 | +.007 to +.017 |
| 27C-F06 | Training out-of-fold I0 − R3 MRR@10 | −.004 to +.010 |
| 27C-F07 | Stable I3 − W3 training MRR@10 | −.002 to +.004 |
| 27C-F08 | A, optimized incremental route wall mean on 1,000, ms | .130 to .350 |
| 27C-F09 | A, I3/R3 paid CPU, median five pairs | .990 to 1.065 |
| 27C-F10 | A, I3/R3 read ratio, median five pairs | .970 to 1.075 |
| 27C-F11 | A, I3/R3 service p99 ratio, median five pairs | .90 to 1.15 |
| 27C-F12 | B, I0/R3 paid CPU, median five pairs | .68 to .86 |
| 27C-F13 | B, I0/R3 read ratio, median five pairs | .73 to .91 |
| 27C-F14 | B, I0/R3 service p99 ratio, median five pairs | .68 to 1.06 |
| 27C-F15 | B, I0/R0 paid CPU on the two diagnostic measure pairs, mean ratio | .99 to 1.11 |
| 27C-F16 | A, first 256 web top-1 coverage I3 − R3 | +.025 to +.110 |
| 27C-F17 | B, same web top-1 coverage I0 − R3 | −.035 to +.080 |
| 27C-F18 | t2kval I3 − R3 MRR@10 | −.003 to +.027 |
| 27C-F19 | t2kval I0 − R3 MRR@10 | −.012 to +.019 |
| 27C-F20 | dev I3 − R3 MRR@10 | +.005 to +.015 |
| 27C-F21 | DL19 I3 − R3 nDCG@10 | −.004 to +.029 |
| 27C-F22 | DL20 I3 − R3 nDCG@10 | −.008 to +.028 |
| 27C-F23 | dev I3 − W3 MRR@10 | −.0015 to +.0035 |
| 27C-F24 | dev I3 − C MRR@10 | −.004 to +.007 |
| 27C-F25 | dev I0 − R3 MRR@10 | −.004 to +.008 |
| 27C-F26 | DL19 I0 − R3 nDCG@10 | −.015 to +.020 |
| 27C-F27 | DL20 I0 − R3 nDCG@10 | −.019 to +.021 |
| 27C-F28 | dev I0 − R0 MRR@10 | +.007 to +.027 |
| 27C-F29 | dev I0 − W0 MRR@10 | −.002 to +.004 |
| 27C-F30 | 58 Q+3 loss 0 spread at 6 GB/s, seeds with a positive E56 late-parent bound | 4 to 5 of 5 |
| 27C-F31 | 75 Q loss 0 spread at 6 GB/s, seeds whose E56 certificate rules out ≤ 1 s p99 | 0 to 3 of 5 |
| 27C-F32 | 50 Q+3 C0 healthy at 6 GB/s, seeds whose E56 certificate rules out ≤ 1 s p99 | 0 of 5 |
| 27C-F33 | If the FIFO sensitivity runs, median over 5 seeds of the disk-only p99 at 75 Q spread loss 0, s | .30 to 8.00 |
| 27C-F34 | I0 first-wave served MB estimate, R3 × primary direct ratio (correlated with F13) | 2.83 to 3.55 |
| 27C-F35 | If the optional 50 q/s screen runs for I0, historical healthy C0 46+8, center seeds passing | 4 to 5 of 5 |
| 27C-F36 | If the optional 58 q/s screen runs for I0, historical C0 46+8 lost 0, center seeds passing CPU and judge | 3 to 5 of 5 |

States: held, missed, invalid, blocked, untriggered. A second tally excludes F34. Gates, identities and reproductions
are checks, never forecasts. The eight unscored 27B outcomes stay unscored.

## Limits

$0; no downloads (except this round's own result bundles), toolchain or dependency changes, rentals, paid runners or
Colab. Two standard free CPU jobs (A, B), each ≤ min(255 min, time to T+6:45), total ≤ 510 minutes; no dispatch with
< 130 minutes left. Laptop: one heavy process group at a time, MemoryMax 5G, ≤ 2 threads except single-thread timings;
GPU ≤ 3.5 GiB, ≤ 1 GPU-hour, batch 32 (16, 8 only on OOM). New local writes go to the C: scratch
C:\Users\LENOVO\AppData\Local\Temp\se-27c-9ec892e (≤ 3.0 GB, ≥ 10 GB free on C:), never into the WSL virtual disk;
D: must keep ≥ 6.0 GB free, heavy local writes stop at 6.451 GB free (kickoff 6.701 − 0.25); D:, C: and the virtual-disk
size are sampled every 30 s (disk.log). Missing data blocks the affected test and is reported, never filled.
Amendments are dated, precede the run they affect and are kept in runs/phase27c/attempts.json.

## Results (28 Dec 2026, after the run; the sections above are unchanged)

- E53: every screen, mechanism, parity and training-judgment gate passes at both budgets (`runs/phase27c/e53-*.json`).
- E54 (run 52233019733): I3 **fails** prices (load paid 1.0229, Rust 1.0238 > 1.020); I0 passes (measure paid .7228, reads
  .7718; load .7280, .7838). Correctness clean on both jobs (`e54-A.json`, `e54-B.json`).
- Eligibility committed before t2kval (c6b2706): I0 only (`eligibility.json`).
- E55: t2kval anchors reproduce and I0 goes forward (5cae5cc); dev/DL lists frozen (14daa4b) and evaluated once
  (eaebbdf). **I0 qualifies**: dev +.0114 vs R3 (p2.5 +.0073), DL19 +.0203, DL20 +.0275, dev +.0230 vs R0
  (`e55-heldout.json`).
- E56: see `e56-disk.json`. E57: see `e57-frontier.json`, `e57-screen.json`, `e57-band.json`.
- Forecasts: 26 held, 4 missed (F08, F25, F26, F27), 6 untriggered (F18, F20-F24). LEDGER.md rows 438-467.
