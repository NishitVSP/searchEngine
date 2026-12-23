# Astra's final autonomous research directive (received 23 Dec 2026, verbatim)

Status: authorized; the owner is away. Work proceeds through its phases (section 22) without further decisions.

---

# ASTRA'S FINAL AUTONOMOUS RESEARCH DIRECTIVE
# Distributed retrieval, scaling laws, maximum sustainable QPS and deployment economics

I am going out and will be unavailable to make further decisions.

Continue working autonomously within the existing authorized repository workflow, hardware constraints, budget and experimental methodology.

Astra has reviewed your latest progress, including:

- E16 judge-serving calibration.
- E15 adaptive routing.
- The new 104,938,071-page compression measurement.
- The 218.43 bytes/page result.
- The 217.0 bytes/page alternative.
- The preliminary E15 quality improvements.
- The dev1k candidate-pool discrepancy.
- E13c timing.
- The existing E13g architecture and cost model.

Do not interrupt work already running.

Finish the existing experiments, investigate discrepancies, and continue through the applicable research branches below.

You do not need to ask me for additional routine decisions.

==================================================
0. THE ACTUAL PROJECT GOAL
==================================================

The objective of this project is to satisfy the following Firecrawl application challenge:

"Build a search engine, derive its scaling laws and prove it can scale to web scale (100 billion web pages) with less than $30,000/month of infrastructure."

That is the central objective.

We want the strongest search engine achievable under that constraint.

Optimize for:

1. Retrieval quality.
2. Sustainable queries per second.
3. Infrastructure cost.
4. Reliability under load.
5. Evidence supporting extrapolation to 100 billion pages.
6. Reproducibility.
7. Genuine research contributions.
8. Engineering quality suitable for a serious search infrastructure role.

A configuration serving 50 q/s under budget is an important milestone.

It is not necessarily the final optimum.

Once a quality-valid configuration passes the budget target, determine how much additional sustainable traffic the same budget can support.

We need to answer all of the following questions:

- What is the best measured search quality?
- What is the cheapest configuration achieving it?
- How many average queries/s can it serve?
- How much peak traffic can it survive?
- What happens when a server or GPU becomes unavailable?
- How does quality change as corpus size increases?
- How does query CPU scale?
- How does index storage scale?
- How does disk bandwidth scale?
- How does network traffic scale?
- How does maintenance and recrawling scale?
- What measurement would invalidate our deployment projection?

Do not sacrifice the scientific credibility of the project to obtain a favorable headline.

==================================================
1. CURRENT EXPERIMENTS — COMPLETE THESE FIRST
==================================================

Continue all currently authorized E13c, E15 and E16 work.

Do not restart completed experiments unnecessarily.

Preserve the original preregistrations.

--------------------------------------------------
1.1 E15 candidate-pool discrepancy
--------------------------------------------------

This is the highest-priority correctness issue.

You reported:

- Fixed budget 4 achieves approximately .252 MRR@10 on train2k.
- The per-query oracle reaches approximately .350.
- The LightGBM policy improves validation by approximately .0075.
- The initial evaluation shows improvements of approximately .024, .028 and .020.
- Pooled CPU is approximately 1.01×.
- The previous dev1k candidate pools cover different queries.

Do not count the preliminary dev1k result as a confirmed pass until candidate provenance is repaired.

For each compared experiment, verify:

- Query ID set.
- Query text.
- Query ordering.
- External document ID.
- Internal document mapping.
- Corpus revision.
- Index revision.
- Router model revision.
- Routing budget.
- Candidate depth.
- Judge revision.
- Tokenizer revision.
- Evidence-selection revision.
- Candidate order.
- Scoring units.
- Evaluation qrels.

Create or extend an artifact manifest that records these fields.

Include hashes of the ordered query IDs and candidate lists.

Example Python reference:

```python
import hashlib
import json


def stable_digest(rows):
    digest = hashlib.sha256()

    for row in rows:
        encoded = json.dumps(
            row,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

        digest.update(encoded)
        digest.update(b"\n")

    return digest.hexdigest()


def validate_query_coverage(expected_qids, pools):
    expected = set(map(str, expected_qids))
    observed = set(map(str, pools.keys()))

    missing = expected - observed
    unexpected = observed - expected

    if missing or unexpected:
        raise ValueError(
            f"Candidate coverage mismatch: "
            f"{len(missing)} missing, "
            f"{len(unexpected)} unexpected"
        )


def validate_candidates(pool, maximum_depth=160):
    ids = [str(row["docid"]) for row in pool]

    if len(ids) > maximum_depth:
        raise ValueError("Candidate pool exceeds requested depth")

    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate external document IDs")
```

Adapt this to the actual artifact schema.

Do not require identical candidate lists between different routing policies.

They should have identical query coverage and matched experimental conditions, while their candidate lists may legitimately differ.

Reproduce the fixed-4 control, the adaptive policy and the exhaustive reference directly on identical queries.

Prefer evaluating all 6,980 dev queries when resources permit.

If only dev1k is evaluated, retain the predetermined query subset and label the result accurately.

Do not redefine the subset after observing relevance.

--------------------------------------------------
1.2 E15 judge execution consistency
--------------------------------------------------

You reported that torch.compile reached its 64-shape limit and fell back to eager execution.

Audit:

- Which requests ran compiled.
- Which requests ran eager.
- Whether identical inputs produce equivalent logits.
- Whether the same scores were reused across candidate pools correctly.
- Whether compiled and eager execution were mixed inside timing measurements.

Separately report:

- Quality measurements.
- Compilation overhead.
- Eager fallback frequency.
- Steady-state inference throughput.

Mixed inference paths can be acceptable for numerical evaluation when equivalence is demonstrated.

Do not use a contaminated mixed-runtime measurement as the definitive serving throughput.

For deployment benchmarks, use a predictable bounded set of supported input shapes.

--------------------------------------------------
1.3 E15 acceptance
--------------------------------------------------

If the corrected results satisfy the original E15 quality policy gate, promote the policy to the preferred adaptive-routing research candidate.

Retain the failed 90% and 80% efficiency policies as recorded failures.

A policy achieving substantially better relevance at approximately 1.01× CPU is valuable.

Do not require it to meet a separate efficiency objective that it never achieved.

Report:

- Corrected DL19.
- Corrected DL20.
- Corrected full dev or frozen dev1k.
- Confidence intervals.
- CPU ratios.
- Worst-case query time.
- Exact adaptive range distribution.
- Remaining gap to exhaustive E13g.

If E15 passes, authorize the v2 transfer study using available artifacts or an appropriately preregistered free-runner workflow.

Do not assume a policy trained on v1 transfers cleanly to differently distributed v2 shards.

--------------------------------------------------
1.4 E16
--------------------------------------------------

Complete the existing judge-serving experiment.

Retain the previously authorized E16 correctness, throughput, queue and economic gates.

Do not interrupt the current calibration or implementation to begin the next experiment.

The new distributed retrieval experiment can be prepared independently while GPU work continues.

==================================================
2. CRITICAL NEW FINDING — THE LARGE-SCALE PREFIX STORE
==================================================

The new measurements materially change the economics.

Previous E14b result:

257.94 bytes/page.

Current full-scale result:

218.43 bytes/page.

Alternative with one shared context model per shard:

Approximately 217.0 bytes/page.

The measured reduction from the previous estimate is:

1 − 218.43 / 257.94
≈ 15.32%.

This is a favorable prediction miss.

Record it honestly.

Do not assume the new result is automatically representative until its provenance is verified.

--------------------------------------------------
2.1 Explain the compression discrepancy
--------------------------------------------------

Investigate the difference between 257.94 and 218.43 bytes/page.

Potential causes include:

- Different FineWeb source partitions.
- Different languages.
- Different document-length distributions.
- Different text cleaning.
- Different duplicate distributions.
- Different empty-document fractions.
- Different prefix truncation.
- Different tokenizer behavior.
- Different codebook amortization.
- Different metadata accounting.
- Different page eligibility.
- Different source document populations.

Create a comparison table:

| Input property | Previous 100K sample | 104.94M corpus |

Include:

- Total pages.
- Total non-empty pages.
- Total token count.
- Mean prefix length.
- Median prefix length.
- p90 and p99 prefix lengths.
- Fraction under 64 tokens.
- Fraction under 192 tokens.
- Fraction under 240 tokens.
- Fraction truncated at 240.
- Compressed bits per token.
- Payload bytes/page.
- Directory bytes/page.
- Codebook bytes/page.
- Alignment bytes/page.
- Empty records.
- Duplicate IDs.
- Truncated or invalid records.

Verify that all 104,938,071 pages are represented.

The 2,098,770-document comparison against complete tokenization is strong evidence.

Document the sampling design.

Verify that an unexpected empty page, truncated input or missing file does not create artificial compression gains.

Calculate page-weighted and shard-weighted averages separately.

Use page-weighted averages for total storage projection.

Report individual shard sizes and variability for physical placement.

--------------------------------------------------
2.2 Evaluate the 44-server configuration immediately
--------------------------------------------------

Using the current approximate non-prefix storage:

399.2 bytes/page.

Measured prefix representation:

218.43 bytes/page.

Total:

617.63 bytes/page.

For 100B pages with two replicas:

617.63 × 100,000,000,000 × 2
= 123.526 TB.

Usable NVMe per AX102 under the existing assumptions:

3.84 TB × 0.75
= 2.88 TB.

The aggregate storage requirement gives:

ceil(123.526 / 2.88)
= 43 servers.

Under the existing even-server replica convention:

44 servers.

This is a critical improvement.

Previous projected nominal configuration:

46 AX102 + 6 judge GPUs
= $29,525/month.

Two fewer AX102 servers save approximately:

2 × $306 × 1.2
= $734.40/month.

Preliminary 44-server estimates:

44 AX102 + 6 judge GPUs:
Approximately $28,791/month.

44 AX102 + 7 judge GPUs:
Approximately $29,092/month.

44 AX102 + 8 judge GPUs:
Approximately $29,393/month.

44 AX102 + 9 judge GPUs:
Approximately $29,694/month.

These are arithmetic projections.

Run the actual cost model.

This may solve the previous nine-GPU redundancy cost problem independently of E16.

--------------------------------------------------
2.3 IMPORTANT — WHOLE-SHARD PLACEMENT
--------------------------------------------------

Do not stop at aggregate storage arithmetic.

A production deployment must physically place the shards.

At 104,938,071 pages per logical shard:

S = ceil(100,000,000,000 / 104,938,071)
  = 953 logical shards.

Two replicas:

1,906 shard copies.

At 44 physical index servers:

ceil(1906 / 44)
= 44 shard copies on the most populated server.

Assuming full-size shards and 617.63 bytes/page:

44 × 104,938,071 × 617.63
≈ 2.852 TB.

Available capacity:

2.88 TB.

Only approximately 28 GB remains on the most populated server under this simplified calculation.

The maximum complete bytes/page for that placement is approximately:

2.88 TB / (44 × 104,938,071)
≈ 623.74 bytes/page.

That leaves only approximately 6.11 bytes/page of additional margin.

Therefore, the 44-server configuration needs an explicit placement check.

Implement a deterministic placement simulation.

Requirements:

- Both replicas of the same logical shard must be placed on different servers.
- Respect the actual measured shard-size distribution.
- Respect the 75% fill convention.
- Include all persistent files.
- Include required temporary maintenance space or document how the existing fill reserve supplies it.
- Report the maximum per-server utilization.
- Report the most heavily loaded server.
- Report placement under one-server failure.
- Report whether a rebalancing or rebuild operation fits.

Reference placement algorithm:

```python
def place_replicated_shards(shard_sizes, servers, usable_bytes):
    loads = [0] * servers
    placements = {}

    ordered = sorted(
        enumerate(shard_sizes),
        key=lambda x: (-x[1], x[0]),
    )

    for shard_id, size in ordered:
        eligible = sorted(
            (
                i for i in range(servers)
                if loads[i] + size <= usable_bytes
            ),
            key=lambda i: (loads[i], i),
        )

        if len(eligible) < 2:
            return {
                "feasible": False,
                "failed_shard": shard_id,
                "loads": loads,
            }

        a, b = eligible[:2]

        loads[a] += size
        loads[b] += size

        placements[shard_id] = (a, b)

    return {
        "feasible": True,
        "placements": placements,
        "loads": loads,
        "peak": max(loads),
        "mean": sum(loads) / len(loads),
    }
```

This greedy algorithm is a constructive feasibility test.

A failure does not prove that no feasible placement exists.

If it fails narrowly, try a deterministic improvement or a suitable exact solver on the CPU.

Do not assume the measured 105M-page shard represents every future shard perfectly.

Report sensitivities for:

- Measured mean storage.
- Measured upper quantiles.
- 5% additional storage.
- 10% additional storage.
- Different page-length distributions.

--------------------------------------------------
2.4 Evaluate RAM and compute at 44 servers
--------------------------------------------------

Physical RAM per page:

44 × 128 GB / 200B
= 28.16 bytes/page.

95% usable RAM:

26.752 bytes/page.

90% usable RAM:

25.344 bytes/page.

Compare with V6 and V7.

V6's minimum measured budget was approximately:

26.496 bytes/page.

Therefore:

- The 100% scenario appears inside the measured RAM range.
- The 95% scenario appears inside the measured RAM range.
- The 90% scenario extends beyond it.

Do not treat the 90% scenario as validated without new evidence.

Under the 44-server configuration, approximately 953 logical shards and the existing CPU assumptions, the average 105M-shard compute budget is:

At 30 uncached q/s:

44 × 16 × 1.31 × 0.5 / (30 × 953)
≈ 16.13 ms per shard.

At 35 uncached q/s:

≈ 13.82 ms per shard.

At 35 uncached q/s and SMT gain 1.0:

≈ 10.55 ms per shard.

These are approximate CPU-capacity ceilings.

Recalculate through the actual model.

Do not mix CPU service demand and disk-blocked wall-clock time.

A 44-server deployment is acceptable only if storage, compute, memory, physical I/O and redundancy all fit.

==================================================
3. NEW PRIMARY RESEARCH EXPERIMENT — E17
==================================================

Name:

E17 — Certified shallow distributed retrieval with selective range replay.

This is the new research direction proposed by Astra.

Its purpose is to reduce distributed candidate-generation work while preserving the exact global BM25 top 160 of the chosen routed search.

The method is designed to complement:

- E13g evidence selection.
- E15 adaptive routing.
- E16 optimized judge serving.
- The existing graph-bisected index.
- The existing MaxScore implementation.
- The existing range-statistics tables.

It requires no additional page-side neural inference.

It requires no new persistent per-page representation in its initial form.

The central opportunity comes from distributed search itself.

==================================================
4. E17 — MOTIVATION
==================================================

At 100 billion pages, assuming approximately 105 million pages per logical shard:

953 logical shards.

If each shard computes its local top 160:

953 × 160 = 152,480 candidate rows per global query.

The final judge receives only 160 candidates.

The theoretical fraction of locally collected candidates surviving the global merge is:

160 / 152,480
≈ 0.105%.

Therefore, approximately 99.895% of the local result rows do not survive the global merge.

This does not mean we can save 99.895% of retrieval CPU.

Most first-stage matching and scoring may still be necessary.

However, calculating a smaller local top-k allows the local pruning threshold to rise earlier.

Your existing experiments have already demonstrated that retrieval depth materially affects CPU time.

A distributed engine may be able to exploit this much more aggressively than a single-shard experiment.

The central hypothesis is:

A shallow local collection depth, combined with a rigorous certificate describing skipped work and selective replay of unresolved ranges, can reproduce the exact routed global top 160 at substantially lower total CPU than computing top 160 independently on every shard.

==================================================
5. E17 — REQUIRED LITERATURE REVIEW
==================================================

Before finalizing the novelty claim, examine:

- Rojas, Gil-Costa and Marin, Distributing Efficiently the Block-Max WAND Algorithm, 2013.
- Mackenzie, Petri and Moffat, Efficient Query Processing Techniques for Next-Page Retrieval.
- Anytime Ranking on Document-Ordered Indexes.
- Dynamic Shard Cutoff Prediction for Selective Search.
- Scalable Top-K Retrieval with Sparta.
- Beyond Quantile Methods, arXiv 2412.10701.
- Dynamic Superblock Pruning, arXiv 2504.17045.
- Fast and Effective Early Termination for Simple Ranking Functions, SIGIR 2025.
- Empirical Asymptotic Growth of Dynamic Pruning Mechanisms, SIGIR-AP 2025.
- Simple Techniques for Efficient Top-k Batch Query Processing, 2026.
- Hierarchical BM25, arXiv 2608.00229.
- CertK, arXiv 2612.31652.
- Recent work on distributed exact top-k selection, threshold sharing, resumable ranked retrieval and partial query execution.
- Lucene's shared minimum competitive score mechanisms.

The following ideas individually have prior work:

- Smaller local top-k.
- Distributed threshold sharing.
- Retaining rejected candidates.
- Resumable retrieval.
- Block-max pruning.
- Upper-bound certificates.

The proposed contribution is the combination of:

1. A deliberately shallow local pruning heap.
2. A separate retained collection of fully evaluated candidates.
3. A per-range upper-bound record of actual omission.
4. Cross-shard global threshold certification.
5. Selective replay of only unresolved ranges.
6. A provable upper bound on how many logical shards can require repair under the stated assumptions.
7. Production cost-aware selection of shallow depth and certificate granularity.

Verify whether an equivalent complete method already exists.

Do not claim invention of distributed top-k or WAND.

If substantial prior equivalence exists, retain E17 as an engineering adaptation and report its independently measured value.

==================================================
6. E17 — PRECISE ALGORITHM
==================================================

Define:

K = 160 final lexical candidates.

S = number of logical shards.

m = shallow local collection depth.

Initial reference depth:

m = min(K, max(4, ceil(2K/S))).

Examples:

1 shard:
m = 160.

14 shards:
m = 23.

64 shards:
m = 5.

953 shards:
m = 4.

This is the initial prespecified heuristic.

Later compare a bounded set of m values using train2k or unlabeled efficiency data.

The deeper candidates must use the same selected ranges as the baseline.

E17 must not accidentally alter the routing policy.

--------------------------------------------------
6.1 Stage A — Freeze the search domain
--------------------------------------------------

For every query:

1. Compute the existing routing features.

2. Select the ranges using either:

   - Fixed 4/64.
   - Frozen E15 adaptive policy.

3. Record the exact selected range IDs and order.

4. Freeze this domain for the entire operation.

The reference answer is:

The exact top K of the union of all documents belonging to those selected ranges, using identical scoring, index statistics, impact quantization and tie-breaking.

A successful E17 search is exact relative to that routed domain.

It does not restore documents excluded by routing.

Preserve this distinction in the report.

--------------------------------------------------
6.2 Stage B — Maintain two independent collections
--------------------------------------------------

On each logical shard maintain:

Heap A:

A bounded minimum heap of the best m fully scored candidates.

Its minimum key becomes the aggressive local pruning threshold after m candidates exist.

Heap B:

A bounded minimum heap of the best K fully scored candidates encountered during the shallow search.

This is the retained-candidate heap.

Every completely scored candidate must be offered to Heap B, including candidates that fail to enter Heap A.

Candidates abandoned during partial scoring cannot be inserted as though their partial score were exact.

Maintain an exact total order.

A suitable conceptual key is:

(score, reverse_global_document_id)

where larger keys rank higher.

Use the original deterministic ranking semantics.

Do not introduce floating-point differences.

For each document range maintain:

U[r] = the largest valid upper ranking bound among documents omitted or left partially scored in that range.

Initially:

U[r] = negative infinity.

If no work is omitted from a range, no repair is necessary for that range.

--------------------------------------------------
6.3 Stage C — Shallow MaxScore execution
--------------------------------------------------

Execute the existing block-max MaxScore search using Heap A's shallow threshold.

When a document is fully scored:

- Insert it into Heap A if competitive.
- Insert it into Heap B if competitive.

When a block, interval or partially scored document is skipped:

- Determine an admissible upper bound for all omitted documents.
- Record the bound in the corresponding range certificate.

For a skipped region with score upper bound B:

U[r] = max(U[r], B).

For a partially scored candidate:

B = partial_score + upper_bound_of_every_remaining_possible_contribution.

Include all applicable fields, boosts and quantization effects.

For a skip caused by the current shallow threshold:

The threshold itself can provide a conservative omission bound when correctness of the skip has been established under the original ranking order.

If a tighter admissible block bound is available, use it.

For any operation whose omitted range cannot be certified reliably:

Mark the affected range as UNCERTIFIED.

An uncertified range must be replayed or processed through the safe baseline.

Never silently treat an unknown bound as zero.

--------------------------------------------------
6.4 Stage D — Construct provisional global top K
--------------------------------------------------

At each physical index server:

Merge the retained Heap B results from its assigned logical shards.

Keep at most K candidates per physical server.

A local server top-K reduction is safe because a candidate ranked below K on its own server cannot be globally top K under the same total order.

Send the reduced candidates to the global coordinator.

The coordinator merges the server summaries.

Let T be the provisional global K-th highest candidate.

If fewer than K unique candidates are available:

T = negative infinity.

This provisional threshold is a lower bound on the true global K-th ranking key because it was computed from a subset of the complete candidate universe.

--------------------------------------------------
6.5 Stage E — Identify unresolved work
--------------------------------------------------

For every selected range r:

If no documents were omitted:

The range is complete.

If U[r] is strictly below T:

Every omitted document in that range is unable to enter the final top K.

The range is certified.

If U[r] is greater than or equal to T:

The range is potentially unresolved.

Queue it for repair.

If the certificate is unknown:

Queue it for repair.

Use conservative equality handling.

Only omit a tied candidate if the exact deterministic tie-break proves it cannot enter the final result.

--------------------------------------------------
6.6 Stage F — Selective repair
--------------------------------------------------

Replay only unresolved ranges.

For the first implementation, use the existing safe search path restricted to the unresolved range.

Use a local heap of size K.

The global threshold T may be used as a safe starting floor when:

- Its score representation is correct for the local search.
- The global comparison order is preserved.
- The implementation retains all candidates that could beat or tie the threshold appropriately.

Merge repaired results with the provisional global candidates.

Deduplicate using the external global document ID.

Return the global top K.

Do not pass documents to the judge until the lexical result is certified.

The first implementation should favor clarity and correctness over minimizing every replay operation.

==================================================
7. E17 — MATHEMATICAL CORRECTNESS
==================================================

Let D be the fixed union of selected routed documents.

Let E be the set of documents actually scored completely in the shallow pass.

Let O be the remaining omitted documents.

Therefore:

D = E union O.

The provisional threshold T is the K-th ranking key among the retained evaluated candidates.

Because each logical shard retains its best K evaluated documents, their union contains the global top K of E.

Because E is a subset of D:

T <= true_global_Kth_key.

For an omitted range r with valid upper bound U[r]:

For every omitted document d in r:

key(d) <= U[r].

If:

U[r] < T,

then:

key(d) < T <= true_global_Kth_key.

Therefore no omitted document in that range can affect the final global top K.

Every remaining unresolved range is evaluated safely during repair.

Consequently, the resulting global top K is identical to exhaustive evaluation over the selected routed domain.

This proof requires:

- The same total order throughout the algorithm.
- Correct upper bounds on every omitted document.
- Complete coverage of every omission mechanism.
- Global document IDs with deterministic ownership.
- Exactly one searched logical copy of each replicated document.
- Correctly converted shard-local scores.
- Fixed candidate-generation semantics.

If any condition is violated, do not claim exactness.

--------------------------------------------------
7.1 Bound on the number of repair shards
--------------------------------------------------

An additional useful property follows under stricter assumptions.

Suppose every omission certificate is bounded by the shard's current shallow heap threshold.

The shallow threshold is generated by at least m distinct fully scored documents in that shard.

The threshold is monotone as more documents are evaluated.

If a shard remains unresolved because a certified omitted region can reach or exceed the provisional global threshold T, then at least m distinct evaluated documents from that shard rank at or above T.

Assume a fully deterministic unique global ranking key.

The global retained top K contains at most K documents at or above its K-th key.

Therefore:

number_of_unresolved_shards <= floor(K / m).

For K = 160 and m = 4:

At most 40 logical shards require repair under these conditions.

At 953 logical shards:

40 / 953 ≈ 4.20%.

This is an upper bound on the number of unresolved shards.

It is not an upper bound on the fraction of CPU or disk work.

The most expensive shards may be disproportionately likely to require repair.

The bound does not automatically apply to:

- Unknown certificates.
- Uncertified pruning mechanisms.
- Admissible bounds looser than the shallow threshold.
- Score-only tie handling with many equal scores.
- Duplicate document ownership.
- Incorrectly seeded external floors.

Instrument the number of exceptions.

Keep the ordinary correctness proof separate from this stronger efficiency bound.

Astra independently checked the conceptual selection and repair rule on 10,000 randomized synthetic cases with tied scores. All matched exhaustive selection under the tested assumptions.

The repository must independently reproduce and extend this validation.

==================================================
8. E17 — EXECUTABLE PYTHON REFERENCE
==================================================

Implement the following as a standalone correctness reference before modifying the Rust search engine.

Suggested file:

python/e17_reference.py

This code intentionally simulates blocks with known upper bounds. It is a mathematical reference, not a latency benchmark.

```python
from dataclasses import dataclass
from heapq import heappush, heapreplace
from math import ceil
from random import Random


@dataclass(frozen=True)
class Doc:
    score: int
    docid: int

    @property
    def key(self):
        return (self.score, -self.docid)


@dataclass(frozen=True)
class Block:
    docs: tuple
    upper: int


def offer(heap, key, capacity):
    if capacity <= 0:
        raise ValueError("capacity must be positive")

    if len(heap) < capacity:
        heappush(heap, key)
    elif key > heap[0]:
        heapreplace(heap, key)


def topk(keys, k):
    # External document IDs must identify one unique document.
    by_id = {}

    for key in keys:
        score, negative_id = key
        docid = -negative_id

        if docid in by_id and by_id[docid] != key:
            raise ValueError(
                f"Inconsistent score for doc {docid}"
            )

        by_id[docid] = key

    return sorted(by_id.values(), reverse=True)[:k]


def exact_reference(shards, k):
    return topk(
        (
            doc.key
            for shard in shards
            for region in shard
            for block in region
            for doc in block.docs
        ),
        k,
    )


def shallow_shard(regions, k, m):
    if not 1 <= m <= k:
        raise ValueError("Require 1 <= m <= k")

    shallow = []
    retained = []
    certificates = {}
    scored = 0
    skipped = 0

    for region_id, region in enumerate(regions):
        upper = None

        for block in region:
            # Reference-only validation of admissibility.
            if any(d.score > block.upper for d in block.docs):
                raise ValueError("Invalid block upper bound")

            # Strict score comparison is conservative for ties.
            if len(shallow) == m and block.upper < shallow[0][0]:
                bound_key = (block.upper, 0)

                if upper is None or bound_key > upper:
                    upper = bound_key

                skipped += len(block.docs)
                continue

            for doc in block.docs:
                offer(shallow, doc.key, m)
                offer(retained, doc.key, k)
                scored += 1

        if upper is not None:
            certificates[region_id] = upper

    return {
        "retained": retained,
        "certificates": certificates,
        "scored": scored,
        "skipped": skipped,
    }


def certified_search(shards, k=160, m=None):
    if not shards:
        return [], {}

    if m is None:
        m = min(k, max(4, ceil(2 * k / len(shards))))

    partial = [
        shallow_shard(shard, k, m)
        for shard in shards
    ]

    initial = topk(
        (
            key
            for result in partial
            for key in result["retained"]
        ),
        k,
    )

    threshold = (
        initial[-1]
        if len(initial) == k
        else None
    )

    candidates = list(initial)

    repaired_shards = set()
    repaired_regions = 0
    replayed_docs = 0

    for shard_id, result in enumerate(partial):
        for region_id, upper in result["certificates"].items():
            if threshold is not None and upper < threshold:
                continue

            repaired_shards.add(shard_id)
            repaired_regions += 1

            region = shards[shard_id][region_id]

            # Reference implementation rescans the region exactly.
            # Rust should use its safe restricted retrieval path.
            for block in region:
                for doc in block.docs:
                    candidates.append(doc.key)
                    replayed_docs += 1

    answer = topk(candidates, k)

    stats = {
        "shards": len(shards),
        "m": m,
        "scored": sum(x["scored"] for x in partial),
        "skipped": sum(x["skipped"] for x in partial),
        "repaired_shards": len(repaired_shards),
        "repaired_regions": repaired_regions,
        "replayed_docs": replayed_docs,
        "initial_count": len(initial),
    }

    return answer, stats


def make_random_case(rng):
    count = rng.randint(1, 32)
    k = rng.randint(1, 40)
    m = rng.randint(1, k)

    docid = 0
    shards = []

    for _ in range(count):
        regions = []

        for _ in range(rng.randint(0, 6)):
            blocks = []

            for _ in range(rng.randint(0, 6)):
                docs = []

                for _ in range(rng.randint(0, 10)):
                    # Deliberately create many equal scores.
                    score = rng.randint(0, 15)

                    docs.append(Doc(score, docid))
                    docid += 1

                maximum = max(
                    (d.score for d in docs),
                    default=0,
                )

                upper = maximum + rng.randint(0, 4)

                blocks.append(
                    Block(tuple(docs), upper)
                )

            regions.append(blocks)

        shards.append(regions)

    return shards, k, m


def randomized_test(iterations=10000, seed=170003):
    rng = Random(seed)
    total_repairs = 0

    for i in range(iterations):
        shards, k, m = make_random_case(rng)

        expected = exact_reference(shards, k)

        actual, stats = certified_search(
            shards,
            k=k,
            m=m,
        )

        if actual != expected:
            raise AssertionError(
                f"Ranking mismatch in case {i}"
            )

        # Valid for this reference's strict score pruning
        # and unique document IDs.
        if stats["repaired_shards"] > k // m:
            raise AssertionError(
                f"Repair bound violated in case {i}"
            )

        total_repairs += stats["repaired_shards"]

    print({
        "cases": iterations,
        "mismatches": 0,
        "total_repaired_shards": total_repairs,
    })


if __name__ == "__main__":
    randomized_test()
```

Extend it with adversarial cases:

- Empty shards.
- Empty ranges.
- One document.
- Fewer than K global documents.
- Every score identical.
- All global winners on one shard.
- Every document has a different score.
- Extremely imbalanced shard sizes.
- Very loose upper bounds.
- Nearly exact upper bounds.
- Shuffled document identifiers.
- Reverse score order.
- Ascending score order.
- Corrupted bounds.
- Missing certificates.
- Quantized score ties.

Any mismatch is a hard failure until investigated and corrected.

==================================================
9. E17 — RUST IMPLEMENTATION REFERENCE
==================================================

Inspect the current engine before choosing final module locations.

Suggested files:

crates/se/src/certified.rs
crates/se/src/shard_merge.rs

Reuse the existing search machinery.

Do not rewrite the inverted index.

A suitable reference for the core bounded-heaps and certificate code is:

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

#[derive(
    Clone,
    Copy,
    Debug,
    Eq,
    PartialEq,
    Ord,
    PartialOrd,
)]
pub struct RankKey {
    pub score: u64,
    pub reverse_docid: Reverse<u64>,
}

impl RankKey {
    pub fn new(score: u64, docid: u64) -> Self {
        Self {
            score,
            reverse_docid: Reverse(docid),
        }
    }
}

#[derive(Debug)]
pub struct BoundedTopK {
    cap: usize,
    heap: BinaryHeap<Reverse<RankKey>>,
}

impl BoundedTopK {
    pub fn new(cap: usize) -> Self {
        assert!(cap > 0);

        Self {
            cap,
            heap: BinaryHeap::with_capacity(cap),
        }
    }

    pub fn offer(&mut self, key: RankKey) {
        if self.heap.len() < self.cap {
            self.heap.push(Reverse(key));
            return;
        }

        if let Some(mut minimum) = self.heap.peek_mut() {
            if key > minimum.0 {
                *minimum = Reverse(key);
            }
        }
    }

    pub fn threshold(&self) -> Option<RankKey> {
        if self.heap.len() != self.cap {
            return None;
        }

        self.heap.peek().map(|x| x.0)
    }

    pub fn sorted(&self) -> Vec<RankKey> {
        let mut result: Vec<_> =
            self.heap.iter().map(|x| x.0).collect();

        result.sort_unstable_by(|a, b| b.cmp(a));

        result
    }
}

#[derive(Clone, Copy, Debug)]
pub enum Certificate {
    Complete,
    Upper(RankKey),
    Unknown,
}

impl Certificate {
    pub fn record_upper(&mut self, upper: RankKey) {
        *self = match *self {
            Self::Complete => Self::Upper(upper),
            Self::Upper(previous) => {
                Self::Upper(previous.max(upper))
            }
            Self::Unknown => Self::Unknown,
        };
    }

    pub fn invalidate(&mut self) {
        *self = Self::Unknown;
    }

    pub fn needs_repair(
        &self,
        global_threshold: Option<RankKey>,
    ) -> bool {
        match (*self, global_threshold) {
            (Self::Complete, _) => false,
            (Self::Unknown, _) => true,
            (Self::Upper(_), None) => true,
            (Self::Upper(upper), Some(t)) => upper >= t,
        }
    }
}

pub struct CertifiedCollector {
    pub shallow: BoundedTopK,
    pub retained: BoundedTopK,
    pub ranges: Vec<Certificate>,
}

impl CertifiedCollector {
    pub fn new(
        m: usize,
        k: usize,
        ranges: usize,
    ) -> Self {
        assert!(m >= 1 && m <= k);

        Self {
            shallow: BoundedTopK::new(m),
            retained: BoundedTopK::new(k),
            ranges: vec![
                Certificate::Complete;
                ranges
            ],
        }
    }

    pub fn fully_scored(&mut self, key: RankKey) {
        self.shallow.offer(key);
        self.retained.offer(key);
    }

    pub fn omitted(
        &mut self,
        range: usize,
        upper: RankKey,
    ) {
        self.ranges[range].record_upper(upper);
    }

    pub fn uncertain(&mut self, range: usize) {
        self.ranges[range].invalidate();
    }
}
```

This is a reference implementation for a nonnegative integer score domain.

Adapt RankKey to the actual engine.

If the production global merge uses floating-point score conversion:

- Preserve the exact baseline conversion.
- Use a deterministic total-order comparator.
- Reject NaNs.
- Round upper bounds conservatively upward when needed.
- Do not blindly cast floating-point scores to integers.

If global score scaling differs among shards, perform safe comparisons in a common domain.

The u64 reference must not introduce a new approximate quantization rule.

--------------------------------------------------
9.1 Integrate with MaxScore
--------------------------------------------------

Locate every place where an eligible candidate or interval can be excluded without complete scoring.

Audit at least:

- Whole-range pruning.
- Block-max skipping.
- Essential-list partition changes.
- Nonessential terms.
- Partial score early termination.
- Static impact thresholds.
- Initial floor thresholds.
- Any early exits caused by the current heap.
- Any document-ID movement that bypasses potential matches.

Create an explicit omission-accounting map.

For every omission path, define:

- The omitted document interval.
- The valid score upper bound.
- The range certificate updated.
- The tie-handling behavior.
- Whether the repair-shard-count bound applies.

For the initial correctness prototype:

Disable any precomputed starting floor that cannot be proved valid for the chosen routed domain.

After correctness passes, reintroduce safe floors individually and measure their contribution.

If an optimization cannot be certified, preserve the original safe fallback instead of guessing.

--------------------------------------------------
9.2 Conservative low-complexity implementation
--------------------------------------------------

If instrumenting every internal pruning path is too costly initially, implement a simpler proof-preserving version first.

At the end of each visited range, record the final local shallow heap threshold for that range.

When:

- The heap threshold is monotone.
- All omissions inside that range are caused by a valid heap-based bound.
- No independent stronger unaccounted pruning rule exists.

The ending threshold forms a conservative upper bound on work omitted earlier in the same range.

This may trigger more repairs than recording tight block-level bounds, but it provides a useful implementation baseline.

Only claim this bound where the underlying invariants are verified.

The tighter omission-bound variant can then be evaluated as an ablation.

--------------------------------------------------
9.3 Coordinator protocol
--------------------------------------------------

Suggested logical interface:

```rust
struct PartialShardResult {
    query_id: u64,
    shard_id: u32,
    candidates: Vec<RankKey>,
    certificates: Vec<Certificate>,
}
```

Actual network serialization can remain compact.

Use physical-server-local reduction.

A physical server holding multiple shards should merge their retained candidates before communication.

Keep the range certificates on the owning server when possible.

The coordinator can send back only the provisional threshold.

Then each physical server determines its own unresolved ranges and returns repaired candidates.

This limits certificate network overhead.

Suggested protocol:

ROUND 1:

Coordinator sends query.

Index servers run shallow retrieval.

Each server returns at most K candidate rows.

ROUND 2:

Coordinator sends provisional global threshold.

Servers replay only unresolved ranges.

Servers return competitive repaired candidates.

Coordinator performs deterministic final merge.

If all certificates can be resolved from compact summaries without a second round, skip unnecessary repair work.

Always charge additional round-trip cost.

--------------------------------------------------
9.4 CLI structure
--------------------------------------------------

Suggested CLI flags:

--distributed-k 160
--local-depth 4
--certified
--certificate-mode range
--certificate-mode tight
--repair-mode range
--repair-mode shard
--cert-stats PATH

Adapt to actual Rust CLI conventions.

Preserve existing behavior unless the new feature is explicitly selected.

Suggested results schema:

```json
{
  "query_id": "123",
  "logical_shards": 14,
  "global_k": 160,
  "local_depth": 23,
  "selected_ranges": 56,
  "fully_scored": 0,
  "skipped_candidates": 0,
  "skipped_blocks": 0,
  "certified_ranges": 0,
  "uncertain_ranges": 0,
  "repaired_ranges": 0,
  "repaired_shards": 0,
  "first_pass_cpu_us": 0,
  "repair_cpu_us": 0,
  "coordinator_cpu_us": 0,
  "disk_read_bytes": 0,
  "network_bytes": 0,
  "exact_topk_match": true
}
```

==================================================
10. E17 — CHEAP STAGED EXPERIMENTS AND KILL GATES
==================================================

Do not start with a 138M corpus rebuild.

--------------------------------------------------
E17a — Candidate-level opportunity test
--------------------------------------------------

Reuse existing local shard candidate artifacts where available.

For each query and shard:

- Obtain the exact local ordered top K.
- Preserve the original shard and document IDs.
- Preserve the original score conversion.
- Compute the true global top K.

Simulate local retrieval depths:

m ∈ {2, 4, 8, 16, 24, 32, 48, 64, 160}.

For each m:

- Merge the shallow results.
- Compute the provisional global threshold.
- Record which shards could still contribute.
- Compute the exact number of global winners per shard.
- Record the number of potentially unresolved shards.
- Record the shallow pool's global recall@160.
- Determine how often an ordinary fixed local depth loses candidates.

This is an opportunity analysis only.

Candidate files cannot reveal actual MaxScore CPU savings.

They can establish whether the distribution of winners makes the proposed approach promising.

If no suitable existing shard-local artifacts are available, create them on modest v1 subsets.

Do not infer real shard topology solely by hashing already globally truncated top-160 results.

--------------------------------------------------
E17b — Correctness tests
--------------------------------------------------

Run:

- At least 10,000 randomized reference cases.
- At least 10,000 randomized Rust cases.
- Exhaustive small-index differential tests.
- Adversarial tie cases.
- Real train2k queries on multiple shards.

Acceptance:

Exactly zero top-K ID mismatches.

Exactly zero score mismatches under the baseline score representation.

Exactly zero unaccounted omissions.

All uncertain cases must invoke the safe repair fallback.

Any unexplained mismatch blocks performance adoption.

--------------------------------------------------
E17c — Real CPU feasibility
--------------------------------------------------

Use existing v1 subsets or a deterministic sharded subset of v1.

Prefer:

300K.
1M.
3M.
8.8M if feasible without exceeding disk limits.

Use a manageable number of real logical shards:

2, 4, 8 and 16 as feasible.

Generate one partition configuration at a time.

Delete only your own reproducible temporary intermediates after their results are safely recorded.

Compare:

B0:
Current search, local K=160 per shard.

B1:
Shallow local collection plus full-shard repair.

B2:
Shallow collection with retained heap and range-ending threshold certificates.

B3:
Shallow collection with retained heap and tighter omission certificates.

B4:
Existing standard local top-K with optimally implemented server-local merging.

The comparison against B4 is important because network savings from ordinary server-local aggregation should not be credited to E17.

Use identical selected ranges, queries, scoring and physical placement assumptions.

Measure:

- First-pass CPU.
- Repair CPU.
- Total CPU.
- CPU per global query.
- Number of fully scored candidates.
- Threshold trajectory.
- Block skips.
- Repair rate.
- Candidate communication.
- Disk read bytes.
- Additional memory.
- Median latency.
- p95 latency.
- p99 latency.
- Exactness.

--------------------------------------------------
E17d — Transfer
--------------------------------------------------

Only after E17c demonstrates useful real CPU gains:

- Evaluate the method on the existing 14-shard v2 setup where feasible.
- Preserve exactly the original 14-shard scoring configuration.
- Compare global candidates against the exact routed baseline.
- Measure actual CPU and repair behavior.

For production-scale timing:

Use representative 105M shards where available and justified.

Preserve a distinction between:

- Measurements using real partitions.
- Simulated shard fan-out.
- Projected production operation.

Do not create 953 copies of the same shard and claim independently measured 100B performance.

==================================================
11. E17 — NUMERIC PREDICTIONS
==================================================

These are proposed research predictions to commit before evaluation.

Quality:

Exact agreement with the routed reference:

100%.

Ranked document-ID mismatches:

0.

Additional judge evaluations:

0.

Additional page-side neural passes:

0.

Additional persistent index bytes/page:

0 for the initial implementation.

At approximately 14 shards with m around 23:

Expected total first-stage CPU relative to local K=160:

0.70–1.05×.

Expected fraction of logical shards requiring repair:

0–35%.

Expected reduction in fully scored candidates:

5–40%.

At 64 or more simulated logical partitions, conditional on actual measured smaller-scale behavior:

Expected total first-stage CPU:

0.55–0.95×.

Expected fraction of logical shards requiring repair:

0–15%.

These high-shard-count predictions are exploratory projections until physically validated.

The shallow candidate-row reduction can be much larger than the CPU reduction.

Do not confuse them.

--------------------------------------------------
E17 primary acceptance
--------------------------------------------------

Require:

1. Exact candidate identity.

2. Identical final judge scores and ranking on a deterministic replay.

3. At least 10% median total first-stage CPU improvement against the strongest correct ordinary baseline on a meaningful real multi-shard configuration.

4. No more than 10% p99 end-to-end latency regression after accounting for additional rounds.

5. No unpriced persistent structures.

6. No material increase in combined I/O that invalidates the compute savings.

7. A measured or defensibly modeled improvement in maximum sustainable QPS or deployment cost.

If the ordinary whole-shard repair baseline performs equally well, report that outcome.

The tighter certificate mechanism requires its own ablation to establish incremental value.

If the complete implementation is slower, publish the negative result.

Do not change m based on held-out relevance results.

==================================================
12. E17 OPTIONAL RESEARCH EXTENSION — BOUNDED CERTIFICATE STORAGE
==================================================

Only investigate this if precise omission certificates materially improve replay efficiency but generate excessive temporary metadata.

For each skipped region, retain:

- Start document ID.
- End document ID.
- Admissible upper bound.
- Estimated replay cost.

A certificate for two adjacent regions may be merged safely by taking the maximum of their upper bounds.

This increases the probability of unnecessary replay but preserves correctness.

The research opportunity is to choose which adjacent certificates to merge under a fixed metadata budget.

Let:

U_a, U_b = upper bounds.

C_a, C_b = estimated replay costs.

U_merged = max(U_a, U_b).

Let F(u) estimate the probability that the eventual global threshold T is at or below u.

Estimate F from training queries only, using a comparable query-normalized score domain.

Expected additional replay cost from merging:

Delta =
    (C_a + C_b) × F(U_merged)
    − C_a × F(U_a)
    − C_b × F(U_b).

Repeatedly merge the adjacent pair with the smallest estimated Delta until the memory budget is met.

The prediction model affects only efficiency.

The merged certificate must always use the true conservative maximum bound.

Therefore, an incorrect probability prediction can cause extra work, but cannot invalidate retrieval correctness.

Compare:

- One certificate per visited range.
- Exact uncompressed certificate trace.
- Fixed equal-size certificate groups.
- Cost-aware bounded certificate groups.

Use this only if there is an actual measured problem worth solving.

This is a possible additional novel contribution, subject to literature verification.

==================================================
13. TURN SAVED CPU INTO BETTER QUALITY
==================================================

If E17 succeeds, do not use the savings exclusively to reduce cost.

Evaluate whether the saved work can be reinvested into better candidate recall.

The current approximate routed search sacrifices meaningful relevance.

A faster distributed candidate-generation strategy may allow additional ranges at the same total CPU budget.

Define the following configurations:

A:
Fixed 4/64 routing with current K=160 collection.

B:
Fixed 4/64 routing with E17.

C:
E15 adaptive routing with ordinary collection.

D:
E15 adaptive routing with E17.

E:
E15 adaptive routing plus E17, with the routing budget increased under the original CPU allowance.

Use train2k to select the increased-budget policy.

Do not choose the final budget using dev or TREC test scores.

For each configuration report:

- Relevance.
- Recall@160.
- Oracle nDCG@10.
- Query CPU.
- Repair work.
- Judge cost.
- Total infrastructure cost.
- Sustainable QPS.
- Gap to exhaustive E13g.

This is the central research opportunity.

A method that both preserves exact distributed candidate merging and enables a better routing-quality frontier is more valuable than a small isolated micro-optimization.

==================================================
14. OPTIONAL E18 — ADAPTIVE JUDGE DEPTH USING EXISTING LOGITS
==================================================

If E16 still cannot meet the judge-side capacity target, an inexpensive additional diagnostic is authorized.

Do not begin a large neural retraining project.

Use existing E13g candidate pools and judge logits.

The question is:

How much judge work can be avoided on easy queries without materially reducing relevance?

Candidate judge depths:

32, 64, 96, 128 and 160.

For each training query, replay the ranking produced by reranking only the first k lexical candidates.

Use the actual stored query-document logits.

Do not use a deeper candidate's neural score when evaluating a shallower configuration.

First calculate the fixed-depth quality and cost curves.

Then calculate an optimistic training-only oracle for selecting k per query under an aggregate judge budget.

If the oracle has little opportunity, stop.

If there is useful opportunity, train a small policy using inexpensive features available before reranking:

- Query length.
- Query IDF distribution.
- Lexical score gaps.
- Lexical rank-score concentration.
- Routing confidence.
- Selected range count.
- Number of matched query terms.
- Distinct lexical evidence coverage.

Optional two-stage variant:

Judge the first 32 candidates.

Use their logits and lexical features to decide whether to stop or continue to 64, 96, 128 or 160.

Reuse all previous forward-pass results.

Account for additional scheduling and synchronization.

Do not assume batching efficiency is constant as candidate count changes.

The production policy must never inspect the scores of candidates it decided not to evaluate.

--------------------------------------------------
E18 predictions
--------------------------------------------------

Mean judge depth:

100–145 candidates.

Total judge-compute reduction:

8–35%.

Quality change against full E13g:

−.010 to +.005 per evaluation set.

Additional query-policy overhead:

0–0.2 ms per global query.

--------------------------------------------------
E18 acceptance
--------------------------------------------------

Require:

- At least 15% measured effective judge-work reduction.
- No individual evaluation-set loss greater than .005.
- Continued passage and production document quality acceptance.
- Stable queue behavior.
- A real reduction in required GPUs or meaningful additional QPS.

E13g's document quality margin is narrow.

The adaptive policy must continue to satisfy the original absolute document gate.

A reduction in average judge depth that invalidates the document-quality requirement is a failure.

Treat adaptive reranking depth as an established research direction. Do not claim the basic technique as novel.

==================================================
15. THE MOST IMPORTANT DELIVERABLE — DERIVE THE SCALING LAWS
==================================================

The Firecrawl challenge explicitly asks for scaling laws.

We need a dedicated, reproducible scaling-law report.

Create or improve:

SCALING.md

and supporting scripts.

The report must distinguish at least six separate scaling dimensions.

--------------------------------------------------
15.1 Storage scaling
--------------------------------------------------

For each architecture fit:

IndexBytes(N) = a × N^b.

Also fit the more interpretable form:

IndexBytes(N) =
    fixed_overhead
    + bytes_per_page × N
    + vocabulary_overhead(N).

Measure:

- Posting bytes.
- Dictionary bytes.
- Block metadata.
- Navigation fields.
- Routing metadata.
- Prefix payload.
- Prefix metadata.
- Text-store bytes.

Evaluate whether constant bytes/page is adequately supported.

Do not assume vocabulary and fixed overhead scale exactly linearly.

Report:

- Fitted parameters.
- Confidence intervals.
- Residuals.
- Held-out prediction error.
- Predicted storage at 1B, 10B and 100B.

--------------------------------------------------
15.2 Query CPU scaling
--------------------------------------------------

Fit a model containing:

- Shard size N.
- Retrieval depth K.
- Range budget B.
- Effective RAM per page R.
- Query length.
- Relevant term-frequency characteristics.

A candidate descriptive model is:

log(T_cpu) =
    beta_0
    + beta_N × log(N)
    + beta_K × log(K)
    + beta_B × log(B)
    + beta_R × log(R)
    + query_features
    + selected interactions.

Avoid fitting more parameters than the number of independent observations supports.

Begin with simple competing models.

Compare:

- Linear in N.
- Power law in N.
- Power law with retrieval-depth interaction.
- Piecewise RAM-sensitive model.

Do not pool incompatible hardware measurements without an explicit hardware effect.

Do not confuse CPU time with disk waiting.

Report the effect of data size separately from the effect of memory pressure.

--------------------------------------------------
15.3 Distributed scaling
--------------------------------------------------

Model the actual production strategy.

If shard size remains approximately constant as collection size grows:

S(N) = ceil(N / shard_size).

The approximate total CPU work per uncached query is:

CPU_total(N) =
    sum over searched logical shards of local CPU work
    + router CPU
    + coordinator CPU
    + prefix handling
    + repair CPU.

For a homogeneous approximation:

CPU_total(N) =
    S(N) × T_shard(N_shard, K, B, R)
    + T_global
    + T_repair.

If E17 is used:

CPU_total(N) =
    S(N) × T_shallow(N_shard, m(S), B, R)
    + E[repair_work]
    + T_coordinator.

The E17 scaling hypothesis is that increasing shard count permits smaller initial local depths while preserving the exact global result through certification.

Measure how far this compensates for additional shard fan-out.

Do not claim an asymptotic improvement without supporting measurements.

In particular, when m reaches its minimum, the fixed-depth benefit eventually saturates.

--------------------------------------------------
15.4 Quality scaling
--------------------------------------------------

For each method and evaluation set:

Fit the existing preregistered linear model against log10 corpus size.

Additionally compare a small number of justified alternatives where sufficient data exists.

Report:

- Absolute quality.
- Advantage over exhaustive BM25.
- Advantage over FINAL.
- Difference from exhaustive E13g.
- Recall@160.
- Oracle ceiling.
- Judge ordering loss.

Fit slopes on actual corpus sizes.

Use paired-query bootstrap resampling.

Keep the query sample identical across all sizes inside each bootstrap replicate.

Do not combine v1 and v2 into one continuous quality curve without accounting for the different collections, queries and judgments.

Report the extrapolation distance explicitly.

--------------------------------------------------
15.5 Hardware-constrained throughput scaling
--------------------------------------------------

Calculate the maximum sustainable QPS as the minimum of independently established capacity limits.

For a fleet configuration:

QPS_max =
    min(
        QPS_CPU,
        QPS_disk_bandwidth,
        QPS_IOPS,
        QPS_network,
        QPS_judge,
        QPS_coordinator,
        QPS_other_required_services
    ).

Use a consistent definition of:

- Average QPS.
- Peak multiplier.
- Cache hit rate.
- CPU utilization.
- SMT gain.
- GPU availability.
- Latency requirements.

Do not apply the two-times peak margin twice through separate utilization multipliers.

Reference calculation:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Capacity:
    index_servers: int
    cores_per_server: float
    smt_gain: float
    judge_gpus: int
    gpu_pairs_s: float
    judge_depth: float
    peak_multiplier: float
    cache_hit: float
    index_cpu_seconds_per_miss: float
    disk_bytes_per_miss: float
    disk_ops_per_miss: float
    disk_bytes_s_per_server: float
    disk_ops_s_per_server: float
    network_bytes_per_miss: float
    fleet_network_bytes_s: float
    coordinator_qps_uncached: float
    gpu_usable_fraction: float = 1.0
    unavailable_gpus: int = 0


def capacity_limits(c):
    miss_fraction = 1.0 - c.cache_hit

    if not 0.0 < miss_fraction <= 1.0:
        raise ValueError("Invalid cache assumption")

    if c.peak_multiplier <= 0:
        raise ValueError("Invalid peak multiplier")

    normalizer = miss_fraction * c.peak_multiplier

    cpu_capacity = (
        c.index_servers
        * c.cores_per_server
        * c.smt_gain
    )

    gpu_count = max(
        0,
        c.judge_gpus - c.unavailable_gpus,
    )

    def limit(capacity, demand):
        if demand == 0:
            return float("inf")
        if demand < 0:
            raise ValueError("Negative demand")
        return capacity / demand / normalizer

    limits = {
        "cpu": limit(
            cpu_capacity,
            c.index_cpu_seconds_per_miss,
        ),
        "disk_bandwidth": limit(
            c.index_servers * c.disk_bytes_s_per_server,
            c.disk_bytes_per_miss,
        ),
        "disk_iops": limit(
            c.index_servers * c.disk_ops_s_per_server,
            c.disk_ops_per_miss,
        ),
        "network": limit(
            c.fleet_network_bytes_s,
            c.network_bytes_per_miss,
        ),
        "judge": limit(
            gpu_count
            * c.gpu_pairs_s
            * c.gpu_usable_fraction,
            c.judge_depth,
        ),
        "coordinator": (
            c.coordinator_qps_uncached / normalizer
        ),
    }

    bottleneck = min(limits, key=limits.get)

    return {
        "limits": limits,
        "bottleneck": bottleneck,
        "average_qps": limits[bottleneck],
    }
```

This reference is a first-order capacity calculation.

Use effective measured service demand and explicitly modeled headroom.

Do not use raw hardware maximums without justification.

The final accepted sustainable QPS must also satisfy the queueing and tail-latency tests.

A resource inequality establishes a capacity ceiling, not a complete latency guarantee.

--------------------------------------------------
15.6 Cost scaling
--------------------------------------------------

At minimum report:

N ∈ {
    300K,
    1M,
    3M,
    8.8M,
    10M,
    105M,
    138M,
    1B,
    10B,
    100B
}.

Mark which collection and hardware support each measurement.

For each applicable scale report:

- Required persistent storage.
- Logical shard count.
- Index servers.
- Index RAM.
- Index CPU.
- Physical disk demand.
- Network demand.
- Judge GPUs.
- Page encoding GPUs.
- Crawlers.
- Text-storage machines.
- Other services.
- Complete cost.
- Maximum sustainable QPS.

Do not fabricate measurements for untested points.

Use interpolation and projection labels explicitly.

==================================================
16. MAXIMUM QPS UNDER THE $30K BUDGET
==================================================

This is now a mandatory deliverable.

The previous report suggests E13g may remain under budget at approximately 67 q/s in one cost view.

Investigate the actual maximum under the updated measurements.

Do not merely divide $30,000 by the price at 50 q/s.

The fleet has discrete server counts.

Storage, RAM and fixed costs influence its operating point.

Implement a discrete configuration search.

Suggested pseudocode:

```python
def find_best_configuration(
    architectures,
    server_counts,
    gpu_counts,
    scenarios,
    budget=30_000,
):
    feasible = []

    for architecture in architectures:
        for servers in server_counts:
            for gpus in gpu_counts:

                config = build_configuration(
                    architecture,
                    servers,
                    gpus,
                )

                if not storage_placement_fits(config):
                    continue

                if not ram_region_supported(config):
                    continue

                if not quality_gate_passes(config):
                    continue

                cost = complete_monthly_cost(config)

                if cost >= budget:
                    continue

                scenario_results = {}

                for scenario in scenarios:
                    scenario_results[scenario.name] = (
                        sustainable_qps(
                            config,
                            scenario,
                        )
                    )

                nominal = scenario_results["nominal"]
                conservative = min(
                    scenario_results.values()
                )

                feasible.append({
                    "configuration": config,
                    "monthly_cost": cost,
                    "nominal_qps": nominal,
                    "conservative_qps": conservative,
                    "scenarios": scenario_results,
                })

    return sorted(
        feasible,
        key=lambda row: (
            -row["conservative_qps"],
            -row["nominal_qps"],
            row["monthly_cost"],
        ),
    )
```

Use the actual cost function, including services that may scale with traffic.

If monthly cost depends on QPS, evaluate it at every tested QPS.

Use binary search only if monotonicity has been verified.

Otherwise use a discrete grid.

Evaluate at least:

- 25 q/s.
- 35 q/s.
- 40 q/s.
- 50 q/s.
- 60 q/s.
- 65 q/s.
- 70 q/s.
- 75 q/s.
- 80 q/s.
- 90 q/s.
- 100 q/s.
- Higher values if any valid architecture supports them.

Refine the boundary around the best feasible configuration.

Report four winners:

A. Lowest monthly cost at 50 average q/s.

B. Highest nominal average QPS below $30,000.

C. Highest conservative average QPS below $30,000.

D. Highest retrieval quality achievable at 50 average q/s below $30,000.

Do not assume these are the same configuration.

Also report:

monthly_queries =
    average_qps × 86400 × 30.

cost_per_million_queries =
    monthly_cost / monthly_queries × 1,000,000.

At 50 q/s and $30,000/month:

129.6 million queries/month.

Approximately $231.48 per million queries.

Calculate the actual achieved value for each candidate.

Include the cost of all required support infrastructure.

==================================================
17. DISTRIBUTED NETWORK AND TAIL-LATENCY AUDIT
==================================================

The official AX102 and GEX45 configurations list approximately 1 Gbit/s networking as a baseline.

Verify the exact production configuration and pricing.

Do not assume an unlimited internal high-speed network.

A 1 Gbit/s link has approximately 125 MB/s of theoretical line-rate capacity before protocol overhead.

Consider the naive distributed candidate-return scheme.

953 shards × 160 rows × 12 bytes

≈ 1.83 MB per uncached query.

At 60 peak uncached queries/s:

≈ 109.8 MB/s of raw candidate payload.

That could approach the capacity of a single coordinator connection.

Actual encoding and topology may differ.

Measure or calculate the real payload.

By contrast, if approximately 22 serving index hosts perform local top-160 aggregation before sending results:

22 × 160 × 12 × 60

≈ 2.53 MB/s.

This demonstrates why hierarchical merging can be economically important even before E17.

Implement or validate server-local aggregation as an ordinary baseline.

Include:

- Query dispatch bytes.
- Candidate response bytes.
- Prefix fetch requests.
- Prefix fetch responses.
- Global threshold messages.
- Repair responses.
- Result serialization.
- Connection overhead.
- Protocol overhead.
- Replication traffic.
- Index maintenance traffic.

Do not multiply every shard response by both replicas if only one replica is queried.

For latency, distinguish:

Total CPU work across all nodes.

Maximum simultaneously required node completion time.

Coordinator processing.

Network travel.

Queue waiting.

GPU inference.

Tail latency in a distributed search depends on stragglers.

Do not estimate global p99 using the median single-shard execution time.

Simulate at least:

1. Independent per-node latency samples.

2. Correlated slowdowns representing shared resource pressure.

3. One slow participating node.

4. One unavailable serving node with replica failover.

5. Bursty incoming traffic.

6. Degraded result-cache hit rate.

Use logical shard assignment to physical servers.

Do not treat 953 shards as 953 independent physical machines.

==================================================
18. VALIDATE THE SCALING-LAW PREDICTIONS
==================================================

A fitted curve is insufficient by itself.

We need out-of-sample predictive evidence.

For every scaling law where data permits:

1. Fit the model using the smaller measured scales.

2. Predict the largest measured scale without fitting it.

3. Record the predicted value and interval.

4. Compare with the actual value.

5. Report absolute and relative prediction error.

Examples:

Fit 300K, 1M and 3M.

Predict 8.8M.

Fit smaller FineWeb shards.

Predict 105M.

Use the v2 ladder as a separate transfer evaluation.

Do not combine heterogeneous datasets casually.

When the model form is chosen after observing historical results, label the validation retrospective.

For future genuinely unseen scale points, preregister predictions before measurement.

Proposed engineering calibration targets:

- Storage prediction error ≤10%.
- Query CPU prediction error ≤25%.
- Compressed-prefix bytes/page prediction error ≤15%.
- Correct identification of the dominant resource constraint.
- Quality extrapolation reported with uncertainty rather than a guaranteed bound.

These are new research targets, not retroactive acceptance criteria.

Recognize that the E14b 257.94 versus 218.43 result itself demonstrates the importance of external validation.

==================================================
19. THE COMPLETE INFRASTRUCTURE AUDIT
==================================================

The Firecrawl challenge concerns infrastructure for an actual web search engine.

Ensure the final model accounts for the complete required system.

Check:

1. Crawl throughput.

2. Crawl bandwidth and request overhead.

3. Page parsing.

4. Deduplication.

5. Refresh schedule.

6. Page-side encoders.

7. Index generation.

8. Index merging.

9. Replication.

10. Temporary rebuild space.

11. Text storage.

12. URL and document metadata.

13. Prefix storage.

14. Query routing.

15. Distributed merging.

16. GPU judging.

17. Cache infrastructure.

18. Network.

19. Failure headroom.

20. Operationally necessary monitoring or coordination.

The previous refresh assumptions imply approximately:

100B / (180 × 86400)
+
5B / (30 × 86400)

≈ 8,359 page operations/s.

Verify whether the head refresh overlaps the base refresh and whether the current model intentionally counts both.

Preserve the existing assumptions in the frozen view.

For each service, estimate required throughput under the production schedule.

Report any requirement that has no supporting measurement.

Do not silently assume that a 100B corpus is static forever.

==================================================
20. GENUINE ENGINEERING DELIVERABLE — A WORKING SEARCH DEMO
==================================================

Once the experiments are progressing or waiting on background jobs, inspect the existing web UI and serving path.

The project already has se serve.

Improve the demonstration only where it directly helps prove the engineering work.

A hiring manager should be able to run a small reproducible version of the engine and understand what it is doing.

The ideal demo supports:

- Entering a query.
- Reviewing ranked results.
- Switching between the available measured architectures.
- Seeing lexical scores.
- Seeing evidence selected from a document.
- Seeing judge scores.
- Seeing the routing budget.
- Seeing retrieval depth.
- Seeing search latency broken down by stage.
- Comparing fixed versus adaptive routing where available.

For E17, expose:

- Local shallow depth.
- Number of certified ranges.
- Number of repaired ranges.
- Number of candidates transmitted.
- Whether the result matches the exact routed baseline.

Do not invent relevance judgments or fabricate timing data.

Clearly distinguish real local measurements from projected production metrics.

If copyrighted or restricted evaluation corpora cannot be redistributed, provide a small permitted fixture or reproducible indexing instructions.

Do not deploy an external public service.

The demo should remain local and free.

Do not prioritize cosmetic frontend work over the scientific experiments.

==================================================
21. REPOSITORY DELIVERABLES
==================================================

Suggested files, adapted to actual repository conventions:

E17.md
E17-RESULTS.md
E18.md if executed
SCALING.md
CAPACITY.md
COSTS.md
LEDGER.md
REPORT.md
README.md

Suggested implementation files:

python/e17_reference.py
python/e17_opportunity.py
python/e17_evaluate.py
python/fit_scaling.py
python/fleet_placement.py
python/capacity_frontier.py

crates/se/src/certified.rs
crates/se/src/shard_merge.rs

scripts/e17-reference.sh
scripts/e17-benchmark.sh
scripts/scaling.sh
scripts/capacity.sh

GitHub workflows only where justified by a completed lower-cost feasibility experiment.

Preserve deterministic seeds.

Preserve immutable experiment manifests.

Add tests for:

- Candidate artifact provenance.
- Exact distributed merging.
- Certificate validity.
- Ranking ties.
- Empty shards.
- Local/global score conversion.
- CPU unit conversion.
- Replica-aware storage capacity.
- Whole-shard placement.
- Cost-model integer boundaries.
- GPU capacity.
- Query-cache accounting.
- Missing evidence files.
- Duplicate byte accounting.

Run relevant test suites and CI.

Do not undertake a large unrelated refactor.

==================================================
22. ORDER OF EXECUTION WHILE I AM AWAY
==================================================

PHASE 1 — Current experiments

Finish E13c, E15 and E16.

Repair the candidate-pool mismatch.

Complete the large-scale compression audit.

Reprice 44 servers immediately.

PHASE 2 — Deployment verification

Implement whole-shard placement.

Calculate complete CPU, RAM, disk and network feasibility.

Evaluate six through nine judge GPUs.

Determine whether nine GPUs now fit under $30,000.

Calculate nominal and conservative QPS.

PHASE 3 — E17 feasibility

Complete the focused literature review.

Write and commit E17 preregistration.

Run the Python reference tests.

Run the candidate-level opportunity study.

Proceed to the Rust implementation if justified.

PHASE 4 — E17 systems implementation

Implement bounded shallow and retained heaps.

Implement conservative range certificates.

Implement selective repair.

Validate exactness against real queries.

Measure total CPU including repair and communication.

Only then evaluate tighter omission bounds.

PHASE 5 — Quality reinvestment

Combine successful E15 and E17 components.

Assess whether saved CPU permits more ranges and improved relevance.

Run v2 transfer only after meaningful v1 evidence.

PHASE 6 — Conditional E18

Only investigate adaptive judge depth if GPU serving remains economically binding.

Use existing logits for the cheapest opportunity analysis first.

PHASE 7 — Scaling and portfolio

Produce the complete scaling laws.

Produce the maximum-QPS frontier.

Produce the deployment uncertainty table.

Improve the reproducible demo.

Update the report and README.

Regenerate tables from scripts.

Verify tests and CI.

==================================================
23. AUTONOMOUS DECISIONS
==================================================

You are authorized to make the following decisions without asking me again.

IF E15 PASSES AFTER CORRECTING QUERY COVERAGE:

Promote it to the preferred routing research candidate and proceed with appropriate transfer testing.

IF E15 FAILS AFTER CORRECTION:

Preserve the failed result and continue with fixed routing.

Do not tune on held-out test results.

IF E16 PROVIDES A QUALITY-PRESERVING SPEEDUP:

Adopt the optimized path where its performance advantage is reproducible.

IF E16 FAILS:

Retain the original judge and proceed with the 44-server economic investigation.

IF 44 SERVERS AND NINE GPUS FIT:

Evaluate the full existing robustness suite immediately.

This may resolve the previous GPU redundancy failure.

IF 44 SERVERS FAIL BY A SMALL STORAGE MARGIN:

Investigate realistic placement, measured byte variance and the existing compression infrastructure.

Do not reduce replication or silently increase storage fill.

IF THE 44-SERVER CONFIGURATION FAILS CPU:

Prioritize E17 and adaptive routing efficiency.

IF THE 44-SERVER CONFIGURATION FAILS NETWORK:

Prioritize physical-server-local merging and request aggregation.

IF THE 44-SERVER CONFIGURATION FAILS DISK:

Prioritize measured readahead and I/O optimization.

IF E17 CANNOT PRESERVE EXACTNESS:

Do not adopt it.

Diagnose the missing bound or incorrect score conversion.

Retain correctness-first fallback behavior.

IF E17 IS EXACT BUT SLOWER:

Publish the negative result.

Do not repeatedly change parameters using test data.

IF E17 IMPROVES CPU:

Evaluate both higher QPS and increased routing quality under the original CPU budget.

IF ONE EXPERIMENT IS WAITING:

Continue independent useful work on the cost model, tests, scaling laws, documentation or other authorized implementation.

IF A GITHUB ARTIFACT EXPIRES:

Use reproducible reconstruction only when justified by the experiment's existing evidence.

Do not download a huge replacement corpus locally.

IF A TECHNICAL FAILURE OCCURS:

Diagnose and retry through a safer or more reliable implementation.

Do not stop the entire research program because one branch encounters an engineering issue.

IF EVERYTHING SCIENTIFICALLY USEFUL IS COMPLETE:

Stop and provide the final report.

Do not artificially keep experiments running.

==================================================
24. RESOURCE AND SAFETY REQUIREMENTS
==================================================

The budget remains $0.

No rented servers.

No paid APIs.

No paid GPUs.

No cloud services requiring billing activation.

No manual Colab dependency.

Laptop:

RTX 3050, 4 GB VRAM.

WSL2 approximately 7.7 GB RAM.

Do not exceed safe RAM limits.

Prefer memory-capped processes for substantial local tasks.

Maximum approximately 10 GB of additional active local disk usage.

Check D: and WSL disk availability regularly.

Remember that the dynamically growing WSL virtual disk consumes physical D: capacity.

Do not download the full MS MARCO v2 corpus locally.

Use existing artifacts and streaming runner workflows.

Use only permitted free GitHub Actions resources.

Do not launch unnecessary duplicate jobs.

Do not use multiple concurrent repository writers.

Do not destroy irreplaceable experimental evidence.

Do not force-push or rewrite existing Git history.

Do not modify unrelated projects or system security settings.

Continue using the existing authorized repository workflow.

Preserve every frozen registration and historical result.

==================================================
25. FINAL REPORT REQUIRED WHEN I RETURN
==================================================

I want the following decision report.

A. CURRENT BEST RESULT

- Best quality-valid architecture.
- Best nominal monthly cost.
- Best conservative monthly cost.
- Maximum nominal average QPS below $30,000.
- Maximum conservative average QPS below $30,000.
- Peak QPS.
- Dominant bottleneck.

B. UPDATED E13g STORAGE

- Why 257.94 became 218.43.
- Whether 217.0 is production-realistic.
- Complete bytes/page.
- Whole-shard placement.
- Whether 44 servers are genuinely feasible.

C. E15 ADAPTIVE ROUTING

- Corrected candidate coverage.
- Final held-out relevance results.
- CPU cost.
- Confidence intervals.
- Remaining approximation-quality gap.

D. E16 JUDGE SERVING

- Baseline throughput.
- Best optimized throughput.
- Numerical equivalence.
- Required GPUs.
- One-GPU-down result.
- Bursty p99.
- Updated economic effect.

E. E17 DISTRIBUTED RETRIEVAL

- Closest prior work.
- What is potentially novel.
- Correctness result.
- Number of differential tests.
- CPU savings.
- Repair rates.
- Additional disk work.
- Communication.
- Tail latency.
- Sustainable QPS improvement.
- Whether the method is worth adopting.

F. SCALING LAWS

- Storage equation.
- Query CPU equation.
- Quality equation.
- Distributed scaling equation.
- Disk and network equations.
- Sustainable throughput equation.
- Cost equation.
- Held-out predictive errors.
- Confidence intervals and uncertainty.

G. REQUIREMENT COMPLIANCE

Answer explicitly:

1. Is the search engine actually implemented and runnable?

2. What is the largest measured collection?

3. What is the largest measured real-web index?

4. Can the engine serve 50 average q/s under $30,000 according to the complete model?

5. What is the maximum sustainable QPS?

6. Does it survive the original robustness scenarios?

7. Does it meet the BM25 non-inferiority requirement?

8. Does it meet own-ranker parity?

9. Which remaining deployment assumptions are unverified?

10. What evidence would falsify the 100B-page projection?

H. REPRODUCIBILITY

- Latest commit.
- Workflow IDs.
- Test results.
- Reproduction commands.
- Experiment manifests.
- Prediction ledger.
- Remaining local artifacts.
- Any incomplete or running work.

I. NEXT RESEARCH DECISION

Recommend the next three research directions only after completing the authorized work.

Rank each by:

- Estimated relevance improvement.
- Estimated QPS improvement.
- Expected monthly savings.
- Probability of success.
- Engineering hours.
- Experimental cost.
- Scientific novelty.

Do not begin an unrelated large research project without another decision.

==================================================
26. FINAL RESEARCH STANDARD
==================================================

The ultimate deliverable should be strong enough to withstand review by an experienced search infrastructure engineer.

A reviewer should be able to inspect the repository and understand:

- Why each architectural decision was made.
- Which alternative methods were rejected.
- Exactly how the index works.
- Exactly how a query is executed.
- Why ranking results are correct.
- Where approximation occurs.
- How much each stage costs.
- How the engine scales.
- Why the predicted fleet is sufficient.
- Which measurements support the prediction.
- Which uncertainties could invalidate it.

Do not present a laptop experiment as a physical 100-billion-page deployment.

The strongest honest outcome is a working retrieval engine, measured scaling laws, rigorous multi-shard validation, and a defensible, falsifiable 100B-page infrastructure projection below the target budget.

The latest compression result may already have solved the previous storage and nine-GPU cost problem.

E15 may have materially improved search quality.

E16 may improve serving capacity.

E17 may introduce a genuinely valuable distributed retrieval contribution.

The most exciting possibility is that these improvements compound:

- Smaller index representation.
- Fewer required servers.
- Better routing decisions.
- Less unnecessary distributed retrieval work.
- Faster judge serving.
- Higher sustainable QPS.
- Improved retrieval quality under the same budget.

Verify each contribution independently before combining them.

You have authorization to proceed through this entire plan without waiting for my return.

Make the best engineering decisions supported by the evidence.

Preserve the failures.

Measure the successes.

Maximize useful research progress.

Proceed now.
