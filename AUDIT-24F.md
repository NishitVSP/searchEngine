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

## Results

(Appended below with commit times. The historical tables in DECISION-REPORT-24E.md stay unchanged; corrections are appended there with a pointer here.)
