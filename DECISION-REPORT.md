> **Superseded on 23 Dec 2026 by [DECISION-REPORT-23C.md](DECISION-REPORT-23C.md).** With E20 serving and E21-Q routing, measured at production shard size, the bill at 50 q/s is **$29,826 (46 + 7) in both views**, and the highest nominal load under $30k is 53.4 q/s. The text below is the earlier report, kept as written.

# Decision report: distributed retrieval, scaling laws, maximum q/s and deployment economics (23 Dec 2026)

**Scope.** This answers Astra's final directive ([docs/astra-directive-2026-12-23b.md](docs/astra-directive-2026-12-23b.md)), section 25.

**Evidence.** Everything below is in the repository:
- [E15.md](E15.md), [E16.md](E16.md), [E17.md](E17.md) and [E13-RESULTS.md](E13-RESULTS.md) (E13h);
- [SCALING.md](SCALING.md), [CAPACITY.md](CAPACITY.md) and [LEDGER.md](LEDGER.md).

**Labels.** "Measured" means real data on real hardware: a laptop RTX 3050, laptop and GitHub-runner CPUs. "Modelled" means projected from measured per-unit terms. Nothing here was measured on a 100B-page deployment.

## A. Current best result

**Best quality-valid architecture (D).** E13g with three additions:
- E15's adaptive routing budgets;
- E16's optimized judge serving (len8 padding, batch 160, torch.compile);
- E17's certified shallow first stage.

All four parts are measured. The combined fleet is modelled.

**Bills at 50 q/s, every constraint enforced** ([runs/phase16-e16/frontier.json](runs/phase16-e16/frontier.json)):
- whole-shard placement;
- the RAM floor;
- compute and disk in both cost views;
- the frozen judge queue rule: 2× peak, bursty arrivals, one GPU down, p99 under 250 ms.

| | Bill at 50 q/s | Highest average q/s under $30k | Conservative q/s (view B: worst of cache 30%, SMT 1.15, 90% RAM, no judge speedup transfer, all combined) |
|---|---:|---:|---:|
| E13g as it stood (judge 2,143 pairs/s), queue rule enforced | $30,428 (46 AX102 + 9 GPUs) | 37.7 | 32.3 |
| **D, preregistered queue reading** (decode and selection in series on the GPU worker) | **$30,127 (46 + 8)** | **47.9** | 33.0 |
| D′, secondary reading (decode and selection on the coordinator, which already bills them) | $29,826 (46 + 7) | 53.4 | 36.2 |
| *The previous headline: E13g, GPUs by the billing rule only (fails the queue rule)* | *$29,525 (46 + 6)* | *52.1 / 67.0* | n/a |

**What is under the budget, and what is not:**
- No configuration is **under $30,000 at 50 q/s with the queue rule enforced under its preregistered reading**. The best one, D, is $127 over: one judge GPU.
- D′ is under, at $29,826. Its reading is physically sensible, since the coordinator does the selection, but it was not the preregistered primary reading.
- In the frozen view A, the 90%-usable-RAM case needs 48 servers. Every architecture then exceeds $30k at any load of 25 q/s or more, so the frozen view's conservative q/s is 0.

**Peak:** the design peak is 2× the average, and every bill above carries it.

**Dominant bottleneck:**
- Judge GPU capacity at the bursty peak with a GPU down.
- After E17, the index fleet is storage-bound at 46 servers in both views, at 50 q/s.

**Cost per million queries:**
- D at 47.9 q/s: about $29,990 / 124.2M = $241.5.
- D′ at 50 q/s: $29,826 / 129.6M = $230.1. At 53.4 q/s: about $216.7.

**The four winners (section 16):**
- **A, lowest cost at 50 q/s:** D′, $29,826. The preregistered reading gives D, $30,127.
- **B, highest nominal q/s under $30k:** D′ at 53.4 (D at 47.9).
- **C, highest conservative q/s:** D′ at 36.2 in view B; 0 in view A.
- **D, highest quality at 50 q/s under $30k:** D′ with E15 adaptive routing. See section C below for the reinvestment option (fixed 12 ranges), which is not preregistered.

## B. E13g storage

**Why 257.94 became 218.43: it did not.**
- The 218.43 B/page "finding" was a **truncation artifact**. The first E13h run built 192-token stores: `--max-tokens 240` was missing, and `prefix-check` compared pages only up to the store's own maximum.
- Astra's audit request caught it. The corpus stores held no page over 192 tokens, while the token files averaged 211.7 tokens per page.
- Fixes:
  - `prefix-check` now fails on any page longer than the store;
  - the workflow checks the store's token count;
  - E13h was re-run.

**Measured at 240 tokens over all 104,938,071 pages:**
- **258.34 B/page** with one context model per shard, 259.77 as built (20 model copies). The 100k sample's 257.94 was right.
- The sample and the corpus have the same mean length (211.5 vs 211.7 tokens) and the same bits per token (9.64 vs 9.66).

**Is 217.0 production-realistic?** No: it describes a 192-token store, in which E13g's selection never acts (0 pairs changed).

**Complete bytes per page:**
- 345.12 index (measured at 105M) + 22 navigation + 10 head tier + 258.34 store = **635.46**.
- With the cost model's index estimate (367.2): 657.54.

**Whole-shard placement** (953 shards × 2 copies on 3.84 TB × 75% per server):
- **46 servers fit with the measured index**: 79 GB of headroom on the fullest server. With one server lost, it fits at 74.7% of raw disk.
- **They do not fit with the cost model's index estimate** (2.898 TB > 2.880 TB). That needs 48 servers or half-size shards.
- **44 servers is infeasible in every variant.**
- Partition-to-partition spread is tiny (CV 0.17% index, 0.08% store). +5% bytes breaks 46.

## C. E15 adaptive routing

**Corrected coverage:**
- E15's own runs always used one predetermined query set per comparison. The discrepancy was in an older artifact (E7b-routed W pools over different dev queries), which E15 does not use.
- A manifest now hashes the ordered query ids and every candidate list: full coverage, no unjudged pairs.
- All 6,980 dev queries were added.
- Every pool was re-judged with one exact config, identical to `base`. Its full-index references equal the stored E13g values exactly.

**Held-out results** (exact judge), `lgb-quality` against fixed 4/64 at 8.8M:
- **dev (6,980): +0.0244 MRR@10 (95% CI +0.019, +0.030)**;
- dev1k: +0.0242 (+0.011, +0.038);
- DL19: +0.0282 (−0.014, +0.081);
- DL20: +0.0197 (−0.029, +0.070).

**CPU:**
- 1.011× pooled: dev 1.011, DL19 1.112, DL20 0.965.
- Worst-case query: p99 single-thread time 2.88 ms on dev, against 3.18 at fixed 4.

**Budget distribution** (dev): 2: 1,918; 4: 768; 6: 341; 8: 2,422; 12: 1,531. Mean 6.69.

**Remaining gap to the same judge over the whole index:** dev 0.080, DL19 0.098, DL20 0.103.

**Efficiency policies (90% and 80% CPU):** recorded as failed.

**Status:** promoted to the preferred routing candidate. The v2 transfer study is authorized, not run.

**Reinvestment** (directive section 13), modelled and not preregistered:
- E17 cuts first-stage CPU to 0.522×, so the original allowance covers 1.92× fixed-4's CPU.
- The largest budget measured on train2k that fits, by CPU alone, is fixed 12 at 1.62×.
- On the test sets, fixed 12 closes about two thirds of the routing gap: dev 0.3378 (+0.068), DL19 0.7093, DL20 0.6621, leaving a gap of 0.03.
- **But fixed 12's test scores were seen before this rule was defined (E15 diagnostic table)**, so they are not a prospective result.

## D. E16 judge serving

**Throughput on held-out WEB** (1,000 FineWeb requests with E13g's real evidence):
- base 1,347 pairs/s, opt **1,706** (1.267×);
- p99 per request 125.3 → 97.6 ms;
- the GPU part alone speeds up 1.191×.

**Equivalence:**
- opt's max logit difference is 0.018 on WEB, 0.012 on DOC and 0.020 on PASS;
- top-10 overlap is 99.9-100%;
- the largest metric change is DL20 −0.00015 (DOC), and E13g's DL20 gate still holds;
- CUDA graphs and plain len8 at batch 160 are bit-identical to base, for those who need exact logits.

**Required GPUs** (frozen queue rule, GEX45 projected with the full speedup transferred):
- **8** (from 9) at cache 40% and 30%, under the preregistered reading.
- 7 under the coordinator reading at cache 40%.
- With no transfer of the speedup: 9.

**One GPU down at the bursty peak** (8 billed): p99 170 ms (arch 1) or 149 ms (arch 2, microbatches across GPUs).

**Economic effect:**
- −$301 a month (9 → 8 GPUs). The primary success condition, 7 GPUs and under $30k, is **not met**.
- opt is adopted for engineering reasons: +26.7% throughput.

## E. E17 certified shallow distributed retrieval

**Closest prior work:**
- CertK (arXiv 2612.31652): a lower bound on the global k-th from a few per-partition scores;
- EAHR (2608.07152): resumable exact rankings with bounded unread contributions;
- TPUT and Fagin's TA;
- Lucene's shared minimum competitive score;
- distributed BMW (Rojas et al. 2013);
- anytime ranking on document-ordered indexes.

**Potentially new:** the combination. A shallow pruning heap and a retained heap of fully scored documents; per-range omission certificates; selective replay of unresolved ranges; and the ⌊K/m⌋ repaired-shard bound. Claimed as an engineering adaptation.

**Correctness:**
- 10,000 Python reference cases + 15 adversarial families: 0 mismatches.
- 10,000 Rust single-shard query-cases (8.8M v1): identical scores.
- 10,000 global query-cases on 20 real partitions: **10,000 / 10,000 equal the canonical, tie-complete reference**, with scores identical to B0.
- B0 itself differs from the canonical tie order on 21 of 2,000 queries, at rank-160 ties.

**CPU** (m = 16, 20 real 5.25M-page partitions, one runner):
- total first-stage CPU **0.522× of exact local-160**; median per query 0.562×; p95 0.791×;
- fully evaluated documents 0.463×.

**Repair rate:** 2.1% of shard-queries. Repair CPU is 0.4 s against 25.2 s of shallow passes.

**Not measured:**
- Disk work under a RAM cap.
- Communication: about 160 rows per server per round, plus one threshold message (modelled).
- Tail latency across machines: the extra round trip is modelled at under 1 ms against a first-stage p50 of about 21 ms.

**Sustainable q/s:**
- E17 makes the frozen view's index fleet storage-bound: its compute need falls from 46 to about 24 servers at 50 q/s.
- At 100 q/s the frozen view drops from 90 to 48 servers; view B falls from 56 to 46 in architecture D.
- **Worth adopting: yes.** It is exact, it passes its acceptance, and it is the largest CPU lever found.

## F. Scaling laws ([SCALING.md](SCALING.md))

- **Storage:**
  - `Bytes(N) = 2 × N × 635.46` in whole 104.9M-page shards. The per-page terms are measured at the production shard size.
  - The within-shard law `b(n) = a + c ln n` is held out at −4.6% to −8.2% (6M, 14M, the 5.25M runner shards). It under-predicts as distance grows, so it is not used to extrapolate.
- **Query CPU:**
  - `L(n) = a n^β`, with β 0.67-0.71; held out at +2.7% / −2.3% (6M) and +11.8% (14M).
  - At the production shard size it is measured: W 10.47 ms (V7), 10.72 ms (E13h).
  - Depth law: `T(k)/T(160) = 0.84 (k/160)^0.21`.
  - Budget law: `T(b)/T(4) = (b/4)^0.46`, with `MRR = 0.167 + 0.071 ln b`.
- **Distributed:** `CPU_total = S(N) × T_shard + T_router + T_coord + T_prefix`. With E17: `S(N) × T_shard(m(S)) + repairs`, where m(S) = max(4, ⌈2K/S⌉).
- **Quality:**
  - slopes per decade from the v1 and v2 ladders. W routed − BM25 full: DL21 −0.009 (−0.044, +0.022), DL22 −0.070 (−0.095, −0.045).
  - At 100B, 2.86 decades out: +0.143 (−0.007, +0.271) on DL21, −0.023 (−0.122, +0.076) on DL22.
- **Disk:** about 2.7-3.2 GB/s per server at the 2× peak against a 6 GB/s limit.
- **Network:** server-local merging is required. Without it, 953 × 160 rows per query would be about 110 MB/s at peak; with it, about 2.7 MB/s.
- **Throughput:** `QPS_max = min(QPS_CPU, QPS_disk, QPS_network, QPS_judge, QPS_coord)`, plus the queue rule. Today the judge binds.
- **Cost:** see [SCALING.md](SCALING.md) §6: about $8.3k below 1B pages at 50 q/s, mostly fixed services; linear in N from about 10B; $29.2k at 100B with rule-billed GPUs.
- **Held-out error targets:** storage ≤ 10% (yes, within one decade); CPU ≤ 25% (yes); prefix bytes ≤ 15% (the 100k sample against the 105M corpus: 0.2%).

## G. Requirement compliance

1. **Implemented and runnable?** Yes.
   - The Rust engine `se`: indexing, BM25F, routing, certified shallow search, prefix stores, evidence selection, and a web UI (`se serve`, `scripts/demo.sh`).
   - The judge runs in Python on the GPU.
   - The full E13g pipeline runs end to end, CPU stages on runners and the judge on the laptop; it is not one service.
2. **Largest measured collection:** 138.4M MS MARCO v2 passages (quality); 104.9M FineWeb pages (systems).
3. **Largest measured real-web index:** 104,938,071 FineWeb pages, one index of 36 GB plus 27 GB of evidence stores.
4. **50 q/s under $30,000 in the complete model?**
   - With GPUs by the billing rule: yes ($29,525 for E13g; less with E17).
   - With the frozen queue rule enforced: **no under the preregistered reading ($30,127)**; yes under the coordinator reading ($29,826).
5. **Maximum sustainable q/s under $30k:**
   - 47.9 (D, preregistered reading) or 53.4 (D′), nominal in both views;
   - conservative 33.0 / 36.2 (view B).
6. **Survives the original robustness scenarios?** No.
   - With E17, cache 30% and SMT 1.15 no longer add index servers (46 in both views).
   - But the bursty one-GPU-down peak still needs 8 or more GPUs, and 90% usable RAM needs 48 servers.
7. **BM25 non-inferiority:** yes on every measured set (routed W/E13g − exhaustive BM25 = +0.17 to +0.30 at 138M).
   - The 100B extrapolation on DL22 is a risk signal: −0.023, with an interval spanning 0.
8. **Own-ranker parity (within 0.01 of the same judge over the whole index):** no.
   - The gap is 0.08-0.10 with adaptive routing at 8.8M; with fixed 12 ranges, about 0.03.
9. **Unverified deployment assumptions:**
   - the GEX45 judge speed;
   - 0.4 Gbit/s sustained per crawler;
   - the cache hit rate;
   - the SMT gain;
   - the 6 GB/s disk limit;
   - E17's repair rate at 953 shards;
   - cross-machine tail latency;
   - the head-tier bytes;
   - the navigation-field bytes at 105M.
10. **What would falsify the 100B projection** (SCALING.md §7):
    - about 5% more bytes per page;
    - query CPU per 105M shard above about 11.5 ms under production RAM;
    - a slower GEX45;
    - a cache hit rate under 30%;
    - DL22's decline continuing;
    - no server-local merging.

## H. Reproducibility

**Latest commit:** see `git log`. This report's commit, then the README, REPORT and COSTS updates.

**Workflows:**

| Run | What it did |
|---|---|
| E13h re-run 51286933606 | 240-token stores, timing, export |
| E13h first run 51268528667 | 192-token stores, a configuration error, kept |
| Audit 51284713154 | the compression audit |
| E17a 51285838034 | the opportunity on 20 partitions |
| E17c 51299600054 | the implementation on 20 partitions |
| CI | passes on the latest commits (e.g. 51316646570) |

**Tests:**
- Rust: 24 unit + 12 integration tests, clippy clean.
- `python/e17_reference.py`: 10,000 cases + 15 adversarial families.
- E17c: 10,000 differential query-cases on real partitions.
- E16 equivalence on DOC (14,080 pairs), PASS (63,488) and WEB (160,000).

**Reproduce:**

| Script | Produces |
|---|---|
| `python/e16.py` (verify / bench / profile) | E16 |
| `scripts/e15-*.sh` | E15 |
| `gh workflow run e17a`, `gh workflow run e17c` | E17 |
| `gh workflow run e13h` | E13h |
| `python/fleet_placement.py` | placement |
| `python/capacity_frontier.py 1.191 0.522 1.011` | the frontier |
| `python/fit_scaling.py` | the scaling laws |
| `python/tail_latency.py` | the tail model |

**Manifests:** [runs/phase15-e15/manifest.json](runs/phase15-e15/manifest.json).

**Ledger:** 158 evaluated predictions, 115 held (this round 26 of 43; most misses were better than predicted).

**Remaining local artifacts** (WSL, all rebuildable; each under 2.8 GB):
- `~/se-runs/e15` (judge files);
- `~/se-runs/e16` (requests);
- `~/se-runs/e17local`.

**Incomplete:**
- E15's v2 transfer;
- E17 I/O under a RAM cap, and cross-machine latency;
- E18, not run (below);
- no demo changes.

**Local environment:**
- WSL crashed several times. Causes:
  - two out-of-memory kills, one from an unbounded E17 repair, now fixed;
  - unexplained distro restarts under sustained load.
- Heavy work was moved to runners.

## I. Next research decisions (ranked)

| Rank | Direction | Relevance | q/s | Monthly saving | P(success) | Hours | Cost | Novelty |
|---:|---|---|---|---|---|---|---|---|
| 1 | **Judge capacity at the peak**: E18 adaptive judge depth (on existing logits), or cross-query batching with the coordinator reading made primary in a new preregistration | none intended (must stay within 0.005; the DL20 margin is narrow) | +5-15 | $301-$602 (1-2 GPUs): **crosses $30k** at 50 q/s under the strict reading | medium-high | 6-12 | $0 | low |
| 2 | **Reinvest E17's CPU in routing quality**: a preregistered budget policy on train2k under 1.9× fixed-4 CPU, then v2 transfer on runners | **+0.05-0.09** (gap 0.08-0.10 → about 0.03) | 0 | 0 | high | 8-16 | $0 (runners) | medium |
| 3 | **E17 in production terms**: I/O under the RAM cap, the second round's latency across machines, the 953-shard regime at m = 4, hedged requests for stragglers (p99 382 ms with one slow server) | 0 | +10-30% first-stage headroom | 0-$1,500 at higher q/s | medium | 10-20 | $0 | medium |

**E18 was run afterwards, because the judge stayed binding** ([E18.md](E18.md)). It is a negative result at the opportunity stage:
- fixed depth 128 saves 20% of judge work but loses 0.0078 on passage DL20 and 0.0052 on document DL19;
- the train2k oracle only selects noise.
Direction 1 is therefore cross-query batching, or a preregistered coordinator reading, not judge depth.
