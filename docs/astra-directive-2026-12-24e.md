# Astra 24E — Decide routing and judge depth on comparable evidence

*(Saved verbatim as received, 24 Dec 2026, ~03:15 UTC; the implementer's name is redacted as "[the implementer]".)*

**24 Dec 2026 · Directive for [the implementer].** Source reviewed at [d4429b3](https://github.com/NishitVSP/searchEngine/tree/d4429b3fcb82df2c3e1a954b7d67587daa9173ad). Check newer HEAD and any live jobs before starting. Preserve all previous preregistrations and results. Use a single repository writer and the existing authorized workflow. Proceed through the gates below without waiting for another routine decision. No paid resources. No new model or full corpus download on the laptop.

## 1. Decision

**Authorize one paired 14-shard v2 run, with a broader, more useful design. First dispatch the production-size depth benchmark while the index exists.** D8 already tested Q+3/320 on certified pools. The new run is to obtain complete identical query coverage, equal-depth controls and Q+1 and Q+2 in the same experiment. Do not describe the combined point as untested.

- **Nominal quality candidate at 50 average q/s: Q+3, 160 judged, m=4, C2, 46 AX102 index hosts and seven billed judge GPUs.** Its current fixed-model estimate is about $26,697/month, identical to Q/160 there. Keep Q/160 as the rollback and throughput configuration. Do not change the user-facing default until §7 passes.
- **Constrained or stressed traffic: retain Q/160 as the low-cost reference.** Test Q+1/160 as the quality upgrade under stress. Its current $29,502 combined-stress estimate costs about $2,202 more than Q's $27,299. It does not dominate Q.
- **Q+2 deserves a complete comparison.** It kept about 90% of Q+3's dev1k improvement (.0113/.0125) with about 68% of the incremental CPU (.248/.365). Q+3 still has a larger DL19 point gain. These are development clues from an already viewed sample.
- **Depth 320 stays experimental.** Also assess 192, 224 and 256. They may recover much of the tail gain for fewer GPUs. The previous price for Q+3/320 is a scenario with unmeasured components.
- Keep the 44-host design conditional. E23b selection and E20b splitting remain retired as tested. Keep the tie fix. No further work on those branches during this round beyond regression controls.
- The optimization goal is the Pareto frontier of relevance, sustainable q/s and complete monthly cost. Retain the historical $30k and .010 comparisons as diagnostics. Neither is a universal adoption requirement. Higher-quality points over $30k may be worthwhile.

## 2. Correct the record immediately, preserving the old records

Append a dated correction to DECISION-REPORT-24D.md, docs/MORNING-24D.md and E25-DIAG.md. Update any public headline that repeats the mistake. Old timestamped prediction and measurement rows stay intact.

### The depth comparison

H at depth 320 (runs/phase24-dec/dl22/e25-depth.json) means MiniLM over the full-domain BM25 top 320. Q+3 at 320 (runs/phase24-dec/dl22/e25-depth-Q3.json) must be compared against this for same-depth parity. Keep Q+3/320 versus H/160 as a differently budgeted comparison.

| Set | H/320 | Q+3/320 | Possible full-set H minus Q+3, conditional on these scores |
|---|---:|---:|---:|
| DL21 | .65798965 on 52/53 | .64998423 on 53/53 | −.00441 to +.01446 |
| DL22 | .54003236 on 75/76 | .49537987 on 75/76 | **+.03091 to +.05722** |

Since each query score lies in [0,1], fill every missing H value with 0 and missing Q+3 with 1 for the smallest gap, and reverse for the largest. These are deterministic coverage bounds, not confidence intervals. The omitted query identities need not match. They apply to completing the reported cohorts with the other scores held fixed. A fresh run with changed ranking semantics can differ.

```python
def complete_gap(n, h_count, h_mean, q_count, q_mean):
    a = h_count * h_mean - q_count * q_mean
    return ((a - (n - q_count)) / n, (a + (n - h_count)) / n)

dl22 = complete_gap(76, 75, .5400323621176922, 75, .49537987386142485)
assert .03090 < dl22[0] < .03092 and .05721 < dl22[1] < .05724
```

**Retract the same-ranker near-parity claim for DL22.** Even completing the missing results in the most favorable possible way cannot reduce that observed equal-depth gap to .010. DL21 remains unresolved by the coverage bounds. Do not infer additivity by adding two effects measured on different queries. Estimate the interaction in §5.

### Other corrections

1. The v1 routing increment trial is **dev1k on 14 shards**, not all 6,980 queries on the original layout. Report the exact cohort and comparator (.3290 baseline there). Never add .0125 to the separate .3272 result. The Q+3 transfer already passed its registered average rule. Its DL22 delta +.0020 has a paired interval [−.0124,+.0151], consistent with either sign.
2. State that Q+3 requires about 36% more measured first-stage CPU and 28% more reads, with 34–47% higher measured shard p99. The fleet count was unchanged only at a specified operating point. At 75 average q/s nominal, the reported Q, Q+1, Q+2 and Q+3 bills are about $29,502, $31,704, $33,907 and $36,109. The nominal Q+3 premium is $6,607 at 75 and $8,076 at 100.
3. The quoted 76.3 and 59.4 q/s are **maximum average rates on resized fleets below a spending limit**, not the throughput of the same 46+7 deployment. E20's existing seven-GPU check gives 64.0625 peak misses/s, i.e. 53.3854 average q/s at 40% cache before other limits. Estimate each policy's fixed-fleet limit separately and label the projection.
4. DL22's measured loss decomposition identifies the decline in known relevant candidates on these subsets. A judgment-enriched ladder cannot establish either the magnitude or direction of bias on the open web. Official nDCG with missing judgments is not necessarily a lower bound on fully judged nDCG because IDCG can change too. A flat top-10 shingle count does not rule out duplicates in the top 320. Report the length result for these passages only. Keep classification of D4 as unevaluated.
5. Reconcile stale "running", "still to come", "next registered test", old forecast counts and two D8 bills. Explain the $29,671 estimate as the earlier routing proxy and $31,873 as the later measured-routing scenario. Record the authoritative 24D counts 37/52, 15 misses, cumulative 207/290 held. Move X4 CPU to untested/retired with reason if no implementation is planned. Report Tier B live loop and the unbuilt generator explicitly. Do not call all originally proposed work implemented. Label the $26,697 fixed-model service as a projection for the measured scope, including three builders. Spam filtering, some navigation fields, online updates and snippets remain incomplete. Do not infer AX102 capacity from runner thread counts alone.

## 3. Dispatch order and budget

**Before measuring:** commit E26.md and a machine-readable registry covering §§4–7. Record exact qids, datasets, model/tokenizer hashes, routes, comparator, workflow commit, arms, fallback causes and predictions. Existing results and arithmetic are controls, never new forecast wins. Freeze selection using train2k only. No tuning to DL or dev. Create unique output paths under runs/phase24e. Do not delete or overwrite earlier experiments.

1. Recheck Stage 5 (run 51045355503). First of 20 required s5idx-* files expires **25 Dec 11:48:03 UTC / 17:18:03 IST**. Launch the §4 K sweep first. Finish the download before expiry. Use runner disk only. Begin with the known-good e19b machinery. Verify the baseline and timeouts before the long sweep.
2. In parallel secure the selected input trace for the depth-serving test from E13h (run 51286933606), first prefix expiry **26 Dec 08:57:42 UTC / 14:27:42 IST**. Use the existing tested order.txt and compact finalist ID maps from §4. A separate store job suffices. Do not put both full inputs on one machine. Use recorded sizes and early disk checks. If a compact 320-row trace does not exist, export it now. Avoid publishing private or restricted text and token bodies.
3. Once these are secure, run §5 v2 and the full v1 evaluation. The existing Q3 artifacts (run 51450408776) start expiring Jan 6 around 22:12 UTC. They are controls. No deadline justifies skipping a control or labeling a post hoc check prospective.
4. Run §6 queue and capacity work, then §7 selection. Keep the original v2 corpus on the free CPU runners only. RTX 3050 ≤4 GB, target ≤3.5 GB VRAM. Keep WSL below about 5 GB per heavy job and one at a time. New laptop disk target ≤8 GB, hard maximum 10 GB. No paid API, GPU, Colab or unrelated workflow. Snapshot disk space before each phase. Use existing runner timeouts, add a no-progress watchdog and upload logs on failure. One controlled retry for a reproducible operational problem. Preserve failed attempts.

## 4. E26a — Replace the K=320 CPU assumption with a measurement

Inspect the index entry point (crates/se/src/index.rs) and certified_shallow (crates/se/src/query.rs). **At fixed m, the shallow heap sets the pruning threshold. K sizes the retained heap.** Raising K from 160 to 320 need not change first-round traversal. This is the cheapest decisive systems test. Extra work should come chiefly from retaining, returning and repairing candidates. Verify the distinction rather than assuming a flat +20%.

- Fork .github/workflows/e19b.yml as e26-depth.yml. Replace the hardcoded --k 160 in the e17-shard invocation, give every result a unique key (cap, policy, m, K, advice, seed, repetition) and verify emitted parameters. Keep the same paired fixed4-B0/160 default denominator for every cost view. Also measure paired fixed4-B0/320 and B0 on the corresponding routed domain for diagnostics and replay costs. Never use the K320 denominator to hide K320 work.
- **First pass:** at the historical 2,946 MiB cap measure Q, Q+1, Q+2, Q+3 at K=160 and 320, m=4, C2 32 KiB, plus fixed4-B0/160. **Second:** Q+1 and Q+3 at 224 and 256, then the cap on the fullest 46-host machine at nominal and 90% usable RAM. **Third:** confirm finalists at their actual priced caps. Include W and other paired controls when extrapolating below a measured floor. Prioritize paired 160/320 before expiry.
- Hold qid, budget, frozen positive-bound domain, m, route order, floor table and prefetch identical within each pair. Compare exact per-query shallow evaluated-doc counts, range counts, certificates, first 160 retained scores and IDs. Extra storage cannot silently change pruning. Separate ties in the retained heap from exact post-repair ties. Record no-floor retries. A discrepancy requires diagnosis before pooling.
- Give each measurement its own fresh cgroup, disjoint 1,000-query warmup and 1,000 measured queries as in Tier A. Three paired repetitions with alternating K order, and a second disjoint block if time permits. Save one complete first pass before confirmation. Include elapsed p50/p95/p99/max, CPU, major faults, actual memory, OOM, swap, device-level bytes, read I/Os and read-size distribution. Verify why the earlier 2.27 MB trace was reported as 554 reads while the later 2.32 MB trace had about 60. Distinguish 4 KiB equivalents, actual device I/Os and different device layers. Do not infer IOPS by dividing bytes alone.
- Instrument the live request path in a separate run. Time term analysis, features, router, policy, domain construction, shallow, retry, response encoding and replay. Routes precomputed for benchmarking do not remove those costs in production. Record timing with and without JSON output. Use packed host-local top-K replies in the serving model. Log real bytes and latency of both rounds.
- Parameterize python/e23_repair.py, the controller and all K-dependent heap and merge helpers. Its current K=160 and default function arguments must change together. Pass K explicitly, never monkeypatch a global after function definitions. Run the 70k tie, fewer-than-K, missing certificate, all-equal, out-of-domain floor, boundary rounding and 10k randomized fixtures at both depths against an independent canonical exhaustive reference. The proven-shard bound is ceil(K/m), hence **40 at 160, 56 at 224, 64 at 256, 80 at 320** for m4 and 953 shards. Keep unproven retries apart. Charge cost of actual replay domains and show a matched B0 work scenario. This is a count bound only. Never present 80/953 as a proof about elapsed time, bytes or CPU.
- If time allows, use the 20 real partitions to compare K320 m4 against m8 as a separately labeled sensitivity. Include a viable 20-shard m32 control since 20×4 is below either target depth. The toy and synthetic fan-out results cannot establish the actual 953-shard repair rate.

**Forecasts.** A1 identical per-query shallow evaluated counts across matched K pairs; A2 K320/K160 shallow aggregate CPU 0.98–1.12×; A3 physical read ratio 0.95–1.10×; A4 p99 ratio 0.90–1.25×; A5 total K320/K160 shallow reply payload 1.0–2.1× before host aggregation. Specify primary aggregate as Q+3 at historical cap, paired median across repetitions. Label timing with fewer than three pairs provisional. Require zero final canonical mismatches. Do not suppress a miss when the CPU ratio exceeds the assumed 1.20.

## 5. E26b — One rebuild, a matched quality matrix

The previous e23v2 workflow calls se search with local depth 160 and the old anytime behavior. The 14-shard v1 trial uses se e17-shard with frozen domains. A K-dependent traversal and a frozen domain are different evaluation targets. Keep historical controls and do the primary comparison on one canonical target.

### Exact evaluation path

1. Use a new e26v2.yml based on e23v2, plus python/e26_matrix.py. Same 138,364,198 passages, 14 shards, analyzer, BM25F, shard-local statistics, graph bisection and learned route. Filter query text to the official assessed query IDs before the expensive stage. Keep every assessed query even if no hits. Qrels grades never enter retrieval or selection.
2. Compute the existing frozen Q budget once for each shard and query. Form Q, Q+1, Q+2, Q+3 by extending in ordinary route order, capped at the number of eligible ranges. Include H with all eligible ranges. Freeze each domain independent of K. Keep fixed4 and E as controls when affordable. Assert the nested domains for Q through Q+3. Record budget, visited IDs and domain fingerprints. Do not assume the resulting top-K candidate sets are nested across routing budgets.
3. For each policy fetch exact **local top 320** at every shard on that fixed domain using se e17-shard --only b0 --k 320 with a controlled floor/fallback or equivalent exact path. H must explicitly search every eligible range. This is a quality oracle for the serving implementation and cannot supply its timing. Store tuples (qid, policy, numeric_shard_ordinal, internal_id, external_id, integer_impact, score_unit) with round-trip precision. Sort by descending scaled score, then shard ordinal, then internal ID. Do not use the six-decimal TREC file as the canonical score source. Check 14/14 manifests and every qid, including explicit empty lists, before merging. Preserve the legacy tie/control replay separately.
4. Merge local 320 to global 320. No unreturned hit can outrank 320 local predecessors under the same comparator. Cut that single merged list to **160, 192, 224, 256, 320**. Re-run true K160 on a verification cohort and confirm ordered ID equality. Compare with old Q and Q+3/160 controls before attributing changes. If quality shifts >.002 or any unexplained domain mismatch occurs, quarantine the affected comparison and report a bridge by tie order, floor, domain and backend. Do not force new controls to match old ones by rounding.
5. Before deleting runner-local corpus data, export text for the union of potential local hits with the existing e7_v2.py texts helper, or retain the runner partition for a two-phase gather. Keep keys unambiguous. Score the union of **global** candidate pairs once. Reuse logits only for identical assembled tokens, separators, query, document ID, attention mask, model revision, precision and backend. The E13g evidence computation must use the correct corpus statistics. Use MiniLM-L6 fbf9045 on CPU fp32 for matched arms. Compare a deterministic 300-pair control sample, max absolute drift ≤1e−4 under the same backend. Record how many pairs were actually computed. No extra judge call is needed for each shorter depth.
6. Use all 53 DL21 and 76 DL22 queries. No dropping a query for missing shards, empty results, rank or label availability. Missing shard is an invalid run. Empty results are valid zeroes when all shards finish. Reconcile the old certified subsets separately. In python/e25_diag.py fix future certification to reject absent shard manifests or missing qid records. A union shorter than requested depth is only complete if all local lists are proven exhausted.
7. For v1, repeat the same layout and policy definitions on the 14 disjoint shards over 8,841,823 passages for **all 6,980 dev queries**, DL19 and DL20. Record earlier dev1k IDs. Show the earlier cohort and its complement separately and publish the full result. The complement was previously evaluated for other methods; no untouched benchmark claim. Run at least Q/160, Q+3/160 and H/160 on the original full single-index layout before changing that default. Keep any local GPU analysis on one backend for every compared row, otherwise use runners. Include a body-only document check for promoted changes in judge depth or document input. A passage result cannot certify long web pages.
8. Scale check only after the main matrix is valid. Reuse the 3M and 10M subset recipe in e19v2ladder.yml, 14 shards each. Test Q/160, Q+3/160, H/160 and the designated depth candidate with matched H. Fit descriptive slopes over the three sizes with qid-paired intervals, reporting the judged-enrichment limitation. No extrapolation as proof at 100B.

Reference core for the new script. The caller must validate manifests, distinct shard identities and disjoint local documents. Production IDs use the existing engine mapping.

```python
from math import isfinite, log2

DEPTHS = (160, 192, 224, 256, 320)

def merge320(rows_by_sid, units, expected_shards):
    assert set(rows_by_sid) == set(units) == set(range(expected_shards))
    flat = []
    for sid in range(expected_shards):
        unit = units[sid]
        if not isfinite(unit) or unit <= 0:
            raise ValueError("invalid score unit")
        for external_id, integer_score, internal_id in rows_by_sid[sid]:
            flat.append((-(integer_score * unit), sid, internal_id, external_id))
    flat.sort()
    if len({row[3] for row in flat}) != len(flat):
        raise ValueError("unexpected repeated external ID")
    return [row[3] for row in flat[:max(DEPTHS)]]

def evaluate_prefix(pool, depth, logits, rel, dev=False):
    prefix = pool[:depth]
    if not all(isfinite(logits[d]) for d in prefix):
        raise ValueError("invalid logit")
    order = sorted(range(len(prefix)), key=lambda j: (-logits[prefix[j]], j))
    gains = [rel.get(prefix[j], 0) for j in order[:10]]
    if dev:
        return next((1.0/r for r, g in enumerate(gains, 1) if g >= 1), 0.0)
    def dcg(xs):
        return sum(x/log2(j+2) for j, x in enumerate(xs[:10]))
    ideal = dcg(sorted(rel.values(), reverse=True))
    return dcg(gains)/ideal if ideal else 0.0
```

Cross-check against ir_measures, including qids with no hits, ties and zero IDCG. Use all eligible qrels to form the ideal ranking. Export per-query metrics, R@K at grade ≥2 on TREC, oracle nDCG@10, judged@10 and judged@K, exact candidate overlaps, wins/losses, displaced relevant IDs and score changes. Use 10,000 paired qid draws, seed 2406, shared indices for all comparisons within each set. Report per-set intervals. For pooled v2 effects use equal set weights and independent draws within each set.

**Prespecified comparisons.** Primary routing contrast Q+3/160 minus Q/160. Primary depth contrast Q+3/320 minus Q+3/160. Main alternative Q+2/160 versus Q+3/160. Stress contrast Q+1/160 versus Q/160. For each depth d report H/d minus policy/d, and report H/160 separately. Estimate the interaction per query:

    (Q+3/320 − Q+3/160) − (Q/320 − Q/160)

Report its paired interval. A small observed interaction does not prove statistical independence. All other matrix cells are descriptive except the one intermediate depth frozen from train2k. Label previously observed D6–D8 and dev1k comparisons as replications. Do not count repeated forecasts as new discoveries.

**New predictions.** B1 Q+3/160 minus Q/160 on the dev1k complement +.004 to +.018 MRR. B2 Q+1/160 minus Q/160 on DL21 +.002 to +.020 and DL22 −.008 to +.012. B3 Q+2/160 minus Q/160 on DL21 +.007 to +.030 and DL22 −.008 to +.015. B4 Q+3/320 minus Q+3/160 on full v1 dev −.003 to +.014. B5 Q+3/224 recovers 20–75% of the Q+3/320 incremental gain on DL22, computed only if that denominator is ≥.010. B6 Q+2/160 retains 60–110% of the Q+3/160 full-dev gain when that denominator is ≥.003. Report absolute deltas even when ratios are undefined.

## 6. E26c — Serve the depth that was priced

The current frontier_24d.py attaches the 160 queue tables to depth 320. capacity_frontier.py scales the arrival rate by judge_mult. frame.rs caps one frame at 160 candidates. Doubling independent 160-request arrivals is a useful throughput proxy but cannot establish a 320-request p99. Both halves arrive together and their parent completes at the slower reply.

### 6.1 Use the existing safe frame

Keep E20 frames ≤160. Add a parent request ID with two unique child IDs and slot offsets. A request with d candidates uses chunk sizes 160 and d−160 when d>160. Track generation, full input CRC checks, partial failures, bounded retries, ordering, child deadlines and every received slot. No score may be published for an incomplete parent. Validate that two-chunk rankings match an unsplit same-backend reference. Do not silently reduce depth when a child fails.

Measure actual 32/64/96/160-row service on E13g WEB inputs with E16 opt, warm compilation separately and record CUDA fallback. Replay interleaved, synchronized batches on the RTX 3050. Compare one-worker serial and two-worker fan-out. Include all coordinator preparation, queueing, transfer and reassembly work. Use the same qid's chunks so lengths and demands stay correlated. Test both policy-specific finalist traces and a repeated control. Existing judge hardware is a projection. If fresh inputs cannot be captured, publish sensitivity only.

### 6.2 Queue logic

Extend python/e20_queue.py. Generate parent arrivals at 2×average_qps×(1−cache), H2 burst c²=4. Use the same seed streams across configurations. After preparation, release sibling tasks together or at measured frame-ready times. For central FIFO, assign the next ready task to the first available device, earliest ready time then parent ordinal and chunk index. Do not give the scheduler access to future unobserved service times. Serial control dispatches both chunks as one job to one worker. The following is the simultaneous-ready FIFO reference after coordinator preparation:

```python
from heapq import heapify, heappop, heappush

def fifo_parents(ready_ms, service_ms, active_gpus, serial=False):
    if active_gpus < 1 or len(ready_ms) != len(service_ms):
        raise ValueError("invalid workload")
    free = [(0.0, g) for g in range(active_gpus)]
    heapify(free)
    done = [0.0] * len(ready_ms)
    for i in sorted(range(len(ready_ms)), key=lambda j: (ready_ms[j], j)):
        parts = service_ms[i]
        if not parts or any(x <= 0 for x in parts):
            raise ValueError("invalid service trace")
        for work in ([sum(parts)] if serial else parts):
            t, g = heappop(free)
            finish = max(t, ready_ms[i]) + work
            heappush(free, (finish, g))
            done[i] = max(done[i], finish)
    return done
```

For each parent add measured reply delay and assembly, subtract **original parent arrival**, then compute p99. Reuse the original control's 1,800 s and seeds 7–11, one billed GPU down, zero drops, stable, offered utilization <1 at every stage, every seed judge-stage p99 <250 ms. Include observed service distributions and the three E16 transfer assumptions. Preserve full end-to-end p99 as a separate metric. Extend the billed-device table above 16 when required. Missing capacity-table entries mean unknown, not zero or proven infeasible.

**Forecasts.** C1 nominal depth-320 fleet at 50 q/s needs 11–15 billed GPUs under the better of the two registered schedules. C2 nominal 224 needs 8–11. C3 Q+3/320 nominal same-fleet price $28k–$35k after corrected depth pricing. C4 full-transfer 320 judge-stage p99 on twelve billed devices at 60 parent misses/s, FIFO fan-out, worst seed 170–350 ms. If no measured service sizes are available, do not score C1–C4 as hits from the proxy.

### 6.3 Repair both pricing paths

- Use per-(policy, m, K, cap) paired measured shallow CPU and physical read demand. Estimate online routing separately. The old path multiplies router time by the widening factor and sometimes by the depth factor. Do not do this. Charge once per actual invocation. Similarly subtract any overlap with V7's bundled routing allowance. Keep the paired B0 unit constant. Do not hardcode a fixed 40/953 repair term across depths.
- Pass real depth, preparation ms and service units through **both** pricing paths. View B currently registers the historical COORD and passes the original judge throughput. Do not multiply depth twice once the queue is per parent. The 24D stress grid assigns cf.DISK_GBS while v7_cost has a separate module constant. Pass a single explicit parameter down through price and add tests at 2, 3, 4, 6 GB/s in both views. Keep dollars unrounded until presentation. v7_cost.price rounds internally today.
- For each candidate fleet verify busiest-host placement, usable RAM, disk bandwidth AND IOPS, CPU, response bandwidth, coordinator load, spare policy, retries, refresh work and queue. Carry three builders in the fixed profile and show measured build scaling sensitivities. Use 2×, 3× and 4× the 1,472 pages/s runner control for capacity sensitivity; a 2× projection requires three active builders plus one spare. Reprice if required. State that the 100B service is still modelled.
- Produce separate tables for fixed 46+7 maximum average q/s, economical fleets at 50/75/100, and expandable fleet maximum below $30k. Give both views, the same fleet satisfying both, full nominal and combined stress, cost per million and binding resource. Do not mix the quality of a deeper configuration with the cheaper shallow bill.

## 7. Frozen deployment decision and stopping rules

These are prospective engineering rules for this round. The existing summary informed them. Do not relabel old measurements as independent confirmations.

1. **Validity first.** Complete qids, candidate identity against the canonical reference, exact generation and frame reconstruction, contextual model consistency, reliable matched timings, SLO-compliant queue at quoted load and an auditable full bill. An unresolved mismatch blocks promotion of the affected row. Publish failures. Continue unaffected work.
2. **Routing.** Use Q+3/160 as the nominal 50 q/s candidate. Promote on that operating point when its full dev gain over matched Q is ≥.005 with a paired 95% lower endpoint above zero, the complement outside dev1k has positive gain, neither v1 DL set nor either v2 set loses >.005, the v2 mean gain is ≥.005, and it fits the same complete nominal fleet with both views. Require no unexplained regression >.005 on the single-index v1 control. Report full intervals for all sets. These are conditional promotion gates, not claims of formal simultaneous statistical equivalence.
3. **Use the cheaper sufficient policy.** If Q+2/160 is within .002 dev and .005 on each DL set of Q+3/160, passes the same safeguards against Q, and uses ≥5% less measured total first-stage CPU or provides ≥5% more sustainable q/s, prefer Q+2 as the balanced default. Keep Q+3 as a quality point where it leads. If Q+3 fails, apply the Q-relative safeguards to Q+2. Otherwise retain Q as default. Keep Q+1/160 as a stress option only if its full dev gain ≥.002, no DL loss >.005, and the extra price buys a demonstrated gain. At a hard 46-host constraint use the best quality configuration actually feasible at that load or report insufficiency.
4. **Depth.** Before opening the new evaluation-set outcomes, select one of 192/224/256 on the existing train2k 1,600/400 split, Q+3 routing fixed. Choose the smallest depth recovering ≥70% of the validation MRR gain from 160 to 320 if that gain ≥.003. Otherwise lock 224 as the prespecified comparison. Do not change this pick after seeing DL22. Keep 320 as the high-quality anchor.
5. Add the locked intermediate depth to the recommended frontier if it is nondominated, the full-dev loss against 160 is ≤.002, neither v1 DL nor v2 DL21 loses >.005, DL22 improves ≥.010, and either it captures ≥60% of the observed DL22 depth gain at ≤70% of the incremental bill or it is demonstrably better at matched sustainable rate. Evaluate this fraction only for depth gain ≥.010 and positive incremental bill. Treat 320 as an independent quality option if valid, nondominated and its paired benefits justify the extra cost. No general default switch based only on DL22.
6. **Stop after this round.** No revival of E10, E11, E18, E20b, E23b selection, new GPU training, broad adaptive-policy sweep or speculative storage rewrite. If extra runner time is available, complete the online-loop benchmark and exact queue validation instead. Do not wait for owner input while the approved work continues.

### Return one decision report

Write DECISION-REPORT-24E.md, a short morning summary, the append-only prediction ledger and a reproducibility script with hashes, commands, run URLs, cost parameters and CI status. Avoid stale "running" statements. Return the following in order.

1. Which claims changed after the equal-depth and cost audits? Preserve the old and new values.
2. What are Q through Q+3 and H at each depth on the identical qids? Show dev1k, its complement and full dev separately. Include the paired interaction and exact own-ranker gaps.
3. How did measured shallow CPU, physical reads, actual IOPS, bytes on wire, repair cost, and p99 change with K? How much of the assumed 20% was real?
4. How many judge GPUs meet the parent-request queue check in each scenario? Give every seed and identify measured versus simulated results.
5. Which configuration would you use at 50, 75 and 100 average q/s nominally and under stress? State each price, capacity, measured relevance gain and worst degradation. Distinguish fixed hardware from resizing.
6. What is still unproven at web scale? Give one next research question, all misses, stopped work, pending jobs and the latest verified commit.

The aim is a credible answer to how much extra relevance each increment of CPU, disk and GPU work buys. Stop with the strongest comparable evidence, even if the cheaper control wins.
