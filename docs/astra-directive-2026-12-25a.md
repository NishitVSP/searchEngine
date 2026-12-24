# Astra 25A — Verify the live search path and run the missing 24F trial

**[the implementer], this one file contains the complete instructions.** The original ASTRA-24F-Which-128-Should-MiniLM-Read.md is included byte for byte after the marker at the end of 25A. Read through its §13. You can extract it without a second attachment. Keep this cover directive separate from that historical document.

**Review basis.** I read [DECISION-REPORT-24F](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/DECISION-REPORT-24F.md), [AUDIT-24F](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/AUDIT-24F.md), [MORNING-24F](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/docs/MORNING-24F.md) and [LEDGER](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/LEDGER.md) rows 308–310 at 4ec0bbd42be5c3903ed71479384455781db90aa0. The three audit predictions held. The ledger had 227 hits and 83 misses across 310 evaluated predictions. The selector has no result. Nothing in this packet is itself a repository preregistration or evidence that new work has run.

## 1. Decisions and precedence

1. **Run the original 24F candidate experiment as E27.** Its 23 numeric forecasts, gates A–D, 48 pinned rows, 80 discretionary slots, downside loss, controls, transfer restrictions and stop rules stand. The appendix uses older planning assumptions. Replace its pricing, queue, artifact, workflow and scheduling guidance where this directive or the completed audit supplies a newer value. Do not copy old forecasts into the ledger as measured successes. Separate prefix128 observations already known from new learned-128 measurements.
2. **Make the working system independently inspectable in this round.** In addition to 24F, ship a one-command verification path and an instrumented local end-to-end path at 160. Show a real update through the index, serving layer and evidence returned to the client. Finish this work even if the research branch fails. A stop inside E27 stops E27 only. Produce one integrated report, with a link from the historical 24F filenames.
3. **Next scientific priority is first-stage recall.** Run the bounded training-only pilot in §7 after the cheap 24F decisions are sealed. No additional v2 rebuild for that pilot. Keep its evidence and budget separate from E27.
4. **Defer further GPU optimization, adaptive depth and a public deployment.** Allow the genuine prefix128 control and its existing baseline measurements. At Q+3 the fixed 46+7 limit was 50.04 average q/s from CPU versus 52.25 from the historical robust judge limit. A faster judge alone would barely move this limit. The 100 q/s workload and smaller routes can benefit more. Keep Q+3/320 a conditional quality option pending a real two-child serving test. Do not reopen E20b or silently enable lower precision.

The owner wants the strongest credible cost, quality and throughput trade-offs. Keep $30k as a historical comparison. Report the 0.010 absolute own-ranker objective separately per cohort, dev MRR@10 included, alongside the one-sided test against exhaustive BM25. The current matched-depth gaps are still material. Use the [24E complete-cohort results](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/DECISION-REPORT-24E.md) for factual comparisons.

### Extract before any research

The original is **72,339 bytes, 684 LF-terminated lines, UTF-8, no BOM**. SHA-256 is **5d0f396a13a32cecfb082415d9f95a2a873fd4d85127c70050ca24e30a3cb2d9**. Save the combined file as UTF-8. Run this from a staging folder with the complete handoff path supplied as argv[1]. It only creates a missing file after verification. If the packet came via chat, either attach the actual Markdown or save all text through the final sentence of the appendix. Only normalize CRLF to LF and the final line break. Never reconstruct missing sections.

```python
from pathlib import Path
import hashlib, sys
packet = Path(sys.argv[1]).read_bytes().replace(b"\r\n", b"\n")
marker = b"<!-- ORIGINAL-24F-" + b"BEGIN-EXACT-UTF8-LF -->\n"
if packet.count(marker) != 1:
    raise SystemExit("incomplete or duplicated handoff")
original = packet.split(marker, 1)[1].rstrip(b"\n") + b"\n"
expected = "5d0f396a13a32cecfb082415d9f95a2a873fd4d85127c70050ca24e30a3cb2d9"
if len(original) != 72339 or hashlib.sha256(original).hexdigest() != expected:
    raise SystemExit("24F bytes differ. Use the original file directly.")
out = Path("ASTRA-24F-Which-128-Should-MiniLM-Read.md")
if out.exists():
    if out.read_bytes() != original:
        raise SystemExit("preserve existing different version")
else:
    with out.open("xb") as fp:
        fp.write(original)
print("24F verified", len(original), expected)
```

If a separate original file is available, the same digest suffices. Copy those bytes into docs/ with their exact name. Verify the committed blob as well as the working copy. In case of a genuine mismatch, do the independent work below and mark E27 blocked. No repeat of F1–F3. Use the next free identifiers if later HEAD already assigned these numbers.

### Data handling decision

**Yes, the preservation copy of e13h-results is a fresh upload of the same content.** It extended availability. The [GitHub download rules](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) allow signed-in readers with repository read access to get workflow artifacts. The [MS MARCO notice](https://microsoft.github.io/msmarco/Notice.html) describes non-commercial research use without granting broader rights. This is a project publication decision, not a legal finding.

Apply the owner's offered cleanup only to **artifact e13h-results in run 51557427656**, if it still exists. Check repository, run, artifact ID, manifest and exact name. Record metadata and hashes without copying the query text. Once verified, remove that one preservation copy under the owner's instruction. [Artifact deletion is irreversible](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/remove-workflow-artifacts). If identity or authority is ambiguous, flag that single item and continue unrelated work. No bulk deletion, no deletion of originals, indexes or other stores. This directive does not establish permissions for distributing other data.

Remove the dependency on uploaded dev.tsv in [.github/workflows/admit24f.yml](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/.github/workflows/admit24f.yml). Recreate the qid to query map on the authorized executing machine from the existing licensed source as in [e13h.yml](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/.github/workflows/e13h.yml), first 1,000 dev and next 1,000 warm queries. Validate qid order and tokenizer revision, rebuild any necessary mapping deterministically and keep raw rows temporary. Maintain the actual backend's truncation and separators. The admission workflow clips to 29 query IDs where that assembly reserves three positions. The 32-token wire ceiling alone is not a tokenization specification. No new public uploads of raw queries, recoverable token streams or corpus text. Use original synthetic fixtures, code, summaries and permitted checksums for verification.

## 2. Baselines to beat and work order

| Operating point | Keep until beaten | Audited model |
|---|---|---:|
| Nominal 50 | Q+3/160 | $26,697, 46+7 |
| Nominal 50, higher quality | Q+3/320 | $29,539, 48+14, serving conditional |
| Combined stress 50 | Q+1/160 | $28,768, 50+9 |
| Nominal 75 | Q/160 | $29,502, 52+9 |
| Nominal 100 | Q/160 | $37,012, 70+12 recommended, historical point rule $36,711 with 11 GPUs |

The first number of each pair is index hosts, the second billed judge GPUs. Reprice each incumbent and challenger on the same new rule. Preserve the full previous tables. Prefix128 at Q+3 was priced at $26,396, and genuine Q/prefix128 was $35,375 at 100. Those are **prefix-only** figures. The learned selector may gather 320. At 100, the modeled $1,637 difference versus robust Q/160 is about $734 from two index hosts and $903 from three GPUs. The index portion still depends on the K128 proxy. 128 lies **below** 160 and 320, so 9.34 ms is an extrapolation. For a promoted genuine prefix128 row, measure actual B0/128 and m4/128 in the same capped session first.

**No artificial deadline.** The verified copies are reported retained until 24 March 2027. Confirm actual availability only when needed. No recreation of the 38 GB index set or 27 GB stores just for the pilot. The audit did not retain the necessary accepted production shallow replies. The 1,000 fixed4 top-320 requests are backend calibration.

**One commit per round, no history rewrite.** Treat a registration and a results publication as separate rounds. In round 25A.0 commit the unchanged source directive, the controlling addendum, code and immutable registry before measuring. Freeze inputs, commands, splits, IDs, outputs, device backend, seeds, comparators and every numerical gate. In 25A.1 publish the pilot results and freeze any newly required implementation, model hashes and transfer settings before evaluation. Subsequent rounds each publish one coherent result and preregister the next dependent measurement before it runs. Never measure first and backdate the registry inside a single results commit. Use one writer and existing authorizations. Preserve operational failures and all misses.

Run in this sequence.

- **0.** Artifact cleanup, source verification, current HEAD and active-job check, registry, deterministic unit fixtures.
- **1.** 24F A → B → C on train2k. Build the independent one-command check while waiting. Seal the model or failure and control choice before seeing test labels. In E27, H means certified routed head. Elsewhere use Full for the exhaustive domain.
- **2.** Run an independent genuine prefix128 comparison as specified below. Implement the live 160 path and the new queue rule. If A–C passed, run D and the E27 v1 gates. Pay for an E27 v2 rebuild only if all original eligibility conditions hold. Finish the local demonstration regardless.
- **3.** Run §7 on the fixed training cohorts after locking all E27 choices. Do not use its findings to tune E27. Conclude with the report in §9.

### 24F implementation clarifications

- Use 14 disjoint v1 shards, unchanged 1,600/400 E15 split and Q+1. Preserve exact domain, m=4, C2, certified K=160, final accepted packets after retry, and the same coordinator host grouping. Where 14 independent runners are the only available layout, freeze one logical host per shard for this experiment. Clearly distinguish measured emitted packets, emulated aggregation and a physical serving path. Never manufacture reserves from exact B0 heads. If no actual accepted rows are available, run the registered v1 shallow capture. Test realistic grouped-host loss separately before promoting.
- Freeze the original 23 forecasts verbatim. S1–S7 refer to measured **learned-admission** work. The known 0.805× prefix result cannot count as S4. Where the original C* criterion includes a selector using only H, define the same feature and training pipeline on H and pin 48. The two obvious non-tail controls cannot themselves meet a tail-rescue requirement. They remain valid comparisons. Failure of the new loss or packet gate stands. No threshold or head-count sweep.
- **Independent prefix control.** Once validation choices or the E27 stop are sealed, authorize cached evaluation of the true first 128 even if Gate A failed. This is a distinct practical question. Analyze Q, Q+1 and Q+3 using the exact 24E same-route top lists, truncating the lexical list before judge sorting. Ensure that per-pair logits and original input fingerprints actually exist. The aggregate matrix alone is insufficient. Recheck direct scoring and tie order per §9 of 24F. Report all five passage cohorts, doc DL19/20 if the body inputs exist, and own-ranker Full at 128. No new expensive corpus download solely for this check. If raw inputs are missing mark that cohort unavailable. This explicit permission does not unlock the learned transfer arms after a failed gate.
- Compare learned 128 against prefix128 and H160 on Q+1 first. Compare deployable rows against the actual incumbent at each load. To replace the 50 q/s default on the 14-shard setup the rounded minimum landmarks are .3500 dev, .7079 DL19, .6610 DL20, .6268 DL21 and .4619 DL22. Use unrounded paired scores and all original document, recall, cost and serving safeguards. An arm can be a good 75/100 option and lose at 50. The stricter own-ranker goal is still reported, even when an economic option qualifies.

## 3. Queue decision from 25A onward

**Keep the old point test as a historical column. Use common random numbers and a ±1 peak-miss/s guard for prospective provisioning.** The point test remains useful for continuity. Do not use a lucky isolated pass to remove hardware. Fixing only the seed leaves the old problem intact. [e16_queue.py](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/e16_queue.py) sizes the random draws with the rate. [e26_queue.py](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/e26_queue.py) then draws parent rows. A change of load changes the sampled work as well as its speed. [Common random numbers](https://business.columbia.edu/sites/default/files-efs/pubfiles/4261/glasserman_yao_guidelines.pdf) are a standard simulation comparison technique.

**Implementation.** Add python/queue25a.py and tests. Leave the historical path reproducible. Generate one independent unit-rate H2 gap sequence and one sequence of parent uniforms per seed. For any rate r, divide the same cumulative gaps by r. The first min(N₁,N₂) parents keep identical sampled qids at both rates. An additional 1800-second window at a higher rate naturally includes more parents. Never resample an arrival because its service time is inconvenient. This self-contained reference uses Python's standard library.

```python
from math import sqrt, log1p
from random import Random

def common_parents(seed, max_rate=160.0, seconds=1800):
    # Three independent streams by purpose. Never use the rate as a seed.
    mix = Random(4*seed)
    exp = Random(4*seed+1)
    req = Random(4*seed+2)
    p = (1 + sqrt(3/5))/2
    elapsed = 0.0
    rows = []
    while True:
        z = p if mix.random() < p else 1-p
        elapsed += -log1p(-exp.random())/(2*z)
        if elapsed >= seconds*max_rate:
            return rows
        rows.append((elapsed, req.random()))

def at_rate(master, rate, cohort_size, seconds=1800):
    # Use a fixed sorted, common qid universe and a whole-request tuple per qid.
    if rate <= 0 or cohort_size <= 0:
        raise ValueError("invalid replay")
    for time1,u in master:
        if time1 >= rate*seconds:
            break
        yield time1/rate, int(u*cohort_size)

def check_common():
    x = common_parents(25001, 130, 60)
    y = common_parents(25001, 121, 60)
    assert x[:len(y)] == y
    lo = list(at_rate(x,119,1000,60))
    hi = list(at_rate(x,121,1000,60))
    assert len(hi) >= len(lo) > 0
    assert all(i == j and abs(t*119-s*121) < 1e-8
               for (t,i),(s,j) in zip(lo,hi))
    print("coupling OK", len(lo), len(hi))

if __name__ == "__main__":
    check_common()
```

- Precompute streams once for rates covering the entire proposed search, at least 160 peak misses/s. Assert requested rate ≤ generated maximum. Regenerating a longer prefix using these same independent streams must preserve all previous arrivals. Fix sorted qid order and pair an entire request's capture and device costs. If the cohorts differ, report missingness before attempting a paired claim. Keep ordinary request order, short pools, sibling dependence and all timing components. Test the comparator with the same traffic, not the same service duration.
- Keep the audited 1,800 s, H2 squared coefficient of variation 4, first 10% latency warm-up exclusion, actual paid coordinator workers, two-times peak, one GPU down, FIFO and the complete stability, utilization, no-drop and p99 <250 ms rule. Preserve clock units and backlog semantics. Host capacity, disk, placement and wire checks remain separate. A 250 ms judge contract does not establish a 250 ms user response.
- For each finalist and incumbent, evaluate target r = 2q(1−cache) and adjacent billed counts. Nominal targets are 60, 90 and 120. Combined stress targets are 70, 105 and 140. Reproduce legacy exact decisions on 7–11. On the new paired path screen the center and both endpoints with seeds 7–11, then require all 41 points r+i/20, i=−20…20 on those seeds for the recommended count. Use fresh seeds 25001–25005 at the center and both endpoints as a locked check. A failure invalidates the proposed saving. Increase by one device, check it, and publish both counts. Stop the count search at three additional GPUs beyond the starting audited count, labeling any remaining case unresolved. Do not infer failure on untested smaller fleets or assert a mathematical minimum unless all cheaper feasible counts were checked.
- Apply the same rule to 128/160/224/320 comparisons. Do the full band only for consequential finalists, not every exploratory point. Early stop a failed count on its first failing cell if publishing a bound rather than pass frequency. Never call 41 correlated rates independent replications. For fixed-fleet capacity, report highest tested center whose whole guard passes with no lower tested hole, with grid resolution. A bisected crossing is a diagnostic. Separate the judge guard from the index's ordinary design load. Do not claim extra fleet-wide headroom from that guard. Preserve the exact old 11-GPU pass at 120 and its 12-GPU recommendation until this prospective rule is tested.

## 4. What the Firecrawl reviewer should see

The [Search Engineer role](https://jobs.ashbyhq.com/firecrawl/762b4426-b4aa-4377-96d3-51f40c59cbf7) emphasizes operating the entire path, including ranking, cost, latency and freshness. [Firecrawl Search](https://docs.firecrawl.dev/features/search) returns ranked web results, query-relevant highlights and optional content. Use this as product context. Do not imply endorsement or equivalence.

Replace the chronology at the top of README with an evidence-first opening. Keep the old chronology linked under history. Starting copy, with values updated only by verified new results:

> **A Rust web search engine, measured on 104.9 million pages.**
>
> I built the index, query processor and retrieval experiments. I measured one 104.9M-page web shard and evaluated relevance separately on up to 138.4M judged-benchmark passages. At 100 billion pages, my model projects $26,697/month at 50 average queries/s, about $206 per million requests. It assumes two replicas, 40% cache hits and projected production hardware. The 100B fleet has not been deployed.
>
> Run the local check below to search a small corpus, trace the source of a result, apply an update and reproduce the cost calculation from saved measurements.

```bash
python3 scripts/verify.py
```

Show this command only after it works. Under it place one **real generated example**, one small table of observed vs projected numbers, and links to the cost inputs, failure cases and ledger. Include the price under 30% cache and the combined stress choice with its changed routing policy. Explain that the index and judge fleet counts exclude ancillary roles counted in the bill. Show one miss that materially changed the architecture, such as the rejected exchange, and the cost of closing the remaining quality gap. Separate navigation, relevance, serving latency and fresh indexing. Do not describe all 138M passages as individually judged.

### Build the one-command proof

[server.rs](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/crates/se/src/server.rs) already serves a UI, GET /api/search, titles and escaped HTML snippets. Its current took_ms is recorded before the store and snippet loop. [scripts/demo.sh](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/scripts/demo.sh) is the heavy demo. Keep both. Close the gap between that API and the research stack.

1. Add scripts/verify.py, stdlib Python, with --claims-only and --keep-serving. Default should work from a clean Linux/WSL clone with documented Python, Rust, native build dependencies and access to Cargo dependencies on first build. No account, MS MARCO corpus, GPU, sudo at run time or production artifacts. Use Cargo.lock and the pinned toolchain. Discover target_directory via cargo metadata. Work only in a temporary test tree. Use subprocess argument lists, check exit codes and clean up only children and temp files this command created.
2. **Claims.** Generate a small permitted JSON evidence manifest containing source commit, relative file, SHA-256, exact JSON path, units, configuration ID and expected tolerance. Validate benchmark scores and the 104,938,071-page count against the actual source. Independently reconstruct the selected row's monthly line sum, fleet constraints and $/million from the audited fixed-profile inputs. Verify 50/75/100 and stress against [frontier_24f.py](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/python/frontier_24f.py). Test altered values and hash mismatches in isolated fixtures. Distinguish replaying cost arithmetic from re-running a benchmark. Missing data is an error. Do not hardcode a passing message. Include a deeper command for the full reproduction and actual download/time costs.
3. **Local retrieval.** Generate at least 256 original small pages across 8 logical shards from deterministic templates. Use unique factual phrases, distractors, duplicates, tied scores, empty queries, Unicode and a changed answer. Use real Rust index and store builds, plain zstd for this tiny store. Run se verify, actual se search and se serve on loopback. Keep the browser UI compatible. Expose an additive plain-text evidence field, source URL, generation ID, original source offsets and units, fetched/indexed timestamps and stage timings. Use UTF-8 byte offsets into the exact stored plain text. The raw evidence must round-trip, including multi-byte characters. HTML highlights are a separate rendering. Optional Markdown is generated from the source fields with attribution and a length cap. Never present generated prose as retrieved evidence.
4. **Trace a freshness event.** Feed a controlled local HTML fixture through the actual parser from [crates/crawl](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/crates/crawl/src/main.rs), exposing a pure parse function or replaying a local WARC if necessary. Preserve the old generation while building a changed tiny immutable index and store. Validate document IDs, mapping and generation, then swap an Arc snapshot as one unit. Pin it for the duration of a request. Key the result cache by generation if present. Replace one fact, add a URL, remove another, then test an interrupted build and rollback. Assert no mixed generation, stale deleted result or old snippet after acknowledgment, including concurrent requests. Measure from accepted fixture fetch through the first successful changed search, with timestamps for parse, build, swap and visibility. Label this small full-snapshot replacement. It cannot validate a continuous 100B incremental updater.
5. Print a structured result with per-check status, dependency inventory, durations and URLs, exit nonzero on failures and run in CI. Keep --claims-only usable without Rust. No public hosted server, external crawl or paid deployment. A short checked-in sample trace, with exact commit, is more useful than an unverifiable screenshot.

## 5. Tier B live loop and the next engineering milestone

Implement one 160-row end-to-end measured path before investing in the two-child path. The demo may run a clearly marked lexical or deterministic test backend for CI. A replay of cached logits must identify itself. Require a separate real MiniLM run for any claim about measured neural serving. No static table of qid→results may stand in for retrieval.

- Add an opt-in live subcommand under crates/se/src/ using the existing E17 search, E23 repair logic, prefix, evidence, frame and [E20 coordinator](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/crates/se/src/e20.rs). Extract the actual one-parent handler into a reusable function. Record request ID, generation, routing features, budget, shallow traversal, replay, merge, owner gather, decode, selection, encoding, network, queue, judge, response reconstruction and snippet generation. A stage omitted from the clock must be marked missing. Log client-observed latency independently. Keep CPU time separate from elapsed time.
- First test the local fixture and the existing 14-shard v1 layout on the frozen 400 validation qids. Compare certified Q+1/160 to B0 over the identical domain and compare the same real backend's final rankings with the offline reference. If 14 stores do not fit, use the authorized runner setup or a small materialized candidate subset, clearly labeling that limitation. A candidate-only replay cannot pass as a live retrieval test. For the real live benchmark use the largest safe layout with all stages, record its size and include a full-store rerun as outstanding if necessary.
- For serving, precommit 200 disjoint warm-up IDs, then the 400 requests in a seeded arrival schedule three times at 2 and 5 misses/s. Use matched CPU and GPU settings across comparisons. Run the local GPU only if available. Include timeout, worker failure, tied result, wrong generation, invalid CRC and partial-reply tests. No silent fallback. Record throughput, p50/p95/p99, worst observed and resampled intervals clustered by qid. These are load points for a laptop experiment. Do not infer production latencies from them.
- Reuse the 105M shard only for capped first-stage, K128 and input-path evidence actually needed by a finalist. Use a disjoint warm-up, fresh cgroups, no swap, same-session paired runs. A 953-way fan-out remains an assumption. A loopback measurement remains loopback.
- **Two-child path is next in engineering priority after this loop.** If the 160 path is complete, test an isolated Rust E20 parent implementation for 224 and 320. Preserve the 160-row frame maximum. Use parent ID, two unique child IDs, sequence offsets, full generation and deadlines. Reject duplicate or missing slots, mismatched counts, expired replies and cross-parent corruption. Reassemble by original ordinal. Return an explicit error if a child fails after the bounded retry, never a partial ranking. Compare 100 parents per depth to unsplit same-backend scores, and 1,000 fault fixtures. Require exact input IDs and final order, zero incomplete successes and original backend tolerances. Keep the 320 bill conditional until the live path and queue pass. Defer spam, near-duplicate policy and an Internet-facing API until the evidence path has a reliable baseline.

## 6. New forecasts, comparisons and stop rules

Commit these separately from the original A1–S7. Intervals are planning forecasts, not prior measurements or confidence intervals. If HEAD reveals an observed cell first, log a replication instead of counting a forecast. For every primary delta, use the same qids and unrounded scores, include zero-result queries, and report paired 20,000-resample 95% intervals. Use the 24F statistical protocol for its own arm.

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

**Execution details.** For J1–3 use the audited 160 and 224 whole-request captures, original backend projection method and registered worker counts. Record the new results alongside the old simulation. J3 uses the same load-specific worker policy and complete guard, so its test range extends to 67/s. For efficiency, reuse exact rate/seed results across overlapping windows with identical fleet and worker keys. Do not look up a neighboring rate. At D3 exercise at least ten real matching results per test query and validate the snippet workload. Missing stages make the corresponding performance forecast unevaluated. All gates measure the real work that they name.

**Pass criteria.** The control prefix can replace a same-route 160 arm only if the §9 operating-quality checks from 24F pass on the original and transfer cohorts, price or capacity qualifies under the audited prospective rule, the matched implementation passes and there is no unresolved document-layout gap. Otherwise keep the relevant 160 baseline. Do not suppress a useful but conditional result when a cohort is absent. A failed control does not kill Credit and a failed Credit does not retroactively kill this independent comparison.

For the reviewer path require a clean-clone CI pass, checksum failure when tampered, deterministic result identity, valid evidence offsets for every fixture, zero mixed/stale generations over ≥1,000 controlled reads across 30 updates and correct rollback. For live equivalence require zero unexplained head or final-order differences on the 400, zero silent partial responses and no missing scheduled requests in logs. Any mismatch stops performance promotion. Repair ordinary implementation bugs, record the first failure and repeat the unchanged specification. A latency forecast miss stays a miss. Do not turn a successful synthetic correctness run into a relevance claim.

## 7. One new first-stage experiment — E28

**Can a near-miss overtake a document at the cutoff in two different ways?** The 24F selector only sees what retrieval exposes. E28 searches for useful near-misses outside that pool, with an analytic bound on how far to look. At 138M, [E25-DIAG](https://github.com/NishitVSP/searchEngine/blob/4ec0bbd/E25-DIAG.md) reports Full/160 grade ≥2 recall .163 on DL22. Candidate shortfall was .2871, ordering loss .1917 and the routing component .0566 in that decomposition. Candidate shortfall rose .107 per decade on its enriched ladder. These describe those judged pools. They do not give the rate of decay on the open web.

**Hypothesis.** An answer using a different mix of query terms can sit behind many near-identical high lexical scores. A candidate that could beat several boundary hits if either of two distinct term contributions were softened is worth testing. The obvious failure mode is an even worse document dominated by a different single term. Pinning most slots limits damage, it does not guarantee gains.

### Algorithm

Use the existing Q+3 routed domain on the 14 disjoint v1 shards. Exact B0 retrieval to 1,000 on that domain is the offline reference. Keep the same analyzer, duplicate query-term grouping, integer impacts, field weights and score units. For each hit get the nonnegative contribution c_t(d) of each distinct analyzed query term, aggregating repeated tokens and fields back to that term. Align dimensions across shards, with zero for missing terms. Use native integer totals and the same shard scale as the comparator. Verify B(d)=sum_t c_t(d) reproduces the original scaled score and exact ID order. If there are unrelated additive priors, hold them fixed in B and exclude them from term perturbation; the reference code assumes the pure sum, so use the text-only passage baseline or adapt and recheck. Never regenerate impacts from a truncated prefix or approximate string matches.

Pin BM25 ranks 1–144. Use the 16 rows at ranks 129–144 as boundary examples h. Select the remaining 16 from ranks 145 onward. If fewer than 161 hits exist, return the original order. For each pair (h,d) and query term t let

```text
gap = B(h) − B(d) ≥ 0
g_t = c_t(h) − c_t(d)
g₂ = second largest positive g_t, or zero if fewer than two
u(h,d) = max(0, 1 − 2 × gap / g₂) if g₂ > 0, otherwise 0
R(d) = average u(h,d) across the 16 boundary examples
```

Choose the 16 largest R, tie by the original lexical order. Return those plus the pinned rows in original lexical order to the unchanged judge. No new model or pageside index. This is an admission score, never a replacement for the final ranking.

**Derivation.** For attenuation a uniform on [0, 1/2], reducing one term's weight by fraction a causes d to beat h exactly when a g_t > gap. At least two distinct individual terms have this property at the same a precisely when a g₂ > gap. Integrating over a gives u. It does not reduce two weights together. With h=(6,6,0) and d=(2,2,7), gap is 1 and g₂ is 4. The resulting score is 1/2. With d=(0,6,5) the same total score produces zero because only one change would help.

**Safe upper bound.** Suppose every unexamined document has BM25 ≤T and let h₂ be the second largest c_t(h). Nonnegative contributions give g₂≤h₂. Replace B(d) by T and g₂ by h₂ in u to get a bound for that h. Average the 16 bounds. Once the best possible remaining R is no greater than the current 16th reserve score, stop if all unseen ties follow the examined prefix under the original key. Otherwise require strict inequality or a certified tie key. The unseen score bound can come from a certified global prefix, never merely the lowest retained shallow hit. For a fully certified top 320 the 320th score is a valid T. For a finite replay, exhaustion at 1,000 with a still-open bound is **uncertified beyond 1,000**. Do not report it as exact over the route. In real serving, a safe implementation can decline to extend beyond the certified prefix and label itself capped.

**Executable reference for python/e28_overtake.py.** Use rational arithmetic for fixtures. For multi-shard scores, construct reference coordinates from each stored score unit's exact representation, check the serving comparator at every tie and use conservative outward rounding for a fast serving bound. Disable early stopping on uncertain comparisons.

```python
from fractions import Fraction as Fr

def overtake(h, d=None, upper_score=None, order=2):
    """Raw relative gains, all coordinates already scaled into common score units.
    Reference uses exact integers or Fraction inputs. Returns exact rational mass.
    h is one protected boundary hit. d is a candidate. With no d return a bound.
    """
    if order not in (1, 2) or min(h, default=0) < 0:
        raise ValueError("bad reference")
    if d is not None:
        if len(d) != len(h) or min(d, default=0) < 0:
            raise ValueError("bad row")
        v = [a-b for a,b in zip(h,d)]
        s = sum(d)
    else:
        v = list(h)
        s = upper_score
    if s is None or s < 0 or s > sum(h):
        raise ValueError("expected a tail score or upper bound below the head")
    # (x)_+ = max(0,x). Padding handles one-term queries.
    g = sorted(v + [0,0], reverse=True)[order-1]
    gap = sum(h)-s
    return max(Fr(0), Fr(1)-Fr(2*gap)/g) if g > 0 else Fr(0)

def reserve(rows, use_bound=True, order=2):
    """rows in canonical descending B order. Return zero-based IDs and examined depth.
    For a finite input this proves equality only against that input.
    """
    if len(rows) <= 160:
        return list(range(len(rows))), len(rows)
    anchor = rows[128:144]
    best = []
    for i in range(144, len(rows)):
        if use_bound and len(best) == 16:
            ub = sum(overtake(h, upper_score=sum(rows[i]), order=order)
                     for h in anchor)
            if ub <= best[-1][0]:  # even equality loses on original rank
                return list(range(144)) + sorted(j for _,j in best), i
        value = sum(overtake(h, rows[i], order=order) for h in anchor)
        best.append((value, i))
        best.sort(key=lambda x: (-x[0], x[1]))
        best = best[:16]
    return list(range(144)) + sorted(j for _,j in best), len(rows)

def verify_reserve():
    from random import Random
    rng = Random(250401)
    for i in range(10000):
        size = 1 + rng.randrange(10)
        h,d = sorted(([rng.randrange(25) for _ in range(size)] for _ in range(2)),
                     key=sum, reverse=True)
        p = overtake(h,d)
        assert 0 <= p <= overtake(h,upper_score=sum(d)) <= 1
        # Separately compute each coordinate's winning interval.
        vals = [max(Fr(0), 1-Fr(2*(sum(h)-sum(d)), x-y)) if x>y else Fr(0)
                for x,y in zip(h,d)]
        assert p == sorted(vals+[0,0], reverse=True)[1]
    for _ in range(100):
        size = rng.randrange(1,9)
        rows = sorted([[rng.randrange(11) for _ in range(size)]
                       for i in range(rng.randrange(145,286))],key=sum,reverse=True)
        assert reserve(rows,True)[0] == reserve(rows,False)[0]
    assert overtake([6,6,0],[2,2,7]) == Fr(1,2)
    assert overtake([6,6,0],[0,6,5]) == 0
    assert reserve([[1]]*500)[0] == list(range(160))
    print("10000 pair checks and 100 pool checks passed")

if __name__ == "__main__":
    verify_reserve()
```

The reference uses the sum over h for both sides of the comparison, equivalent to the mean. The first extra candidate has zero-based index 144. I ran these synthetic tests outside the repository. The 10,000 pair checks and 100 bounded-versus-full pool checks passed. No relevance or speed outcome is known.

### Cheapest test that should kill it

1. Register the 1,600 training and 400 validation qids from the exact E15 split, no dev or DL labels. On the first 400 **training** IDs in the frozen permutation only, request Q+3 exact 320, giving the candidate ranks 145–320. Add an opt-in Rust impact trace for selected hits, starting from the exact hit accumulator or a verified batched posting lookup. Return a flat query-local matrix aligned to term IDs and document ordinals. With 12 terms at u32 the raw 400 × 320 × 12 × 4 matrix is 6.14 MB. Count actual overhead. No GPU.
2. Among the 400, count previously unsolved queries whose first labeled hit is at 161–320 and can enter the last 16 slots. Compute a lower-risk preliminary screen using candidate availability alone. Stop if fewer than 4 such queries exist **and** fewer than 10 queries have a new labeled hit anywhere at 161–320. Label this an opportunity stop for the bounded experiment. It says nothing about all deeper hits. Otherwise compute the actual ranking. Stop if it changes fewer than 20/400 pools or loses ≥5 net solved queries versus H160. Report all losses and entries.
3. If it survives, extend once to the complete 1,600 training queries and exact 1,000. Compare against ordinary BM25/160, first 144 plus 16 by distinct-term coverage then BM25, the identical formula with the single largest gap contribution instead of the second, and reciprocal rank fusion of each individual half-weight ordering within that same 1,000 (constant 60, same pinned 144). All get 160 output slots. Report the separate cost of generating the deeper pool. Select the best simple control by training macro positive recall@160 with ties favoring plain BM25 then the listed order.
4. Require ≥4 net new solved queries vs plain 160 on 1,600, positive macro recall improvement vs the selected control and unchanged reserve identity with safe screening. If the bound fails to certify ≥40% by 320, stop the cheap-serving claim. Otherwise on the locked 400 require ≥2 net new solved queries vs **each** of plain 160 and the selected control, and positive recall delta vs both. Publish paired intervals. This only warrants a future experiment. No broadening to test labels or new v2 workflow in 25A.
5. Measure IDs from ranks 161–320 and >320 separately. Report the number of passes, candidate depth actually needed, extra packet bytes, CPU of recovery and how many queries need exact replays beyond 320. A naive scan of 856 tail rows ×16 anchors ×12 terms is 164,352 coordinate comparisons per query, excluding retrieval and impact extraction. Pilot charge is exact top 1,000 plus matrix extraction. Zero additional judge pairs at a fixed 160 and zero new persistent bytes per page do **not** imply free CPU or network. The next study would have to beat the cheapest matched 160/224 and prefix controls on actual costs and the v2 ladder.

**Prior art and claim.** [Query reduction for long web queries](https://maroo.cs.umass.edu/getpdf.php?id=916), [query term weighting via effectiveness prediction](https://arxiv.org/abs/1902.10371), [fusion of query variations](https://jmmackenzie.io/pdf/bmmc19-tois.pdf), [uncertain top-k queries](https://www.vldb.org/pvldb/vol11/p866-mouratidis.pdf) and [live block filtering](https://www.antoniomallia.it/uploads/WSDM21.pdf) are relevant precedents. I did not find this particular second-largest pairwise attenuation score combined with a prefix certificate for a reserved admission budget. That is the narrow candidate contribution. It differs from E11 feedback and E23 range choice. Neither originality nor superiority over published systems is established. Do not describe a local ablation as a reproduction of a paper's full method.

## 8. Resource envelope and stop discipline

These are planning ranges. Log actual wall time, summed runner time, CPU, peak memory, bytes written, artifact transfers and GPU time. Do not count estimates as new ledger hits.

| Phase | Engineering estimate | Free runner-hours | RTX 3050 hours |
|---|---:|---:|---:|
| Registration, artifact audit, small verifier | 2–4 h | 0.5–2 | 0 |
| 24F training A–C and cached prefix control | 3–6 h | 2–8 | 0–1 |
| Queue confirmation and pricing | 2–4 h | 2–8 | 0 with valid captures |
| Live 160 path, fixture updates, CI and documentation | 6–12 h | 2–8 | 0.5–2 |
| 24F learned serving and v1, only after gates | 4–8 h | 3–12 | 1–4 |
| 24F 138M, documents and ladder, only if authorized by original gates | 3–6 h | 18–60 expected with existing pipelines | 0–1 |
| E28 pilot only | 2–5 h | 0.5–4 | 0 |
| Optional two-child path if 160 passed | 3–6 h | 1–4 | 0–1 |

Budget this as a sequence of rounds. Do not promise all stages in one evening. At 320 candidates the full 2,000-query training pass is ≤640,000 pairs. At a planning rate of 1,000 pairs/s this is about 11 minutes of raw GPU work before I/O and repeated checks. A 14-worker matrix running 90 minutes costs 21 runner-hours, while 14 workers at the six-hour timeout would cost 84. Set an explicit watchdog and check expected completion before dispatch. If a real disk or runtime limit blocks one stage, publish the blocker and finish independent work.

$0. No paid infrastructure, external API, Azure or required Colab. Use only existing authorized free CI capacity, self-hosted local compute and existing public benchmark access for research. Keep one heavy WSL job at a time with ≤5 GB memory. Keep VRAM ≤3.5 GB. Target ≤8 GB new laptop data, hard stop at 10 GB including intermediate files. Check Windows free space as well as the WSL filesystem. No download of v2 or either production artifact collection onto the laptop. On runners stage index and prefix work separately and stream bounded summaries. Preserve other jobs and all shared user data. Do not publish restricted input datasets. If an input cannot be handled within those constraints, skip its dependent work and state why.

## 9. What to return

Write DECISION-REPORT-25A.md, docs/MORNING-25A.md, a ledger update, a machine-readable registry, a small dated evidence manifest and the reproducible command. Cross-link a distinct E27 result from the earlier audit without rewriting the historical verdict. Include these sections in this order.

1. **What a reviewer can verify now.** Clean-clone command, run links, exact sample response and measured update latency. Which stages really executed in each mode?
2. **What became of 24F.** Verified original hash, registration commit and all 23 forecast states. Which gate first failed, how many known positives entered or left, and did Credit beat C*? Separate the genuine prefix control.
3. **How much relevance is still missing.** Full versus routed at the same ranker and depth, exhaustive BM25 comparison, grade-2+ recall, judged share and slopes. Include both 14-shard and original-layout results without conflating them.
4. **How fast the system actually ran.** Client percentiles, resource breakdown, trace coverage, controls, stale generation tests, live versus replay, and failure cases.
5. **What changed at the queue boundary.** Historical point, new guarded count, held-out seeds, hardware transfer assumptions and both cost views. Distinguish cheaper nominal offerings from robust ones.
6. **Which operating points win.** Nominal and stress at 50, 75 and 100, fixed 46+7 versus resized, cost per million and binding resource. A given row must use a single route, depth, admission policy, queue and physical fleet for both quality and price.
7. **E28.** Earliest kill point, exact algorithm, controls, solved-query delta, candidate depth, upper-bound proof coverage and whether it deserves a future run.
8. **What remains modelled or missing.** Include 953-way network fan-out, hardware, cache, production refresh, full judge reliability, public serving and web-quality limitations. Mention the artifact decision and actual action taken. Include failed predictions, stopped work, pending jobs, current commits and a single recommended next decision.

Then stop. The next text is the historical original. Its own research rules remain in force subject to the explicit 25A clarifications above.

---

<!-- ORIGINAL-24F-BEGIN-EXACT-UTF8-LF -->
# Astra 24F — Which 128 documents should MiniLM read?

**Research handoff for [the implementer] · 24 December 2026 · Proposed experiment E27**

Use this after 24E completes. Keep 24E running unchanged. No parallel writer, changes to its preregistration, opportunistic test-set tuning or job cancellation. This is a prospective design based on the [24D snapshot](https://github.com/NishitVSP/searchEngine/tree/d4429b3fcb82df2c3e1a954b7d67587daa9173ad) and the supplied 24E plan. I have not used any 24E results. If E27 is taken, assign the next unused number and record the mapping.

## 1. Decision in one page

**Build one experiment. Recover candidates the distributed search already scored, then learn which ones deserve a fixed number of MiniLM calls.** The main point is Q+1 routing, m=4, C2, a certified BM25 top 160, at most 160 more fully scored candidates from the same replies, and **128 judgments in one E20 request**. Keep the lexical first 48. Learn how to spend the remaining 80 slots. No new postings, per-page embedding, neural page pass, or GPU model.

Consider a query whose real answer is already in the protected 48. MiniLM would put a particular wrong answer above it. Choosing that wrong answer instead of a harmless document can halve reciprocal rank, although both choices give identical candidate recall. Conversely a result ranked 217th by BM25 might become MiniLM's first correct answer. **Teach the cheap selector the value of that exchange at equal cost.** The supervision sees the actual judge's mistakes. The serving model never sees its logits.

I derived a counting algorithm for this. On one training query, score the pool once and freeze the pointwise judge's order. Compute the average value of replacing any document with any other across all possible ways of filling the other slots. All pair differences can be represented by one number per document. At width 320 this covers **C(272,80) ≈ 1.93 × 10⁷⁰** possible shortlists in a scan with at most ten first-hit cases per row. Section 5 gives the proof and runnable reference. The selector only learns to predict these numbers. No claim of exact predictions or an optimal final shortlist follows.

**Why this is worth a test.** [24D §§3–9](https://github.com/NishitVSP/searchEngine/blob/d4429b3/DECISION-REPORT-24D.md) found a +.025 DL22 improvement for Q/320 over Q/160 and a +.014 DL21 gain. Extra routing alone gave little on DL22. [E18](https://github.com/NishitVSP/searchEngine/blob/d4429b3/E18.md) found that truncating to 128 lost .0078 on passage DL20 and .0052 on document DL19 in its setting. A plausible opportunity lies in changing *which* 128. The 24D gain from genuine top 320 does not transfer automatically to these approximate extras.

**The economic bet.** There are 20% fewer pairs than at 160, 60% fewer than at 320. In exchange we may have to gather twice as much evidence. At 50 average q/s and 40% cache the old 46-host floor makes the direct saving approximately $0–301/month if the other roles stay fixed. Higher throughput and lower routing CPU at 75–100 q/s are the bigger opportunity. Under an explicitly optimistic service scenario the same 46+7 fleet's average limit for Q+1 moves from about 53.4 to 60.5 q/s before additional bottlenecks. At Q it could approach 66.7. These are screening calculations, not results. See §10.

**The fastest reason to stop.** On train2k, find how often the actual existing shallow replies contain useful extra documents. If the replies discard them, or a cheap equal-budget control achieves the same gains, publish that result and stop the corresponding claim. Do not silently pay for exact K=320 retrieval and keep K=160's price.

**What is original here?** My candidate contribution is a closed-form, all-document calculation of fixed-budget exchange credit under the order of an imperfect pointwise judge, trained on a mixed pool whose head is certified and whose tail is recovered from the shallow replies. I found precedents for each surrounding idea. I did not find the exact construction in the sources reviewed in §12. This is a research hypothesis with a reproducible derivation, not a priority certificate.

**Authority and output.** Work autonomously through the gates below only after the owner hands you this document. First read DECISION-REPORT-24E.md, its ledger and the code it actually shipped. Commit E27.md and a machine-readable prediction registry before any new empirical capture, even the pilot. Preserve all misses. Use the established single-writer process, $0 resources, the owner's existing publication permissions and no additional services. Use one new result directory, runs/phase27/. No production default changes during the trial.

---

## 2. The system change

### 2.1 Recover candidates from actual messages

The [shallow search in query.rs](https://github.com/NishitVSP/searchEngine/blob/d4429b3/crates/se/src/query.rs) has a heap of depth m for pruning and a separate bounded heap for fully scored hits. The [E17 CLI](https://github.com/NishitVSP/searchEngine/blob/d4429b3/crates/se/src/main.rs) emits retained rows. The [E23 repair planner](https://github.com/NishitVSP/searchEngine/blob/d4429b3/python/e23_repair.py) chooses replays. These facts establish an opportunity at the shard. They do **not** establish that production host aggregation transmits every retained row.

1. Run the unchanged 24E K=160 serving control on the frozen domain. Use E21-Q + one eligible range in ordinary route order per shard, m=4, C2, existing tie handling, retries and exact repairs. Freeze the query, index epoch, route list and assignment to logical hosts before retrieval.
2. Before the coordinator discards losers, expose an immutable view of the **actual accepted round-one host payloads** from this control. If a floor-run was replaced, use only its accepted replacement. The host may have reduced to its own best 160. Preserve that limit, deduplication and byte format. Ignore stale packets and partial scores. In the offline replay, implement this same grouping. Never assume one network message per shard when 24E sends one per host.
3. Finish ordinary E17 certification and obtain the exact ordered head H of up to 160 over the routed domain. Keep all of H, even hits from replay. Take the distinct union of H with fully scored accepted round-one packet rows. Sort by the exact 24E key, truncate to 320 and call it P. Use no extra rows from repair packets except the members of H. This makes the reserve independent of replay implementation details.
4. Validate that P[:160] equals H byte-for-byte in canonical IDs and scores. The rest of P is approximate. For an exhausted domain with fewer than 160, P must be exactly H. Inconsistent hits invalidate the trial. Missing packets are failures, never implicit empty lists. Resolve aliases with existing ID maps, require disjoint shard identities and keep provenance (head, packet, both).
5. Fetch E13g evidence for P from the existing replicated store, group by owner and offset, decode once, and run its exact 240-stored → up-to-192-selected token path. Fetch all P rows for both the learned arm and its equal-pool learned controls. Account for every fetch, including rows subsequently discarded. Pass the original query of up to 32 WordPieces, unchanged. Tag the selected input by the same generation and assembly hash as 24E.
6. Compute §6 features on those sequences and the canonical scaled BM25 scores. Keep the first min(48, |P|) rows and the highest predicted credits among the rest to reach min(128, |P|). Break equal predictions by position in P. Send the selected rows in P order, using **one** existing [E20 frame](https://github.com/NishitVSP/searchEngine/blob/d4429b3/crates/se/src/frame.rs). Apply unchanged MiniLM-L6 fbf9045, final comparator and ranking. Nothing else influences final scores. Pinning a document guarantees judgment, never a final rank.

**Key invariant.** The same control and method must have identical domains, m, K, posting traversals, retries, repair requests, retained rows and first-stage packets. Proven-shard bound remains 40 at 160/4. Count unproven retries separately. A full 320 exact request would have a bound of 80 under the same assumptions. Neither count is a latency guarantee. Deeper controls must pay for their own work.

**If the host sends only a global 160 or the implementation discards the rest**, record the missed reuse hypothesis. An optional offline upper comparison may use pre-discard rows. A separately priced change can export up to 160 fully scored rows per logical host, with a wire budget of 160 × hosts × actual serialized row size plus envelope overhead. For illustration 46 × 160 × 16 = 117,760 bytes per miss at 16 bytes per row. Charge actual fan-in, queueing, host CPU, retries and bandwidth separately. No designation as unchanged-wire E27. Do not build this extension before the opportunity test.

**A trap at small fan-out.** The 14-shard setup has 14 × 4 = 56 shallow witnesses, fewer than 160. A 20-partition run has 80. Both can require many repairs even when hundreds of candidates happened to be fully scored. [24D §3](https://github.com/NishitVSP/searchEngine/blob/d4429b3/DECISION-REPORT-24D.md) measured 95.6% repairs at m=4 on 20 partitions. This experiment uses actual retained replies and measures what survives. Never project that repair fraction to 953 shards, or use 953-fold simulated fan-out to certify relevance.

### 2.2 Candidate recovery reference

Use logical shard ordinal and numeric internal ID, with the same descending integer-impact × score-unit convention as 24E. In Rust use the production comparator, including exact tie handling. Reject nonfinite units and mismatched external ↔ internal maps before calling this helper. The helper assumes strictly positive match scores, as in the frozen engine. Preserve 24E's comparator if its valid-hit contract changed.

```python
def make_pool(head_keys, packets):
    """Key = (-canonical_scaled_score, logical_shard, internal_doc).
    The caller verifies the manifest, generation, domains, completion and
    per-host packet limits. head_keys must be the already certified result.
    """
    from math import isfinite
    head = list(head_keys)
    if len(head) > 160 or sorted(head) != head:
        raise ValueError("bad head")
    seen = {}
    def put(x):
        neg, shard, doc = x
        if not isfinite(neg) or neg >= 0 or min(shard, doc) < 0:
            raise ValueError("bad hit")
        ident = (shard, doc)
        if seen.setdefault(ident, x) != x:
            raise ValueError("inconsistent duplicate")
    for x in head:
        put(x)
    if len(seen) != len(head):
        raise ValueError("duplicate in head")
    for packet in packets:
        for x in packet:
            put(x)
    out = sorted(seen.values())[:320]
    if out[:160] != head:
        raise ValueError("extra rows contradict the certificate")
    return out

def choose(pool, scores):
    """Scores for optional rows in pool order. Stable BM25 key breaks ties."""
    from math import isfinite
    h = min(48, len(pool))
    if len(scores) != len(pool)-h or not all(isfinite(x) for x in scores):
        raise ValueError("invalid predictions")
    ix = sorted(range(h, len(pool)), key=lambda i: (-scores[i-h], i))
    return pool[:h] + [pool[i] for i in sorted(ix[:128-h])]
```

This is a semantic reference. The Rust hot path can reuse the existing merge buffers, keep the best 320 distinct keys and avoid a second full sort. An extra 160 entries of 16 bytes would use 2,560 bytes per in-flight heap before container overhead. Use the actual struct size. The query engine's index layout and persistent bytes per page are unchanged.

## 3. Cheap screens, run before the large benchmark

Freeze these gates, including fallback outcomes. All pilot checks use the established train2k split. If the 24E model was fitted on some or all of train2k, document the overlap. The 400 queries then screen a new selector conditional on that frozen router, with no claim of pipeline independence.

**A. Availability and opportunity.** On the 1,600 training queries of the 14-shard v1 layout, build H, P and a matched exact top 320 X on the same Q+1 domain. Use existing 24E outputs only when they contain the necessary packet information. Otherwise re-run v1 shallow retrieval, retaining the packet boundary. For each query log N, count of extras, and the two sums below. Relevant means a positive train qrel. Report missing positives as zero, never filter to the successful queries.

- Tail ID recovery = sum |(P minus H) ∩ (X minus H)| / sum |X minus H|.
- Relevant tail recovery = the same ratio restricted to relevant IDs. Count the number of queries entering the denominator. Also report relevant hits from outside X.
- Gate A passes if at least 75% of training queries have ≥64 extras, tail ID recovery ≥.40, at least 20 queries contain a positive in X minus H, and relevant tail recovery ≥.35. If fewer than 20, record insufficient evidence. If A fails, end the packet-reuse project. A summary comparing exact K=320 economic feasibility to 24E is allowed. Do not substitute X in place of P.

**B. Does the judge turn the opportunity into a useful label?** Score P once per train2k query with the frozen judge and generate the reference 160 result from H. Order frozen rows by the exact judge comparator, using the same deterministic tie key after subsetting. Validate subset invariance with direct 128 and 160 replays before relying on cached orders. Compute RR@10 for H, P and the first 128. For each query also compute:

1. Best feasible RR with the 48 pinned and exactly k optional. For each positive i with no forced positive before it, the minimum number of earlier optional negatives required is a = max(0, k − oᵢ − dᵢ), with symbols from §5. If a ≤ bᵢ the best possible first-hit rank via i is 1 + fᵢ + a. Take the largest feasible reciprocal at ranks 1–10, zero if none. This oracle can exploit missing judgments and can be wildly optimistic.
2. Rank optional rows by the **true** coefficients from §5, tie by pool rank. Recompute deterministic RR of this 128. It is an oracle for the *labels*, not a serving strategy. It can be worse than the exact oracle because of interactions.
3. Gate B passes if the second oracle exceeds H by ≥.010 mean MRR on the 1,600 and there are ≥10 queries where it sends a positive from outside H into final top 10. This screens out a mechanism driven entirely by suppressing unjudged head documents. If it fails, stop before fitting.

**C. Learnability.** Train §6 on the 1,600. Evaluate the deterministic selector and all cheap controls once on the fixed 400. Require ΔMRR ≥−.002 vs H, ≥+.001 vs prefix128, and ≥−.002 vs the highest-MRR eligible strong learned control from §7. Also require ≥2 queries with an extra positive in the selected final ten, and ≥.90 ratio of total selected known-positive count to H's known-positive count. Record query counts and intervals. Small deltas on 400 are screens only. Do not use the 400 to search over budgets or model settings. If the selector fails, stop the invention. If a predeclared simple control clears the same gates against H and prefix and adds useful candidates, it may proceed under its own name and bill.

**D. Cost opportunity.** Before a new v2 rebuild, measure actual evidence plus selector CPU, test a true 128-row web batch, and run the queue and cost screen in §10. Continue to the most expensive stages if the selector is promising on v1 and at least one of the following holds under a measured-input sensitivity: ≥5% higher fixed-fleet capacity, ≥one billed GPU saved at a listed load, or a positive quality gain at no increase in cost. If representative serving artifacts are unavailable, complete the quality comparison on any already available pools and report serving as unresolved. Do not trigger a large rebuild on a proxy alone.

## 4. The new training signal

Work with **one frozen pool and judge order per query**. The ranker is pointwise. A query–document pair must have the same E13g evidence, logit and final tie key regardless of other admitted rows. With a batch-sensitive path this is a property to check. If direct scoring changes top ten, the math remains exact for the frozen-order surrogate only. Use a reproducible evaluation backend or withhold the exact-transfer claim.

H is certified top 160. F is its lexical first 48. The other n documents of P are optional. For |P|=320, n=272 and k=80. Let S range uniformly over all k-subsets of those optional documents. Let R(S) be the RR@10 of F ∪ S sorted by the frozen MiniLM order. R₀ is the RR@10 of H under that same judge. T is the first ten rows in the judge order of P.

Use this utility **only with the binary MS MARCO training judgments**.

```text
U(S) = R(S) − 0.50 max(0, R₀ − R(S)) + 0.05 |(F ∪ S) ∩ T| / 10
```

The middle term gives extra weight to avoiding a loss on queries already served well by H. It is applied per subset. The last term gives a weak signal on queries with no labeled hit and discourages dropping everything MiniLM likes. It may also retain its mistakes. Ablate it. Unjudged documents enter official RR as non-hits. A negative coefficient is evidence about the *observed metric*, never a conclusion that the document is truly bad.

**Example.** A forced relevant answer sits between two optional non-hits in judge order. Choose one optional row. With regularizers switched off, admitting the one above the answer gives RR 1/2. Admitting the other gives RR 1. Their centered credits are −.25 and +.25. Recall and the count of admitted relevant documents are identical. An ordinary binary relevance classifier gives the two options the same target. Matching the judge's ranking alone favors the harmful one.

## 5. Derivation and executable reference

### 5.1 Exact equal-budget exchange

Let Xᵢ indicate optional membership, p=k/n, μ=E[U]. Fit the best additive description of subset utility under the uniform fixed-k law.

```text
minimize E[(U(S) − μ − sum_{i in S} βᵢ)²]    subject to sum_i βᵢ = 0

βᵢ = (n−1)/(n p(1−p)) · (E[U Xᵢ] − p μ)
   = (n−1)/n · (E[U | i in S] − E[U | i outside S]).
```

For k=0 or n selection is fixed. Define all coefficients as zero. Otherwise Var(Xᵢ)=p(1−p), Cov(Xᵢ,Xⱼ)=−p(1−p)/(n−1) for i≠j. On the zero-sum subspace the covariance matrix is scalar n p(1−p)/(n−1), giving the normal equations above.

**Useful identity.** For any two optional rows i,j, draw T′ uniformly from the (k−1)-subsets that exclude both.

```text
βᵢ − βⱼ = E[ U(T′ ∪ {i}) − U(T′ ∪ {j}) ].
```

To see it, expand E[U(Xᵢ−Xⱼ)]. Only sets containing exactly one of i,j contribute. Each orientation has probability k(n−k)/(n(n−1)), exactly the scalar canceled in the coefficient formula. This is why the targets answer a specific serving question. Counting all n coefficients also determines all n(n−1)/2 exchange differences. This is a fixed-size average swap, distinct from a Shapley average over all coalition sizes.

Selecting the largest *true* coefficients maximizes the additive approximation. A real model estimates them from cheap features. A set of many individually good exchanges can interact badly. Neither true nor predicted top-k coefficients guarantee the optimal subset. Report the two oracle gaps and the learned gap separately.

### 5.2 Counting first-hit events without enumerating subsets

Scan rows in **judge order**. For each positive i with no forced positive before it, define

- fᵢ as the number of forced rows before i,
- bᵢ as the number of optional non-hits before i,
- dᵢ as the number of all optional rows after i,
- oᵢ as 1 for an optional i and 0 for a forced i.

If i is the first selected positive at rank r≤10, exactly a=r−1−fᵢ earlier optional non-hits and t=k−oᵢ−a later optional rows must be chosen. All earlier optional hits must be excluded. The event probability is

```text
P(i,r) = C(bᵢ,a) C(dᵢ,t) / C(n,k),   with invalid choices zero.
```

Rewrite the RR portion of utility as h(r) − 0.50 R₀, where h(r)=1/r+0.50 min(1/r,R₀) for a hit by ten and zero otherwise. The constant cancels from all β. Add h(r)P(i,r) to E[h]. For E[h Xⱼ] the same mass contributes in the following proportions.

| Candidate j | Fraction |
|---|---:|
| i itself if optional | 1 |
| Earlier optional non-hit | a/bᵢ |
| Earlier optional positive | 0 |
| Later optional row | t/dᵢ |

Use zero when the numerator is zero. Add each earlier fraction with a prefix difference array masked to non-hits and each later one with a suffix difference array. The teacher term is additive already, so its coefficient is .005 times its optional top-ten indicator centered over optional rows. **After sorting, the count needs O(10 × |P|) arithmetic operations and O(|P|) memory** for fixed-width pools using binomial lookup. The implementation uses Python integer combinations at width ≤320. If reporting asymptotics in bit operations, include binomial arithmetic costs. At width 320 there are at most 3,200 rank cases and usually many fewer. No random sampling or autodiff.

An extension for graded nDCG is possible. Count all earlier optional rows in bᵢ, including relevant ones, drop the first-positive stop and use gain(i)/(IDCG@10 × log₂(r+1)) instead of h(r). Prefix additions then cover all earlier optional rows. This computes the additive expected DCG projection, **without** the nonlinear RR downside term. Keep this out of the proposed training run. DL judgments are for evaluation only.

### 5.3 Code for python/e27_credit.py

```python
from math import comb

def admission_labels(forced, positive, k, ref_rr, lam=0.5, beta=0.05):
    """Inputs in frozen judge order. Outputs mean utility and centered coefficients.
    Entries for forced rows are zero placeholders. All ranks in the math start at 1.
    """
    m = len(forced)
    if len(positive) != m or not 0.0 <= ref_rr <= 1.0:
        raise ValueError("shape or reference")
    f = [bool(x) for x in forced]
    y = [bool(x) for x in positive]
    n = m - sum(f)
    if not 0 <= k <= n:
        raise ValueError("invalid budget")
    p = k / n if n else 0.0
    den = comb(n, k)
    # Prefix range additions cover nonpositive optional rows only.
    # Suffix range additions cover every optional row.
    left = [0.0] * (m + 1)
    right = [0.0] * (m + 1)
    self_mass = [0.0] * m
    mean_h = 0.0
    nf = no = nn = 0  # forced, optional, optional nonpositive before i
    for i in range(m):
        o = int(not f[i])
        after = n - no - o
        if y[i]:
            for a in range(min(nn, 9 - nf) + 1):
                t = k - a - o
                if not 0 <= t <= after:
                    continue
                rr = 1.0 / (1 + nf + a)
                h = rr + lam * min(rr, ref_rr)
                mass = h * ((comb(nn, a) * comb(after, t)) / den)
                mean_h += mass
                if o:
                    self_mass[i] += mass
                if a:
                    add = mass * a / nn
                    left[0] += add
                    left[i] -= add
                if t:
                    right[i + 1] += mass * t / after
            if f[i]:
                break  # a forced positive prevents any later first positive
        nf += int(f[i])
        no += o
        nn += o * int(not y[i])
        if nf >= 10:
            break
    top = min(10, m)
    nt = sum(not b for b in f[:top])
    mean = mean_h - lam * ref_rr + beta * ((top - nt) + p * nt) / 10
    b = [0.0] * m
    if k == 0 or k == n:
        return mean, b
    scale = (n - 1) / (n * p * (1.0 - p))
    l = r = 0.0
    for i in range(m):
        l += left[i]
        r += right[i]
        if not f[i]:
            joint = self_mass[i] + r + (0.0 if y[i] else l)
            b[i] = scale * (joint - p * mean_h)
            b[i] += (beta / 10) * (int(i < 10) - nt / n)
    return mean, b
```

Return predictions to original pool order through the inverse permutation. Forced rows have placeholder zero and must never enter regression. Freeze the query's R₀ using H from the same retrieval policy. Never use the test sets to generate training labels. Section 13 includes the independent enumeration check.

## 6. Features, learner and serving implementation

Use the same 22 features for all learned equal-pool controls. They are cheap summaries of rank, score gaps, ties, query length, local rarity, match coverage, adjacency and span. The local rarity weights are **pool statistics** and can change across routes. Compute them on P for every control that sees P. No passage text from outside the existing evidence, label density, collection split, shard ID, qid, exact-tail membership, relevance judgment, teacher logit or post-judging feature is available to inference.

```python
from collections import Counter, defaultdict
from math import log, log1p

def features(q, docs, bm):
    """q and docs are unpadded token lists, docs in pool order, bm positive."""
    if len(docs) != len(bm) or len(docs) > 320:
        raise ValueError("bad pool")
    if not docs:
        return []
    # BERT uncased special ids, remove only for matching. Keep evidence
    # positions intact. Retain repetitions when defining adjacent pairs.
    q = [x for x in q if x not in {0,100,101,102,103}]
    uq, pairs = set(q), set(zip(q, q[1:]))
    sizes = max(1, len(uq))
    n = len(docs)
    df = Counter(x for d in docs for x in set(d) & uq)
    w = {x: 1.0 + log((n + 1.0)/(1 + df[x])) for x in uq}
    total = sum(w[x] for x in sorted(uq)) or 1.0
    scale = max(bm[0], 1e-12)
    freq = Counter(bm)
    out = []
    for ix, (d, score) in enumerate(zip(docs, bm)):
        hit = [(pos,x) for pos,x in enumerate(d) if x in uq]
        c = Counter(x for _,x in hit)
        xs = sorted(c)
        first = hit[0][0] if hit else 193
        # Tightest window covering all distinct matched pieces.
        left = 0
        span = 193
        live = defaultdict(int)
        for pos,x in hit:
            live[x] += 1
            while len(live) == len(c):
                start,z = hit[left]
                span = min(span, pos-start+1)
                live[z] -= 1
                if live[z] == 0:
                    del live[z]
                left += 1
        adj = len({(x,y) for x,y in zip(d,d[1:]) if (x,y) in pairs})
        prev = bm[max(0, ix-1)]
        nxt = bm[min(n-1, ix+1)]
        out.append([
            (ix+1)/320, log1p(ix+1), n/320, len(q)/32, len(uq)/32,
            score/scale, (prev-score)/scale, (score-nxt)/scale,
            freq[score]/n, (score-bm[min(159,n-1)])/scale,
            len(d)/192, len(xs)/sizes, len(hit)/max(1,len(d)),
            sum(w[x] for x in xs)/total,
            sum(w[x]*min(3,c[x]) for x in xs)/(3*total),
            max((w[x] for x in xs), default=0.0)/total,
            len(set(d[:32]) & uq)/sizes, len(set(d[96:]) & uq)/sizes,
            first/193, span/193, len(xs)/span, adj/max(1,len(pairs)),
        ])
    return out
```

Feature rows are cast to float32 once before fitting and serving. Match WordPiece IDs, including continuation pieces. This is a cheap feature extractor, not a linguistic equivalence test. Keep E13g's own tokenizer, separators, assembly, lead selection and corpus statistics unchanged. If the actual tokenizer has other special IDs, freeze the mapping from its vocabulary before training. The fixture assumes the current uncased vocabulary.

**Frozen fit.** Use only the 1,600 train queries at Q+1. One per-query example group, one row per optional candidate, label 100β, weight 1/n per row normalized so all row weights average 1. Leave no-choice queries out of fitting, keep them in all evaluations. No hyperparameter search, dev early stopping, seed choice or post-evaluation refit. Preserve query groups when computing the weights. Include unlabeled training pools with teacher-only credit. Fixed reference code follows. Requires the existing numpy and LightGBM environment. These training lines have not been benchmarked here.

```python
def fit(groups):
    import numpy as np
    import lightgbm as lgb
    # groups is a list of (optional_features, coefficients) in fixed qid order
    kept = [(x, y) for x, y in groups if len(y) > 80]
    if not kept:
        raise ValueError("no trainable queries")
    X = np.vstack([np.asarray(x, dtype=np.float32) for x,y in kept])
    y = np.concatenate([np.asarray(z, dtype=np.float64) for x,z in kept])
    wt = np.concatenate([np.full(len(z), 1/len(z)) for x,z in kept])
    assert X.shape == (len(y), 22) and np.isfinite(X).all()
    assert np.isfinite(y).all()
    params = dict(objective="regression_l2", learning_rate=0.06,
                  num_leaves=15, max_depth=5, min_data_in_leaf=192,
                  max_bin=127, lambda_l2=5.0, feature_fraction=1.0,
                  bagging_fraction=1.0, bagging_freq=0, seed=271006,
                  num_threads=4, deterministic=True, force_col_wise=True,
                  verbosity=-1)
    data = lgb.Dataset(X, label=100*y, weight=wt/wt.mean())
    return lgb.train(params, data, num_boost_round=96)
```

**Important guard for sparse judgments.** Training is vulnerable to an illusion where unjudged but useful documents disappear. Measure official metrics, top-ten unjudged share, known 2+/3+ recall on the graded sets, judged-only condensed sensitivity, unique positive additions, lost positives, and 1→0 or 0→1 RR transitions. Disclose missing relevance coverage and judge training overlap. Do not equate all observed gains with user satisfaction.

**Serving.** Export the exact boosted trees, with feature order, model hash, input dtype and version. Reuse the repository's LightGBM scoring path where possible. Otherwise create a compact read-only array of split nodes (feature, double threshold, left and right indices, default branch) and f64 leaves. Reject unsupported categorical splits or missing metadata. For a dense finite float32 row, follow the learned predicates exactly and sum trees in order in f64. Reject NaN. Require identical selected IDs, especially at ties. Use a deterministic 48-row prefix plus partial selection for the 80 additional slots. Upper bound at full pool = 272 × 96 × 5 = 130,560 tree comparisons per miss plus the 320 × 192 ≤61,440 input token scan. Validate latency instead of converting counts to time. A 96-tree, 15-leaf binary model has at most 2,784 total nodes. At a hypothetical 32 bytes/node that is 89,088 bytes per coordinator, independent of corpus size.

**Rollback.** Explicit feature flag. A corrupted model or failed generation check disables the experimental arm. During measurement, any fallback invalidates the corresponding clean result and must be counted. In a service fall back to the existing 24E policy only where its queue can support it, or the prevalidated 128 prefix if the smaller fleet cannot support 160. Never mix architectures silently. A partial head cannot be returned as certified.

## 7. Controls that can defeat the invention

The [E23 result](https://github.com/NishitVSP/searchEngine/blob/d4429b3/E23.md) is the standard. A complex arm must beat the strongest matched simple strategy. Use **one Q+1 pool** for all selection controls. Record actual production cost separately. A simple prefix can avoid both extra evidence and even some retrieval work.

| Arm | Selection | Question |
|---|---|---|
| H160 | Certified Q+1/160, all judged | What does the selector buy on the same route? |
| P128 | First 128 of H. Also time genuine E17 K=128, m=4 and bound 32 | Does simple truncation suffice? |
| Lex | F plus 80 ordered by .50×weighted coverage + .25×adjacent-pair coverage + .25×(1−span/193), then P order | Are hand-coded features sufficient? |
| Pos | Same model, same 22 inputs. Regress centered binary positive indicators | Is normal relevance training sufficient? |
| Teacher | Same model and features. Regress centered 1/log₂(1+teacher rank) for teacher ranks 1–10, otherwise zero before centering | Does cheap distillation suffice? |
| Mix | Same model. Center 0.5×binary positive + 0.5×teacher target | Does an ordinary combination explain everything? |
| Ranker | Same tree budget and features, LightGBM LambdaRank with binary qrels, query groups, NDCG@10, truncation 13, label_gain=[0,1]. Apply identical admission budget | Can conventional learning to rank do it? |
| Credit | Full proposed β targets | Primary test |
| Credit without downside | λ=0, same β computation | Does the baseline penalty matter? |
| Credit without teacher | β teacher weight=0, same downside | Is it mostly teacher imitation? |
| No reserve | Regenerate credit, features and training from H only, 48 pinned, 80 selected from 112 | Did the additional retrieval opportunity matter? |
| Exact reserve | X instead of P, unchanged trained Credit model, diagnostic only | How much do the approximate extras cost in quality? |
| Judge-all | Judge all P, all X, and H on the same backend | How much can the unchanged judge realize? |

For centered pointwise controls subtract the mean among optional rows within each query. Use the same label scale and weights as Credit for the regressions. LambdaRank uses uncentered binary labels, no 100× multiplier and otherwise the same common tree parameters. Freeze one strong comparator C* among P128, Lex, Pos, Teacher, Mix, Ranker and No reserve by highest 400-query validation MRR, ties in table order. Never pick C* on test outcomes. Also publish every arm. Describe any arm that dominates Credit, even if it was not C*.

Keep Q/160, Q+2/160, Q+3/160, 24E's named default D, and the adopted quality point at each rate as external comparators. Include the true full-domain H from 24E under a distinct name **Full** to avoid collision with the present routed head H. Evaluate full-domain BM25, Full/160 and Full with this same packet-and-selector method for own-ranker gaps. A full-versus-routed result changes the selection pool and teacher inputs, so report oracle and final differences separately.

**Two transfer arms only.** Apply the identical Q+1-trained model at Q for throughput and Q+3 for quality. Do not use their results to relabel a failed primary. Only proceed to their serving claims if the Q+1 mechanism passes. On each, compare against that route's own prefix128 and H160. Quality relative to an incumbent and improvement attributable to the new loss are separate decisions.

## 8. Preregistration to copy before measurement

These are my forecasts, influenced by the existing 24D results. They are **not yet registered by the project**. Freeze values before any empirical E27 test, including feasibility. Use one forecast per ID, inclusive endpoints, unrounded paired means unless specified. Never count a mathematical invariant, repeated known figure or synthetic unit check as an empirical forecast. Mark gated-off, unavailable and undefined forecasts separately.

| ID | Forecast for the primary Q+1 arm unless specified | Interval |
|---|---|---:|
| A1 | Training share with ≥64 packet extras | .75–1.00 |
| A2 | Training ID recovery, §3 | .40–.92 |
| A3 | Training relevant tail recovery, if ≥20 eligible queries | .35–.95 |
| B1 | True-credit oracle MRR gain vs H, train1,600 | +.010 to +.095 |
| B2 | Deterministic learned ΔMRR vs P128, validation 400 | −.003 to +.014 |
| B3 | Median admitted rows per query from outside H on validation | 5–38 |
| C1 | ΔMRR@10 vs matched Q+1/160, full 6,980 dev | −.003 to +.007 |
| C2 | ΔnDCG@10 vs same arm on passage DL19 | −.010 to +.014 |
| C3 | Same, passage DL20 | −.012 to +.014 |
| C4 | Same, DL21 at 138M | −.007 to +.014 |
| C5 | Same, DL22 at 138M | −.005 to +.021 |
| C6 | ΔMRR@10 vs C*, dev | −.002 to +.005 |
| C7 | Mean ΔnDCG@10 vs C* over DL21 and DL22, equal set weights | −.004 to +.011 |
| C8 | Δrecall of judged grade ≥2, admitted 128 vs H160, DL22 at 138M, macro over all queries | −.018 to +.013 |
| C9 | Slope of DL22 Credit minus H160 in quality points per log₁₀ decade, 3M/10M/138M ladder | −.006 to +.014 |
| C10 | Body-only DL20 document ΔnDCG@10 vs matched H160 | −.013 to +.010 |
| S1 | CPU ratio including merge but excluding evidence and features, vs Q+1/160 production capture | .99–1.05 |
| S2 | p50 per-miss coordinator CPU for gather, evidence, features, inference and frame preparation, ms | 8–22 |
| S3 | Physical evidence-read bytes ratio vs Q+1/160, production traces | 1.25–2.25 |
| S4 | Mean synchronized judge device time ratio 128/160 on paired WEB trace | .78–.94 |
| S5 | Billed judge GPUs for 50 average q/s nominal, full transfer scenario | 6–7 |
| S6 | Same 46+7 fixed-fleet sustainable q/s ratio vs Q+1/160 nominal, both views required | 1.00–1.16 |
| S7 | Monthly bill delta vs Q+1/160 at 50 nominal | −$302 to +$368 |

**Rationale.** E18's passage 128 deficits were .0025–.0078. The Q/320 DL22 gain was .025. Recovering a fraction of that while paying a truncation penalty makes small positive and negative outcomes plausible. Neither the means nor the slopes are fitted estimates. The strongest control could win. The CPU and price ranges reflect the unchanged index path, E20 preparation, 80% pair count, new gather work and whole-device rounding. Forecast intervals are not confidence intervals. A miss is a miss even if favorable.

## 9. What qualifies as success

Use the existing scorer, qrels and official evaluation conventions. Freeze all 6,980 dev, 43 DL19, 54 DL20, 53 DL21 and 76 DL22 passage qids from 24E after checking counts against the manifests. Use the appropriate separate document qids. Every assessed query contributes, including an empty result. A missing shard or lost query is invalid. For the auxiliary recall metric count grades ≥2, zero for no relevant qrels and state how many. Use official gain functions for nDCG, independent of the RR training loss.

1. **Validity.** Zero unexplained head, domain, packet, retry, canonical score, selected-input, selected-ID or final order mismatches on the declared controls. Run the 70k tie and random/empty/adversarial E17 fixtures. Cross-check Python and Rust features at ≤2×10⁻⁶ absolute difference, tree scores ≤10⁻⁶ and identical admitted IDs on the validation set. Pair-test cached logits against direct batches on at least 300 pairs plus 100 complete selected lists, on each claimed backend. Require ≤10⁻⁴ maximum logit delta in matched CPU fp32 and zero unexplained top-ten order changes. For production precision use the approved 24E tolerances with explicit flip and metric reports. Execute final selected lists directly for all evaluation rows if a cache discrepancy appears. Keep the evidence backend and comparator identical within every comparison.
2. **Mechanism.** Primary comparison Credit vs C*. Require dev ΔMRR ≥+.001 with one-sided 95% paired lower bound above zero, the DL21/DL22 mean Δ ≥+.003, and neither v2 set loses >.005. Also require either ≥+.002 mean v2 vs No reserve or ≥+.001 dev vs No reserve to credit the packet tail. If the first gate fails, retire the new loss as a claimed improvement. If the second fails, withhold credit for tail recovery. Report all simpler controls, including a control that wins only on one set. Do not claim superiority if another same-cost control dominates.
3. **Operating quality.** For a cheaper same-quality designation vs the matched incumbent require dev ≥−.002, each passage DL and body-only document DL set ≥−.005 and both v2 grade-2+ admitted-recall deltas ≥−.010. For a quality improvement also require dev ≥+.002, and an equal-set v2 mean ≥+.005 with lower bound above zero. Require no increase >.020 in unjudged top-ten share on either v2 set before claiming improved judged quality without a caution. Report each interval, also where these engineering point gates pass but uncertainty spans a material loss. Report strict wins on all five passage sets separately. A matched Q+1 improvement need not beat Q+3 or D.
4. **Economics.** For a new recommendation require operating quality against the named 24E incumbent at that load, all serving safeguards, and either ≥5% more sustainable throughput on the same equipment at equal or lower monthly cost, or ≥1% lower complete monthly cost at the same required rate. Alternatively accept the stronger quality-improvement criterion at equal or lower complete price and no throughput loss. State the precise load and cache scenario. Label a promising but untested service point as conditional. Apply the rule independently for 50, 75 and 100. Carry the 24E incumbent forward whenever the cheaper point is not proven. A cheaper ordinary control can win as ordinary engineering.
5. **Scaling.** Require mean DL22 slope of Credit minus H160 ≥0 and DL21 ≥−.005 per decade to call the gain stable on this ladder. Require the DL22 slope's paired 95% lower endpoint ≥0 to claim evidence of slower decay. Otherwise give the interval. Report relative to 24E D as well. No extrapolation of an enriched three-point ladder as proof of 100B relevance.

For all deltas use paired qid bootstrap, 20,000 replicates, seed 271007. Publish 2.5/97.5 percentiles and the fifth percentile for predeclared one-sided gates. Pair a query across arms and sizes. For the mean of DL21 and DL22, resample each set separately and give each set half the weight. Verify any cross-set qid overlap and use joint query clusters if present. Treat Q and Q+3 as secondary transfers and show multiplicity-adjusted results if making additional significance claims. All benchmark sets have already informed earlier research. This is a prospective comparison on reused benchmarks, with no claim of untouched data or simultaneous statistical equivalence.

## 10. Economics and throughput

### 10.1 Screening arithmetic independent of 24E outcomes

Use the [24D pricing implementation](https://github.com/NishitVSP/searchEngine/blob/d4429b3/python/frontier_24d.py), [cost model](https://github.com/NishitVSP/searchEngine/blob/d4429b3/cost_model.py), [capacity logic](https://github.com/NishitVSP/searchEngine/blob/d4429b3/python/capacity_frontier.py) and [E20 table](https://github.com/NishitVSP/searchEngine/blob/d4429b3/runs/phase23c/frontier/archs.json) as historical inputs. The table below is **my simplified scenario**, not the historical full model's output. Replace it with 24E's actual matched controls before measuring E27.

For fixed K=160 and unchanged first-stage packets, estimate the View A compute limit. Apply routing CPU once as proposed for 24E. Treat the repair count bound as a B0-work scenario, explicitly a proxy.

```text
x(b) = (6.35 ms × b + 0.512 ms)/9.40 ms + 40/953
b for Q, Q+1, Q+2, Q+3 = 1, 1.132, 1.248, 1.353

CPU server demand at average rate q = q × 0.6 × .911 × .526 × .322 × 100
                                     × x(b) / (16 × .5 × 1.31)
                                   = q × .883385 × x(b)
S = max(46, round demand up to even)
price proxy = $26,697.03 + $367.08 × (S−46) + $301.08 × (G−7)
```

Here .322 ns/page × 100 billion pages converts to 32.2 seconds before multiplying the routing factors. The server prices include the model's 20% contingency. All other lines are held fixed. Do not stack a further peak multiplier on the index CPU headroom. Recalculate for genuine K=128 and K=320 controls. The legacy Q+3 75 q/s bill in 24D is $36,109. This calculation changes its CPU rounding by separating the router, giving $35,375. This is exactly why claims need a same-model rerun.

For the projected full-transfer **160** E20 scenario, 6 billed GPUs handle 49.609375 peak misses/s, 7 handle 64.0625 and 8 handle 77.734375 under the previous queue rule. At q=50 and cache=.40 target 60 peak misses/s. Six need an effective capacity gain of **60/49.609375 − 1 = 20.95%**. Under pure inverse scaling the service ratio must be ≤.8268. A 20% pair reduction leaves only about 2.7 percentage points for pair-independent work under that proxy. At 30% cache seven must handle 70 misses/s, requiring ≥9.27% capacity gain, inverse ratio ≤.9152. An SLO-constrained queue is nonlinear. These are screens, not CPU/GPU benchmarks.

| Route | CPU-only average q/s limit at 46 | 46+7 with 160, proxy | 46+7 with 128, optimistic proxy | Monthly at 50 / 75 / 100, 160 | Monthly at 50 / 75 / 100, 128 optimistic |
|---|---:|---:|---:|---:|---:|
| Q | 67.45 | 53.39 | 66.73 | $26,697 / $29,502 / $37,012 | $26,396 / $29,201 / $36,410 |
| **Q+1** | **60.47** | **53.39** | **60.47** | **$26,697 / $31,704 / $39,949** | **$26,396 / $31,403 / $39,347** |
| Q+2, arithmetic only | 55.43 | 53.39 | 55.43 | $26,697 / $33,907 / $42,151 | $26,396 / $33,606 / $41,549 |
| Q+3 | 51.53 | 51.53 | 51.53 | $26,697 / $35,375 / $44,354 | $26,396 / $35,074 / $43,752 |

The optimistic column multiplies the E20 capacity table by 1/.80, then takes the smaller of CPU and judge caps. Billed counts at 50/75/100 move from 7/9/12 to 6/8/10. At ratio .90 they would be 7/9/11. A full 46+7 fleet costs the same as before. The smaller 46+6 fleet has less spare throughput. Do not combine the capacity of one with the price of the other. At 75 the optimistic difference of $3,972 between Q+3/160 and Q+1/128 decomposes as ten fewer AX102 hosts ($3,670.80) and **one** judge GPU ($301.08). The CPU saving belongs to the existing routing policy. Only if the selector preserves the stronger route's quality is this a useful combined saving.

**Why avoid repairing to 320?** In the same screening model replace 40/953 with 80/953 and multiply the Q+1 shallow work by an unknown K320/K160 factor z. Q+1/320 becomes more CPU intensive than Q+2/160 at z>1.048 and Q+3/160 at z>1.140. Reuse leaves this risk out of index execution. If 24E actually made exact K=320 equally affordable, test X as a real priced competitor instead of defending packet reuse.

### 10.2 The bill that counts

- Measure the complete input path. Under the old 635.46 B/page design, expected incremental persistent page storage = **0 B**. The learned model lives once per coordinator. The raw fixed-width evidence upper limit is 320 × 240 × 2 = 153,600 bytes before compression, offsets or I/O overhead. The E20 output frame for 128 has at most 49,152 document-token bytes before IDs and headers. These are separate links. Gathering 320 rows can cost much more in random reads and fan-out than the payload. Measure page faults, readahead, logical reads, physical bytes, IOPS, retries, decoded rows, owner fan-out, coordinator CPU, memory and network at every stage.
- Use E24's existing evidence path on paired web traces, ordinary 46-host placement, healthy, one owner unavailable and throttled rebuild. Use fresh disjoint warm-up and query IDs, fresh capped cgroups, no swap, peak memory and OOM checks, five interleaved paired timings. Report p50/p95/p99 and worst host. At minimum require three valid pairs before using production timings. Keep the conditional 44-host path out of the primary result. If evidence-gather p99 exceeds 1.5× H160 on two independent paired captures, stop the serving recommendation unless the full latency and cost comparison independently justifies it.
- Time the actual selected sequences, including dependencies between chosen rows and their lengths. Compare 128 vs 160 on the same requests. Preserve E16's padding, graph and attention settings, record compile misses, use synchronized GPU timings and warm shapes. Use the RTX 3050 sequentially only if free. Short-passage timings alone do not price web serving. Preserve the no/half/full transfer scenarios for GEX45. No claim of a real GEX45 measurement.
- Replay the corrected 24E queue with actual service traces. Average q/s q produces 2q(1−cache) peak parent arrivals. H2 interarrival squared coefficient of variation 4, FIFO, 1,800 seconds per seed 7–11, one billed judge GPU unavailable. Count preparation, retries and response assembly in the same places as 24E. Require all seeds stable, utilization <1 at each station, no missing parents, worst-seed contractual p99 <250 ms. Report end-to-end latency separately, including the larger gather and slowest host. Never scale an already measured parent service time by 128/160 again.
- Reprice through both 24E views, choosing one physical fleet satisfying both. Include current builders, refresh, backup, spare policy, coordinator count, placement, RAM floor, 953-shard repair sensitivity, network and judge headroom. Include the cost of regularly refreshing the training pairs if needed. Do not restore unused legacy lines. Sweep 50/75/100, 40/30/0% cache, the registered combined stress, 2/3/4/6 GB/s and IOPS, normal and 90% usable RAM. Separate workload simulation, hardware transfer assumptions and measurements. Mark invalid or unmeasured constraints explicitly.
- Report maximum **average** q/s at fixed 46+7, economical bills at fixed q/s, and max q/s by fixed spend, including $25k/$27k/$30k/$35k where feasible. $30k is a comparison point. Optimize the nondominated set across relevance, dollars and sustainable rate. Monthly dollars per million requests = bill × 10⁶ /(q × 30 × 86,400). At 50 q/s a $301.08 reduction is about $2.32 per million. Include whole-server step effects and the cheapest valid no-selector control.

## 11. Execution order and implementation map

### After 24E finishes

1. **Inventory, freeze and preserve.** Check HEAD, jobs and the accepted 24E serving path. Freeze the exact ID of D for each workload, feature definitions, gates, numerical forecasts, routes, qids, model versions, baseline hashes, thresholds and deterministic tie policy. Check artifact manifests and their actual UTC expiration. The supplied deadlines are about [25 Dec 11:48 UTC for the Stage 5 partitions](https://github.com/NishitVSP/searchEngine/actions/runs/51045355503) and [26 Dec 09:00 UTC for the E13h store](https://github.com/NishitVSP/searchEngine/actions/runs/51286933606). Use available 24E captures first. The only time-sensitive work for E27 is retaining enough **accepted shallow host rows, exact heads, mappings, evidence and comparison trace data** to test physical serving on web inputs. A global exact top-320 file alone is insufficient. Avoid rebuilding the production shard to test a training idea.
2. **If the clock is tight**, after preregistration run a capture-only job on free runners before the pilot. Use a disjoint warm-up and at least 1,000 measured requests per route where available. Save group assignments, checksums, exact H, actual accepted round-one rows or their deterministic compact top-320 union, selection input hashes, offset mappings, host timing and sizes. Put a compact trace in the existing permitted artifact flow, keeping restricted corpus data off the public repository. Use the archived store to extract only required rows on another runner if necessary. If no suitable capture survives, finish v1 and list the price tests that require a later rebuild. Never invent a 953-shard measurement from the single large shard.
3. **Implement and unit-test.** Add python/e27_credit.py, e27_pool.py, e27_features.py and tests/test_e27.py from §§2, 5, 6 and 13. For the registration use the tests as correctness obligations. Add python/e27_capture.py around the actual 24E coordinator. Inspect [e17_coordinator.py](https://github.com/NishitVSP/searchEngine/blob/d4429b3/python/e17_coordinator.py), [e23_repair.py](https://github.com/NishitVSP/searchEngine/blob/d4429b3/python/e23_repair.py) and their 24E successors. Use the post-retry accepted rows **before** global truncation. Disable any diagnostic exact-search output as a source of packet hits.
4. **Pilot A, B, C.** On free runners use existing graph-bisected v1 partitions or rebuild only the small v1 setup using existing scripts. No new neural model or corpus download on the laptop. Add python/e27_train.py with subcommands capture, opportunity, labels, fit, validate, export. Create an immutable manifest of feature, group and policy order, qrel origin, qids, assembly fingerprints, model checksum and comparators. Segregate labels from the inference process. Run the three gates in sequence. Save failure counts and zero denominators. If killed, go directly to the report.
5. **Serving and v1.** If gates pass, implement crates/se/src/admission.rs with pool, features, predict and select. Add a read-only feature path at the existing evidence and E20 preparation boundary, exposing the original E13g output once. Expose proposed flags --admission-model PATH, --admission-max 320, --admission-pin 48, --judge-count 128 and --trace-admission DIR. Default off. Keep --k 160 for E17. CLI names here are new work, not existing options. Add end-to-end checked tests for the frame, corrupted model, tied predictions, empty input and stale generation. Compare with Python before timing. Run §3D. Run 14-shard v1 dev and DL from the same frozen code. Only schedule a fresh costly v2 phase if dev ≥−.002 vs H160, the v1 DL sets each ≥−.005 vs H160, dev beats C* by ≥.001 with the predeclared lower bound, and §3D passes. If any of these fail, publish the mechanism verdict and permit only already cached quality diagnostics.
6. **Scale and web transfer.** Use one runner matrix derived from [e23v2.yml](https://github.com/NishitVSP/searchEngine/blob/d4429b3/.github/workflows/e23v2.yml) and the 24E successor. Add .github/workflows/e27-v2.yml and python/e27_eval.py. Use the same 14 byte ranges, 138,364,198 passages, shard-local statistics and E13g model as 24E. The existing 21.8 GB source archive stays on the runner path. Do not fetch it to the laptop. Check 14/14 manifests and every qid. Form P from real retained rows, X from the matched exact run. Export required text for the distinct union on each runner before its corpus goes away. Score identical assembled pairs once, then use the validated order. Repeat [3M and 10M ladder](https://github.com/NishitVSP/searchEngine/blob/d4429b3/.github/workflows/e19v2ladder.yml) only after 138M validity. Regress paired query deltas on log₁₀ N with equal size weights and report the enrichment caveat. Re-run the 3.2M body-only document task with matched distributed partitions, check the existing 480-token quality reference on its original pools separately. A single-host single-packet head capped at 160 may have zero extras. Test the original single-index layout as a transport diagnostic and clearly withhold adoption on that layout unless it passes independently.
7. **Wire and cost.** Add python/e27_serve.py, e27_frontier.py, scripts/e27-reproduce.sh and a trace-replay workflow. Use the corrected 24E queue and [E24 store](https://github.com/NishitVSP/searchEngine/blob/d4429b3/python/e24_store.py) replay. Produce the same-fleet, resized-fleet and stress tables in §10. Keep raw service distributions, not just a scalar pairs/s. Wrap each runner phase with disk preflight, timeout, progress logging, bounded retry and a manifest. Use distinct output paths. Log an operational correction before a rerun. Do not overwrite a failed attempt.

### Resource estimates and caps

These are scheduling estimates, with calculations so they can be revised. They are separate from the 23 numbered forecasts.

| Phase | Engineer time | Wall and resources |
|---|---:|---|
| Inventory, tests, capture, A | 2–4 h | Existing traces 10–45 min estimate. Rebuild-dependent time unknown. No GPU needed |
| B, C, controls | 2–4 h | At most 2,000 × 320 = 640k pairs on P. At an assumed 1,000–1,700 pairs/s, 6.3–10.7 min pure GPU time. Plan 0.25–1 GPU h with I/O. CPU runner scoring also valid |
| Rust serving, v1 and D | 4–8 h | One v1 route ≤7,077 × 320 = 2.265M P pairs, 22–38 min raw at the same rate. Budget 1–4 GPU h for repeats and controls, or matched runner CPU. Web timing uses the laptop only after 24E |
| v2, documents and ladder | 2–5 h | One v2 route ≤129 × 320 = 41,280 P pairs per size. Corpus indexing dominates. Budget a 14-job wave with 6 h/job hard cap, plus separate merge jobs, conditional on resources |
| Cost and report | 2–3 h | CPU only, estimated 0.5–2 runner h. No paid resources |

Store compact arrays instead of candidate JSON on the laptop. One full training P cache with 192 uint16 tokens, 22 float32 features and a conservative 64 bytes of IDs/scores per row uses ≤640k × 536 ≈343 MB before container overhead. One v1 route uses about 1.22 GB. X, controls, logits, metadata and backups add overhead. Stream one policy at a time, deduplicate identical pairs, clean only temporary files made by this experiment, and keep ≤8 GB new disk as target, **10 GB maximum**. Favor runner /mnt for heavy intermediates. Keep WSL below roughly 5 GB per heavy job, one job at a time. GPU target ≤3.5 GB on the 4 GB laptop. No Colab or paid infrastructure. A runner with missing free capacity should skip that phase and emit a precise reason. Do not let an artifact deadline override the gates.

## 12. Literature and novelty check

I searched for prior work on cascade ranking, fixed-depth pruning, pre-ranking, expected ranking metrics, top-k subset distributions, risk-sensitive ranking, document-level credit assignment, Shapley methods, efficient distributed retrieval and reranking depth. This is a targeted comparison to the nearest mechanisms I could find. I included older foundations where a recent-paper-only search could lead to an exaggerated priority claim. Later arXiv manuscripts are research leads, not independent replications.

| Source | Established overlap and difference relevant to E27 |
|---|---|
| [Wang et al., A Cascade Ranking Model for Efficient Ranked Retrieval, SIGIR 2011](https://lintool.github.io/Ivory/docs/publications/Wang_etal_SIGIR2011.pdf) | Cascaded pruning has a long history. Intermediate selection itself carries no novelty here. |
| [Joint Optimization of Cascade Ranking Models, WSDM 2019](https://jsc.github.io/publications/gcbc19-wsdm.pdf) | Earlier and later stage losses can be optimized jointly. E27 holds the downstream model fixed and solves for document-level regression targets. |
| [Stochastic Retrieval-Conditioned Reranking, ICTIR 2022](https://ciir-publications.cs.umass.edu/getpdf.php?id=1452) | Closest IR objective. Derives retrieval-conditioned performance and uses Gumbel top-k estimation. E27 varies admission with equal cardinality under a fixed induced order and counts every first-hit case. |
| [Optimizing E-commerce Search, 2024](https://arxiv.org/abs/2405.05606) | Pre-ranking for consistency with expensive downstream ranking motivates the Teacher control. The negative credit of a high-scoring decoy is the proposed distinction. |
| [A Hybrid Cross-Stage Coordination Pre-ranking Model, 2025](https://arxiv.org/abs/2502.10284) | Coordinates retrieval and downstream signals in recommendation. Supports the need for the ordinary Mix control. |
| [Ranked List Truncation for LLM-Based Re-Ranking, 2024](https://arxiv.org/abs/2404.18185) | Varies the length of a retrieved prefix. E27 fixes judge slots and may admit an item outside the prefix. |
| [Optimizing Compound Retrieval Systems, SIGIR 2025](https://harrieo.github.io/files/2025-sigir-compound.pdf) | Learns where to spend pointwise and pairwise predictions. Here only a single frozen pointwise stage is charged and the supervision is a fixed-slot exchange. |
| [Gumbel Reranking, ACL 2025](https://aclanthology.org/2025.acl-long.354/) | Uses differentiable selection to train reranking end to end. The proposed teacher stays fixed and there is no sampling noise in the targets. |
| [Drowning in Documents, 2024/25](https://arxiv.org/abs/2411.11767) | In other retrieval settings adding documents can degrade reranked quality. This motivates measuring displacement as well as recall. |
| [Adaptive Re-Ranking, 2026](https://arxiv.org/abs/2606.25249) and [Margin-Gated Cascade Reranking, 2026](https://arxiv.org/abs/2611.38368) | Query-level routing and depth decisions require strong fixed controls. Here all sufficiently large requests have exactly 128 slots. |
| [SoftRank, 2008](https://www.cse.iitb.ac.in/~soumen/readings/papers/TaylorGRM2008SoftRank.pdf) and [A Theoretical Framework for Risk Analysis of Stochastic Rankers, 2026](https://arxiv.org/abs/2606.16970) | Rank-distribution and risk analysis are established. The randomness here is the subset, with conditional ordering fixed. |
| [Robust Ranking Models via Risk-Sensitive Optimization, SIGIR 2012](https://www.cs.cmu.edu/~pbennett/papers/wang-et-al-sigir-2012.pdf) | Penalizing losses against a baseline is prior work. The nonlinear loss remains exactly countable here because RR depends only on the first selected positive. |
| [Conditional Poisson Stochastic Beam Search, EMNLP 2021](https://aclanthology.org/2021.emnlp-main.52/) and [Differentiable Knapsack and Top-k Operators via Dynamic Programming, 2026](https://arxiv.org/abs/2601.21775) | Fixed-size random subsets and differentiable top-k are established. Uniform slots permit simple binomial event counts instead of general sampling or DP. |
| [Stochastic k-Neighborhood Selection, ICML 2013](https://proceedings.mlr.press/v28/tarlow13.html) and [Efficient Task-Specific Data Valuation, 2019](https://arxiv.org/abs/1908.08619) | Closely related idea of exploiting a fixed ordering to compute expected accuracy or value efficiently. Here the task is first-relevant rank with protected entries and fixed-cost swaps. |
| [Datamodels, ICML 2022](https://proceedings.mlr.press/v162/ilyas22a/ilyas22a.pdf) and [RankSHAP, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/5aee2e1e186ac504c964095f06a31723-Paper-Conference.pdf) | Additive subset models and ranking attribution have predecessors. E27's explanatory variables are document admissions within one query. |
| [Source Attribution in RAG, 2025](https://arxiv.org/abs/2507.04480) and [CASI, 2026](https://arxiv.org/abs/2610.20293) | Document and action set utility attribution overlaps strongly. A pointwise judge offers a tractable special case where the target can be counted exactly. |
| [Shapley-Guided Set-Wise Reranking for RAG, indexed submission summary](https://acceptodds.com/papers/iclr2027-16761) | Particularly close in spirit. I could verify only an indexed summary describing set utility and attribution. Treat possible overlap as unresolved and check the full paper before a first-of-kind claim. |
| [Selective Search and WAND, ECIR 2016](https://jsc.github.io/publications/kccm16-ecir.pdf) and [Fast Disjunctive Candidate Generation, WSDM 2021](https://www.antoniomallia.it/uploads/WSDM21.pdf) | Distributed pruning and efficient generation are well established. E27 preserves the existing traversal and consumes its fully scored leftovers. |
| [Exact Adaptive Hybrid Retrieval, 2026](https://arxiv.org/abs/2608.07152) and [CertK, 2026](https://arxiv.org/abs/2612.31652) | Certified top-k reasoning has prior art. The project already implemented E17. No claim of inventing its head certificate or certifying a 320 tail. |

**Claim I would defend now.** We derived a way to compute, from a single fixed judge ordering, all expected same-budget candidate exchanges for a protected shortlist and a downside-weighted first-hit metric. We propose using those as targets to select among head and otherwise discarded distributed hits. Whether that improves a real engine is an open measurement. If a closer paper already gives this counting identity, cite it, drop priority for the mathematics and test the system contribution on its merits.

## 13. Wiring and tests

The pure Python blocks in §§2, 5, 6 and 13 can be concatenated in document order and run with Python 3. No model is trained by the tests. The imports for the training function are local. When splitting into modules, import the referenced functions explicitly. Use the production tie key, with a deterministic final secondary key, even if its order differs from the example.

```python
def make_targets(pool, logits, rel, lam=0.5, beta=0.05, tie=None):
    """For train2k only. Pass qrel grades, logits and tie keys in P order."""
    from math import isfinite
    m = len(pool)
    if len(logits) != m or len(rel) != m or not all(map(isfinite, logits)):
        raise ValueError("bad rows")
    # rank in P is a valid tie key only when this matches production
    if tie is None:
        tie = range(m)
    if len(tie) != m:
        raise ValueError("bad tie key")
    order = sorted(range(m), key=lambda i: (-float(logits[i]), tie[i]))
    h = min(48, m)
    k = min(128, m) - h
    base = [i for i in order if i < 160]
    ref = next((1/r for r,i in enumerate(base[:10],1) if rel[i] > 0), 0.0)
    mean, b = admission_labels([i < h for i in order],
                               [rel[i] > 0 for i in order], k, ref, lam, beta)
    out = [0.0] * m
    for i, value in zip(order, b):
        out[i] = value
    return ref, mean, out[h:]

def verify_order():
    pool = [(-320+i, 0, i) for i in range(320)]
    logits = [0.0]*320
    logits[217] = 1
    rel = [int(i == 217) for i in range(320)]
    ref, mean, b = make_targets(pool, logits, rel, 0, 0)
    assert ref == 0 and abs(mean - 80/272) < 1e-12
    assert b.index(max(b)) + 48 == 217
    assert pool[217] in choose(pool, b)
    assert make_targets([], [], []) == (0.0, 0.0, [])
    print("label reordering OK")

if __name__ == "__main__":
    verify_order()
```

For each training query, assemble pool, docs, bm and q in exactly the same order. Call make_targets, pair features(q, docs, bm)[48:] with the returned optional labels in groups, then call fit(groups). Pass model.predict of the optional float32 rows to choose. For a query with ≤128 rows, score all available rows and skip the model. Keep logits and qrels out of the serving module.

### Independent checks

```python
from itertools import combinations
from random import Random
from math import isclose

def brute(f, y, k, ref, lam=0.5, beta=0.05):
    opt = [i for i, v in enumerate(f) if not v]
    total = count = 0
    inc = [0.0] * len(f)
    for s in combinations(opt, k):
        kept = [i for i, v in enumerate(f) if v or i in s]
        rr = next((1 / r for r, i in enumerate(kept[:10], 1) if y[i]), 0.0)
        u = rr - lam * max(0.0, ref - rr) + beta * sum(i < 10 for i in kept) / 10
        total += u
        count += 1
        for i in s:
            inc[i] += u
    b = [0.0] * len(f)
    n = len(opt)
    if 0 < k < n:
        for i in opt:
            win = inc[i] / comb(n - 1, k - 1)
            lose = (total - inc[i]) / comb(n - 1, k)
            b[i] = (n - 1) / n * (win - lose)
    return total / count, b, count

def verify():
    rng = Random(271003)
    err = 0.0
    sets = 0
    N = 4096
    for case in range(N):
        m = rng.randrange(17)
        f = [rng.random() < (case % 6) / 5 for _ in range(m)]
        y = [rng.random() < (case % 7) / 6 for _ in range(m)]
        k = rng.randrange(m - sum(f) + 1)
        ref = rng.choice([0.0, 0.1, 0.25, 0.5, 1.0])
        v, b = admission_labels(f, y, k, ref)
        v2, b2, count = brute(f, y, k, ref)
        sets += count
        err = max([err, abs(v - v2), abs(sum(b))] +
                  [abs(a - c) for a, c in zip(b, b2)])
    print(N, sets, err)
    assert err < 1e-9
    # A decoy above a forced positive competes with a harmless document below.
    _, b = admission_labels([0,1,0], [0,1,0], 1, 1.0, 0.0, 0.0)
    assert all(isclose(x, z) for x, z in zip(b, [-0.25, 0.0, 0.25]))
    # At actual width, an optional singleton surrounded by lower-scoring
    # negatives is at rank 1 if selected. Disable both regularizers.
    v, b = admission_labels([0]*272 + [1]*48, [1] + [0]*319, 80, 0, 0, 0)
    assert isclose(v, 80/272) and isclose(b[0], 271/272)
    assert max(abs(x + 1/272) for x in b[1:272]) < 1e-12
    assert not any(b[272:])
    print("OK")

if __name__ == "__main__":
    verify()

def verify_pool():
    from random import Random
    rng = Random(271004)
    for j in range(1000):
        n = rng.randrange(721)
        keys = sorted((-rng.randint(1, 5), rng.randrange(14), i)
                      for i in range(n))
        packets = [[x for x in keys if x[1] == s and rng.random() < 0.75][:160]
                   for s in range(14)]
        head = keys[:160]
        pool = make_pool(head, packets)
        assert pool == sorted(set(head).union(*packets))[:320]
        pred = [rng.randint(0, 2) for _ in pool[48:]]
        result = choose(pool, pred)
        assert len(set(result)) == min(n,128)
        assert result[:48] == keys[:48]
        assert result == sorted(result)
        assert choose(pool, [0]*len(pred)) == keys[:128]
    for bad in ([[(-2,0,0)]], [[(-2,0,1)]], [[(-0.5,0,1)]]):
        try:
            make_pool([(-1,0,0)], bad)
        except ValueError:
            continue
        raise AssertionError("bad packet accepted")
    print("1000 pool checks + 3 rejection cases OK")

if __name__ == "__main__":
    verify_pool()

def verify_features():
    from random import Random
    from math import isfinite
    rng = Random(271005)
    assert features([],[],[]) == []
    for _ in range(500):
        q = [rng.randrange(1, 16) for _ in range(rng.randrange(12))]
        d = [rng.randrange(1, 16) for _ in range(rng.randrange(37))]
        z = features(q, [d], [1.0])[0]
        assert len(z) == 22 and all(isfinite(a) for a in z)
        present = set(d) & set(q)
        t = min((j-i for i in range(len(d)) for j in range(i+1,len(d)+1)
                  if present and present <= set(d[i:j])), default=193)
        assert abs(t - z[19]*193) < 1e-10
    print("500 feature span checks OK")

if __name__ == "__main__":
    verify_features()
```

**Reference verification I ran outside the project.** With the included deterministic Python tests, 4,096 randomized small pools included 464,155 explicitly enumerated candidate subsets. The largest checked discrepancy, including the coefficient-sum residual, was 2.19 × 10⁻¹³. The full-width singleton case matched its closed-form result. Another 1,000 synthetic packet merges and three rejection tests passed, as did 500 minimum-span checks against enumeration. These test mathematical and reference-code behavior. No LightGBM fit, relevance run, Rust serving test or new hardware measurement was made for this handoff.

### Final report to return

Write DECISION-REPORT-24F.md, a brief morning summary, append-only LEDGER.md entries, machine-readable raw results and one reproduction command. Answer in this order.

1. Which E17 candidates actually survived transport? State true packet bytes and head correctness, tail recovery and how the repair count changed, if at all.
2. Were there enough useful extra hits, and how much of the exact opportunity survived the additive approximation and the learned model?
3. Did Credit beat the preselected simple control? Give each dataset's absolute scores and paired differences, lost positives, new positives, unjudged changes, regret and all ablations. Separate improvement in candidate availability from improvement in selection and final ordering.
4. Did the gain persist with size? Give DL21 and DL22 separately, own-ranker gaps, slopes, intervals and body-only results. Explain what the ladder cannot establish.
5. How much total work moved from GPU to CPU, memory, evidence I/O and network? Which measurement would overturn the recommendation?
6. Which architecture wins at fixed 46+7, at 50/75/100 average q/s, under combined stress and under each spend? Give the measured, simulated and extrapolated parts distinctly. Show quality, dollars and q/s from the **same** configuration.
7. State each prediction, gate, miss, unresolved issue, source and commit. If the simple control wins, recommend it by name. If no control meets the operating criteria, keep 24E. Stop after this report. Do not follow a miss with a new test-set-tuned search.

The strongest possible portfolio result would be a new, inspectable calculation that predicts which expensive judgments are worth paying for, together with a reproducible demonstration of when that calculation beats a simple control. A well-measured negative result also establishes a useful limit.
