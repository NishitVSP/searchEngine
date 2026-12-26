# Decision report 27A (E41-E46): recovering missed pages and the cost of serving them

Round 27A ran on 26-27 Dec 2026 from 18:37 UTC (kickoff) to 21:15 UTC. It was registered at 0bb4d12 before any 27A
endpoint ([REGISTRY-27A.md](REGISTRY-27A.md), [docs/registry-27a.json](docs/registry-27a.json)).
- **Executable revisions:** 4a56003 (E42, runner A) and cda5294 (E44, runner B), each frozen before its first data run;
  later laptop code is in the results commit.
- **Cost:** $0 on free runners and the laptop.
- **Numbers:** [runs/phase27a/](runs/phase27a/). The reference policy and serving default are unchanged; nothing was
  promoted.

## The cheapest supported rows, by quality policy and failure model

| Policy | Failure model | Fleet | $/month | $/M searches | Evidence (measured / replayed / unknown) |
|---|---|---|---:|---:|---|
| Q+3/160, 50 q/s | healthy only | 46+7 | 26,697.03 | 206.00 | replayed healthy 5/5 on fresh seeds; one-host loss fails 2/15 at the judge |
| Q+3/160, 50 q/s | any of the named single-host losses | 46+8 | 26,998.11 | 208.32 | replayed: healthy + losses 0, 23, 10 each 205/205 with fixed coordinator workers, under both the historical and the matched convention |
| Q/160, 75 q/s | healthy screen | 46+9 | 27,299.19 | 140.43 | replayed 5/5; disk fits healthy (5.77 GB/s), fails with a lost host (6.04) |
| Q/160, 100 q/s | healthy screen | 60+12 | 33,341.55 | 128.63 | replayed 5/5; disk fits healthy (5.86), fails with a lost host (6.23) |

Bills are reproduced from unrounded components: ($249 + $1.90) × 1.20 = $301.08 per judge GPU, $367.08 per AX102,
contingency applied once.
- **Assumptions:** 40% result cache (cited), SMT 1.31 (historical convention), full judge transfer, two copies,
  6 GB/s per host, the projected AX102 and GEX45.
- **Not measured:** none of these rows is a measured 100B-page fleet. The 75 and 100 q/s rows use the lower-quality Q
  route.

## 1 · Did E41 change a certificate, candidate, metric or chronology?

`python/e41_audit.py` is a new audit path; the 26A merge and its JSON are unchanged. It re-joins the 14 per-shard
streams against each set's ordered query file with `zip_longest` and explicit errors. It recomputes C and N with their
own leftovers and compares every claimed certified prefix with H's ordered keys, position by position.

| Set | Parents with a fallback (shard-queries) | Old fully certified N | Corrected | Lists reproduced (R, H, N, C) | Prefix or proof violations |
|---|---|---:|---:|---|---:|
| Training 1,600 | 0 (0) | 132 | 132 | all | 0 |
| Locked 400 | 0 (0) | 29 | 29 | all | 0 |
| Dev 6,980 | **1 (14)** | **552** | **551** | all | 0 |
| DL19 / DL20 | 0 / 0 | 3 / 8 | 3 / 8 | all | 0 |

- **One historical count changes.** The 14 dev fallback shard-queries belong to a single parent query that hit the
  scratch limit on all 14 shards.
  - The old rule gave that parent an empty unseen set, so its N list counted as fully certified.
  - Its omitted domain was never covered, so the corrected count is **551**, not 552 (F01 = 1, F02 = 1, both held).
  - The mean certified prefix on dev is 18.294, not 18.317.
  - No accepted candidate, merged list or metric changes; only the certificate does.
- **The open threshold.** With fewer than 160 accepted shallow hits, the 26A merge used the sentinel key (0, 0, 0),
  which treats every proposal as needing nothing. The audit makes that convention explicit (need = 0). It then
  reproduces all published lists exactly.
- **Checks that found nothing.** Every proposal lies outside its routed domain, with lo ≤ exact ≤ hi. External IDs are
  consistent and keys unique. No H page outside R that was completed is missing from the merged top 160 (the subtle
  proof).
- **Sidecar identity.** `rc40-64.manifest.json` binds the format, geometry, list count, cutoff and the content digests
  of the sidecar, range table, postings, document table, terms and metadata. Strict startup verification refuses a
  one-byte-changed sidecar (Rust test and runner). On the production shard the full verification streamed every file
  once: 52.7 s on runner A (`e42-manifest --verify`).

**Chronology.** 26A's registration put the production test before the held-out screen, but the held-out judging
finished before the production result existed. That deviation is disclosed here and in REGISTRY-27A. The estimates
stand. The 26A comparison with P after the failed N vs C test is descriptive.

## 2 · How much extra read traffic did identity deferral, aggregation and advice remove?

Runner A was [51992569628](https://github.com/NishitVSP/searchEngine/actions/runs/51992569628): an Intel Xeon
Platinum 8573C, kernel 7.0.0-1024-azure, read_ahead_kb 128, at revision 4a56003.
- **Shard and caps:** the merged 104.9M shard, 2,906 MiB memory groups, four workers.
- **Cohorts:** the pilot is the first 300 measured ordinals; confirmation uses the other 700 and the 2,000 load
  requests. All are disjoint by ID and normalized text from the warm-up sets.
- **Oracle check:** every mode (legacy, defer, and stream with normal, random and pread-random access) equals the E40
  oracle on 1,000 Q+3 and 1,000 Q requests. That covers full nominee records, order, fallback and the unseen key, and
  the C frame round-trips (108 B).

**Pilot attribution** (300 requests, two rotations, paired):

| Step | Q+3 reads, MB/request | Q reads | Nomination CPU, ms/request (Q+3) |
|---|---:|---:|---:|
| legacy − defer (identity lookups deferred) | **+0.121** (F03, held) | +0.166 | 0.32 → 0.16 |
| defer − stream-normal (streaming aggregation) | +0.117 | −0.010 | 0.16 → 0.026 |
| stream-random − stream-normal | +0.186 (ratio 1.047; F05 missed) | −0.163 | 0.053 |
| stream-pread-random − stream-normal | +0.109 | −0.026 | 0.039 |

- **Identity deferral** removes about half of 26A's +0.22 MB at Q+3, and more at Q. The 26A path read the document
  table eight times per shard before any page was chosen.
- **Streaming** removes most of the CPU; stream-normal / defer CPU at Q is 0.983 (F04, held).
- **Advice is not a clear win.** Its pairs swing ±5% in both directions, and the five-pair confirmation (below) is the
  better estimate.
- **Unattributed:** about 0.1 MB per request at Q+3 in the pilot. It is within the pairwise noise and is not seen in the
  confirmation medians.

## 3 · Did one frozen implementation pass Rule 5, the tighter target, the served check and rollback?

**The selection** followed the registered rule (minimize the max over routes of CPU/1.04, reads/1.03, p99/1.10) and chose
**stream-random** (score 1.0019; normal 1.0426, pread 1.0333). It was saved with its input hash before the 700 ran.

| Group (stream-random / U) | Pairs | CPU | Reads | p99 | Rule 5 |
|---|---:|---:|---:|---:|---|
| Q+3, 2,906 MiB, 700 | 5 | 0.998 (F06 missed, below) | 1.004 (F07) | 0.932 (F08) | pass |
| Q, 2,906 MiB, 700 | 5 | 0.997 (F09 missed, below) | 1.009 (F10) | 0.964 | pass |
| Q+3, 2,615 MiB, 700 | 2 | 0.996 | 1.015 | 1.007 | pass |
| Q+3, 2,000 load | 2 | 0.998 | 1.000 (F11) | 0.979 | pass |

- **Raw pair ratios** are in [runs/phase27a/pairs.json](runs/phase27a/pairs.json). Q+3 reads ran 1.048, 1.059, 1.004,
  0.958 and 0.957 across the five pairs, so five pairs are not a precise interval.
- **Rule 5: pass on every group.** The conditions:
  - no OOM or swap;
  - U's first-wave digests identical in every pair;
  - persistent bytes 0.7144 B/page including the manifest;
  - oracle exact on 2,000 of 2,000.
- **Engineering target: pass.** Both five-pair groups have reads ≤ 1.02 and CPU ≤ 1.04. 4/5 and 5/5 pairs meet both
  original rules.
- **Served check and rollout/rollback: not run.** The E38 handler has no E arm yet, so this is a direct-bench result
  only. Even passing, it qualifies C for a new registration (v2 at equal depth, document layout, both economic views,
  measured completion and evidence, exact serving, one-GPU-down queues, verified rollback), not for promotion.

## 4 · Where the H-only targets are lost, and what the equal-cost control established (E43, training only)

On the training 1,600 (validation, dev, DL19/DL20 and v2 stayed closed):
- **The scorer re-run.** The `e43-run` w4 output equals the archived E40 proposals and unseen keys on every shard and
  query, both with tracing on and off.
- **The baseline reproduces.** R, C and H MRR@10 match within 1e−8 (.335615, .341697, .354946). The set has 107
  H-positive/R-negative queries and 110 target pages.

**First blocking event per missed H-positive page** (110 targets):

| Stage | Targets | Queries (furthest stage, of 107) |
|---|---:|---:|
| W: no observed posting in the omitted range | 26 | 25 |
| S: observed, local rank > 8 | 45 | **44** |
| K: sent, global C rank > 64 | 4 | 3 |
| recovered (judge rank 1 / 2-10 / > 10) | 35 (17 / 14 / 4) | 35 |
| uncovered, invalid, rejected | 0 | 0 |

Across all 47,252 H-only pages, independent of labels: W 18,974, S 15,167, K 1,383, recovered 11,728.

**C against R** on training: 35 queries gain a positive-bearing pool and 11 lose one (11 R-only victims). Per query,
34 gain MRR, 1,511 tie and 55 lose. Exchange is real; the mean gain comes from the size of the wins.

**Branch: S** (44 > 25 > 3 by the registered rule). F12 (W = 25) held at its lower edge; F13 (S = 44) missed above
40.
- **The change.** Local send 8 → 16, with width four, 64 completions, depth 160 and C's ordering. The payload is
  204 B per shard against 108.
- **Lexical screen: fails.** +1 net positive-bearing query (1,085 against 1,084) against the ≥ 5 required.
  - H intersection +80; no fallback; no proof violation.
  - Of 178,951 sent rank-9-16 proposals, 5,344 reached the 64 completions, and 1 of them was a positive.
- **Consequences.**
  - No judge run (F14 = +1 held; F15 not triggered).
  - The W branch (the coordinated fifth posting and its width-five control) and the K branch were skipped by
    construction, and F16 is not triggered.
  - The coordinated-fifth mechanism stays untested; its index-time builder is implemented (`se::e43::CoordTable`).

**T7 (diagnostic).**
- **Routing headroom.** An H-membership oracle that keeps each shard's original budget but picks the ranges holding the
  most H documents (ties by router position, then range) recovers **93.8%** of the missing H overlap before champions.
  That is 44,334 of 47,252 (F21 = 0.938, above its .35-.90 forecast).
- **Its positive-count analogue** (which sees judgments) reaches all 110 targets.
- **Certifying the exact global 160th key** from the router's stored range maxima would need 965,668 omitted ranges
  against 322,971 visited. 92.5% of queries need more than 5% extra ranges, so certification fails its descriptive
  screen.

The binding loss is therefore range selection, not nomination capacity. The same budget holds almost all of H if the
router picked the right ranges.

## 5 · What did repairs, completions and evidence cost, and where do the rows fail on disk?

Runner B was [51993926812](https://github.com/NishitVSP/searchEngine/actions/runs/51993926812): an AMD EPYC 9V45, the
same model as the 25B traces, at revision cda5294.
- **Exactness first:** 3,777 keyed probe plans, 1,000 local plans and 8,000 completions, with 0 mismatches.
- **Design:** follow-ups were released after 16 intervening requests on the same index, workers and cache. Each figure
  is (B − A) per nonempty follow-up, over the 2,000 load requests.

| Follow-up | MB per nonempty contact (pairs) | CPU ms per contact |
|---|---|---:|
| Keyed probe, Q+3 (j = 1/4/16/open) | 0.975, 0.984, 1.056 → **0.984** (F17) | 12.5 |
| Keyed probe, Q | 0.696, 0.732, 0.703 → **0.703** (F18) | 9.8 |
| True local plan, Q+3 / Q | 1.468 / 1.219 | 24.6 / 18.9 |
| Old full-domain proxy, Q+3 / Q | 1.428 / 1.226 | 24.6 / 18.9 |
| Completion of eight nominees, Q+3 | 0.846, 0.829, 0.855 → **0.846** (F20) | 0.93 |
| Completion of one nominee | 0.160 | ~0 |
| Probe at lag 0 / 64 | 0.874 / 1.057 | 11.8 / 12.2 |
| Sparse 84 ordinals (63 nonempty) | 1.440, −1.172, 1.620 (weak) | 9.1 |

- **Per contact, a keyed repair reads about a quarter of a first wave** (0.98 against 3.83 MB). Eight completions cost
  0.85 MB as one batch, versus 64 × 0.16 = 10.2 MB as singles.
- **Evidence reads are unmeasured.** The E13h stores would add about 26.7 GB to the runner. They are reported as headroom
  and never as zero.

**Hottest-owner demand on the real E24 placement** (λ = 2q × 0.6, 40 repair contacts, decimal GB/s;
[runs/phase27a/e44-capacity.json](runs/phase27a/e44-capacity.json)):

| Row | Healthy | Worst single loss | Evidence headroom at 6 GB/s, worst loss |
|---|---:|---:|---:|
| 50 q/s Q+3, 46 hosts, keyed repairs + C 8×8 | 4.889 | 5.121 | 14.6 MB/miss |
| 50 q/s, old proxy, no C | 4.903 | 5.137 | 14.4 MB/miss |
| 75 q/s Q, 46 hosts | 5.767 | **6.042** | −0.5 MB/miss |
| 100 q/s Q, 60 hosts | 5.859 | **6.225** | −1.9 MB/miss |

At 6 GB/s, the 50 q/s rows fit even with a 10% reserve. The 75 and 100 q/s rows fit only when healthy: with a host lost
they fail on disk before any evidence is read. Every row fails at 3 and 4.5 GB/s and fits at 7.5. Drive bandwidth itself
is not measured.

## 6 · Which work terms have matched W1, h and W2, and which factors stay unresolved?

**Runner B's pinned matrix** (siblings 0-1 and 2-3 verified, no quota):
- **Hot compute:** one thread 297.3 req/s, two siblings 394.4, two cores 580.0, four 749.5.
  - h1 = 1.327; 2c1/c2 = 1.327 (identity within 0.03%).
  - **h2 = 1.292** (F19). h1 vs h2 is within 3%, so a common h is valid.
  - Utilization was ≥ 99% with 0 MB of timed reads.
- **One-thread-per-core capped work (W1)**, user + system ms per request, with the matched value user/h2 + sys:

  | Component | user + sys ms | matched ms |
  |---|---|---:|
  | U-Q+3 | 3.37 + 3.01 | 5.62 |
  | U-Q | 2.28 + 2.25 | 4.02 |
  | Full-domain repair proxy | 17.23 + 4.50 | 17.84 |

- **Matched against the frozen traces:**
  - The trace means are 8.187 (U-Q+3), 5.558 (U-Q) and 29.201 ms (repair).
  - That gives multipliers 0.686, 0.722 and 0.611, applied with SMT 1 and g 1.
  - Model A thereby needs 0.90× the historical first-wave host time and 0.80× the historical repair time.
- **W2 cross-check:** hot four-worker work 5.30 ms against 2W1/h = 2 × 3.36 / 1.292 = 5.20 ms.
- **Unresolved:**
  - the production g and h;
  - the target's kernel and fault cost (system time is half of W1 here);
  - the 7950X3D's V-Cache and memory configuration;
  - the judge's device time.

  A cloud VM cannot settle production transfer.

## 7 · How many loss scenarios pass, and what fixed coordinator capacity changed

- **Reproduction first.** The 85 26A panel cells reproduce with identical decisions and 0.0 ms p99 difference. Both
  26A guard artifacts are complete (205 unique cells each).
- **Fixed fleet.** Coordinator workers are held at the center provisioning of each row.

| Row (seeds 45101-45105) | Historical convention (SMT 1.31, g = 1) | Matched reference (runner B: user / h2 + sys, SMT 1, g1 = 1) |
|---|---|---|
| 46+7 healthy | 5/5 (497.7 ms) | 5/5 (395.7 ms) |
| 46+7 loss 0 / 23 / 10 | 4/5 / 4/5 / 5/5 (judge 250.4-267.7 ms) | 4/5 each (judge 253.6-264.5 ms) |
| 46+8 healthy | 5/5; guard 205/205 | 5/5; guard 205/205 |
| 46+8 loss 0 / 23 / 10 | 5/5 each; guards 205/205 each | 5/5 each; guards 205/205 each (F22 = 5, F23 = 384.6 ms) |
| 75 Q 46+9 / 100 Q 60+12 | 5/5 / 5/5 | 5/5 / 5/5 (Q multipliers) |

**Sensitivities, one factor at a time (historical convention):**

| Factor | 46+7 healthy | 46+8 hottest owner lost |
|---|---|---|
| g | passes ≤ 1.27, fails 1.30 | passes ≤ 1.20, 2/5 at 1.24, fails 1.27 |
| SMT | 1.15 passes; 1.0 fails | 1.15 passes; 1.0 fails |
| 30% cache | fails (judge 322 ms) | passes |
| No judge transfer | fails (judge 490 ms) | 1/5 (judge 277 ms) |
| 80 repairs | passes | passes |

**Combined stress** (30% cache, SMT 1.15, no transfer, 9 billed, hottest owner lost): 46+9 0/5, 48+9 1/5, 50+9 1/5.
Judge p99 is 264-276 ms, so more index hosts do not fix it; the judge count is binding.

**Static placement** (`e34_plan.e24_pairs`, all 46 single losses): the busiest owner carries 21.0 first-wave shard
calls per parent when healthy and 22.0 at worst with one host lost. At 60 hosts it is 16.0 and 17.0.

**Matched break-even** (g relative to runner B's one-thread-per-core 9V45 work):
- 46+7 healthy passes to g = 1.4 and fails at 1.5.
- 46+8 with the hottest owner lost passes to 1.3, then 2/5 at 1.4.

**Fixed coordinator capacity changed nothing measurable.** Every 26A row passes or fails as before, and the four
46+8 guards hold with the workers frozen at center provisioning.

## 8 · The frontier

| Row | $/month | $/M searches | CPU queue | Disk at 6 GB/s | Missing evidence |
|---|---:|---:|---|---|---|
| 50 q/s Q+3, 46+7, healthy | 26,697.03 | 206.00 | replayed pass (both conventions) | fits (4.89) | evidence reads |
| 50 q/s Q+3, 46+8, named losses | 26,998.11 | 208.32 | replayed pass; guards 205/205 × 4, both conventions | fits (5.12 worst) | evidence reads; production g |
| 50 q/s, combined stress (30% cache, SMT 1.15, no transfer) | - | - | fails at 46, 48 and 50 hosts with 9 judges (judge-bound) | - | more judges |
| 75 q/s Q, 46+9 | 27,299.19 | 140.43 | replayed 5/5 | fits healthy, fails with a loss (6.04) | disk with a loss; evidence |
| 100 q/s Q, 60+12 | 33,341.55 | 128.63 | replayed 5/5 | fits healthy, fails with a loss (6.23) | disk with a loss; evidence |

- **What the bills include.** Both old cost views use the same fleet counts at 50 q/s. All prices are 25B-era USD
  ($301.08 per GPU and $367.08 per host, contingency once), from
  [runs/phase27a/e45-price.json](runs/phase27a/e45-price.json).
- **Erratum.** The 26A "$301.26" has a dated erratum in DECISION-REPORT-26A.md. The 75 and 100 q/s rows were
  re-derived from unrounded components ($27,299.19 and $33,341.55 against the printed $27,299.52 and $33,341.20).
- **C is not in the bill.** Its first-wave cost now passes Rule 5. Its completions (8 × 8 batches, 0.85 MB and 0.9 ms
  each) fit the 50 q/s disk headroom. It is still unserved and unpromoted.

## 9 · Did the fixed 128 quality gate pass? (E46, cached logits)

Lists are sliced in lexical input order before judging, and the full 160 reproduces within 1e−8 on every set.

| Set | R128 − R160 | C128 − C160 | R144 − R160 |
|---|---:|---:|---:|
| Dev MRR@10 | −.0045 | **−.0040** (F24, held) | −.0023 |
| DL19 nDCG@10 | +.0054 | +.0017 | +.0040 |
| DL20 nDCG@10 | −.0110 | −.0071 | −.0016 |

- **The R gate fails.** It allows ≤ .003 loss on dev and ≤ .005 on each DL set; R loses .0045 on dev and .0110 on DL20.
  So the scheduling pilot is not run, and the eighth judge stays.
- Depth 128 would also need a paired 128/160 service trace, which does not exist. Even a pass would have been a
  separate degraded tier.

**Which failure modes still need the eighth judge.** Under both CPU conventions, every named single-host loss at
46+7 misses the 250 ms judge-stage gate in at least one of five seeds. With eight judges, every named loss passes its
205-cell guard.
- Losing one GPU at 46+8 leaves 7 working judges, which is exactly the 46+7 judge capacity: that is the guarded
  "billed − 1" case the replay already models.
- The combined stress needs more judges than nine. No degraded tier was earned.

## 10 · The single next experiment

**A better range router at the same budget, trained and screened on training only.**
- **The headroom.** T7 shows that the per-shard budget already holds 93.8% of the whole-domain top 160 when the ranges
  are chosen well. Champions recover only part of the remainder, and nomination capacity (send 16) adds nothing.
- **The work.** Learn a range ranking from the existing per-range features (stored bounds, mass, router position) to
  maximize H overlap, with the budgets unchanged.
- **Cost:** $0 and about one laptop day. The 14 v1 shards, routes and features already exist.
- **Kill gate:** less than 30% of the remaining H-overlap deficit recovered on training, or more than 2% extra first-wave
  CPU per request.
- **Prerequisite:** none beyond the committed training artifacts. Held-out evaluation only after a separate
  registration.

## Forecasts and gates

Of the 24 forecasts, 16 held and 6 missed (F05 above, F06 and F09 just below, F13, F21 and F22 above). F15 and F16 were
not triggered. The ledger is now 418 evaluated, 311 held, 107 missed. Gate outcomes are in LEDGER.md.

## Measured, replayed, extrapolated, unknown

| Measured | Replayed | Extrapolated | Unknown |
|---|---|---|---|
| E42 first-wave CPU, reads and p99 (104.9M shard, two runner CPUs) | C0 queues for 46-60 hosts from frozen 25B traces | per-host disk demand from per-request reads and the placement | production g, h and fault cost |
| E44 follow-up reads and CPU; SMT and W1 on the 9V45 | historical and matched CPU conventions | bills from 25B-era USD prices | evidence reads |
| E41 to E43 and E46 relevance on v1 (8.8M passages) | guards (205 cells) | 100B pages from 953 shards | judge device time on Blackwell; drive bandwidth |

## Reproduce

```bash
python3 scripts/verify.py --claims-only     # fixtures, mutations, prices, E41/E43/E46/E45 aggregates, E42 rule 5, ledger, claims
python3 scripts/reproduce_27a.py            # one exact command per measured stage, and which inputs are present
python3 python/test_e27a.py; python3 python/e27a_ref.py; python3 python/test_e45.py
```

**Resources.**
- **Spent:** $0.
- **Runners:** two production jobs, 3.25 runner-hours in total, no retries or failed launches.
- **Laptop:** under 0.3 GB of new files and no downloads. GPU unused this round: every logit came from the cache.
- **Exposure:** training labels were used only after routes and records existed. Validation, dev, DL19/DL20 and v2 saw
  no new variant. Dev/DL lists were read only for the cached E46 depth audit and the E41 re-derivation.
