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
