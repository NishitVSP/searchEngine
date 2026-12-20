# Learned term weights (Phase 4, AI-1 part 1)

Written 18 Dec 2026, before E4a ran. The predictions in section 5 are fixed here, and the git history dates them.

## 1. What the cost claim needs from AI-1

AI-1 is the page encoder of [DECISIONS.md](DECISIONS.md) section 13. The cost model counts on two things:
- **Quality:** learned term weights beat BM25 at about the same index bytes per page and query CPU.
  - Bytes per page and nanoseconds per page are the two largest cost lines.
  - A model that wins on quality but doubles either would raise the bill, not lower it.
- **Throughput:** 2,500 pages/s per GEX45 GPU (`gpu_docs_s` in [cost_model.py](cost_model.py)).
  - That is 4 GPUs, $1,004/month, for 7,000 new pages/s.
  - The drop rule fires below 2,500.

## 2. What the literature says

| | Finding | Source |
|---|---|---|
| Doc-side weights matter most | In one shared training setup, document term weighting gives most of the gain. Query expansion and document expansion largely cancel, so dropping query expansion cuts latency at little cost. | Nguyen, MacAvaney, Yates, ECIR 2023 |
| Doc-only impacts work in a plain inverted index | DeepImpact learns one impact per document term; the query is just its words. It runs on a standard impact index. | Mallia et al., SIGIR 2021 (F03) |
| Expansion on both sides is best on MS MARCO but slow | SPLADE++ reaches dev MRR@10 0.383. Its queries carry tens of weighted terms, and its "wacky" weights defeat dynamic pruning. | Formal et al., SIGIR 2022 (F02); Mackenzie, Trotman, Lin, TOIS 2022 (B09) |
| Engines built for learned weights close the gap | Block-max pruning (BMP) answers SPLADE top-10 in 10.5 ms vs 120.6 ms for MaxScore. | Mallia et al., SIGIR 2024 (B11) |
| Static pruning carries over | Pruning learned sparse indexes gives ~2x speed at ≤ 2% loss, and this holds across engines. | Lassance et al., SIGIR 2023 (C07); Song et al. 2026 (preprint) |
| Inference-free models | Document-only encoders with a learned table for query terms. They are the newest line, mostly preprints (Li-LSR 2025; OpenSearch doc-v2/v3 models, Apache-2.0). | arXiv 2505.01452, 2504.14839 |
| Expansion by generation is expensive | docT5query writes ~40 queries per page with T5. DeepImpact and uniCOIL (d2q) depend on it, which costs far more GPU time than one encoder pass. | Nogueira et al. 2019; Doc2Query--, ECIR 2023 (F06) |

## 3. Scenarios, and how E4a or a later step covers each

| Scenario | Risk to the claim | Covered by |
|---|---|---|
| Expansion adds postings | Bytes/page and CPU grow with postings per page | E4a measures postings, bytes and latency per model, then prunes toward BM25's size |
| Long weighted queries (SPLADE) | Block-max skipping stops working; latency ×10 or more | E4a: query terms and latency vs BM25 on the same machine |
| A query encoder per query | Extra CPU per query (BERT-base, a few ms on one core) | Counted per query, not per page: ~1-2 cores at 100 QPS. uniCOIL and SPLADE need one; DeepImpact and inference-free models do not |
| Expansion by generation (docT5query) | Encoder throughput far below 2,500 pages/s | Only single-pass encoders qualify for production. DeepImpact and uniCOIL (d2q) are measured for quality only |
| 8-bit quantized weights lose quality | Our numbers drift from the published ones | E4a reproduces the published SPLADE++ and BM25 scores |
| Passages are not web pages | Web pages are ~10x longer, and encoders read ≤ 512 tokens | E4b measures throughput per page at web-page lengths; E4c tests on FineWeb |
| MS MARCO weights on web pages | Domain shift | E4c: LLM-judged queries over FineWeb (R06, P05), human TREC judgments stay the ground truth |
| Our engine is not tuned for learned weights | Latency overstated vs BMP-style engines | Stated as a limit; the anytime range budget (Phase 2) still caps the work per query |

## 4. E4a: learned weights in our engine, no GPU

- [scripts/lsr.sh](scripts/lsr.sh) and [.github/workflows/lsr.yml](.github/workflows/lsr.yml): one free GitHub runner per model.
- **Input:** Anserini's public encodings of the 8.8M MS MARCO passages, streamed into `se index --vectors`.
  - Impacts are the learned weights quantized to 8 bits.
  - Queries are Anserini's pre-encoded ones, with a weight given as a repeated term.
  - DeepImpact publishes dev queries only, so we encode DL19/DL20 ourselves and check that our encoding scores dev the same.
- **Models:** uniCOIL without expansion, uniCOIL with docT5query, DeepImpact, SPLADE++ EnsembleDistil.
- **Layouts:**
  - as built;
  - graph bisection;
  - bisection plus pruning to 95% of each page's weight, at 8 and at 6 bits;
  - bisection plus pruning to 80%.
- **Measured:** bytes and postings per page; dev MRR@10, TREC DL19/DL20 nDCG@10 and R@1000; dev latency.
  - Every runner also builds BM25 and times it on the same machine, so latency is a ratio between like CPUs.

## 5. Predictions (fixed before the run)

Published references (Anserini, unquantized weights): BM25 dev MRR@10 0.184, DL19 nDCG@10 0.506, DL20 0.480. SPLADE++ ED: 0.383 / 0.732 / 0.720.

| Prediction | Value |
|---|---|
| BM25 in our engine | dev 0.184 ± 0.005; DL19 0.506 ± 0.01; DL20 0.480 ± 0.01 |
| SPLADE++ ED, our 8-bit impacts, as built | each within 0.01 of 0.383 / 0.732 / 0.720 |
| uniCOIL with docT5query, dev MRR@10 | 0.34–0.36 |
| uniCOIL without expansion, dev MRR@10 | 0.30–0.35 |
| DeepImpact, dev MRR@10 | 0.31–0.34; our query encoding within 0.003 of the published one |
| Postings per page vs BM25 | uniCOIL-noexp 1.0–1.6x; uniCOIL and DeepImpact 2–3.5x; SPLADE++ 3.5–7x |
| Bytes per page, as built | the same ratios as postings, ± 25% |
| Mean dev latency vs BM25 (same machine, as built) | uniCOIL-noexp 1–3x; DeepImpact 1.5–5x; uniCOIL 2–6x; SPLADE++ 8–50x |
| Bisection + 95% pruning + 6 bits vs as built | dev MRR@10 within 0.01 |
| 80% pruning vs bisection alone | ≥ 1.5x faster, dev MRR@10 within 0.02 |
| Best quality at ≤ 3x BM25's mean latency | a model without query expansion, not SPLADE++ |

## 6. After E4a

- **E4b, encoder throughput:** pages/s for single-pass encoders at web-page lengths.
  - Measured on the laptop GPU (RTX 3050) and on CPU with ONNX.
  - Scaled to the GEX45's RTX 4000 Ada by spec sheet, and labeled as computed.
- **E4c, web pages:** encode FineWeb pages with the best single-pass encoder that is free to use (OpenSearch's inference-free models are Apache-2.0; SPLADE-v3 is non-commercial).
  - Measure bytes and latency on web pages.
  - Measure quality on LLM-written, LLM-judged queries, with a hand-checked sample.
- **E4d, our own multitask encoder:** term weights, quality score, 24-byte code and shard id from one model (Phase 4 in [PLAN.md](PLAN.md)). It only goes ahead if E4a–E4c leave a gap that the off-the-shelf models do not close.

## 7. E4b result: encoder throughput (measured 19 Dec 2026)

[python/encoder_bench.py](python/encoder_bench.py) on the laptop's RTX 3050 (4 GB, fp16), [runs/phase4-e4b/rtx3050-laptop.jsonl](runs/phase4-e4b/rtx3050-laptop.jsonl).
- Each page is a masked-LM forward pass with SPLADE max pooling, and its non-zero terms are copied to the CPU.
- Inputs are filled to exactly 128 or 512 tokens. A web page cut at 512 tokens costs the same as any other 512 tokens.

| Encoder | Parameters | Pages/s, 128 tokens | Pages/s, 512 tokens | Terms per page at 512 | Server GPU, 512 tokens (computed) |
|---|---:|---:|---:|---:|---:|
| OpenSearch doc-v2-mini (inference-free, Apache-2.0) | 23M | 915 | 247 | 289 | 1,100–2,150 |
| OpenSearch doc-v3-distill (inference-free, Apache-2.0) | 67M | 512 | 154 | 242 | 680–1,340 |
| SPLADE++ EnsembleDistil (BERT-base) | 110M | 352 | 92 | 235 | 400–800 |

- **Server column:** the cost model's GEX45 has an RTX PRO 4000 Blackwell SFF.
  - By spec sheet it has 4.4x the laptop GPU's FP32 throughput and about 8.7x its FP16 tensor throughput.
  - These numbers are computed from that range, not measured.
- **The cost model's 2,500 pages/s per GPU is not reached at web-page length** by any of the three.
  - The smallest model gives ~1,500 at the midpoint.
  - The cost model now uses 1,500 (range 570–2,200). That is 6 encoder GPUs instead of 4: +$602/month with contingency, base **$20,573**, P(< $30k) 61%.
  - It still passes Phase 4's exit bar of ≥ 1,250 pages/s.
- **Ways to win the rest back, not yet measured:**
  - Encode the first 256 tokens (~2x).
  - FP8 inference on Blackwell (~2x).
  - Distill a smaller encoder (E4d).
  - Skip pages the quality score drops anyway.
- **Which model to pick depends on quality,** and E4a has no encoding for the inference-free models. Next (E4c) encodes MS MARCO with doc-v2-mini on the laptop GPU (~3 hours, streamed into `se index --vectors`) and scores it the same way.

## 8. E4a result: published learned weights in our engine (measured 19 Dec 2026)

[Run 50352252298](https://github.com/NishitVSP/searchEngine/actions/runs/50352252298); [runs/phase4-e4a/summary.md](runs/phase4-e4a/summary.md); dollars from [python/lsr_cost.py](python/lsr_cost.py) in [runs/phase4-e4a/cost.md](runs/phase4-e4a/cost.md).
- The SPLADE++ job hit GitHub's 6-hour limit during its last layout (80% pruning). Its other four layouts are complete.

| Model (MS MARCO passages, 8.8M) | Layout | Dev MRR@10 | DL19 / DL20 nDCG@10 | Bytes/page | Mean latency vs BM25, same machine | $/month at 100B pages |
|---|---|---:|---:|---:|---:|---:|
| BM25 | built | 0.184 | 0.506 / 0.477 | 76 | 1.00x | 20,573 (production layout) |
| uniCOIL, no expansion | built | 0.315 | 0.645 / 0.654 | 107 | 3.53x | 46,269 |
| uniCOIL, no expansion | bisection + 80% pruning | 0.311 | 0.651 / 0.653 | **73** | 2.07x | 31,586 |
| DeepImpact (docT5query expansion) | built | 0.326 | 0.687* / 0.629* | 158 | 3.36x | 44,067 |
| DeepImpact | bisection + 80% pruning | 0.317 | 0.622* / 0.589* | 108 | 1.32x | **25,713** |
| uniCOIL (docT5query expansion) | built | 0.351 | 0.701 / 0.673 | 146 | 4.41x | 55,079 |
| uniCOIL | bisection + 80% pruning | 0.345 | 0.686 / 0.677 | 102 | 4.06x | 51,408 |
| SPLADE++ EnsembleDistil | built | 0.383 | 0.731 / 0.720 | 270 | 78.8x | ~799,000 |
| SPLADE++ | bisection + 95% pruning + 6 bits | 0.382 | 0.729 / 0.714 | 162 | 66.1x | ~672,000 |

\* DL19/DL20 with our own DeepImpact query encoding. It scores dev 0.312 against 0.326 with the published encoding, so these two are about 0.01-0.02 low.

**Findings:**
- **Our engine reproduces the published numbers.**
  - BM25: 0.184 / 0.506 / 0.477 against 0.184 / 0.506 / 0.480.
  - SPLADE++ with our 8-bit impacts: 0.383 / 0.731 / 0.720 against 0.383 / 0.732 / 0.720.
- **Learned weights add a lot of quality:** +0.13 to +0.20 dev MRR@10 and +0.14 to +0.25 nDCG@10.
  - At BM25's own index size (uniCOIL without expansion, pruned to 80%: 73 vs 76 bytes/page), DL19 is +0.145 and DL20 +0.176. That meets Phase 4's quality exit at equal bytes/page.
- **CPU per query is the price.**
  - Every model costs 1.3-4.4x BM25's query time, at equal pruning or more.
  - SPLADE++'s 44-term weighted queries cost ~70-80x. Its "wacky weights" defeat block-max skipping, as the literature warned (B09), and an engine built for it (BMP, B11) would be needed.
- **In dollars at 100B pages:** only DeepImpact pruned to 80% stays under $30k ($25.7k).
  - That figure leaves out docT5query, a T5 model writing ~40 queries per page at indexing, which is far beyond the encoder budget of E4b.
  - uniCOIL without expansion at BM25's size comes to $31.6k, just over.
- **Bisection does not help learned indexes.** It saves 3-9% of bytes but makes queries 4-36% slower. Queries score 7-21% more pages after it, unlike BM25, where it was neutral at this size.
- **So the AI-1 decision rests on E4c:** an inference-free encoder.
  - Its query is one weight per token, as in DeepImpact, so there is no query expansion.
  - Its document side is one encoder pass, with no generation.
  - E4b measured that pass at ~1,500 pages/s per server GPU.

**Against the predictions (section 5):**

| Prediction | Predicted | Measured | Verdict |
|---|---|---|---|
| BM25 in our engine | 0.184 / 0.506 / 0.480, ± 0.005-0.01 | 0.184 / 0.506 / 0.477 | Met |
| SPLADE++ as built | within 0.01 of 0.383 / 0.732 / 0.720 | 0.383 / 0.731 / 0.720 | Met |
| uniCOIL with expansion, dev | 0.34-0.36 | 0.351 | Met |
| uniCOIL without expansion, dev | 0.30-0.35 | 0.315 | Met |
| DeepImpact, dev; our query encoding | 0.31-0.34; within 0.003 | 0.326; 0.312 (−0.014) | Met; missed |
| Postings per page vs BM25 | noexp 1.0-1.6x; uniCOIL, DeepImpact 2-3.5x; SPLADE++ 3.5-7x | 1.50x; 2.21x, 2.37x; 3.96x | Met |
| Bytes per page, same ratios ± 25% | | 1.41x; 1.92x, 2.08x; 3.55x | Met |
| Mean latency vs BM25, as built | noexp 1-3x; DeepImpact 1.5-5x; uniCOIL 2-6x; SPLADE++ 8-50x | 3.53x; 3.36x; 4.41x; 78.8x | Met for 2, missed for 2 (slower) |
| Bisection + 95% + 6 bits vs as built, dev | within 0.01 | −0.008, 0.000, −0.001, −0.001 | Met |
| 80% pruning vs bisection | ≥ 1.5x faster, dev within 0.02 | DeepImpact 2.63x, noexp 1.92x, uniCOIL 1.47x; all within 0.01 | Met for 2 of 3 (SPLADE++ cut off) |
| Best quality at ≤ 3x BM25's latency | no query expansion, not SPLADE++ | DeepImpact and uniCOIL without expansion, pruned | Met |

## 9. E4c result: an inference-free encoder on MS MARCO (measured 19 Dec 2026)

- **Encoding:** OpenSearch doc-v2-mini (23M parameters, Apache-2.0) on the laptop GPU, 838 passages/s end to end, all 8,841,823 passages.
  - Each token's idf is folded into the document weights, so a query is just its distinct tokens.
  - Encoding on free CPU runners was measured too: 13-16 passages/s per runner, too slow for GitHub's 6-hour jobs.
- **Indexing and scoring:** [scripts/lsr.sh](scripts/lsr.sh) on the laptop (bisection in 2M-page chunks), with BM25 timed on the same machine. Results in [runs/phase4-e4c](runs/phase4-e4c).
- No numeric predictions were written for E4c, so these results are exploratory.

| doc-v2-mini (MS MARCO passages) | Dev MRR@10 | DL19 / DL20 nDCG@10 | Postings/page | Bytes/page | Mean latency vs BM25 | $/month at 100B |
|---|---:|---:|---:|---:|---:|---:|
| BM25, built | 0.184 | 0.506 / 0.477 | 30 | 76 | 1.00x | 20,573 (production) |
| As built | 0.340 | 0.692 / 0.669 | 218 | 467 | 5.12x | 73,433 |
| Bisection | 0.340 | 0.692 / 0.669 | 218 | 453 | 4.22x | 71,965 |
| + 95% pruning | 0.339 | 0.695 / 0.671 | 158 | 341 | 3.21x | 56,547 |
| + 95% pruning, 6 bits | 0.335 | 0.690 / 0.671 | 158 | 300 | 3.16x | 51,408 |
| + 80% pruning | 0.334 | 0.686 / 0.664 | 97 | 224 | 2.19x | 41,130 |

**Findings:**
- **The best quality per unit of encoder cost so far.**
  - With no query model and a single 23M-parameter pass per page (the cheapest encoder in E4b), it beats DeepImpact (0.326) and uniCOIL without expansion (0.315), and nearly matches uniCOIL with docT5query (0.351).
  - Over BM25: +0.18 on DL19 and +0.19 on DL20.
- **Its cost is document expansion.** About 218 terms per passage is 7.3x BM25's postings, so the raw index is 6x larger.
- **Pruning costs it almost nothing in quality.**
  - Going from 218 to 97 postings per page (80% of each page's weight) loses 0.006 dev MRR@10, and latency drops from 4.2x to 2.2x BM25.
  - That is still $41k at 100B pages, but the curve has not bent yet.
- **Bisection helps here (−18% latency), unlike in E4a,** where it slowed every model. These long, expanded documents give it much more shared vocabulary to group.

**Next:**
- **E4c-2, a pruning sweep (70%, 60%, 50%, 40% of each page's weight) on this index:** find the cheapest point that keeps ≥ +0.10 nDCG@10 over BM25. That is the decision for AI-1's term weights.
  - It needs about an hour on the laptop: rebuild from the saved encodings, bisect, prune and score.
- If no point fits under $30k at 100B pages with the work budget, term weights stay BM25 in the base case. The learned index would then serve only the head tier (the 5B most-visited pages), priced as a separate line.

## 10. E4c-2 result: how far the inference-free index can be pruned (measured 19 Dec 2026)

- **What was run:** the same doc-v2-mini index, bisected, then pruned to keep 70%, 60%, 50% and 40% of each page's total weight. Each was scored and timed against BM25 on the same laptop.
- **Results:** [runs/phase4-e4c2](runs/phase4-e4c2), dollars in [runs/phase4-e4c2/cost.md](runs/phase4-e4c2/cost.md).

| doc-v2-mini, bisection + pruning to | Postings/page | Bytes/page | Mean latency vs BM25 | Dev MRR@10 | DL19 / DL20 nDCG@10 | $/month at 100B |
|---|---:|---:|---:|---:|---:|---:|
| BM25, built | 30 | 76 | 1.00x | 0.184 | 0.506 / 0.477 | 20,573 (production layout) |
| 80% (E4c) | 97 | 224 | 2.19x | 0.334 | 0.686 / 0.664 | 41,130 |
| 70% | 74 | 176 | 1.87x | 0.329 | 0.685 / 0.652 | 34,523 |
| 60% | 56 | 139 | 1.53x | 0.326 | 0.682 / 0.650 | 29,383 |
| 60%, 6-bit impacts | 56 | 125 | 1.52x | 0.321 | 0.676 / 0.652 | 27,915 |
| 50% | 42 | 108 | 1.22x | 0.316 | 0.666 / 0.653 | 25,713 |
| **40%** | **30** | **82** | **0.93x** | **0.305** | **0.667 / 0.629** | **22,042** |

**Findings:**
- **Learned term weights at BM25's size and speed.**
  - Pruned to 40%, the index has BM25's postings per page (30), 8% more bytes and 7% less query time.
  - It still scores +0.12 dev MRR@10, +0.16 DL19 and +0.15 DL20 nDCG@10 over BM25.
  - Phase 4's quality exit asks for a win at equal bytes per page. This meets it, and at equal CPU too.
- **Quality falls slowly while cost falls fast.** From 80% to 40%, postings drop 3.2x and latency 2.4x, while DL19 loses 0.02.
  - Expansion terms carry little weight each, so pruning removes them first.
- **Adopted for the cost model:** term weights from doc-v2-mini pruned to 40%.
  - That is 1.17x the bytes and 1.04x the time of BM25's production layout, as two multipliers on the measured web inputs.
  - Base **$22,042/month** (BM25 alone: $20,573).
- **The probability drops below one half.**
  - The multipliers' ranges (bytes 1.0-1.6, time 0.9-1.5) run from falling back to BM25 up to costlier web pages.
  - P(< $30k) is now **46%**, median $30.6k (BM25 alone: 61%).
  - The base case is under $30k, but the uncertainty is wide. Its largest sources are time per page on real servers and the learned index's ratios on web pages.
- **Not yet shown on web pages.** MS MARCO passages are short. Web pages are cut at 512 tokens for the encoder, while BM25 reads all of a page. E4d (FineWeb pages, LLM-judged queries) has to show the ratios and the quality gain carry over.

## 11. E4d: the same learned weights on real web pages (predictions fixed 19 Dec 2026, before the run)

E4c-2 was measured on MS MARCO passages, which are short. Web pages are long. The encoder reads only a page's first 512 tokens, while BM25 reads all of it. [scripts/e4d.sh](scripts/e4d.sh) runs on the laptop overnight:
- **A. MS MARCO documents:** 3.2M web pages, with real queries and human judgments.
  - TREC DL 2019/2020 document tasks (43 and 45 queries, deep judgments) and MS MARCO document dev (5,193 queries).
  - BM25 over the whole page (title + body, URL), against doc-v2-mini over the first 512 tokens of title + body.
  - Both in their production layout: bisection, with BM25 pruned to 95% and the learned index to 40%, 50% and 60%. Both are timed on the same machine.
- **B. FineWeb:** the first 500K pages of sample-100BT file 0, the same two indexes, size and latency only. These are the cost model's own pages.
- **Why not LLM-written queries:** an LLM writing a query from a page copies its words, which favours BM25, and a small free LLM is a weak judge. Real queries with human judgments exist for MS MARCO documents, so they come first.

| Prediction | Value |
|---|---|
| BM25 in our engine, as built | DL19 0.525 ± 0.005, DL20 0.533 ± 0.005, dev MRR@100 0.249 ± 0.003 (E1's base, same fields) |
| BM25 production layout vs as built | each within 0.01 |
| Learned, pruned to 40%: DL19 doc nDCG@10 | 0.52-0.64 |
| Learned, pruned to 40%: DL20 doc nDCG@10 | 0.50-0.62 |
| Learned, pruned to 40%: dev MRR@100 | 0.26-0.34 |
| Learned 40% vs BM25 production, bytes/page (A and B) | 0.15-0.45x |
| Learned 40% vs BM25 production, mean dev latency (A and B) | 0.2-0.8x |
| Encoding, 512-token documents on the laptop GPU | 200-280 pages/s |

**Decision rule, fixed now:**
- **If** the learned index pruned to 40% scores within 0.01 of BM25 or better on both DL19 and DL20 nDCG@10, and at least as well on dev MRR@100, the cost model's two multipliers take the FineWeb (B) ratios.
- **Otherwise** the base case goes back to BM25 (multipliers 1.0), and learned weights are priced only as a head-tier option.


## 12. E4d result: learned weights on real web pages (measured 19-20 Dec 2026)

- **What was run:** [scripts/e4d.sh](scripts/e4d.sh) on the laptop, as fixed in section 11, plus one stage added after the run (the URL field alone, below).
- **Results:** [runs/phase4-e4d/summary.md](runs/phase4-e4d/summary.md), dollars in [runs/phase4-e4d/cost.md](runs/phase4-e4d/cost.md).

**A. MS MARCO documents** (3.2M web pages; TREC DL 2019/2020 document judgments, MS MARCO document dev)

| Index | Postings/page | Bytes/page | Dev latency vs BM25 | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@100 | DL19 R@1000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25, whole page, as built | 335 | 733 | 0.99x | 0.525 | 0.533 | 0.249 | 0.70 |
| BM25, production (bisection + 95%) | 285 | 665 | 1.00x | 0.505 | 0.530 | 0.247 | 0.71 |
| doc-v2-mini, first 512 tokens, as built | 278 | 578 | 4.55x | 0.628 | 0.613 | 0.363 | 0.54 |
| doc-v2-mini, bisection + 60% | 76 | 182 | 1.17x | 0.618 | 0.606 | 0.350 | 0.52 |
| doc-v2-mini, bisection + 50% | 57 | 143 | 0.92x | 0.615 | 0.592 | 0.343 | 0.51 |
| **doc-v2-mini, bisection + 40%** | **42** | **108** | **0.66x** | **0.610** | **0.564** | **0.335** | **0.49** |

**B. FineWeb** (first 500K pages of sample-100BT file 0, the cost model's own pages; MS MARCO dev questions for timing)

| Index | Postings/page | Bytes/page | Mean latency |
|---|---:|---:|---:|
| BM25 text + URL, production (two runs) | 170 | 389 | 0.318 / 0.342 ms |
| doc-v2-mini, bisection + 40% | 50 | 127 | 0.147 ms (0.45x) |
| URL field alone, production (added after the run) | 8 | 47 | 0.045 ms |
| **doc-v2-mini 40% + URL field** (one shared doc table) | | **165 (0.43x)** | **≤ 0.193 ms (0.58x)** |

| Prediction (section 11) | Predicted | Measured | Verdict |
|---|---|---|---|
| BM25 as built | DL19 0.525 ± 0.005, DL20 0.533 ± 0.005, dev 0.249 ± 0.003 | 0.525, 0.533, 0.249 | Met |
| BM25 production vs as built | each within 0.01 | DL19 -0.020, DL20 -0.003, dev -0.003 | Missed |
| Learned 40%, DL19 nDCG@10 | 0.52-0.64 | 0.610 | Met |
| Learned 40%, DL20 nDCG@10 | 0.50-0.62 | 0.564 | Met |
| Learned 40%, dev MRR@100 | 0.26-0.34 | 0.335 | Met |
| Learned 40% vs BM25 bytes/page, A and B | 0.15-0.45x | 0.16x, 0.33x | Met |
| Learned 40% vs BM25 latency, A and B | 0.2-0.8x | 0.66x, 0.45x | Met |
| Encoding, 512-token documents, laptop GPU | 200-280 pages/s | 109 as first run; 271-277 after two output-identical fixes | Missed as built |

**Findings:**
- **On real queries with deep human judgments, the learned index beats BM25, though it reads only a page's first 512 tokens.**
  - Pruned to 40%, against BM25's production layout: +0.105 DL19 and +0.034 DL20 nDCG@10, +0.088 dev MRR@100.
  - The gain is smaller than on passages (+0.16 / +0.15 in E4c-2). Documents run past 512 tokens, and BM25 sees all of them.
  - Pruning costs more on documents. From as built to 40%, DL20 falls 0.05; 60% keeps 0.606 for 1.7x the bytes of 40%.
- **Recall at depth falls: DL19 R@1000 0.49 against BM25's 0.71.**
  - The tail past 512 tokens is not indexed, and pruning drops weak terms.
  - This does not change the top 10 measured here. A reranker that reads deep candidates would see fewer relevant pages, so Phase 8 has to measure recall, and possibly add a small BM25 pass at extra cost.
- **On FineWeb pages the learned index is smaller and faster than on passages: 0.33x BM25's bytes and 0.45x its time.**
  - BM25's postings grow with page length. The encoder stops at 512 tokens, and pruning keeps about 50 terms a page.
  - On MS MARCO passages, which are short, the same pruning was 1.08x BM25's bytes.
- **The decision rule passes.** The learned index scores better than BM25 on DL19, DL20 and dev, so the cost model takes B's ratios.
- **One correction to B's ratios: the URL field.**
  - B's BM25 index holds text and URL, while the learned index holds text only. The URL field still has to be indexed for navigation.
  - Measured alone on the same pages, it is 8 postings and 47 bytes a page, 0.045 ms a query.
  - Added back with one shared doc table, the learned index is 0.43x BM25's bytes and at most 0.58x its time (the two lists read one after the other).
  - The cost model takes these rather than the rule's 0.33x and 0.45x, which would give $14,700. That is the more expensive reading.
- **Cost model:** the navigation fields (site and homepage +9, link text +13 bytes a page) now sit outside the multiplier, as BM25 fields.
  - Base **$16,169/month** (was $22,042; BM25 alone $20,573).
  - The index is 36 TB on 16 AX102s, now bound by CPU rather than disk.
  - P(< $30k) **89%**, median $22.6k (was 46% and $30.6k).
- **The ranges assume half the web may not be English: bytes 0.38-0.75x, time 0.45-0.85x.**
  - The encoder's vocabulary is English, so non-English pages would stay on BM25 (factor 1.0). The high ends price half the pages that way.
  - The model's other inputs are FineWeb (English) measurements too; a multilingual check is still open.
  - The learned index's shard-size law is not yet measured (only 500K pages here).
- **Encoder throughput.** The first run measured 109 documents/s, below the prediction. Three changes, all with identical output, brought it to 271-277:
  - The text is cut to 12,000 characters before tokenizing. The tokenizer read whole pages only to keep 512 tokens. On 36,384 test documents the tokens were unchanged.
  - Tokenizing runs in a background thread ahead of the GPU.
  - The encoder runs without `MALLOC_ARENA_MAX=2`, which slowed its tokenizer threads 1.7x.
  - FineWeb pages, which are shorter, encode at 359/s. E4b's 247/s, the basis of the cost model's 1,500 per server GPU, stays as the conservative figure.

## 13. E4e: how the learned index scales with shard size (predictions fixed 20 Dec 2026, before the run)

E4d measured the learned index against BM25 at one size, 500K FineWeb pages. The cost model applies that ratio to BM25's time per page measured at 14M pages, where its latency has grown as n^0.69 (law S3). If the learned index grows faster or slower, the ratio at 14M differs from the ratio at 500K.
- **Run:** [scripts/e4e.sh](scripts/e4e.sh), laptop, overnight. The first 4M pages of FineWeb sample-100BT (files 0-3) are encoded once with doc-v2-mini (first 512 tokens).
- **Each size (0.5M, 1M, 2M, 4M pages) gets three indexes, all in the production layout (bisection in 1M-page chunks):**
  - BM25 text + URL, pruned to 95%;
  - the learned index, pruned to 40%;
  - the URL field alone, pruned to 95%.
- **Timing:** each index is timed with the 6,980 MS MARCO dev questions, and BM25 again after the other two.
- **Fit:** bytes per page and mean latency, each as a·n^b per index; ratios with the URL field added back as in section 12.

| Prediction | Value |
|---|---|
| BM25 latency exponent over 0.5M-4M | 0.60-0.80 (law S3: 0.69) |
| Learned 40% latency exponent | 0.55-0.90 |
| Time ratio, learned + URL vs BM25, at 4M | 0.45-0.80 |
| Time ratio extrapolated to 14M | 0.45-0.95 |
| Bytes ratio, learned + URL vs BM25, at 4M | 0.38-0.50 |
| The 500K point vs E4d (bytes and time ratios) | within 10% |
| Encoding, FineWeb pages on the laptop GPU | 300-400 pages/s |

A 20K/40K-page smoke test of the script ran after this table was written and before it was committed; the table was not changed.

**Decision rule:** `lsr_bytes_mult` and `lsr_ns_mult` take the ratios extrapolated to 14M pages from the fits. If the extrapolated time ratio exceeds 1.0, the base case goes back to BM25.

## 14. E4e result: the learned index slows down faster as shards grow (measured 21 Dec 2026)

- **What was run:** [scripts/e4e.sh](scripts/e4e.sh) on the laptop, 20 Dec 23:42 to 21 Dec 05:05 IST.
  - The laptop slept through the planned 23:00 start, so it began late.
  - A dropped connection stopped the 4M step; it was resumed.
- **Results:** [runs/phase4-e4e/summary.md](runs/phase4-e4e/summary.md), dollars in [runs/phase4-e4e/cost.md](runs/phase4-e4e/cost.md).
- **Deviation:** past the first 1.06M pages, the encoder read FineWeb files 001-003_00000 while the BM25 and URL streamer read 000_00001-3. Both are random sample-100BT pages.
  - The 0.5M and 1M points use the same pages.
  - The 2M and 4M points compare equal-sized samples of the same pages' distribution.

| Pages | BM25 ms | Learned 40% ms | URL ms | Learned + URL vs BM25, time | Pages scored per query, BM25 / learned | Learned + URL vs BM25, bytes |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5M | 0.355 | 0.158 | 0.047 | 0.58x | 15.6K / 8.9K | 0.425x |
| 1M | 0.559 | 0.286 | 0.076 | 0.65x | 26.5K / 17.7K | 0.425x |
| 2M | 0.789 | 0.542 | 0.126 | 0.85x | 41.6K / 34.4K | 0.427x |
| 4M | 1.285 | 0.996 | 0.202 | 0.93x | 68.0K / 66.6K | 0.430x |

Fits: mean latency grows as n^0.61 for BM25, n^0.89 for the learned index, n^0.71 for the URL field and n^0.85 for learned + URL. Extrapolated to 14M pages: **1.30x BM25's time** at 0.43x its bytes.

| Prediction (section 13) | Predicted | Measured | Verdict |
|---|---|---|---|
| BM25 latency exponent | 0.60-0.80 | 0.61 | Met |
| Learned 40% latency exponent | 0.55-0.90 | 0.89 | Met |
| Time ratio at 4M | 0.45-0.80 | 0.93 | Missed |
| Time ratio extrapolated to 14M | 0.45-0.95 | 1.30 | Missed |
| Bytes ratio at 4M | 0.38-0.50 | 0.43 | Met |
| The 500K point vs E4d | within 10% | bytes 0.425 vs 0.425, time 0.58 vs 0.58 | Met |
| Encoding, FineWeb pages | 300-400 pages/s | 353 | Met |

**Findings:**
- **The bytes ratio holds at every size: 0.43x.**
- **The time ratio does not.** BM25's block-max skipping gets better as shards grow, and the learned index's does not.
  - At 4M pages, BM25 reads 1.0M postings per query but scores only 68K pages (7%).
  - The learned index reads 85K postings and scores 67K pages (78%).
  - Its pruned lists are short and their weights similar, so the upper bounds rarely let it skip. Its work grows almost in proportion to the shard.
- **The rule fixed before the run applies: the base case goes back to BM25.**
  - Base **$20,744/month**, P(< $30k) **58%**, median $28.7k (E6b with learned weights: $16,339, 87%).
  - Learned weights priced at the 14M ratios: $22,212 (40%). At 4M-page shards: $19,275.
- **The quality gain (+0.10 nDCG@10 on TREC DL19 documents) is real, but it is not free at scale.** Ways to get it back, not priced:
  - query processing built for learned sparse indexes, such as block-max pruning (BMP, Mallia et al., SIGIR 2024) and Seismic (Bruch et al., SIGIR 2024), which report large speedups on these indexes;
  - learned weights for the 5B-page head tier only;
  - smaller shards for the learned index, at the cost of more fan-out.
- **Lesson for the cost claim:** E4d's ratio came from one shard size. A per-page ratio is only usable once its scaling law is measured, and every factor in the model now gets the same check.
