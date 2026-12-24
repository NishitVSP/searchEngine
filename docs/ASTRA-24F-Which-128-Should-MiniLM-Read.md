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
