# DECISION REPORT 27B: intervals for routing, spread under a lost host, served champions, evidence reads

Round 27B (REGISTRY-27B.md, registered at 5e69b62 before any measurement). Kickoff 2026-12-27 21:09 UTC (IST 02:39). Code at
782f302 (runner A), 628709d (runner B); results committed with this report. Spend: $0 (two standard free runners, the
laptop, about 0.01 GPU-hours).

## One screen

- **New result (E48).** A range router trained on per-range score intervals recovers **47.4%** of the 47,252 whole-domain
  (H) pages that today's route misses, at the identical number of ranges on every shard-query. Out of fold, 5 folds, training
  1,600. That is 22,387 net hits; the paired bootstrap 2.5-97.5% is .454-.494.
  - The best previous complement C recovers 24.8%.
  - Retraining the old router on the real target (M) recovers 5.9%.
  - Direct same-document witness features (W) recover 45.1%.
  - The interval counts add 2.3 points over W (5th percentile +.018): mechanism gate passed.
  - Actual Rust retrieval reproduces the overlap exactly (231,135 = 231,135).
  - +55 net queries gain a judged positive in the 160 (C: +24).
  - MiniLM MRR@10 rises from .3356 (R) to .3480 (I). C is .3417 and whole-domain H is .3549, so I closes 64% of the R→H
    gap. I−R is +.0124 (5th percentile +.0059); I−C is +.0063 (+.0015).
  - These are training-set cross-validation numbers, not a held-out test.
- **Production (E48 Gate 5), partial.** On the 104.9M-page shard (1,000 Q+3 requests):
  - The serving path's features equal an independent decode, and every served reply equals an exhaustive run on its own domain.
  - Local top-1/top-4 coverage on 256 web queries rises from .313/.327 to .383/.376.
  - The router costs **0.434 ms** per request on one thread, above the 0.164 ms (2%) overhead flag.
  - The CPU/read timing pairs did not run: runner A timed out in a step I under-budgeted. **Production cost is unverified.**
- **Capacity (E49, trace replay + owner model; disk is a model, not a measurement).**
  - Spread lowers the hottest index disk under a known single-host loss.
  - 75 Q on 46+9 ($27,299.19/month): guarded 205/205 in every state, and fits 6 GB/s at the center and upper tick with
    measured evidence. C0 needs 6.03-6.12 GB/s.
  - The registered disk-remedy gate **fails**: spread adds +21% distinct first-wave contacts per parent (limit 15%).
  - The same-quality Q+3 policy is **guarded at 58 q/s on the unchanged 46+8 ($179.59 per million searches vs $208.32 at
    50)**: 205/205 in four states. Its disk fit is a mean-rate model; 1 s bursts on the hottest host exceed 6 GB/s.
  - The 50 q/s combined stress (30% cache, SMT 1.15, no transfer) is index-CPU-bound, not judge-bound. Extra GPUs do not
    fix 46 or 48 hosts; 50+10 is the cheapest guarded row ($29,068.59).
- **Evidence reads (E51, evidence-only proxy).** 3.33 kB per fetched page physical (11.7× logical) in every shape. Depth-160
  calls are slow at p99 (191 ms vs 12.5 ms in batches of 8). The fetcher needs about 2.2 GB of RAM.
- **Served champions (E50).** Only the laptop milestone on a 631K-page v1 shard was reached:
  - served frame = direct on 300 requests;
  - 975 completions exact;
  - 23 rejection and retry cases;
  - U→C→U rollback exact;
  - a corrupted champion manifest refused.
  The production-shard tier was skipped with runner A. The laptop test also found and fixed a real startup hole: the quick
  check now binds the champion manifest to the generation stamp.
- **Audit (E47).** 27A quoted the C 8×8 disk rows beside a no-C frontier (6.042 vs 6.028 GB/s at 75 Q). No pass status
  changes. The matched multipliers were applied per route as reported. The committed 25B trace is gzip but its loader reads
  text; the 27A runs used a gunzipped copy.
- **Ledger:** 437 evaluated (+19), 324 held (+13), 113 missed (+6). Not triggered or blocked: F10, F11, F19-F24.

![Bill vs supported q/s](docs/27b-frontier.png)

*Rows of §4-§6 (`python/e27b_chart.py`). Filled = replay-guarded with the modeled disk fitting; hollow = conditional (a mean-rate disk model, a failed side gate, or a five-seed screen); cross = fails the served-byte disk model.*

## 1 · Which 27A rows used C, which matched scalings applied, did any pass status change? (E47)

- **Disk rows, labels only.** The 27A report's disk figures are the **C 8×8** rows, matched by structured key
  (`runs/phase27b/e47-audit.json`, recomputation difference 0.0 GB/s):

  | Row | Healthy, quoted / no C | Worst loss, quoted / no C |
  |---|---|---|
  | 75 Q 46+9 | 5.767 / 5.754 | 6.042 / 6.028 |
  | 100 Q 60+12 | 5.859 / 5.845 | 6.225 / 6.210 |
  | 50 Q+3 46+8 | 4.889 / 4.880 | 5.121 / 5.112 |

  - The priced frontier excluded C.
  - **No pass status at 6 GB/s changes** (75 and 100 fail with a loss either way; 50 fits). Neither column includes final
    evidence reads.
  - The C completion bytes are the Q+3 measurement on every row; on the Q rows they are a sensitivity.
- **Matched CPU.**
  - The Q+3 rows were composed at 0.686 (`e45-screen-matched-q3.json`).
  - The 75 and 100 Q rows were composed at 0.722 (`e45-screen-matched-q.json`), as reported. Each factor's denominator is the
    matching arm-only trace mean (8.1875 and 5.5576 ms).
  - Two qualifiers:
    - The replay multiplies arm + policy + analysis by the arm's factor although policy and analysis have no W1 of their
      own. The conservative variant (left unscaled) adds 0.083 ms/shard on U and 0.073 on UQ.
    - The repair factor 0.611 is the Q+3 W1. On Q rows it is a proxy.
  - The conservative panel (E49 screen) changes no 75 Q decision: 5/5 everywhere.
- **Traces.** `runs/phase25b/replay/traces.json.gz` is gzip (magic 1f 8b), and `e31_replay._traces` reads plain text, so the
  printed 27A command fails as written. The 27A reproduction (85 identical cells) used a gunzipped copy; 27B reproduces 17
  more cells bit-identically.
- **Guards.** All ten guard panels pass a strict check: exact 41 × 5 grid, unique keys, one arm, worker count, billed and
  loss, finite timings. Six mutations are all caught.

Errata are recorded in `runs/phase27b/e47-audit.json` (`errata`); the 27A text is unchanged.

## 2 · How many of the 47,252 misses did each arm recover? (E48)

Denominator: 47,252 = Σ(|H| − |R ∩ H|) over the 1,600 training queries, with H the whole-domain lexical top 160 over 14
shards. The overlap identity was checked on every query (0 failures) and the T7 oracle reproduces (44,334).

| Arm | Net H hits | G (recovered share) | 95% paired (2.5-97.5) | Folds 0-4 | Gained / lost vs R |
|---|---:|---:|---|---|---|
| R (archived route) | 0 | 0 | | | |
| C (8/64 proposals, archived) | 11,728 | .2482 | .2335-.2636 | .245 .258 .238 .253 .246 | |
| M (old 11 features + position, retrained on top-160 counts) | 2,767 | .0586 | .0507-.0666 | .059 .065 .061 .063 .045 | 5,772 / 3,005 |
| W, E48-Witness (M + direct witness features) | 21,292 | .4506 | .4310-.4701 | .478 .472 .456 .437 .411 | 23,290 / 1,998 |
| **I (W + interval counts and margins)** | **22,387** | **.4738** | **.4535-.4937** | .503 .484 .481 .462 .440 | 24,474 / 2,087 |

- **Coverage of H by true global rank (R → I).**

  | Global rank | R | I |
  |---|---:|---:|
  | top 1 | .883 | .959 |
  | top 10 | .878 | .954 |
  | top 40 | .851 | .935 |
  | top 160 | .815 | .903 |

  Local rank-one coverage is .865 → .945. The learned order does not sacrifice the best hits; it raises them most.
- **Integrity (Gate 0).**
  - The Rust export equals the reference rule on 1,920 dumped ranges.
  - Both endpoints enclose all 4,300,800 local k = 1, 4, 16 counts of the archived local heads.
  - Two label-free builds are byte-identical.
  - The extractor fell back on 0 of 22,400 shard-queries.
  - Every arm keeps every realized domain size.
  - Folds have 320 queries each (no exact duplicates among the 1,600).
- **Q budgets (secondary shadow, same models, not a gate).**
  - At the smaller E21-Q budgets (255,792 ranges vs 322,971 at Q+3), I recovers .404 of the Q deficit, and W .384.
  - I's coverage of H at Q (.851) **exceeds R's at Q+3 (.815)**, with 21% fewer ranges searched.

## 3 · Did the new mechanism beat both controls, and what did it cost? Which gate stopped it?

- **Gate 1, viability: pass.**
  - G(I) = .474 ≥ .300.
  - The 5th percentile is .457 > 0.
  - All 5 folds are positive.
  - Fallback is 0.
  - Global top-10 coverage +.077, local top-1 coverage +.080.
- **Gate 2, mechanism: pass.**
  - I − M = .415 (5th percentile .397).
  - I − W = .0232 ≥ .015 (5th percentile .0177). That is 1,095 hits beyond the witness control.
  - Most of the gain comes from the witness features W, i.e. from using the stored champions' same-document evidence at
    all. The interval counts are a smaller but significant addition.
- **Gate 3, actual retrieval: pass.**
  - The out-of-fold orders were replayed through the archived `e40v1` path on the 14 indexes.
  - Offline overlap = replay overlap = 231,135 (0 identity or domain mismatches, 0 fallbacks, 0 retries).
  - Positive-bearing queries: R 1,060, C 1,084, I 1,115, so +55 net over R (73 gained, 18 lost) and +31 over C.
  - Positive documents that R holds and I drops: 19. The reverse: 76.
- **Gate 4, judge: pass.**
  - The 26A cache was validated on 100 full R lists: 16,000 pairs, 15,086 genuine hits, max |Δlogit| 1.0e−5, 100
    identical top tens.
  - R, C and H MRR@10 reproduce 26A exactly.
  - 3,320 missing pairs were scored at batch 32 (no OOM, 199 MB GPU).
  - MRR@10: I .3480 vs R .3356 (+.0124, one-sided 5th percentile +.0059) and vs C .3417 (+.0063, +.0015).
  - This recommends a separate held-out validation round; it is not one.
- **Gate 5, price: correctness passed, cost unverified.**
  - The all-1,600 refit compiles to a Rust tree walk that is bit-identical to LightGBM (max |Δ| 0.0) with identical
    routes on all 1,432,359 rows. The same holds for three fold models.
  - On the 104.9M-page shard (1,000 Q+3), the sidecar-block features equal an independent decode-all extraction (0
    mismatches).
  - Served replies equal exhaustive retrieval on the model's own domain: 0 mismatches, 2,706 certified-prefix hits.
  - Realized sizes changed 0 times and routes changed on 984 of 1,000.
  - **The incremental features + model + sort cost 0.434 ms per request on one thread**, against the registered 0.164 ms
    (2% of 8.187 ms) overhead flag. That is a flag, not an end-to-end failure: better routes can prune earlier.
  - The five U/I timing pairs and two load pairs did not run (runner A, §10). **F10/F11 were not triggered; production CPU
    is unverified, never a pass.**
- **Train/serve difference found.** The old router's rank features break ties with numpy's default sort. That differs from
  a stable rank on 23,430 of 24,168 tied training vectors. The serving path uses a stable tie rule (by range ID). A
  production version should retrain with the serving rule.

**Prior art and claim limits.**
- Taily estimates shard score tails.
- Dai et al. learn resource selection from exhaustive rankings; M is that control and it is weak here.
- Conjunction and block-max work exploit co-occurrence and bounds.
- The narrow claim: counterfactual per-range counts from four stored champions and residual caps add measurable routing
  value beyond witness features, on this training set. No general theorem or production saving is claimed.

## 4 · How far above 50 q/s on Q+3 at 46 hosts? Does 75 Q pass with one index host and one judge unavailable? (E49)

All replay rows: frozen 25B traces, E31 waves + E29 join + E20/E26 judge, historical convention (SMT 1.31) unless named, 10%
trim, nearest-rank p99, one judge charged as unavailable. The pass rule: utilization < 1, judge p99 < 250 ms,
through-judge p99 ≤ 1 s, no growth.

**Same-quality Q+3/160 frontier, 46 hosts, 40% cache, spread during a known loss.** Healthy C0; losses 0, 10, 23 and the
light host; five center seeds.

| q/s | Least judges passing CPU + judge | Bill (other lines held) | $/M searches | Static disk, served bytes, worst loss, center / upper tick (6 GB/s) |
|---:|---|---:|---:|---|
| 50 | 8 (27A guarded) | 26,998.11 | 208.32 | 4.996 / 5.079 fits |
| 52 | 8 | 26,998.11 | 200.31 | 5.195 / 5.278 fits |
| 54 | 8 | 26,998.11 | 192.89 | 5.395 / 5.478 fits |
| 56 | 8 | 26,998.11 | 186.00 | 5.595 / 5.678 fits |
| **58** | **8** | **26,998.11** | **179.59** | **5.796 / 5.879 fits** (C0 6.020: fails) |
| 60 | 9 | 27,299.19 | 175.53 | 5.995 / **6.079 fails** (direct bytes 5.906 / 5.988 fit) |

- **The highest same-quality rate on the existing 46+8 is 58 q/s**, with static disk including the measured evidence proxy.
  **It is fully guarded: 205/205 healthy (C0) and 205/205 with host 0, 10 or 23 lost (spread).** Through-judge mean p99 is
  595-669 ms and judge p99 at most 241 ms, close to the 250 ms limit.
- 60 q/s on 46+9 is fully guarded on CPU and judge (205/205 in all four states) but fails the served-byte disk at the upper
  tick.
- F18 (CPU-only diagnostic, 46+9 healthy): 60 q/s.
- The 58 q/s guard was added by a dated amendment before any confirmation output (`attempts.json`;
  `e49-confirm-q3amend.json`).

**75 Q/160 on 46+9, one index host lost.**
- Screen: 5/5 in every state for C0 and spread, under historical, matched (0.722/0.611, SMT 1) and conservative (policy and
  analysis unscaled).
- Spread/C0 mean p99 at loss 0 is 0.995 historical (F13). The regression is ≤ +0.04% on every loss under every convention.
- **Full guards, spread incident policy: 205/205 healthy (C0), 205/205 at loss 0, 205/205 at 10, 205/205 at 23.**
- Through-judge mean p99 is 397 ms and judge p99 at most 244 ms.

## 5 · Does spread cut the hottest disk enough after evidence costs?

Owner model on the actual E24 placement: one first-wave owner per shard per turn, both copies distinct, 2 × 953 calls per
survivor per spread cycle. Keyed repairs are 40 modeled contacts. Evidence is 160 winner pages per parent at E51's measured
3.33 kB/page. The table shows the worst single loss, GB/s at λ and λ+1.

| Row | Bytes | C0 center / upper | Spread center / upper | Spread headroom at upper tick |
|---|---|---|---|---|
| 75 Q, 46, 40% | direct | 6.029 / 6.096 | 5.804 / 5.868 | 1.45 MB per miss |
| 75 Q, 46, 40% | served | 6.118 / 6.186 | 5.890 / 5.955 | 0.49 MB |
| 100 Q, 60, 40% | served | 6.304 / 6.356 | 5.990 / **6.039** | −0.33 MB |
| 100 Q, 62, 40% | served | 5.933 / 5.982 | 5.793 / 5.841 | 1.31 MB |
| 50 Q+3, 46, 30% | served | 6.055 / 6.142 | 5.829 / 5.912 | 1.24 MB |

**100 Q/160 (screen, five seeds):** CPU and judge pass 5/5 on 60+12 and on 62+12 under C0 and spread for every named loss
(through-judge mean p99 306-332 ms). On disk, 60+12 needs spread and still fails the served-byte upper tick (6.039); **62+12
fits served bytes even under C0 (5.933 / 5.982)**: $34,075.71/month, $131.46 per million searches, screened, not guarded.
(The named-loss helper of `e31_replay` cannot build its E29 plan at 62 hosts; the same rule was computed on the E24 pairs,
giving hosts 0, 23 and 31 at 60 — the directive's named host 30 differs from this tie-broken rule.)

- **Yes, spread fits where C0 fails, at 75 Q on 46** (direct and served), at the center and the upper tick, including evidence.
- **But the registered remedy gate fails.**
  - Spread contacts 41.2-41.5 distinct first-wave owners per parent vs C0's 34.0: **+21-22%, limit 15%**.
  - The p99 criterion passes.
  - The network and RPC cost of the extra contacts is not modeled.
- **Sensitivities** (75 Q, 46, served, worst loss, spread):
  - 80 modeled repairs: 5.946 / 6.012, which fails the upper tick.
  - 0 repairs: 5.833 / 5.898.
  - A 10% reserve or 4.5 GB/s fails.
  - 7.5 GB/s passes with margin.
  - The evidence skews (10% of shards carry 50% of winners, on the lowest 96 ordinals or the busiest evidence owner) move the
    hottest owner by under 0.01 GB/s at 3.3 kB/page.
- **Caveats.**
  - With evidence, the static disk-worst C0 loss is host 13, a tie with 0 broken by evidence placement. The CPU replays used
    the named losses 0, 10, 23.
  - **Bursts** (exact 25B arrivals; 75 Q, 46 hosts, host 0 lost, served bytes, evidence included). The hottest host
    averages 5.890 GB/s under spread (6.118 under C0). But its 1 s windows reach 9.84 GB/s (p99 8.90) and its 10 s windows
    7.10 (p99 6.71). The disk pass is a mean-rate statement: whether the device queue drains within the latency guard is
    not modeled (`e49-windows-75Q.json`).

## 6 · Cheapest combined-stress configuration at 50 q/s, 30% cache, no judge transfer?

- **Standalone judge guard** (70 misses/s, depth 160, no transfer): 9 judges fail, 10, 11 and 12 pass (F17 = 10).
- **Integrated stress screen** (SMT 1.15, spread during loss), in ascending price:

  | Row | Healthy | Losses |
  |---|---|---|
  | 46+9 | | 0/5 |
  | 46+10, 46+11, 46+12 | 2-3/5 | 0/5 each |
  | 48+10, 48+11, 48+12 | 5/5 | 4/5 |
  | **50+10** | 5/5 | 5/5 |

- **50+10 is the cheapest passing row: $29,068.59/month.** It is fully guarded at 205/205 in all four states (healthy C0;
  spread at losses 0, 3, 38).
- **The extra GPU did not solve the binding problem.**
  - At 46 hosts, going from 9 to 12 judges lowers judge p99 from 218 to 157 ms.
  - Through-judge p99 stays above 1.1 s: the index hosts' first wave at SMT 1.15 binds.
- Disk on 50 hosts fits either way (spread 5.367 / 5.444, C0 5.642 / 5.723 served).

## 7 · What works in the live C path, what is still simulated? (E50)

**Built** (opt-in, default paths unchanged):
- `se e38-serve --engine c` passes U's strict checks plus a champion manifest:
  - the sidecar is streamed against the manifest;
  - the base-file digests are bound to the generation's streamed stamp;
  - without a stamp, every file is streamed.
- Every C request must carry an integer id, the logical shard and the generation. The route must be distinct ranges below nr.
- The reply carries the full 12 + 12n E42 frame as hex with its size, and an explicit coverage status on fallback.
- A bounded outstanding-parent table holds 512 entries per process, 512 KiB, 5 s expiry and explicit release.
- `complete` returns exact sums only for permitted nominees of the same (generation, shard, parent, query). Each score is
  checked inside its [lo, hi]. A missing, expired or changed-query parent is a typed retryable error.
- `se e50-direct` is the direct reference, with independent exact scores (e43_trace).

**Laptop milestone** (v1 shard 0, 631,559 pages, training queries):
- Served frame = direct frame, digest and domain on 300 Q+3 requests; all frames decode and validate.
- Completion shapes by ordinal mod 4: 975 completed docs, 0 score, ID or order mismatches. Median RPC latency is
  0.18 / 0.20 / 0.24 ms for 1 / 4 / 8 docs.
- 23 rejection and retry cases behave:
  - stale or missing generation, wrong or missing shard, a negative id, an oversized shard, route range and duplicate,
    unknown op, k ≠ 160 (all rejected);
  - a foreign or duplicate target is rejected and consumes the parent; the retry is then retryable;
  - changed query, a different parent and expiry give retryable misses;
  - 513 outstanding parents stay bounded at 512;
  - timeout cleanup reaches 0;
  - interleaved completions succeed.
- **Rollback U→C→U:** 200 requests per state.
  - The second U equals the first exactly, and C's digests equal U's.
  - C rejected all three invalid requests.
  - The restarted U took 3.1 ms to be ready and 4.8 ms to its first valid reply on the small shard.
  - A corrupted champion-manifest copy is refused, with the stamp and without it.
- **A real hole was found and fixed here:** before the stamp binding, the quick startup check accepted a champion manifest
  whose base-file digest had been altered.

**Not reached:** the production-shard tier (1,000-request equality on Q+3 and Q, completion RPC at production shapes,
closed- and open-loop U/C pairs, production rollback) and the 14-shard training merge. **F19-F22 not run.** C stays
unpromoted.

## 8 · Evidence: what was measured, what remains unknown? (E51)

**Measured** (runner B 52177923512, AMD EPYC; evidence-only):
- **Stores and trace.**
  - The 20 retained E13h prefix stores match the E24 capture's sha256 and page counts (104,938,071 pages).
  - Trace: the archived E24 Q+C2 requests. Parents 201-1,000 are measured: 68,216 page fetches (85 per parent, not 160),
    64,687 distinct.
- **Correctness:** payload, tokens and order equal the monolithic stores in every shape (68,216 checked, 0 mismatches).

| Shape (2,906 MiB, three rotations) | Physical kB per fetched page | MB per parent | Read amplification | p50 / p99 latency per call |
|---|---:|---:|---:|---|
| depth 160 (one call per parent) | 3.317 | 0.283 | 11.7× | 3.6 / 190.8 ms |
| batches of 8 | 3.318 | 0.283 | 11.7× | 0.54 / 12.5 ms |
| singletons | 3.327 | 0.284 | 11.7× | 0.16 / 2.0 ms |

- **What the numbers mean.**
  - Physical reads are one 4 KiB-class read per small record (~0.28 kB logical). The grouping does not change bytes;
    it changes tail latency per call.
  - The three rotations agree to 0.001 kB/page.
  - CPU is about 0.12-0.13 ms per page.
- **512 MiB sensitivity: infeasible.** The fetcher's own resident memory peaks at ~2.2 GB, so all three cells were killed
  at start.
- **Unknown.**
  - The mixed job (evidence beside the co-resident index, with cache displacement) was not run: peak storage of index
    parts + merged shard + stores on one runner was not established.
  - F23/F24 not run. The disk numbers in §5 use this evidence-only proxy at 160 pages per parent.

## 9 · How do coverage and advantage change over shard-group sizes? (E52)

Windows of 1, 2, 7 and 14 consecutive v1 shards (14 cyclic starts; one set for 14): the canonical merge of the archived local
heads, truncated to 160.

| Shards | Mean pages | R coverage | I coverage | I − R | G_m (share of the window's missing hits) |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.63M | .709 | .778 | +.069 | .238 |
| 2 | 1.26M | .741 | .819 | +.078 | .300 |
| 7 | 4.42M | .793 | .880 | +.087 | .420 |
| 14 | 8.84M | .815 | .903 | +.087 | .474 |

- **Slope of I − R: +.0163 per decade of pages.** The 10,000-draw paired bootstrap (seed 52001) gives 2.5-97.5%
  +.0133 to +.0193. The 14-shard gain is +.087 (+.082 to +.092).
- **The stability screen holds.**
- **Bias:** the models were trained on the 14-shard target and are frozen, so part of the slope can reflect matching the
  training task.
- **Defensible claim.** Within 0.6-8.8M pages per group and this local layout, the routing advantage does not shrink as
  competition grows.
- **Not a 953-shard extrapolation.** At 953 shards the global 160 averages 0.17 pages per shard, against 11.4 here. The
  web-shard local check (§3) is the only evidence at production granularity.

## 10 · Next experiment, misses, untested items, commits, CI, spending

**The single most decision-changing next experiment: E48 on production timing and held-out quality, together.**
- **Runner timing.** Rerun only Gate 5's timing on the 104.9M shard: five U/I pairs on the 1,000 and two on the load
  cohort.
  - Use a check step budgeted for about 55 minutes, or a sampled correctness check.
  - Retrain I with the serving tie rule first.
- **Held-out quality.** A separate held-out judged round at equal budget: the locked 400, then dev and DL19/DL20.
  - Kill gate: paid first-wave CPU ratio > 1.020 or reads > 1.020 at Q+3.
  - Kill gate: held-out MRR@10 I − R < +.005 with lower bound ≤ 0.
- **The Q-budget variant (I at Q).** It covers more of H than R at Q+3 with 21% fewer ranges, so it may be the throughput
  win; test it the same way.
- **Inputs:** the existing Stage 5 artifacts, the committed model, and the training artifacts listed in `inputs.sha`.
- **Cost:** $0, about 2.5 runner-hours plus under 0.2 GPU-hours.

**Forecast misses (6):**
- F02 (W .451 above .06-.35)
- F03 (I .474 above .10-.40)
- F05 (top-10 coverage +.077 above −.010 to +.035)
- F06 (local top-1 +.080 above −.015 to +.050)
- F16 (stress 46+10 loss 0: 0 passes, below 1-5)
- F25 (evidence 3.33 kB/page, below 4-180)

**Held (13):** F01, F04, F07, F08 (55, at the edge), F09, F12, F13, F14, F15, F17, F18, F26, F27.

**Not triggered or blocked (8):** F10, F11 and F19-F22 (runner A timeout); F23, F24 (mixed path not run).

**Gates:**
- E48 Gates 0-4 pass. Gate 5's correctness passes, its CPU is unverified and its overhead is flagged.
- E49 disk remedy fails (contacts +21%). Its p99 and disk components pass.
- E50 nomination-only engineering screen not run.

**Failed attempts and deviations** (`runs/phase27b/attempts.json`):
- The registration commit carried an empty `inputs.sha`; it was restored with the registered digest.
- An invalid all-zero first Gate 4 score (string vs integer IDs) was fixed. R, C and H then reproduce 26A exactly.
- Smoke-test comparator and range-length fixes, on v1 only.
- The champion-manifest hole (fixed before any runner measurement).
- E49 `choose` omitted the static disk screen. A dated amendment, made before any confirmation output, adds 58 q/s.
- The 100 Q stage crashed on a named-loss helper; fixed and rerun.
- **Runner A (52177547766) failed.**
  - The untimed E48 production check needed about 27 minutes per budget against a 40-minute step limit.
  - The Q pass timed out and every later step was skipped.
  - The upload then failed on an empty-glob file name, so the Q+3 check line was recovered from the job log.
  - Not rerun: the failure is not infrastructure-only and a third run is not authorized.
- The 512 MiB E51 cells were infeasible.

**Commits:**
- 5e69b62 registration
- 782f302 E48/E50 implementation and early results (runner A)
- 628709d runner B
- this report's commit (results, verifier, ledger)

**Resources and CI.**
- Runners about 1.4 h of the 9 h cap: A ≈ 70 min, B ≈ 14 min.
- Laptop: the WSL virtual disk grew 2.96 GB (E48 working files ~1.1 GB, release builds, and a Rust toolchain update to
  CI's 1.101 to reproduce its clippy). That is at the 3.0 GB cap. D: free fell from 9.67 to 6.70 GB, above the 6 GB floor.
  Scratch feature copies were deleted afterwards. GPU peak 199 MB.
- No job is running. CI status is in docs/MORNING-27B.md.

**What a reviewer can check in five minutes without trusting a headline.**
- `python3 scripts/reproduce_27b.py --check` runs the 88 offline claims checks (no corpus, GPU or network). Its
  `test_e27b.py` part:
  - recomputes E48's G values from the net hits and denominator;
  - re-derives Gates 1-4 from the published aggregates;
  - recomputes the E52 slope from the four coverages;
  - checks every E49 cell file's pass counts;
  - refuses ten corrupted variants (a tampered G, a suppressed failed gate, a spoofed exactness count, a wrong price,
    a duplicate cell and more).
- The single assumption that would most change the conclusion is that the Witness/I gain survives on held-out queries.
  Everything here is 5-fold cross-validation on one training set.
