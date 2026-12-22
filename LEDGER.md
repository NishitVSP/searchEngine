# Prediction ledger: E10, E11, E12 and their tests (as of 22 Dec 2026, evening)

Every numeric prediction made before a run in the E10 series and after, with its outcome.
- **Predictions are not gates.** A method can beat its prediction interval and miss its gate, and the other way round. Gates are listed separately below.
- **Not independent.** Many predictions share data, models and authors, so the hit rate is a description, not a statistical estimate.
- Earlier phases (E3-E9) keep their tallies in their own documents (ROUTING.md, LEARNED.md, REPRESENTATIONS.md, CONCEPTS.md, CRAWL.md).

Key to the "Category" column: **E10** = the original matched-substitution method; **W96** = predictions made for W; **E10→W** = E10's slope intervals applied to W; **Review** = predictions frozen in E10-REVIEW.md or the later reviews; **Ours** = predictions frozen by the implementer before the run. "Pre" and "Meas" are commits.

## Evaluated predictions

| # | Experiment | Metric | Predicted | Measured | Direction | Status | Category | Pre / Meas |
|---:|---|---|---|---|---|---|---|---|
| 1 | E10 stage 0a | proposer coverage on dev | 20-70% | 97.2% | above | missed | E10 | 38d77c6 / a5a3002 |
| 2 | E10 stage 0a | swap precision | 60-85% | 39% | below | missed | E10 | ebda6a2 / a5a3002 |
| 3 | W at 8.8M | full DL19 | .696-.745 | .742 | | held | W96 | ebda6a2 / 7137544 |
| 4 | W at 8.8M | full DL20 | .652-.719 | .691 | | held | W96 | ebda6a2 / 7137544 |
| 5 | W at 8.8M | full dev | .335-.381 | .372 | | held | W96 | ebda6a2 / 7137544 |
| 6 | W at 8.8M | routed DL19 | .557-.632 | .597 | | held | W96 | ebda6a2 / 7137544 |
| 7 | W at 8.8M | routed DL20 | .510-.606 | .581 | | held | W96 | ebda6a2 / 7137544 |
| 8 | W at 8.8M | routed dev | .242-.297 | .275 | | held | W96 | ebda6a2 / 7137544 |
| 9 | v1 ladder | b(W−F)/10×, full DL19 | −.012 to +.022 | +.003 | | held | E10→W | c0bbcb4 / 55d1376 |
| 10 | v1 ladder | b(W−F)/10×, full DL20 | −.012 to +.028 | −.014 | below | missed | E10→W | c0bbcb4 / 55d1376 |
| 11 | v1 ladder | b(W−F)/10×, full dev | −.012 to +.023 | +.008 | | held | E10→W | c0bbcb4 / 55d1376 |
| 12 | v1 ladder | b(W−F)/10×, routed DL19 | −.040 to +.030 | −.003 | | held | E10→W | c0bbcb4 / 55d1376 |
| 13 | v1 ladder | b(W−F)/10×, routed DL20 | −.040 to +.030 | +.010 | | held | E10→W | c0bbcb4 / 55d1376 |
| 14 | v1 ladder | b(W−F)/10×, routed dev | −.040 to +.030 | +.004 | | held | E10→W | c0bbcb4 / 55d1376 |
| 15 | v2 ladder | b(W−F)/10×, full DL21 | −.012 to +.027 | +.00007 | | held | E10→W | 46c2e5b / 55d1376 |
| 16 | v2 ladder | b(W−F)/10×, full DL22 | −.010 to +.037 | −.011 | below | missed | E10→W | 46c2e5b / 55d1376 |
| 17 | Prefix (a), FineWeb | top-10 overlap, 96 vs 480 | 60-95% | 59.5% | below | missed | W96 | ed1ad24 / e2a4ddf |
| 18 | Prefix (b), documents | 96 loses 0-0.04 to 480 on each set | 0-0.04 | DL19 0.002, DL20 0.042 | above on DL20 | missed | W96 | ed1ad24 / f588451 |
| 19 | Test 2, 138M | W routed DL21 | .490-.570 | .599 | above | missed | Review | ef5026c / c300a2e |
| 20 | Test 2, 138M | W routed DL22 | .335-.420 | .439 | above | missed | Review | ef5026c / c300a2e |
| 21 | Test 2, 138M | W − FINAL routed, DL21 | +.015 to +.065 | +.046 | | held | Review | ef5026c / c300a2e |
| 22 | Test 2, 138M | W − FINAL routed, DL22 | +.015 to +.070 | +.077 | above | missed | Review | ef5026c / c300a2e |
| 23 | E11 B | queries changed | 35-75% | 99.2% | above | missed | Review | ef5026c / 60aaaf8 |
| 24 | E11 B | replacements per query | 3-14 | 12.8 | | held | Review | ef5026c / 60aaaf8 |
| 25 | E11 B | ΔR@160 DL21 | +.003 to +.015 | +.0044 | | held | Review | ef5026c / 60aaaf8 |
| 26 | E11 B | ΔR@160 DL22 | +.002 to +.012 | +.0006 | below | missed | Review | ef5026c / 60aaaf8 |
| 27 | E11 B | routed ΔR@160 DL21 | +.002 to +.015 | +.0001 | below | missed | Review | ef5026c / 60aaaf8 |
| 28 | E11 B | routed ΔR@160 DL22 | +.002 to +.015 | +.0027 | | held | Review | ef5026c / 60aaaf8 |
| 29 | Stage 5 | router features, in RAM / 5% | ≤ .05 / ≤ .5 ms | .020 / .028 | | held | Ours | a2aa4ae / cf9faa2 |
| 30 | Stage 5 | router model per query | .05-.5 ms | .105 | | held | Ours | a2aa4ae / cf9faa2 |
| 31 | Stage 5 | r_rel at 12% | .70-1.00 | .434 | below | missed | Ours | a2aa4ae / cf9faa2 |
| 32 | Stage 5 | r_rel at 5% | .60-1.00 | .320 | below | missed | Ours | a2aa4ae / cf9faa2 |
| 33 | Stage 5 | base model ms at 12% | 12-30 | 17.39 | | held | Ours | a2aa4ae / cf9faa2 |
| 34 | Stage 5 | r_abs at 12% | .6-1.3 | .424 | below | missed | Ours | a2aa4ae / cf9faa2 |
| 35 | Stage 5 | r_abs at 5% | .7-1.8 | .486 | below | missed | Ours | a2aa4ae / cf9faa2 |
| 36 | Stage 5 | gather disk reads per record at 5% | .9-1.0 | 0.0 | below | missed | Ours | a2aa4ae / cf9faa2 |
| 37 | Stage 5 | r\* | .85-1.30 | .911 | | held | Ours | a2aa4ae / cf9faa2 |
| 38 | Stage 5 | outcome | leaning to rejection at 5% | W not rejected; base re-priced up | | missed | Ours | a2aa4ae / cf9faa2 |
| 39 | V5 | W model ms at 29.44 B/page | 8-12 | 8.48 | | held | Ours | 4f4962c / 68bc34a |
| 40 | V5 | base model ms at 5% | 23-31 | 27.0 | | held | Ours | 4f4962c / 68bc34a |
| 41 | V5 | oom_kill | 0 | 0 | | held | Ours | 4f4962c / 68bc34a |
| 42 | V5 | memory.events max > 0 | yes | yes | | held | Ours | 4f4962c / 68bc34a |
| 43 | E12a | mean stored tokens per page | 150-185 | 176.5 | | held | Review | 0f193e9 / 559e754 |
| 44 | E12a | variable-length uint16 | 305-380 B/page | 354.9 | | held | Review | 0f193e9 / 559e754 |
| 45 | E12a | canonical Huffman | 215-300 B/page | 237.7 | | held | Review | 0f193e9 / 559e754 |
| 46 | E12a | exact reconstruction | 100% | 100% | | held | Review | 0f193e9 / 559e754 |
| 47 | Body-only replay | 96 loses > .010 on at least one set | yes | −.0146 / −.0454 | | held | Review | 4f4962c / 86c8136 |
| 48 | Body-only replay | 192 within .020 of 480 on both sets | yes | +.0021 / −.0162 | | held | Review | 4f4962c / 86c8136 |
| 49-54 | W192 v1 | W192 − W96, 3 sets × 2 modes | −.010 to +.015 | −.0003 to +.0054 | | 6 held | Review | cc63235 / 86c8136 |
| 55-58 | W192 v2, 138M | W192 − W96, 2 sets × 2 modes | −.015 to +.020 | −.0015 to +.0022 | | 4 held | Review | cc63235 / 6e1ead8 |
| 59 | V6 | W uncapped | 7-8 ms | 11.24 | above | missed | Ours | 20bcbcb / 5a7aa54 |
| 60 | V6 | disk reads at 29.44 B/page, fresh warm-up | 3-10 | 12.0 | above | missed | Ours | 20bcbcb / 5a7aa54 |
| 61 | V6 | model ms at 29.44 B/page | 8-11 | 12.47 | above | missed | Ours | 20bcbcb / 5a7aa54 |
| 62 | V6 | model ms at 27.97 B/page | 8-12 | 12.71 | above | missed | Ours | 20bcbcb / 5a7aa54 |
| 63 | V6 | model ms at 26.50 B/page | 8-13 | 12.78 | | held | Ours | 20bcbcb / 5a7aa54 |
| 64 | V6 | all three pass 16.86 | yes | yes | | held | Ours | 20bcbcb / 5a7aa54 |
| 65 | V6 | oom_kill | 0 | 0 | | held | Ours | 20bcbcb / 5a7aa54 |

**Totals of evaluated predictions: 65, of which 43 held and 22 missed.** By category:

| Category | Held / evaluated |
|---|---|
| E10 | 0 / 2 |
| W96 | 6 / 8 |
| E10→W | 6 / 8 |
| Review (incl. W192: 10 / 10) | 22 / 28 |
| Ours | 13 / 21 |

**Where the misses point:** most of the 18 misses are on the pessimistic side. W and its first stage did better than predicted (Test 2, Stage 5 ratios), while the novel mechanisms did worse (E10, E11).

## Not evaluated

| Experiment | Predictions | Why |
|---|---|---|
| E10 stages 1-5 (the exchange itself: D2 slopes, pool sizes, exchange gains, costs) | all of E10.md's later predictions | stopped at stage 0a by its own gate |
| E11 C and D | ΔnDCG@10 vs W (DL21, DL22), relative first-stage CPU, recall slope, persistent bytes | retired at gate B |
| V5 | anonymous memory as share of the cap at 5% (5-35%) | not measurable from dumps taken between processes; estimated ~5% |
| E12c | store size 225-263 B/page at 105M, 100% exact, gather + decode CPU, disk reads per gather, W model ms with the store resident | not launched: the body-only replay failed W192 (third review, Case B) |

## Pending (pre-registered, not yet measured)

None.

## Gates and decision rules (not predictions)

| Gate | Outcome |
|---|---|
| E10 stage 0a precision ≥ 60/100 | fail: exchange stopped |
| D3.2 quality at price (W, 8.8M) | pass |
| D3.3 owner's comparisons | non-inferiority to BM25 passes; own-ranker parity fails |
| D3.5 scale slopes | fails on 2/6 (v1) and 1/2 (v2 full) series |
| Test 1, 96-token prefix on documents | fail: W96's $30k claim suspended; 192 passes |
| Test 2, routed W at 138M | pass (D4.1, D4.3 pass) |
| D4.2 on the routed ladder | pass |
| E11 A (opportunity) / B (selector) | pass / fail: retired |
| Stage 5 W rule (r\* ≤ .990) | pass (.911) |
| Stage 5 base rule | applied: $28,819 → $37,629 |
| V5 rules 1 (46 servers' RAM) and 2 (5% results stand) | pass / pass |
| E12a gates: bytes ≤ 263, RAM condition, exact | pass (237.7) / pass (V5) / pass |
| Body-only production layout: 192 loses ≤ .010 to 480 on each set | **fail** (DL20 −.0162): W192 not adopted (Case B) |
| W192 D4.2 against FINAL (v1, v2 ladder) | pass |
| V6: W ≤ 16.86 ms at 100 / 95 / 90% usable RAM | pass / pass / pass |

No prediction made after its result was seen is counted above. The post hoc items are the D4 gates applied to stages 0-4, the extrapolation bootstrap and the error decomposition; they are reported where they appear and labelled as post hoc.
