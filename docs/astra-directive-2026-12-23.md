# Astra's decision after the overnight report (received 23 Dec 2026, verbatim)

Status: on hold. The owner asked that nothing start until they say so (they are studying and GPU work loads the laptop).

---

Astra has reviewed the complete conversation, including the overnight results through commit f314d95.

The next research decision is made. You have authorization to proceed autonomously within the existing hardware, budget, repository and experimental constraints.

==================================================
1. DECISION — START DIRECTION 1 FIRST
==================================================

My priority order is:

1. Faster judge serving and robust deployment economics.
2. Adaptive routing to recover lost retrieval quality.
3. Further index compression where it eliminates actual servers.

However, I am also authorizing a small parallel feasibility investigation into direction 3 while direction 1 runs.

Do not begin another expensive indexing project without first demonstrating that it can change the deployment economics.

The reasoning is straightforward.

E13g has already achieved:

- $29,525/month nominal projected cost.
- 46 AX102 index servers.
- 6 judge GPUs.
- 257.94 bytes/page of compressed evidence.
- Exact Rust decoding on 100,000 pages.
- Exact Rust/Python selection agreement on 14,080 pairs.
- Document-quality point-estimate acceptance.
- Passage quality comparable to W192.
- Better measured relevance than FINAL.

The immediate opportunity is to turn that narrow nominal result into a more defensible deployment configuration.

However, faster judge serving alone cannot solve every robustness failure.

The cache-hit-rate and SMT sensitivities also affect index CPU requirements.

Treat GPU robustness, index CPU robustness and storage robustness as separate problems.

Do not claim complete deployment robustness simply because the GPU queue passes.

==================================================
2. EXPIRING STAGE 5 ARTIFACTS — MY DECISION
==================================================

Do not rebuild or unnecessarily preserve the Stage 5 indexes just because they are expiring.

Direction 1 does not require those indexes.

The existing small-scale adaptive-routing feasibility experiment does not require them either.

However, check whether one final, scientifically valuable measurement can be performed before expiry.

The highest-value remaining use of those artifacts is a production-representative end-to-end validation of the current E13g architecture.

We have measured:

- Lexical retrieval separately.
- Compressed token storage separately.
- Rust decoding separately.
- Evidence selection separately.
- GPU inference separately.
- Queue behavior through simulation.

We still need to distinguish these component measurements from an integrated search measurement.

If the existing artifacts contain everything necessary to perform a genuine additional validation, preregister that experiment and run it before expiry.

If reconstructing the original ordered text would require another expensive corpus build, do not pretend that a synthetic store validates the complete production pipeline.

A representative synthetic-store systems benchmark is acceptable when clearly labeled.

If no genuinely useful measurement is available, let the artifacts expire.

Record their hashes, generation scripts, corpus identifiers and reproduction instructions.

Their expiration is not an emergency.

==================================================
3. NEW PRIMARY EXPERIMENT — FASTER JUDGE SERVING
==================================================

Use the next available experiment identifier, preferably E16 if E15 remains reserved for adaptive routing.

Suggested name:

E16 — Quality-preserving MiniLM serving optimization.

Create a separate preregistration.

Do not modify E13g's existing experimental verdict.

The primary objective is to reduce the required judge fleet while preserving E13g's ranking behavior.

The experimental baseline must remain:

- Existing MiniLM-L6 checkpoint.
- Existing tokenizer revision.
- Existing query truncation.
- Existing E13g evidence selection.
- Existing 160 candidates.
- Existing maximum judge document input.
- Existing fused or raw scoring convention.
- Existing deterministic tie-breaking.

Do not silently decrease candidate depth or document evidence to obtain faster inference.

==================================================
4. FIRST CALCULATE THE REQUIRED GPU PERFORMANCE
==================================================

Before implementing optimizations, calculate the exact performance targets.

At 50 average queries/s and a 2× design peak:

Peak traffic = 100 queries/s.

At a 40% cache hit rate:

60 uncached queries/s.

At 160 candidates/query:

9,600 pairs/s.

At a 30% cache hit rate:

70 uncached queries/s.

11,200 pairs/s.

The seven-GPU configuration is particularly interesting because its previous projected cost was:

$29,826/month.

With one GPU unavailable, six remain operational.

For six operational GPUs, the minimum effective throughput required is:

At 40% cache:

9,600 / 6 = 1,600 pairs/s/GPU.

At 30% cache:

11,200 / 6 = 1,866.7 pairs/s/GPU.

Those are mathematical stability limits.

They leave no meaningful queueing margin.

At an illustrative 80% maximum utilization target:

40% cache:

9,600 / (6 × 0.80)
= 2,000 effective pairs/s/GPU.

30% cache:

11,200 / (6 × 0.80)
= 2,333 effective pairs/s/GPU.

For a six-GPU fleet with one GPU unavailable, five remain operational.

At 80% utilization:

40% cache:

9,600 / (5 × 0.80)
= 2,400 effective pairs/s/GPU.

30% cache:

11,200 / (5 × 0.80)
= 2,800 effective pairs/s/GPU.

These calculations are preliminary targets.

Use the actual frozen robustness rules, arrival distributions, service-time distributions and p99 latency requirements to calculate the accepted minimum.

Account for host preparation, transfers, scheduling and any non-overlapped work.

Do not use raw GPU throughput as though it were end-to-end service throughput.

The latest laptop result of approximately 1,590–1,600 pairs/s is particularly important.

At 1,590 pairs/s, seven GPUs with one unavailable cannot sustain the 40%-cache peak under the previous serial-host-overhead model.

The new experiment must address that limitation directly.

==================================================
5. E16a — PROFILE THE ACTUAL WORKLOAD
==================================================

First establish where time is spent.

Use representative E13g candidate requests from:

- MS MARCO v1.
- MS MARCO v2.
- Evaluated long documents.
- Real FineWeb candidate text where available.

The actual E13g selected text must be used.

Do not benchmark only artificially padded sequences.

Measure separately:

1. Query tokenization.
2. Prefix retrieval.
3. Huffman decoding.
4. Evidence selection.
5. Input tensor preparation.
6. Padding.
7. Host-to-device transfer.
8. GPU model execution.
9. Device-to-host transfer.
10. Result sorting.
11. Total request latency.

Record:

- Actual sequence lengths.
- Padded sequence lengths.
- Padding waste.
- Batch sizes.
- GPU memory.
- GPU utilization if available.
- GPU temperature and clocks if available.
- Mean.
- Median.
- p95.
- p99.
- Sustained pairs/s.
- Sustained requests/s.

Use at least five interleaved repetitions.

Avoid concurrent GPU experiments.

Use proper CUDA synchronization for timing.

Report both GPU execution time and complete service time.

Confirm whether benchmarking uses FP16, the model's attention implementation, inference mode and the expected evaluation settings.

Before evaluating the optimizations, commit the profiling protocol and numerical predictions.

==================================================
6. E16b — IMPLEMENT QUALITY-PRESERVING OPTIMIZATIONS
==================================================

Investigate the following in order.

--------------------------------------------------
A. Length-aware batching
--------------------------------------------------

Within the 160 candidates of a request:

- Calculate actual tokenized sequence lengths.
- Group candidates with similar lengths.
- Pad each batch only to the required aligned length.
- Preserve original candidate IDs.
- Restore original candidate ordering before final ranking.

Compare:

- Original batching.
- Length-sorted batching.
- Fixed length buckets.
- Dynamic padding aligned to suitable multiples.

This is particularly relevant because the previous measurements identified a pronounced throughput drop when padding crossed a sequence-length boundary.

Do not remove tokens.

Do not change candidate evidence.

--------------------------------------------------
B. Efficient tensor preparation
--------------------------------------------------

Investigate:

- Preallocated input tensors.
- Reusable attention masks.
- Reusable token-type buffers.
- Pinned CPU memory where beneficial.
- Reduced Python object allocation.
- Avoiding repeated tokenizer calls for already stored token IDs.
- Direct construction of model input arrays from decoded tokens.
- Minimizing unnecessary tensor copies.

Where practical, let the Rust decoding path produce the compact input arrays used by the judge.

Account for any increased memory usage.

--------------------------------------------------
C. Host preparation and GPU overlap
--------------------------------------------------

The current model serializes some host preparation and GPU execution.

Investigate double buffering.

While the GPU evaluates request batch n:

- Prepare the next ready request or microbatch.
- Decode selected evidence.
- Construct masks.
- Prepare transfers.

Use bounded queues.

Avoid unbounded buffering that improves throughput while silently worsening latency.

Measure:

- Purely serial execution.
- Overlapped preparation.
- End-to-end latency.
- Queueing delay.
- Sustained service rate.

Do not count host overhead twice.

Do not assume overlap eliminates all host cost.

--------------------------------------------------
D. Inference runtime and attention implementation
--------------------------------------------------

Check which efficient inference paths are genuinely available in the current environment.

Evaluate compatible options such as:

- PyTorch inference_mode.
- Supported optimized attention implementations.
- Appropriate FP16 inference.
- CUDA graph capture for stable batch shapes.
- torch.compile if supported and economically worthwhile.
- ONNX Runtime CUDA if available and compatible.

Do not install a large incompatible software stack simply to try another runtime.

Measure compilation overhead separately from steady-state serving.

Do not use unsupported precision assumptions about the RTX 3050 or GEX45.

Preserve the original implementation as a control.

--------------------------------------------------
E. Batch-size optimization
--------------------------------------------------

Evaluate feasible batch sizes such as:

8, 16, 24, 32, 48, 64 and larger only if memory permits.

Respect the 4 GB VRAM limit.

Avoid repeatedly provoking CUDA out-of-memory failures.

Use a bounded preliminary memory check.

Determine the best batch size using performance measurements on a designated calibration workload.

Freeze the selected configuration before the final benchmark.

--------------------------------------------------
F. Microbatch scheduling
--------------------------------------------------

Evaluate two scheduling architectures.

Architecture 1:

Assign each entire 160-candidate request to one available GPU.

Architecture 2:

Divide the request into bounded microbatches and distribute them across available GPU workers.

Preserve exact candidate identity and final ranking.

For the second architecture, account for:

- Dispatch overhead.
- Completion barriers.
- Stragglers.
- Additional network traffic.
- Cross-request fairness.
- End-to-end query latency.

Do not assume that distributing an individual request across more GPUs always improves performance.

A single laptop GPU can measure microbatch service distributions.

Use simulation for the multi-GPU scheduling policy and label it accordingly.

==================================================
7. E16 — PREREGISTERED PREDICTIONS
==================================================

Use the following as proposed predictions, refining them before the first new benchmark if existing measurements require a clearly documented correction.

Relative to the existing comparable E13g implementation:

Length-aware batching:

1.03–1.25× throughput.

Tensor preparation improvements:

1.00–1.08× total throughput.

Host/GPU overlap:

1.00–1.12× sustained throughput.

Optimized inference implementation:

1.00–1.30× GPU throughput.

Combined compatible optimizations:

1.10–1.45× sustained effective throughput.

Predicted optimized laptop throughput for representative 192-token E13g requests:

1,750–2,350 pairs/s.

These are uncertain predictions.

Do not multiply the individual speedup estimates together automatically because they may affect overlapping bottlenecks.

Additional stored bytes/page:

0.

Additional page neural encoding:

0.

Additional candidates judged:

0.

Expected ranking differences:

Zero for transformations that preserve the exact numerical computation.

For backend or floating-point changes, numerical differences may occur and must be measured.

==================================================
8. E16 — CORRECTNESS AND QUALITY GATES
==================================================

Do not let a faster judge silently change retrieval quality.

For every optimized implementation verify:

- Identical query tokens.
- Identical document evidence tokens.
- Identical retained document lengths.
- Correct masks.
- Correct special tokens.
- Correct mapping back to original candidates.
- No omitted candidates.

For purely structural optimizations, require exact input identity.

Evaluate the original and optimized implementation on all 14,080 document pairs if computationally practical.

Use existing passage candidate artifacts for additional validation.

Report:

- Mean absolute logit difference.
- Maximum absolute logit difference.
- RMSE.
- Top-1 agreement.
- Top-10 overlap.
- Maximum rank displacement.
- nDCG@10 differences.
- MRR@10 differences.

For a numerically different backend, require:

- No evaluation-set metric loss greater than .001.
- Continued satisfaction of E13g's original document-quality gate.
- No material regression against FINAL.
- No unexpected candidate omissions.

E13g's original DL20 document pass is extremely narrow.

Its approximately .591451 result exceeds the .589600 threshold by only about .001851.

A small regression could invalidate acceptance.

Use unrounded scores.

Do not describe the existing 95% interval of approximately −.027 to +.009 as proof of statistical non-inferiority.

==================================================
9. E16 — GPU QUEUE AND ROBUSTNESS DECISION
==================================================

After measuring the optimized implementation, rerun the queue simulation using the actual service-time distributions.

Evaluate:

- 5 GPUs.
- 6 GPUs.
- 7 GPUs.
- 8 GPUs.
- 9 GPUs.

For each, evaluate:

- Average traffic.
- Two-times peak traffic.
- 40% result-cache hit rate.
- 30% result-cache hit rate.
- Normal traffic arrivals.
- Bursty traffic arrivals.
- All GPUs operational.
- One GPU unavailable.
- Laptop-measured service speed.
- Projected GEX45 service speed.
- A conservative GEX45 transfer scenario.

Use the existing preregistered robustness rule as the primary criterion.

Report:

- Mean utilization.
- p50 total latency.
- p95 total latency.
- p99 total latency.
- Queue growth over time.
- Maximum backlog.
- Request completion rate.
- Tail behavior after bursts.
- Minimum GPU count that passes.

Use enough simulation repetitions to characterize variability.

The GEX45 projection must remain an estimate.

Do not automatically transfer the full measured laptop optimization speedup to different hardware.

Include at least three transfer sensitivities:

1. No additional optimization benefit transfers.
2. Half the measured incremental speedup transfers.
3. The full measured incremental speedup transfers.

Preserve the historical throughput assumptions separately.

--------------------------------------------------
E16 primary success condition
--------------------------------------------------

E16 succeeds as a judge-serving experiment if:

1. Ranking quality is preserved.

2. The optimized implementation produces a meaningful measured throughput improvement.

3. The minimum GPU count satisfying the existing judge robustness tests falls from nine to seven or fewer.

4. The resulting complete nominal deployment cost is below $30,000/month.

5. All additional CPU, memory, transfer and scheduling costs are included.

If seven GPUs pass the judge robustness tests but the complete architecture still fails the cache or SMT cost sensitivities, classify the result as:

"Judge-side robustness achieved. Complete fleet robustness remains unresolved."

Do not claim full robustness.

--------------------------------------------------
E16 engineering acceptance
--------------------------------------------------

A smaller measured improvement may still be adopted if:

- It preserves ranking behavior.
- Improves sustained throughput by at least 5%.
- Does not materially worsen p99.
- Does not introduce unreasonable maintenance complexity.

Separate engineering adoption from experimental hypothesis success.

==================================================
10. PARALLEL LOW-COST INVESTIGATION — INDEX BYTES
==================================================

While GPU benchmarking is running, carry out an inexpensive CPU-only storage feasibility investigation.

The objective is to determine whether the fleet can shrink from 46 to 44 AX102 servers.

This is more useful than targeting an arbitrary percentage compression improvement.

Using the existing price assumptions:

Each AX102 provides:

3.84 TB × 75% usable fill.

With two replicas and 100B pages:

Maximum complete bytes/page for 46 servers:

46 × 3.84 TB × .75 / 200B
= 662.4 bytes/page.

Maximum complete bytes/page for 44 servers:

44 × 3.84 TB × .75 / 200B
= 633.6 bytes/page.

Assuming approximately 399.2 bytes/page of non-prefix storage:

Current E13g total:

399.2 + 257.94
= 657.14 bytes/page.

Required improvement to fit 44 servers:

657.14 − 633.6
= 23.54 bytes/page.

Equivalent relative improvement across the entire representation:

23.54 / 657.14
≈ 3.58%.

Equivalent reduction if taken entirely from the evidence store:

23.54 / 257.94
≈ 9.13%.

This is potentially achievable.

Verify the exact values using the actual current cost model and byte breakdown.

Two fewer AX102 servers save approximately:

2 × $306 × 1.2
= $734.40/month.

Under the historical figures:

Nine-GPU E13g:

$30,428/month.

Subtract two index servers:

$30,428 − $734
≈ $29,694/month.

This is an important independent route to solving the judge redundancy cost.

It may allow nine judge GPUs while remaining below $30,000, provided the smaller index fleet satisfies CPU, RAM and disk constraints.

Do not assume storage is the only binding constraint.

--------------------------------------------------
10.1 Evaluate the 44-server feasibility ceiling first
--------------------------------------------------

Calculate:

RAM per page:

44 × 128 GB / 200B
= 28.16 bytes/page.

At 95% usable RAM:

26.752 bytes/page.

At 90% usable RAM:

25.344 bytes/page.

Compare with V6's actual measured memory budgets.

The nominal 44-server budget lies within the approximate V6 measurement region.

Some reduced-RAM scenarios may fall outside that region.

Do not extrapolate unsupported measurements into a passing result.

Calculate the 44-server CPU ceiling under:

- Frozen reference.
- Direct V7 measured view.
- Conservative SMT scenario.
- 30% cache-hit scenario.

Calculate the disk bandwidth and IOPS requirements at 44 servers as well.

If 44 servers cannot satisfy compute, RAM or I/O requirements under the applicable scenario, do not undertake an expensive storage implementation for that scenario.

--------------------------------------------------
10.2 Component-level storage audit
--------------------------------------------------

Break the complete index into measured bytes/page for:

- Document IDs.
- Impacts.
- Block headers.
- Block maxima.
- Posting-list metadata.
- Term dictionary.
- Navigation fields.
- Document metadata.
- Range statistics.
- Safe-threshold tables.
- Prefix token payload.
- Prefix offsets.
- Context-code tables.
- Alignment and padding.
- Other persistent structures.

Identify the largest independently compressible components.

Calculate:

- Current bytes/page.
- Estimated theoretical lower bound.
- Realistically achievable improvement.
- Query-time overhead.
- Build-time overhead.
- Exactness implications.

Prioritize lossless improvements that preserve posting semantics and ranking.

--------------------------------------------------
10.3 Authorized inexpensive compression prototypes
--------------------------------------------------

Investigate, in order of measured opportunity:

1. Prefix-cache and offset metadata compression.

2. More efficient contextual entropy coding for E14b's existing token distributions.

3. A bounded static rANS or range-coding prototype where Huffman rounding leaves sufficient measurable redundancy.

4. More compact impact storage when impact histograms support it.

5. Compression of redundant block metadata.

6. Lossless dictionary or navigation-field improvements.

Do not implement all six blindly.

Use the component audit to choose the strongest one or two opportunities.

Do not repeat engine micro-optimizations already disproven in previous experiments without new evidence.

Do not apply additional lossy static pruning merely to reduce bytes unless it is separately preregistered as a relevance-changing experiment.

--------------------------------------------------
10.4 Storage feasibility prediction
--------------------------------------------------

Provisional predictions:

Additional lossless reduction across the entire architecture:

8–30 bytes/page.

Additional prefix-store reduction:

3–12%.

Exact token reconstruction:

100%.

Additional query-time overhead:

0–10%, depending on the affected component.

The decision gate is whether the measured representation crosses a real fleet-size boundary without violating another constraint.

A 20-byte improvement that does not reduce the fleet may still be useful, but it must not be presented as realized monthly savings.

Do not launch a full-scale reindexing experiment until the inexpensive prototype demonstrates a plausible route across the actual server boundary.

==================================================
11. DIRECTION 2 — ADAPTIVE ROUTING IS NEXT
==================================================

After completing or decisively blocking the faster-judge work, begin the previously authorized E15 adaptive-routing feasibility experiment.

If independent CPU work and available hardware permit, preparation can begin earlier.

I consider adaptive routing the highest-priority QUALITY research direction.

The updated error decomposition establishes:

At 8.8M, routing loses approximately:

DL19: .200 oracle nDCG.
DL20: .163 oracle nDCG.
Dev: .214 oracle-based quality.

These are substantial losses.

At 138M, routing still loses approximately .09–.10 of oracle nDCG.

On DL22, lexical candidate generation beyond rank 320 is an even larger problem.

Adaptive routing will not solve all of those losses, but it directly addresses an established bottleneck.

--------------------------------------------------
11.1 Hypothesis
--------------------------------------------------

Using a fixed 4/64 routing budget for every query is unlikely to be optimal.

Some queries have very concentrated range relevance.

Others distribute relevant documents across many ranges.

The same average CPU budget might yield higher relevance by spending fewer resources on easy queries and reallocating the savings toward difficult queries.

--------------------------------------------------
11.2 Initial train2k experiment
--------------------------------------------------

Use existing train2k data exclusively for policy development.

Use the existing graph-bisected index, router and range-stats acceleration.

Candidate range budgets:

2, 4, 6, 8 and 12.

For each training query and budget, measure:

- Actual retrieval time.
- Scored candidate count.
- Posting traversal.
- Recall@160.
- Relevant-document hit.
- Existing judge quality where affordable.
- Incremental improvement per additional CPU millisecond.

Do not assume cost is proportional to range count.

Build query features available before search:

- Router confidence distribution.
- Router maximum score.
- Gap between first and second scores.
- Gap between fourth and fifth scores.
- Normalized routing entropy.
- Top-two, top-four and top-eight probability concentration.
- Query length.
- Sum and maximum query IDF.
- Number of rare terms.
- Query-term range concentration.
- Agreement or disagreement between the lexical range signals.

Fit a simple policy that predicts the marginal benefit of visiting additional ranges.

Use deterministic train/validation splits inside train2k.

Start with a transparent threshold policy as the baseline.

Then test a small LightGBM policy if the transparent baseline shows sufficient opportunity.

The model should predict incremental retrieval benefit relative to incremental work.

For an example policy, select the budget b maximizing:

predicted_quality(q,b)
− lambda × predicted_CPU_cost(q,b).

Choose lambda on the training/validation data to satisfy the measured aggregate CPU constraint.

Freeze the policy and lambda before evaluating dev, DL19 or DL20.

--------------------------------------------------
11.3 Important oracle opportunity test
--------------------------------------------------

Before training a complicated router, calculate an optimistic query-dependent budget oracle using training queries.

For every query, determine its measured quality at each available budget.

Then solve the multiple-choice budget-allocation problem approximately or exactly under the aggregate CPU allowance of fixed 4/64 routing.

This establishes an optimistic opportunity bound for adaptive budgeting on the available training sample.

If even the oracle cannot meaningfully beat fixed 4/64 under matched CPU, do not spend days training a complicated policy.

Report this as a training-only diagnostic.

Do not use test relevance judgments to choose production budgets.

--------------------------------------------------
11.4 E15 predictions
--------------------------------------------------

Predicted improvements over fixed 4/64 E13g:

Dev MRR@10:

+.003 to +.020.

DL19 nDCG@10:

−.010 to +.030.

DL20 nDCG@10:

−.010 to +.030.

Mean first-stage CPU:

0.95–1.05× fixed routing.

Persistent new page bytes:

0.

Additional routing-model overhead:

≤0.1 ms per applicable invocation.

These are proposed predictions and must be preregistered before evaluation.

--------------------------------------------------
11.5 E15 acceptance
--------------------------------------------------

Require:

- No more than 5% increase in measured aggregate first-stage CPU.
- Positive dev improvement.
- At least .005 mean improvement on DL19/DL20.
- No individual evaluation-set loss exceeding .005.
- No increase in judge depth.
- No new per-page neural inference.
- Improved or unchanged complete projected economics.

Additionally report:

- Median range budget.
- Mean range budget.
- p95 range budget.
- p99 query latency.
- Distribution of budget assignments.
- Number of relevant documents recovered.
- Number of relevant documents displaced.
- Exact remaining own-ranker gap.

Do not claim the owner's .010 fidelity requirement has been achieved unless the actual measured differences satisfy it.

If E15 passes on v1, prepare a separate preregistration for v2 transfer.

Do not launch an expensive full 138M rebuild until the cheaper feasibility evidence justifies it.

==================================================
12. IMPORTANT ALTERNATIVE — CPU-SAVING ADAPTIVE ROUTING
==================================================

In addition to the quality-improvement policy, investigate one prespecified efficiency-oriented policy.

The objective is to maintain the current fixed 4/64 E13g quality while reducing CPU.

This could be especially useful because lower cache-hit rates and weaker SMT gains currently break the frozen cost view.

Define an efficiency frontier with:

- Fixed 4/64.
- Adaptive policy at approximately 100% baseline CPU.
- Adaptive policy at approximately 90% baseline CPU.
- Adaptive policy at approximately 80% baseline CPU.

Select policy parameters using train2k only.

The efficiency-oriented acceptance rule is:

- At least 10% measured first-stage CPU reduction.
- No individual evaluation-set quality loss greater than .005.
- No judge-depth change.
- Complete projected cost reduction or meaningful improvement in the existing robustness sensitivities.

Report all prespecified operating points.

Do not select whichever point happens to score best on the test sets and present it as a prospectively chosen result.

==================================================
13. REASSESS THE ATTRIBUTION OF E13g'S GAINS
==================================================

The existing results appear to establish:

1. MiniLM provides most of the overall passage-ranking improvement over FINAL.

2. Query-conditioned evidence selection helps the document-length transfer problem.

3. Context coding makes the representation economically feasible.

4. The routing infrastructure remains responsible for substantial approximation losses.

Keep those contributions separate.

In particular, only a very small fraction of MS MARCO passage candidates exceed 192 tokens.

Therefore, unchanged passage scores between W192 and E13g are expected.

They do not independently establish that evidence selection is a strong passage-ranking innovation.

The document-layout test is the relevant evidence for that mechanism.

Also, E13g followed several earlier evaluations on the same document test sets.

Preserve the individual preregistrations, but acknowledge that the research sequence involves adaptive reuse of known benchmarks.

A newly committed prediction after earlier related results is still prospective for that measurement, but the repeated use of the same test queries limits independent confirmation.

Do not describe E13g as a statistically established universal solution.

==================================================
14. COST MODEL — REQUIRED FOUR-WAY COMPARISON
==================================================

After completing the applicable experiments, calculate at least these four architectures:

A. Existing E13g.

B. E13g plus optimized judge serving.

C. E13g plus reduced storage, if achieved.

D. E13g plus optimized judge, reduced storage and adaptive routing, if independently validated.

Include measured and projected inputs separately.

For each architecture report:

- Index bytes/page.
- Evidence bytes/page.
- Index server count.
- Judge GPU count.
- Usable RAM.
- Query CPU.
- Router CPU.
- Coordinator CPU.
- Disk bandwidth.
- Disk IOPS.
- Judge throughput.
- GPU queue p99.
- Average and peak capacity.
- One-GPU-down capability.
- Monthly cost at 50 q/s.
- Monthly cost at 100 q/s.
- Maximum average q/s below $30,000.

Report at least these scenarios:

1. Existing nominal assumptions.

2. 30% cache hit rate.

3. Lower SMT gain.

4. 90% usable RAM.

5. Conservative GPU transfer.

6. One judge GPU unavailable.

7. Bursty twice-average peak traffic.

8. The existing preregistered robustness combination.

Do not replace the frozen robustness rule.

Report independent sensitivities and a combined stress scenario separately.

Identify which resource is binding in every case.

==================================================
15. RESEARCH PRIORITIES AND STOPPING RULE
==================================================

Proceed in the following order:

First:
Inspect artifact expiry and perform any justified final artifact-dependent validation.

Second:
Preregister E16 and begin GPU profiling.

Third:
Calculate the complete six-, seven-, eight- and nine-GPU performance requirements.

Fourth:
Implement and benchmark the quality-preserving judge optimizations.

Fifth:
While GPU work runs, complete the 44-server storage feasibility calculation and component-level byte audit.

Sixth:
Implement the most promising inexpensive compression prototype if the economic calculation supports it.

Seventh:
Complete the queue simulations and consistent fleet re-pricing.

Eighth:
Proceed to the E15 train2k adaptive-routing opportunity and policy experiments.

Ninth:
Complete the relevant tests, cost tables, prediction ledger and documentation.

You have authorization to proceed through these stages without requesting another routine decision.

If one branch fails, publish the failure and continue the other independent branches.

Do not begin unrelated new research projects.

Do not rebuild the entire web corpus unless the smaller feasibility experiments justify the cost and required measurements.

==================================================
16. OPERATING CONSTRAINTS
==================================================

Retain all existing project constraints.

- Zero paid infrastructure.
- No paid APIs.
- No rented GPU.
- No Colab intervention.
- No full v2 corpus download to the laptop.
- Maximum approximately 10 GB of new active local data.
- Preserve safe free space on D:.
- Respect the WSL memory limit.
- One GPU-intensive experiment at a time.
- No simultaneous competing timing experiments.
- No changes to frozen historical predictions.
- No delete or overwrite of irreplaceable experiment evidence.
- No force pushes.
- No parallel agents committing in one checkout.

Use the existing authorized Git workflow.

Commit predictions and acceptance rules before evaluation.

Keep the prediction ledger accurate.

Distinguish measurements from projections, diagnostics and hypothetical lower bounds.

==================================================
17. FINAL REPORT REQUEST
==================================================

After completing the authorized work, report:

1. Which judge optimization actually improved throughput.

2. Original versus optimized effective pairs/s.

3. Original versus optimized p99 latency.

4. Whether seven GPUs can now satisfy the existing judge robustness requirement.

5. Whether six GPUs are sufficient in any supported robust scenario.

6. Whether 44 index servers are physically feasible.

7. Exact storage reduction achieved.

8. Exact remaining monthly budget margin.

9. Whether adaptive routing improves quality at matched CPU.

10. Whether adaptive routing reduces CPU at matched quality.

11. Updated own-ranker approximation gaps.

12. Updated complete nominal and robust infrastructure costs.

13. Updated prediction ledger.

14. Remaining technical and scientific limitations.

15. Latest commit, workflow IDs, tests and reproduction commands.

16. Your recommendation for the highest-value remaining research direction.

Do not overstate success.

If E13g becomes robust only in the current measured cost view but fails the historical frozen sensitivity, report that distinction.

If the project remains nominally under budget but fails the robustness conditions, say so plainly.

==================================================
FINAL DECISION
==================================================

Start faster judge serving now.

That is the primary authorized experiment.

Also investigate the inexpensive 44-server storage feasibility calculation in parallel.

Then proceed to adaptive routing.

Do not wait for another decision from me between these authorized stages.

The expiring Stage 5 indexes should influence scheduling only when a genuinely useful experiment requires them.

They should not determine the scientific direction of the project.

Our objective now is to move from:

"E13g is projected to cost $29,525/month under nominal assumptions."

Towards:

"E13g or its validated successor remains below $30,000/month under explicitly tested operational stress conditions, with reproducible relevance measurements and fully accounted infrastructure costs."

Achieving that would substantially strengthen the project's central engineering contribution.

Proceed.
