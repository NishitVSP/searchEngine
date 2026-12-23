# Astra's research decisions and next autonomous directive (received 23 Dec 2026, verbatim)

Status: authorized; the owner is away. Work proceeds in the execution order of section 13 without further decisions.

---

1# ASTRA — RESEARCH DECISIONS AND NEXT AUTONOMOUS DIRECTIVE

23 December 2026

I have reviewed DECISION-REPORT.md, E17.md sections 7a and 8, E18.md, E19.md, LEDGER.md, CAPACITY.md, the E16 queue implementation, the E19 policy implementation and the current capacity-frontier code.

I also checked the public GitHub workflow and artifact metadata.

At the time of review:

- Run 51325378523 (E17c, budget 24) completed successfully. Inspect its scientific results before declaring its experimental verdict.
- Run 51327855484 (merged 105M E17 timing) was still running.
- The earliest Stage 5 partition artifact expires on 25 December 2026 at 11:48:03 UTC, approximately 5:18 PM IST.

The decisions below are authorized.

Continue autonomously without waiting for another routine confirmation.

## 0. EXECUTIVE DECISIONS

**Q1 — E17 pricing**

CONFIRM the preregistered merged-index rule, subject to the existing validity checks.

**Q2 — Governing cost view**

Choose option C. Both cost views must pass for the strongest headline claim.

**Q3 — Quality target**

Adopt own-ranker parity as the primary approximation-quality requirement. Retain exhaustive BM25 non-inferiority as a separate deployment milestone.

**Q4 — Last judge GPU**

Authorize E20 immediately. Measure physical coordinator separation first, then evaluate cross-query scheduling if necessary. Preserve the original frozen queue verdict.

**Q5 — E17 disk optimization**

Wait for the merged-index measurements before committing to a full implementation. Begin preparatory analysis now.

**Q6 — Clean v2 confirmation**

YES. Freeze E's existing policy and validate it on 138M passages without retraining on v2 judgments.

**Q7 — Expiring artifacts**

The highest priority is measuring E's actual routing workload on the merged 105M index under the correct RAM cap.

The coordinator experiment does not inherently require those expiring artifacts.

E18 remains retired.

E remains the preferred quality configuration under its original memory-resident accounting.

D is the preferred current efficiency configuration.

Neither is yet a fully accepted production architecture under every requirement.

## 1. IMPORTANT INTERPRETATION OF THE LATEST RESULTS

The E19 result is the strongest quality improvement achieved so far in this project.

Configuration E:

- Dev MRR@10: 0.3575.
- DL19 nDCG@10: 0.7165.
- DL20 nDCG@10: 0.6936.

Against configuration C:

- Dev: +0.064.
- DL19: +0.072.
- DL20: +0.100.

The confidence intervals support a genuine improvement over C.

The important remaining problem is that the original CPU acceptance was established using the memory-resident E17 ratio.

The new RAM-constrained evidence changes the deployment interpretation.

Distinguish these claims carefully:

1. E19 achieved substantial relevance improvements.
2. E19 passed its original acceptance calculation under the stated memory-resident assumptions.
3. Whether E19 fits the actual production CPU, memory and disk allowance remains unresolved.

Do not erase the successful quality result if the production economics fail.

Do not claim production affordability solely because the earlier acceptance calculation passed.

## 2. Q1 — E17 PRICING AND ACCEPTANCE

Confirm the rule in E17.md section 8.

Define:

    r105 =
        capped shallow m=16 CPU at budget 4
        divided by capped B0 CPU at budget 4.

The primary E17 deployment multiplier becomes:

    r_priced = r105 + 0.024.

The repair allowance is 2.4% of B0 work, so this is an additive allowance.

Do not accidentally calculate:

    r105 × 1.024

unless the original implementation explicitly defines a different quantity and documents that distinction.

Keep the following separate:

- 0.522: memory-resident experimental result.
- 0.717: capped 5.25M-partition experimental result.
- r_priced: merged production-shard estimate under the frozen pricing rule.

The 0.717 value should remain a conservative sensitivity based on a differently partitioned workload.

Do not describe it as a mathematically established upper bound.

### 2.1 Repair allowance qualification

There is an important mathematical distinction.

The fraction of shards requiring repair is not automatically the fraction of CPU work consumed by repairs.

If up to 4.2% of shards require repair, those shards could be disproportionately expensive.

Therefore report:

- Fraction of shard-queries repaired.
- Fraction of ranges repaired.
- Actual repair CPU divided by B0 CPU.
- Actual repair disk bytes divided by B0 disk bytes.
- Mean cost of repaired shard-queries relative to ordinary shard-queries.

Preserve the preregistered 2.4% allowance.

Additionally report sensitivities of:

- 0%.
- 2.4%.
- 4.2%.
- 8.4%.
- 12.6%.

These are robustness scenarios.

Do not replace the original frozen calculation retrospectively.

### 2.2 Item 6 — Disk acceptance

Apply the existing rule exactly.

At merged production size, both preregistered J3 ratios must be at most 1.00 for item 6 to pass.

If either exceeds 1.00, record the failure.

Separately report whether the additional I/O is economically binding.

A 1% disk-read increase can fail a strict experimental gate while leaving a useful CPU improvement.

Those conclusions can coexist.

When estimating complete production capacity, also include repair I/O. The single merged-shard run cannot directly establish multi-shard repair overhead.

### 2.3 Exactness

Inspect the completed E17c budget-24 results.

Verify:

- Exact candidate identity against the canonical tie-complete reference.
- Exact scores.
- Correct treatment of score ties.
- No unaccounted omitted ranges.
- Repair behavior.
- CPU and I/O behavior.

The original B0 route-order tie discrepancy must remain disclosed.

If E17's canonical tie order differs from the historical B0 result at the rank-160 boundary, rerank the affected candidate pools before claiming identical final rankings.

Exact BM25 score equivalence alone does not guarantee identical neural reranking when tied documents differ.

## 3. Q2 — BOTH COST VIEWS GOVERN THE HEADLINE

My decision is option C.

For the strongest project headline, a configuration must satisfy the applicable constraints in both cost views.

Keep:

**View A.** The original frozen calibration and pricing interpretation.

**View B.** The updated measurement-driven interpretation.

Do not average the two.

Do not select whichever happens to be cheaper.

Publish both and calculate a third derived value:

    Conservative two-view cost = max(cost_A, cost_B).

The conservative supported throughput is:

    QPS_both = min(QPS_A, QPS_B).

Where the views require different resources, verify a common physically feasible fleet that satisfies both. Taking the maximum of two scalar bills is insufficient if their required hardware compositions differ.

A shared deployment configuration must satisfy the constraints simultaneously.

### 3.1 Correct the current wording

E does not currently pass the $30,000 requirement under the original primary queue reading.

$30,127 is above $30,000 even when the index fleet remains storage-bound.

The correct wording is:

> Configuration E can remain storage-bound in the measurement-driven cost view, but its complete $30,127/month projection exceeds the budget by $127 under the original queue reading.

An index-compute pass and a complete infrastructure-budget pass are different things.

### 3.2 Correct capacity reporting below 25 q/s

I inspected python/capacity_frontier.py.

The current grid starts at 25 q/s.

When no grid point passes, max_qps returns 0.0.

That establishes that no evaluated operating point at or above 25 q/s passed.

It does not establish that the maximum supported traffic is mathematically zero.

Fix the reporting.

Either:

- Search below 25 q/s.
- Or report "<25 q/s" or "No feasible evaluated point at or above 25 q/s."

If static infrastructure cost already exceeds the budget before serving any queries, explicitly demonstrate that calculation before reporting zero.

Preserve historical tables and record the correction.

### 3.3 Audit the measurement-driven RAM calculation

I also inspected python/v7_cost.py and capacity_frontier.py.

The current implementation appears to adjust the minimum supported RAM threshold through:

    ram_floor_bpp = 26.50 / ram_use

while some V7 timing and disk interpolation still uses:

    bpp = S × 128 GB / (2 × pages).

Verify whether the usable-RAM fraction is applied consistently to the actual interpolation point.

The physical effective budget should be:

    effective_bpp =
        servers × RAM_per_server × usable_fraction
        / (replicas × pages).

For 46 servers:

- 100% usable: 29.44 B/page.
- 95% usable: 27.968 B/page.
- 90% usable: 26.496 B/page.

If the timing function is evaluated at the full physical 29.44 B/page despite a 90% usable-RAM scenario, correct the sensitivity calculation.

Also distinguish 26.496 actual bytes/page from a rounded 26.50 threshold.

Do not manufacture a two-server increase solely from rounding a measured memory boundary.

Use exact cap bytes from the experiment where available.

Retain historical frozen calculations separately.

If the result changes, publish the reason.

## 4. Q3 — THE OWNER'S QUALITY REQUIREMENT

Treat own-ranker parity as the primary approximation-quality target.

The purpose is to measure how much relevance is lost through approximate retrieval.

The secondary deployment milestone remains:

    Routed engine ≥ exhaustive BM25 − 0.010.

Report both.

For E19, the whole-index references are:

- Dev: 0.37365.
- DL19: 0.74182.
- DL20: 0.69627.

The approximate lower acceptance boundaries are:

- Dev ≥ 0.36365.
- DL19 ≥ 0.73182.
- DL20 ≥ 0.68627.

Configuration E currently achieves:

- Dev: 0.3575.
- DL19: 0.7165.
- DL20: 0.6936.

Additional relevance required, approximately:

- Dev: +0.00615.
- DL19: +0.01532.
- DL20: already within the tolerance.

Use unrounded figures for the official verdict.

If applying the owner's literal symmetric absolute-difference criterion, also report upper-bound deviations separately.

Do not punish improvements in the separate one-sided non-inferiority comparison.

My conclusion:

Yes, pursue own-ranker parity further.

However, first determine what additional routing budget is economically affordable.

Do not immediately promote 32 or 48 ranges into production.

## 5. IMMEDIATE ARTIFACT-DEPENDENT EXPERIMENT — E19B

This is the first new experiment to launch.

Suggested name:

**E19b — Production-capped routing quality frontier.**

The current merged-index E17 workflow measures fixed budgets 4 and 16.

Configuration E has a mean budget of 20.9, and approximately 70% of dev queries use 24 ranges.

Consequently, budget 4 alone cannot establish E's deployment cost.

We need direct evidence for the actual policy.

### 5.1 Priority order for the expiring artifacts

**Priority 1**

Measure the actual frozen E policy on the merged 104.9M-page index under production RAM.

**Priority 2**

Measure D, F and fixed 24 using matched conditions.

**Priority 3**

Measure fixed 32 and 48 as quality-reinvestment feasibility points.

**Priority 4**

Run the inexpensive I/O-aware pilot if the merged E17 result justifies it.

E20 coordinator timing and v2 quality transfer do not need these Stage 5 artifacts.

Start the E19b preparation immediately.

The earliest Stage 5 partition artifact expires at 11:48:03 UTC on 25 December.

The relevant artifacts must be downloaded successfully before expiration.

Starting a workflow before expiry is insufficient if its artifact-download step happens afterwards.

Verify artifact availability before dispatch.

Avoid spending the entire remaining window on optional experiments.

### 5.2 Implementation

Reuse:

- .github/workflows/e17io105.yml
- python/e15.py
- python/e19.py
- runs/phase19-e19/policies-e19.json
- policy-e19-quality.lgb
- policy-e19-cpu.lgb

Prefer a new workflow and script:

- .github/workflows/e19b.yml
- python/e19b.py
- scripts/e19b.sh

Preserve the existing E17 workflow unchanged.

Reconstruct the same merged 104.9M index.

Use the same 64-range definition.

Generate the frozen router's features and predictions on that index.

Apply the frozen E19 policy without refitting.

**IMPORTANT**

python/e15.py's features_of currently defaults n_docs to 8,841,823.

For production transfer, pass the actual shard document count explicitly.

Use the actual local term document frequencies.

Do not silently calculate web-shard IDF using the v1 passage corpus size.

Preserve the frozen feature definitions, including the existing rare-term threshold, for the primary transfer experiment.

Any feature normalization changes belong in a separate experiment.

### 5.3 Exact frozen-policy implementation

Use the existing code wherever possible.

A reference implementation of the frozen choice is:

```python
from pathlib import Path
import json

import lightgbm as lgb
import numpy as np

import e15 as E15


def load_e19_policy(directory):
    root = Path(directory)

    spec = json.loads(
        (root / "policies-e19.json").read_text()
    )

    budgets = np.asarray(spec["budgets"], dtype=np.int32)
    ratios = np.asarray(
        [spec["r"][str(int(b))] for b in budgets],
        dtype=np.float64,
    )

    return {
        "budgets": budgets,
        "ratios": ratios,
        "lambda": float(spec["E"]["lambda"]),
        "quality": lgb.Booster(
            model_file=str(root / "policy-e19-quality.lgb")
        ),
        "cpu": lgb.Booster(
            model_file=str(root / "policy-e19-cpu.lgb")
        ),
        "features": spec["E"]["features"],
    }


def choose_frozen_budget(policy, features):
    if list(E15.FEATS) != policy["features"]:
        raise ValueError("Frozen feature schema changed")

    budgets = policy["budgets"]

    X = np.asarray(
        [
            E15.xrow(features, int(b))
            for b in budgets
        ],
        dtype=np.float64,
    )

    quality = policy["quality"].predict(X)
    cpu = policy["cpu"].predict(X)

    utility = (
        quality
        - policy["lambda"]
        * cpu
        * policy["ratios"]
    )

    selected = int(np.argmax(utility))

    return {
        "budget": int(budgets[selected]),
        "quality_prediction": float(quality[selected]),
        "cpu_prediction": float(cpu[selected]),
        "utility": float(utility[selected]),
    }
```

For the transfer evaluation, preserve the original stored ratios inside the frozen decision policy.

Use the newly measured ratios for deployment pricing.

Do not change E's decisions by silently replacing its internal ratios.

A policy retrained or recalibrated with production costs must receive a new experiment name.

### 5.4 Required benchmark configurations

Evaluate, subject to runner time:

1. Fixed 4, B0.
2. Fixed 4, E17 m=16.
3. Fixed 16, B0.
4. Fixed 16, E17 m=16.
5. Fixed 24, B0.
6. Fixed 24, E17 m=16.
7. Frozen E15 policy D, E17 m=16.
8. Frozen E19 policy E, E17 m=16.
9. Frozen E19 policy E, B0.
10. Fixed 32 and 48 as optional diagnostic points.

If runtime is limited, prioritize 1, 5, 6, 7, 8 and 9.

For variable-budget policies, add support for a per-query budget file or incorporate the frozen budget in the existing route file.

Avoid grouping all budget-24 queries together when that changes memory locality unrealistically.

Replay the original query order.

Use disjoint warm-up and evaluation queries.

Apply the same production cap.

Measure:

- CPU user and system time.
- Wall time.
- Blocks read.
- Physical bytes read.
- IOPS.
- Memory pressure.
- p50, p95 and p99.
- Per-query route budget.
- Total number of scored candidates.
- Live router-feature cost.
- Budget-policy inference cost.

Charge policy inference once at its actual execution level.

If policy decisions are evaluated once per logical shard, include that complete cost.

### 5.5 E19b predictions

Preregister before execution.

Suggested predictions:

- Frozen policy E mean budget on the web timing workload: 15–24.
- Web budget-24 B0 CPU / budget-4 B0 CPU: 1.8–2.8×.
- Capped E17 m=16 CPU ratio at budget 24: 0.45–0.80× B0 at the same budget.
- Frozen E total first-stage CPU relative to fixed-4 B0: 0.95–1.65×.
- Frozen E physical disk read volume relative to fixed-4 B0: 1.5–4.5×.

These are speculative predictions.

Report all misses.

### 5.6 CPU acceptance ceiling

Keep E19's original quality acceptance threshold:

    CPU ≤ 1.05× A.

For deployment, enforce the actual fleet ceiling as well.

Under the original view-A inputs:

    46 × 16 × 1.31 × 0.5
    / (0.322 × 0.526 × 0.911 × 100 × 30)
    ≈ 1.04145.

Thus the approximate 46-server deployment ceiling is 1.04145× the original fixed-4 W reference at the nominal load, before any separately charged additions.

With E's currently reported B0 multiplier of 2.03:

Required priced E17 multiplier:

    1.04145 / 2.03 ≈ 0.513.

Subtracting the 0.024 repair allowance:

The shallow ratio would need to be approximately 0.489 or lower under that simplified relationship.

For E19's original 1.05 acceptance:

    1.05 / 2.03 − 0.024 ≈ 0.493.

These are diagnostic thresholds based on the existing multiplier.

Directly measured per-policy production CPU takes precedence in the current measurement view.

Do not multiply a single average E17 ratio by an unrelated average routing cost when direct per-query measurements are available.

Use:

    sum over queries of actual policy CPU
    / sum over queries of fixed-4 B0 CPU.

For the new production experiment, report whether E satisfies:

- Original research CPU allowance.
- Nominal 46-server deployment allowance.
- 30% cache sensitivity.
- SMT 1.15 sensitivity.
- Physical disk-bandwidth constraints.

## 6. Q4 — E20 COORDINATOR SEPARATION

**APPROVED IMMEDIATELY.**

This is the fastest credible opportunity to remove the final $127 budget excess.

However, the original E16 queue result must remain frozen.

We are authorizing an architectural implementation change and prospective validation.

We are not changing the interpretation of a failed historical experiment.

Name:

**E20 — Asynchronous coordinator preparation and GPU serving.**

### 6.1 Current problem

The existing E16 primary queue calculation includes:

- 0.79 ms of host assembly.
- 2.64 ms of evidence decoding.
- 2.91 ms of evidence selection.

Combined:

6.34 ms per GPU-worker request in addition to GPU execution.

The coordinator reading includes:

- 0.79 ms on the GPU worker.
- 5.55 ms separately on the coordinator.

The current frozen seven-GPU p99 is approximately:

276 ms under the original architecture.

The secondary coordinator model predicts:

208 ms.

The target is strictly below 250 ms.

This is a credible opportunity.

But placing 5.55 ms into a constant latency term does not capture coordinator contention, serialization, queueing and scheduling.

Measure those costs.

### 6.2 Actual implementation

Use separate processes.

**Process A — coordinator**

Responsibilities:

- Receive query and global candidate IDs.
- Retrieve compressed candidate payloads or receive them from simulated shard owners.
- Decode the 240-token representation.
- Perform E13g evidence selection.
- Construct the selected token sequences.
- Serialize the bounded request.
- Submit it to the judge worker.
- Receive scores.
- Restore candidate order.
- Apply final ranking.

**Process B — judge worker**

Responsibilities:

- Receive the prepared request.
- Validate its dimensions.
- Create or populate the reusable tensor buffers.
- Transfer to GPU where applicable.
- Execute E16 optimized inference.
- Return 160 scores.

Do not run Huffman decoding or evidence selection on the GPU worker in this experimental architecture.

Measure separate CPU process costs.

For the CPU-only GitHub runner:

- Implement the real coordinator path.
- Use a separate process receiving and validating the actual serialized payload.
- Measure transport and coordinator timing.
- Use the GPU service-time distributions separately in simulation.

For the laptop:

- If WSL is stable under the bounded workload, evaluate an actual small coordinator-to-GPU integration test.
- Avoid heavy sustained memory use.
- Do not repeat large GPU experiments unnecessarily.
- Use existing WEB request files.

A CPU runner cannot physically establish GEX45 judge performance.

Loopback timing establishes process separation and local serialization cost.

It does not establish inter-server network latency.

### 6.3 Suggested binary protocol

Avoid JSON serialization for the timed serving path.

Use an explicit versioned binary request format.

Example:

- Magic bytes: 4.
- Version: uint16.
- Candidate count: uint16.
- Request ID: uint64.
- Query token count: uint16.
- Selected token count per candidate: uint16.
- Candidate external IDs: uint64.
- Query token IDs: uint16.
- Selected document token IDs: uint16.
- Optional bounded flags.

Maximum document token payload:

    160 × 192 × 2 = 61,440 bytes.

Candidate IDs:

    160 × 8 = 1,280 bytes.

Lengths:

    160 × 2 = 320 bytes.

Total approximately 63 KB before framing.

At 60 uncached queries/s:

Approximately 3.8 MB/s.

This is payload throughput, excluding network and protocol overhead.

At a raw 1 Gbit/s link, serializing approximately 63 KB takes at least:

    63,000 × 8 / 1,000,000,000 ≈ 0.504 ms.

Measure the real loopback cost and separately model realistic remote transport.

Verify the tokenizer vocabulary fits uint16.

Use an explicit endianness.

Version the protocol.

Reject malformed lengths, oversized frames, incorrect candidate counts and truncated messages.

### 6.4 Realistic coordinator queue model

The existing capacity_frontier.py currently uses e10_queue.py with a deterministic service time and three seeds.

The E16 experiment uses measured service distributions and five seeds.

These are different queue models.

They must be reconciled.

For E20, use E16's measured-distribution approach as the primary serving model.

Retain the deterministic frontier as a historical comparison.

Implement a two-stage queue model.

Reference Python implementation:

```python
import heapq
import numpy as np

from e16_queue import arrivals, summarize, SECONDS


def dispatch(arrival_times, service_ms, workers):
    if workers < 1:
        raise ValueError("Need a positive worker count")

    arrival_times = np.asarray(
        arrival_times, dtype=np.float64
    )
    service_ms = np.asarray(
        service_ms, dtype=np.float64
    )

    if len(arrival_times) != len(service_ms):
        raise ValueError("Trace lengths differ")

    if np.any(service_ms < 0):
        raise ValueError("Negative service time")

    free = [(0.0, i) for i in range(workers)]
    heapq.heapify(free)

    starts = np.empty(len(arrival_times))
    done = np.empty(len(arrival_times))

    order = np.argsort(arrival_times, kind="stable")

    for i in order:
        available, worker = heapq.heappop(free)

        start = max(
            float(arrival_times[i]),
            available,
        )

        finish = start + service_ms[i] / 1000.0

        starts[i] = start
        done[i] = finish

        heapq.heappush(free, (finish, worker))

    return starts, done


def simulate_e20(
    rate,
    coord_ms,
    gpu_ms,
    network_out_ms,
    network_back_ms,
    host_gpu_ms,
    coordinator_workers,
    active_gpus,
    bursty=True,
    seed=7,
):
    rng = np.random.default_rng(seed)

    t = arrivals(rate, bursty, rng)
    n = len(t)

    if n < 100:
        raise ValueError("Insufficient simulated requests")

    coord = rng.choice(coord_ms, size=n)

    # Use GPU-only service distributions here.
    # Do not add host work already included in gpu_ms.
    gpu = rng.choice(gpu_ms, size=n) + host_gpu_ms

    outbound = rng.choice(network_out_ms, size=n)
    inbound = rng.choice(network_back_ms, size=n)

    c_start, c_done = dispatch(
        t,
        coord,
        coordinator_workers,
    )

    gpu_ready = c_done + outbound / 1000.0

    g_start, g_done = dispatch(
        gpu_ready,
        gpu,
        active_gpus,
    )

    final = g_done + inbound / 1000.0

    result = summarize(
        t,
        final,
        float(np.sum(gpu)) / 1000.0,
        active_gpus,
    )

    result["rho_coord"] = float(
        rate * np.mean(coord)
        / 1000.0
        / coordinator_workers
    )

    result["rho_gpu"] = float(
        rate * np.mean(gpu)
        / 1000.0
        / active_gpus
    )

    result["coord_wait_p99_ms"] = float(
        np.percentile((c_start - t) * 1000.0, 99)
    )

    result["gpu_wait_p99_ms"] = float(
        np.percentile(
            (g_start - gpu_ready) * 1000.0,
            99,
        )
    )

    result["passes"] = bool(
        result["stable"]
        and result["rho_coord"] < 1
        and result["rho_gpu"] < 1
        and result["p99"] < 250
    )

    return result
```

Adapt this reference to the actual service distributions.

Important:

- Retain correlation between CPU and GPU costs for the same request where matched traces exist.
- Sample correlated request tuples when possible.
- Include coordinator contention from other billed responsibilities.
- Include serialization and transfer exactly once.
- Do not double-count host assembly.
- Include result processing.
- Use the actual number of available coordinator workers.
- Model bounded queues and record drops.
- Preserve the original bursty arrival process.
- Use the original five E16 seeds.
- Use 1,800-second simulation cells.
- Report every seed and the worst-seed p99.

If a public-facing end-to-end latency claim is made, include lexical retrieval, distributed merging and prefix gathering too.

The existing 250 ms judge gate remains a judge-stage gate unless its preregistration specifies a wider scope.

### 6.5 E20 predictions

Commit before measuring:

- Coordinator preparation median: 3–10 ms per request.
- Coordinator preparation p99: 6–25 ms.
- Additional local binary transport and framing p99: 0.1–3 ms.
- Projected seven-GPU p99 at cache 40%, full speedup transfer, one GPU unavailable, bursty peak: 195–249 ms.
- Projected eight-GPU p99 under the same conditions: 125–190 ms.
- Predicted required GPUs: Seven under the nominal coordinator architecture. Eight or more under 30% cache or incomplete optimization transfer.
- Additional persistent bytes/page: 0.
- Ranking changes: 0 for identical prepared token sequences and backend.

### 6.6 E20 acceptance

Require:

1. The separate coordinator and judge-worker processes operate successfully.
2. Exact selected token identity against the Rust E13g reference.
3. No ranking regression.
4. All measured preparation, transport and queue costs are included.
5. At 50 average q/s and 40% cache, seven billed GPUs with one unavailable pass:
   - Bursty 2× design peak.
   - Queue stability.
   - Offered utilization below 1.
   - Every seed p99 strictly below 250 ms.
6. Complete infrastructure price below $30,000 in both applicable cost views.
7. No hidden additional coordinator server requirement.

If all pass, E20 becomes the primary architecture for future deployment projections.

The likely economic result is approximately $29,826/month with 46 index servers and seven judge GPUs.

The historical E16 primary result remains $30,127.

Do not describe this as retroactively passing E16.

If no-transfer or 30%-cache scenarios still fail, describe E20 as nominally feasible and insufficiently robust.

## 7. Q4 FALLBACK — E20B CROSS-QUERY BATCHING

Only start if E20 misses its target or has insufficient capacity margin.

The existing E16 architecture 2 distributes microbatches from one request across GPUs.

Cross-query batching is a separate experiment.

Use measured service times for microbatches of different sizes.

Evaluate microbatch sizes:

16, 32, 64 and 80 candidates.

Allow a single GPU batch to contain candidates from multiple requests.

Use bounded batching waits:

- 0 ms.
- 0.25 ms.
- 0.5 ms.
- 1 ms.
- 2 ms.

Select batching parameters on calibration traces only.

Do not choose the best policy after examining final evaluation traces.

Implement:

- Arrival timestamps.
- Per-request outstanding candidate counts.
- Oldest-request-first dispatch.
- Maximum allowed waiting time.
- Completion barrier.
- Correct candidate-to-request mapping.
- Admission control.
- Queue length limits.

A request completes only after every required candidate score returns.

Track:

- Batch fill rate.
- GPU utilization.
- Waiting time.
- p99 request completion.
- Long-request interference.
- Throughput.
- Fairness.

Predictions:

- Effective throughput improvement: 0–20%.
- p99 improvement: −10% to +25%.
- Required GPU reduction: 0–1 GPU.

Acceptance:

Preserve exact candidate depth and quality, and either remove a required GPU or improve sustainable QPS by at least 5% without violating the existing latency requirement.

If batching does not help, stop.

Do not undertake INT8 deployment work unless both E20 and E20b fail and the measured performance profile identifies tensor compute as the remaining bottleneck.

E18 stays retired.

## 8. Q5 — I/O-AWARE E17

Wait for the merged 105M result before authorizing the full 10–20-hour implementation.

In the meantime, prepare the implementation plan and inspect the existing postings layout.

Decision rule:

If merged E17 disk-read ratio is below 0.95 and I/O is comfortably nonbinding:

Defer the specialized layout.

If the ratio is between 0.95 and 1.00:

Run a small low-risk pilot first.

If it exceeds 1.00:

Record the frozen item-6 failure and prioritize the pilot, subject to measured economic importance.

If any configuration's disk bandwidth, IOPS or page-fault latency prevents the target fleet from operating, this work becomes a high priority even when the relative ratio is below 0.95.

### 8.1 Important implementation principle

A score upper bound only saves physical disk traffic if evaluating that bound does not already require fetching the payload it is supposed to skip.

Use a two-level structure:

**Level 1**

Small resident or separately accessible block metadata.

**Level 2**

Compressed posting payload.

Suggested metadata:

```rust
#[repr(C)]
pub struct PostingBlockMeta {
    pub last_docid: u32,
    pub payload_offset: u64,
    pub payload_len: u32,
    pub max_impact: u8,
}
```

This is a semantic reference, not a required 24-byte on-disk representation.

Use compact arrays, delta offsets or a structure-of-arrays layout where appropriate.

Measure actual padding and accounting.

Do not add redundant fields already available in the existing format.

The query loop should logically execute:

```text
read compact metadata

compute admissible block upper bound

if upper bound cannot beat the shallow threshold:
    record the E17 omission certificate
    advance without touching the payload

otherwise:
    fetch and decode the necessary payload
```

For multiple query terms, the upper bound must account for every applicable contribution.

One posting list's block maximum alone is generally insufficient to skip an entire document interval in a disjunctive query.

Preserve all existing exactness requirements.

### 8.2 Do not align every 128-posting block to 4 KiB

That could dramatically increase index size.

Instead investigate:

- Packing multiple posting blocks into a page.
- Separate metadata and payload streams.
- Page-level or small-superblock upper bounds.
- Selective MADV_RANDOM.
- Explicit bounded reads.
- Grouping physically adjacent required blocks before reading.

Benchmark the existing layout before introducing another persistent index format.

The objective is reducing physical page fetches.

A reduction in decoded posting counts alone is insufficient.

### 8.3 Pilot

Use a small representative index or one retained partition.

Compare:

- A. Existing E17.
- B. Existing E17 with random-access advice on the affected payload files.
- C. Metadata-first selective payload reads.
- D. Small page-group upper bounds if needed.

Measure:

- Exact candidate agreement.
- CPU.
- Payload bytes.
- Physical disk bytes.
- Read operations.
- Major faults.
- Readahead.
- Memory pressure.
- Tail latency.
- Added bytes/page.

Preregister:

- Physical read reduction: 5–35%.
- CPU change: −15% to +15%.
- Persistent storage overhead: 0–5 bytes/page for the initial pilot.

Proceed to the full 105M validation only if:

- Exactness holds.
- At least 10% physical read reduction is observed, or a directly binding I/O constraint is eliminated.
- No more than 5% CPU regression.
- No material p99 regression.
- The complete index still fits its intended fleet.

If the artifacts expire, rebuild only when the pilot justifies the cost.

## 9. Q6 — E19 V2 TRANSFER IS APPROVED

This is mandatory for confirming the new quality configuration.

Run the 138M endpoint first.

Do not tune on DL21 or DL22.

Use:

- The existing 14-shard corpus partition.
- The existing shard-local scoring conventions.
- Identical graph-bisection and index settings.
- Frozen E15 router.
- Frozen E19 LightGBM policy files.
- Frozen lambda.
- Frozen policy-internal ratios.
- Actual local document count for applicable IDF features.
- The existing MiniLM judge and E13g evidence-selection procedure.

Compare:

- A. Fixed 4.
- D. E15 adaptive policy.
- E. E19 adaptive policy.
- F. Fixed 16.
- G. Fixed 24.
- H. Whole-index E13g.

Use exact local top-160 merging for the primary relevance comparison if E17 transfer would add unnecessary implementation complexity.

Then independently verify that E17 reproduces the canonical merged lexical candidates on the required configuration.

Do not attribute relevance improvements to E17 itself.

Its role is to reduce the cost of evaluating a chosen routing policy.

### 9.1 Efficient evaluation

Produce local candidates for each required routing configuration.

Merge globally before judging.

Deduplicate the union of query-document pairs across configurations.

Judge each unique pair only once where its exact token input is identical.

Use existing logits when the model revision, evidence tokens, truncation, candidate ID and query text are verified.

The upper bound before reuse for six configurations and 129 queries is:

    6 × 129 × 160 = 123,840 judge pairs.

Use the existing runner-based text extraction pipeline.

Avoid downloading v2 to the laptop.

### 9.2 E19 v2 predictions

Pre-register before the new transfer run.

Approximate E19 quality predictions:

- DL21 nDCG@10: 0.620–0.665.
- DL22 nDCG@10: 0.455–0.510.

E minus fixed 4:

- DL21 +0.015 to +0.070.
- DL22 +0.015 to +0.075.

E minus D:

- DL21 −0.005 to +0.050.
- DL22 −0.005 to +0.060.

E's gap to its own whole-index reference:

- DL21 0.003–0.040.
- DL22 0.003–0.045.

These are uncertain forward predictions informed by the existing v1 and v2 results.

### 9.3 E19 v2 acceptance

Require:

- E exceeds fixed 4 by at least .010 on each set.
- E loses no more than .005 to D on either set.
- E exceeds FINAL by at least .010 on each set.
- The existing BM25 non-inferiority requirement passes.
- Report paired bootstrap intervals.
- Report the separate own-ranker parity result.

If E passes at 138M, finish the 3M and 10M ladder using the same frozen policy where economical.

Calculate:

- E minus exhaustive BM25.
- E minus FINAL.
- E minus D.
- E minus whole-index E13g.
- Recall@160.
- Oracle quality.
- Routing-budget distribution.
- CPU and I/O.

The earlier E19 test-score disclosure remains in the report.

The new frozen-policy comparison on v2 is prospective evidence, although historical v2 control results were previously observed.

Do not claim completely untouched evaluation data.

## 10. NEXT QUALITY RESEARCH — E21

Only begin this after the production CPU results establish the affordable operating region.

Name:

**E21 — Marginal utility routing under measured resource constraints.**

The purpose is to close the remaining quality gap more economically than applying 32 or 48 ranges to every query.

The previous policy chooses among 2, 4, 6, 8, 12, 16 and 24.

Approximately 70% of queries select 24.

That indicates that the policy may be constrained by its upper budget.

However, simply increasing the maximum does not guarantee the best quality per unit of work.

### 10.1 Candidate budgets

Use:

2, 4, 6, 8, 12, 16, 24, 32, 48, 64.

Start with training queries only.

Measure actual CPU and physical read volume for every budget that can be economically evaluated.

For each query q and budget b, construct:

- Q(q,b) = measured relevance utility.
- C(q,b) = measured CPU demand.
- D(q,b) = measured or calibrated physical disk demand.
- L(q,b) = measured latency.

The current E19 implementation uses a quality model and a CPU model.

Extend this to account for disk demand where reliable measurements exist.

Avoid using estimated disk features as if they were directly measured per-query values.

### 10.2 Multi-resource policy

Select the candidate budget by maximizing:

    Utility(q,b) =
        predicted_quality(q,b)
        − lambda_cpu × predicted_CPU(q,b)
        − lambda_disk × predicted_disk(q,b)
        − lambda_tail × predicted_tail_penalty(q,b).

The initial implementation should omit the tail model if there is insufficient independent training evidence.

Train only on train2k.

Use out-of-fold data generation.

Retain the existing deterministic seed 1515 split for comparability.

A suitable initial reference:

```python
import numpy as np


def select_policy(
    predicted_quality,
    predicted_cpu,
    predicted_disk,
    lambda_cpu,
    lambda_disk,
):
    quality = np.asarray(predicted_quality)
    cpu = np.asarray(predicted_cpu)
    disk = np.asarray(predicted_disk)

    if quality.shape != cpu.shape:
        raise ValueError("Quality/CPU shape mismatch")

    if quality.shape != disk.shape:
        raise ValueError("Quality/disk shape mismatch")

    utility = (
        quality
        - lambda_cpu * cpu
        - lambda_disk * disk
    )

    return np.argmax(utility, axis=1)


def policy_metrics(
    choices,
    observed_quality,
    observed_cpu,
    observed_disk,
):
    q = np.arange(len(choices))

    return {
        "quality": float(
            np.mean(observed_quality[q, choices])
        ),
        "cpu": float(
            np.mean(observed_cpu[q, choices])
        ),
        "disk": float(
            np.mean(observed_disk[q, choices])
        ),
        "cpu_p99": float(
            np.percentile(
                observed_cpu[q, choices], 99
            )
        ),
    }


def calibrate_policy(
    q_pred,
    c_pred,
    d_pred,
    q_obs,
    c_obs,
    d_obs,
    cpu_cap,
    disk_cap,
    cpu_grid,
    disk_grid,
):
    feasible = []

    for lc in cpu_grid:
        for ld in disk_grid:
            choices = select_policy(
                q_pred, c_pred, d_pred, lc, ld
            )

            result = policy_metrics(
                choices, q_obs, c_obs, d_obs
            )

            if result["cpu"] > cpu_cap:
                continue

            if result["disk"] > disk_cap:
                continue

            feasible.append({
                **result,
                "lambda_cpu": float(lc),
                "lambda_disk": float(ld),
            })

    if not feasible:
        return None

    return max(
        feasible,
        key=lambda r: (
            r["quality"],
            -r["cpu"],
            -r["disk"],
        ),
    )
```

Normalize the CPU and disk units carefully before defining the multiplier grids.

Freeze all hyperparameters and policy files before examining final evaluation metrics.

Use a bounded number of configurations to avoid overfitting the 400-query validation sample.

Include a simpler fixed-budget comparator.

### 10.3 Separate two operating points

**E21-Q**

Maximum quality within the actual affordable CPU, RAM and disk envelope.

**E21-T**

Maximum sustainable QPS while preserving the existing acceptable relevance level.

Do not conflate the highest-quality and highest-throughput configurations.

For E21-Q, target additional gains beyond E of approximately:

- Dev: +.003 to +.015.
- DL19: +.000 to +.025.
- DL20: −.005 to +.010.

For E21-T, target:

- At least 10% lower measured aggregate first-stage CPU than E.
- No evaluation-set loss exceeding .005.

If E itself is unaffordable at the production cap, use the best confirmed affordable configuration as the appropriate deployment comparator and preserve E as the quality reference.

### 10.4 Primary E21 acceptance

The preferred configuration must:

- Satisfy the production document-quality gate.
- Preserve judge depth unless separately preregistered.
- Stay within the actual affordable compute and disk limits.
- Improve the relevant quality-throughput frontier.
- Retain the original historical comparisons.
- Report absolute own-ranker gaps.

The ultimate target remains:

- Dev ≥ .36365.
- DL19 ≥ .73182.
- DL20 ≥ .68627.

Use the exact corresponding reference if a backend changes the whole-index scores.

If the best affordable policy still fails own-ranker parity, publish the smallest remaining gap.

Do not weaken .010.

## 11. ADDITIONAL IMPORTANT SYSTEMS CHECK — DISK CAPACITY

The production disk limit used by view B is approximately 6 GB/s per AX102.

At 46 servers, 953 logical shards and 60 peak uncached queries/s:

Maximum approximate average disk reads per logical shard-query:

    46 × 6 GB/s / (953 × 60)
    ≈ 4.83 MB.

At a 30% cache hit rate and therefore 70 peak uncached queries/s:

    ≈ 4.14 MB per shard-query.

These are fleet-average ceilings before allowing for uneven shard placement, background writes, merges and maintenance.

The worst-loaded serving host may impose a tighter limit.

The existing W measurement near 2.17 MB was taken at the shallower routing configuration.

Configuration E may read substantially more because it selects an average of 20.9 ranges.

This makes its direct production I/O measurement essential.

I inspected python/v7_cost.py.

The current pricing function appears to scale model_ms with cpu_mult while retaining the original W read_mb interpolation.

Verify whether the current E19 pricing explicitly adjusts disk workload for the larger routing budget.

If it does not, extend the evidence-based pricing interface.

Suggested structure:

```python
def price(
    name,
    q,
    cache=0.40,
    smt=1.31,
    judge_thr=None,
    coord_mult=1.0,
    cpu_mult=1.0,
    read_mult=1.0,
    ram_floor_bpp=26.50,
    ram_use=1.0,
    measured_read_mb=None,
    measured_model_ms=None,
):
    ...
```

Then calculate:

```python
physical_bpp = S * 128e9 / (2 * 100e9)
effective_bpp = physical_bpp * ram_use

if measured_read_mb is None:
    read_mb = interpolated_read_mb * read_mult
else:
    read_mb = measured_read_mb

disk_peak_gbs = (
    logical_shards
    * read_mb
    * 1e6
    * 2
    * q
    * (1.0 - cache)
    / S
    / 1e9
)
```

Do not treat a CPU multiplier as a disk-read multiplier.

Where direct measurements are available, use the actual policy-specific read demand.

Report the result with the existing disk limit and conservative sensitivities.

Preserve the historical cost calculation as a separate view.

This correction could materially change E's deployment bill.

## 12. RESEARCH DIRECTION RANKING

The next three strategic directions are ranked below.

These probabilities are subjective engineering forecasts, not measured probabilities.

### RANK 1 — E20 coordinator-separated judge serving

- Expected relevance change: 0.
- Expected sustainable QPS improvement: Approximately +3 to +7 average q/s near the current budget boundary, if index CPU remains nonbinding.
- Expected monthly savings: Approximately $301 for one removed judge GPU. Potentially more with successful cross-query scheduling.
- Probability of achieving a useful engineering improvement: 75–90%.
- Probability of achieving the full nominal sub-$30k gate with seven GPUs: 55–75%, conditional on index feasibility.
- Estimated engineer hours: 4–10.
- Additional infrastructure cost: $0.
- Novelty: Low.
- Importance: Very high because it may cross the deployment budget immediately.

Start now.

### RANK 2 — E19b and E21 production-aware routing

Expected relevance improvement over E:

- Dev +.003 to +.015.
- DL19 up to approximately +.025.
- DL20 approximately preserved.

Potential sustainable QPS effect: −5 to +15%, depending on the chosen operating point.

Potential monthly savings: $0–$2,200 if better resource allocation avoids additional index servers.

Probability of a useful relevance/efficiency improvement: 45–70%.

Probability of achieving all three own-ranker parity requirements within the strict budget: Lower and uncertain, approximately 20–40%.

Estimated engineer hours: 10–24.

Additional infrastructure cost: $0.

Novelty: Medium. The research contribution is the jointly calibrated routing policy under measured CPU, disk and fleet constraints.

Start E19b immediately because of artifact expiry.

Start E21 after E19b establishes the operating envelope.

### RANK 3 — E17 I/O-aware certified retrieval

- Expected relevance change: Exactly zero against the same canonical routed candidates.
- Potential sustainable QPS improvement: 5–25% in an I/O-bound deployment.
- Potential monthly savings: $0–$1,500, depending on the actual binding resource.
- Probability of a meaningful physical-I/O improvement: 35–60%.
- Estimated engineer hours: 10–20 for the complete implementation.
- Additional infrastructure cost: $0.
- Novelty: Medium to potentially high if the design combines exact distributed omission certificates with selective physical-page avoidance and demonstrates results beyond existing block-max methods.

Authorize the low-cost pilot under the conditions in section 8.

Do not begin the full 105M layout rebuild until the pilot demonstrates a worthwhile opportunity.

### Mandatory independent confirmation

The frozen E19 v2 transfer is mandatory research validation.

It is independent of the three ranked optimization directions.

Expected hours: Approximately 4–12, depending on reusable artifacts and runner throughput.

Proceed without waiting for another decision.

## 13. REQUIRED EXECUTION ORDER

**Immediately**

1. Inspect the completed budget-24 E17c workflow.
2. Continue monitoring the merged E17 workflow.
3. Record the current experiment verdicts.
4. Begin E19b preparation and preregistration.
5. Secure the required artifact access before expiry.
6. Launch the E19b merged-index benchmark.
7. Prepare and preregister E20.
8. Freeze and launch E19's v2 transfer.

**While runners are occupied**

9. Implement the two-process coordinator experiment.
10. Reconcile the deterministic and distribution-based queue models.
11. Audit usable-RAM interpolation.
12. Audit E19's disk-read multiplier.
13. Add cost-model regression tests.
14. Investigate inexpensive I/O-aware E17 implementation opportunities.

**After the merged results**

15. Apply the frozen E17 rule.
16. Calculate D, E and F costs under both views.
17. Apply the E20 queue decision.
18. Determine the genuinely affordable routing budget.
19. Start E21 if its prerequisites hold.
20. Start the E17 I/O pilot if its prerequisites hold.
21. Evaluate cross-query batching if E20 requires additional capacity.

**Finally**

22. Update the scaling laws.
23. Recompute maximum sustainable QPS.
24. Update the prediction ledger.
25. Reconcile all relevant cost tables.
26. Update the README, report and decision report.
27. Run tests and CI.
28. Commit and push completed authorized work.

Do not ask for another routine decision between these stages.

## 14. CURRENT HARDWARE AND BUDGET RULES

Retain all existing constraints.

- $0 additional infrastructure expenditure.
- No paid APIs.
- No rented GPUs.
- No manual Colab dependency.
- Free GitHub Actions runners only.
- RTX 3050 Laptop with 4 GB VRAM.
- WSL approximately 7.7 GB RAM.
- At most approximately 10 GB additional active local disk.
- Avoid sustained high-memory laptop workloads.
- Execute large experiments on runners.
- Do not download the complete v2 corpus locally.
- Avoid simultaneous GPU-intensive experiments.
- Avoid competing benchmark processes.
- Do not modify frozen experimental verdicts.
- Do not rewrite Git history.
- Preserve all important historical artifacts.
- Use one coordinated repository writer.
- Continue using the existing authorized repository workflow.

Given the recent WSL restarts, prefer CPU runner execution for simulation, fitting, substantial CPU-based processing and large-scale testing.

Do not risk the laptop merely to save a small amount of runner time.

## 15. FINAL DECISION REPORT REQUIRED

When the authorized work is finished, give me a consolidated report answering:

1. Did merged-index E17 pass the frozen disk gate?
2. What is the measured capped m=16 CPU ratio?
3. What is the resulting priced ratio including repairs?
4. Does E17 remain economically beneficial?
5. Did configuration E retain its quality and CPU acceptance under production conditions?
6. What is configuration E's actual disk demand?
7. Did the frozen E policy transfer to DL21/DL22 at 138M?
8. Did the physical coordinator separation work?
9. What is the seven-GPU worst-seed p99 after measured coordinator work?
10. Can seven GPUs satisfy the original bursty peak and one-GPU-down requirement under the new architecture?
11. What is the complete fleet price at 50 average q/s for D, E, F and the new variants?
12. What is the maximum average QPS below $30,000 in each independent view and both views together?
13. Which resource is binding?
14. Does any architecture meet all three own-ranker parity requirements?
15. What is the smallest remaining quality gap?
16. What are the updated storage, query-time, quality and distributed scaling equations?
17. What assumptions remain unverified?
18. How many predictions have now held, missed or remain pending?
19. What is the latest commit and CI status?
20. What is the next highest-value scientific opportunity?

## 16. FINAL STRATEGIC DECISION

The project has progressed from a conventional BM25 search engine into a serious experimental retrieval system.

The particularly valuable contributions are now:

- Adaptive routing.
- Query-conditioned evidence extraction.
- Lossless context-coded evidence storage.
- Certified distributed shallow retrieval.
- Selective repair.
- An experimentally calibrated infrastructure model.
- Public preregistration and negative-result reporting.

Preserve those contributions even if the final price remains slightly over budget.

The immediate economic target is to remove one judge GPU through a genuine serving-architecture improvement.

The immediate quality target is to close the remaining dev and DL19 own-ranker gaps.

The immediate scientific target is to validate the production-scale CPU and disk behavior of configuration E.

The immediate reliability target is to demonstrate that the complete architecture can handle bursty peak traffic while one GPU is unavailable.

The strongest eventual result would be a working engine with reproducible scaling laws, independently confirmed retrieval quality, measured production-sized shard behavior and a defensible infrastructure projection below $30,000/month for 100 billion pages.

Proceed autonomously.

Do not wait for another decision from me until the authorized research branches are completed, genuinely blocked or rejected by their experimental gates.
