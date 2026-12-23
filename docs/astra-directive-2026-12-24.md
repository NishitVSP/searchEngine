# Astra's overnight research and implementation directive (received 23 Dec 2026, 19:00 UTC / 24 Dec IST, verbatim)

Status: authorized; the owner is asleep. The implementing assistant's name is replaced by [the implementer] (repository rule: no assistant names in files). Work proceeds autonomously in the execution order of sections 2 and 13. The gates and forecasts below were committed before any experiment they govern.

---

# ASTRA — Overnight research and implementation directive

**24 December 2026 IST · Copy this entire file to [the implementer].**  
Public baseline [NishitVSP/searchEngine at bdcddfe](https://github.com/NishitVSP/searchEngine/tree/bdcddfe88ee103dff840b0ff0edb56ce7434b557). Compare HEAD with this snapshot before changing anything. Preserve subsequent work. Pin the actual experimental commit and all model, artifact, dataset and query IDs.

## 1. Decisions for the night

[Implementer], proceed autonomously while I sleep. Use this as the decision record. Implement, measure, interpret, and document as much as can be completed safely. Prioritize verified results over the number of experiments. Continue independent work while runners are busy. Do not ask me to choose between routine options. Work under the existing repository permissions, with one writer. No paid resources or new external services.

The owner wants **the best achievable trade-off among monthly cost, quality, and sustainable throughput at 100 billion searchable pages**. Retire the fixed dollar and quality targets as overall selection rules. Keep the historical $30k line, 50 and 100 average q/s, .010 parity, and all old verdicts visible for comparison. Keep the reliability contract for comparable configurations, including two copies, 2× peak, one unavailable judge GPU, bursty traffic and the historical sub-250 ms judge-stage p99. Report end-to-end latency separately.

**D1. Yes, audit all three legacy charges now.** The measured pipeline appears to require zero neural page-encoder GPUs and zero generative navigation GPUs. Give a frozen-model deployment a separate zero recurring GPU training line only after accounting for every build and maintenance task. Preserve an operating reserve scenario. The arithmetic ceiling on those three corrections is $3,128.64/month. This is a correction of scope. Improving serving efficiency requires separate evidence.

**D2. Yes to a small E20b screen.** Run it after the expiring jobs are launched. Start with E20 plus E16's existing microbatch control. Require a competitive result at 70 misses/s before building a distributed batching service. Eight GPUs are an acceptable reliability choice. The eighth costs $301.08/month and often has better value than extra scheduling complexity.

**D3–D4. Authorize three main lines.**

1. **E22** — reconcile the bill with the runnable pipeline and benchmark the missing work.
2. **E23** — fix the conditions for bounded certified repairs, then use the global competitive score to buy additional routing coverage cheaply. This is the main retrieval invention to investigate.
3. **E24** — place the second evidence copy independently on already-paid devices, retaining both searchable lexical copies. Test 44 and 42 index hosts.

Run the inexpensive DL22 decomposition and E20b screen independently. Do not launch a new full crawl, a new neural model training campaign, broad codebook searches, or destructive reindexing.

**D5. First uncertainty to reduce tonight** — the full cost of certified retrieval at fan-out, including ties, repair, routing, disk and communication. Capture the production trace before the input expires. The actual cache hit rate and GEX45 service rate remain unverified. Preserve the distinction between risks we can bound for free and facts that need production hardware or traffic.

### Baseline and findings to reconcile

Read the [decision report](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/DECISION-REPORT-23C.md), [E17 §§8–11a](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/E17.md), [E19B](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/E19B.md), [E20](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/E20.md), [E21](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/E21.md), [E19V2](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/E19V2.md), [AUDIT-23C](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/AUDIT-23C.md), [SCALING §8](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/SCALING.md) and [ledger](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/LEDGER.md). Start at 238 evaluated, 170 held, 68 missed. Leave the previous prediction history immutable.

- E21-Q gives dev/DL19/DL20 .3272/.7094/.6251 and DL21/DL22 .6059/.4647. E is the high-cost quality control. Keep the full-domain H and exhaustive BM25 controls. Q missed its registered DL21 gain over fixed 4.
- Historical primary m16 and deployed m4+C2 both price at $29,826 nominally at 50 q/s. At 100 q/s the corresponding historical projections are $46,014 and $37,204. Keep these separate. The C2 result already exists. Do not restart the old I/O pilot.
- [The actual architecture file](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/runs/phase23c/frontier/archs.json) contains Q m16 = .8541301 and 4.48077 MB, Q m4 = .7704698 and 3.89677 MB, and Q m4+C2 = .6845638 and 2.26499 MB. These are ratios to the same-run fixed-4 B0. The .726 m4 result comes from a different session. Never multiply .726 by .889 and call that measured.
- [frontier_23c.py](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/python/frontier_23c.py) copies raw CPU and physical reads from each configuration. I find no per-policy repair inflation in that path. The report's .722 = .698 + .024 relates to a separate fixed-4 measurement. Trace every call. The corrected table must charge actual repair work or clearly labelled scenarios, never both. Never multiply the already shallow .854 or .685 by .722.
- The current [E17 coordinator](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/python/e17_coordinator.py) requests equality repairs using score alone. Its implementation key uses shard and internal doc ID, despite an external-ID description. Section 5 gives an adversarial case. This concerns the bound and cost of repair. It does not by itself show a wrong final ranking.
- E19b's runner precomputes routes, budgets and domains. Its setup subtraction removes work a live request needs. V7 includes a historical routing component. Measure the actual incremental difference and show the accounting bridge. V8 measured W at low RAM. It did not validate Q+C2 plus repairs and evidence traffic at every smaller fleet size.
- The bill's itemized table in the handoff adds to $29,458 using rounded lines. The $29,826 headline follows the **three-builder** path. Verify it before removing a dollar.

## 2. Execution order and deadlines

Times are UTC. GitHub metadata at review showed the following first expirations. Recheck the API, counts, names, source SHA and sizes immediately. The actual expiry of the first required file governs. Starting a job does not protect an undownloaded artifact.

| Input | First expiry | What must use it |
|---|---|---|
| [Stage 5, run 51045355503](https://github.com/NishitVSP/searchEngine/actions/runs/51045355503), s5idx-0 through 19 | Dec 25 11:48:03 UTC, 17:18:03 IST | Production Q+C2 caps and live cost trace, block and repair replay, production E23 timing if ready. Small-partition E17 repair work also uses these. |
| [E13h, run 51286933606](https://github.com/NishitVSP/searchEngine/actions/runs/51286933606), e13prefix-0 through 19 | Dec 26 08:57:42 UTC, 14:27:42 IST | E24 real store sizes, scatter/gather and failure replay, optional extraction of exact E20b test inputs. |
| [138M v2 run 51359687625](https://github.com/NishitVSP/searchEngine/actions/runs/51359687625) and [3M/10M run 51368879797](https://github.com/NishitVSP/searchEngine/actions/runs/51368879797) | Jan 6, 2027, first files around 14:45 and 15:28 UTC | DL22 diagnosis. Collect small outputs now. No Stage 5 dependency. |

Target completed input downloads at least six hours before the first expiration. If that window has passed, attempt retrieval immediately. Preserve useful derived results with checksums, manifests and rebuild recipes. Respect dataset terms, runner storage and the free artifact quota. Keep raw text, candidate bodies, tokens and large binaries out of Git. Do not automatically republish 65 GB just to reset retention.

### First hour

1. Check outstanding jobs, disk, current branch and worktree ownership. Do not disturb another writer or cancel unrelated jobs. Use the existing authorized workflow and a single isolated research branch if needed. Call it research/24-dec only if consistent with project practice. Do not rewrite history. Preserve unrelated files.
2. Commit the gates and forecasts in this directive before any experiment. Suggested files are docs/astra-directive-2026-12-24.md, E22.md, E23.md, E24.md, E20B.md and E25-DIAG.md. Record prediction IDs, dataset split, code versions, configuration hashes, disjoint warmup and evaluation, and what counts as invalid. Push only through the existing authorized workflow needed for free Actions. Verify remote SHA before dispatch. No retrospective preregistration.
3. Launch the low-risk Stage 5 capture first. Reuse .github/workflows/e19b.yml. In parallel prepare the E13h capture, isolated from the merge job. Do not delay downloads for new Rust code. An unchanged reference run with additional logging is valuable if an optimization is unfinished.
4. Start local CPU-only pricing regression and tie fixtures while runners work. Launch a real 20-partition repair replay as soon as fixtures pass. Prepare the merged-index E23 job independently. Prioritize a valid baseline over a speculative variant.
5. E22 accounting, E24 placement solver, E20b simulation, and E25 diagnosis can all proceed without the two large input sets. The more expensive E23 v2 transfer waits for its development gates.

### Resource limits

- $0. No paid APIs, rentals, GPU runners, external uploads or manual Colab steps. Standard free Linux jobs only. Keep concurrency at or below the available free allowance, preferably eight, up to 14 for the known v2 partition workflow when the other jobs finish. Target <5 h 20 min per job, checkpoint at phase boundaries and split long jobs.
- Use the known runner disk layout only after checking actual free bytes on each mount. Stage 5 inputs are about 38 GB of archived data and E13h roughly 27 GB. Never assume both plus a merged 34 GB index and temporary extraction fit together. Stream/download in the proven order. If a merge cannot fit, process partitions in separate jobs. Emit exact IDs and compact records so a later job can gather from the stores without a colocated full index. Label split-stage measurements.
- Laptop active new data ≤8 GB planned, hard ceiling 10 GB, preserve at least 5 GB free on D: including possible VHDX growth. Keep CPU work on runners. Use one bounded local GPU process only with 4 GB VRAM, about 3.5 GB target, WSL job limit around 4.5–5 GB, no competing heavy workload. Stop local jobs on memory pressure or low free space. No automatic WSL restart loops. Use script files with literal arguments. No downloads of v2 or web indexes locally.
- Commit one small logical change at a time. No paid workarounds. When jobs are blocked, record the blocker and move to independent steps. A free, deterministic rebuild is a later option if a decisive experiment needs it. Budget one rebuild at most, roughly 20 runner-hours, only after the cheap gates pass and existing copies are exhausted.

## 3. How to compare designs

Report a Pareto frontier. A row is a complete runnable architecture, including its routing, judge backend, placement and maintenance scope. Do not combine the quality of E with the cost of Q. Keep point estimates and uncertainty. No single weighted sum.

- For each design enumerate even index fleets, exact placement, judge counts and coordinator capacity at 25, 35, 50, 60, 75, 100, 125, 150 and 200 average q/s, plus each discrete change around a frontier. Show the capacity of a fixed fleet and the lowest feasible fleet price at each load. Extend simulations if a lookup table ends. Return an open bound instead of silently extrapolating beyond a measured table.
- Give both A and B and the smallest **same fleet** satisfying both. Direct measured components are an additional view. Check nonmonotone points before bisection. Report the old $30k crossing, and optionally $25k, $27.5k, $35k, $40k. No budget crossing is now a veto. Don't round a passing load up to an untested rate.
- Preserve nominal 40% cache/SMT 1.31, 30% cache, no speedup transfer, 90% usable RAM, SMT 1.15, and the combined stress. Add 0/20/50% cache, 2/3/4/6 GB/s disk, a single lost index host and busy-host placement. Keep the original queue test for each point. Report nominal and combined-stress throughput separately.
- Report cost per million successful searches = monthly USD × 1e6 / (30 × 86400 × average delivered q/s). Example $29,825.67 / 129.6 million ≈ $230.14 per million at 50 q/s. Count drops and timeouts. Always state coverage and freshness.
- Keep every original test query, including queries yielding no hits. Query-level paired bootstrap, 10,000 draws seed 2401, shared query resampling across sizes for slopes. Report changes per set, confidence intervals and harmed queries. All tuning on train2k only, existing seed 1515 split. Freeze choices before any held-out replay. Previously seen benchmarks remain previously seen. Treat independent confirmation as a separate goal.
- Default selection for the overnight report: preserve the current baseline, list the lowest-cost equivalent-quality point, the best demonstrated relevance at equal or lower cost, and the highest-throughput counterpart. A cheaper exact implementation can replace an equivalent one. For a new quality policy use the prospective gates below. Keep every nondominated point and name the trade-offs. Do not claim measured 100B service.

## 4. E22 — Price the system that runs

**Priority 1.** Estimated 3–6 engineer-hours, 1–3 runner-hours for the build sample, zero laptop GPU-hours. No expiring artifact required for the dependency proof. Capture the assembly and serving trace under §5 in parallel.

### 4.1 Account for the missing builder

Trace [cost_model.py](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/cost_model.py), [docs/e10.json](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/docs/e10.json), [e10_cost.quote](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/python/e10_cost.py), [v7_cost.price](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/python/v7_cost.py) and [capacity_frontier.bill](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/python/capacity_frontier.py).

The generic default is 12,000 pages/s. The E10 quote uses 8,000. Refresh is 100e9/(180×86400) + 5e9/(30×86400) = 8,359.05 pages/s. Keep this convention for comparison. The actual quote needs ceil(8359.05/8000)+1 = 3 builders, $1,101.24 with 20% contingency. Two would be $734.16. The $367.08 difference reconciles the exact two-builder $29,458.59 and three-builder $29,825.67. Do not add a fourth to fix the itemization.

### 4.2 Trace dependencies and costs

Build python/e22_audit.py and a machine-readable manifest. For each step record input, emitted object, reader, executable and args, model hash, calls/page, calls/miss, CPU seconds, GPU seconds, bytes, rebuild frequency, capacity and evidence link. Trace real command paths from a fresh mini-build through ingest, indexing, router, global merge, evidence selection and judge. Test with the legacy models absent in an isolated runner. Never delete user assets.

| Charge | My decision | Evidence required |
|---|---|---|
| Page weights, quality, codes, shard allocation, 6 GEX45 | Zero in the measured lexical pipeline if dependencies confirm it | Check indexing, quality/spam/dedup, routing, graph bisection, assignment, tokenizer, SEPX coding and any deployed sidecar. E13g's WordPiece IDs and context codes are CPU operations. Show an end-to-end CPU-only build and exact artifacts or semantic equivalence. A hypothetical future quality model gets its own priced row. |
| Generative navigation, 2 GEX45 | Remove from measured pipeline if no decoder or generated IDs are read | Trace [PLAN.md](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/PLAN.md) AI-3 against [NAVIGATION.md](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/NAVIGATION.md) and the deployed code. Retain lexical fields and the navigation workload. Replay available navigation controls and check exact top hits. A missing intended capability must be named. Never call lexical navigation equivalent to an untested generator. |
| $600 pre-contingency training | Remove only from a fixed-weight deployment. Keep a maintained-service sensitivity | Verify no recurring GPU training in the actual schedule. Run one CPU router/policy fit and context-code training or log existing timings, including any neural label creation. Account for refresh and monitoring. Report $0, measured maintenance and $720 reserve. A frozen judge says nothing about future drift. |

Guard against scope drift. Retain the 22 B/page navigation estimate, 10 B/page head allowance, text, links, frontier, off-site backup and contingency unless independently superseded. Check if 345.12 already includes fields before adding new ones. Report missing spam filtering, link signals, snippet serving, updates, or nav-quality evidence beside the relevant row. Retain uncancelled background tasks. Charge service equipment at the frozen prices. Spending on this research remains zero.

### 4.3 Implementation and throughput gate

Add a frozen BillingProfile passed explicitly through both cost views, without changing old defaults. Use an explicit page_gpu_passes tuple or enabled flag. An empty tuple costs zero. Never fake zero with infinite throughput. Preserve the original computation in a legacy profile.

```python
from math import ceil, fsum

AX = 305.9 * 1.20
GPU = 250.9 * 1.20
REFRESH = 100e9/(180*86400) + 5e9/(30*86400)

def page_gpus(rates, pooled=False):
    if any(r <= 0 for r in rates):
        raise ValueError("invalid measured rate")
    if pooled:
        return ceil(REFRESH * fsum(1/r for r in rates))
    return sum(ceil(REFRESH/r) for r in rates)

def builder_count(sustained_pages_s):
    if sustained_pages_s <= 0:
        raise ValueError("no builder measurement")
    return ceil(REFRESH / sustained_pages_s) + 1

def reconcile_only(old_total, new_builders, reserve=0.0):
    # This identity applies only if every other resource count is unchanged.
    return old_total - 8*GPU - 720 + reserve + (new_builders-3)*AX

assert builder_count(8000) == 3
assert abs(reconcile_only(29825.67, 3) - 26697.03) < .01
```

Instrument a **new CPU build from raw text**, not a re-decode timing. Use existing E13h tokenization and model, index fields, rewrite, bisection, kth/range tables, external-ID mapping, prefix generation, validation, merge and write-out. Pass --max-tokens 240 explicitly. Reuse the existing deterministic FineWeb source manifest, sample 100k then 1M pages if valid. Keep full-token checks for the whitespace shortcut. Split setup/download time from sustained build but show both. Compare legacy lexical build and complete build on the same runner in alternating order, at least three timed repeats on 100k. Include worker count, shared CPU time, memory, temp peak, writes, active file sizes, and actual refresh bytes moved. Budget large merges from existing measured timings or mark missing.

Estimate sustained builder capacity from summed nonoverlapping core-seconds per page and the bottleneck of measured parallel stages, disk and network. Show 2×/3×/4× scaling from 4-vCPU runner to AX102, labelled projections. Do not combine isolated maxima. Preserve the spare. Show whether the two active builders each exceed 4,179.53 pages/s. If not, add builders. Charge labeling GPUs and CPU if the maintenance policy uses them. Computation sharing must fit concurrency and peak demand.

**Forecasts, conditional on dependencies and unchanged other counts.** A1 zero neural calls per page, A2 zero generative calls per query, A3 zero scheduled GPU-hours/month in the fixed profile, A4 full CPU build 0.40–0.95× paired lexical pages/s, A5 net savings $1,300–3,129/month in the scoped fixed-model profile after builder resizing. A1–A3 are source-informed expectations. Record code facts separately from prospective measurement predictions. Do not enter known arithmetic as a successful prediction.

| 50 q/s conditional bridge | USD/month |
|---|---:|
| Legacy exact | 29,825.67 |
| Remove only six page GPUs | 28,019.19 |
| Also remove two unused navigation GPUs, retain training reserve | 27,417.03 |
| Fixed weights, same three builders and other counts | 26,697.03 |
| Same conditional profile, 30% cache with m4+C2, eight GPUs | 26,998.11 |
| Same, combined stress with nine GPUs, if 46 hosts suffice | 27,299.19 |

This is subtraction before repairing other assumptions. At 100 q/s the same subtraction from the rounded $37,204 C2 bill gives about $34,075. Publish complete recomputed bills. If any dependency or capacity remains uncertain, keep that charge in the conservative profile. Every new builder costs $367.08. Reject any savings claim with unreconciled lines, omitted work or an unsupported spare. CI must check unrounded totals, original views unchanged, correct CPU/placement/queue discontinuities, zero-pass behavior and maintenance reserve.

## 5. E23a — Get the real cost of the two retrieval rounds

**Start first on runners.** Clone the structure of .github/workflows/e19b.yml and e17c.yml into e23-capture.yml and e23-repair.yml. Use independent jobs for merged 105M and 20 real smaller partitions. Use read-only artifact access and the existing locked Rust build. No competing timers on a machine.

### 5.1 Minimum capture before Stage 5 expires

1. Match the 20 s5idx-* inputs in the original order. Persist the actual order, corpus fingerprints, mappings, graph layout, score units, number of docs, fields and file-by-file byte audit. Regenerate kth 10 and 200, range stats and the frozen Q/E routes and budgets exactly as in E19b. Capture train2k separately if practical. Preserve candidate IDs and joins to E13h's order.txt. Reject an order mismatch.
2. **Tier A, launch even if no new engine code is ready.** At the original 2,946 MiB cap run fixed4-b0, Q m16 default, Q m4 default and Q m4 C2 (SE_POSTINGS_ADVICE=lookahead-heads, SE_LOOKAHEAD_KB=32). Then Q m4 C2 and paired fixed4-b0 at the fullest-host RAM for 44 and 42 hosts. Add the 46-host actual cap, 40-host control, 90% caps for 44/42 and fixed budgets 8, 12, 16 m4+C2 in that priority order. Fixed budgets are benchmarks, not newly approved C2 deployments.
3. The limiting equal-share per-copy cap on the fullest index host is floor(128e9 × usable / ceil(1906/S)) bytes for one full shard, rounded **down** to a cgroup-compatible page/MiB. Also subtract private process allocations outside that cgroup and any non-search sharing before dividing. Do not subtract a component twice. Measure .stat anonymous/file and actual caps. With no extra reserve the B/page values at S=46,44,42,40 are 29.042, 27.722, 26.517, 25.412. At 90% they are 26.138, 24.950, 23.865, 22.871. The latter three are below V8's 24.9908. Until directly validated, mark unsupported configurations infeasible under the comparable floor. Report any proposed lower measured floor separately, including the same W control.
4. Fresh cgroup per configuration. Disjoint 1,000-query warmup and 1,000 measured dev queries as registered previously. Use a fixed alternative disjoint dev block for confirmation. For train-only resource calibration split train2k into disjoint warmup and traced groups with fixed rotations, without consulting dev costs to choose a cap. Rotate configuration order across three paired repetitions if time allows. First pass for capture, at least two independent confirmations of a promoted result, publish all runs. Log CPU model, actual memory.max/peak/events, swap, pressure, wall/user/sys, faults, p50/95/99/max, physical bytes and I/Os from a single non-duplicated device layer. Record device IDs and units. Avoid double counting dm and NVMe. Measure setup separately. Keep both raw and net.
5. **Tier B, instrumented track.** Add a streaming mode around crates/se/src/main.rs E17Shard and index.rs. Time query analysis, range statistics, router features, LightGBM route, budget policy, frozen-domain construction, shallow execution, result packing, and replay separately. Collect a full live-loop total. Warm models once. Compare precomputed routes and actual features on the same queries. Use thread CPU time and monotonic elapsed. Never charge offline batch inference as per-query latency. Do not subtract the per-query domain computation as startup. Keep tracing disabled in final timing passes.
6. Save per (query, shard) the ordered nonzero ranges, Q/E budgets, tie-stable retained hits, certificates, local integer impacts and score unit, query features, no-floor counts, marginal CPU, compressed byte intervals and page counts. Keep the 160 returned IDs and a compact list of unresolved ranges. Save aggregate cgroup I/O per batch. A requested page is not a measured physical read. Reproduce output with tracing off. Upload compact gzipped/Parquet tables, build and command manifests, never a 100B synthetic corpus.
7. On the 20 real partitions reproduce E17c, now with Q budgets, m=4 and m=16. Run the complete two rounds with exact independent reference, original and corrected planners. Same controller sends repair requests and measures replay. On the merged shard time real subset replays at zero and conservative score floors from the same query's retained scores, using delayed and immediate replay. This bounds component costs; one merged shard cannot give the true distributed threshold.

### 5.2 Repair proof, adversarial fixture and implementation

The [Rust shallow scorer](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/crates/se/src/query.rs) prunes equality. [index.rs](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/crates/se/src/index.rs) may initialize from a whole-shard kth table outside the routed domain. A floor is a pruning hint, not evidence of m in-domain hits. The Python reference uses stricter pruning in its proof tests. Reconcile them.

**Counterexample to a blanket 40-shard bound on the current planner.** Make 953 shards each return four distinct retained documents of equal positive score 7 in the same units and a range certificate 7. The provisional 160th score is 7. The current score-only equality condition can request all 953 shards. Realize this with a single heavily tied term and enough documents that local m pruning activates. One fixture at the planner interface and one through Rust. The old result was an observation on its workload. Keep it. Do not present 4.2% as a universal upper bound for that planner.

**Proposed repair.** Keep the implemented global order (decreasing comparable score, increasing immutable shard ordinal, increasing internal doc ID). Persist shard order with the snapshot. Separately replay external-ID ties for comparisons to E19V2. Never mix orders silently. No six-decimal rounding on the serving path. A new global comparator must be identical at local reduction, global merge and tests. Use the deployed finite positive score unit and a defined monotone product, validate identical bit patterns across implementations. Unknown scores, invalid units or uncertain rounding demand conservative repair, recorded separately.

- Require m distinct fully scored local witnesses in the frozen domain with score at least the certificate. Check against the retained local m-th. Start at zero if necessary. If the original kth hint produces fewer witnesses or a certificate above them, rerun that shard with floor zero before emitting the round-one response. Charge this. With zero start, no full heap means no positive pruning threshold. Assert or use exact fallback on any unproven case.
- Optional cheaper floor without new stored bytes: for one query term, take block maxima **only for distinct posting blocks whose entire possible document interval is inside the frozen domain**. The m-th largest of those weighted exact maxima witnesses m distinct documents for that term. Take the maximum across terms and subtract one integer unit, saturating at zero. Never add across terms. Never use a rounded-up bound as an achieved maximum. Blocks straddling an unknown range are ineligible. The first version uses zero. Test this variant only after verifying the metadata semantics and charging metadata scans.
- Keep K=160 in the retained heap. When a global cutoff exists, compare the **best possible full key** of a range with the provisional K-th key. Include equality as needed. If a range has exclusive span [lo,hi), its best possible tied ID is lo. A safe reference follows. Use one canonical representation of score in this test.

```python
def repair_needed(upper, shard, lo, kth, proven=True):
    # kth is (-score, shard_ordinal, internal_docid), smaller wins.
    # None here means a proven absence of omissions. A lost certificate
    # uses proven=False, even if upper is also None.
    if not proven:
        return True
    if upper is None:
        return False
    if kth is None:
        return True
    return (-upper, shard, lo) <= kth

def check_tie_fixture():
    t = (-7, 39, 3)  # 40th shard, 4th document
    assert sum(7 >= -t[0] for _ in range(953)) == 953
    assert sum(repair_needed(7, s, 0, t) for s in range(953)) == 40
    assert not repair_needed(7, 39, 4, t)
    assert repair_needed(None, 40, 0, t, proven=False)
```

**Proof obligation.** A repairing shard other than the shard of the cutoff has m retained witnesses that precede the provisional K-th. This follows either from strict score or from the shard tie-break. These witnesses are disjoint across shards. At most floor((K−1)/m) such shards plus the boundary shard can qualify, hence ceil(K/m), equal to 40 at 4 and 10 at 16. If fewer than K total retained hits exist, each normally certified repairing shard still contributes m, bounding their number by floor((K−1)/m). Unknown, fallback or invalid cases need explicit separate accounting. Under an external-ID-first tie order the shard argument no longer holds. Never apply this count to optional expansions or convert it directly to a CPU fraction.

**Exact repair must also survive huge ties.** The existing E17_TIE_CAP is 65,536. Test 65,537+ ties in reverse route order. Prefer bounded streaming top K with a complete comparator and tie-safe pruning. When full, suppress a block only for strictly smaller score or proved losing best ID. For integer-score MaxScore with a strict greater-than floor, pass score−1 to retain equality, and keep the heap's real key for replacement. Patch all early-stop checks. A slow reference can use an exhaustive document-at-a-time accumulator on selected ranges with a K heap. If the existing tie buffer saturates, take that fallback and charge it. Do not write a giant tie list. Cross-check m>K errors, empty domains, zero-score filtering, absent certificates, duplicates, near-equal scaled scores and invalid metadata. Missing responses require retry on the other replica or explicit failure.

**Communication.** Reduce retained hits at each host to its exact host top K, with ownership fixed for that request. Keep local certificates and witnesses on the host. The coordinator merges up to S×K hits and returns the cutoff to the hosts. No host-local top-K truncation can remove a necessary global winner if the comparator agrees. Do not discard local witnesses used to prove the repair bound. At 46 hosts, 160 hits, 16 packed bytes/hit, 70 misses/s, one full host reply round is ≤8.24 MB/s aggregate payload versus up to 170.8 MB/s from 953 unaggregated replies per query stream. Measure actual headers, IDs, second replies, fan-out and NIC utilization. Return evidence only for final 160. Validate frames against the generation and request ID.

**Forecasts and gates.** R1 old synthetic planner 953 repairs, corrected ≤40 (regression invariants, not ledger wins). R2 real 20-partition m4 repaired share 1–35%, R3 m16 0–8%, R4 m4 replay CPU 1–35% of shallow, R5 Q+C2 m4 at 42-host nominal cap shallow CPU .60–.90× paired B0, physical 1.8–3.6 MB, R6 extra online router/domain work 0.25–1.8 ms/shard. Record components separately. The 20-shard ratios need not hold at 953. Zero exact mismatches and zero unexplained bound violations over 10,000 generated cases, adversarial families and all evaluated real queries are required. Any mismatch blocks adoption and triggers a minimized test. Keep the original planner for historical comparisons.

**953-shard simulation.** Sample entire shard-query tuples conditional on query, not hits independently. Use measured group sizes 5,10,20, leave-shard-out checks, and stress 953 with tied scores, unique winners, concentrated topics, repeated small partitions and per-host correlated slowdown. Duplicate IDs get distinct synthetic shard ordinals only in simulation. Carry measured costs of the actual repair sets, with cold/warm sensitivities. Repeating 20 partitions creates artificial ties. Report this as a stress scenario, never as 953 independently measured shards. Distinguish a mathematical count bound, empirical CPU, and physical I/O. No guaranteed dollar saving is assumed for this audit.

## 6. E23b — Buy additional recall with the global cutoff and posting-page reuse

**Primary invention candidate.** I propose *threshold-guided range expansion*. No neural page encoding, new persistent index or extra judge candidates. Estimated 8–16 engineer-hours for full acceptance, 2–4 hours for a diagnostic pilot, 0 laptop GPU-hours using CPU judges. Start the pilot tonight. A successful implementation can continue while unattended.

E21 estimates the cost of an entire budget mostly from CPU proxies. Real assigned work varies by query. After the first shallow pass we know much more. We have an achieved lower bound on the 160th score, the unread term bounds, and the pages whose prefetch was already requested. Use all three to choose **which further ranges can still contribute and which postings must be read to find every such contribution**. Add them to E17's existing return trip. Pay for the second trip when the original request needed none.

### 6.1 Frozen algorithm

1. Execute E23a over exactly Q's domain. Use m4+C2 at production and matched controls throughout, m16 default reported separately. Retain all certs and mandatory work. Compute global T from the first-round actual retained documents. Any eventual exact top-160 cutoff on a wider domain cannot decrease. If fewer than 160 retained documents exist, use the no-cutoff path below. Never use relevance judgments, future hits, H, or the final threshold to make decisions.
2. On each shard consider the next **eight** positive-bound ranges in the frozen route order, up to router position 24, excluding Q's domain. This is an optional superset. Obtain U[t,r] = query weight × conservative term maximum for that range from range_max in crates/se/src/postings.rs. Use the same analyzer and integer score arithmetic as E17. Promote sums to checked u64. A safe local minimum L is the **smallest positive local integer score whose canonical scaled value reaches T's score**, by monotone binary search. If uncertain, round down conservatively. Keep ties. If T is absent use L=1; candidates must have positive impact. A range with sum U < L can contribute nothing.
3. For other ranges find a set of generating terms G such that sum U over terms **outside** G is strictly less than L. Every competitive document must then occur in a list in G. This is the essential-list principle. Estimate the cost of G by the union of physical 4 KiB posting pages overlapping its applicable blocks, subtracting pages already requested for this query by C2 or another selected generator. This is an estimate of incremental work. Include a nonzero posting-scan charge even when every page is shared.
4. For a posting block use the inclusive conservative interval from previous block last doc + 1 (zero for the first) to this block's last doc. Include all intersecting blocks. Compute their byte spans from the block offsets, including the final payload end. Convert offsets to **absolute file offsets** before page alignment. Add table/short-list bytes if they must be read. Identify pages by (file generation, file ID, page number). Use small sorted disjoint intervals, never a bitmap for the whole shard. Log the exact requests issued by prefetch_from and cursor lookahead without changing their behavior. An advised page may still fault.
5. For ≤8 distinct active terms enumerate every nonempty subset. Above eight, greedily add the term maximizing U divided by incremental cost until safe; deterministic ties by term ordinal. Bound planning time and report it. Use 8 as the **term** limit, independent of the eight eligible ranges.
6. Define the cost of one plan in units of 4 KiB pages as 1 + newly requested pages + ceil(estimated generator postings/1024). Estimate postings as block counts × block size, capped by df, with short lists charged by df. Select the lowest-cost safe plan per range, ties by generator count then term ordinals. Give each range priority 1 / ((1 + j/4) × cost), where j=0 is the first eligible extension in the original order. Recompute incremental costs after choosing a range. Ties by route position then range ID. Admit **at most four** additional ranges per shard and only plans fitting a cap from {16, 48, 96} units per shard-query. Do not transfer unspent units between queries. This limits the plan estimate, never the required completion work.
7. In the mandatory repair RPC or a separately charged continuation, execute the union of generator lists in increasing internal doc ID. Generate each ID once and sum all query contributions exactly. Skip auxiliary term probes only when partial + remaining upper bound < L, strictly. Seek lazy auxiliary cursors with next_geq, ordered by descending potential contribution, and meter their real cost. Never insert partial scores. Issue C2-style first reads for selected generators together. Auxiliary faults are charged. Throw away hits below L. Use a bounded K heap, complete tie comparator. A high-cost plan that was admitted still has to finish. Output K per host after union with original and repaired hits. Merge, deduplicate by stable identity, judge exactly 160 as before or all if fewer exist.
8. If no global cutoff exists, all positive contributing terms become essential unless their omitted upper sum is zero. Use the same cost test. Never pretend to have a competitive cutoff in a one-shard experiment. Missing metadata disables optional expansion for the affected range, with an explicit counter. A missing mandatory certificate always requires conservative replay.

**What is exact.** The original Q domain is never dropped. Every promoted query's raw candidate pool equals the canonical exhaustive lexical top K on Q plus the actually selected new ranges. A document omitted by the generator inequality cannot reach T. Original Q omission repairs still run. Partial-route selection remains approximate relative to H. Additional lexical candidates can displace relevant incumbents and reduce final relevance. Quality must be tested.

### 6.2 Reference implementation for the planner

Add python/e23_plan.py for validation and crates/se/src/expand.rs for the serving path. The small reference below uses Python sets only for the pilot. Values in bounds must already be weighted. Pages must include byte offsets in a shared address space. Apply the same tie-break in Rust.

```python
from itertools import combinations
from math import ceil
from fractions import Fraction

def cost_of(g, pages, postings, requested):
    union = set()
    for i in g:
        union.update(pages[i])
    return (1 + len(union - requested)
            + ceil(sum(postings[i] for i in g) / 1024)), union

def drivers(bounds, pages, postings, requested, L):
    ids = tuple(i for i, u in enumerate(bounds) if u > 0)
    total = sum(bounds[i] for i in ids)
    if total < L:
        return None

    def safe(g):
        return total - sum(bounds[i] for i in g) < L

    if len(ids) <= 8:
        plans = (g for n in range(1, len(ids)+1)
                 for g in combinations(ids, n) if safe(g))
        g = min(plans, key=lambda p: (
            cost_of(p, pages, postings, requested)[0], len(p), p))
    else:
        g = ()
        while not safe(g):
            old = cost_of(g, pages, postings, requested)[0]
            def key(i):
                new = cost_of(g+(i,), pages, postings, requested)[0]
                return (-Fraction(bounds[i], max(1, new-old)), i)
            i = min((i for i in ids if i not in g), key=key)
            g = tuple(sorted(g+(i,)))
    cost, union = cost_of(g, pages, postings, requested)
    return cost, g, union

def extend(candidates, already, L, cap):
    # rows: (original_tail_position, range_id, bounds, pages, postings)
    chosen, requested, used = [], set(already), set()
    for _ in range(4):
        options = []
        for j, r, u, p, n in candidates:
            if r in used:
                continue
            plan = drivers(u, p, n, requested, L)
            if plan is None or plan[0] > cap:
                continue
            cost, g, touched = plan
            options.append(((4+j)*cost, j, r, cost, g, touched))
        if not options:
            break
        _, _, r, cost, g, touched = min(options, key=lambda x: x[:3])
        chosen.append((r, g))
        used.add(r)
        requested.update(touched)
        cap -= cost
    return chosen
```

**Tests.** Enumerate all masks on toy terms, including U = L, residual = L, zero caps, repeated stems, overlapping file offsets, last partial block, 9+ terms and common one-term ties. For every selected domain compare ordered IDs and scores to an independent exhaustive scorer. Never use the same pruning implementation as the sole reference. Add se e23-trace and se e23-replay, or a shared explicitly versioned extension to se e17-shard and se e17-repair. Save plan masks, L, certificates, estimate versus measured costs, new entrants to rank 160 and actual judge movement. Treat the existing e17-shard --only reference field carefully. In that mode the code clones B0 rather than producing the full tie reference.

### 6.3 Cheapest test, calibration and kill gates

Use these exact deployment inputs throughout. Q is the frozen E21-Q routing policy with the train2k router. H searches all eligible ranges. Score each v1 and v2 candidate by the same MiniLM-L6 revision fbf9045, tokenizer and E13g rule as the paired control. Store 240 WordPieces, use all up to 192, otherwise the 64-token lead, separator and selected 127-token evidence. Use the existing query cap and DF scope. Use CPU fp32 on runners for both arms where available and record any difference from historical GPU logits. Cache scores by model, exact assembled input and backend, never passage ID alone. Show B0-to-canonical tie deltas separately. For v1 compare the new single-index path with the original C2-independent quality reference, and the new 14-shard path with a new 14-shard Q baseline on the same qids.

**Estimator calibration.** Split train2k via the original E15 manifest. Limit fit parameters to the frozen three caps. On the 1,600 fit queries estimate measured mean and cost-bucket ratios for shortlisted choices including auxiliary probes. On the remaining 400 evaluate the paired policy totals without refitting. Where only aggregate physical reads are measurable, replay the full validation workload in its own groups for the baseline and all three choices. Use scripts and the runner structure in [E19b](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/.github/workflows/e19b.yml). If the live benchmark cannot be obtained before expiry, keep all policy cost claims exploratory.


**Opportunity first.** Use train2k on v1 plus a 14-shard, disjoint, deterministic v1 partition for the distributed pilot. Keep the current single 8.8M layout as a separate control. Use existing runner build paths, fixed train2k router, shard-local stats and the existing judge. If single-shard retained K is absent, publish the rate. Never synthesize 14 independent shards by copying v1 hits. Reproduce Q for each layout. On a fixed 400-query subset of the 1,600 training portion, measure all cap variants and an unlimited search of the eligible tail for diagnostic coverage. Record both gains and losses to R@160, not just the number of new hits. First skip neural scoring.

- Kill the expensive expansion branch if the union of Q and all eligible tail documents contains fewer than four additional train-relevant query hits out of 400, or if no cap changes at least 3% of top-160 pools. If the page-overlap ratio is <2% on all caps, retire the reuse-specific novelty claim and keep the simpler driver experiment as an ablation.
- Cheap production trace in parallel: on 20 actual partitions compute real provisional cutoffs, plans and exact replays. On the 105M merged shard measure Q+C2 and the price of extending an individual shard across a **predeclared threshold sweep** using its own retained ranks 1, 4, 16, 160 and no cutoff. Missing rank means no cutoff. Do not import another shard's raw impact units. Measure additions and any mandatory repair separately. This is a sensitivity curve, not 953-shard performance. An exact local full-ranking oracle is allowed only as a diagnostic, never an input to selection.
- If full Rust code risks missing expiry, log per-query per-range upper bounds, block-page intervals, initial C2 requests, postings counts, and paired baseline times first. Compress interval summaries. Offline policies can then be replayed for estimated admission rates. No physical speedup can be claimed without executing the selected policy.
- Compare Q alone, Q plus the next contiguous ranges under matched resources, the best static/frozen E21 budget adjustment, and the proposed method. For the simple E21 competitor use 0.5, 0.75 and 1.0 times **both** frozen Q penalties with costs recalibrated to m4+C2 from paired train-only traces. Also benchmark the proposed selected domains with ordinary exact MaxScore at T, and the same planner ignoring page overlap. This separates added budget, global screening, drivers and reuse.
- Freeze the single cap on seed-1515 validation using highest MRR among configurations with ≤12% incremental aggregate CPU and ≤20% incremental physical reads against complete corrected Q+C2, ties to smaller cap. Require a mean improvement ≥.002 on validation to spend more judge work. Keep the 400-query screening subset distinct from validation. If only proxies exist, mark choice provisional and require direct confirmation before adoption. Charge extra host and network work.
- Once fixed, evaluate dev 6,980, DL19, DL20 in matched layouts, then DL21/DL22 at 138M on 14 runners if the v1 gate holds. For v2 add a trace step before the deletion of indexes in .github/workflows/e19v2.yml. The old jobs deleted per-budget runs and retain only specific controls. Use a second deterministic shard build and replay with coordinator plans if workers cannot persist indexes between jobs. Prefer a bounded per-range top-160 export for the eight eligible ranges for *quality only*, if cheaper. It suffices for exact ranking in the selected domain. Obtain T from genuine first-round retained hits, never from exact top-160 references. Keep identical tie semantics and enough score precision. Never time this export as online serving.
- Run the 3M/10M ladder only after a valid 138M result. No full v2 on the laptop. Keep wall-clock, incremental disk, network, repair and queue measurements, even on a miss.

**Forecasts** against Q on the same layout, new prospective tests only. X1 zero new persistent B/page, X2 0.2–2.5 admitted ranges per shard-query on the distributed pilot, X3 changed candidate sets on 8–55% of queries, X4 aggregate CPU 1.02–1.18× and physical reads 1.01–1.25×, X5 dev MRR +.001 to +.012, X6 DL19 and DL20 each −.008 to +.025, X7 138M DL21 −.005 to +.020 and DL22 −.006 to +.018, X8 absolute R@160 change at 138M grade ≥2, DL21 +.001 to +.025 and DL22 0 to +.012. X9 change in DL22 slope −.006 to +.012 per decade, high uncertainty. These are engineering priors based on the gaps between Q and E, not measured improvements. Report misses independently.

**Adoption.** Require exactness for the chosen domains. On the prespecified 14-shard v1 trial require dev +.003 or more with paired 95% lower bound >0 and no DL19/20 drop >.005. Preserve the separate original-layout result. Require a gain over the best matched cheaper routing control by ≥.002 dev or ≥5% lower CPU at quality within .002. For transfer require neither DL21 nor DL22 below matched Q by >.005 and their mean improvement ≥.005. Require whole-fleet cost or throughput to be nondominated and p99/maintenance fully costed. For a scaling claim require a less negative paired slope than Q on DL22, no DL21 slope worsening >.005/decade, and publish the interval. No significant slope claim if its interval includes zero. If the simple comparator wins, adopt the simple comparator on its own evidence and retire the additional machinery. No training on misses.

## 7. E24 — Move only the second evidence copy

**Priority 3.** Run the pure placement solver immediately, independently of E23. Estimated 2–4 engineer-hours for arithmetic and evidence trace, another 4–8 for a prototype and fault tests, no GPU. Capture the 105M store measurements before Dec 26. This is a systems optimization. No change to page content, lexical scoring or judge inputs.

### 7.1 Why this is preferable to removing replicas

Every uncached query touches 953 logical lexical shards. Only 160 finalists need evidence over the entire fleet. The historical placement bundles all content into a 635.464-byte record twice. Separate the backup evidence first. Preserve two *complete* readable lexical copies on different index hosts. Keep each primary evidence shard on one of those hosts. Place each secondary evidence shard on any other eligible host, including one of the three already-billed AX102 coordinators, conditional on measured role capacity. Only contact it on primary failure, maintenance or a controlled read-back drill. This avoids routine reconstruction traffic and tests whether the 46-host floor is a placement artifact.

Input sizes for planning from capacity_frontier.py and E13h:

- N=953 full-size shards (last partial conservatively padded), P=104,938,071. L=ceil(P×377.12) = 39,574,245,336 bytes per lexical shard including 22+10 allowances. V=ceil(P×258.344) = 27,110,121,015 bytes per evidence shard assuming one codebook. Count additional metadata and file system allocation in the measured manifest.
- Two copies require about 127.1004 TB. Per index server use 2.88 TB after 75% fill. At 44 hosts the pooled deficit is only 0.3804 TB. At 42 hosts it is 6.1404 TB. Whole shard placement needs more. At 40 it exceeds 11.9 TB, greater than three coordinators' total usable NVMe. Do not claim 40 using only those devices.
- With a further 10 GB scheduling reserve per index server, 44 hosts have 30×43 and 14×44 lexical copies. They can hold up to 30×43 + 14×41 evidence copies, leaving 42 backups to offload, 14 per coordinator, about 380 GB each. At 42 hosts, 26×45 and 16×46 lexical copies leave 258 backup evidence shards, 86 per coordinator, about 2.331 TB each. Check the arithmetic against actual capacities.
- Planning cap per coordinator: min(2.40 TB, 2.88 TB minus all existing role commitments, result cache if disk backed, logs, staging and update reserves). Also stress 0, 0.5, 1.0 and 2.0 TB free per coordinator. Report required free TB as an inequality, not as verified available space. No credit for unpriced capacity. Keep the two coordinators retained for other duties and failover. Count any new server at its full price.

### 7.2 Concrete solver and serving path

Start with whole logical evidence shards. Use a deterministic example followed by measured variable-size bin packing. For each index host pair distribute the two lexical copies across opposite halves of the fleet. Rotate which pair member owns evidence primary. Spread failovers across peers. Never duplicate both evidence copies on one machine. One feasible *starting* construction is below. Test balance under failure even when placement succeeds.

```python
from math import ceil

def plan(S, co_limit=2_400_000_000_000, reserve=10_000_000_000):
    if S % 2 or S < 4:
        raise ValueError("even fleet required")
    N, P, half = 953, 104_938_071, S//2
    L = ceil(P*377.12)
    V = ceil(P*258.344)
    free = [2_880_000_000_000-reserve]*S + [co_limit]*3
    rows = []
    for i in range(N):
        a = i % half
        b = half + (a + i//half) % half
        primary = a if (i//half) % 2 == 0 else b
        free[a] -= L
        free[b] -= L
        free[primary] -= V
        rows.append([i, a, b, primary])
    if min(free) < 0:
        return None
    for row in rows:
        eligible = [h for h in range(S+3)
                    if h != row[3] and free[h] >= V]
        if not eligible:
            return None
        h = min(eligible, key=lambda j: (j >= S, -free[j], j))
        row.append(h)
        free[h] -= V
    return rows, free
```

Implement python/e24_place.py. Audit the construction with actual shard-size vectors and conservative 1%, 3% and 5% size variations. Include snapshots of old/new copies during refresh under the reserved capacity. If greedy fails, try deterministic largest-first placement with bounded swaps, or a bipartite capacity flow for equal-size backups. Report a heuristic failure as such. Enforce per-host disk space, RAM, CPU at peak, random-read limits, bandwidth and full scan of all single-host failures. A deployment that loses both copies under a single failure fails immediately. Label failure-domain guarantees for hosts, racks and sites separately. Test a replica-half outage as a sensitivity; split placement can change its guarantees.

Define e24-manifest-v1 with generation, logical_shard, immutable lexical UUID/order hash, page_count, internal-ID map hash, both lexical hosts, both evidence hosts, backing file names, token limit, tokenizer/model hash, offsets, actual bytes, content digest. Resolve by (generation, logical shard, internal ID). Use the exact order.txt from the successful E13h job, including the non-numeric partition order. Reject stale or corrupt data. Verify every new generation before atomic activation. Keep previous-generation readers pinned. Do not copy codebooks repeatedly into resident memory. Compare one-model accounting to the as-built 259.77 B/page.

**Data path.** Extend crates/se/src/prefix.rs with a read-only access interface using the existing locate/get methods. Build an optional helper in crates/se/src/e24.rs. Route one request per evidence owner containing generation, request ID, local page indices and destination slots. Owner issues batched prefetch, returns compressed bytes and counts. Coordinator restores order, decodes and invokes unchanged E13g and E20. Keep E20's existing judge frame version intact. Validate bounds, corruption, timeouts, idempotent retry, wrong generations and duplicate replies. On owner failure fetch from the second host. Do not silently substitute lead text, stale IDs or fewer candidates.

Use a separate .github/workflows/e24-store.yml based on e20.yml. Download the 20 prefix artifacts only, plus compact selected ID manifests and frozen query metadata. Never require simultaneous storage of merged postings and all prefixes. Capture requested offsets and counts, page-level read traces, and faulted blocks. Compare original E13h's 1,000×160 test and an actual Q+C2 candidate trace with each one's own monolithic reference. Always check every selected sequence, including duplicate IDs and the final record in each store. On one CPU runner emulate owners in separate processes, not as independent physical hosts. Replay with coordinator cache contention, scheduled primary outages, failed coordinator, skewed candidate concentration, and rebuild reads/writes. Time the reference and variant with the same disjoint warmup.

**Expected work.** 160×258.344 ≈41.3 KB of mean compressed data per miss before framing; at 70 misses/s about 2.89 MB/s aggregate. This is a planning estimate because finalist lengths are biased. E13h observed roughly 1.09 MB of disk reads per request, giving 76.3 MB/s aggregate at that rate. Tail latency, owner fan-out, coordinator failure and per-host contention matter more than the mean. One of 42 hosts losing its primary records affects roughly 160/42=3.81 candidates per request in a uniform illustration. Use the actual trace.

**Predictions.** S1 44 hosts need 0.25–0.70 TB per coordinator; S2 42 need 2.0–2.6 TB each under a balanced uniform forecast; S3 exact sequence changes 0; S4 secondary reads add 0–8 ms p99 over the same process-separated healthy configuration under one simulated lost primary; S5 nominal 42–46 hosts after all resource checks. Keep arithmetic unit tests separate from measured forecasts.

**Adoption.** Require successful failure enumeration, zero ranking-input changes, both copies readable, measured occupancy and a valid full cost model. Healthy p99 evidence preparation ≤1.10× the matched process-separated control, failed-primary p99 increase ≤15 ms, no drops, all required queue cells pass when repriced. Include failure recovery and cross-machine sensitivity. No 42-host claim from capacity arithmetic alone. If 42 fails, try 44. If 44 fails, retain 46. If only loopback or reserved capacity evidence exists, call the lower-cost variant conditional.

At matched counts the saving for 44 is $734.16 and for 42 is $1,468.32. With the provisional E22 frozen scope those give $25,962.87 and $25,228.71 at 50 q/s, before new charges. These are conditional scenarios. At high throughput, CPU or I/O can force the fleet back up and the saving can disappear.

**Fallback opportunity only.** Two complete copies on 44 identical, bundled hosts would require ≤623.745 B/page, a cut of 11.72 B/page, about 4.54% of the 258.344 evidence bytes. For 42 the cut is 38.84 B/page. If no coordinator capacity can be supported, record these as the next lossless compression targets. Do not truncate the evidence, collapse distinct pages, or deploy parity this round.

## 8. E20b — A bounded scheduling experiment, no new model

**Authorize now, after dispatch of the expiring work.** Estimate 1–2 engineer-hours screening and 3–6 more only if promising. Zero GPU-hours for simulation, ≤1 laptop GPU-hour for the first real service trace. Do not retrain MiniLM or decrease depth. Use [E16](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/E16.md) and the existing E20 queue data. E16 already tried splitting a request four ways. Repeating that is a control.

At 50 average q/s a 30% cache means 70 peak misses/s. The existing seven-billed-GPU full-transfer frontier is 64.0625 misses/s. Closing this requires **9.27% more admitted rate**, not necessarily 9.27% more raw pairs/s. With no transfer it is 49.6094 and needs about 41% more. Six active workers process an average 11,200/6=1,867 pairs/s at 70 misses/s before burst and tail constraints. The measured WEB batches already contain 160 mostly long rows. This makes large padding savings unlikely. Test early.

### 8.1 Cheap screen

- In python/e20b.py import the same arrivals, summarize, service tuples, coordinator stage and stability checks as python/e20_queue.py. Inputs are runs/phase20-e20/run/seq-capped.jsonl, runs/phase16-e16/queue-spec.json and the E20 web query IDs. Reproduce the original E20 control at 60 and 70. Validate tuple alignment, elapsed seconds and tails. Use common random streams per cell; service distributions must not change the arrivals.
- C0 unchanged E20; C1 E20 with four FIFO pieces of 40 and a completion barrier as E16 architecture 2. No new saving credited for already-measured E16 optimizations.
- **J2 scheduling** (distinct from E17 C2 prefetch). Use the same 160 rows. When two or more GPUs are idle and a single request is ready, allow four 40-row pieces to use idle capacity. With a backlog, pack length-compatible rows from different requests into batches of 40, 80 or 160. Only take from the oldest four outstanding requests. A worker pulls only while idle. Never delay the oldest request just to fill a batch. Dispatch an aged partial batch after 1 ms or immediately if remaining estimated slack <20 ms. If there are 160 outstanding rows from the same request near deadline, prefer the existing complete call. Return at the last piece. Deadline measured from original arrival. Stable scheduling ties by ready time, request ID, then slot. Do not use future service times.
- Deterministic reference for the choices: build each request's four contiguous groups of 40 after a stable sort by rounded-up-to-8 sequence length. Keep inverse permutation and full request/slot IDs. Pick the oldest available group first. If the single-ready-request split rule fires, dispatch one group at a time to idle devices. Otherwise if only one GPU is free and there is only one ready request, issue it whole. Otherwise take up to three further groups from the window with padded lengths closest to the first, ties by age, using 4, 2 or 1 groups. No intentional wait is required when there is work and a free device. When all groups share one length, first try whole-request FIFO unless the idle-worker split condition applies. Do not let splits starve earlier incomplete requests. Model serialization, mask construction, queue and reassembly, extra transfers and synchronization. Send the query tokens with each new group if needed.
- Screen splitting separately from packing. Compute the token-padding opportunity from actual rows, including a hypothetical best packing within the window. Report token counts and sum of squared padded lengths. Never price savings by padding alone. If C1 fails and even the optimistic J2 simulator cannot improve the 70/s worst-seed tail by 10% or pass the seven-GPU check, stop. An optimistic screen can only authorize measurement.
- Otherwise add the J2 shape timing matrix to python/e20_worker.py or a sibling. Measure batch 40/80/160 at the actual padded lengths. Five interleaved repetitions, warm compile outside timing, log eager fallback, synchronized host wall and GPU event times, peak memory and service distributions. Use real mixed rows. If WEB rows are unavailable use E13h's small selected export or gather during the store capture, without putting them into Git. Verify 88 document queries and holdout WEB rows. A serving-only change requires all token IDs and masks exact, max logit drift ≤.02 against the same E16 backend, zero top-10 document-ID order changes on the registered replay. If different, label as a new ranker and defer adoption.
- Simulate the actual distributions at full, half and no transfer. Tune no policies on seeds 7–11. Use diagnostic seeds 1–3 only for debugging. Final check seeds 7–11, 1,800 s each, bursty H2 c²=4, 60 and 70/s, 6–9 billed with one down, backlog bound 5,000, zero drops, stable, every resource utilization <1 and every seed p99 <250 ms. Confirm survivors with additional seeds 21–25 and a real process-boundary run on CPU with trace-driven workers. Call it emulation. Add network sensitivities. Do not claim a multi-GEX45 measurement.

**Predictions.** J-P1 seven billed at 70/s with full transfer, worst-seed p99 205–330 ms; J-P2 sustainable rate +0–12% against E20; J-P3 zero or one fewer billed GPU; J-P4 no-transfer plus 30% cache still needs ≥8 GPUs. Promote only if correctness holds and the measured-distribution frontier saves ≥1 GPU in at least one reported scenario or increases sustainable rate ≥5% at the same fleet without a nominal regression. Otherwise retain E20. Paying for eight or nine GPUs after E22 remains a valid solution. Do not optimize exclusively for the previous budget.

## 9. E25-DIAG — Why DL22 falls with corpus size

**Begin the small diagnostic tonight.** Estimated 2–4 engineer-hours, normally zero GPU-hours. This is attribution, independent of E23 success. The observed H−Q DL22 gaps grow from .0086 at 3M to .0380 at 138M. The corresponding decline of H is .0866 and of Q is .1160. The additional routing shortfall is .0294, about 25% of that endpoint decline. This accounting does not identify the remaining cause. H is the same judge applied to BM25's full-domain top 160. It is not a neural oracle. Reject any automatic diagnosis of duplicate interference.

### 9.1 Cheap exact decomposition

Use the two small v2 run families from §2, including per-shard policy runs, qrels, pooled texts and judge outputs. Locate files by manifest, not guessed globs. Verify that scores are E13g, not W96. The [v2 workflow](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/.github/workflows/e19v2.yml) removes b*-*.trec local budget runs before upload. Check coverage. Do not assume a missing rank 161–320 is a negative. Replay identical controls to within .001 or quarantine the cell.

For each query, size, set and policy Q/E/H/A compute C = BM25 candidate set, J = official judged nDCG@10 of MiniLM on C, O = nDCG@10 of the best possible ordering of C by known grade using the **full query IDCG**. Sum exact loss terms:

    1 − J_Q = (1 − O_H) + (O_H − O_Q) + (O_Q − J_Q)

The terms are full-domain candidate shortfall, signed routing-induced opportunity change and ordering loss on Q's pool. Also give O_H−J_H. O_H−O_Q can be negative because the pools are not nested. Fit each term on the same log10 sizes, report the signed slopes and verify they add. These are judged-data quantities with incomplete labels.

1. Keep the original graded qrels unchanged. Report R@160 for grade ≥2, known-relevant count, first relevant rank, oracle, judged@10 and judged@160, fraction of missing text, source-document repeats and exact duplicate token sequences. Use the NIST [2021](https://trec.nist.gov/data/deep2021.html) and [2022](https://trec.nist.gov/data/deep2022.html) conventions. DL22 includes propagated judgments for duplicate passage classes. Verify the ID conversion in the project's corpus mapping. Never feed official equivalence labels into retrieval.
2. For a diagnostic only, collapse official duplicate classes where available **both in qrels and rankings**, recomputing IDCG, first occurrence per class and maximum known grade. Report representative-ID mapping coverage. If the mapping is unavailable, label that test unmeasured. Separately use an observable proxy for same-source and near-duplicates, e.g. lowercase whitespace-normalized 5-word shingles, Jaccard ≥.85, exact equality for strings shorter than five words. Count duplicate crowding among ranks 1–10, 1–160 and missed high-grade passages. Report raw and class-level results separately. A changed metric cannot win the deployment gate.
3. Rejoin the actual documents across adjacent sizes. Tag a previously relevant top-10 passage lost because it left H, left Q but stayed in H, stayed in Q but was outranked, or became affected by an input/score change. Recompute rank-condition entrants versus pre-existing candidates. Check if the same pair's evidence changed with IDF. The ladder retains judged positives by construction. Do not assert a natural sample or treat 14-shard passage results as 953-shard web-page evidence.
4. For length: count underlying body lengths >192, >240 and >480 with the same tokenizer, plus actual changed inputs. Bound the per-query maximum possible effect by the share of queries with any changed candidate input. If <1% of queries can change, skip a costly length sweep. Otherwise compare E13g against a 480-token replay only on changed inputs, same 160 and same query cap, common CPU backend. Reuse unchanged logits only if that backend and tokenization match. Mark this a diagnostic with its own inference/storage costs.
5. For depth: offline merge the union of retained **local** H160 pools down to 320 or 640 only if certifiable. For a given query a candidate global cutoff must beat every shard's first potentially omitted score, conservatively the shard's last returned score for a full list. Require strict inequality unless tie information proves safety. Verify that text and scores exist for additional IDs. If any ambiguity, label that query uncertified. Report bounds and coverage. Never use a selected subset as the full benchmark. A deeper Q pass follows the same rule on Q's frozen domains.
6. If fewer than 95% of queries certify or extra text is absent, piggyback true local H/Q@640 and candidate-only texts on the next authorized v2 pass. If no new v2 pass is warranted, publish partial bounds. Do not download the whole corpus for this diagnostic. If all queries certify, calculate O160/O320/O640 first. Only run a deeper CPU judge if the DL22 O320−O160 difference is ≥.010 and data are available. A bigger oracle is an opportunity, not an observed judge gain.

**Predictions.** D1 DL22 H oracle decline .025–.13 over 3M→138M, D2 H ordering-loss change −.04 to +.08, D3 among Q160 candidates <10% exceed 240 WordPieces at 138M, D4 signed class-collapse change in DL22 Q slope −.020 to +.020 per decade, D5 138M DL22 O320−O160 .005–.080. Use the historical slope definition and paired intervals. Keep untestable cells untested.

**Next decision.** If full-domain candidate loss explains ≥50% of the observed decline and O320 recovers ≥.015, prioritize economical recall at fixed 160 judge slots. If ordering accounts for ≥50%, prioritize an independently evaluated cheaper or stronger judge, including model input controls. If duplicate and judgment conventions change the slope by ≥.015, lead with evaluation sensitivity and a fresh evaluation plan. If none is decisive, report mixed causes. Never remove pages to improve a 100B-page claim. Do not train on DL22. E10 substitution, E11 feedback selection and E18 depth reduction stay retired as tested.

## 10. D3 — Ranked research portfolio

Ranked by expected value to this project. These are subjective planning estimates, conditional on the implementation gates. They are not indexed as measured probabilities or independent prediction wins. Cost changes are at 50 average q/s with contingency, throughput changes at a fixed fleet relative to the corresponding matched control. Discrete savings depend on which resource binds. Do not sum the rows.

| Rank | Direction | Relevance expectation | Sustainable q/s effect | Monthly saving | P(useful result) | Engineer hours | Expiring inputs | Novelty |
|---|---|---|---|---:|---:|---:|---|---|
| 1 | E22 dependency and work audit | unchanged within scope | 0% at fixed resources | $1.3k–3.13k after possible builder changes, could be zero | 80–95% meaningful accounting correction | 3–6 | none for proof | audit |
| 2 | E23a+b competitive-score expansion | dev +.001–.012, test v2 separately | −15% to 0% if search binds, 0 if spare | $0 at same fleet, can cost more; compare with matched wider policies | 25–45% beats simple control | 8–16 plus validation | Stage 5 | strongest new hypothesis |
| 3 | E24 independent evidence placement | exactly unchanged | 0 to −10% with fewer hosts | $0/734/1,468 | 55–75% removes ≥2 hosts nominally | 6–12 | both, separate jobs | modest systems integration |
| 4 | E25 DL22 decomposition | diagnosis, no direct change | 0% | $0 | 70–90% narrows next choice | 2–4 | neither, use v2 outputs | attribution |
| 5 | E20b length-compatible scheduling | target identical | 0–12% if judge binds | $0–301 per removed GPU | 20–40% saves a stress GPU | 1–2 screen, 3–6 more | no, optional WEB export | modest |
| 6 | Refit simpler E21 penalties using m4+C2 | dev +.001–.010 | −12% to +5% | typically $0 | 40–60% improves one frontier point | 2–5 as control | Stage 5 | low, mandatory E23 comparator |
| 7 | Lossless contextual evidence codec | exact | −5% to +2% | $0–734 first step | 25–45% crosses 44-host threshold | 6–15 | prefix stores for confirmation | low to moderate |
| 8 | Smaller judge or calibrated layer exit | risk −.020 to +.005 | 0–35% | $0–602 for 0–2 GPUs | 15–35% within .005 on every set | 12–30 | no | crowded literature |
| 9 | Evidence-only parity | exact if healthy and recovered | −10% to 0% | $0–2,202 theoretical 40-host target | 15–35% closes full reliability case | 15–30 | prefix traces useful | standard coding, new placement question |

The highest commercial return tonight is the accounting audit. The strongest research contribution would be E23 beating matched cost-aware widening *after* charging repairs and network work. If simple calibration wins, say so. E24 is preferable to putting erasure decoding in the every-query posting path. Do not assume CPU judging is free. At 70 misses/s one would need 11,200 pairs/s plus headroom. Do not combine exact result caching with a second assumed hit rate on the same requests. Result- or pair-cache reuse requires a trace with query, generation, candidate, tokenizer, evidence and judge version. No relevance-preserving claim for document collapse. A genuine duplicate group must keep URL provenance, lexical/nav differences, evaluation mapping and restoration costs.

## 11. D5 — Unverified assumptions ranked by decision value

| Rank | Assumption | Free next action | What it cannot establish |
|---|---|---|---|
| 1 | 40% result-cache hit rate | Run the complete 0/20/30/40/50% grid plus a signed-off, anonymized chronological trace if one already exists. Replay exact keys with 1/10/60 minute TTL, deployment version and invalidation, bounded LRU and generation changes. Count miss bursts and conditional query costs. Without a legitimate trace, use synthetic streams solely as sensitivity. | Historical AOL/MSN, MS MARCO repeats or Zipf simulations do not measure future Firecrawl demand. |
| 2 | Repair at 953 and fan-out | E23a first tonight, because it expires. Exact proof, real 20-shard replay, merged timing and synthetic 953 stress. | Shard independence, real winner concentration and correlated fleet tails. |
| 3 | 6 GB/s per AX102 | Trace actual block sizes, bandwidth, IOPS, queue depths, skew, CPU and p99. Replay read-only on runner-owned test data with 1/2/4 concurrent workers, within job quota. Price 2–6 GB/s plus maintenance contention. | A runner is not the AX102 or its NVMe pair. |
| 4 | Cross-machine latency | Run loopback process boundaries and user-space delay injection, fixed per-RPC RTT 0.25/1/3/5 ms, isolated and correlated host stalls +10/50 ms at 0.1% and 1%. Combine with request-specific service times, bytes and queues, host concurrency ceilings, slowest-host completion and full second round. | Latency of an actual datacenter fabric and actual cross-host skew. |
| 5 | GEX45 throughput | Laptop E16 protocol, E20b screen, scenario service distributions at 2,552.6/2,347.8/2,143 pairs/s and the observed laptop rate. Solve minimum service rate for each GPU count. Move this risk upward if throughput becomes the goal for the next fleet. | No free test on this hardware verifies GEX45 transfer. |

**Quantitative checks.** At 50 average q/s the seven-GPU full-transfer boundary is cache ≥1−64.0625/100 = 35.94% under the existing queue model. With no transfer eight billed need ≥39.45% (60.546875 misses/s). At 30% cache with no transfer nine carry 73.4375/s in the old table. Re-simulate direct breakpoints under actual preparation times. Seven full-transfer GPUs at 40% give 53.3854 q/s as a continuous estimate, rounded historically to 53.4. Verify at the printed grid point before calling it sustainable.

**Disk.** Raw Q m4+C2 at 60 and 70 misses/s needs 953×2.26499×rate/(46×1000) = 2.82 and 3.28 GB/s per average host before repairs and other work. At 70/s it also needs about 86,816 physical read operations/s per host from 59.864 reads/shard-query. At 42 hosts average bandwidth is about 3.60 GB/s. At 3 GB/s and 70 misses/s the raw disk requirement alone is 51 hosts, rounded up to 52, even before extras. Do not infer sustainable IOPS from sequential throughput. [The C2 summary](https://github.com/NishitVSP/searchEngine/blob/bdcddfe/runs/phase17-e17/e17p-c2/summary.json) reports query times and I/O, not a saturated 46-server test.

**Tail and scaling.** Distinguish query CPU from elapsed time blocked on disk. Keep V7's model convention as a historical view. Model a request as the maximum over scheduled host finish times plus global merge, selective replay and optional expansion, evidence fetch and E20 queue. Draw correlated tuples for the same query. Do not add p99 values as though they form a p99 or multiply median shard latency by 953. Under independence 46 simultaneous hosts require approximately the .99^(1/46) = 99.978th per-host percentile for a 99th-percentile maximum. A sample of 1,000 is too short to estimate that tail reliably. Report dependence stress bands and missing data explicitly.

Update these equations in a new, versioned section:

    S(N) = ceil(N / 104938071)
    peak_misses = 2 × average_qps × (1 − hit_rate)
    index_CPU = peak_misses × E_q[sum over shards of
                (features + route + shallow + fallback + repair + expansion)]
    disk_peak(host) = peak_misses × E_q[actual bytes assigned to that host]
                      + refresh + rebuild + evidence traffic
    delivered_rate = min(CPU, physical IO, IOPS, coordinator, network,
                         judge queue and admission limits expressed in q/s)
    cost = 1.20 × sum(unique monthly line items before contingency)

Keep units explicit. Do not apply 50% headroom twice when demand is already evaluated at the 2× peak. Keep the exact mandatory spare policies separate. Fit B0 CPU and disk exponents again where observations exist. Fit C2 and extension curves independently only with ≥3 budget levels. Do not copy B0's 0.669 and 0.747 exponents to other algorithms. Refit quality on the same three ladder sizes and fixed query list. Show the 100B projection only as a scenario with model uncertainty and a corpus shift caveat.

## 12. Research basis and limits of the novelty claim

I checked the following work alongside the repository. Use these distinctions in the research notes.

- [Anytime Ranking on Document-Ordered Indexes](https://arxiv.org/abs/2104.08976) gives the document-range organization and anytime processing lineage. [Dynamic Shard Cutoff Prediction for Selective Search](https://www.cs.cmu.edu/~callan/Papers/sigir18-Hafeezul-Rahman-Mohammad.pdf) already learns how many shards to examine. Adaptive breadth is established.
- [Using Conjunctions for Faster Disjunctive Top-k Queries](https://research.engineering.nyu.edu/~suel/papers/interunion-wsdm22.pdf) uses essential generators and intersections. [Lucene MaxScoreBulkScorer](https://github.com/apache/lucene/blob/main/lucene/core/src/java/org/apache/lucene/search/MaxScoreBulkScorer.java) already costs clauses using max-window-score relative to iterator cost. [Elastic's MAXSCORE discussion](https://www.elastic.co/search-labs/blog/more-skipping-with-bm-maxscore) explains essential/required terms. Choosing cheap essential lists alone is prior art.
- [Beyond Quantile Methods](https://arxiv.org/abs/2412.10701) studies improved threshold estimation, including safe lower bounds. [Dynamic Superblock Pruning](https://arxiv.org/abs/2504.17045) applies group-level competitiveness to sparse search. [Empirical Asymptotic Growth of Dynamic Pruning Mechanisms](https://jmmackenzie.io/pdf/gmm25-sigirap.pdf) motivates separate measurements by depth and scale.
- [Hierarchical BM25](https://arxiv.org/abs/2608.00229) selects coarse topical groups, then scores inside them. [CertK](https://arxiv.org/abs/2612.31652) derives a distributed threshold from local candidates for sparse attention. [Exact adaptive hybrid retrieval](https://arxiv.org/abs/2608.07152) considers certification over partially observed ranked lists. These are relevant preprints. None supplies this project's performance.
- [Symphony](https://arxiv.org/abs/2308.07470) studies deferred scheduling in DNN serving. [Triton dynamic batching](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html) documents batching trade-offs. [Margin-Gated Cascade Reranking](https://arxiv.org/abs/2611.38368) is a related adaptive-depth preprint. Our negative E18 result and actual E16 service distribution are the controls.
- [Vespa document summaries](https://docs.vespa.ai/en/querying/document-summaries.html) and [OpenSearch segment replication](https://opensearch.org/blog/segment-replication/) provide relevant system patterns. [Azure local reconstruction codes](https://www.microsoft.com/en-us/research/publication/erasure-coding-windows-azure-storage/) and [LESS, FAST 2026](https://www.usenix.org/conference/fast26/presentation/cheng) address recovery I/O in coded stores. E24 tests simpler independent placement first.
- [Topical Result Caching in Web Search Engines](https://arxiv.org/abs/2001.03010) studies topic-specific temporal locality. [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) motivates explicit fan-out and correlated-delay stress. [NIST DL22](https://trec.nist.gov/data/deep2022.html) documents propagated duplicate judgments. [This 2026 RAG scaling study](https://arxiv.org/abs/2607.26497) concerns a different task, and cannot validate our extrapolation.

The narrow E23 research hypothesis is that **using a first-round distributed cutoff to jointly choose optional routed ranges and the exact generator terms inside them, pricing the union of additional posting pages conditional on already-issued prefetch, and combining their execution with mandatory certificate repairs** can improve final judged utility per physical byte. I did not find that complete combination in the work checked. That is a provisional novelty assessment. The mathematics of essential-list pruning, shard cutoffs, threshold sharing and dynamic scheduling is established. If the matched controls explain the gain, publish that finding. Do not claim first-ever status.

## 13. Overnight checkpoints and final report

**Target milestones, not a guarantee that every experiment finishes tonight**

- Hour 0–1: check artifacts, commit registry, launch capture jobs, reproduce the old bill and construct the tie fixture.
- Hours 1–3: E22 dependency and builder audit, E24 placement and E13h manifests, E23a tests and repair trace, E20b control simulation.
- Hours 3–6: finish the paired RAM and I/O runs, implement driver planning and its training screen, run E25 on cached v2 results. If E23 is promising, secure the production timing job before input expiry.
- Hours 6–10: confirm passing configurations, run failure tests, direct queue cells and integration tests. Start only gated v1/v2 work. If a branch fails, use the time for the simpler routing control, verification, scaling tables and a concise reproducibility guide.
- Leave a resumable status after each stage with commit, workflow URL, result hash, next authorized action and reason for any branch stopped. Monitor outstanding jobs within the available session. Use existing approved workflow dependencies where available. Never say a watcher is running unless it is actually scheduled and verified.

**Required outputs.** Suggested names are runs/phase24-dec/{audit,repair,expand,placement,judge,dl22,frontier}, docs/REPRODUCE-24D.md and DECISION-REPORT-24D.md. Update the prediction ledger append-only and add tests for each corrected assumption. Preserve pre-23c and 23c tables. Run repository formatting, Rust tests and clippy, pricing regressions and deterministic Python tests. Check actual CI outcomes. Document scripts, package versions, checksums, failure cases and rerun commands. Keep the README concise and label projected fleet economics as projected.

Give the owner one short morning summary followed by the following decision report.

1. What completed, failed, was stopped, remains running or is blocked? Give commit IDs, CI, run URLs, durations and remaining artifact deadlines.
2. Which of the eight inherited GPUs and the training reserve are still required? Show the exact legacy reconciliation, build capacity, missing functionality and maintained versus fixed-model bills.
3. What happened to the 40-shard repair bound? Give the adversarial case, proof conditions, canonical tie tests, real 20-shard data, full system resource costs and 953-shard stress results.
4. What is Q+C2's actual online work under each cap? Include router/domain CPU, retries, evidence, repair traffic, p99, physical bytes and IOPS. State which assumptions were measured, calibrated or only modelled.
5. How often did E23 find a new relevant document, displace one, or choose no expansion? Which component beat the strongest equal-resource control? Report the judge metrics, recall, oracle, slopes and intervals.
6. Does E24 fit two full copies at 44 or 42 hosts with the actual other roles? What fails first under one host down, RAM stress and rebuild? Which result is conditional?
7. Can E20b actually save a GPU at 70 misses/s or did the eight-GPU service remain preferable? Report the five seeds individually, additional checks, transfers and end-to-end sensitivity.
8. How much of DL22's decline comes from missing candidates, routing opportunity and ranking? What changed under the duplicate convention and length/depth checks?
9. Show the nondominated price/quality/throughput table at 50, 75 and 100 average q/s and fixed-fleet capacity. Give nominal and combined stress, both pricing views, cost per million, reliability, binding resource and the smallest unresolved uncertainty. Keep historical comparisons visible.
10. Give new prediction counts, misses, unevaluated cases, a one-command reproduction path and one recommended follow-up. Include one paragraph a hiring engineer can verify without trusting a headline.

Work autonomously until the approved paths are completed, genuinely blocked or stopped by their gates. Do not spend money, weaken a gate, change the search universe, or convert a simulation into a hardware measurement to make a result look better.
