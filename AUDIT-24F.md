# AUDIT-24F: 24E accounting reconciliation and direct boundary tests

Registered 24 Dec 2026, 09:37 UTC, before any new measurement. Directive: [docs/astra-directive-2026-12-24f-followup.md](docs/astra-directive-2026-12-24f-followup.md). Last commit before this audit: e3d8a4c. No job was live.

## 0. State of 24F at registration

- **The original 24F directive is missing.** "ASTRA-24F-Which-128-Should-MiniLM-Read.md" is not in the repository, on the laptop, or in any earlier session record. The follow-up is the first 24F text received.
- **So 24F is neither registered nor started.** No 24F forecast, gate, selector ("Credit"), pin count, budget, loss or capture exists in this repository.
- **This audit is separate.** Nothing here registers, replaces or alters the original 23 forecasts. The gates in follow-up §3 wait for the original file.
- **What runs now** is what the follow-up asks for independently of it:
  - the artifact inventory and preservation (§1);
  - the three boundary forecasts (§2);
  - the accounting audits A, B and C (§3-§5).

## 1. Artifact inventory (GitHub API, 24 Dec 2026, 09:34 UTC)

| Run | Holds | Artifacts | Size | Earliest expiry |
|---|---|---:|---:|---|
| 51045355503 | Stage 5: the 20 index partitions of the 104.9M shard (s5idx-*), build logs, results | 41 | 38.0 GB | **25 Dec 2026, 11:48 UTC** |
| 51286933606 | E13h: the 240-token E13g prefix stores (e13prefix-*), shard logs, results | 41 | 27.3 GB | **26 Dec 2026, 08:57 UTC** |
| 51507384497 | e26-trace: E13g inputs for 1000 × 320 finalists from fixed4-B0%320 | 1 | 0.1 GB | 7 Jan 2027 |
| 51500186535 | e26v2: per-shard arm lists, merged pools, judge parts, topics, results | 23 | 0.2 GB | 7 Jan 2027 |
| 51512329478 | e26ladder: 3M/10M subsets, merged pools, judge parts | 23 | 0.5 GB | 7 Jan 2027 |
| 51501799946, 51507538286 | e26-depth K sweeps (summaries and per-config logs) | 1 + 1 | 55 MB | 23 Jan 2027 |

**Preservation.** [.github/workflows/retain.yml](.github/workflows/retain.yml) copies the Stage 5 and E13h artifacts unchanged into a new run with 90-day retention:
- the same names and the same bytes;
- a sha256 manifest per artifact, taken at download;
- the copy is re-downloaded and checked against that manifest.

This is not a rebuild. It uploads no new content: the same artifacts, in the same public repository. Later workflows take the copy's run id as their `index_run` or store input.

**Compact inputs named in follow-up §1, as of now:**
- accepted shallow replies on the 105M shard: not kept by 24E (the e26-depth artifacts hold summaries and logs only);
- exact B0 320 heads and their E13g inputs: in 51507384497 (fixed4-B0%320; a backend calibration trace, not a Q+1 reserve distribution);
- v1 14-shard K160/K320 arm lists: local, in WSL `~/se-runs/e26/v1`;
- service benchmarks and parent tables: committed in runs/phase24e/service.

No new capture runs until its specification is committed.

## 2. Registered forecasts (follow-up §4, quoted; none observed before this commit)

- **F1.** At 60 peak misses/s, full transfer and the original E26 simulation inputs, worst-seed p99 at 224 with 9 billed GPUs is 235–275 ms.
- **F2.** At the same load, 320 with 13 billed GPUs is 235–275 ms.
- **F3.** At 120 peak misses/s, full transfer, 160 with 11 billed GPUs is 235–275 ms.

**What was already known.** The committed tables (nine bisections over 0-300) give:
- passing lower bounds of 59.77 for F1 and F2 and 119.53 for F3;
- the bisection's last failing midpoints are 60.35 and 120.12 (lower bound + 0.586).

So each forecast cell lies inside a bracket that is already known. The p99 at the exact rate has not been seen.

**Feasibility** is decided only by the original all-seed rule:
- every seed stable, zero drops;
- coordinator and offered GPU utilization below 1;
- every seed's judge-stage p99 below 250 ms.

The forecast ranges do not decide feasibility. These three are not among 24F's 23 and are counted in the ledger as audit forecasts.

## 3. Procedure, audit A: one queue definition at every depth

1. **Reproduce first.**
   - Rerun `python/frontier_24e.py` on the committed inputs and compare with runs/phase24e/frontier/frontier-24e.json.
   - Recompute the first qualifying FIFO and serial counts from the committed parent tables.
   - Recompute E20's counts from runs/phase23c/frontier/archs.json.
   - For 50/75/100 q/s, list separately:
     - the queue minimum (both paths);
     - the cost model's own judge minimum (`e10_cost.quote` judge GPUs in view A, `v7_cost.price` in view B);
     - the final billed count.
   - Search the 24E record for any spare rule, alternative trace or older summary behind the report §4 cells.
2. **Direct cells.**
   - The original E26 inputs: committed service.json, runs/phase20-e20/run/seq-capped.jsonl, seeds 7-11, H2 c² = 4, 1,800 s, one billed GPU down, FIFO and serial.
   - The cells:
     - every (depth, transfer) cell at 60 peak misses/s, with the table's first qualifying count and the count below it;
     - F1-F3 exactly;
     - 160 at 120 with 11 and 12 GPUs;
     - the rates 70, 90, 105 and 140, where they decide a deployment count. These are 50/30% cache, 75/40%, 75/30% and 100/30%, peak = 2 × q × (1 − cache).
   - Coordinator workers:
     - first the old fixed count, `coord_workers(50, 0.40)`, as the bridge replication;
     - then the count the cost model buys at each load, `coord_workers(q, cache)`.
   - Every seed's record is saved.
3. **Boundaries.**
   - For each decided cell, bisect inside the table's bracket until last pass and first fail are ≤ 0.02 misses/s apart.
   - Both ends are run directly, all five seeds.
4. **A consistent path.**
   - Add a parent-queue path for depths 128, 160, 224 and 320, keyed by arm, backend, transfer, trace and schedule.
   - A requested transfer or depth missing from the evidence fails closed. There is no proxy, and no depth multiplier on arrivals.
   - The matched E20 path stays as historical sensitivity.
   - Old and new rates, fleets and prices are published side by side.

## 4. Procedure, audit B: retained, certified, gathered and judged rows

- **Explicit fields per arm** in the frontier:
  - retained K and certified K;
  - gather (maximum and realized);
  - judge count (maximum and realized);
  - the proven repair bound ceil(certified K / m) at m = 4.
- **The repair term** uses certified K, not judge depth. It is charged at K-specific B0 time and bytes: 9.56 ms at 160 and 10.62 ms at 320 (E26a), with 128 and 224 labelled as interpolations until measured.
- **The old common-unit scenario** is replicated beside it.
- **Regression tests** in python/test_costs.py cover:
  - the five arms of follow-up §2B: 32 / 40 / 40 / 80 / 80;
  - an arm whose judge depth differs from its certified K;
  - unchanged 24E outputs on the old path.

## 5. Procedure, audit C: the admission path

**Service traces.** e26_service gains distinct traces:
- genuine prefix128: rows 0-127 of the same requests, measured on the laptop GPU with the E16-opt backend as before;
- H160: needs an H capture on the 105M shard, specified in a committed file before it runs;
- learned 128: needs the 24F selector, so blocked until the original directive arrives.

Shorter pools stay in the workload and are reported separately.

**Per-parent tuples.** Whole requests are sampled, with these fields:
- gathered rows, fetch bytes, gather latency;
- decode, E13g selection, features, tree inference;
- encoding, dispatch, GPU service, return.

They are drawn by whole request, so lengths and costs stay correlated. CPU busy time is kept separate from elapsed waiting. Each phase is counted once. Controls use the same arrival stream.

**The learned selector** is charged its whole input cost before any GPU saving is claimed.

## 5a. Capture specification, audit C (committed 24 Dec 2026 before the run)

[.github/workflows/admit24f.yml](.github/workflows/admit24f.yml) runs on a free runner.

**Inputs.**
- Requests: the 1,000 requests of run 51507384497, the exact fixed4-B0 top 320 on the 104.9M shard. These are the requests whose GPU service the laptop measured, so the coordinator and device costs of one request can be paired by qid.
- Stores and query terms: E13h's 240-token stores and query terms, from the retained copy (run 51557427656).

**Arms.** Genuine prefixes of 128, 160, 224 and 320 rows.
- A parent above 160 rows is sent as its children: rows 0-159, then 160 to d. E20's frame holds at most 160 candidates.
- The coordinator is `se e20-coord --mode sequential` under the 2,946 MiB production cap, with the page cache dropped before each depth.
- 160 runs first and again last, as a drift control.

**Recorded per child:**
- gather + decode;
- E13g selection;
- frame encoding;
- frame bytes;
- round trip;
- the worker's parse and assembly.

A parent's coordinator cost is the sum over its children.

**Not separated by this coordinator:**
- gather from decode;
- fetch bytes;
- dispatch and GPU service, which come from the laptop benchmark of the same requests.

**Exactness.** Every request's selected sequences must equal the trace's selected-320 prefixes. A mismatch voids that depth.

**Use in the queue.**
- The per-parent coordinator cost replaces E20's 160-row cost × d/160, paired with the same request's service lists.
- E20's path stays as the historical bridge.
- No learned-128 arm: its selector is defined in the missing 24F directive.

## Results (24 Dec 2026)

Data: [runs/phase24e/audit](runs/phase24e/audit). Code: [python/audit24f.py](python/audit24f.py) and [python/frontier_24f.py](python/frontier_24f.py), with the gather, strict and direct-count fields in [python/capacity_frontier.py](python/capacity_frontier.py) and paired sampling in [python/e26_queue.py](python/e26_queue.py). The 24E path reproduces byte for byte: frontier-24e.json from the committed inputs, and parent-160.json from the 24F service file.

### R0. Preservation

- **Copies made.** Stage 5 → run 51557419962 and E13h → run 51557427656. All 41 + 41 artifacts were copied with 90-day retention (expiry 24 Mar 2027).
- **Checksums.** Every copy was re-downloaded and matched its sha256 manifest (41/41 per run).
- **Six duplicates removed.** Six first-attempt jobs had uploaded their copy but failed the immediate re-download ("artifact not found": the new artifact was not listed yet). Their unverified duplicates were deleted, leaving one verified copy per name.
- **Nothing was rebuilt.**
- **A disclosure.** The copies hold exactly the files the originals held. That includes e13h-results' `dev.tsv` (MS MARCO dev query text) and the FineWeb token sequences of E13h's selection export. No file was added, and visibility is the same: the same public repository. If Astra counts this as a new upload under the follow-up's restriction, delete that one copy (artifact `e13h-results` of run 51557427656). Later workflows then need a re-derived results artifact once the original expires on 26 Dec.

### R1. Audit A: the queue

**The report §4 cells.**
- The committed parent tables give 7/8/8, 10/10/11 and 14/15/16 as the first FIFO counts at 60 peak misses/s (full / half / no transfer), as the follow-up computed. The report printed 7/8/9, 10/11/12 and 14/15/17.
- No spare rule, alternative trace or older summary exists in the record. The local tables are byte-identical to the committed ones, and E20's tables give 7/8/8 at 160.
- So the half and no-transfer cells of report §4 were a transcription error.
- No published price used them: the frontier read the tables directly. Every billed count in 24E equals the queue minimum.
- The cost model's own judge minimum is always lower: 5 vs 7 at 50 q/s, 9 vs 14 at depth 320.

**Path.**
- At depth 160, 24E's frontier used E20's tables and at 224/320 the E26 parent tables.
- At the six decision rates the two give the same first count at 160, except two cells:
  - 105/s full transfer (E20 10, E26 11);
  - 120/s no transfer (E20 14, E26 13).
- Neither cell is a billed scenario.

**Direct cells.** Seeds 7-11, 1,800 s, H2, one GPU down, every seed saved: [cells.json](runs/phase24e/audit/cells.json) and [decisions.json](runs/phase24e/audit/decisions.json). Billed counts that change:

| Judge depth, rate, transfer | Table first count | Direct count | Worst-seed p99 at the direct count / one below |
|---|---:|---:|---|
| 160, 120/s (100 q/s), full | 12 | **11** | 248.3 / 424.3 ms |
| 224, 70/s (50 q/s stress), none | 13 | **12** | 241.0 / 353.3 ms |
| 320, 120/s (100 q/s), full | 22 | **23** | 212.8 / 250.3 ms (22 fails one seed) |
| 320, 140/s (100 q/s stress), none | > 24 (off the table) | **30** | 245.6 / 284.2 ms |

- All other decision cells equal their tables.
- **Coordinator workers do not matter.** The count bought at each load (43-59 workers) and the old fixed 45 gave identical results in every paired cell: the coordinator never binds.

**F1-F3** (registered at 09:37 UTC, before any of these runs):

| Forecast | Measured | Result | Cell |
|---|---|---|---|
| F1: 224, 9 GPUs, 60/s | 261.5 ms | held | fails |
| F2: 320, 13 GPUs, 60/s | 261.7 ms | held | fails |
| F3: 160, 11 GPUs, 120/s | 248.3 ms | held | passes |

**Boundaries.** [boundary.json](runs/phase24e/audit/boundary.json) gives the last pass and first fail ≤ 0.02 misses/s apart.

**The edge is not one threshold.** The simulation's random stream depends on the rate, because arrival times scale with it, so pass and fail interleave near the edge. Two examples:
- The table's 224 / 9-GPU entry passed at 59.765625/s, yet the same cell fails at 59.77/s.
- The bisected 160 / 11-GPU crossing is 119.93 / 119.95, but 120.00 passes.

[band.json](runs/phase24e/audit/band.json) runs the all-seed rule at 41 rates, ±1 misses/s around each deciding edge:

| Cell | Share passing | Lowest fail | Highest pass | Robust limit (every band rate below passes) |
|---|---:|---:|---:|---:|
| 160, 7 GPUs, full | 0.61 | 62.75 | 64.25 | 62.70 (52.25 q/s) |
| 160, 7 GPUs, none | 0.32 | 49.35 | 50.05 | 49.30 (35.21 q/s at 30% cache) |
| 160, 11 GPUs, full, around 120 | 0.71 | 119.55 | 120.75 | 119.50: **120 passes, but not robustly** |
| 160, 12 GPUs, full, around 120 | 1.00 | none | | ≥ 121 |
| 224, 9 / 10 GPUs, around 60 | 0.15 / 1.00 | 59.10 / none | | 59.05 / ≥ 61 |
| 224, 12 GPUs, none, around 70 | 0.68 | 69.75 | 70.85 | 69.70: **70 passes, but not robustly** |
| 224, 7 GPUs, full | 0.44 | 39.35 | 40.35 | 39.30 (32.75 q/s) |
| 320, 13 / 14 GPUs, around 60 | 0.15 / 1.00 | 59.10 / none | | 59.05 / ≥ 61 |
| 320, 22 / 23 GPUs, around 120 | 0.59 / 1.00 | 119.55 / none | | 119.50 / ≥ 121 |
| 320, 7 GPUs, full | 0.56 | 22.70 | 23.25 | 22.65 (18.88 q/s) |

- **The frozen rule decides feasibility.** At an exact decision rate, the rule's count stands.
- **Two counts are fragile.** The two lower counts that only the exact rate admits are 160/11 at 100 q/s and 224/12 under stress at 50 q/s. A load 0.45 misses/s lower (0.4%) fails them.
- **Recommendation: keep 24E's counts there** (12 and 13). The rule's minimum is reported beside them. This follows the follow-up's instruction not to replace a fleet automatically with a lower count.

**A consistent path.** [frontier-24f.json](runs/phase24e/audit/frontier/frontier-24f.json) builds one:
- E26 parent tables at every judge depth;
- direct counts at the decision rates;
- the direct 7-GPU boundary for 46+7;
- failing closed on a missing transfer (a regression test covers it).

Changes from 24E (fixed profile, same fleet for both views):

| Configuration | 24E | Consistent path |
|---|---|---|
| Q/Q+1/Q+2 at 160, fixed 46+7 judge limit | 53.39 q/s (E20) | 52.72 q/s at the bisected crossing; 52.25 q/s robust |
| Q+3/160 fixed 46+7 | 50.04 (CPU, view A) | 50.04 (CPU, view A) |
| Combined stress, 160, 46+7 | 35.44 | 35.76 (crossing), 35.21 (robust) |
| Q/160 at 100 q/s | $37,012 (70+12) | $36,711 (70+11) by the exact rule; 12 robust |
| Q+3/320 at 100 q/s | $49,567 (96+22) | $49,868 (96+23) |
| Q+3/320 at 100 q/s, combined | not priced (> 24 GPUs) | $63,722 (128+30) |
| Q+3/224 (K320) at 75 / 100 q/s | $37,313 (70+13) / $47,027 (94+16) | $38,048 (72+13) / $47,761 (96+16) (audit B repair term) |
| Q/224 (K320) at 50 q/s, combined | $29,238 (48+13) | $29,671 (50+12) |

All 50 q/s nominal comparators are unchanged:
- Q+3/160: $26,697 (46+7);
- Q+3/320: $29,539 (48+14);
- Q+1/160 stress: $28,768 (50+9);
- Q/160 at 75 q/s: $29,502 (52+9).

### R2. Audit B: rows and repairs

- **Fields.** Every consistent-path arm carries retained K, certified K, gather, judge and the bound ceil(certified K / 4). The follow-up's five rows give 32 / 40 / 40 / 80 / 80, and a regression test checks this.
- **Repair cost.** Repairs are charged at K-specific B0 time:
  - 9.555 ms at 160 (median of 4 repetitions) and 10.62 at 320, both measured;
  - 128 and 224 linear between them, labelled.
- **Effect.** The only frontier change is on the depth-224 arms, which retain and certify 320. Their bound rises from 56 (judge depth) to 80 at 10.62 ms, adding 2 hosts at 75 and 100 q/s (table R1).
- **Unpriced.** Packet reuse and exact-reserve (judge 128 from a gather of up to 320) are listed with their fields and not priced: their selector's input cost belongs to the missing 24F directive.
- **Realized rows** ([realized-v1.json](runs/phase24e/audit/realized-v1.json), v1 exact pools, all arms):
  - at most 6 of 6,980 dev queries have fewer rows than the depth;
  - the minimum is 16 rows, and mean rows are within 0.2 of the depth.
  - These are exact pools. What shallow accepted replies contain is 24F's Gate A question.

### R3. Audit C: the admission path

**Capture** ([admit24f run 51562203332](runs/phase24e/audit/admit), AMD EPYC 7763, 4 vCPU, 2,946 MiB cap):
- the 1,000 trace requests at four genuine prefixes;
- selection identical to the trace on 1000/1000 requests at every depth.

| Depth | Children | Gather + decode | Selection | Encoding | Coordinator mean / p99 | d/160 scaling of the 160 capture | Frame bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| 128 | 1 | 3.51 | 1.48 | 0.065 | 5.06 / 14.77 ms | 5.20 (measured 0.97×) | 49,965 |
| 160 | 1 | 4.53 | 1.90 | 0.073 | 6.50 / 17.31 ms | | 62,440 |
| 224 | 2 | 6.03 | 2.69 | 0.088 | 8.81 / 19.56 ms | 9.10 (0.97×) | 87,450 |
| 320 | 2 | 8.47 | 3.61 | 0.166 | 12.25 / 24.66 ms | 13.00 (0.94×) | 124,881 |
| 160 repeat | 1 | 4.53 | 1.81 | 0.075 | 6.42 / 17.01 ms | drift −1.3% | |

- **E20 bridge.** E20's 160-row capture, on E13h's requests, was 6.53 / 15.44 ms.
- **The d/160 scaling is conservative**, by 3-6%.
- **Not separated:** gather from decode, fetch bytes, and CPU busy time from elapsed time. These are elapsed timings under the cap.

**Whole requests.**
- The GPU service lists are the laptop benchmark's requests 20-999 of the same trace (its first 20 are warm-up), so every request is paired by qid.
- With the captured coordinator cost (no depth scaling) and each request's own service, the decision walk ([captured-160-320.json](runs/phase24e/audit/captured-160-320.json)) gives the same billed count in 16 of 18 cells.
- The two others are 224 / 105/s / none (16 instead of 17) and 320 / 120/s / full (22 instead of 23). Both pass by under 1.6 ms of p99, inside the fuzzy band above.

**Conclusion.** Neither the proportional coordinator nor the independent sampling moves a robust billed count. The coordinator is not the binding stage at any tested load.

### R4. Genuine prefix128 (serving cost only)

**Inputs:**
- the laptop benchmark of rows 0-127 of the trace requests, with a same-session 160-row control (0.805×);
- the GEX45 projection relative to that control, in [service-24f.json](runs/phase24e/audit/service-24f.json), whose 160/224/320 lists are the committed ones byte for byte. Its qids are trace requests 20-999, the benchmark's timed set.

**Queue:**
- a 128-row table ([tables/parent-128.json](runs/phase24e/audit/tables/parent-128.json));
- direct decisions ([decisions-128.json](runs/phase24e/audit/decisions-128.json)): 6 / 8 / 9 GPUs at 50 / 75 / 100 q/s, and 8 / 10 / 12 under stress. These equal the table and the captured walk ([captured-128.json](runs/phase24e/audit/captured-128.json)).
- 6- and 7-GPU edges ([boundary-128.json](runs/phase24e/audit/boundary-128.json)): 68.12 and 85.62 peak misses/s with full transfer.

**Bills:** in DECISION-REPORT-24F §3. Quality is not computed: prefix128 is a 24F control.

**Not run:** the paired-sampling tables (E20's coordinator rows drawn with the same request's service). They were stopped before producing output: the captured-coordinator walk answers the same question directly at every decision cell. No result depends on them.
