# E10 review and next steps (external reviewer, 22 Dec 2026)

Received from the external design reviewer after stages 0-4. It is committed verbatim, **before** any of these were seen:
- the judged-document prefix test (run 51017392422 was still running);
- routed W at 138M;
- stage-5 timing.

The D4 gates, the routed-v2 predictions, the prefix pricing rule and E11's predictions below are frozen from this commit. Applying D4 to results already observed (stages 0-4) is **post hoc**. E10.md, E10-ADDENDUM.md and the original D3 verdict (W not promoted) stay unchanged.

---

# Astra's Research Review — E10 Results, W Adoption, and E11 Proposal

The following is Astra's complete research review and recommendations based on the results of our E10 implementation through Stage 4.

## Executive Summary

My decision is to promote W to the primary research baseline immediately, while withholding formal deployment adoption until the prefix, routed-v2 and web-cost tests pass. Keep FINAL as the historical incumbent and reproducible control.

W has established a compelling engineering advantage. The original E10 experiment still failed its preregistered acceptance criteria. Both conclusions belong in the report.

| Decision | Recommendation |
|---|---|
| Working retrieval architecture | W |
| Formal adoption under original D3 | FAIL, unchanged |
| Revised engineering acceptance | Conditional on three remaining tests |
| E10 substitution exchange | Retire |
| Next research experiment | E11, cross-shard lexical feedback at candidate selection |
| $30k claim | Promising projection, still unverified |

This review used the supplied measurements and public research literature only. No checkout, WSL or running jobs were accessed.

---

# 1. Adopt W or keep FINAL?

Choose W as the successor architecture, subject to the remaining validation.

I would revise my original engineering recommendation while preserving the original experimental verdict.

The evidence is unusually consistent.

| Comparison | DL19 | DL20 | Dev |
|---|---:|---:|---:|
| W − FINAL, full | +.038 | +.056 | +.066 |
| W − FINAL, routed | +.023 | +.065 | +.041 |

At 138M passages, full W also leads FINAL by +.054 / +.062.

W wins all 30 measured comparisons, with a minimum advantage of .020. These comparisons share queries and nested collections, so they are correlated observations rather than 30 independent experiments.

The economics favor W as well.

| Average load | FINAL | W | Savings |
|---|---:|---:|---:|
| 50 q/s | $31,492 | $28,922 | $2,570 (8.2%) |
| 100 q/s | $50,580 | $45,676 | $4,904 (9.7%) |

At 50 q/s, W costs just $103/month more than the original BM25 base while delivering substantially better measured relevance.

## 1.1 Where my original gates went wrong

D3.3 is a legitimate approximation-quality requirement.

It answers how much relevance routing sacrifices. Its failure matters independently of whether W is the better architecture.

D3.5 was too strong as a replacement criterion.

Requiring a nonnegative advantage slope on every series conflates two questions.

- Is this method better than the incumbent across the measured operating range?
- Does this method solve retrieval degradation with corpus growth?

W provides strong evidence for the first and insufficient evidence for the second.

One qualification concerning FINAL itself.

Its own routed gaps are .130/.119/.072, so it clearly fails own-ranker parity.

Under the literal D3.5 formula, however, comparing FINAL against itself produces a zero slope by definition.

That asymmetry is another reason to separate replacement and scaling criteria.

## 1.2 Revised acceptance rule for future experiments

I would preregister the following as D4, keeping D3 untouched.

| Gate | Pass criterion |
|---|---|
| D4.1 — Validity | Reproduce the controls within .001 and use matched candidate-generation conditions. |
| D4.2 — Replacement quality | At every measured size, set and mode, candidate − incumbent ≥ −.010. At the largest size of each ladder, require ≥ +.010 on every set and mode. |
| D4.3 — Statistical evidence | On the decisive new routed-v2 endpoints, require paired bootstrap one-sided 97.5% lower bounds above −.010 on both sets, using 10,000 resamples. |
| D4.4 — Economics | Complete projected cost below $30,000 at 50 q/s and below the contemporaneous incumbent at both loads. Include live routing and judge capacity. |
| D4.5 — Scaling | Report every slope and confidence interval. Reserve the claim of improved scaling for the original nonnegative relative-slope criterion. |
| D4.6 — Owner requirement | Report own-ranker parity independently. Require it before claiming compliance with that interpretation. |

An inconclusive confidence bound leaves statistical acceptance pending.

IMPORTANT: Applying D4 to the results already observed is post hoc.

Say so explicitly.

Freeze D4 before seeing the remaining results. Its application to unseen measurements is prospective, although those measurements still share some previously evaluated queries.

I would describe W today as the preferred experimental architecture, with formal cost and transfer validation pending.

---

# 2. Which interpretation of the 0.01 target should lead?

Lead with own-ranker parity.

That is the cleaner measurement of approximate-search fidelity.

The report should display both interpretations prominently.

| Metric | DL19 | DL20 | Dev |
|---|---:|---:|---:|
| W full | .742 | .691 | .372 |
| W routed | .597 | .581 | .275 |
| Routed − exhaustive BM25 | +.091 | +.104 | +.091 |
| Routed − exhaustive W | −.145 | −.110 | −.097 |
| Minimum routed score for own parity | .732 | .681 | .362 |

My recommended headline wording is:

> At 8.8 million passages, routed W exceeds exhaustive BM25 by 0.091–0.104 across three evaluation sets. Routing reduces relevance by 0.097–0.145 relative to exhaustive W, exceeding the project's 0.01 approximation tolerance. The projected infrastructure cost is $28,922/month at 50 queries/s, pending web-scale timing validation.

There is also a mathematical distinction worth documenting.

A literal absolute difference of ≤.010 from BM25 fails when W improves by .091.

The useful BM25 criterion is one-sided non-inferiority, allowing improvements of any magnitude.

Until the owner resolves the interpretation, the project has demonstrated BM25 non-inferiority and failed own-ranker parity.

---

# 3. Remaining required tests, in order

These are required for my revised engineering recommendation.

The original D3 rejection is already established.

## Test 1 — Finish the prefix gate

This is the cheapest decisive test and is already running.

For each document evaluation set independently, require:

S_96 ≥ max(S_192, S_480) − 0.010

If 96 fails, evaluate:

S_192 ≥ S_480 − 0.010

on both sets.

Select the shortest passing length.

### Stop rule

If 96 fails, suspend the $30k adoption claim immediately.

The longer-prefix economics below already exceed the target under the current layout.

The FineWeb experiment is diagnostic.

Report top-10 overlap, rank changes and missing query terms, but do not use agreement with the 480-token judge as an independent measure of relevance.

---

## Test 2 — Routed v2, starting at 138M

This is required because the affordable W configuration is routed and the existing large-scale W evidence is exhaustive.

I would run the largest size first.

Only complete the smaller routed ladder if that endpoint passes.

### Cheap implementation

Reuse the existing 14-way v2 partition and shard-local statistics.

1. Train one fresh historical-style routing model on v1 train2k using the original training protocol. Freeze it for every shard and size.

2. On each runner, reuse or reconstruct its graph-bisected shard with 64 ranges.

3. Compute route features for every DL21/DL22 query. Apply the same frozen model locally.

4. Search four ranges within each of the 14 shards. Do not select four global shards.

5. Produce W top 160 and FINAL top 200 locally, using their respective threshold settings.

6. Merge scores using the existing shard-score conversion and deterministic tie-breaking.

7. Judge only the globally selected candidates. Apply FINAL's standardization over its global candidate set.

With 129 queries, the maximum output per mode at depth 200 is only:

14 × 129 × 200 = 361,200 candidate rows.

W needs 20,640 global judge evaluations.

The expensive part is rebuilding the shard indexes if they were discarded.

Record the actual visited ranges.

If threshold behavior causes differing visits, additionally compare both rankers over identical fixed four-range selections to isolate the effect of the judge.

### Predictions for routed 138M

| Metric | DL21 | DL22 |
|---|---:|---:|
| W | .490–.570 | .335–.420 |
| W − FINAL | +.015–.065 | +.015–.070 |

These are new estimates, nested inside the earlier W prediction ranges.

### Pass rule

- W beats routed FINAL by ≥.010 on each set.
- W is ≥ exhaustive BM25 −.010 on each set.
- D4.3 passes.
- Report own-ranker gaps separately, with .649/.492 as the required parity scores if the full controls reproduce.

If either point-estimate gate fails, stop adoption.

If only the statistical gate is inconclusive, retain W as an experimental candidate.

Complete 3M and 10M with the same procedure to recover the missing routed slopes.

A negative relative slope remains a disclosed scaling failure.

---

## Test 3 — Stage 5 capped-RAM web timing

This is the decisive economic experiment.

Run 105M-page shards on the free runners, with the production pruning configuration and actual stored prefix layout.

Stream the build, avoid duplicate complete indexes, and check available runner space before each merge.

Measure both 12% and 5% index residency.

The latter is particularly important because 46 servers with two replicas imply roughly 23 servers' RAM per logical copy.

For a 593-byte page layout, including the existing ancillary fields assumed in the model:

Residency = (23 × 128 GB) / (100B × 593 B)
          ≈ 5.0%

That is before allowing for operating-system and application overhead.

Use five interleaved repetitions, identical queries, BM25 and FINAL controls, and measure:

- Live routing feature extraction and model inference.
- First-stage search.
- Prefix gathering, including page faults and random reads.
- Coordinator merge and transfer overhead.
- Single-thread and concurrent throughput.
- Judge queues under sustained and peak miss traffic.

The timing budget is tighter than the headline bill suggests.

Under the supplied model, 48 index servers are affordable.

Fifty exceed the target with the remaining W assumptions unchanged.

Maximum affordable CPU ratio:

r_max = [48 × 16 × 1.31 × 0.5]
        / [50 × 0.6 × 0.526 × 100 × 0.322]

r_max = 0.9900

The measured .911 ratio therefore allows only 8.67% additional relative CPU cost.

The equivalent 105M-page shard budget is approximately:

0.9900 × 0.526 × 0.322 × 105
= 17.61 ms

### Stop rule

Use the conservative maximum of:

- The existing ratio.
- Both capped-RAM relative timings.
- The absolute timing converted to the model's units.

Charge coordinator and routing work exactly once.

Reject the $30k claim if:

- The resulting complete fleet costs ≥$30,000.
- Peak queues are unstable.
- The required layout cannot be served at the modeled residency.

A runner CPU is still a proxy for an AX102.

Retain that transfer uncertainty and the assumed SMT gain as explicit sensitivities.

---

# 4. Which prefix length should be priced?

Price the shortest one passing the document gate.

Using the new laptop measurements, I would estimate GEX45 throughput by preserving the measured length ratios relative to the assumed 4,000 pairs/s at 96.

T_L = 4000 × (T_3050,L / 2987)

| Prefix | Extra bytes/page | RTX 3050 pairs/s | Estimated GEX45 pairs/s |
|---|---:|---:|---:|
| 96 | 194 | 2,987 | 4,000 |
| 192 | 386 | 1,683 | 2,254 |
| 480 | 962 | 689 | 923 |

The storage increment is:

Extra bytes/page = 2 + 2L

Using the supplied cost-model assumptions, keeping the .911 first-stage ratio and the same judge redundancy convention, I calculate the following projections.

| Prefix | Index servers 50/100 | Judge GPUs 50/100 | 50 q/s | 100 q/s |
|---|---:|---:|---:|---:|
| 96 | 46 / 90 | 4 / 6 | $28,922 | $45,676 |
| 192 | 56 / 90 | 6 / 10 | $33,195 | $46,880 |
| 480 | 96 / 96 | 12 / 22 | $49,685 | $52,696 |
| FINAL | — | — | $31,492 | $50,580 |

These are arithmetic projections from the supplied model inputs.

I have not executed the pricing script.

The important finding is that 192 tokens makes storage binding at 50 q/s.

Even granting it the full 4,000 pairs/s judge throughput would leave approximately $32,593/month.

Consequently:

### 96 passes

Continue with W.

### 192 passes and 96 fails

Price W192 honestly at approximately $33.2k.

Retain FINAL under the current cost constraint.

### Only 480 passes

Reject the fixed-prefix W architecture for this deployment budget.

The GEX45 estimates remain assumptions.

The measured RTX 3050 numbers substantially strengthen the length sensitivity calculation, while leaving the absolute GEX45 transfer unverified.

---

# 5. Retire E10's exchange

Retire it.

I would authorize no further proposer variant within E10.

The coverage result is actually evidence that the proposer is insufficiently selective.

It attempted substitutions on 97.2% of queries, far beyond the predicted upper bound.

The observed precision is 39%, with an approximate Wilson 95% interval of 30–49%, conditional on independent sampling and treating the supplied labels as correct.

Passing the original gate would require reversing at least 21 of the 100 judgments.

The defects also span three different mechanisms.

| Failure | Can a cheap filter fix it? |
|---|---|
| Stem fragments | Often |
| Entity substitutions | Sometimes |
| Context-dependent sense changes | Unreliably |

A better tokenizer or entity blacklist might remove obvious errors.

There is little evidence that it would yield sufficient remaining coverage and precision simultaneously.

Most importantly, W has already created a stronger opportunity.

I would spend the next research cycle on recovering relevant pages excluded from the judge's candidate budget.

The honest experimental conclusion is that B2 failed its eligibility test.

The exchange algorithm itself remains unevaluated because the experiment correctly stopped before construction.

---

# 6. One new experiment — E11, cross-shard lexical feedback

## Hypothesis

Documents discarded during global merging contain useful candidates that can be identified cheaply through independently repeated lexical evidence from other shards.

The opportunity exists because a distributed BM25 search already produces many more local candidates than the final judge receives.

At 14 shards, W can generate up to:

14 × 160 = 2,240 local candidates per query.

Only 160 reach MiniLM.

I propose using the existing local results to improve selection of those 160 slots.

---

## Research position and novelty

The nearest ideas are positional pseudo-relevance feedback, which weights terms by proximity to query words, and adaptive retrieval, which uses evidence from initially retrieved documents to find further candidates.

Relevant prior work:

1. Lv and Zhai, Positional Relevance Model for Pseudo-Relevance Feedback.

https://timan.cs.illinois.edu/czhai/pub/sigir10-prm.pdf

2. Rathee et al., Quam, WSDM 2025.

https://arxiv.org/abs/2410.20286

The proposed contribution combines three constraints.

1. Evidence must come from shards other than the candidate's own shard.

2. A contextual term must be supported near two distinct query terms on two distinct donor shards.

3. Only candidates already returned by ordinary distributed retrieval may enter the fixed judge budget.

I did not identify this exact combination in the literature I checked.

Its novelty is plausible and incremental.

I would avoid claiming priority until a wider prior-art review accompanies a positive result.

---

## E11.1 — Representation

Reuse W's stored 96-token prefixes.

- Additional persistent bytes/page: 0.
- Additional page-side neural inference: 0.
- Additional inverted lists: 0.
- Additional judge evaluations/query: 0.
- Training: none.

Preserve source shard ID, global BM25 rank and external document ID for every merged candidate.

---

## E11.2 — Candidate selection

Freeze these constants before any evaluation.

| Parameter | Value |
|---|---:|
| Local BM25 depth | 160 |
| Global working pool | 320 |
| Protected BM25 ranks | 1–128 |
| Feedback documents | 1–32 |
| Background documents | 65–96 |
| Context window | ±5 lexical tokens |
| Maximum replacements | 32 |
| Judge depth | 160 |

For each query, execute the following algorithm.

### Step 1 — Merge candidates

Merge the ordinary shard-local results.

Keep up to 320 unique documents.

Verify that the first 160 reproduce W exactly.

The resulting 320 are the best candidates from the available local pools.

They need not equal an exhaustive global top 320.

### Step 2 — Extract contextual terms

Retrieve their prefixes.

Reconstruct whole words from WordPieces, apply the existing lexical analyzer and exclude:

- Query terms.
- Stopwords.
- Purely numeric terms.
- Words shorter than three characters.

Deduplicate identical normalized prefixes for feedback counting.

### Step 3 — Collect cross-shard evidence

For each non-query term z, record occurrences within five words of each distinct analyzed query term.

For a candidate d from shard s, define:

h_s(z) = Number of distinct feedback documents outside shard s containing z near a query term.

b_s(z) = Corresponding background count.

Exclude feedback documents with the same normalized prefix as d.

A term qualifies only if two feedback documents from distinct shards outside s support it near two different query terms.

### Step 4 — Calculate contextual weight

For each qualifying term:

w_s(z) = min(
    2,
    max(
        0,
        log2((1 + h_s(z)) / (1 + b_s(z)))
    )
)

Set the weight to zero if the support condition fails.

For each candidate, take the maximum qualifying weight among terms appearing near any query word in its prefix.

C(d) = max over qualifying z in d of w_s(z)

Use zero for an empty maximum.

### Step 5 — Select candidates

Preserve ranks 1–128.

Rank candidates 129–320 by ascending:

r'(d) = r_BM25(d) / 2^(C(d)/2)

Break ties by original BM25 rank and document ID.

Select the first 32 of this reordered tail.

Send the resulting 160 documents to the unchanged MiniLM judge.

A candidate at rank 280 with maximum contextual support receives effective rank 140.

An unsupported candidate keeps its original rank.

For queries with fewer than two distinct eligible query terms, return W unchanged.

---

## Why this might work

Consider the query:

"engine overheating at idle"

Independent high-ranked documents may associate "fan" with "engine" and "overheating".

A lower-ranked passage explaining radiator fan failure could contain strong contextual evidence despite weak exact BM25 matching.

Cross-shard agreement is intended to suppress idiosyncratic top-result language.

The background sample penalizes generic vocabulary.

Protecting 128 slots limits damage when feedback drifts.

The principal failure modes are:

- Repeated spam across shards.
- Insufficient contextual vocabulary in short prefixes.
- Genuinely relevant documents that never reach the local pools.

Be precise about the objective.

E11 attacks effective first-stage recall at the fixed 160-document judge budget.

It cannot recover anything outside the merged working pool.

---

## E11.3 — Preregistered predictions

These are speculative predictions, deliberately modest.

| Measurement | Prediction |
|---|---:|
| Queries with at least one replacement | 35–75% |
| Mean replacements/query | 3–14 |
| DL21 138M ΔRecall@160 | +.003 to +.015 |
| DL22 138M ΔRecall@160 | +.002 to +.012 |
| DL21 138M ΔnDCG@10 vs W | −.002 to +.010 |
| DL22 138M ΔnDCG@10 vs W | +.001 to +.014 |
| Routed 138M ΔRecall@160 | +.002 to +.015 |
| Relative first-stage CPU | 1.01–1.05× W |
| Slope of recall advantage per 10× | −.001 to +.006 |
| Additional persistent bytes/page | 0 |

One correction to the underlying scaling argument is important here.

Ordinary Recall@160 is not a numerical upper bound on nDCG@10.

A pool can contain relatively few of all relevant documents and still include the highest-grade ten.

Measure an actual oracle ceiling by sorting the candidate pool according to qrel grade, computing DCG@10 and dividing by the collection's ideal DCG@10.

On dev, also measure hit rate at 160.

---

## E11.4 — Ordered experiments and kill gates

### A. Opportunity test, CPU only

During the routed-v2 experiment, preserve the local top 160 before global truncation.

Compute the recall and oracle ceilings for:

- W160.
- The merged working pool of 320.

Stop if either 138M evaluation set has less than .005 additional achievable Recall@160, even under oracle selection with the first 128 protected.

There is no reason to implement a selector where its maximum achievable gain is negligible.

### B. Selector test, before neural judging

Implement the exact selection algorithm in Python.

Compare three equal-budget pools:

1. W160.

2. E11.

3. E11 with the cross-shard and two-distinct-query-term requirements removed, retaining the feedback counts.

The third is an ablation of the proposed mechanism.

Require at 138M:

1. Absolute Recall@160 improvement ≥.005 on both sets.

2. No reduction in oracle nDCG@10 on either set.

3. Mean recall improvement over the ablation ≥.002 across the two sets.

Fail any condition and retire E11.

### C. Judge test

Reuse existing W logits and score only newly admitted documents.

Require final nDCG@10 improvement ≥.003 on both 138M sets, with no regression greater than .005 on any smaller-ladder endpoint.

Then test routed v2 with the same fixed parameters.

Require positive recall gains on both routed sets and no final nDCG reduction exceeding .005.

For a claim of improved scaling, require nonnegative OLS slopes of E11−W Recall@160 on both v2 sets.

Publish paired bootstrap intervals even if the point-estimate gates pass.

Treat statistical superiority as a separate claim.

### D. Systems test

Implement the successful selector in Rust at the coordinator.

Require:

- Measured total overhead ≤5% of W first-stage CPU.
- Stable peak throughput.
- A complete projected bill below $30k.

---

## E11.5 — Resources and cost

For one v2 size and mode, global prefix storage is approximately:

129 × 320 × 194 = 8.0 MB

All three sizes and both modes need approximately 48 MB of these prefixes, plus identifiers and metadata.

The worst additional judge workload for one size and mode is:

129 × 32 = 4,128 pairs

assuming existing scores are reused.

| Resource | Estimate |
|---|---:|
| New laptop disk | <1 GB with compact candidate artifacts |
| Laptop RAM | <2 GB streaming by query |
| Laptop GPU | <0.1 h for candidate judgments |
| Additional runner work | Candidate extraction during existing shard evaluation |
| Python implementation | 6–10 engineer hours |
| Rust implementation, conditional | 8–16 engineer hours |

If the original local results were discarded, obtaining them requires rerunning the shard search.

Piggyback on the planned routed-v2 evaluation.

At serving time, the extra 160 prefixes amount to:

160 × 194 = 31,040 logical bytes per cache miss.

Random I/O can be substantially larger.

Measure it, including the extra gather and coordinator round trip.

At the upper predicted 5% CPU overhead:

r = .911 × 1.05
  = .95655

The corresponding projection under the existing W96 assumptions is approximately:

- $29,657/month at 50 q/s.
- $47,144/month at 100 q/s.

That leaves very little operational margin.

E11 should survive only if its relevance improvement is measurable and its live overhead stays small.

---

# 7. Protocol audit

| Issue | Verdict | Required treatment |
|---|---|---|
| Saved E5d router at every v1 size | Material deviation | Preserve results as a frozen-router transfer experiment. Repeat the routed ladder with the preregistered fresh train2k control. |
| Labels by implementing assistant | Validity limitation | Publish sampled pairs, instructions and labels. Disclose implementer involvement. Independent relabeling is useful if anyone disputes the rejection. |
| CPU MiniLM on v2 | Acceptable under the specified CPU-backend allowance | Record model revision, tokenizer, precision, batching, truncation and tie behavior. Check a fixed sample against CUDA. |
| Title + body for document test | Defensible for the existing document-loader protocol, with a transfer caveat | Disclose precisely what consumes the prefix. Replay body-only judging on the same candidate IDs before generalizing to body-only web prefixes. |
| Continuing after failed D3.3 | Exploratory continuation | Record that later stages were run for diagnostic and comparative evidence after the original acceptance path had failed. |
| Pricing with --router_ms=0 | Incomplete deployment validation | Include live feature computation, router inference and prefix access in Stage 5, charging each exactly once. |

Three further reporting details matter.

## First — Verify the DL21 slope

Verify the DL21 slope using unrounded values.

A displayed +.000 is insufficient to establish a nonnegative preregistered slope.

## Second — Separate W and E10 predictions

Distinguish the W-specific prediction intervals from any slope predictions inherited from E10.

Only intervals explicitly frozen for W should count toward W's prediction hit rate.

## Third — Retain the ladder qualification

Subsets that preserve judged documents measure sensitivity to additional distractors under a controlled construction.

They do not establish an unconditional scaling law for naturally sampled web collections.

---

# Final recommendation

My strongest recommendation is to keep the project narrative honest about what has emerged.

E10's proposed novel mechanism failed.

Its simpler control W substantially improved the engine.

The remaining unresolved research problems are:

1. Routing fidelity.
2. Web-length transfer.
3. Candidate recall at scale.

That is already a credible research-engineering outcome.

E11 is worth one tightly budgeted experiment, after the current prefix and routed-transfer evidence is available.

Preserve the frozen E10 preregistration and original verdict.

Any revised acceptance criteria must be documented separately, explicitly identifying retrospective and prospective evaluations.

All new experiments must have their numeric predictions and decision rules committed before execution, with misses reported publicly.
