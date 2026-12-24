# Registry 25A (round 25A.0)

Committed before any 25A measurement. The machine-readable copy is [docs/registry-25a.json](docs/registry-25a.json).

**Sources.** Kickoff was 24 Dec 2026, 17:10 UTC; the baseline was 4ec0bbd, with no live jobs. Verify the sources with `python -B python/verify_sources.py`.

| Document | Bytes | SHA-256 |
|---|---:|---|
| [overnight cover](docs/astra-directive-2026-12-25a-overnight.md) | 45,555 | 2d675873… |
| [25A](docs/astra-directive-2026-12-25a.md) | 119,631 | 60f6fc24…, as stated in the cover |
| [24F original](docs/ASTRA-24F-Which-128-Should-MiniLM-Read.md) | 72,339 | 5d0f396a…, as stated in 25A |
| Complete handoff | 165,221 | 40da0ab9… |

The committed copies replace one assistant name with "[the implementer]". The verifier restores the exact bytes; the exact originals are kept locally, outside git.

**Artifact action (25A §1).** At 17:20 UTC, artifact `e13h-results` (id 17754933914) was deleted from preservation run 51557427656.
- Identity checked first: repository NishitVSP/searchEngine; workflow `retain` (from dff5de4); source run 51286933606; 52,456,577 bytes; digest sha256:e9c4212e….
- Its per-file hash manifest is kept: [runs/phase25a/sources/e13h-results-copy.sha256.txt](runs/phase25a/sources/e13h-results-copy.sha256.txt). It holds hashes only, no query text.
- Nothing else was deleted. The original run's artifacts, the Stage 5 indexes and the e13prefix stores are untouched.
- [admit24f.yml](.github/workflows/admit24f.yml) no longer downloads `dev.tsv`:
  - it rebuilds the qid → query map on the runner from ir_datasets (first 1,000 dev, next 1,000 warm);
  - it validates qid order and the tokenizer revision;
  - it keeps the 29-id query clip;
  - it takes the store order and query terms from the e26-trace results.

**Disclosure: one cell inspected before registration.** A timing check of `e29_fleet.replay_cell` ran at about 17:27 UTC on one cell: 48 hosts, Q+3/160, View A, σ = 0, seed 7, schedules A, B and pooled.

| Schedule | Nearest-rank p99 |
|---|---:|
| A | 4,373.8 ms |
| B | 3,942.9 ms |
| Pooled | 3,933.9 ms |

That cell belongs to N04 (the B/A ratio at 48 hosts) and N06 (whether 48 hosts pass). Both are therefore registered as **descriptive** and will not be counted as held or missed. No other study output was seen.

**Known arithmetic, not forecasts.**
- The W, C/W and rW/C values of cover §E29 reproduce exactly from the audited inputs: W = 16.05643 core-s per miss, C/W = 60.0482, rW/C = .999197.
- Synthetic checks: plan balance (20 turns at 23 hosts and 26 at 24); 1,000 deadline enumerations; the toy replay; 500 excerpt checks; offset checks; 10,000 E28 pair checks and 100 E28 pool checks; 24F's 4,096 / 464,155 / 2.19e-13.

## Forecasts

**E27 (24F, 23 forecasts).** See [E27.md](E27.md) §3.

**25A (18 forecasts, quoted verbatim):**

| ID | New outcome | Forecast |
|---|---|---:|
| P1 | Genuine Q+3/prefix128 minus Q+3/160, 14-shard v1 full dev MRR@10 | −.008 to −.001 |
| P2 | Same, passage DL20 nDCG@10 | −.016 to +.004 |
| P3 | Same, 138M DL22 nDCG@10 | −.020 to +.002 |
| P4 | Genuine Q/prefix128 minus Q/160, full dev MRR@10 | −.008 to .000 |
| P5 | Actual m4 Q+3 K128/K160 shallow CPU, 105M at 2,946 MiB | .97–1.04 |
| P6 | Actual B0 K128/K160 CPU on that paired session | .90–1.00 |
| J1 | 160, full transfer, 120/s, new 41-point guard plus held-out checks, smallest verified billed count starting at 11 | 11–12 |
| J2 | 224, no transfer, 70/s, same guard starting at 12 | 12–13 |
| J3 | 160, 7 billed, full transfer, highest guarded center tested in 59–66 at step .25 misses/s | 60.0–63.5 |
| D1 | Warm verification on a 4-vCPU runner, release binary prebuilt, 256 pages, median wall time across five complete local fixture checks including one update, excluding the separate full cost replay | 1–45 s |
| D2 | p95 controlled local fetch-to-visible latency on 30 alternating 256-page snapshots, same runner, prebuilt binary | .02–3.0 s |
| D3 | p95 client latency of the local lexical API with ten snippets, 1,000 sequential loopback requests after 100 warm-ups on 256 pages | .2–30 ms |
| L1 | 160 real-judge path on 14-shard v1, p99 / median client time at 2 misses/s, across three paired runs | 1.2–6.0× |
| L2 | Fraction of scheduled requests finishing within 1 s at 5 misses/s on that same real path, including errors in denominator | .85–1.00 |
| R1 | §7 training pilot, mean slots from rank >160 among the final 160 | 1–12 |
| R2 | §7 training pilot, net additional qids with a known positive vs plain 160, over the first 1,600 | −10 to +12 |
| R3 | §7 training pilot, fraction of queries where the bound proves the reserve complete by B320 | .30–.90 |
| R4 | §7 validation if unlocked, Δmacro positive recall@160 against best locked cheap control | −.008 to +.010 |

**Overnight cover (14 forecasts, quoted verbatim):**

| ID | Outcome | Forecast | Status at registration |
|---|---|---:|---|
| N01 | Optimistic pooled bound, View A, 46 hosts, Q+3/160, equal W, H2 60/s, all arrivals, mean miss fraction at 500 ms across 7–11 | .020–.120 | registered |
| N02 | Same at 1,000 ms | .008–.080 | registered |
| N03 | Same 500 ms optimistic bound at 52 hosts | .000–.025 | registered |
| N04 | B/A first-stage p99 ratio, 48 hosts, Q+3/160, View A normalized equal work, arithmetic mean of five seed ratios | .80–1.10 | **descriptive** (seed 7 inspected) |
| N05 | B/A ratio as N04, parent-shared lognormal σ=.75, same factors per arm | .75–1.15 | registered |
| N06 | Smallest tested even index-host count in 46–56 with FIFO rotation, Q+3/160, CPU-only p99 ≤500 ms, mean work, all five seeds, no backlogs growing over thirds by 25A stability rule | 50–56 | **descriptive** (48-host seed 7 inspected) |
| N07 | Rotated vs alternating first-round serialized host reply bytes at K160, 46-host emulation using existing compact host rows, no repairs, if trace permits | 1.00–1.06× | registered; unmeasured unless retained host rows suffice |
| N08 | E30 answerable-query micro coverage at 96 words, contiguous BM25 | .35–.78 | registered |
| N09 | Candidate minus contiguous BM25, absolute coverage | −.06 to +.06 | registered |
| N10 | Candidate minus split BM25, absolute coverage | −.03 to +.09 | registered |
| N11 | Candidate minus article lead, absolute coverage | +.12 to +.55 | registered |
| N12 | Share of eligible queries returning two excerpts | .10–.70 | registered |
| N13 | E30 conditional Rust speed trial, single-page p95 on the fixed cohort, if unlocked | .03–2.00 ms | registered; conditional on the E30 gate |
| N14 | E30 optional article retrieval, actual Rust source recall@4, all eligible queries | .65–.98 | registered; optional |

## Procedures and decision rules

### E29: [python/e29_fleet.py](python/e29_fleet.py), [.github/workflows/e29.yml](.github/workflows/e29.yml), part `bound` and `replay`

**Work per miss W (core-seconds over the fleet).**
- View A is the cost model's own expression: 0.911 × cpu_mult × probe_frac × 0.322 ns × 100e9.
- cpu_mult = (shallow ms + 0.512 router) / B0_160 + 40/953, from frontier_24f.arms.
- View B is V7's model ms at the billed 46-host point × cmb, plus routing, × 953 shards. It is held fixed across host counts, which is labelled and conservative: more hosts would lower model time.

**Arrivals.** queue25a.common_parents / at_rate: H2, c² = 4, 60 peak misses/s, 1,800 s. Seeds 7-11, with 25001-25005 held out.

**E29a.**
- The pooled optimistic deadline bound: every miss may be dropped free, the whole fleet is one divisible server, and nothing else is charged.
- Miss fractions are over all arrivals at 500 and 1,000 ms (N01-N03). An after-warm-up variant drops the first 10% of arrivals and restarts empty.
- A FIFO without rejection is reported beside it.

**E29c.**
- Per-host FIFO with 16 × 1.31 effective cores.
- Schedules: A, alternating full banks; B, the rotation; C, a seeded per-shard coin keyed by (seed, parent, 2900), independent of the arrival and work streams. A pooled all-host control is diagnostic only.
- Host counts 46-56 come from `make_plan(953, hosts/2)`.
- Work: equal (σ = 0), or a parent-shared lognormal exp(σZ − σ²/2) with σ = .25 or .75, from random.Random(500000 + seed).
- p99 is nearest-rank over observations after the first 10%, all queues simulated in full.
- Stability: the last third's mean latency is not > 2× the middle third's (and not > 50 ms), and every host's utilization is < 1.

**Decision (cover).** Rotation is promoted only as a scheduling candidate, and only if all of these hold:
- canonical results match;
- no shard is lost or duplicated;
- mean healthy fan-out ≤ 24 at 46 hosts;
- against the best viable simple schedule, it either saves at least one two-host increment of provisioned cost, or improves matched first-stage p99 by ≥ 5% without losing capacity.

The $26,697 capacity row is not changed silently. If the tested fleet lacks end-to-end p99 evidence, README gets a scope qualifier.

**Not in this round's code:**
- the end-to-end join (index completion → coordinator → GPU queue, cover E29c.5);
- one-host loss (E29c.4);
- read-volume and IOPS checks;
- the three-coordinator phase test.

These are registered as pending. Their code will be registered before they run.

### Queue guard J1-J3: [python/queue25a.py](python/queue25a.py), e29.yml part `guard`

**Requests.** The AUDIT-24F §5a whole-request captures (the trace's requests 20-999, sorted qids), paired by qid with the same requests' GPU service lists (runs/phase24e/audit/service-24f.json). Common random numbers come from `common_parents(seed, 170)`.

**Workers.** The count the cost model buys at the offered load. Seeds 7-11, with 25001-25005 held out at the center and both endpoints.

**Rule per count.**
1. The center and both endpoints on 7-11.
2. Then all 41 points r + i/20 on 7-11.
3. Then the held-out seeds.
4. On a failure, add one GPU, up to three beyond the start.
5. Early stop on the first failing cell.

**J3.** Centers 59-66 in steps of .25, at 7 billed GPUs and full transfer. Report the highest guarded center with no lower tested hole.

The legacy point decisions (AUDIT-24F decisions.json) stay as the historical column.

### E30: [python/e30_evidence.py](python/e30_evidence.py), [.github/workflows/e30.yml](.github/workflows/e30.yml)

**Data.** SQuAD 2.0 dev-v2.0.json, fetched on one runner into RUNNER_TEMP.
- It must be 4,370,528 bytes with SHA-256 80a5225e…; a mismatch blocks the run.
- License CC BY-SA 4.0, with attribution recorded. Aggregates only leave the runner.

**Selector inputs.** Only the question and the joined article (paragraphs joined by two LF). All answerable questions; impossible ones are counted and excluded.

**Arms:**
- lead, density, contiguous BM25 and two-span BM25 (96 whitespace words each);
- the candidate `extract` (96 words, or 2 × 48 on a stride-8 grid);
- the production 280-byte snippet window, from `se snippet-spans`. Its budget differs, so its intervals are scored without the word cap.

**Primary metric.** A returned interval fully contains a gold answer at its exact source occurrence. Reported as micro and article-macro coverage, with the long slice (> 512 words) separately.
- Article-cluster paired bootstrap: 10,000 draws, seed 251004.
- Secondary: words, UTF-8 bytes (mean and p99), best IoU, the two-excerpt share, and selection CPU p50/p95.

**Gate (cover).** All of these must hold:
- the candidate beats **each** of contiguous BM25 and split BM25 by ≥ .010;
- the lower 95% endpoint of each of those two differences is positive;
- on the long slice it loses ≤ .005 to the best control;
- zero invalid offsets or budget violations.

Otherwise the simplest stronger arm is kept and the selection claim retired. N13 (the Rust port) runs only if the gate passes. N14 is optional.

### Genuine prefix128 control P1-P6 (25A §2)

**P1-P4** run after the E27 decisions, or the E27 stop, are sealed.
- Cached 24E same-route top lists, truncated at 128 before judge sorting.
- Per-pair logits and input fingerprints must exist. A missing cohort is reported as unavailable.
- Direct-scoring and tie-order rechecks per 24F §9.

**P5-P6.** One `e26-depth` runner job on the preserved Stage 5 copy (index_run 51557419962), 2,946 MiB cap, interleaved paired configs:
- `E21-Q3-m4@lookahead-heads` at K160 and K128;
- `fixed4-b0` at K160 and K128;
- three repetitions each.

The ratios are paired medians.

### Reviewer path D1-D3, live loop L1-L2, E28 R1-R4

These need code that does not yet exist:
- scripts/verify.py with the update fixture;
- the Rust live subcommand;
- the Rust impact trace.

Each is registered here by its forecast and the directive's procedure (25A §§4, 5, 7). Its implementation is committed before it is measured. E28 runs only after all E27 choices are locked.

## Run manifest

[runs/phase25a/manifest.json](runs/phase25a/manifest.json) records, for each dispatched job:
- run id, commit and expected artifacts;
- start time and last confirmed progress.

## Results through round 25A.2 (24 Dec 2026, runs from abf022b)

These results are summarized with their decisions in DECISION-REPORT-25A.md.

**E29.** Run 51635444151, data [runs/phase25a/e29](runs/phase25a/e29).
- Bound: N01 .0600, N02 .0310, N03 .0128 (all held).
- Replay: N05 .8978 (held). N04 is descriptive at .8769.
- N06 (descriptive): no tested even count from 46 to 56 meets a first-stage p99 ≤ 500 ms with the rotation under View A. At 56 hosts the five seeds give 507-584 ms. 1,000 ms is met from 54 hosts.

**E30.** Run 51635451433, data [runs/phase25a/e30](runs/phase25a/e30). 5,928 answerable questions over 35 articles; 5,945 impossible ones excluded.

| Arm | Micro coverage |
|---|---:|
| Lead | .0304 |
| Density | .5346 |
| Contiguous BM25 | .7088 |
| Split BM25 | .7247 |
| Candidate | .6741 |
| Production 280-byte window | .5287 |

- The gate **failed**: the candidate is −.0348 against contiguous BM25 [−.0429, −.0261] and −.0506 against split BM25 [−.0613, −.0395].
- The selection claim is retired. The simplest stronger arm is the contiguous BM25 96-word window; split BM25 is best.
- Forecasts: N08 and N09 held; N10, N11 and N12 missed; N13 is gated off.
- Every article exceeds 512 words, so the long slice is the whole set.

**Queue guard.** Run 51635444151, part guard. J1 = 12, J2 = 13 and J3 = 61.5 misses/s (all held).

**Disclosure for D1-D3.** A laptop run of `scripts/verify.py` was seen before the runner measurement: 35/35 checks, fetch-to-visible p95 0.10-0.15 s, client p95 1.0-1.6 ms. D1-D3 are therefore descriptive. The runner run is [verify-bench.yml](.github/workflows/verify-bench.yml).

## Round 25A.3 registration: E29c.5 end-to-end screen and the P1-P4 prefix control

**E29c.5.** Code: `e29_fleet.py e2e`, `e2e_join`, with the synthetic timeline test in `checks`.

*Pipeline:*
1. First-stage completion from the per-host FIFO replay (equal work W, View A or B).
2. The coordinator FIFO in readiness order, ties by original ordinal, using each request's captured 160-row cost paired by qid.
3. One-way transfer.
4. 7 billed GPUs (6 active), full transfer, FIFO fan-out.
5. One-way transfer back.

*Run conditions:* the same arrival stream (queue25a's master), seeds 7-11, the first 10% excluded, every parent kept in the denominator.

*Cells:*
- rotation B at 46-56 hosts;
- A and C at 46 hosts;
- both views.

*Screen (exploratory, not the historical contract).* The smallest tested fleet whose five seeds all have end-to-end p99 < 500 ms, with every host utilization < 1. The 1,000 ms result is reported beside it.

*Held-out check and scope:*
- The chosen fleet is then re-run on 25001-25005.
- Snippet service is not measured in this model and is reported as missing.
- No new forecasts: this is a descriptive screen.

**P1-P4.** Code: [python/p_prefix128.py](python/p_prefix128.py), run after the E27 validation choices or the E27 stop are sealed.
- v1: 24E's 14-shard pools and laptop logits for dev, DL19 and DL20.
- v2: 24E's e26v2 merged pools and judge-all, for DL21 and DL22.
- The direct-batch recheck runs on 100 dev prefix128 lists.
- Contrasts: Q+3/128 − Q+3/160 (P1-P3), Q/128 − Q/160 (P4), Q+1, and own-ranker Full (H).
- Paired bootstrap: 20,000 draws, seed 251005.
- Document DL19/DL20 is unavailable: no body-only v1 pools exist.

## E28 pilot result and round 25A.5 registration

**Pilot.** [runs/phase25a/e28/pilot.json](runs/phase25a/e28/pilot.json): the first 400 training ids, Q+3, exact top 320. Every trace row sums to its hit's score exactly.

| Quantity | Value |
|---|---:|
| Unsolved queries with a first positive at 161-320 | 20 |
| Queries with any positive at 161-320 | 23 |
| Pools changed | 349 / 400 |
| Solved: plain → reserve | 263 → 268 (6 entries, 1 loss) |
| R1: mean slots from rank > 160 | **6.545** (held, 1-12) |
| R3: reserve certified by B320 | **.555** (held, .30-.90) |

No stop rule fired, so the pilot **survives**.

**Steps 3-5.** Code: `e28_pilot.py extend`, [scripts/e28-extend.sh](scripts/e28-extend.sh). The run uses all 1,600 training queries, the Q+3 exact top 1,000, and a streamed merge in exact rationals.

*Controls* (each with 144 pinned and 16 chosen):
- plain BM25/160;
- distinct-term coverage, then BM25;
- the same formula with the largest gap (order 1);
- RRF (constant 60) of each term's half-weight ordering.

The selected control is the one with the best training macro positive recall@160; ties favour plain, then the listed order.

*Step 4 (training).* All must hold:
- ≥ 4 net new solved queries against plain;
- macro recall above the selected control;
- identity of the bounded and full reserve.

If fewer than 40% of queries are certified by 320, the cheap-serving claim stops. R2 = net solved against plain over the 1,600.

*Only if step 4 passes:* the locked 400 (SET=t2kval). There, require ≥ 2 net new solved against each of plain and the selected control, and a positive recall delta against both. R4 is that delta against the control.

**Results, steps 3-5** (19:08-20:08 UTC).

Data: [extend-t2ktrain.json](runs/phase25a/e28/extend-t2ktrain.json) and [extend-t2kval.json](runs/phase25a/e28/extend-t2kval.json).

| | Training 1,600 | Locked 400 |
|---|---:|---:|
| Solved: plain / coverage / order 1 / RRF / **E28** | 1,060 / 1,055 / 1,059 / 1,057 / **1,067** | 245 / 241 / 242 / 242 / **245** |
| Macro recall@160: plain / **E28** | .6585 / **.6629** | .6075 / **.6075** |
| Selected control | plain | (locked) |
| Net solved vs plain | **+7** (R2 held) | **0** |
| E28 − plain recall, 95% interval | | **.0000** [−.0125, +.0125] (R4 held) |
| E28 − coverage recall | | +.0100 [+.0025, +.0200] |
| Reserve certified by B320 | .549 | .565 |
| Needs exact scoring beyond 320 | 722 | 174 |
| Examined depth p50 / p95 | 302 / 1,000 | 292 / 1,000 |
| Mean final slots from rank > 160 | 6.75 | 6.99 |
| Reserve CPU p50 / p95 (Python, exact rationals) | 122 / 501 ms | |

**Outcomes.**
- **Step 4 passed on training:** +7 net, recall above plain, and the bounded and full reserve identical on every query. The cheap-serving claim stays open, since .549 ≥ .40.
- **The locked 400 failed its gate.** E28 solves exactly the queries plain BM25/160 solves (245 = 245), and its recall delta against plain is 0.
- **No serving change.** E28 is not promoted, and no rule was tuned after the 400 was read.
- **Remaining mechanism signal:** E28 does beat the coverage control on the 400 (+.010, interval above 0), but coverage was not the selected control.

## Round 25A.6 registration: the live 160 path (L1, L2), before it runs

Code: [python/live160.py](python/live160.py) and `se e17-serve` (crates/se/src/main.rs).

**What it is.** A Python coordinator over 14 Rust shard servers (the v1 shards, C2, `--floor`), with the real MiniLM-L6 fbf9045 judge at fp32 on the laptop RTX 3050.

**Per request, in one process:**
1. Shallow E17 on all shards in parallel: Q+1 domain, m = 4, K = 160.
2. The E23 keyed certificate rule.
3. Exact repairs where needed.
4. The certified top 160.
5. Evidence from a **materialized candidate subset** (the 600 requests' candidate texts; a miss is an error).
6. The 24E v1 assembly.
7. One judge batch.
8. The judge order.

**Workload.**
- 200 warm-up requests: the last 200 ids of the frozen training order, disjoint from the 400.
- Then the 400 validation requests.
- Open-loop exponential arrivals at 2 and 5 misses/s, seeds 7, 8 and 9: three runs at each rate.

**Checks:**
- equivalence: the live head equals the offline exact top 160 on every request, and the top-ten order equals the offline cached-logit order;
- faults: a stalled shard (SIGSTOP) and a killed shard must give explicit errors;
- errors stay in the denominator.

**Forecasts.**
- **L1:** p99 / median client time at 2 misses/s, over the three runs.
- **L2:** the share within 1 s at 5 misses/s, errors included.

**Labels and limits.**
- The router (E21-Q LightGBM) runs offline: routes and budgets are precomputed.
- Network is pipes on one machine.
- There is no frame/CRC layer: the judge is in-process.
- This is not the Rust E20 coordinator path. That path, and the two-child 224/320 path, remain unbuilt.

### 25A.6b addendum, before any validation request runs (training-query checks only so far)

**Pre-run checks, training ids only.**
- **Faults:** a stalled shard and a killed shard both give explicit errors; the healthy head equals the offline head.
- **Smoke, 40 warm-up ids, closed loop, fp32:**
  - certified heads identical 40/40;
  - logits within 6.3e-6 of the offline cache;
  - p50 296 ms, of which GPU 275 ms and shallow + repair 12 ms.

**Coordinator changes since a166199.** Neither changes a ranking.
- A late reply to an abandoned request is discarded rather than mistaken for the current one.
- Evidence is held as each candidate's first 240 token ids (what the judge reads) rather than raw text.

**Second arm, descriptive only.** L1 and L2 are decided on the registered fp32 arm alone; this arm carries no forecast.
- **Why add it:** the registered fp32 eager judge is the quality reference, but it is not the judge the bill prices.
- **What it uses:** the costed E16-opt judge (fp16, len8 padding, compiled, one batch of 160; 91 ms on the 40 smoke ids).
- **How it runs:** the same workload, seeds, rates and checks.
- **What it reports:** its logits are compared with the fp32 cache (expected about 1e-2), as are its top-ten orders.

**Run order:** fp32 at 2:7, 2:8, 2:9, 5:7, 5:8, 5:9; then fp16opt at the same cells.

### Live 160 results (20:19-21:15 UTC)

Data: [runs/phase25a/live160/summary.json](runs/phase25a/live160/summary.json).

**What ran.**
- 14 `se e17-serve` shard processes (Rust; C2; `--floor`), plus the Python coordinator (shallow Q+1, the E23 keyed certificate, repairs, top 160) and the real MiniLM judge, all on the laptop.
- Each run: open-loop exponential arrivals, 200 training warm-up requests, then the 400 validation requests.

| Arm | Misses/s | Seed | Errors | Head ≠ offline | Client p50 / p99 / max, ms | p99 / p50 | Within 1 s | GPU ms | Shallow + repair ms |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| fp32 reference | 2 | 7 | 0 | 0 | 473 / 2,141 / 2,396 | **4.53** | .860 | 291 | 15.3 |
| fp32 reference | 2 | 8 | 0 | 0 | 424 / 1,360 / 1,603 | **3.21** | .907 | 292 | 15.4 |
| fp32 reference | 2 | 9 | 0 | 0 | 436 / 1,405 / 1,597 | **3.23** | .920 | 289 | 15.0 |
| fp32 reference | 5 | 7 | 0 | 0 | 47,301 / 71,124 / 71,770 | 1.50 | **.000** | 310 | 13.4 |
| fp32 reference | 5 | 8 | 0 | 0 | 43,852 / 66,582 / 67,461 | 1.52 | **.000** | 314 | 13.3 |
| fp32 reference | 5 | 9 | 0 | 0 | 49,086 / 72,157 / 73,036 | 1.47 | **.000** | 315 | 13.1 |
| fp16 serving (descriptive) | 2 | 7 | 0 | 0 | 130 / 314 / 678 | 2.42 | 1.000 | 93 | 18.3 |
| fp16 serving (descriptive) | 2 | 8 | 0 | 0 | 108 / 394 / 594 | 3.66 | 1.000 | 91 | 16.7 |
| fp16 serving (descriptive) | 2 | 9 | 0 | 0 | 107 / 332 / 587 | 3.10 | 1.000 | 89 | 16.7 |
| fp16 serving (descriptive) | 5 | 7 | 0 | 0 | 111 / 395 / 581 | 3.56 | 1.000 | 82 | 15.4 |
| fp16 serving (descriptive) | 5 | 8 | 0 | 0 | 109 / 291 / 576 | 2.67 | 1.000 | 82 | 15.5 |
| fp16 serving (descriptive) | 5 | 9 | 0 | 0 | 112 / 514 / 748 | 4.57 | 1.000 | 84 | 15.1 |

**L1 held** (4.53, 3.21, 3.23; 1.2-6.0).

**L2 missed** (.000 in all three runs; .85-1.00).
- The registered fp32 eager reference judge needs 310 ms per request, so 5 misses/s exceeds its 3.2/s capacity and the queue grows for the whole run.
- The forecast assumed a judge that keeps up. The judge the bill prices (fp16 E16-opt, 82-93 ms) completes every request within 1 s at 5 misses/s, but that arm is descriptive.

**Exactness.**
- The live certified head equals the offline exact top 160 on every one of the 4,800 validation requests.
- fp32 logits are within 9.8e-6 of the Gate C cache; one top-ten order differs, a tie within that tolerance.
- fp16 logits are within 0.011 of the fp32 cache.
- No errors and no stale replies.

**fp16 quality** (descriptive, [quality-fp16.json](runs/phase25a/live160/quality-fp16.json); the certified heads of the 400, train2k qrels):
- MRR@10 is .3066 for fp16 against .3070 for fp32, Δ −.0004 [−.0013, +.0002];
- the top-ten set is the same on 398 of 400.
- The fp32 value reproduces Gate C's H160 (.3070).

**Faults** (training ids): a SIGSTOPped shard gives "shard timeout" after 5 s, and a killed shard gives "broken pipe". Neither returns a partial ranking.

**What this is not.**
- One machine, with pipes for network.
- Routes and Q+1 budgets were precomputed by the offline LightGBM router.
- Evidence is a materialized subset (the first 240 token ids per candidate).
- Rust shards with a Python coordinator, not the Rust E20 coordinator.
- 8.8M passages, not 100B pages.
