# E10 addendum

## 1. One-page summary

**Test the exchange before building the index.** W takes BM25's best 160 pages and lets MiniLM read the first 96 tokens of each. E10 protects the first 120. A differently worded page can replace a weaker one only by beating it while matching exactly the same other query words. The proposed novelty is this one-for-one competition plus a way to skip blocks using the identity of the winning page and the score left after excluding it. Priority remains uncertain.

**Most of the predicted gain comes from MiniLM.** On full dev my point bets are .306 FINAL → .358 W → .360 E10. That assigns +.052 to changing judge and depth together and +.002 to the exchange. Isolate the judge by also scoring the same 160 literal pages with FINAL's fusion. Measure routing separately.

**Abandon E10 if full dev recall@160 improves by less than .003 over L.** This is an early stop even if the final ranking improves. Finish W against FINAL and spend no more on E10 infrastructure. At 4,000 pairs/s W and E10 both project to $29,657/month routed, just $1,835 below the revised FINAL. Neither has demonstrated the strict routing target.

## 2. Stages and stopping rules

These gates allocate effort. [E10](E10.md) stays frozen. Commit scripts before running. Dev is a one-shot decision set, never a tuning set. Report every stop, miss and unrun test. Costs below are incremental engineering and GPU hours, with peak new disk in decimal GB. Use E10's memory limits and ≤10 GB live on the laptop.

| Stage, in order | Advance only if all conditions hold | Engineer h | GPU h | GB |
|---|---|---:|---:|---:|
| 0a · Frozen B2 proposer on dev | ≥1,396/6,980 eligible and ≥60/100 substitutes preserve intent. Predict 20–70% coverage and 60–85% precision. | 2–3 | 0 | .5 |
| 0b · Full v1, all 7,077 queries | L=W exactly. E10−L dev R@160 ≥.003, Δdev MRR ≥0 and neither DL set loses >.005 R@160. | 4–6 | .2–1 | 3 |
| 1 · Rust exchange, no bounds | Zero discrepancies in both heaps, swaps and slots versus [oracle](python/e10_oracle.py) on 1,000 fixtures and train2k at both depths. | 5–8 | 0 | 3 |
| 2 · Cells and exclusion bounds | Same IDs and scores as unbounded. Ratio of medians over five interleaved train2k trials gives paired/sum-bound time ≤1.00 and fewer decoded postings. | 6–10 | 0 | 4 |
| 3 · Learned regions and v1 ladder | Train2k only. Pass D3.1–3 and D3.5's v1 slopes using provisional prices and stronger-ranker parity. | 8–14 | 4–18 | 9 |
| 4 · v2 ladder | Pass D3.4–5 on fixed 14-shard ladders, including mean DL21/22 full R@160 gain ≥.003. | 8–14 | 0 | ≤14/runner |
| 5 · Web transfer | Pass D3.6, section 5 below and final price/quality rule. Missing evidence leaves a projection. | 10–18 | ≤1 | ≤70/runner |

**Stage 0 fits one laptop day.** Blind-review 100 accepted dev proposals sampled without replacement from byte-sorted qids (NumPy seed 10101). Show query and replacement only. Count ambiguous or changed entities as wrong. Save labels. If 0a fails, run W alone. Otherwise use `se search` for exact BM25 P over 8,841,823 passages. One optional `se impact-dump` exposes analyzer spans, dfs, IDs and impacts at P and **every** x posting. Stream one query at a time. Every eligible challenger contains x, so Python can reconstruct exact A without truncating the x list. Use [the exchange rule](python/e10_oracle.py). Require exactly 7,077 result lists per arm. Score unique query/page pairs once with B4 from a single corpus scan. At most 7,077 × 200 / 700 ≈ 0.56 GPU-hours for full pools. No cells, new router or workflow before passing. On any E10 stop skip its remaining builds. For W skip stages 1–2, use existing routes and apply stages 3–5 without exchange tests.

## 3. W as a candidate

BM25 full or existing 4/64, k=160, B4 MiniLM-L6-v2. No exchange, cells or new router. `2+2×96=194` extra bytes, 561 index, 593 including navigation and head. Forecasts use E10 full intervals shifted down ~.002 and [E7b](runs/phase7-e7b/summary.md) routing losses with wider v2 uncertainty.

| Quality | DL19 | DL20 | dev | DL21 | DL22 |
|---|---|---|---|---|---|
| Full | .696–.745 | .652–.719 | .335–.381 | .603–.675 | .447–.527 |
| Routed | .557–.632 | .510–.606 | .242–.297 | .455–.580 | .307–.442 |

[Calculator](python/e10_cost.py) `--extra 194 --ratio .95` routed, `--extra 194 --ratio 3.8` full, other defaults. At 50/100 average q/s respectively **$29,657/$47,144 routed**, **$80,314/$148,459 full**. Ratios approximate .47/.49 and 1.86/.49 from E7b–E9a depth timings. Replace with same-session medians including actual prefix reads and charge live routing per G. At 3,000 pairs/s routed becomes $29,958/$47,747.

Owner's new 317 pages/s at 512 gives `ceil(8359×(1/1500+1/(317×6)))=10` page GPUs. FINAL now **$31,492/$50,580** at r=1.08. Use the cheaper of these and contemporaneous reruns. Apply D3 validity, six quality/price comparisons, stronger-ranker parity, quality slopes and economics to both candidates. W has no exchange gates. E10 also needs all its mechanism gates. Pick the cheapest qualifying routed design at 50, preferring W on ties. Otherwise retain FINAL. Report <$30k and literal parity separately.

## 4. Judge throughput and p99

I found no verifiable fixed-128, batch 32–160 GPU rate for this checkpoint. [RTX 3090 measurements](https://huggingface.co/blog/ettin-reranker) give 4,234 pairs/s on variable-length Natural Questions, cap 512, best batch. [GB10 measurements](https://github.com/lablup/mlxcel/blob/main/docs/benchmark_results/embeddings-rerank-gb10-2026-11-04.md) give 4,343/s at batch 32 with 18-token documents. [Sentence Transformers](https://www.sbert.net/docs/cross_encoder/usage/efficiency.html#benchmarks) tested 32/64/128 but reports aggregate speedups.

Plan **2,000–4,000 pairs/s** on [GEX45](https://www.hetzner.com/dedicated-rootserver/gex45/). Rough anchors are 4,234 × [432](https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4000-sff/)/[936](https://www.nvidia.com/content/PDF/nvidia-ampere-ga-102-gpu-architecture-whitepaper-v2.pdf) ≈1,954 by bandwidth and near 3090 parity optimistically. In 0b measure padded 128, fp16, five batches of 32 per request, transfers included, 20 warmups then five trials of 100 requests, synchronize CUDA. For laptop median T use `min(4000,4.4T)` per G and stress `min(4000,2T)`. Neither multiplier is validated.

**Simulated judge-only p99** at 50/100 q/s is 69/61 ms at 4,000 and 121/91 ms at 2,000. One FIFO, Poisson misses .6q, earliest free GPU, constant 160/(server pairs/s) seconds, respectively 3/5 or 5/10 active GPUs plus idle spare. Python `rng=random.Random(10101)` once per scenario, `rng.expovariate(.6*q)` per arrival, discard 10K then nearest-rank p99 over 200K. The 50 fleet at 100 peak gives 171 ms at 4,000 and 1,126 ms at 2,000. Bursts, search and network can raise tails.

## 5. Web prefixes

**96 is a cost hypothesis.** Across 20K FineWeb pages mean length was 666 BGE tokens and 88/63/37% exceeded 128/256/512. Retokenize with MiniLM. Use E10's existing 100K-page sample and 256 train queries, freeze BM25's 160 hits, score all three lengths on those same pages. Stream once, retaining at most 40,960 × 962 B ≈40 MB plus the sample index. Allow 2 GB and ≤1 GPU-hour. Predict 60–95% top-10 overlap with 480. Report anchor omissions and overlap by length. FineWeb has no judgments. Confirm on one CPU runner with [MS MARCO documents](https://microsoft.github.io/msmarco/Datasets), [existing loader](python/msmarco_doc.py), DL19/20 document qrels and fixed BM25 top 160. Predict 0–.04 loss versus 480. Accept 96 only if paired nDCG@10 loss versus each longer prefix is ≤.010 on each set. Otherwise reject 96 and price the shortest passing length separately.

| Prefix | Extra B/page | Pairs/s estimate | Judge GPUs 50/100 incl. spare | W monthly 50/100 |
|---:|---:|---:|---:|---:|
| 96 | 194 | 4,000 | 4/6 | $29,657/$47,144 |
| 192 | 386 | 2,200 | 6/10 | $33,195/$48,349 |
| 480 | 962 | 850 | 13/24 | $49,986/$53,298 |

Hold r=.95. Scale inverse transformer work `1/[L(2304+L)]` for L=prefix+32 and width 384, rounded. Judge cost is $301.08/GPU including contingency. Remeasure packing, reads and throughput before adoption.
