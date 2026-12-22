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
