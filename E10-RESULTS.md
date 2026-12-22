# E10 results

Measurements against [E10.md](E10.md) and [E10-ADDENDUM.md](E10-ADDENDUM.md), whose predictions stay unchanged. Every miss and deviation is recorded here.

## Stage 0a: the frozen proposer on DL19, DL20 and dev (22 Dec 2026)

[scripts/e10-stage0.sh](scripts/e10-stage0.sh) `a`, proposer per E10 B2: doc-v2-mini at revision 4345ba9, CPU fp32, one thread. Run data: [runs/phase10-e10/stage0](runs/phase10-e10/stage0).

| Set | Queries | Disabled | No pair | Accepted |
|---|---:|---:|---:|---:|
| DL19 | 43 | 0 | 1 | 42 (97.7%) |
| DL20 | 54 | 0 | 2 | 52 (96.3%) |
| dev | 6,980 | 6 | 186 | 6,788 (97.2%) |

**Blind review of 100 accepted dev proposals** (sampled per the addendum, seed 10101; query and replacement only; changed or ambiguous entities count as wrong): **39 preserve intent** ([labels](runs/phase10-e10/stage0/review.tsv)).
- **Good:** largest → biggest, phone → telephone, born → birth, children → kids, allow → permit, forecast → predict.
- **Bad:**
  - stem fragments: impeach → imp, volatility → vol, alternator → alter;
  - changed entities: Adventure Time → excursion, Philadelphia → Pennsylvania, William Whyte → bill;
  - wrong senses: international wires → electric, body hives → nest;
  - unrelated: insulin → diabetes, chalk paint → pencil.

**Gates:**
- coverage, ≥ 1,396 of 6,980: **pass** (6,788);
- precision, ≥ 60 of 100: **fail** (39).

**By the addendum's rule, E10's exchange stops here, and W runs alone** (BM25 top 160 re-ranked by MiniLM on 96-token prefixes, against FINAL). No pools, cells or router are built.

**Predictions (addendum, 0a):**

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Coverage on dev | 20-70% | 97.2% | **no** |
| Precision | 60-85% | 39% | **no** |

**Deviation:** the labels were made by the implementing assistant, not the project owner, blind to all retrieval results. The owner can relabel [review.tsv](runs/phase10-e10/stage0/review.tsv); the gate would need 21 more of the 61 rejected items to pass.

**Why it likely failed:** doc-v2-mini was trained to expand *documents* with words they imply, not to propose interchangeable query words, and E10 B2 runs it in reverse on queries. Its strongest activations removed by deleting a word are mostly that word's own fragments and its associations, not its synonyms.

## Stage 0, W: BM25 top 160 + MiniLM on 96-token prefixes (22 Dec 2026)

[scripts/e10-w.sh](scripts/e10-w.sh) on all 8,841,823 v1 passages.
- **Pipeline:** BM25 top 160, over the whole index or routed to E7b's 4/64 ranges. MiniLM-L6 (revision fbf9045, fp16, batch 32) reads `[CLS] query[:29] [SEP] passage[:96 WordPieces] [SEP]`.
- **Judging:** 1,656,015 unique query-page pairs.
- **Run data:** [runs/phase10-e10/w](runs/phase10-e10/w).

| | DL19 | DL20 | dev | Pre-judge R@160 |
|---|---:|---:|---:|---|
| BM25, whole index | 0.506 | 0.477 | 0.184 | |
| FINAL, whole index (BM25 top 200 + 1-bit sketch) | 0.704 | 0.635 | 0.306 | |
| **W, whole index** | **0.742** | **0.691** | **0.372** | 0.580 / 0.607 / 0.708 |
| FINAL, routed 1/16 | 0.574 | 0.516 | 0.234 | |
| **W, routed 1/16** | **0.597** | **0.581** | **0.275** | 0.410 / 0.453 / 0.494 |

- **W beats FINAL on all six comparisons**: +0.038 / +0.056 / +0.066 over the whole index, +0.023 / +0.065 / +0.041 routed.
- **Routed, it beats exhaustive BM25** by +0.091 / +0.104 / +0.091.

**Cost inputs, measured:**
- **Judge on the laptop RTX 3050:** 2,972 pairs/s, median of 5 trials of 100 requests. That is 53.8 ms per 160-pair request. Per the addendum, a GEX45 is taken as min(4,000, 4.4 x 2,972) = 4,000 pairs/s (stress, 2x: also 4,000).
- **Routed first stage, same session, one thread, both with the safe threshold** ([time](runs/phase10-e10/w/time/summary.md)): W (top 160, 4/64) is 0.911x the base (top 10, 20/64). FINAL (top 200 + sketch, 4/64) is 1.074x.

**Bill** ([python/e10_cost.py](python/e10_cost.py), `--ratio 0.911 --extra 194 --throughput 4000 --router_ms 0`):

| | 50 q/s | 100 q/s |
|---|---:|---:|
| Base: BM25 alone | $28,819 | $46,439 |
| FINAL | $31,492 | $50,580 |
| **W, routed** | **$28,922** (46 AX102 + 4 judge GPUs) | **$45,676** (90 + 6) |

**Predictions:** 6 of 6 held (addendum section 3).

| Prediction | Interval | Measured |
|---|---|---|
| W full DL19 / DL20 / dev | .696-.745 / .652-.719 / .335-.381 | .742 / .691 / .372 |
| W routed DL19 / DL20 / dev | .557-.632 / .510-.606 / .242-.297 | .597 / .581 / .275 |

**Gates so far (E10 D3, for W):**
- **D3.2, quality at price: passes.** W is strictly higher than FINAL on all six, and its routed bill of $28,922 is at most min($32,395, $31,492). It is also under $30k.
- **D3.3, owner's comparisons:**
  - One-sided non-inferiority to exhaustive BM25 (routed ≥ BM25 − 0.01) **passes** on all three sets.
  - Absolute parity to its own whole-index run **fails**: routed is 0.145 / 0.110 / 0.097 below it.
  - Absolute parity to BM25 also "fails", because W is 0.09-0.10 *better*.
- **Not yet tested (stages 3-5):**
  - D3.5: scale slopes, on the v1 ladder and the v2 138M ladder.
  - D3.6: economics on real web pages, at capped RAM.
  - Addendum section 5: the 96-token prefix on long web pages.
  - Until these run, W's price is a projection from 8.8M passages.

## Stage 3 for W: the v1 size ladder (predictions fixed 22 Dec 2026, before the run)

[scripts/e10-w-ladder.sh](scripts/e10-w-ladder.sh) runs W, FINAL and exhaustive BM25 at 0.3M, 1M and 3M passages. These are E7e's subsets, which keep every judged passage. The 8.8M point is the stage-0 run.
- **Index and router:** each size gets its own graph-bisected index. E5d's 64-range router model is applied to it (frozen across sizes) and routes to 4/64.

W's predictions use E10 D2's intervals for E10, since W is E10 without the exchange. Change in W's advantage over FINAL, per tenfold increase in passages:

| Mode | DL19 | DL20 | dev |
|---|---|---|---|
| Full | -.012 to +.022 | -.012 to +.028 | -.012 to +.023 |
| Routed | -.040 to +.030 | -.040 to +.030 | -.040 to +.030 |

**Gate (E10 D3.5, v1 part):** each of the six slopes must satisfy b(W-B) ≥ 0 or b(W-F) ≥ 0, and W-F must be positive at 8.8M in each series.

**Deviation:** the routing at each size uses E5d's saved router model, not a fresh train2k-only control model as D2 asks. It is the same frozen model at every size, and the same one that produced the 8.8M routes.

## Stage 4 for W: the v2 ladder to 138M (predictions fixed 22 Dec 2026, before the run)

[.github/workflows/e10-w-v2.yml](.github/workflows/e10-w-v2.yml) runs on 14 free runners.
- **Corpus:** each runner indexes its slice of the 138M-passage corpus, and its slices of the 3M and 10M subsets (every judged passage kept), so every size is 14 shards with shard-local statistics, as E10 D2 requires.
- **Per size, DL21 and DL22:**
  - BM25, merged top 200;
  - W: top 160 + MiniLM on 96-token prefixes, on CPU;
  - FINAL: top 200 + 1-bit bge sketch, fused.

| Prediction (E10 D2, full mode) | DL21 | DL22 |
|---|---|---|
| Change in W's advantage over FINAL per tenfold N | -.012 to +.027 | -.010 to +.037 |

**Gate (E10 D3.5, v2 full part):** b(W-B) ≥ 0 or b(W-F) ≥ 0 on each set, and W-F > 0 at 138M.

**Not covered:** routed mode on v2. It needs per-shard routing at 138M, so D3.5's v2 routed slopes stay **untested**.

## Stage 3 for W: v1 ladder results (22 Dec 2026)

Run data: [runs/phase10-e10/wladder](runs/phase10-e10/wladder). Each cell shows DL19 / DL20 / dev.

| Passages | BM25 exhaustive | W full | FINAL full | W routed 4/64 | FINAL routed 4/64 |
|---:|---|---|---|---|---|
| 0.3M | 0.494 / 0.479 / 0.561 | **0.759 / 0.738 / 0.800** | 0.726 / 0.662 / 0.745 | **0.634 / 0.619 / 0.598** | 0.609 / 0.579 / 0.564 |
| 1M | 0.503 / 0.479 / 0.424 | **0.753 / 0.721 / 0.673** | 0.718 / 0.652 / 0.605 | **0.629 / 0.540 / 0.474** | 0.600 / 0.489 / 0.434 |
| 3M | 0.506 / 0.480 / 0.298 | **0.748 / 0.709 / 0.528** | 0.716 / 0.648 / 0.456 | **0.615 / 0.578 / 0.371** | 0.595 / 0.550 / 0.332 |
| 8.8M | 0.506 / 0.477 / 0.184 | **0.742 / 0.691 / 0.372** | 0.704 / 0.635 / 0.306 | **0.597 / 0.581 / 0.275** | 0.574 / 0.516 / 0.234 |

| Mode, set | b(W-B) per 10x | b(W-F) per 10x | Predicted b(W-F) | D3.5 | W-F at 8.8M |
|---|---:|---:|---|---|---:|
| full, DL19 | -0.019 | +0.003 | -.012 to +.022 | pass | +0.038 |
| full, DL20 | -0.030 | -0.014 | -.012 to +.028 (**miss**) | **fail** | +0.056 |
| full, dev | -0.035 | +0.008 | -.012 to +.023 | pass | +0.066 |
| routed, DL19 | -0.034 | -0.003 | -.040 to +.030 | **fail** | +0.023 |
| routed, DL20 | -0.016 | +0.010 | -.040 to +.030 | pass | +0.065 |
| routed, dev | +0.038 | +0.004 | -.040 to +.030 | pass | +0.041 |

**W beats FINAL at every size, in both modes, on all three sets** (24 of 24 comparisons). Predictions: 5 of 6 held. **Gate D3.5 (v1 part): fails** on two of six series, where both slopes are negative.

## Stage 4 for W: v2 ladder results (22 Dec 2026, run 51013135964)

Run data: [runs/phase10-e10/w-v2](runs/phase10-e10/w-v2). nDCG@10, DL21 / DL22. Every size is 14 shards with shard-local statistics.

| Passages | BM25 | **W** | FINAL |
|---:|---|---|---|
| 3.0M | 0.440 / 0.259 | **0.684 / 0.589** | 0.630 / 0.509 |
| 10.0M | 0.439 / 0.259 | **0.680 / 0.570** | 0.628 / 0.494 |
| 138.4M | 0.430 / 0.259 | **0.659 / 0.502** | 0.605 / 0.440 |

| Set | b(W-B) per 10x | b(W-F) per 10x | Predicted b(W-F) | D3.5 | W-F at 138M |
|---|---:|---:|---|---|---:|
| DL21 | -0.009 | +0.000 | -.012 to +.027 | pass | +0.054 |
| DL22 | -0.054 | -0.011 | -.010 to +.037 (**miss**) | **fail** | +0.062 |

**At 138M, W beats FINAL by 0.054 / 0.062 and BM25 by 0.229 / 0.243.** Predictions: 1 of 2 held. **Gate D3.5 (v2 full part): fails** on DL22. Routed v2: untested.

## Verdict so far

**By E10's verdict rule, W is not promoted.**
- D3.2 (quality at price) passes.
- D3.3 (owner's comparisons): the stronger-ranker reading needs absolute parity with its own whole-index run, and that fails.
- D3.5 (scale) fails on DL20 and DL22 over the whole index, and on DL19 routed.
- D3.6 (economics on real web pages) is untested.
- The addendum's selection rule then says: "otherwise retain FINAL."

**What the rule does not capture:**
- W beats FINAL at **every** measured size, from 0.3M to 138M, on every set and in both modes.
- It costs less ($28,922 vs $31,492 at 50 q/s).
- The scale gate fails because W's lead over BM25 shrinks with corpus size. The same happens to every re-ranker measured here (E7e-E7g), FINAL included. A re-ranker can only re-order BM25's top 160, and BM25's recall at that depth decays.
- FINAL was never put through these gates. If it were, it would fail the same scale and parity tests.

Overriding the rule is the project owner's call, and this file does not make it.

## Addendum section 5: is a 96-token prefix enough on long pages? (run 22 Dec 2026; predictions are the addendum's)

- **(a)** [scripts/e10-prefix-fineweb.sh](scripts/e10-prefix-fineweb.sh): first 100K FineWeb pages, 256 train2k queries, BM25 top 160 frozen, MiniLM at 96, 192 and 480 WordPieces. Measures top-10 overlap with 480, candidates with no query word in the prefix, and judge pairs/s per prefix. No judgments. Prediction: 96-vs-480 overlap 60-95%.
- **(b)** [.github/workflows/e10-prefix-docs.yml](.github/workflows/e10-prefix-docs.yml): all 3.2M MS MARCO documents (title + body), TREC DL 2019 and 2020 document queries, BM25 top 160 frozen, same three prefixes. Prediction: 96 loses 0-0.04 nDCG@10 to 480.
- **Gate:** accept 96 only if it loses at most 0.010 to each longer prefix on each set. Otherwise price the shortest passing length.

### (a) FineWeb results (22 Dec 2026)

First 100K FineWeb pages, 256 train2k queries, BM25 top 160 frozen ([runs/phase10-e10/prefix-fineweb](runs/phase10-e10/prefix-fineweb)):

| Prefix (WordPieces) | Top-10 overlap with 480 | Candidates with no query word in the prefix | Judge pairs/s, RTX 3050 |
|---:|---:|---:|---:|
| 96 | 59.5% | 68.2% | 2,987 |
| 192 | 68.3% | 53.4% | 1,683 |
| 480 | 100% | 32.8% | 689 |

- **Prediction** (96 vs 480 overlap 60-95%): **missed**, just below.
- **On long web pages the first 96 tokens rarely hold the matched words.** 68% of BM25's candidates have none of the query's words there. So the judge often scores a page on text that is not why BM25 found it.
- FineWeb has no judgments, so the quality effect awaits part (b).
- Prefix lengths' throughput for pricing: 2,987 / 1,683 / 689 pairs/s.

## Reporting corrections after the review ([E10-REVIEW.md](E10-REVIEW.md), 22 Dec 2026)

- **DL21 v2 slope, unrounded:** b(W-F) = +0.0000721 per 10x (b(W-B) = -0.00929). It is nonnegative, so DL21's D3.5 pass stands. DL22: b(W-F) = -0.01102.
- **Prediction hit rates, kept apart:**
  - W's own pre-registered intervals (addendum section 3): **6 of 6 held**.
  - The slope intervals on the ladders were *inherited* from E10 D2's predictions for E10, not frozen for W: v1 5/6, v2 1/2. They do not count toward W's hit rate.
- **What the ladders measure:** subsets that keep every judged passage measure sensitivity to added distractors under a controlled construction. They do not establish an unconditional scaling law for naturally sampled web collections.
- **Protocol status:**
  - The v1 routed ladder used E5d's saved router at every size. It is kept as a **frozen-router transfer experiment** and will be repeated with a fresh train2k-only router.
  - The 0a labels were made by the implementing assistant. The rule used was "does the replacement keep the query's meaning; changed or ambiguous entities count as wrong" ([labels](runs/phase10-e10/stage0/review.tsv)). Independent relabeling is welcome.
  - Stages 3-4 ran after D3.3 had already failed. They are **exploratory**, diagnostic and comparative evidence.
  - Pricing used `--router_ms 0`. Live routing features, router inference and prefix reads are not yet charged; stage 5 will charge each once.
  - Still to do: compare the v2 CPU judge with CUDA on a fixed sample, and replay body-only prefixes for the document test.
- **The D4 gates of the review are frozen from commit ef5026c.** Applying them to stages 0-4 is post hoc; to the prefix, routed-v2 and stage-5 results they are prospective.

## Test 2: routed W at MS MARCO v2 scale (set up 22 Dec 2026; predictions and pass rule frozen in E10-REVIEW.md)

- **Frozen router:** trained on the 2,000 train2k queries only, with router.py's protocol (64 ranges, 1,800 queries trained, 200 for early stopping, 25 trees). [runs/phase10-e10/router](runs/phase10-e10/router), sha256 62df5be5….
- **Workflow:** [.github/workflows/e10-wr-v2.yml](.github/workflows/e10-wr-v2.yml). Each of 14 runners graph-bisects its slice into 64 ranges, applies the frozen router locally and searches 4/64 ranges: W top 160 and FINAL top 200. It also searches the whole shard, as the controls that must reproduce stage 4. The local top-160 lists feed E11.4 A.

## Test 2 results: routed W at 138M (22 Dec 2026, run 51033107664)

Run data: [runs/phase10-e10/wr-v2](runs/phase10-e10/wr-v2). nDCG@10, DL21 / DL22. 14 graph-bisected shards; routed = 4 of each shard's 64 ranges, chosen by the frozen train2k router.

| 138,364,198 passages | DL21 | DL22 |
|---|---:|---:|
| BM25, whole index | 0.430 | 0.259 |
| FINAL, whole index | 0.605 | 0.440 |
| W, whole index | 0.659 | 0.502 |
| FINAL, routed | 0.553 | 0.362 |
| **W, routed** | **0.599** | **0.439** |

| Pass rule ([E10-REVIEW.md](E10-REVIEW.md) Test 2) | DL21 | DL22 | Result |
|---|---:|---:|---|
| W routed − FINAL routed ≥ +.010 | +0.046 | +0.077 | pass |
| W routed ≥ exhaustive BM25 − .010 | +0.169 | +0.179 | pass |
| D4.3: bootstrap one-sided 97.5% lower bound of W − FINAL (routed) > −.010; 10,000 resamples | +0.019 | +0.052 | pass |
| D4.1: whole-index controls reproduce stage 4 within .001 | max 0.0001 | max 0.0001 | pass |
| Own-ranker gap, W routed − W full (reported, not a gate here) | −0.060 | −0.063 | |

**Test 2: PASS.** At 138M, routing costs W 0.060-0.063, against 0.097-0.145 at 8.8M on v1 (other queries, other router).

**Predictions (frozen in the review):** 1 of 4 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| W routed DL21 | .490-.570 | .599 | **no** (higher) |
| W routed DL22 | .335-.420 | .439 | **no** (higher) |
| W − FINAL routed DL21 | +.015 to +.065 | +.046 | yes |
| W − FINAL routed DL22 | +.015 to +.070 | +.077 | **no** (higher) |

### E11.4 A: is there anything for E11 to recover?

The merged working pool of 320 has the first 128 protected, plus an oracle choice of 32 from ranks 129-320.

| Mode | Set | R@160, W's pool | R@160, oracle | Additional | Oracle nDCG@10, W's pool | Oracle nDCG@10, pool of 320 |
|---|---|---:|---:|---:|---:|---:|
| full | DL21 | 0.380 | 0.476 | +0.096 | 0.791 | 0.832 |
| full | DL22 | 0.163 | 0.221 | +0.057 | 0.630 | 0.709 |
| routed | DL21 | 0.261 | 0.309 | +0.048 | 0.696 | 0.728 |
| routed | DL22 | 0.110 | 0.141 | +0.031 | 0.531 | 0.590 |

**Gate (≥ .005 additional achievable R@160 on both sets): pass. E11 continues to its selector test (E11.4 B).**

## E11.4 B: the selector test (interpretation fixed 22 Dec 2026, before the selector was run on any data)

Constants, gates and predictions are E10-REVIEW.md's (E11.2-E11.4). [python/e11_select.py](python/e11_select.py) implements them and fixes the points the review left open:

| Point | Choice |
|---|---|
| Prefix | The first 96 MiniLM WordPieces of the passage, i.e. what W judges. Whole words are rebuilt by joining "##" pieces. |
| Lexical tokens and window | The engine analyzer's tokens before stopword removal (Python port of analysis.rs, Porter2 stemmer). ±5 counts these positions. |
| Query terms | The query's distinct analyzed terms. A query with fewer than two returns W unchanged. |
| Contextual terms | Not a query term, not a stopword, not all digits, raw token at least 3 characters. |
| Duplicate prefixes | Normalized prefix = its token sequence. Feedback (ranks 1-32) and background (65-96) keep the highest-ranked copy of each. A copy of the candidate's own prefix never counts for it. |
| h_s(z), b_s(z) | Feedback / background documents outside shard s with z within 5 tokens of a query term. |
| Support | Two feedback documents on distinct shards, both outside s: one with z near query term a, the other with z near query term b ≠ a. |
| Ablation | Same counts over all shards, with no support condition and the same query-level fallback. |
| Shard of a passage | Its corpus file (id >> 40) // 5, i.e. 14 shards of 5 files. |
| Metrics | R@160 at grade ≥ 2 and oracle nDCG@10, as in test A, over judged queries. |
| Where the gates apply | Full (unrouted) mode at 138M. Routed mode is reported and checked against its own prediction. |
| Replacement predictions | Pooled over DL21 and DL22, full mode. |

### E11.4 B results (22 Dec 2026): FAIL, E11 retired

Run data: [runs/phase10-e10/e11b](runs/phase10-e10/e11b). At 138M, three equal-budget pools of 160 per query. The first 160 of every working pool reproduce W exactly.

| Mode | Set | R@160, W | R@160, E11 | R@160, ablation | ΔR E11 − W (95% CI) | Oracle nDCG@10, W / E11 / ablation |
|---|---|---:|---:|---:|---|---|
| full | DL21 | 0.3802 | 0.3846 | 0.3891 | +0.0044 (−0.0036, +0.0112) | 0.791 / 0.793 / 0.794 |
| full | DL22 | 0.1631 | 0.1637 | 0.1646 | +0.0006 (−0.0068, +0.0070) | 0.630 / 0.633 / 0.636 |
| routed | DL21 | 0.2610 | 0.2611 | 0.2632 | +0.0001 (−0.0081, +0.0085) | 0.696 / 0.695 / 0.697 |
| routed | DL22 | 0.1095 | 0.1122 | 0.1116 | +0.0027 (−0.0011, +0.0063) | 0.531 / 0.535 / 0.534 |

**Gates (full mode):**
1. ΔR@160 ≥ +.005 on both sets: **FAIL** (+.0044, +.0006).
2. No reduction in oracle nDCG@10: pass.
3. Mean gain over the ablation ≥ +.002: **FAIL** (−.0027). The ablation, with no cross-shard or two-term requirement, beats E11.

E11 is retired by its own rule, and stages C and D do not run.

**Predictions:** 3 of 6 held.
- Queries changed: 99%, against 35-75% predicted. Nearly every query had some qualifying term.
- Replacements per query: 12.8 (3-14): held.
- ΔR@160 DL21 +.0044 (+.003 to +.015): held.
- ΔR@160 DL22 +.0006 (+.002 to +.012): missed.
- Routed ΔR@160: +.0001 missed, +.0027 held.

**What it shows:**
- Test A found that up to +.096 / +.057 of R@160 is reachable from the merged pool of 320.
- Lexical co-occurrence in 96-token prefixes recovers less than a tenth of it.
- The cross-shard requirement, the novel part, removes evidence rather than adding signal.
- The judged documents that BM25 ranks 161-320 are not marked by words that the top-32 pages put near query terms.

## Stage 5: capped-RAM web timing (E10-REVIEW Test 3). Protocol and predictions fixed 22 Dec 2026, before any run

**Before the run, two engine changes:**
- **Router features came from a full decode** of every query list, 4.17 ms per query on 8.8M: twice W's own search time.
  - `se range-stats` stores each long list's (≥ 4,096 postings) per-range impact mass and block maximum.
  - With it, features take 0.012 ms. The output is byte-identical on 1,000 dev queries, and an integration test covers it.
  - Table: 1.9 MB on 8.8M passages (0.22 B/page), charged to the index.
- **`se search` now reports disk reads** (major faults) of its one-at-a-time latency pass.

**Protocol** ([.github/workflows/e10-stage5.yml](.github/workflows/e10-stage5.yml), [scripts/stage5-time.sh](scripts/stage5-time.sh), [python/stage5.py](python/stage5.py)):
- **Index:** 20 FineWeb shards of 5 files each (~105M pages) in the production layout, joined on one runner. The layout is text + URL, graph bisection in 1M-page chunks, unpruned, 8-bit impacts and the hybrid codec. Plus kth tables (10, 200) and rstats-64.
- **Queries:** the first 1,000 MS MARCO dev queries, routed by the frozen train2k router on the index's own 64-range features.
- **Settings**, all with the safe threshold and the same route:
  - base: top 10, 20/64 ranges;
  - W: top 160, 4/64;
  - FINAL: top 200 + sketch, page of 100, 4/64.
- **Caps:** none; 12% and 5% of 593 B × pages, as cgroup MemoryMax with no swap.
- **Repetitions:** five, interleaved, with the setting order rotated. Each (repetition, cap) is one memory group holding both the warm-up and the measured pass, and the page cache is dropped before each.
  - **Correction to E3e:** E3e ran its warm-up and measured passes in separate groups. Pages cached by the first group stay in memory, uncapped, for the second, so its measured pass could use up to twice its cap.
- **Synthetic stores in the exact layout:** the sketch (48 B/page), W's prefix store (194 B/page, by internal doc id) and query vectors hold random bytes. Read cost depends on layout and size, not content.
- **Measured:**
  - single-query latency and 4-thread throughput;
  - disk reads per query in the latency pass;
  - router features (one thread) and the router model (Python LightGBM);
  - the gather of W's 160 prefix records;
  - a Python merge of 23 lists of 160.

**Conversion to the model** (the E3e/E3g rule): model ms = ms with everything in RAM + extra disk reads × 0.272 ms (the local SSD read time).
- No ×1.15, because the hybrid codec is measured directly.
- The model's base at this size is 0.526 × 0.322 ns × pages (17.78 ms at 105M).
- W per shard-query = W search + router features + router model.

**Ratios:**
- r_rel(cap) = W / base, both measured at that cap.
- r_abs(cap) = W / the model's base.
- **r\* = max(0.911, r_rel(12%), r_rel(5%), r_abs(12%), r_abs(5%)).**
- Coordinator charge per miss (`--router_ms`) = gather of 160 records at 5% (model ms) + merge.

**Stop rule** (the review): reject the $30k claim if any of these holds:
- r\* > 0.990, which with the coordinator and judge charges means a bill of $30,000 or more at 50 q/s ([python/e10_cost.py](python/e10_cost.py));
- the peak judge queue is unstable;
- the layout cannot be served at 5%, e.g. the process is killed under the cap.

**Judge queue, simulated before the run** (`stage5.py queue`):
- Load: Poisson misses of 160 pairs; 30/s sustained and 60/s at a 2× peak.
- With 4 GPUs at peak, both speeds are stable:
  - at the assumed 4,000 pairs/s, load 0.60, p99 79 ms;
  - at the laptop's measured 2,972 pairs/s, load 0.81, p99 194 ms.
- With 3 GPUs at 2,972 pairs/s the peak is unstable (load 1.08). The fourth GPU, the spare, is needed.

**Predictions:**

| Quantity | Predicted |
|---|---|
| Router features, per shard-query, all in RAM / at 5% | ≤ 0.05 ms / ≤ 0.5 ms |
| Router model, Python, per query | 0.05-0.5 ms |
| r_rel at 12% / 5% | 0.70-1.00 / 0.60-1.00 |
| Base, model ms at 12% (the model assumes 17.78) | 12-30 |
| r_abs at 12% / 5% | 0.6-1.3 / 0.7-1.8 |
| Prefix gather at 5% | 0.9-1.0 disk reads per record |
| r\* | 0.85-1.30 |
| Outcome | Uncertain, leaning toward rejection at 5% |

## Test 1 results: prefix length on judged long documents (22 Dec 2026, run 51024789565)

Run data: [runs/phase10-e10/prefix-docs](runs/phase10-e10/prefix-docs). Setup: all 3.2M MS MARCO documents, BM25 top 160 (text:1:0.4, url:10:0.75), re-ranked by MiniLM on each document's first 96, 192 or 480 WordPieces. CPU judge, nDCG@10.

| Set | BM25 | W 96 | W 192 | W 480 | 96 − max(192, 480) | 192 − 480 |
|---|---:|---:|---:|---:|---:|---:|
| DL19 documents | 0.525 | 0.620 | 0.630 | 0.622 | −0.0095 | +0.0073 |
| DL20 documents | 0.533 | 0.557 | 0.596 | 0.600 | **−0.0421** | −0.0035 |

**Rule (E10-REVIEW Test 1):**
- **96 fails on DL20**, so **the $30k adoption claim for W is suspended.**
- **192 passes on both sets** (S_192 ≥ S_480 − .010), so it is the shortest passing length.
- Priced by the review's rule ([python/e10_cost.py](python/e10_cost.py) `--ratio 0.911 --extra 386 --throughput 2254`): **W192 costs $33,195/month at 50 q/s**, with 56 servers (storage-bound) and 6 judge GPUs. At 100 q/s it is $46,880.
- **FINAL stays the default.** The addendum's prediction (96 loses 0-0.04 to 480) missed on DL20, by 0.002.

**What it means:**
- On web-length pages, the judge needs more than the first 96 tokens: DL20's relevant documents often state the answer later in the page.
- At 192 tokens the stored prefixes add 386 B/page, which makes the index fleet storage-bound.
- So W's quality lead holds at 138M passages, but on long pages it costs more than the budget allows.

## Audit: CPU judge (runners) vs CUDA judge (laptop) (22 Dec 2026)

**Setup:** 3,200 pairs, the first 20 DL21 queries × W's top 160 at 138M. Scored by the laptop's RTX 3050 (fp16) and compared with the runners' CPU logits (fp32) from run 51033107664.

| Measure | Value |
|---|---|
| Mean / p99 / max \|difference\| | 0.0018 / 0.0059 / 0.0089 logits |
| Correlation | 1.000000 |
| Top-10 overlap | 99.5% |
| Identical top-10 order | 14 of 20 queries (the rest swap near-ties) |

The runner (CPU) and laptop (CUDA) judge results are interchangeable at this precision.

## Routed W ladder at v2 scale: 3M, 10M, 138M (22 Dec 2026, run 51039134787)

Run data: [runs/phase10-e10/wr-v2-ladder](runs/phase10-e10/wr-v2-ladder). Setup: 14 graph-bisected shards per size; routed = 4/64 per shard by the frozen train2k router. Each smaller size keeps every judged passage, so it measures sensitivity to added distractors (see the qualification above).

| Passages | BM25 full | W full | FINAL full | **W routed** | FINAL routed |
|---:|---|---|---|---|---|
| 3.0M | 0.440 / 0.259 | 0.683 / 0.589 | 0.630 / 0.509 | **0.626 / 0.556** | 0.593 / 0.473 |
| 10.0M | 0.439 / 0.259 | 0.680 / 0.570 | 0.628 / 0.494 | **0.617 / 0.513** | 0.571 / 0.447 |
| 138.4M | 0.430 / 0.259 | 0.659 / 0.502 | 0.605 / 0.440 | **0.600 / 0.438** | 0.553 / 0.362 |

The 138M endpoint reproduces Test 2 within 0.001: CPU batching differs between runs, and D4.1 passes.

**All slopes per 10× in passages (D4.5)**, OLS over the three sizes:

| Series | DL21 | DL22 |
|---|---:|---:|
| W routed − FINAL routed | +0.0070 | −0.0021 |
| W routed − BM25 full | −0.0092 | **−0.0700** |
| W routed − W full (own-ranker gap) | −0.0004 | −0.0161 |
| W full − FINAL full | +0.0005 | −0.0113 |

**Gate D4.2 (W against the incumbent FINAL, routed): pass.** The difference is ≥ −.010 at every size (minimum +0.033) and ≥ +.010 at 138M (+0.047 / +0.076).

**Extrapolated linearly to 100B passages** (2.86 decades beyond 138M; three points, two query sets, distractor ladder):
- W stays ahead of FINAL: +0.067 / +0.070.
- W's lead over exhaustive BM25 holds on DL21 (+0.144) but **reaches −0.021 on DL22**, which would miss the −0.010 non-inferiority bar.
- The decline is DL22's routed lead over BM25: +0.297 at 3M, +0.254 at 10M, +0.179 at 138M. On DL22, both routing (own-ranker gap −0.016 per 10×) and W itself lose ground faster than on DL21.

## Audit: body-only replay of the document test, not run

The document test judged title + body. That is the usual first-passage input, and the most favourable one for a short prefix, because the title comes first. 96 tokens already fail with the title, and a body-only replay cannot make them pass. So it would not change the decision and was not run.

### Stage 5: how the result updates the base cost model (fixed 22 Dec 2026, before the full run's results)

Stage 5 also measures the base, routed BM25, which carries the headline $28,819.
- **RAM per page in the base fleet:** 50 AX102 with 2 replicas give 25 × 128 GB per copy, which is 32 B per page.
- **The 5% cap** (29.7 B per page) is the closest measured condition to that. The model's 0.322 ns came from E3e's cap, which the protocol flaw above may have loosened.

**Rule:**
- `ns_per_doc` := model ms of the base at 5% × 10^6 / (0.526 × pages), with probe_frac kept at 0.526. The headline is re-priced with it, up or down, and the 12% value is reported as a sensitivity.
- `index_bytes` gains the measured rstats-64 bytes per page.

## The base's own quality margin, unrounded (22 Dec 2026, prompted by the second review)

The base is BM25, top 10, 20/64 ranges. Its gap to exhaustive BM25 depends on which router orders the ranges ([runs/phase10-e10/base-routers](runs/phase10-e10/base-routers)):

| Router | DL19 gap | DL20 gap | dev gap | Within 0.010? |
|---|---:|---:|---:|---|
| E5d (where the cost model's probe_frac comes from) | −0.009356 | −0.003802 | −0.009067 | yes |
| E7b (source of REPORT's "0.495"; E10's timing routes) | **−0.010792** | −0.003802 | −0.008770 | **no, on DL19** |
| train2k (Stage 5's routes) | +0.003142 | −0.001547 | −0.009999 | yes, by 7 × 10⁻⁷ on dev |

**The base sits at the limit of the 0.01 target.**
- One of three routers misses it on DL19.
- REPORT showed the 0.495 row as within target; unrounded, it is not.
- The cost model's timing and quality both come from E5d's router, which passes, but with no real margin.

## Audit of the Stage 5 RAM-cap method (22 Dec 2026, from the code, without touching the run)

| Question | Answer for run 51045355503 |
|---|---|
| Which group creates the index files | The Actions job's own process group (uncapped): merge, kth, rstats, synthetic stores and offsets all run there |
| Which group reads them in warm-up and in the measured pass | One transient systemd scope per (repetition, cap), holding the warm-up and the measured pass of all three settings, the gather and the router features. The "none" condition runs in the job group |
| Can pages cached earlier be reused across groups | Not at the start of a scope. `sync` then `drop_caches` runs before every scope and frees clean page cache charged to any group; the runner VM is dedicated to this job, so the global drop affects nothing else. Within a scope, settings share one cache under one cap: the order rotates each repetition, and each setting has its own warm-up pass |
| Swap | Disabled for the scope (`MemorySwapMax=0`); the VM's swap file is not available to it |
| memory.max actually applied | Not recorded; set through systemd's MemoryMax (12%: 7,470 MB at 105M pages; 5%: 3,113 MB, from caps.txt) |
| memory.current / peak / stat / events, minor faults, bytes read from disk | **Not recorded.** Only major faults of each latency pass are |
| Sustained memory pressure | Not directly observable in this run |

**Limitation disclosed:** without memory.events and memory.stat, the run cannot show that each pass actually ran at its cap. It cannot rule out, for example, the process's own anonymous memory taking much of the 5% cap.

**Follow-up after the main run:**
- A validation run on the same shard indexes (artifacts kept 3 days): one repetition at 5%, base and W, logging the scope's memory.max, memory.current, memory.peak, memory.stat (file, anon), memory.events (max, oom, oom_kill), minor and major faults and /proc read bytes for every pass.
- It does not replace the main run's results. It tells whether they ran at the budget they claim.

## E11, gates A and B separately (second review's request)

**Gate A (oracle opportunity) passed, gate B (the actual selector) failed.**
- The selector and its ablation were measured because gate A passed, so their measurement is not exploratory.
- R@160 counts grade ≥ 2. All numbers are at 138M.

| Mode | Set | Queries | R@160 W | R@320 of pool | Max R@160, 128 protected (A) | R@160 E11 | R@160 ablation | Oracle nDCG@10 W / E11 | Queries changed | Replacements per query | Relevant admitted / displaced, E11 | Same, ablation |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|---|
| full | DL21 | 53 | 0.3802 | 0.4792 | 0.4762 | 0.3846 | 0.3891 | 0.7910 / 0.7930 | 100% | 13.2 | 47 / 23 | 41 / 21 |
| full | DL22 | 76 | 0.1631 | 0.2205 | 0.2205 | 0.1637 | 0.1646 | 0.6301 / 0.6329 | 99% | 12.6 | 40 / 28 | 25 / 19 |
| routed | DL21 | 53 | 0.2610 | 0.3117 | 0.3085 | 0.2611 | 0.2632 | 0.6958 / 0.6954 | 100% | 14.3 | 26 / 22 | 18 / 18 |
| routed | DL22 | 76 | 0.1095 | 0.1409 | 0.1409 | 0.1122 | 0.1116 | 0.5306 / 0.5348 | 99% | 13.2 | 30 / 15 | 24 / 9 |

**What the swaps did:**
- E11 admits more relevant passages than the ablation, but also displaces more, so its net recall is lower.
- About half of what each selector admits is offset by relevant passages it pushes out of ranks 129-160.
- The ablation is not adopted: these are test-set observations, and adopting it would need its own pre-registered experiment.

## The CPU vs CUDA judge audit, in full

**Setup:**
- The ranking audit covers **20 queries**: the first 20 DL21 queries in qid order in the run file. Each has W's 160 candidates at 138M, 3,200 pairs in all.
- Backends: the laptop's RTX 3050 runs fp16; the runners' CPU runs fp32 with 4 threads. Both use batches of 32 pairs with the same padding rule.

| Measure | Value |
|---|---|
| Signed mean difference (CUDA − CPU) | +0.00067 logits |
| Mean absolute / RMS / max absolute difference | 0.00184 / 0.00232 / 0.00894 |
| Correlation | 1.000000 at six decimals: very high, not exact equality |
| Top-10 membership disagreements | 1 passage of 200 |
| Top-1 disagreements | 1 query of 20 |
| Largest rank change within a top 10 | 2 places |
| nDCG@10 difference | mean −0.00023, largest single query 0.0149 |
| MRR@10 difference | mean −0.0083 over 20 queries, from one query whose top two swap (0.167 on that query) |

**Conclusion:** the differences between the two backends are small on this 20-query sample. The near-tie swap shows that per-query MRR can move, so a mean over 20 queries does not bound it.

## The 100B extrapolation of routed W vs exhaustive BM25, with uncertainty (second review)

[python/e10_extrap.py](python/e10_extrap.py) rebuilds each query's W-routed and BM25 score at 3M, 10M and 138M from the kept pools and judge scores. It reproduces the published means exactly. Results in [runs/phase10-e10/wr-v2-ladder/extrap.json](runs/phase10-e10/wr-v2-ladder/extrap.json).

**Bootstrap:** 10,000 resamples of queries, with the same sampled query IDs for every size and both methods. The line is refitted in every resample.

| | DL21 | DL22 |
|---|---:|---:|
| Queries | 53 | 76 |
| W routed − BM25 full at 3.0M / 10.0M / 138.4M | +0.1849 / +0.1784 / +0.1702 | +0.2968 / +0.2539 / +0.1789 |
| OLS slope per decade (95% CI) | −0.0092 (−0.044, +0.022) | −0.0700 (−0.095, −0.045) |
| OLS intercept (at 10^0 passages) | +0.245 | +0.748 |
| **OLS line at 100B** (95% CI) | +0.143 (−0.007, +0.271) | **−0.023 (−0.122, +0.076)** |
| **Endpoint-anchored line at 100B** (95% CI) | +0.144 (−0.007, +0.272) | **−0.021 (−0.120, +0.078)** |
| Share of resamples where the anchored line at 100B is below −0.010 | 2.4% | 59.0% |

**How far the line is pushed:**
- The fit uses 3 sizes over 1.66 decades. 100B is a further 2.86 decades on, 1.72 times the observed span and 723 times the largest measured collection.
- The domain also changes, from MS MARCO passages to long multi-topic web pages.

**Reading:**
- DL22's decline is statistically clear: the whole slope interval is negative.
- Where the line lands at 100B is not clear: −0.12 to +0.08.
- The negative extrapolation is a **risk signal, not a measurement**. It does not show that W will fall below BM25 at 100B, just as a positive line would not show that it stays above.
- Negative values are reported as they are, not clipped.

## Stage 5 results (22 Dec 2026, run 51045355503)

Run data: [runs/phase10-e10/stage5](runs/phase10-e10/stage5), per-repetition files in `reps/`, pricing in [cost.md](runs/phase10-e10/stage5/cost.md) ([python/stage5_cost.py](python/stage5_cost.py)).

**Setup:** 104,938,071 FineWeb pages; 34 GB index, of which the rstats table is 22.6 MB.
- Production layout, joined from 20 shards on one runner (AMD EPYC 9V74, 4 vCPUs, 16 GB).
- Caps: 7,121 MiB (12%) and 2,967 MiB (5%), i.e. 71.2 and 29.65 B of RAM per page.
- Medians of 5 interleaved repetitions, 1,000 dev queries each.

| Setting | ms, all in RAM | ms at 12% | ms at 5% | Disk reads per query, 12% / 5% (per repetition) | Model ms at 12% | Model ms at 5% | q/s on 4 threads at 5% |
|---|---:|---:|---:|---|---:|---:|---:|
| base: top 10, 20/64 | 12.30 | 32.18 | 56.34 | 18.7 (2.6-27.5) / 54.0 (53.4-54.4) | 17.39 | **26.98** | 32.1 |
| W: top 160, 4/64 | 7.42 | 7.44 | 14.71 | 0.0 (0-0.2) / 4.0 (3.0-8.6) | 7.42 | **8.51** | 276.9 |
| FINAL: top 200 + sketch, 4/64 | 7.96 | 7.95 | 50.48 | 0.0 / 49.2 (48.8-50.0) | 7.96 | **21.34** | 38.8 |

**Routing and coordinator costs:**
- Router features, per shard-query, from rstats: 0.020 ms all in RAM, 0.018 at 12%, 0.028 at 5%, with 0.001 disk reads per query.
- Router model, Python LightGBM: 0.105 ms per query (p99 0.139).
- Gather of W's 160 prefix records: 0.23 ms, with no disk reads. The 1,000 queries' records (640 MB) fit in the cap; production reads are cold.
- Coordinator merge (Python): 1.77 ms.

**Frozen rule for W:**
- r_rel at 12% / 5% = 0.434 / 0.320; r_abs at 12% / 5% = 0.424 / 0.486.
- **r\* = max(0.911, …) = 0.911 ≤ 0.990: W is not rejected on CPU.**
- e10_cost.py on the cost model as it stood: $28,922 at 50 q/s (46 servers, 4 judge GPUs).
- W96 remains suspended by Test 1.

**Frozen rule for the base:**
- `ns_per_doc` 0.322 → **0.4888**: 26.98 ms / (0.526 × 104.9M pages). The 12% value would be 0.315.
- `index_bytes` + 0.215.
- **The headline goes from $28,819 to $37,629 at 50 q/s** ($64,793 at 100). The base is under $30k up to 35.3 q/s.
- Monte Carlo over the priors: P(< $30k) = 11%, median $41.9k. Applied in [cost_model.py](cost_model.py).

**Predictions:** 4 of 9 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Router features, all in RAM / at 5% | ≤ 0.05 / ≤ 0.5 ms | 0.020 / 0.028 | yes |
| Router model per query | 0.05-0.5 ms | 0.105 | yes |
| r_rel at 12% / 5% | 0.70-1.00 / 0.60-1.00 | 0.434 / 0.320 | **no / no** (W is cheaper) |
| Base model ms at 12% | 12-30 | 17.39 | yes |
| r_abs at 12% / 5% | 0.6-1.3 / 0.7-1.8 | 0.424 / 0.486 | **no / no** (cheaper) |
| Gather at 5% | 0.9-1.0 disk reads per record | 0.0 | **no**: the test's working set fit in cache |
| r\* | 0.85-1.30 | 0.911 | yes |
| Outcome | Leaning toward rejection at 5% | W not rejected; **the base moved** | **no** |

**What the numbers show:**
- **W's first stage reads 1/16 of each list; the base reads 5/16.** At production RAM, that gap is the cost: 4 disk reads per query against 54. The base's working set does not fit, W's mostly does.
- **FINAL's 200 sketch reads per query** become about 49 disk reads at 5%, because the 5 GB sketch file no longer stays cached.
- **At 12%, results depend on which setting ran just before** in the same memory group. The base's disk reads range from 2.6 to 27.5 per query, whereas at 5% they are stable. Settings sharing a group share its cache, so the 12% numbers are less reliable than the 5% ones.
- **Production gather is cold.** Charging 160 reads × 0.272 ms (43.5 ms per miss) to the coordinator adds about 0.2 AX102.

**RAM per page at each design's own fleet** (second review, 2.1; layouts from the cost model):

| Design at 50 q/s (fleet size, RAM and time solved together) | Servers | RAM per page | % of its layout | ms per 105M shard |
|---|---:|---:|---:|---:|
| base | 68 AX102 | 43.5 B | 11.2% of 389 B | 23.90 |
| FINAL | 56 AX102 | 35.8 B | 8.2% of 437 B | 19.47 |
| W96 | 48 AX102 | 30.7 B | 5.3% of 583 B | 8.61 |
| W192 | 56 AX102 | 35.8 B | 4.6% of 775 B | 8.47 |

- That RAM covers the process's own memory too: kth tables and the term dictionary are inside the cap.
- A fleet may not have less RAM per page than the smallest measured cap (29.65 B), because time is unmeasured there.

**Re-pricing all designs at 50 / 100 q/s** (sensitivity beside the frozen rules: router features, router model, coordinator gather and merge included):

| Design | 50 q/s | 100 q/s |
|---|---:|---:|
| base | $35,427 (frozen rule: $37,629) | $48,642 |
| FINAL | $32,226 | $41,036 |
| W96 (suspended by Test 1) | $29,657 | $30,259 |
| W192 at 2,254 pairs/s (projected GEX45) | $33,195 | $34,400 |
| W192 at 1,683 pairs/s (laptop measured) | $33,496 | $35,303 |

**W192's affordable prefix bytes** (second review, 6.1; sweep of 150-386 B/page in [cost.md](runs/phase10-e10/stage5/cost.md) and below):

| Inputs | Largest stored bytes/page under $30k | Fleet | Cost |
|---|---:|---|---:|
| Review's held-constant inputs (ratio 0.911, old ns) | 263 | 46 AX102, 6 GPUs | $29,525 |
| Stage 5 inputs, the cost model's own server count | 263 | 46 AX102, 6 GPUs | $29,525 |
| Stage 5 inputs, RAM floor strict (≥ 29.65 B/page measured, so ≥ 48 AX102) | **none** | 48 AX102, 6 GPUs | $30,259 at any size ≤ 263 |
| Stage 5 inputs, RAM floor at 46 AX102 (29.44 B/page, 0.7% under the measured cap) | 263 | 46 AX102, 6 GPUs | $29,525 |

**So compression alone gets W192 under $30k only if 46 servers' RAM (29.44 B per page) is enough.**
- Stage 5 measured 29.65 B per page, and W then made only 4 disk reads per query.
- W's compute at 50 q/s needs 40 servers, so time has room to grow there.
- Whether 46 servers suffice is a measurement: W at a 29.44 B/page cap, added to the validation run.

## Two follow-up runs: rules and predictions (fixed 22 Dec 2026, before either ran)

### V5: validation of the Stage 5 caps, and W at 46 servers' RAM

**Setup:**
- Same 105M shard indexes (`reuse_run` 51045355503), base and W.
- Caps: 5% (29.65 B/page) and `bpp2944` (29.44 B/page, the RAM of 46 AX102 for 100B pages with 2 replicas).
- 3 interleaved repetitions.
- Memory accounting on: memory.max/current/peak/stat/events of the group, and major and minor faults, disk input blocks and peak RSS of each measured pass.

**Rules:**
1. **E12's RAM condition:** 46 AX102 can carry W192 with prefixes of ≤ 263 B/page if W's model ms at 29.44 B/page, plus routing (0.133), is ≤ **16.86 ms**. That is the largest time the cost model fits on 46 servers at 50 q/s ([python/e10_cost.py](python/e10_cost.py)). Otherwise E12 cannot reach $30k on the strict reading.
2. **The main run's 5% results stand if:**
   - its process was not killed (oom_kill = 0);
   - memory.max equals the intended cap;
   - the base's model ms at 5% reproduces within ±15% of 26.98.

   If not, the frozen base re-pricing is reported as unvalidated.

**Predictions:**

| Quantity | Predicted |
|---|---|
| W model ms at 29.44 B/page (incl. routing) | 8-12 |
| Base model ms at 5% | 23-31 |
| oom_kill events | 0 |
| memory.events `max` (the group reached its cap) | > 0 at both caps |
| Anonymous memory (process RSS) as share of the cap at 5% | 5-35% |

### Body-only replay of the document prefix test

**Setup:** Production web pages carry no title field. FineWeb, and so our index, has only `url` and `text`. So the judge reads the body alone.
- Same BM25 index (title + body) and candidates; candidate IDs are checked against the original run.
- Same tokenizer, MiniLM checkpoint and tie-breaking.

**Rules:**
- This replay cannot reverse W96's frozen failure.
- Deployment criterion for the production layout: 192 loses ≤ .010 to 480 on each set.

**Predictions (the second review's):**
- Body-only 96 loses more than .010 on at least one set.
- Body-only 192 is within .020 of body-only 480 on both sets.

## W192 judge queues (second review, section 5): simulated, not measured

[python/e10_queue.py](python/e10_queue.py); full table in [runs/phase10-e10/queue/w192.md](runs/phase10-e10/queue/w192.md).

**Model:**
- **Scheduling:** query-level. One GPU takes all 160 pairs of a miss as 5 batches of 32. There is no cross-query batching and no batching delay. A miss goes to the GPU with the least queued work, and each GPU serves in order.
- **Service:** 160 / pairs per s + 1.71 ms of host work, deterministic.
  - Pairs per s is GPU compute only, as the bench measures it: token ids already on the GPU.
  - The 1.71 ms covers query tokenization, assembling 160 rows from stored token ids, and the transfer to the GPU. It was measured on the laptop at 192 tokens, p99 2.25 ms.
- **Arrivals:** Poisson, plus a bursty case with hyperexponential gaps (c² = 4).
- **GPU counts:** e10_cost.py's rule (average misses at 50% utilization, + 1 spare), and one fewer ("one down").
- **Throughputs:**
  - 1,683 pairs/s, laptop measured: a floor;
  - 2,254, GEX45 projected;
  - 10,098, the ×6 spec factor the cost model uses for page encoders: optimistic, unverified.

| Judge pairs/s at 192 tokens | Average load | GPUs | Design peak (2×), Poisson: ρ, total p99 | Peak, bursty: total p99 | Peak, one GPU down, Poisson / bursty: total p99 |
|---|---|---:|---|---:|---|
| 1,683 (laptop) | 50 q/s | 7 | 0.83, 248 ms | 799 ms | 1.4 s / 4.0 s (ρ 0.97) |
| **2,254 (projected)** | **50 q/s** | **6** | **0.73, 151 ms** | **343 ms** | **297 ms / 1.0 s (ρ 0.87)** |
| 10,098 (optimistic) | 50 q/s | 2 | 0.53, 48 ms | 85 ms | **unstable (ρ 1.05)** |
| 1,683 | 100 q/s | 13 | 0.89, 232 ms | 644 ms | 708 ms / **unstable** |
| 2,254 | 100 q/s | 10 | 0.87, 180 ms | 510 ms | 707 ms / **unstable** |
| 10,098 | 100 q/s | 3 | 0.70, 54 ms | 132 ms | **unstable (ρ 1.05)** |

At the average load (no peak), every configuration has total p99 ≤ 189 ms, one GPU down included.

**Reading:**
- **At the projected speed and 50 q/s, the billed 6 GPUs are stable at the design peak, including with one GPU down.**
- Its p99 under bursty peak traffic is 343 ms. Keeping that under 250 ms takes 7 GPUs (+$301/month), which the $33,195 / $29,525 prices do not include.
- **At 100 q/s**, peak traffic with one GPU down is unstable under bursts at the billed count. One more GPU is needed for that failure case.
- **In the optimistic scenario the fleet is so small** (2-3 GPUs) that losing one at peak is unstable. A larger spare would be needed.
- The 250 ms line is a reporting threshold chosen here, not a gate.
- All of this is a projection. No GEX45 has been measured.

## Reconciliation of the headline (second review, section 10)

| # | Change | Previous input | New input | Effect on the base's monthly cost at 50 q/s |
|---:|---|---|---|---:|
| 1 | Previous headline | | | $28,819 (50 index servers) |
| 2 | Corrected capped-RAM time (frozen rule) | ns_per_doc 0.322 | 0.4888 | +$8,810 → $37,629 (74 servers) |
| 3 | Live router features | not charged | 0.028 ms per shard-query at 5% | +$0 (cores 1,543 → 1,544) |
| 4 | Router model (LightGBM) | not charged | 0.105 ms per shard-query | +$0 (cores → 1,550; still 74 servers) |
| 5 | Range-stats storage | - | +0.215 B/page | +$0 (compute-bound; storage needs 28) |
| 6 | Range-stats resident memory | - | 22.6 MB per 105M-page shard, memory-mapped, inside the measured cap | already in the 5% measurement |
| 7 | CPU server count | 50 | 74 | (in row 2) |
| 8 | Storage server count | 28 | 28 | 0 |
| 9 | Coordinator overhead | in the router line (20 core-ms per query) | unchanged for the base (top-10 merge) | 0 |
| 10 | Other found costs | | none for the base | 0 |
| 11 | **Final, frozen rule** | | | **$37,629** |
| | Same, fleet and RAM solved together (sensitivity) | | 68 servers at 43.5 B/page | $35,427 |

**The remaining gap for the base to reach $30k** (each alone, the others unchanged):
- time per page down 29.4% (0.4888 → 0.345 ns);
- or load ≤ 35.3 q/s;
- or a result-cache hit rate ≥ 58% (assumed 40%);
- or 21 fewer of its 74 index servers.

**Unrounded base routing quality:** see "The base's own quality margin". The base meets the 0.01 target with E5d's and train2k's routers, but not with E7b's (DL19 −0.0108). Its margin is effectively zero.

## Router cost in detail (second review, section 3)

| Item | Value |
|---|---|
| Table bytes per page | 0.2154 at 104.9M FineWeb pages (68,904 lists of ≥ 4,096 postings × 328 B + 16 B header); 0.22 at 8.8M MS MARCO (5,863 lists) |
| Total at 105M pages | 22.6 MB |
| At 100B pages | about 21.5 GB per copy if shards stay ~105M pages (953 × 22.6 MB). It grows with the number of long lists per shard, so larger shards would have relatively fewer |
| Resident? | Memory-mapped and binary-searched, not loaded. Its pages compete for page cache inside the measured cap |
| Build time | 5 min 43 s for the 105M-page shard on a 4-vCPU runner, single-threaded (peak RSS 12.9 GB, mostly the mapped index) |
| Update cost | Index segments are immutable: the table is rebuilt with its shard, about 6 minutes per 105M pages |
| Feature latency per shard-query, 105M (Stage 5) | 0.020 ms warm in RAM, 0.018 at 12%, 0.028 at 5% (0.001 disk reads per query) |
| Feature latency, cold (8.8M, first queries after the table's cache was cold) | 0.24 ms with 0.53 disk reads per query (DL19); warm 0.010 ms |
| Router model, Python LightGBM, per shard-query | 0.105 ms (p99 0.139), including building its 64-row feature matrix and argsort |
| Allocation and serialization | Feature timing covers computing the vectors only; writing JSON is outside it. In serving there is no JSON: the vectors go straight to the model |
| Exact equivalence, same inputs, both implementations | Byte-identical features on **all 9,077 queries** of DL19, DL20, MS MARCO dev and train2k (8.8M index), plus the integration test with a mixed table. Not separately checked on the 105M FineWeb index |
| Previous implementation, same 8.8M index | 4.64-7.80 ms per query (decoding every list) |

**Units and topology:**
- Routing runs inside each shard: each shard computes its own 64 range features and runs the model.
- Per uncached query, the fleet does it once per shard of a copy. With 105M-page shards that is 953 × (0.028 + 0.105) ms = 127 CPU-ms.
- At 30 misses/s that is 3.8 cores, 7.6 with the model's 50% headroom, about 0.4 AX102. It is inside the cost model's per-page time: cores went from 1,543 to 1,550.
- Under the old implementation it would have been 953 × 4.6 ms = 4.4 CPU-s per miss, or 131 cores at 30 misses/s.
- Wall-clock latency is per shard, in parallel: 0.13 ms.

## The 0.911 CPU reference, reconciled (third review, section 3)

1. **What 0.911 is measured against.** It is W's routed first stage (top 160, 4/64 ranges, safe threshold) divided by the base (top 10, 20/64, safe threshold): 0.779 / 0.855 ms. Both were measured single-threaded in the same laptop session on 8.8M MS MARCO passages, all in RAM ([runs/phase10-e10/w/time](runs/phase10-e10/w/time/summary.md)). It is a ratio of two in-RAM timings on a passage corpus.
2. **Is 0.322 fixed or repriced?**
   - In the Stage 5 rule for W, it is a fixed calibration reference. `stage5.py` has `MODEL_BASE_NS = 0.526 × 0.322`, and r_abs divides W's measured time by that constant (17.77 ms at 104.9M pages).
   - The rule's r\* = max(0.911, …) prices W at 0.911 × 17.77 = 16.19 ms per shard. The base's re-pricing to 0.4888 is a separate rule and does not feed back into W's.
3. **Does the W measurement include RAM pressure?** Yes. W was timed in the same capped memory groups: 7.42 ms all in RAM, 4.0 disk reads per query at 5%, 8.51 model ms.
4. **Does 0.911 × the re-priced base double-count?**
   - It does not count the same effect twice. Instead it gives W the base's RAM slowdown (2.19×, from 12.30 to 26.98 ms) in place of W's own measured one (1.15×, from 7.42 to 8.51).
   - The base reads 5/16 of each list and W 1/16, which is why their slowdowns differ.
   - So interpretation B contradicts W's direct measurement. It is a pessimistic sensitivity, not a consistent estimate.
5. **Is W's direct timing complete?** It covers the shard's work: query analysis, list lookup, block decoding, scoring, top-160 selection with the floor, and disk reads at the cap. Routing (0.133 ms) is added. Per miss, the coordinator's gather and merge are charged separately (2.00 ms). E12b's decode is still to be added.
6. **What model ms contains:**
   - single-query wall time all in RAM on an idle 4-vCPU runner;
   - plus each extra disk read at the cap × 0.272 ms.

   The cost model charges disk waits as if a core were blocked. That is conservative where other queries could use the core during a wait. CPU time and disk wait are not separated.
7. **What is charged separately:**
   - coordinator gather and merge, per miss, in the router line;
   - judge GPUs;
   - page encoders, crawl, storage and the other bill lines;
   - from E12b, prefix decoding at the coordinator.
8. **SMT and utilization:** the same `smt_gain` 1.31 and `cpu_util` 0.5 are applied to every architecture.

**Compressed W192 (237.7 B/page) under each reading**, from [python/e10_cost.py](python/e10_cost.py):

| Interpretation | ms per 105M shard | 50 q/s, 6 GPUs at 2,254 pairs/s | 50 q/s, 7 GPUs at 1,683 | 100 q/s at 2,254 |
|---|---:|---|---|---|
| A: 0.911 × the frozen reference (the Stage 5 W rule) | 16.19 | 46 AX102, **$29,525** | 46, $29,826 | 90 AX102, $46,880 |
| A′: A + live routing | 16.32 | 46, $29,525 | 46, $29,826 | 90, $46,880 |
| B: 0.911 × the re-priced base | 24.58 | 68, **$37,600** | 68, $37,901 | 136, $63,766 |
| C: W measured at 5% + routing | 8.64 | 46, **$29,525** | 46, $29,826 | 48, $31,463 |

**Reading the table:**
- At 50 q/s the A and C readings agree: storage, not CPU, sets 46 servers. B is over budget.
- At 100 q/s they diverge. Under A, the "below FINAL at 100 q/s" condition holds against FINAL priced the same way ($50,580). Under C it holds against FINAL measured the same way ($41,036).
- **The frozen rule (A) stays the reported one;** B and C are sensitivities. The cheapest reading is not selected.

## V5 results: the caps validated, and W at 46 servers' RAM (22 Dec 2026, run 51079325371)

Run data: [runs/phase10-e10/v5](runs/phase10-e10/v5), with each pass's memory-group dumps and counters in `raw/` and a summary in `memstat.json`. Setup: same shard indexes as Stage 5, same machine type (AMD EPYC 9V74, 4 vCPUs), 3 repetitions.

| Cap | Setting | ms (3 reps) | Disk reads per query, latency pass | Physical read per query | KB read per major fault | File refaults per query | memory.events `max` / oom / oom_kill |
|---|---|---|---|---:|---:|---:|---|
| 5% (29.65 B/page) | base | 29.16, 31.70, 45.34 | 54.06, 54.03, 54.10 | 9.1 MB | 150 | 2,200 | ~29,800 / 0 / 0 |
| 5% | W | 8.46, 10.11, 13.80 | 3.44, 6.09, 3.55 | 0.34-0.76 MB | 144-172 | 82-182 | 1,200-2,000 / 0 / 0 |
| 29.44 B/page (46 AX102) | base | 28.89, 31.86, 31.91 | 53.57, 54.48, 54.51 | 9.1 MB | 151 | 2,220 | ~29,600 / 0 / 0 |
| 29.44 B/page | W | **8.93, 8.79, 10.75** | **4.19, 3.42, 3.30** | 0.33-0.45 MB | 135-180 | 79-108 | 1,300-1,700 / 0 / 0 |

**Rule 1, E12's RAM condition: PASS.** W's model ms at 29.44 B/page is 7.42 + 3.42 × 0.272 + 0.126 = **8.48 ms**, against the 16.86 ms limit. The raw wall-time median of 8.93 ms also passes.

**Rule 2, the main run's 5% results stand: PASS.**
- oom_kill = 0 in every pass.
- memory.max is exactly the intended cap: 3,111,124,992 B (2,967 MiB) and 3,089,104,896 B (2,946 MiB).
- The base reproduces: 12.30 + 54.06 × 0.272 = 27.0 model ms, against Stage 5's 26.98.

**Deviation:** V5 ran no uncapped pass, so the model conversion uses Stage 5's uncapped times. The index and machine type are the same.

**Predictions:** 4 of 4 measured held; 1 is estimated only.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| W model ms at 29.44 B/page (incl. routing) | 8-12 | 8.48 | yes |
| Base model ms at 5% | 23-31 | 27.0 | yes |
| oom_kill | 0 | 0 | yes |
| memory.events `max` > 0 at both caps | yes | 1,200-30,000 per pass | yes |
| Anonymous memory as share of the cap at 5% | 5-35% | **not measured**: the dumps were taken between processes, where anon is 1.7 MB. Estimated from the kth tables' hash maps (5.66M + 0.53M lists): ~160 MB, ~5% | untested (estimate inside the range) |

**Memory and I/O accounting** (third review, section 4):

| Item | Value |
|---|---|
| Physical RAM allowance | 29.44 B/page = 3,089,104,896 B for 104.9M pages, with no OS or service overhead subtracted |
| Index files on disk | postings 34.59 GB; terms 0.71 GB; docs 0.84 GB; kth 0.056 GB; rstats 0.023 GB |
| Prefix store in the test | 20.4 GB synthetic, 194 B/page layout; compressed W192 would be 237.7 B/page, 24.9 GB |
| Process memory | peak RSS 2.5-2.6 GB, counting mapped file pages; anonymous memory not measured during passes (~160 MB estimated, mostly kth hash maps); the routing table is mapped, 22.6 MB |
| File cache after a pass | 2.85-2.91 GB, about 4.9% of the 58.6 GB of index + stores, or ~7.9% of the index files alone |
| Read amplification | each major fault reads 135-180 KB from disk (readahead), against the 4 KB page faulted |
| Physical read volume | base 9.1 MB per query, W 0.33-0.76 MB |
| Memory pressure | constant: peak = max in every pass; PSI `some` avg60 about 3% |
| Swap | none (memory.swap.max = 0) |

**What V5 does not show:**
- **Usable RAM below 100%.** 95% would be 27.97 B/page and 90% 26.50; neither is measured.
- **Fresh queries.** Every pass repeats the same 1,000 queries for its warm-up and its measurement, so it may benefit from query-specific cache warming. This comes on top of the 40% result-cache rate the model already assumes.
- **Settings that share a memory group still share its cache.** At 5% and below, the base's disk reads are the same in every repetition and order (53.4-54.5). W's vary from 3.3 to 6.1 with order, so W's 5% numbers carry some of this effect.

These open points need their own pre-registered run (V6).

## V6: W with less usable RAM, fresh warm-up queries, one memory group per setting (fixed 22 Dec 2026, before the run)

**Setup:**
- Same 105M shard indexes; W only, no gather.
- Every (repetition, cap) runs in **its own memory group**, with the page cache dropped first.
- The **warm-up uses dev queries 1,001-2,000** with their own routes; the measured pass uses queries 1-1,000.
- Caps: none (for the same-run conversion); 29.44 B/page (46 AX102, all RAM); 27.97 (95% usable); 26.50 (90% usable).
- 3 repetitions, with memory accounting.

**Rule:** for 46 AX102, compressed W192 can live with X% usable RAM if W's model ms at that cap, plus routing (0.126), is ≤ **16.86 ms**. Model ms = this run's uncapped time + extra disk reads × 0.272 ms. If X% passes, the 95% / 90% RAM rows of E12.md's sensitivity table become measured-feasible at 46 servers; if not, they stay failures.

**Predictions:**

| Quantity | Predicted |
|---|---|
| W uncapped (fresh warm-up) | 7-8 ms |
| W disk reads per query at 29.44 B/page with fresh warm-up | 3-10 (no longer warmed by its own queries) |
| W model ms at 29.44 / 27.97 / 26.50 B/page, incl. routing | 8-11 / 8-12 / 8-13 |
| All three pass the 16.86 ms rule | yes |
| oom_kill | 0 |

## Where routed W loses relevance at 138M: an error decomposition (third review, section 17; existing artifacts only)

[python/e10_decomp.py](python/e10_decomp.py), from run 51033107664's pools and judge scores; [runs/phase10-e10/decomp/v2-138m.json](runs/phase10-e10/decomp/v2-138m.json).
- A pool's **ceiling** is the nDCG@10 of its best possible ordering by the judgments, with trec_eval's linear gains, averaged over queries.
- Pooled counts of relevant passages are not used: DL22 marks 47,739 passages relevant at grade ≥ 2 over 76 queries, because judgments were copied onto near-duplicates, so passage counts are dominated by duplicates.

| Set | Ceiling, BM25 pool of 320 | Ceiling, exhaustive top 160 | Ceiling, routed top 160 | W routed (actual) | W full (actual) |
|---|---:|---:|---:|---:|---:|
| DL21 | 0.890 | 0.859 | 0.774 | 0.599 | 0.659 |
| DL22 | 0.779 | 0.713 | 0.611 | 0.439 | 0.502 |

**The losses**, as the third review's categories, in nDCG@10 of routed W against a perfect result:

| Category | DL21 | DL22 |
|---|---:|---:|
| D: relevant passages beyond BM25's top 320 (lexical recall) | 0.110 | 0.221 |
| C: in BM25's ranks 161-320 only | 0.031 | 0.066 |
| B: in the exhaustive top 160 but lost to routing | 0.086 | 0.102 |
| E: reached the judge but not ordered into the top 10 (routed) | **0.174** | **0.172** |
| E for the whole-index pool, for comparison | 0.200 | 0.211 |
| Queries where routing loses more than the judge | 26% | 29% |

**Reading:**
- **The largest single loss is the judge's ordering:** 0.17 on both sets, measured with W96. W192 is being judged now and may shrink it.
- **Next comes lexical recall beyond rank 320** on DL22 (0.22), then routing (0.09-0.10).
- **A perfect router** would close B, about 0.09-0.10 of ceiling. On W's measured scores, routing costs 0.06 (the own-ranker gap).

**For later (no experiment started):** a stronger judge or a better ordering of the same 160 pages addresses the biggest loss without touching the index. Routing comes second. Any next research project waits for E12 to resolve, as the review asks.

## The train2k router's base quality, with uncertainty (third review, section 14)

**Router:** [runs/phase10-e10/router/router.lgb](runs/phase10-e10/router), sha256 62df5be5….
- Trained on the 2,000 train2k queries by router.py's protocol: LightGBM lambdarank, learning rate 0.05, 63 leaves, min 50 per leaf.
- Split: the first 1,800 queries train, the last 200 stop it early, at 25 trees.
- No explicit seed: LightGBM's default is deterministic.
- Labels: exhaustive top-10 ranges on the 8.8M index.

**Route files** (sha256 prefix): DL19 df1d6162…, DL20 caad53ee…, dev a739e680….

**Base** (top 10, 20/64, safe threshold) **against exhaustive**, nDCG@10 per query, with a paired bootstrap (10,000 resamples):

| Set | Queries | Routed | Exhaustive | Mean difference | 95% CI | Resamples below −0.010 | Queries worse / better | Worst query |
|---|---:|---:|---:|---:|---|---:|---|---:|
| DL19 | 43 | 0.509032 | 0.505891 | +0.003142 | (−0.0030, +0.0093) | 0.0% | 4 / 8 | −0.078 |
| DL20 | 54 | 0.476160 | 0.477707 | −0.001546 | (−0.0094, +0.0057) | 1.9% | 6 / 8 | −0.108 |
| dev | 6,980 | 0.220019 | 0.230018 | **−0.009999** | (−0.0127, −0.0074) | **49.1%** | 177 / 272 | −1.000 |

**Reading:**
- On dev, the measured point estimate meets the pre-registered tolerance by 0.0000007, a technical point-estimate pass.
- Half the bootstrap resamples fall below −0.010, so this is not statistically robust equivalence. The result depends on the router and on sampling.
- With E5d's router the gaps were −0.0094 / −0.0038 / −0.0091. With E7b's router, DL19 fails (−0.0108). All three are kept; none is picked for being the best.

## Body-only replay of the document prefix test (22 Dec 2026, run 51079336503)

Run data: [runs/phase10-e10/prefix-docs-body](runs/phase10-e10/prefix-docs-body).
- Same BM25 index (title + body), same 14,080 candidate pairs: the candidate set is checked identical to run 51024789565.
- The judge reads only the body. Same tokenizer, model and tie-breaking.

| Set | Layout | W 96 | W 192 | W 480 | 96 − max(192, 480) | **192 − 480** |
|---|---|---:|---:|---:|---:|---:|
| DL19 documents | title + body (Test 1) | 0.620157 | 0.629745 | 0.622446 | −0.0096 | +0.0073 |
| DL19 documents | **body only** | 0.603796 | 0.618427 | 0.616320 | −0.0146 | +0.0021 |
| DL20 documents | title + body (Test 1) | 0.557375 | 0.595981 | 0.599521 | −0.0421 | −0.0035 |
| DL20 documents | **body only** | 0.553913 | 0.583117 | 0.599333 | −0.0454 | **−0.0162** |

The earlier "−0.039" and "−0.042" for DL20 were both correct: they are 96 − 192 and 96 − 480 with title + body.

**Deployment criterion for the production layout** (192 loses ≤ .010 to 480 on each set): **FAIL on DL20 (−0.0162).** DL19 passes (+0.0021).

**Predictions:** 2 of 2 held.
- Body-only 96 loses more than .010 on at least one set: −0.0146 / −0.0454, held.
- Body-only 192 within .020 of 480 on both sets: +0.0021 / −0.0162, held.

**Decision (third review, Case B):** **W192 is not adopted as the production architecture**, and E12c's full-scale test is not launched. W96's frozen failure stands. The titles were what carried W192 past the gate on DL20: without them, 192 tokens of body reach less of the answer than 480.

## W192's own quality on the v1 pools (22 Dec 2026; predictions in E12.md, commit cc63235)

The regenerated pools reproduce the recorded BM25 and W96 scores exactly. nDCG@10; dev also as MRR@10, the metric reported before:

| Mode | Set | W96 | W192 | W192 − W96 | FINAL | W192 − FINAL | Exhaustive BM25 | W192 − BM25 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| full | DL19 | 0.7422 | 0.7418 | −0.0003 | 0.704 | +0.038 | | |
| full | DL20 | 0.6909 | 0.6963 | +0.0054 | 0.635 | +0.061 | | |
| full | dev (MRR@10) | 0.3723 | 0.3737 | +0.0014 | 0.306 | +0.068 | | |
| routed | DL19 | 0.5970 | 0.5970 | −0.0001 | 0.574 | +0.023 | 0.506 | +0.091 |
| routed | DL20 | 0.5813 | 0.5810 | −0.0003 | 0.516 | +0.065 | 0.477 | +0.104 |
| routed | dev (MRR@10) | 0.2750 | 0.2765 | +0.0015 | 0.234 | +0.042 | 0.184 | +0.092 |

- **Predictions:** 6 of 6 held. W192 − W96 is within −.010 to +.015 on every set and mode. On these short passages 192 tokens change almost nothing.
- **D4.2 against FINAL:** pass, ≥ +0.023 on every v1 endpoint.
- **Routed W192 ≥ exhaustive BM25 − 0.010:** pass.
- **Own-ranker gap** (W192 routed − full): −0.145 / −0.115 / −0.097, unchanged from W96.

## V6 results: less usable RAM, fresh warm-up queries, one memory group per setting (22 Dec 2026, run 51090342315)

Run data: [runs/phase10-e10/v6](runs/phase10-e10/v6).
- Each (repetition, cap) is its own memory group, page cache dropped first.
- Warm-up on dev queries 1,001-2,000; measured on 1-1,000. 3 repetitions.
- memory.max as intended: 3,089,104,896 / 2,934,964,224 / 2,780,823,552 B. oom_kill 0 in every pass; the cap was reached in every capped pass.

| Cap | ms (3 reps) | Disk reads per query | Physical read per query | Model ms + routing (rule ≤ 16.86) |
|---|---|---|---:|---:|
| none (16 GB VM, 35 GB index) | 11.22, 11.32, 11.24 | 7.97, 7.97, 7.97 | | (base of the conversion) |
| 29.44 B/page (46 AX102, all RAM) | 13.42, 13.18, 13.17 | 12.03, 12.13, 11.85 | 2.0-2.3 MB | **12.47: pass** |
| 27.97 B/page (95% usable) | 13.68, 13.55, 13.65 | 12.90, 12.90, 12.85 | 2.1-2.3 MB | **12.71: pass** |
| 26.50 B/page (90% usable) | 13.65, 13.80, 13.72 | 13.18, 13.62, 13.13 | 2.3-2.6 MB | **12.78: pass** |

**Rule: pass at all three.** For 46 AX102, W's first stage fits with 95% or 90% of RAM usable. The "95% / 90% usable RAM" rows of E12.md's sensitivity table were failures only because they were unmeasured; for W's time they are now measured-feasible. They become relevant again only if a quality-valid W fits the storage.

**Predictions:** 3 of 7 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| W uncapped | 7-8 ms | 11.24 | **no** (above) |
| Disk reads at 29.44 B/page | 3-10 | 12.0 | **no** (above) |
| Model ms at 29.44 B/page | 8-11 | 12.47 | **no** (above) |
| Model ms at 27.97 B/page | 8-12 | 12.71 | **no** (above) |
| Model ms at 26.50 B/page | 8-13 | 12.78 | yes |
| All three pass 16.86 | yes | yes | yes |
| oom_kill | 0 | 0 | yes |

**What V6 shows about the earlier timing:**
- **Stage 5 and V5 warmed up on the very queries they then measured.** With fresh queries, W reads 3.5 times as much from disk: 12 reads per query instead of 3.4.
- Even "uncapped" is not all in RAM: the runner's 16 GB holds less than half of the 35 GB index, so W makes 8 reads per query there.
- **The frozen W verdict is unaffected:** 12.5 ms is below the 16.19 ms the rule charges.
- **The base was measured with the same repeated-query warm-up**, so its 54 reads per query may understate a fresh workload too. The frozen re-pricing ($37,629) stands, but **the base could cost more**. This is noted as an open risk, not re-priced.

## V7: fresh-query timing of the base, W and FINAL (fixed 22 Dec 2026, before the run; fourth review, section 14)

**Why:** V6 timed W with fresh warm-up queries and found 3.5× more disk reads than the repeated-query method. The base and FINAL were only measured the repeated-query way, so their costs may be understated.

**Setup:** V6's method, on the same 105M shard indexes (artifacts listed in [runs/phase10-e10/stage5/artifacts.md](runs/phase10-e10/stage5/artifacts.md)).
- Base, W and FINAL each in their own memory group, page cache dropped first.
- Warm-up on dev queries 1,001-2,000 (own routes); measured on 1-1,000.
- Caps: none; 29.44 B/page (46 AX102: W's fleet); 43.52 B/page (68 AX102: the base's fleet with fleet, RAM and time solved together).
- 5 interleaved repetitions; memory accounting, faults, disk input and user + system CPU per measured pass.
- FINAL uses the synthetic 48-byte sketch store, as in Stage 5. No gather.

**What it decides:**
- No frozen verdict changes.
- V7 gives the contemporary measured time per 105M-page shard for each design: same-run uncapped time + extra disk reads × 0.272 ms + routing 0.126. The current-evidence cost table (view B) is re-priced with it, and RAM is interpolated between the two caps for each design's own fleet.
- Frozen view A is kept beside it.

**Predictions:**

| Quantity | Predicted |
|---|---|
| Base model ms, 29.44 B/page | 25-45 |
| Base model ms, 43.52 B/page | 20-40 |
| W model ms, 29.44 B/page | 11-16 |
| FINAL model ms, 29.44 B/page (Stage 5 repeated-query: 21.34 at 29.65) | 21-40 |
| Median design: fresh-query disk reads per query at 29.44 B/page ≥ the repeated-query value at 29.65 (base 54, W 3.4, FINAL 49) | yes |
| oom_kill | 0 |

## Error decomposition, corrected (fourth review, section 16)

[python/e10_decomp2.py](python/e10_decomp2.py); data in [runs/phase10-e10/decomp](runs/phase10-e10/decomp). The actual ranker is now **W192**.

**Method:**
- Oracle@10 of a pool = its judged documents placed best-first, divided by the collection's ideal DCG@10 (trec_eval linear gains).
- The terms telescope: their mean sums exactly to 1 − actual, checked per set.
- Exhaustive pools are nested (top 1000 ⊇ 320 ⊇ 160). The routed top 160 is not a subset of the exhaustive top 160, so the routing term is signed per query.

**v1, 8.8M passages** (deep pool: exhaustive top 1,000, computed for this; the exhaustive top 160 matches the frozen pool exactly):

| Term (mean nDCG@10 lost) | DL19 | DL20 | dev |
|---|---:|---:|---:|
| beyond the exhaustive top 1000 | 0.024 | 0.036 | 0.141 |
| top 1000 → top 320 | 0.031 | 0.027 | 0.081 |
| top 320 → top 160 | 0.014 | 0.037 | 0.068 |
| **routing: top 160 → routed top 160** | **0.200** | **0.163** | **0.214** |
| judge ordering of the routed 160 | 0.134 | 0.157 | 0.186 |
| = 1 − W192 routed | 0.403 | 0.419 | 0.690 |
| Queries where the largest term is routing / judge / beyond 1000 | 11 / 26 / 4 of 43 | 14 / 32 / 4 of 54 | 1,685 / 1,999 / 2,245 of 6,980 |
| Unjudged share of W192's top 10 | 16.7% | 11.9% | 95.5% (one judgment per query) |

**v2, 138M passages** (deepest pool kept: the merged top 320):

| Term | DL21 | DL22 |
|---|---:|---:|
| beyond the top 320 (lexical recall) | 0.110 | **0.221** |
| top 320 → top 160 | 0.031 | 0.066 |
| routing (signed; queries where it is negative) | 0.086 (5) | 0.102 (17) |
| judge ordering of the routed 160 | **0.175** | 0.174 |
| = 1 − W192 routed | 0.401 | 0.563 |
| Queries where the largest term is judge / beyond 320 / routing | 28 / 15 / 10 of 53 | 28 / 34 / 12 of 76 |
| Unjudged share of W192's top 10 | 8.1% | 15.7% |

Relevant passages (grade ≥ 2) by fate at 138M:

| Fate | DL21 | DL22 |
|---|---:|---:|
| outside the top 320 | 1,994 | 46,732 (near-duplicate judgments) |
| lost before the top 160 | 359 | 288 |
| lost to routing | 439 | 312 |
| reached the judge, placed in its top 10 | 232 | 196 |
| reached the judge, placed lower | 403 | 211 |

**Correction to the earlier summary:** "the judge's ordering is the largest loss" holds for DL21 only.
- On **DL22 the largest loss is lexical recall beyond the top 320** (0.221 against 0.174).
- **At 8.8M, routing is the largest loss** on all three sets: 0.16-0.21.

Which loss dominates depends on corpus size and query set. No single fix addresses all three.

## V7 results: fresh-query timing of the base, W and FINAL (22 Dec 2026, run 51104751260)

Run data: [runs/phase10-e10/v7](runs/phase10-e10/v7).
- Runner: AMD EPYC 9V45, 4 vCPUs.
- Each design in its own memory group; warm-up on dev queries 1,001-2,000, measured on 1-1,000; 5 interleaved repetitions.
- oom_kill 0 in all 45 passes.
- Model ms = same-run uncapped time + extra disk reads × 0.272 ms + routing 0.126.

| Design | RAM | ms (median, range) | Disk reads per query | Physical read per query | CPU per query (user + sys, all passes) | Model ms per 105M shard | q/s on 4 threads |
|---|---|---|---:|---:|---:|---:|---:|
| base | none | 16.31 (15.79-16.86) | 18.9 | 1.84 MB | 12.9 ms | 16.44 | 258 |
| base | 29.44 B/page | 29.71 (29.14-29.72) | 54.0 | 9.19 MB | 17.8 ms | **25.98** | 43 |
| base | 43.52 B/page | 25.84 (25.51-28.58) | 43.2 | 6.25 MB | 16.0 ms | **23.04** | 77 |
| W | none | 9.22 (9.07-9.33) | 8.0 | 0.99 MB | 7.9 ms | 9.35 | 441 |
| W | 29.44 B/page | 11.30 (10.59-12.37) | 12.1 | 2.17 MB | 8.8 ms | **10.47** | 265 |
| W | 43.52 B/page | 10.06 (9.93-10.44) | 9.3 | 1.16 MB | 8.1 ms | **9.71** | 433 |
| FINAL | none | 11.19 (10.84-11.80) | 13.5 | 1.31 MB | 8.7 ms | 11.32 | 407 |
| FINAL | 29.44 B/page | 23.72 (23.40-24.07) | 50.8 | 7.33 MB | 12.7 ms | **21.44** | 55 |
| FINAL | 43.52 B/page | 17.98 (17.50-18.75) | 33.2 | 4.17 MB | 10.6 ms | **16.68** | 122 |

**Predictions:** 5 of 6 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Base model ms at 29.44 B/page | 25-45 | 25.98 | yes |
| Base model ms at 43.52 B/page | 20-40 | 23.04 | yes |
| W model ms at 29.44 B/page | 11-16 | 10.47 | **no** (below) |
| FINAL model ms at 29.44 B/page | 21-40 | 21.44 | yes |
| Fresh-query disk reads ≥ the repeated-query value, for the median design (FINAL) | yes | 50.8 vs 49.2 | yes |
| oom_kill | 0 | 0 | yes |

The base read 54.0 against 54.0 before, effectively equal.

**Different machine:** this runner (EPYC 9V45) was faster than V6's (9V74). W's uncapped time was 9.22 ms against 11.24. View B uses V7's numbers for every design, so all are compared on one machine.

## View B: current-evidence pricing from V7, with fleet, RAM, time and disk bandwidth solved together

[python/v7_cost.py](python/v7_cost.py); data in [runs/phase13-e13/v7-cost.json](runs/phase13-e13/v7-cost.json).

**Method:**
- RAM per page comes from each design's own fleet. Model ms and disk read per shard-query are interpolated between V7's two caps, and held flat above 43.52 B/page (conservative).
- **New constraint, disk bandwidth.** Fleet physical read = 953 shards × read per shard-query × misses/s. At the 2× peak it must stay ≤ 6.0 GB/s per server: 2 × Micron 7450 at ~3.1 GB/s each, a third-party mixed-workload measurement. The vendor rates them at 6.8 GB/s each, sequential.

| Design | 50 q/s | Index servers, judge GPUs | RAM per page | Model ms per shard | Disk read at the 2× peak, per server | 100 q/s | Highest average q/s under $30k |
|---|---:|---|---:|---:|---:|---:|---:|
| Base (BM25, 20/64) | $34,693 | 66, 0 | 42.2 B | 23.31 | 5.65 GB/s | $56,717 | 32.5 |
| FINAL (BM25 + 1-bit sketch, 4/64) | $32,960 | 58, 0 | 37.1 B | 18.84 | 5.52 GB/s | $45,441 | 35.8 |
| W192 Huffman (not quality-valid on documents) | $29,525 | 46, 6 | 29.4 B | 10.47 | 2.70 GB/s | $34,400 | 67.0 |
| **E13g** (W + lead/evidence in 240 tokens, 255-context code, 257.94 B/page) | **$29,525** | **46, 6** | 29.4 B | 10.47 | 2.70 GB/s | **$34,400** | **67.0** |
| W + lead/evidence in 480 tokens, Huffman (453.17 B/page) | $34,664 | 60, 6 | 38.4 B | 9.98 | 1.45 GB/s | $35,868 | none |
| W480 plain, Huffman | $36,470 | 60, 12 | 38.4 B | 9.98 | 1.45 GB/s | $39,481 | none |

**Disk bandwidth** (third review's audit; units are per 105M-page shard per uncached query, and each query searches one replica of each of the 953 shards):

| Design | Fleet read at 30 misses/s | Per server, average / 2× peak | Reads per second per server, average | Load on 2 × Micron 7450 (6 GB/s) at peak |
|---|---:|---|---:|---:|
| W at 29.44 B/page | 62.0 GB/s | 1.35 / 2.70 GB/s | 7.5K | 45% |
| Base at 42.2 B/page | ~186 GB/s | 2.83 / 5.65 GB/s | ~19K | **94%** |
| FINAL at 37.1 B/page | ~160 GB/s | 2.76 / 5.52 GB/s | ~18K | **92%** |

**Reading the audit:**
- Each read is 135-180 KB, because of readahead, so the drives are bandwidth-bound, not IOPS-bound: the vendor rating is 1M random 4K IOPS.
- **The base and FINAL are close to their drives' limit at peak.** W reads 4 times less per query, because it visits 1/16 of the index instead of 5/16.
- Prefix gathers add 160 records per miss across the fleet, about 20 MB/s: negligible.
- Index refresh writes about 28 MB/s across the fleet (367 B/page × 100B pages × 2 copies per 30 days): negligible.
- A real-hardware measurement could move these limits either way.
- **The earlier cost model had no disk-bandwidth limit.** For the base and FINAL it now binds or nearly binds. For W it does not.

**Correction to view B (22 Dec 2026).** The first version of python/v7_cost.py added routing (0.126 ms) on top of V7's model ms, which already includes it. Removing the double count changes one number: the base at 100 q/s, $57,452 → $56,717. Every 50 q/s price, fleet size and q/s limit is unchanged. The lead/evidence rows now use the measured Rust coordinator time (2.41 + 2.64 + 2.91 ms per miss); their prices are also unchanged.
