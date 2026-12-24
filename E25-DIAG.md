# E25-DIAG: why DL22 falls with corpus size (preregistration, 23 Dec 2026, 19:10 UTC)

Directive: [docs/astra-directive-2026-12-24.md](docs/astra-directive-2026-12-24.md) §9.

**Inputs:** the e19v2 (run 51359687625; 138M) and e19v2ladder (run 51368879797; 3M, 10M) result artifacts, with merged runs, qrels, the judge and gather files.

**Decomposition:** per query, 1 − J_Q = (1 − O_H) + (O_H − O_Q) + (O_Q − J_Q), with the full-query IDCG, and slopes over log10 size.

**Bootstrap:** 10,000 draws, seed 2401, shared query resampling across sizes.

**Forecasts** (quoted): D1 DL22 H oracle decline 0.025-0.13 over 3M → 138M; D2 H ordering-loss change −0.04 to +0.08; D3 under 10% of Q160 candidates exceed 240 WordPieces at 138M; D4 the class-collapse change in the DL22 Q slope −0.020 to +0.020 per decade; D5 138M DL22 O320 − O160 0.005-0.080.

**Untestable cells stay untested.** For example, the duplicate-class mapping if absent, or O320 if the deeper pools were deleted.

## Results (23 Dec 2026, committed 19:35:57 UTC as a052a67)

[python/e25_diag.py](python/e25_diag.py) reproduces e19v2's reported quality for every policy, size and set (difference 0.0000 in all 24 cells). Data: [runs/phase24-dec/dl22/e25.json](runs/phase24-dec/dl22/e25.json).

**DL22, 76 queries (3M → 10M → 138M; slope per decade, 95% bootstrap interval):**

| Term | 3M | 10M | 138M | Slope |
|---|---:|---:|---:|---:|
| J_Q (deployed policy, judged) | 0.5807 | 0.5574 | 0.4647 | −0.072 [−0.097, −0.047] |
| 1 − O_H: candidate shortfall of the full-domain top 160 | 0.1125 | 0.1518 | 0.2871 | **+0.107 [+0.085, +0.131]** |
| O_H − O_Q: routing-induced opportunity change | 0.0271 | 0.0390 | 0.0566 | +0.017 [−0.003, +0.039] |
| O_Q − J_Q: ordering loss on Q's pool | 0.2797 | 0.2518 | 0.1917 | −0.053 [−0.073, −0.034] |
| Recall of grade ≥ 2 in H's top 160 | 0.355 | 0.294 | 0.163 | |
| Judged share of Q's pool (top 160) | 0.631 | 0.513 | 0.290 | |
| Judged share of Q's judged top 10 | 0.999 | 0.988 | 0.904 | |

DL21 (53 queries) has the same shape and is smaller:
- J_Q −0.017 per decade;
- candidate shortfall +0.057 [+0.041, +0.074];
- routing −0.005 (not significant);
- ordering −0.036.

**Reading:**
1. **The decline is entirely on the candidate side.** As the corpus grows, relevant passages are pushed out of the BM25 top 160 by more lexical competitors. Routing's share is small and not significant. The judge's ordering loss shrinks, because there is less left to order.
2. **The ladder overstates the production loss.** It holds every judged passage plus random filler, so judged passages are a much larger share of the 3M corpus than of the 138M one. At 138M:
   - 71% of Q's pool and 9.6% of its judged top 10 are unjudged, and score as non-relevant;
   - so absolute 138M nDCG is a lower bound;
   - so slopes over judged-enriched subsets are not a production scaling law.
   The quality contract compares routed with exhaustive at a fixed corpus, and is unaffected.
3. **Duplicates are not a driver.** Near-duplicate pairs (5-word shingle Jaccard ≥ 0.85) in Q's top 10 are about 1 per query at all three sizes (0.92, 1.09, 1.09).
4. **Evidence length is not a driver.** At 138M, 0.04% of DL22 Q160 candidates exceed 240 WordPieces, 0.17% exceed 192 and none exceed 480. MS MARCO v2 passages are short.
5. **Depth is the largest candidate-side lever.** The H pool's oracle at 138M rises with depth (certified pools, where every shard's 160th local score lies below the merged cutoff: 98.7% of queries at 320, 93.4% at 640):

| Depth | 160 | 320 | 640 |
|---|---:|---:|---:|
| O_H | 0.713 | 0.781 | 0.827 |

**Forecasts:**

| # | Forecast | Measured | Result |
|---|---|---|---|
| D1 | DL22 H oracle decline 3M → 138M of 0.025-0.13 | 0.175 | **missed** (larger) |
| D2 | H ordering-loss change of −0.04 to +0.08 | −0.088 | **missed** (shrank more) |
| D3 | under 10% of Q160 candidates > 240 WordPieces at 138M | 0.04% | held |
| D4 | class-collapse change in the Q slope | | not evaluated: no official duplicate-class mapping (shingle proxy flat) |
| D5 | 138M DL22 O320 − O160 of 0.005-0.080 | +0.068 | held |

**D6, the depth lever's judged value** (registered in a052a67 at 19:35:57 UTC, before the run):
- Running the same MiniLM judge on H's certified ranks 161-320 at 138M (all texts are present) will move DL22 J_H by **+0.000 to +0.030** and DL21 J_H by **−0.010 to +0.020** at depth 320.
- A depth-320 judge doubles GPU work per miss, about 7 more GPUs (≈ $2.5k/month in view A). So it is a Pareto point, not a free gain.

### D6 result (committed 19:43 UTC)

The same MiniLM judge code (`e19v2.py judge`) was run on 11,276 new pairs, ranks 161-320 of H's certified pools at 138M, on CPU in 2 min 54 s. 300 already-judged control pairs reproduce their logits within 6e-6. Data: [runs/phase24-dec/dl22/e25-depth.json](runs/phase24-dec/dl22/e25-depth.json).

| Set (certified queries) | J_H, depth 160 | J_H, depth 320 | Gain [95% CI] | Wins / losses |
|---|---:|---:|---:|---:|
| DL22 (75 of 76) | 0.5036 | **0.5400** | **+0.036 [+0.016, +0.058]** | 38 / 23 |
| DL21 (52 of 53) | 0.6584 | 0.6580 | −0.000 [−0.022, +0.019] | 16 / 12 |

**Forecasts:**

| # | Forecast | Result |
|---|---|---|
| D6 | DL22 +0.000 to +0.030 | **missed** (larger) |
| D6 | DL21 −0.010 to +0.020 | held |

**Reading:**
- A deeper judge pool recovers part of DL22's candidate shortfall at 138M.
- It does nothing on DL21.
- It was measured for the exhaustive H domain only. The routed Q at depth 320, the v1 sets (dev, DL19, DL20) and the judge cost (about twice the GPU work per miss) are unmeasured.
- So it is a candidate Pareto point, not an adoption.

### D7: the depth lever for the deployed routed policy (registered before the run)

The same procedure as D6, on E21-Q's own routed pools: Q's per-shard top-160 runs, a certified merged top 320, and the same MiniLM judge.

**Forecast:**
- DL22 J_Q at depth 320 − J_Q at 160 is **+0.000 to +0.035**;
- DL21 is **−0.010 to +0.020**;
- on certified queries only.

### D7 result

11k new pairs were judged; 300 controls reproduce their logits within 6e-6. Data: [runs/phase24-dec/dl22/e25-depth-Q.json](runs/phase24-dec/dl22/e25-depth-Q.json).

| Set (certified queries) | J_Q, depth 160 | J_Q, depth 320 | Gain [95% CI] | Wins / losses | Forecast |
|---|---:|---:|---:|---:|---|
| DL22 (75 of 76) | 0.4684 | **0.4937** | **+0.025 [+0.008, +0.045]** | 35 / 17 | held |
| DL21 (53 of 53) | 0.6066 | **0.6202** | **+0.014 [+0.0003, +0.028]** | 15 / 11 | held |

For the deployed routed policy, a 320-deep judge pool improves both v2 sets at 138M, and both intervals exclude zero.

**Price** (frontier arch `m4d320`):
- twice the judge pairs and the coordinator's evidence work;
- index CPU +20% as a labelled assumption: K = 320 per shard is unmeasured.

| Profile | 50 q/s, nominal | Max q/s under $30k (A / B) | Combined stress at 50 q/s |
|---|---:|---:|---:|
| fixed | **$28,202.56 (46 + 12)**, +$1,505.53 over depth 160 | 61.1 / 80.9 | $32,776 |
| legacy | $31,331.56 | | |

**This is a Pareto point, not a replacement.** Before adoption it needs:
- the v1 sets (dev, DL19, DL20);
- a measured K = 320 shard cost.

### D8: depth 320 on top of the larger budget (registered before the run)

The same procedure as D7, on Q3's routed pools (E21-Q + 3, from the e23v2 run 51450408776).

**Forecasts** for Q3 at depth 320 − Q3 at 160, on certified queries:
- DL22 **+0.000 to +0.035**;
- DL21 **−0.010 to +0.020**.

The combined point (Q3, depth 320) − Q at depth 160 is reported descriptively.

### D8 result

11k pairs; controls within 8e-6. Data: [runs/phase24-dec/dl22/e25-depth-Q3.json](runs/phase24-dec/dl22/e25-depth-Q3.json).

| Set (certified) | Q at 160 | Q3 at 160 | **Q3 at 320** | Q3 320 − Q3 160 [95% CI] | H at 160 (whole shard) |
|---|---:|---:|---:|---:|---:|
| DL21 (53) | 0.6066 | 0.6327 | **0.6500** | +0.0173 [+0.0019, +0.0357] | 0.6604 |
| DL22 (75) | 0.4684 | 0.4707 | **0.4954** | +0.0246 [+0.0080, +0.0433] | 0.5027 (76 queries) |

**The two levers add up.** Against the deployed Q, the combined point gains DL21 +0.043 and DL22 +0.027. It comes within about 0.010 (DL21) and 0.007 (DL22) of the whole-shard judged ranker.
- That approaches the original own-ranker target (within 0.01 of exhaustive) on v2, measured on certified queries.
- v1 (dev, DL19, DL20) has not been measured at depth 320.

**Price** (frontier arch `m4b320`, fixed profile):

| Load | Bill |
|---|---|
| 50 q/s nominal | **$29,670.88 (50 + 12)** |
| combined stress | $35,713 |

Max q/s under $30k: 52.0 / 74.1.

**Labelled assumptions:**
- +19.5% routing work (the v1 measurement; production measurement e19b 51458133055 is running);
- +20% CPU for K = 320 per shard (unmeasured).

**Forecasts:**

| Forecast | Measured | Result |
|---|---|---|
| DL22 +0.000 to +0.035 | +0.0246 | held |
| DL21 −0.010 to +0.020 | +0.0173 | held |

### Correction (24 Dec 2026, 03:40 UTC, directive 24E §2; the results above are preserved)

**Equal depth:**
- H/320 against Q3/320: DL22 H leads by +0.031 to +0.057 under coverage bounds. DL21 is unresolved (−0.004 to +0.014).
- The D8 sentence "within about 0.010 (DL21) and 0.007 (DL22) of the whole-shard judged ranker" compared depth 320 with H at depth 160. As a same-ranker parity claim for DL22 it is **retracted**.

**The DL22 diagnosis:**
- The decomposition describes the decline in known relevant candidates on these judged-enriched subsets. It cannot establish the magnitude or the direction of the bias on the open web.
- Unjudged-document effects on nDCG are not a guaranteed lower bound, because IDCG can change.
- The duplicate proxy covers the top 10 only.
- The length result holds for these passages only.
- D4 stays unevaluated.

**Future certification** (24E §5.6) must reject absent shard manifests or missing qid records. A union shorter than the requested depth counts as complete only if every local list is proven exhausted.
