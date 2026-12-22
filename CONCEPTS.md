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
