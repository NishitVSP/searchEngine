# REGISTRY 28D-E67 · How often can routing change the first relevant result after a fixed reranker?

Registered 2026-12-29 (campaign T0 17:47:58 UTC) before any E67 statistic is collected. An offline measurement
algorithm on the training 1,600 only; no production speed credit; the 400, dev, DL and v2 stay sealed to E67. Machine
copy: `docs/registry-28d-e67.json`.

## Question and families

For each training query, the exact histogram over all legal action vectors (one action per shard) of: first judged
positive at reranked rank 1-10, a positive present below rank 10, or no positive in the global lexical top K = 160.
From it: best RR@10 (per-query maximum), uniform-over-legal-vectors expected RR@10, and the share of vectors that
improve, tie or lose against B. Oracle choices use qrels and cannot be served.

- **X** (exactly E63's choices): per shard B (stay) or A (replace B's last range by the first R3-only native range);
  shards without a proposal keep both labeled choices (a dummy no-op), giving 2^14 masks. X1: stay plus exactly one real
  proposal.
- **T** (conserved budget): I0 order at Q frozen; per shard stay, donate the last range (b ≥ 2, delta −1) or receive
  the next eligible range (1 ≤ b < n, delta +1); only stay on an unbounded budget, empty domain or fallback; Σ delta = 0.
  T1: no movement or one donor/receiver pair (≤ 183 allocations); Tall: every balanced assignment with at most one ±1
  per shard (≤ 616,227). T needs two extra exact v1 replays (b − 1 and b + 1 prefixes) with E63-local.

Keys: lexical L = (−int(score) × binary64 unit, shard, internal_doc); reranking V = (−saved MiniLM logit, L). Same
document must have the same L in every action (conflicts refuse). Exact for fixed documentwise scores only.

## Algorithm

Count vectors by two uniquely determined documents: p, the last document of the merged lexical K, and t, the first
judged positive in that head under V. For a pivot p keep, on p's owner, only actions containing p; take each action's
local prefix W (L ≤ L(p)); exactly K rows across the prefixes ⇔ p is the global K-th. For each positive t with
L(t) ≤ L(p): t's owner must hold t within W, and every action with a positive u in W with V(u) < V(t) is rejected; h =
members of W with V < V(t), capped at J = 10. Sparse integer DP over shards with state (balance, edits, count, h);
total legal counts by (balance, edits) without document conditions give the no-positive bin by subtraction, cross-checked
by a second pivot pass forbidding positives. Exact integers (Python), RR numerators as 2520 / r.

## Validation and gates

Brute force on ≥ 500 seeded synthetic cases (seed 67019; 1-7 shards, varying K and J, ties, unequal units, no positive,
many positives, p = t, same and different owners, a positive only after a competing shard changes, unreachable,
saturated, no-op, dummy, illegal actions), all bins, totals and witnesses; detection of a dropped owner check, a reversed
tie and an admitted unbalanced vector. Real data: all X masks of the first two roster queries and the first two
B-positive queries; T1 on the whole panel by an independent enumerator; Tall by enumeration on two queries. Score only
the union up to the latest feasible cutoff; seal rosters and hashes in Git before scoring or opening labels; cap 100,000
new pairs or 45 GPU minutes (X alone if X + T would exceed it). Gate for any method claim: complete panel, zero
mismatches, exact baseline and the nine-rescue control, exact total masses, every best witness replays, no leakage.

## Forecasts (inclusive; `runs/phase28d/e67.json`)

| ID | Path | Interval |
|---|---|---|
| E67-F01 | synthetic.mismatches | [0, 0] |
| E67-F02 | X.best_minus_B_mrr | [.001, .040] |
| E67-F03 | X.uniform_minus_B_mrr | [−.012, .002] |
| E67-F04 | T1.additional_positive_bearing | [3, 60] |
| E67-F05 | Tall.best_minus_B_mrr | [.002, .065] |
| E67-F06 | Tall.uniform_minus_B_mrr | [−.012, .004] |
| E67-F07 | X.share_of_oracle_gain_from_B_positive | [.20, 1.00], unscored if the denominator is zero |
| E67-F08 | Tall.queries_oracle_beats_B | [10, 350] |
| E67-F09 | new_judged_pairs (both families) | [0, 60,000] |
| E67-F10 | Tall.reference_histogram_differences | [0, 0] |

Paired whole-query intervals: sorted IDs, xorshift32 seed 48051, 20,000 draws (descriptive; training data). Up to eight
active hours across the campaign; never displaces a production replication.
