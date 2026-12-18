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

