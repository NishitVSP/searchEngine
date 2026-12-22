# Concept terms: words and meanings in one inverted index

## The idea in plain words

Our engine finds pages by **words**. That is fast, but a page that says "puncture repair" is missed by a query for "fix a flat tyre". E7 showed the cost grows with the corpus: at 138M passages, BM25's top 100 held only 13% of DL22's relevant passages. Page vectors re-rank well, but they can only re-order pages that the words already found.

A **concept term** is a word the machine invented:
- A small neural network (a sparse autoencoder, trained on our own page vectors) learns about 16,000 concepts.
- It describes each page's embedding with the 32 concepts that fire most, each with a strength.
- Concepts are written into the page as extra tokens (`zc412 zc412 zc9077 ...`, repeated by strength).
- They are indexed as their own BM25 field next to the words.

A query gets the same treatment. One pass of the same engine, with the same skipping, the same routing over topical ranges and the same index format, then finds pages that share words, concepts, or both. The page's 1-bit sketch (E7) re-ranks the top 100.

## What is new here, and what is not

**Not new:** sparse autoencoder features used as retrieval terms.
- Latent Terms (Clavié et al., 2026): BM25 over SAE features of a dense retriever matches the dense model on BEIR; 0.417 vs 0.424 nDCG@10 on MS MARCO.
- SPLARE (Formal et al., 2026).
- SAE-SPLADE (Zong et al., 2026).
- Monosemantic Retrieval (Nagar & Wilder, 2026): learned per-feature weights and a dense re-rank of the top 200.
- BM25 over visual words (Han et al., 2026).

**What this design adds, as far as our search found:**
1. **Words and concepts in one index, scored in one pass,** as two BM25F fields with their own saturation. The published systems retrieve with concepts alone, or fuse two separate result lists. One pass keeps our pruning, routing and cost model unchanged.
2. **Concepts balanced for posting-list length.** A plain autoencoder's concepts are Zipfian: a few fire on most pages, and in our first run one fires on every page. Our engine's cost is posting-list work. Borrowing the load balancing that mixture-of-experts models use for their experts, a per-concept bias pushes every concept toward the same firing rate, so no concept's list is long.
3. **One encoder pass per page gives everything:** its concepts (indexed) and its 1-bit sketch (48 bytes, for re-ranking). The same holds per query.
4. **A scaling law for it:** whether concepts stop the recall decay E7e and E7f measured. That is the question a 100B-page design needs answered.

Whether this is better than anything published is a result to measure, not a claim made here.

## E8a: concept terms on MS MARCO (predictions fixed 22 Dec 2026, before any concept result)

**Setup:**
- **Corpus:** all 8.8M MS MARCO passages, using E7a's bge-small vectors.
- **Autoencoders:** 16,384 concepts, 32 per page ([python/concepts.py](python/concepts.py)).
  - *plain*, indexing only concepts on at most 5% of pages;
  - *balanced*, every concept pushed toward 32/16,384 of pages.
- **Index:** one per autoencoder, with `text:1:0.4` and `concepts:W:0:sep`.
- **Query:** its words plus its 32 concepts, with the concept field weighted `--sep-weight concepts=A`.
- **Tuning:** W and A are chosen on 2,000 MS MARCO training queries (not in any test set), then tested once on DL19, DL20 and dev.

| Prediction | Value |
|---|---|
| Concepts alone, best autoencoder | DL19 0.55-0.68, dev MRR@10 0.25-0.33 (dense exact: 0.696 / 0.346) |
| Words + concepts in one pass | at least the better of words alone and concepts alone on every set; DL19 0.62-0.72 |
| Recall@1000 on DL19, words + concepts | ≥ 0.85 (BM25 0.762, dense exact 0.812) |
| Words + concepts, then the 1-bit re-rank of the top 100 | DL19 ≥ 0.71 (BM25 + the same re-rank: 0.693) |
| Balanced autoencoder: longest posting list / median | < 5 (plain: > 100) |
| Balanced vs plain, quality | within 0.02 on every set |
| Query time, words + concepts vs words alone (same index, one thread) | 1.5-4x |

**Decision rule:**
- Concepts go into the engine's design if, on all three sets, words + concepts + re-rank beats BM25 + re-rank (E7's hybrid) by at least 0.02, at no more than 2x the query time.
- If so, E8b measures the scaling law (0.3M-8.8M, as in E7e): does recall still decay? E8c prices it at 100B.
- If not, the results are reported, and a retrieval-tuned autoencoder is the next attempt.

## E8a results (22 Dec 2026, laptop, 8.8M passages)

Tuned on the 2,000 training queries: plain W=0.3, balanced W=0.1, both at query weight A=1 (larger A hurt every time). Run data: [runs/phase8-e8](runs/phase8-e8).

| Method | DL19 | DL20 | dev | DL19 recall@1000 | + 1-bit re-rank of top 100 | ms/query (k=10, 1 thread) |
|---|---:|---:|---:|---:|---|---:|
| Words (BM25) | 0.506 | 0.477 | 0.184 | 0.763 | 0.693 / 0.626 / 0.303 | 1.75-1.88 |
| Plain concepts alone | 0.544 | 0.500 | 0.225 | 0.737 | 0.672 / 0.630 / 0.312 | 23.1 |
| Words + plain concepts | 0.619 | 0.570 | 0.273 | **0.848** | 0.678 / 0.652 / **0.320** | 32.4 |
| Balanced concepts alone | 0.548 | 0.527 | 0.239 | 0.682 | 0.641 / 0.635 / 0.304 | 13.5 |
| **Words + balanced concepts** | **0.636** | **0.607** | **0.280** | 0.791 | 0.657 / **0.662** / 0.318 | 38.6 |
| *Dense exact (E7a), for reference* | *0.696* | *0.702* | *0.346* | *0.812* | | |

| Concept statistics | Plain | Balanced |
|---|---:|---:|
| Longest posting list | 8,841,823 pages (every page) | 518,957 |
| Median posting list | 3,800 | 15,064 |
| Share of postings in the top 1% of concepts | 31% | 7% |
| Reconstruction error after 2 epochs | 0.117 | 0.142 |

**What it shows**

1. **Concepts are a large first-stage upgrade on their own.** Words + balanced concepts beat BM25 by 0.13 (DL19), 0.13 (DL20) and 0.10 (dev), in one pass of the same engine. Plain concepts raise dev recall@1000 from 0.857 to 0.954.
2. **Balancing helps quality and spreads the lists:** 0.636 vs 0.619 on DL19, and the longest list is 17x shorter. But it is far from the even spread aimed for: the longest list is 34x the median.
3. **They cost about 20x the query time,** against the 1.5-4x predicted. 32 query concepts, each with a long list of similar-sized scores, leave the skipping little to skip. Concepts alone with balancing take 13.5 ms; together with words, 38.6 ms, more than the two apart.
4. **After the 1-bit re-rank, most of the gain is gone.** The re-rank already brings the meaning of the text to BM25's top 100. At this size concepts help mainly by finding candidates BM25 misses, and BM25's top 100 is still fairly complete at 8.8M. E7f showed that changes at 138M.

**Verdict by the rule fixed before the run: not adopted.** It needed 0.02 over BM25 + re-rank on all three sets at no more than 2x the time. It got -0.015 / +0.025 / +0.017 (plain), at 18.5x.

**Predictions:** 1 of 7 held.

| Prediction | Predicted | Measured (best autoencoder) | Held? |
|---|---|---|---|
| Concepts alone | DL19 0.55-0.68, dev 0.25-0.33 | 0.548, 0.239 | **no** (just below) |
| Words + concepts ≥ both parts; DL19 0.62-0.72 | yes | 0.636, above both parts on every set | yes |
| Recall@1000 on DL19 ≥ 0.85 | ≥ 0.85 | 0.848 (plain), 0.791 (balanced) | **no** |
| With re-rank, DL19 ≥ 0.71 | ≥ 0.71 | 0.678 | **no** |
| Balanced: longest list / median < 5 | < 5 | 34 | **no** |
| Balanced within 0.02 of plain | every set | DL20 +0.037 | **no** |
| Time vs words alone | 1.5-4x | 18.5-20.5x | **no** |

## E8b: cheaper concept queries (predictions fixed 22 Dec 2026, before the run)

E8a's cost came from the query side: 32 concepts, many with long lists. [scripts/e8b.sh](scripts/e8b.sh) keeps each query's KQ strongest concepts (4, 8 or 16), and only those on at most QCAP of the pages (5%, 1% or 0.2%). The pages are unchanged, so no index is rebuilt.
- **Selection:** on the 2,000 training queries, the best MRR@10 among settings at most 2x words-alone time on dev.
- **Test:** once on DL19, DL20 and dev, with the 1-bit re-rank of the top 100 and the top 200.

| Prediction | Value |
|---|---|
| Words alone on the training queries | MRR@10 0.18-0.20 |
| A setting at ≤ 2x the time exists | yes, for both autoencoders |
| Its training MRR@10 | ≥ words alone + 0.03 |
| Time vs KQ | roughly proportional: 16 ≈ 2x 8 ≈ 4x 4 (±50%) |
| Chosen setting + re-rank of the top 200 vs words + the same re-rank (E7d: 0.698 / 0.637 / 0.309) | ≥ +0.01 on at least 2 of 3 sets |

**Decision rule:**
- If the chosen setting with the top-200 re-rank beats words + re-rank by at least 0.02 on all three sets at no more than 2x the time, concept terms go to the scale test (E8c).
- If not, they are not adopted at this size. E8c still runs if their first-stage gain, before re-ranking, stays at least +0.05 on all three sets at ≤ 2x the time, because the benefit they are meant for is recall on larger corpora.

## E8b results (22 Dec 2026)

**Training queries** (MRR@10; time on dev, one thread, relative to words alone). Words alone: 0.172. Run data: [runs/phase8-e8/e8b](runs/phase8-e8/e8b).

| Query concepts | ≤ 0.2% of pages | ≤ 1% | ≤ 5% |
|---|---|---|---|
| plain, 4 | 0.177 (0.81x) | 0.190 (0.82x) | 0.208 (1.21x) |
| plain, 8 | 0.185 (0.87x) | **0.210 (1.14x)** | 0.235 (2.29x) |
| plain, 16 | 0.198 (1.39x) | 0.225 (2.66x) | 0.246 (6.44x) |
| balanced, 4 | 0.197 (0.66x) | 0.228 (0.77x) | 0.229 (0.79x) |
| balanced, 8 | 0.200 (0.95x) | 0.242 (1.46x) | **0.242 (1.57x)** |
| balanced, 16 | 0.208 (2.12x) | 0.254 (4.99x) | 0.254 (5.50x) |

**Test, the chosen settings** (DL19 / DL20 / dev):

| Setting | First stage | + re-rank of top 100 | + re-rank of top 200 | Time |
|---|---|---|---|---:|
| Words alone (E7d) | 0.506 / 0.477 / 0.184 | 0.693 / 0.626 / 0.304 | 0.698 / 0.637 / 0.309 | 1.00x |
| Words + 8 plain concepts (≤ 1%) | 0.522 / 0.511 / 0.222 | 0.683 / 0.640 / 0.315 | 0.672 / 0.651 / 0.317 | 1.14x |
| **Words + 8 balanced concepts (≤ 5%)** | **0.607 / 0.586 / 0.258** | 0.655 / 0.656 / 0.318 | 0.653 / 0.665 / 0.319 | 1.57x |

**What it shows**

1. **The cost problem is solved by the query side.** Eight balanced concepts give +0.10 / +0.11 / +0.07 over BM25 at 1.57x the time, where E8a's 32 cost 20x.
2. **Four balanced concepts are faster than words alone:** 0.66-0.79x, at +0.03 to +0.06 MRR@10 on the training queries. Strong concept matches raise the bar that pages must beat early, so the engine skips more word postings.
3. **After the re-rank, DL19 loses** (-0.045 against words + re-rank) while DL20 (+0.028) and dev (+0.010) gain. The concepts and the 1-bit sketch come from the same embedding, so their errors are the same. Pages that only resemble the query in embedding space are favoured twice, and push out pages BM25 matched exactly. BM25 + sketch works because its two stages are independent.

**Verdict by the rule fixed before the run:** not adopted at this size, since the gain is not ≥ 0.02 on all three sets after the re-rank. But the first-stage gain is ≥ +0.05 on all three at ≤ 2x the time, so the scale test (E8c) runs.

**Predictions:** 3 of 5 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Words alone, training MRR@10 | 0.18-0.20 | 0.172 | **no** |
| A setting at ≤ 2x exists | both autoencoders | both | yes |
| Its training MRR@10 ≥ words + 0.03 | yes | +0.038 / +0.070 | yes |
| Time roughly proportional to KQ | 16 ≈ 2x 8 ≈ 4x 4 (±50%) | balanced ≤ 5%: 0.79, 1.57, 5.50 | **no** |
| Re-rank of top 200 ≥ +0.01 on 2 of 3 sets | yes | DL20 +0.028, dev +0.010 | yes |

## E8c: fused re-rank and the scaling law (predictions fixed 22 Dec 2026, before the run)

**(a) Fusion.** The re-rank keeps the first stage's evidence:
- each candidate's score is its sketch score plus λ x its first-stage score, both standardized over the query's top 200 ([python/e7_rerank.py](python/e7_rerank.py) `fuse`);
- λ ∈ {0, 0.25, 0.5, 1, 2} is tuned on the 2,000 training queries, separately for words alone and for words + 8 balanced concepts.

**(b) Scale.** Both pipelines at 0.3M, 1M and 3M passages (E7e's subsets, every judged passage kept) and at 8.8M ([scripts/e8c.sh](scripts/e8c.sh)).

| Prediction | Value |
|---|---|
| Best λ is above 0 | for both first stages |
| Words + fused re-rank vs words + pure re-rank (0.698 / 0.637 / 0.309) | +0.00 to +0.03 on each set |
| Words + concepts + fused re-rank vs words + fused re-rank, 8.8M | ≥ +0.01 on all three sets |
| First-stage gain of concepts, per 10x more passages | ≥ 0 on all three sets (BM25 decays, concepts less) |
| Fused-re-rank gain of concepts, per 10x | ≥ 0 on at least 2 of 3 sets |
| Time at k=200, words + concepts vs words | 1.2-2.5x |

**Decision rule:**
- Concepts become part of the engine's index format if both hold:
  - at 8.8M, words + concepts + fused re-rank beats words + fused re-rank by at least 0.01 on all three sets;
  - that gain's slope per 10x is ≥ 0 on at least 2 of 3 sets, so it holds or grows toward 100B.
- Otherwise the final engine is BM25 with the 1-bit (fused) re-rank, and concept terms are recorded as a measured, non-adopted design.

## E8c results (22 Dec 2026)

λ = 0.25 won on the training queries for both first stages. Each cell shows DL19 / DL20 / dev. Run data: [runs/phase8-e8/e8c](runs/phase8-e8/e8c).

| Passages | Words | Words + concepts | Words, fused re-rank | Words + concepts, fused re-rank |
|---:|---|---|---|---|
| 0.3M | 0.494 / 0.479 / 0.561 | 0.621 / 0.600 / 0.672 | 0.723 / 0.661 / 0.745 | 0.708 / 0.675 / 0.758 |
| 1M | 0.503 / 0.479 / 0.424 | 0.621 / 0.594 / 0.533 | 0.717 / 0.652 / 0.605 | 0.696 / 0.672 / 0.621 |
| 3M | 0.506 / 0.480 / 0.298 | 0.606 / 0.593 / 0.393 | 0.716 / 0.648 / 0.456 | 0.678 / 0.668 / 0.475 |
| 8.8M | 0.506 / 0.477 / 0.184 | 0.607 / 0.586 / 0.258 | **0.704** / 0.636 / 0.306 | 0.664 / **0.660** / **0.326** |

| Concepts' gain over words | DL19 | DL20 | dev |
|---|---|---|---|
| First stage, 0.3M → 8.8M | +0.127 → +0.101 | +0.121 → +0.109 | +0.111 → +0.074 |
| per 10x | -0.020 | -0.008 | -0.025 |
| Fused re-rank, 0.3M → 8.8M | -0.015 → -0.040 | +0.015 → +0.023 | +0.014 → +0.020 |
| per 10x | -0.019 | +0.006 | +0.005 |

Time at k=200 on dev, one thread: words 3.90 ms, words + concepts 5.98 ms (1.53x).

**What it shows**

1. **Fusion barely moves pure re-ranking** (+0.006 / -0.001 / -0.003 for words alone), and it does not rescue DL19 for concepts.
2. **Concepts' first-stage lead shrinks with size** on all three sets, like the dense vectors in E7e. Concepts come from the same embedding, and they inherit its decay.
3. **After re-ranking, concepts split the query sets.** They help DL20 and dev at every size, by about +0.02 and slowly growing. They hurt DL19 at every size, and more as the corpus grows.

**Verdict by the rule fixed before the run: concepts are not part of the engine's index format.** They miss the +0.01 needed on all three sets at 8.8M (DL19: -0.040). The final engine is BM25 with the 1-bit sketch re-ranking the top 200, as E7g measured at 138M. Concept terms stay a supported field (`concepts`), off by default.

**Predictions:** 3 of 6 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Best λ above 0 | both | 0.25 and 0.25 | yes |
| Words: fused vs pure re-rank | +0.00 to +0.03 each | +0.006 / -0.001 / -0.003 | **no** |
| Concepts + fused vs words + fused, 8.8M | ≥ +0.01 all three | -0.040 / +0.024 / +0.020 | **no** |
| First-stage gain, per 10x | ≥ 0 all three | -0.020 / -0.008 / -0.025 | **no** |
| Fused gain, per 10x | ≥ 0 on 2 of 3 | +0.006 / +0.005 on DL20 and dev | yes |
| Time at k=200 | 1.2-2.5x | 1.53x | yes |

## What the encoding research found (E8a-E8c)

- **A new kind of page term works as a first stage.** Concepts from a balanced sparse autoencoder, indexed next to the words in one pass, add +0.10 nDCG@10 over BM25. Four of them per query make the engine *faster* than words alone (0.66-0.79x). As far as our search found, the balancing for posting-list length and the single-pass joint scoring are new.
- **It does not beat the simpler design once a re-rank is added.** Words + 1-bit sketch already brings the embedding's meaning to the candidates. Concepts from the same embedding add candidates that are similar in the same way, and lose on one of three query sets.
- **What would be needed to change this:** concepts from a *different* model than the sketch's, so their errors are independent. Or concepts trained for retrieval rather than reconstruction, as Monosemantic Retrieval and SPLARE train theirs. Both cost GPU time beyond this project's free hardware.

## E9a: a safe starting threshold for the top 200 (predictions fixed 22 Dec 2026, before the run)

- **What changes:** E3f's safe threshold (each list's 10th-largest impact) made top-10 search 0.957x faster with identical results, but the final engine's first stage asks for the top 200. `se kth --k 200` writes `kth-200.bin`, each list's 200th-largest impact. A query then starts with that as its bar, since 200 pages are known to reach it.
- **Exactness:** a test checks identical results with and without the threshold at k = 10, 50 and 200, over 400 random queries each, for whole-index and budgeted search.
- **Measurement:** repeated, interleaved timing of the base (top 10, 5/16, with its threshold) and the final engine (top 200 + sketch, 1/16), each with and without the threshold, in one session.

| Prediction | Value |
|---|---|
| Final engine's results with vs without the threshold (DL19, DL20, dev) | identical |
| Its time with the threshold | 0.90-0.98x of without |
| Its bill at 50 queries/s | ≤ $31.5k (from $32,395) |

**Decision rule:** if the threshold brings the final engine's time to at most 0.95x, the final engine is priced with it. Otherwise the earlier price stands.

## E9a results (22 Dec 2026)

Results with and without the threshold are **identical** on DL19, DL20 and dev. Repeated, interleaved timing on dev, in units of the reference search (spread 3-10%; [runs/phase9-e9a](runs/phase9-e9a)):

| Setting | Without threshold | With threshold | Ratio |
|---|---:|---:|---:|
| Base: BM25 top 10, 5/16 of the index | 0.512 | 0.471 | 0.920 |
| Final engine: BM25 top 200 + sketch re-rank, 1/16 of the index | 0.509 | 0.489 | **0.961** |

With both using the threshold, the final engine needs 1.038x the base's query CPU (E8's session: 1.079x). That would put its bill at $31,661 at 50 queries/s, under $30k to 46 queries/s.

**Verdict by the rule fixed before the run:** the threshold reached 0.961x, not the 0.95x required, so the final engine's price stays **$32,395/month at 50 queries/s**. The threshold is still on in the engine, since its results are exact.

**Predictions:** 2 of 3 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Identical results | identical | identical | yes |
| Time with the threshold | 0.90-0.98x | 0.961x | yes |
| Bill | ≤ $31.5k | $32,395 by the rule ($31,661 measured) | **no** |

## E9b: how fast the page encoder runs on real web pages (predictions fixed 22 Dec 2026, before the run)

The final engine's bill assumes bge-small encodes 512-token web pages at 134K tokens/s x 0.8 / 512 = 209 pages/s on the laptop's RTX 3050, x6 on the server GPU. The 134K comes from short MS MARCO passages (E7a); the 0.8 was a guess for longer inputs.

[python/encode_speed.py](python/encode_speed.py) measures it on 20,000 real FineWeb pages at 128, 256 and 512 tokens. This tests only speed: whether 256 tokens keeps quality on long pages needs a judged long-document set, not on disk.

| Prediction | Value |
|---|---|
| Pages longer than 512 tokens | 40-70% |
| 512 tokens on the RTX 3050 | 170-260 pages/s |
| 256 vs 512 tokens | 1.8-2.3x the pages/s |

**Decision rule:**
- If the measured 512-token speed is more than 20% away from 209 pages/s, the final engine is re-priced with it.
- A 256-token price is reported as an option, not adopted, until its quality is measured.

## E9b results (22 Dec 2026)

bge-small on 20,000 FineWeb pages, RTX 3050 laptop, fp16 ([runs/phase9-e9b](runs/phase9-e9b/encode-speed.json)):

| Max tokens | Pages/s | Tokens/s |
|---:|---:|---:|
| 128 | 631 | 78K |
| 256 | 471 | 104K |
| 512 | **317** | 111K |

Pages average 666 tokens; 88%, 63% and 37% are longer than 128, 256 and 512.

**Verdict by the rule fixed before the run:** 317 pages/s is 52% above the 209 assumed, so the final engine is re-priced.
- **512 tokens:** 10 page GPUs instead of 13, and **$31,492/month at 50 queries/s** (under $30k to 46 queries/s), down from $32,395.
- **256 tokens** would be $31,191, reported only, since its quality is unmeasured.

**Predictions:** 0 of 3 held.

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| Pages longer than 512 tokens | 40-70% | 37% | **no** |
| 512 tokens on the RTX 3050 | 170-260 pages/s | 317 | **no** (faster) |
| 256 vs 512 tokens | 1.8-2.3x | 1.49x | **no** |
