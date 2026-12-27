# REGISTRY-27B: range routing from competing score intervals, spread under a lost host, served champions, evidence reads

Registered 2026-12-27 21:30 UTC (IST 28 Dec 03:00), before any 27B measurement. Kickoff T0 = 2026-12-27 21:09:00 UTC
(IST 02:39). Window T0 + 8 h = 05:09 UTC. Last new runner dispatch T0 + 4 h 40 = 01:49 UTC; every job must be expected
to finish by T0 + 6 h 55 = 04:04 UTC; the last 65 minutes are for the report, claims, push and CI.

Anchors: 27A registration 0bb4d12, 27A results de95cca, tip c37bd60 (a report-only CI line after de95cca; no code
change). Ledger before this round: 418 evaluated, 311 held, 107 missed. The 71 claims of `scripts/verify.py
--claims-only` pass at c37bd60 (26.2 s) and the 27A fixtures (`e27a_ref`, `test_e40`, `test_e45`, `test_e27a`) pass.

Defaults unchanged this round: U at Q+3/160 is the 50 q/s reference, Q/160 the separately labelled throughput policy,
46 index hosts + 8 billed judges ($26,998.11/month) the historical named-loss row with one judge always charged as
unavailable; the 46+7 healthy row is kept. Nothing is promoted (not C, not a new router), no quality threshold relaxed.

## What is tested

| Track | Question | Evidence class |
|---|---|---|
| E47 | Do the 27A capacity rows (C vs no-C) and the matched CPU scalings reproduce from their saved inputs and specs? | audit of committed artifacts |
| E48 | Can per-range competing score intervals, computed from the four stored champions and residual caps, route a fixed budget better than retraining the old router on the real target? | exact offline overlap, 5-fold out-of-fold on training 1,600 |
| E49 | Does the existing 25C spread schedule (C0 healthy, spread during a known single index-host loss) lower the hottest owner's disk demand enough for 75 Q on 46 hosts, the 50 Q+3 combined stress, a higher Q+3 rate and 100 Q on 60? | trace replay + analytical owner model |
| E50 | Can the exact E42 champion frame be served from the E38 handler behind an opt-in engine, with exact completions and a measured return to U? | runner measurement |
| E51 | What do final evidence (240-token prefix) reads cost per fetched page, alone and next to the index? | runner measurement |
| E52 | How does routed coverage of the fixed global 160 change when the 14 v1 shards are regrouped into 1, 2, 7 and 14? | exact offline merge of archived local heads |

## E48 protocol (fixed before any feature or label is computed)

Inputs (training 1,600 only; digests in `runs/phase27b/inputs.sha`, digest of that list
`2fc6c011934aae6d636f6dcf02fed3a089d5494c73801dae1d6425959e2e3937`): `~/se-runs/e27/t2ktrain.tsv`; per shard s = 0..13
`~/se-runs/e40/t2ktrain-{s}.json` (score unit, docs, density-scaled cutoff) and `.jsonl.gz` (archived per-shard
records: repaired routed head `b0`, local whole-domain head `h`, domain, champion frame); `~/se-runs/e27/t2ktrain/w/{s}/`
`q.route` (original route) and `q.feat.jsonl` (ub, mass per range); indexes `~/se-runs/e23b-v1/p{s}/idx`. The old
router model is identical on all 14 shards. Never called: `router.write_queries`, `router.load` (it reads the rank
label side file), ir_datasets. The 400 validation queries, dev, DL19-22, v2 and document judgments stay closed.

Definitions. Global key (−score × unit_s, s, doc). H = the global top 160 of all 14 local heads. Range of a doc =
doc // ceil(docs_s / 64). y(q,s,r) = number of H docs in range r of shard s. The realized budget b(q,s) = the archived
domain size; eligible ranges = ub > 0. Every arm takes the first b eligible ranges of its order (model score
descending, then original route position, then range ID); the zero-budget "unbounded" convention never applies to a
learned order. Overlap(X,q) = Σ_s Σ_{r∈D_X(q,s)} y(q,s,r) (exact because every H doc has at most 159 better docs in
any subset). G(X) = Σ_q [overlap(X,q) − overlap(R,q)] / 47,252.

Features (fixed order; B = max(1, max ub); n = ranges; p = route position; b = realized size):
- M (13): the 11 historical router statistics from `router.features(ub, mass)` unchanged, p / max(n−1, 1), b / n.
- W = E48-Witness (29): M + L at ranks 1, 2, 4, 8, 16 / B; U at the same ranks / B; S / B; log1p(observed docs);
  log1p(triples); log1p(docs with ≥ 2 distinct terms); max second-largest weighted term contribution / B;
  sum of the first four L / (4B). Absent ranks pad with 0.
- I (41): W + for k in (1, 4, 16): lower_count/k, upper_count/k, (own best L − outside k-th U)/B,
  (own best U − outside k-th L)/B; nonexistent outside score pads with 0.

Interval rule (new Rust `se e48-export`, crates/se/src/e48.rs): all nonempty ranges of the shard (no excluded domain),
E40 width four: short lists (df < cutoff) contribute every posting; a long list contributes its four best postings
per range by (impact desc, doc asc) and the fifth impact as residual cap. Per observed doc L = Σ observed weighted
impacts, U = L + Σ caps of terms not observed for it; unobserved pages lie in [0, S], S = Σ caps. Per range the best
16 L keys and best 16 U keys (keys (−score, doc), zero scores excluded; up to 16 unobserved docs at S with the smallest
unused IDs inside the range). lower_count_k = own L keys among the first k of (own L ∪ all other ranges' U);
upper_count_k = own U against all other L. More than 16 query lists or more than 32,768 triples over all ranges is a
fallback: that shard keeps the original route. Arms R (archived route), C (archived 8/64 proposals), M, W, I; all
learned arms are route-only.

Training: LightGBM 4.7.0 Poisson, the exact parameters and 48 rounds of the directive (seed 48011, deterministic,
2 threads, no early stopping, no search), one model per arm per fold over all shards, one row per eligible range
(including zeros), no query/shard/range ID features. Folds: queries grouped by E38 normalization
(`" ".join(re.findall("[0-9a-z]+", text.casefold()))`) and equal query IDs; groups sorted by SHA-256 of
`27B-E48/` + normalized text (ties: smallest ordinal), each assigned to the fold with the smallest current query count
(ties: lowest fold). Out-of-fold predictions generated once.

Statistics: 20,000 paired whole-query draws, the 27A xorshift32 index stream with seed 48051, numerator and
denominator of each ratio resampled together; nearest-rank 2.5/5/95/97.5 percentiles; five fold values. Conditional
training diagnostics, not a new test set.

Gates (in order; each failure stops only the branches that depend on it):
- Gate 0 integrity: R reproduces (missing H 47,252, T7 oracle gain 44,334, visited 322,971), the overlap identity
  holds on every query, joins and folds exact, feature file built without label inputs (two builds, equal digest),
  every arm keeps every realized size, every local k = 1, 4, 16 count of the archived local heads lies inside both
  endpoints, ≥ 1,000 randomized miniature interval checks plus ties, empty lists, repeated terms, 16/17 lists,
  32,768/32,769 triples and final partial ranges.
- Gate 1 viability: G(I) ≥ .300 (≥ 14,176 net H hits), paired 5th percentile of G(I) > 0, positive net gain in ≥ 4/5
  folds, fallback ≤ 1% of 22,400 shard-queries, global top-10 coverage loss vs R ≤ .002, local rank-one coverage loss
  ≤ .002. Coverage at global ranks 1, 10, 40, 80, 160 reported.
- Gate 2 mechanism (after Gate 1): G(I) − G(M) ≥ .030 and G(I) − G(W) ≥ .015, each paired 5th percentile > 0.
- Gate 3 actual retrieval (after Gate 1): Rust replay of out-of-fold orders on the 14 indexes; ≥ 10 net new
  positive-bearing queries over R and ≥ C, no proof violation, H overlap not below the offline prediction.
- Gate 4 judge (after Gate 3): cache validation (100 lists, 16,000 pairs, ≥ 300 hits, max |Δlogit| ≤ 1e−4, identical
  top tens); I − R MRR@10 ≥ .006 with one-sided lower > 0 and I − C ≥ .001 with lower ≥ −.001.
- Gate 5 price (after Gate 1): all-1,600 refit for timing only; Rust tree walk equals LightGBM; Stage 5 five U/I pairs
  + two load pairs; paid CPU, Rust CPU and reads ≤ 1.020, p99 ≤ 1.10, ≥ 4/5 CPU ratios ≤ 1.05. Native features plus
  ranking > 0.164 ms on production traces flags overhead risk.
- If I stops at Gate 1 or 2: the fixed no-training postmortem from the same arrays (buckets by lower-count > 0,
  upper-count = 0, router-position quartile, overlapping terms; ties, interval widths, exact-count fraction).

## E49 protocol

Control C0 in both states; challenger C0 healthy, `e34_plan.survivor_plan(packed=False)` spread during a known
persistent single index-host loss (turn zero primary; offsets one and half-cycle on one fixed seed as phase
sensitivity). Placements from `e24_place.plan`; both lexical copies and evidence owners validated. Owner model:
python/e49_capacity.py (`owner_load` of the directive, plus sensitivities 0/40/80 repairs, 3/4.5/6/7.5 GB/s, 0 and
10% reserve, nominal and lower cache, historical direct and served f; evidence uniform and 10%-of-shards-carry-50%
skew, both on the lowest 96 ordinals and adversarially on the busiest evidence owner). Replay: python/e49_replay.py
reproduces E34 with device costs off before any new cell; 1,800 s arrivals, 10% trimmed, nearest-rank p99, common
random numbers. Screen seeds 49101-49105 (center), confirmation seeds 49201-49205 at ticks −20..+20 / 20 about the
exact peak miss rate. Screen order: (1) 75 Q/160 46+9, C0 vs spread, healthy and lost 0, 23, 10 (+ any different
static worst owner), both CPU conventions; (2) 50 Q+3/160 combined stress (30% cache, h = 1.15, no E16 transfer) from
46+9, then 46/48/50 × 10/11/12 billed judges in ascending price, standalone judge screen first; (3) Q+3/160 at 52, 54,
56, 58, 60 on 46 hosts with 8, 9, 10 judges at 40% cache; (4) 100 Q/160 on 60+12, 62+12 if disk fails. A screen needs
5/5 in every state; screen choices are frozen and hashed before their confirmation is read. Pass: complete parents, no
drops, utilization < 1, E34 no-growth, standalone and integrated judge p99 < 250 ms, through-judge p99 ≤ 1 s, valid
placement, bandwidth with all known terms. Disk remedy pass: a 75 Q spread row passing where C0 fails nominal 6 GB/s
including the upper tick, ≤ 5% matched mean center p99 regression on each named loss, ≤ 15% extra mean distinct
first-wave contacts. Prices from the existing price functions (anchors $26,998.11 46+8, $27,299.19 46+9,
$27,600.27 46+10, $27,901.35 46+11, $28,202.43 46+12, +$734.16 per two index hosts), recomputed per row.

## E50 protocol

`se e38-serve --engine c --champion-manifest PATH --champion-io random --logical-shard S` (crates/se/src/e50.rs):
the same strict checks as U plus the bound sidecar manifest; the reply carries the full 12 + 12n E42 frame as lowercase
hex with its true wire size; every request carries request ID, logical shard, generation, query and route/budget;
malformed, stale or foreign requests are rejected; a bounded completion table (512 entries per shard process, 5 s
expiry, explicit release) for exact selected completions. Runner A on Stage 5: 1,000 Q+3 and 1,000 Q direct-vs-served
equality; completion shapes cycling ordinal mod 4 (none, first, first four, all eight); three closed-loop pairs over the
1,000 and three open-loop pairs on the 2,000 load cohort at 85% of the slower median closed throughput (seeds
50101-50103), 2,906 MiB, 4 workers, queue cap 256; U→C→U rollback with 200 fixed requests per state. Nomination-only
screen: zero disagreements, median C/U CPU ≤ 1.10, reads ≤ 1.05, intended-arrival p99 ≤ 1.25, throughput ≥ .95, no OOM
or swap. C stays unpromoted whatever the result.

## E51 protocol

Runner B (python/e51_account.py, scripts/e51-runner.sh). Peak storage accounting decides between the mixed job (20
Stage 5 parts + 20 evidence stores, delayed evidence reads at lag 16 after the U request, best one or best eight local
winners, priority Q one, Q eight, Q+3 one, Q+3 eight, three AB/BA/AB rotations) and the evidence-only job (archived
E24 requests, 200 warm-up + 800 measured parents, depth-160 original grouping vs batches of eight vs singletons, three
cyclic rotations, 2,906 MiB and a 512 MiB singleton sensitivity). Leaf-device read bytes per fetched page with pre/post
snapshots; ≥ 500 pages per primary pair in mixed mode; payload, tokens and order checked against an untimed reference.

## E52 protocol

python/e52_scale.py on the archived local heads and the arms' domains (R, C-free; I only if E48 Gate 0 passed):
windows of 1, 2, 7, 14 consecutive logical shards (14 cyclic starts; one set for 14); per window and query the
canonical merge truncated to 160; coverage = Σ overlap / Σ head size; slope of coverage(I) − coverage(R) against log10
mean window pages; 10,000 paired whole-query draws, xorshift32 seed 52001. Stability screen: 14-shard gain > 0 and
slope ≥ −.005 per decade ("uncertain" if the 5th percentile is below).

## E47 audit (checks, not forecasts)

python/e47_audit.py: rebuild the 27A no-C and C rows of `e44_capacity.py` from `runs/phase27a/e44-summary.json` by
structured keys (policy, loss, repair method, C mode); establish from the saved specs and invocations which
first-wave and repair multipliers the E45 Q rows used (0.722 vs 0.686) and whether the 25B trace path is gzip by magic
bytes; strict reproduction checks (exact lengths, key sets, missing seed, shifted rate, wrong arm or worker count,
extra row, nonfinite timing). An erratum only for confirmed discrepancies.

## Forecasts (inclusive intervals, full precision)

| ID | Endpoint | Forecast |
|---|---|---:|
| 27B-F01 | E48 out-of-fold G(M), Q+3, training 1,600 | −.06 to +.15 |
| 27B-F02 | E48 out-of-fold G(Witness) | +.06 to +.35 |
| 27B-F03 | E48 out-of-fold G(I) | +.10 to +.40 |
| 27B-F04 | G(I) − G(Witness), same predictions and denominator | −.010 to +.050 |
| 27B-F05 | I − R fraction of true global top-10 hits covered, pooled | −.010 to +.035 |
| 27B-F06 | I − R local top-one coverage, pooled over nonempty (query, shard) heads | −.015 to +.050 |
| 27B-F07 | New all-range extractor fallback count on 22,400 training shard-queries | 0 to 30 |
| 27B-F08 | If Gate 1 passes: I − R net positive-bearing training queries after actual routed retrieval | +5 to +55 |
| 27B-F09 | If Gate 3 passes and scored: out-of-fold I − R MRR@10 | −.002 to +.014 |
| 27B-F10 | If production I measured: median paired paid first-wave CPU ratio I/U, Q+3, primary 1,000 | .98 to 1.09 |
| 27B-F11 | Same production group: median paired physical read ratio | .96 to 1.08 |
| 27B-F12 | If 256 top-16 web cases available: pooled local top-four coverage I − R | −.030 to +.060 |
| 27B-F13 | E49 spread/C0 ratio of mean through-judge p99 across five center seeds, 75 Q, 46+9, lost 0, historical CPU wave model | .97 to 1.10 |
| 27B-F14 | Same 75 Q spread treatment: passing integrated center cells among five historical seeds | 3 to 5 |
| 27B-F15 | Same 75 Q spread treatment: guard successes at lost 0 of 205 historical CPU/queue cells, if run in full | 180 to 205 |
| 27B-F16 | Combined stress 50 Q+3, 46+10, loss 0, spread, h = 1.15, no transfer: center integrated passes of five, if run | 1 to 5 |
| 27B-F17 | First passing billed judge count in 9..12, standalone 70 misses/s full-depth no-transfer guard (13 = none) | 10 to 11 |
| 27B-F18 | Highest passing healthy Q+3 rate in 50..60 step 2 for 46+9, five historical integrated center cells, 40% cache, excluding disk, if the grid completes | 54 to 60 q/s |
| 27B-F19 | E50 median paired served C/U CPU at .85 offered load, Q+3 nomination plus release | .98 to 1.12 |
| 27B-F20 | Same open-loop group: median paired intended-arrival p99 ratio | .80 to 1.30 |
| 27B-F21 | Same open-loop group: median physical read ratio | .97 to 1.06 |
| 27B-F22 | New C server median end-to-end latency (ms) of the nonempty eight-doc completion RPC, production Q+3 shape test (≥ 100 complete requests, verified IDs) | .3 to 18 |
| 27B-F23 | E51 mixed Q single: median incremental decimal kB per fetched page | −30 to 210 |
| 27B-F24 | E51 mixed Q eight: median incremental decimal kB per fetched page | −10 to 150 |
| 27B-F25 | E51 evidence-only singleton, 2,906 MiB: median physical decimal kB/page, if collected | 4 to 180 |
| 27B-F26 | E52 baseline R coverage at m = 1, pooled top-160 windows | .38 to .77 |
| 27B-F27 | E52 I − R coverage slope (absolute fraction per 10× pages) | −.030 to +.080 |

Conditional rows whose condition fails are "not triggered", not held or missed. Gates, identities, the 6 GB/s
arithmetic and previously observed baselines are never counted as forecasts.

## Limits

$0: no rentals, paid runners, paid APIs, Colab, new corpora, new models, new query mining or uploads of raw data.
Laptop: one heavy WSL process group at a time, ≤ 5 GiB including children; GPU ≤ 3.5 GiB and ≤ 1 GPU-hour;
HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1; ≤ 3.0 GB new physical disk and ≥ 6 GB free on D:. Runners: at most two
planned standard jobs (A: E50 [+ E48 pair if earned], B: E51), 9 runner-hours combined including at most one
infrastructure retry, each timeout min(300 min, remaining budget). Public artifacts: aggregates, digests and anonymous
ordinals only; no text, queries, qrels, token buffers, postings or candidate lists. Amendments are dated and precede
the run they affect; failed attempts are kept in `runs/phase27b/attempts.json`.

## Files

crates/se/src/e48.rs, e50.rs, e51.rs; python/e47_audit.py, e48_train.py, e48_eval.py, e49_capacity.py, e49_replay.py,
e50_client.py, e51_account.py, e52_scale.py, test_e27b.py; scripts/e48-local.sh, e50-runner.sh, e51-runner.sh,
reproduce_27b.py, verify.py; .github/workflows/e50-served.yml, e51-reads.yml; runs/phase27b/*; DECISION-REPORT-27B.md,
docs/MORNING-27B.md, LEDGER.md. Machine-readable copy: docs/registry-27b.json.

## Results (appended 28 Dec 2026 after the runs; the protocol above is unchanged)

Full account: DECISION-REPORT-27B.md. Aggregates: runs/phase27b/ (summary.json lists every file).

| ID | Measured | Status |
|---|---:|---|
| 27B-F01 | .0586 | held |
| 27B-F02 | .4506 | missed (above) |
| 27B-F03 | .4738 | missed (above) |
| 27B-F04 | .0232 | held |
| 27B-F05 | .0767 | missed (above) |
| 27B-F06 | .0797 | missed (above) |
| 27B-F07 | 0 | held |
| 27B-F08 | 55 | held |
| 27B-F09 | .0124 | held |
| 27B-F10, F11 | not measured: runner A timed out before the pairs | not evaluated |
| 27B-F12 | .0488 | held |
| 27B-F13 | .9952 | held |
| 27B-F14 | 5 | held |
| 27B-F15 | 205 | held |
| 27B-F16 | 0 | missed (below) |
| 27B-F17 | 10 | held |
| 27B-F18 | 60 | held |
| 27B-F19-F22 | not measured: runner A timed out | not evaluated |
| 27B-F23, F24 | mixed job not attempted | not evaluated |
| 27B-F25 | 3.327 kB/page | missed (below) |
| 27B-F26 | .7093 | held |
| 27B-F27 | .0163 | held |

Gates: E48 0-4 pass, Gate 5 correctness pass / CPU unverified / overhead flag (0.434 ms); E49 disk remedy fails on
contacts (+21%); E52 stability holds. Deviations and failed attempts: runs/phase27b/attempts.json.
