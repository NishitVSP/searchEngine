# Overnight report, 22 December 2026 (the directive's section 24)

The evidence behind every line is linked. "Measured" means run here and committed; "projected" means a model input not yet measured on production hardware.

## A. Overnight summary

**Completed tonight, in order:**
1. **V7, fresh-query timing** of the base, W and FINAL under production RAM: 5 of 6 predictions held.
2. **View-B pricing** from V7, with disk bandwidth as a new constraint. One double count was found and corrected.
3. **Rust E13g:**
   - the 255-context store as format version 2, exact on 100,000 pages, 257.94 B/page;
   - query-time lead + evidence selection, identical to Python on 14,080 / 14,080 pairs, 2.4-2.9 ms per query.
4. **E13g robustness**, rule fixed beforehand: **nominal, not robust**. 6 of 7 predictions held.
5. **Cost reconciliation** of every design in both views ([COSTS.md](COSTS.md)).
6. **Ledger** brought to 115 predictions, and two tally errors found and corrected. REPORT.md and README.md rewritten as measured / projected / unresolved.

**Earlier in the same directive:** E13 (a-c), E13f, E13g, E14, E14b, the judge-speed reconciliation, the corrected error decomposition and the passage check of E13g ([E13-RESULTS.md](E13-RESULTS.md), [E14.md](E14.md), [E10-RESULTS.md](E10-RESULTS.md)).

**Still running:** nothing. No GitHub run or local job is active.

**Passed:**
- E13b's query-time evidence (both variants pass the diagnostic rule).
- E13f and E13g quality gates (point estimates).
- E14 and E14b exactness and size: E14b ≤ 263.200 B/page on a third sample.
- Rust parity with Python.
- V7's caps (0 OOM kills).
- Disk bandwidth for W at peak.

**Failed:**
- All plain prefixes of 208-256 tokens on DL20 documents.
- E13c's stored query-independent span.
- E13g's size rule on its first independent sample (263.73 B/page; rescued by E14b on a third sample).
- E14's 256-token kill gate.
- E13g robustness checks 2 and 3.

**Preferred architecture:** E13g (section B).

**$30,000 nominally achieved?** Yes, as a model projection: $29,525 at 50 q/s in both cost views.

**Robustly achieved?** No.
- A 30% cache or an SMT gain of 1.15 breaks the frozen view ($31.7-32.0k).
- The bursty 2× peak with one judge GPU down needs 9 GPUs ($30,428).

**Owner's strict quality target** (routed within 0.01 nDCG@10 of exhaustive on DL19/DL20/dev):
- **Against exhaustive BM25:** achieved by a wide margin. Routed E13g/W192 is +0.091 / +0.104 / +0.080 nDCG@10.
- **Against the same ranker run exhaustively:** not achieved. The own-ranker gap is −0.145 / −0.115 on DL19 / DL20 and −0.097 MRR@10 on dev at 8.8M, and −0.063 / −0.065 at 138M.
- Which reading applies is the owner's decision; it is still open.
- **On documents** E13g passes its gate against W480 only as a point estimate: DL20 −0.0081, paired 95% CI −0.027 to +0.009.

## B. Best current architecture: E13g

| Item | Specification |
|---|---|
| Page representation | BM25F index (text + URL, quantized 8-bit impacts) + the page's first 240 MiniLM WordPieces of body text, stored losslessly |
| Index format | Rust `se` segments: graph-bisected doc ids, per-block hybrid SIMD-BP128 / Elias-Fano postings, 64 topical ranges per shard, range-stats table, kth-impact tables; 105M pages per shard, 953 shards, 2 copies |
| Evidence format | Judge input = first 64 tokens + "." + the best 127-token span of the stored 240 (stride 32, word-snapped). Used only when its match score beats W192's view by ≥ 0.05; otherwise the first 192 tokens |
| Compression | Order-1 context Huffman: 255 most frequent preceding tokens + OTHER + page start = 257 canonical codes (7.84 MB per store), 12-bit table decoder, 128-page groups with u16 offsets ([crates/se/src/prefix.rs](crates/se/src/prefix.rs), format v2) |
| Candidate generation | BM25 top 160, block-max MaxScore with a safe threshold (`--floor`) |
| Routing | 4 of 64 ranges per shard (1/16 of the index), LightGBM lambdarank router (train2k, sha256 62df5be5…) on range-stats features |
| Judge model | cross-encoder/ms-marco-MiniLM-L6-v2 @ fbf9045, fp16; query ≤ 29 tokens, document ≤ 192 |
| Candidate depth | 160 per uncached query |
| Query-time algorithm | Route → per-shard BM25 top-k → global top 160 → gather 160 stored records → decode → lead/evidence selection (`se e13-select`, [crates/se/src/evidence.rs](crates/se/src/evidence.rs)) → judge → top 10 |
| Bytes per page (disk) | 367.2 index + 257.94 stored tokens = **625.1 B**, × 2 copies |
| Production RAM | 46 × 128 GB over 200B page-copies = **29.44 B/page**, about 8% of the index bytes; measured to be enough (V5-V7) |
| Index servers | **46 AX102**, storage-bound |
| GPUs | **6 GEX45** judges (5 + 1 spare) |
| Monthly cost at 50 q/s | **$29,525** (views A and B), list prices + 20% contingency |

## C. Quality comparison

### Passages, MS MARCO v1 (8.8M), nDCG@10 (dev: MRR@10 unless marked)

| Ranker | DL19 | DL20 | dev | R@160 before the judge (DL19/DL20/dev) |
|---|---:|---:|---:|---|
| BM25, exhaustive | 0.506 | 0.477 | 0.184 (nDCG 0.230) | |
| BM25, routed base (top 10, 20/64) | 0.509 | 0.476 | nDCG 0.220 | |
| FINAL, whole index | 0.704 | 0.635 | 0.306 | |
| FINAL, routed 1/16 | 0.574 | 0.516 | 0.234 | |
| W96, whole index / routed | 0.742 / 0.597 | 0.691 / 0.581 | 0.372 / 0.275 | 0.580/0.607/0.708 ; 0.410/0.453/0.494 |
| W192, whole index / routed | 0.7418 / 0.5970 | 0.6963 / 0.5810 | 0.3737 / 0.2765 | same pools as W96 |
| **E13g, whole index / routed** | 0.7418 / 0.5970 | 0.6963 / 0.5810 | 0.3737 / 0.27649 | identical to W192 except 706 changed dev pairs |

Routed base against exhaustive BM25, with paired bootstrap 95% CIs (10,000 resamples):
- DL19: +0.0031 (−0.0030, +0.0093).
- DL20: −0.0015 (−0.0094, +0.0057).
- dev: −0.0100 (−0.0127, −0.0074), a point-estimate pass by 7 × 10⁻⁷ with 49% of resamples below −0.010.

### Passages, MS MARCO v2 (138M), nDCG@10

| Ranker | DL21 | DL22 |
|---|---:|---:|
| BM25, exhaustive | 0.430 | 0.259 |
| FINAL, whole / routed | 0.605 / 0.553 | 0.440 / 0.362 |
| W96, whole / routed | 0.659 / 0.599 | 0.502 / 0.439 |
| W192 = E13g, whole / routed | 0.6616 / 0.5988 | 0.5025 / 0.4371 |

Test 2's bootstrap lower bound of W − FINAL, routed, was +0.019 / +0.052.

### Documents, TREC DL19/DL20 (3.2M MS MARCO documents, body-only judge input, same BM25 top 160)

All rows below are from one GPU session, except BM25 and W96, which come from the body-only replay. "Δ vs W480" is the paired bootstrap mean with its 95% CI.

| Ranker | DL19 | DL20 | Δ vs W480, DL19 | Δ vs W480, DL20 | Gate (≥ W480 − 0.010 on both) |
|---|---:|---:|---|---|---|
| BM25 | 0.525 | 0.533 | | | |
| W96 | 0.6038 | 0.5539 | | | fail |
| W192 | 0.6184 | 0.5831 | +0.002 (−0.021, +0.025) | −0.017 (−0.033, −0.001) | fail |
| W208 | 0.6219 | 0.5846 | +0.006 (−0.016, +0.028) | −0.015 (−0.034, +0.002) | fail |
| W216 | 0.6244 | 0.5847 | +0.008 (−0.014, +0.031) | −0.015 (−0.034, +0.002) | fail |
| W224 | 0.6254 | 0.5863 | +0.009 (−0.013, +0.032) | −0.013 (−0.032, +0.003) | fail |
| W240 | 0.6283 | 0.5870 | +0.012 (−0.010, +0.034) | −0.013 (−0.032, +0.006) | fail |
| W256 | 0.6245 | 0.5871 | +0.008 (−0.014, +0.030) | −0.013 (−0.031, +0.005) | fail |
| W480 (reference) | 0.6163 | 0.5996 | | | |
| E13b matched window (480 seen) | 0.6477 | 0.5972 | +0.031 (+0.010, +0.052) | −0.002 (−0.024, +0.018) | pass |
| E13b lead + evidence (480 stored) | 0.6356 | 0.6167 | +0.019 (−0.001, +0.040) | +0.017 (−0.002, +0.037) | pass |
| E13c stored 16-token span | 0.6171 | 0.5848 | +0.001 (−0.021, +0.023) | −0.015 (−0.034, +0.003) | fail |
| E13c continuation ablation | 0.6219 | 0.5859 | +0.006 (−0.016, +0.028) | −0.014 (−0.030, +0.001) | fail |
| E13f lead + evidence (256 stored) | 0.6215 | 0.5945 | +0.005 (−0.013, +0.024) | −0.005 (−0.025, +0.013) | pass |
| **E13g lead + evidence (240 stored)** | **0.6265** | **0.5915** | +0.010 (−0.011, +0.032) | −0.008 (−0.027, +0.009) | **pass (point estimate)** |

**Other variants:**
- E14 and E14b are lossless codings of the same tokens, so their quality equals E13g's.
- E15 (adaptive routing) was not run.
- FINAL was not run on documents.

**Oracle nDCG@10 of the candidate pools** (W192, from the telescoping decomposition):

| Pool | DL19 | DL20 | dev | DL21 | DL22 |
|---|---:|---:|---:|---:|---:|
| Exhaustive top 160 | 0.931 | 0.901 | 0.710 | 0.860 | 0.713 |
| Routed top 160 | 0.731 | 0.738 | 0.496 | 0.774 | 0.611 |
| W192 routed | 0.597 | 0.581 | 0.310 | 0.599 | 0.437 |

**Own-ranker gaps** (routed − whole index, W192):
- 8.8M: −0.145 / −0.115 / −0.097 (dev MRR@10).
- 138M: −0.063 / −0.065.

## D. Economic comparison (100B pages; full table in [COSTS.md](COSTS.md))

| Design | Historical | Corrected / frozen (A), 50 / 100 q/s | Nominal current (B), 50 / 100 q/s | Conservative | Max q/s < $30k (A / B) | Margin at 50 q/s (B) | Limiting resource (B) |
|---|---:|---|---|---:|---|---:|---|
| BM25 base | $28,819 (ns 0.322) | $37,629 / $64,793 | $34,693 / $56,717 | $37,629 | 35.3 / 32.5 | −$4,693 | disk bandwidth + compute |
| FINAL | $31,492 (E7, pre-Stage 5) | $32,226 / $41,036 | $32,960 / $45,441 | $32,960 | — / 35.8 | −$2,960 | disk bandwidth |
| W96 (rejected) | $28,922 | $28,922 / $45,676 | $27,454 / $33,195 | | 54.3 / 83.3 | | RAM floor + storage |
| W192 fixed (rejected) | | $33,195 / $46,880 | $33,195 / $34,400 | | none | | storage |
| W192 Huffman (rejected) | | $29,525 / $46,880 | $29,525 / $34,400 | | 52.1 / 67.0 | | storage |
| W480 Huffman (reference) | | $36,470 / $50,493 | $36,470 / $39,481 | | none | | storage |
| E13b, 480 stored | | $34,664 / $46,880 | $34,664 / $35,868 | | none | | storage |
| **E13g** | | **$29,525** / $46,880 | **$29,525** / $34,400 | **$30,428** (B, robust queue) to ~$32,630 (A, + cache/SMT) | **52.1 / 67.0** | **+$475 (1.6%)** | storage |

**Units:**
- "Conservative" for E13g is the cheapest robust configuration (section E).
- One server pair is $734 a month; one judge GPU is $301.

## E. Systems validation

**V7** (EPYC 9V45 runner; fresh warm-up queries; one memory group per setting; 0 OOM kills in 45 passes). Model ms per 105M-page shard = uncapped time + extra disk reads × 0.272 ms + routing 0.126 ms.

| Design | No cap | 29.44 B/page | 43.52 B/page | Disk reads / read bytes at 29.44 | CPU per query at 29.44 |
|---|---:|---:|---:|---|---:|
| Base | 16.44 | 25.98 | 23.04 | 54.0 / 9.19 MB | 17.8 ms |
| W (= E13g's first stage) | 9.35 | **10.47** | 9.71 | 12.1 / 2.17 MB | 8.8 ms |
| FINAL | 11.32 | 21.44 | 16.68 | 50.8 / 7.33 MB | 12.7 ms |

**RAM accounting:**
- 46 × 128 GB = 5.89 TB for 2 × 100B page-copies, or 29.44 B/page.
- V5 checked the caps byte-exact. V6 shows W holds down to 26.50 B/page: 12.8 ms against 16.86 allowed.
- The 7.84 MB context tables and about 25 MB of decoder tables per process are negligible.
- **Untested:** W's time with the 258 B/page prefix store resident beside the index (E12c was never run).

**CPU and query concurrency per index server at 50 q/s:**
- 30 misses/s × 953 shards / 46 servers = 621 shard-queries/s.
- That is 5.5 busy cores on average (8.8 ms CPU each) and 11 at the 2× peak, of 16 cores / 32 threads.
- In flight (Little's law, 10.47 ms each): 6.5 on average, 13 at peak.

**Physical disk and fleet bandwidth (W):**
- 2.17 MB per shard-query, so 62 GB/s across the fleet.
- Per server: 1.35 GB/s on average and 2.70 GB/s at peak, about 7.5K reads/s.
- That is 45% of the 6 GB/s limit (2 × Micron 7450 under mixed load, third-party measurement); 3.15 GB/s with cache 30%.
- Prefix gathers add about 20 MB/s across the fleet; index refresh about 28 MB/s.

**GPU throughput:**
- MiniLM at 192 tokens on the laptop RTX 3050: 1,601 pairs/s (median of 5, interleaved). Breakdown: compute 109.5 ms, H2D 4.9 ms, host 1.2 ms per 160 pairs.
- GEX45 projection: 2,143 pairs/s (4,000 × laptop / 2,987).

**Queues** (simulated; query-level least-loaded dispatch; 7.26 ms host work in series):
- At average load, p99 is 106-237 ms in every case.
- At the bursty 2× peak with 6 GPUs, p99 is 733 ms.
- With one GPU down it saturates (ρ 0.98, p99 5.2 s).
- p99 under 250 ms at the bursty peak with one GPU down needs 9 GPUs at 2,143 pairs/s, or 11 at laptop speed.

**Tail latency of the first stage:**
- Per-shard p99 at 1/16 coverage was measured in Stage 5 and V7.
- Fan-out to 953 shards is not measured. At 20 shards, waiting for the slowest raised p99 by 1.19× (Phase 3).

**Decoder overhead** (Rust, laptop, one thread):
- 160-page gather + decode: 1.42 ms mean, 3.07 ms p99 (FineWeb), or 2.2-2.6 ms on long document pages.
- Selection: 2.4-2.9 ms (p99 5.4-7.1 ms).
- Coordinator total per miss: about 8 ms of CPU, which stays within 3 router servers.

**Remaining transfer assumptions (projected, not measured):**
- GEX45 judge speed.
- AX102 NVMe latency and bandwidth.
- SMT gain 1.31.
- Result cache 40%.
- Network gather of 160 records.
- 953-shard fan-out tail.
- Hetzner availability at the quoted prices.

## F. Scientific contribution

**What improved, by source:**

| Source | Effect |
|---|---|
| **Judge** (MiniLM cross-encoder on BM25's top 160) | Nearly all the relevance gain: +0.09 to +0.18 nDCG@10 over exhaustive BM25 on every passage set, even routed to 1/16 |
| **Representation** (stored tokens + query-time lead/evidence selection) | On documents, what the judge reads matters more than how much: lead + evidence in 240 stored tokens (DL20 0.5915) beats every plain prefix up to 256 (≤ 0.5871); over 480 stored tokens it beats W480 itself (+0.017). Passages are unaffected (≤ 0.7% exceed 192 tokens) |
| **Routing** (learned range selection, 1/16) | Makes the first stage cheap: 10.5 ms against 26.0 ms for the base. It is also the largest single loss at 8.8M (0.16-0.21 of oracle nDCG); at 138M the judge's ordering and lexical recall beyond the top 320 matter as much or more |
| **Compression** (Huffman, then 255-context coding) | Because the W fleet is storage-bound, this is what moved the price: W192 at fixed width $33,195 → Huffman $29,525; E13g's 240 tokens from 282.95 B (48 servers) → 257.94 B (46 servers) |
| **Systems optimization** | range-stats (router features 4.17 → 0.012 ms per query, identical output); Rust selection 11.5 → 2.4-2.9 ms; capped-RAM methodology (V5-V7) that exposed understated times. Earlier engine tweaks (E3i, E3j) gave nothing |

**What may be new:**
- No single component is new. The contribution is the measured combination at web scale under a fixed budget: storage-bound cross-encoder re-ranking over losslessly context-coded token prefixes, with query-time evidence selection, priced end to end with RAM, disk bandwidth and queues.
- The most transferable finding is that once the fleet is storage-bound, selecting the evidence beats storing more of each page (E13a vs E13b/E13g).

**Closest prior work:**
- **Passage selection for BERT rankers:** FirstP/MaxP, Dai & Callan, SIGIR 2019; Intra-Document Cascading, Hofstätter et al., SIGIR 2021; KeyBLD, Li & Gaussier, SIGIR 2021; PARADE, Li et al., ACM TOIS 2023. These select passages with a learned or cheap first model; ours selects by query-term coverage over stored tokens, inside a storage budget.
- **Selective search / shard selection:** Kulkarni & Callan, ACM TOIS 2015; Learning to Rank Resources, SIGIR 2017 ([LITERATURE.md](LITERATURE.md) D04, D17).
- **Recursive graph bisection:** KDD 2016, ECIR 2019 (A12, A13).
- **Context-conditioned Huffman coding:** classic text compression (Witten, Moffat & Bell, *Managing Gigabytes*).

**What failed:**
- E10 matched substitution: stage 0a precision 39% < 60%.
- E11 cross-shard feedback: retired at gate B.
- E13c, a stored query-independent span.
- Plain prefixes 96-256 on documents.
- Learned sparse weights at scale: E4e, time grows n^0.89.
- SAE concept terms: E8.
- Block-skipping and lazy-decode engine tweaks: E3i, E3j.

## G. Prediction ledger ([LEDGER.md](LEDGER.md))

**Before tonight's additions:** 43 of 65 evaluated predictions held. While adding the new ones, the category table was found to be inconsistent with its own rows and was corrected: Review 20/26 and Ours 11/21, not 22/28 and 13/21. The 43/65 total was right.

**Updated:** 89 of 115 held, 26 missed.

**Newly evaluated (E13 onward):** 50, of which 46 held and 4 missed.
- E13: 22 / 24.
- E14: 6 / 6, including the decoder cost now measured in Rust.
- E13f: 3 / 3.
- E13g: 3 / 3.
- E14b: 1 / 1.
- V7: 5 / 6.
- Robustness: 6 / 7.

**The four misses all came out better for the design than predicted:**
- E13b matched window, DL19 above its interval.
- E13b lead + evidence, DL20 above its interval.
- V7's W time below 11-16 ms.
- Cache 30% stays under $30k in view B.

E13-RESULTS.md's own total had said "24 held"; it is 22 of 24, now corrected.

**Untested:**
- E13c's exact reconstruction and query CPU.
- E12c, all of it.
- E10 stages 1-5.
- E11 C and D.

**Inconclusive:**
- E13g's document gate is a point-estimate pass whose 95% CI on DL20 reaches −0.027.
- The base's dev margin is 7 × 10⁻⁷ and depends on the router.
- Hardware transfer (section E).

**Prospective vs exploratory:**
- Prospective, with rules frozen before the run: E13a/b/c, E13f, E13g, E14, E14b, V7 and robustness.
- Exploratory or post hoc: the error decomposition, the 100B extrapolation bootstrap, E13d (skipped), and the choice of 240 tokens for E13g. That choice used storage numbers only, as disclosed in E13.md.

## H. Repository status

- **Latest commit:** this report's (see `git log -1`); the previous one is cc2d977.
- **New tonight:**
  - Rust: `crates/se/src/evidence.rs`; the context model and format v2 in `crates/se/src/prefix.rs`; `se prefix-build --context-model` and `se e13-select`.
  - Python: `python/v7_cost.py`, `python/e13_rust_check.py`, `python/e13g_robust.py`, `python/reconcile.py`, and `E14_SAVE_MODEL` in `python/e14.py`.
  - Script: `scripts/e13-rust.sh`.
  - Data: `runs/phase13-e13/context-model-255.bin` (sha256 39c81e26…), `runs/phase13-e13/rust/`, `robust.json`, `reconcile.json`, `v7-cost.json`, `runs/phase10-e10/v7/`.
  - Docs: COSTS.md and this report.
- **Workflow runs:**
  - V7: 51104751260.
  - E13 document export: 51105017282.
  - Stage 5: 51045355503. V5: 51079325371. V6: 51090342315. Body-only replay: 51079336503.
  - CI on tonight's commits: success (e.g. 51127498436).
- **Tests:** Rust 24 unit + 12 integration pass, clippy clean with `-D warnings`. `python/test_cost.py` runs in CI. No failing tests.
- **Reproduce:**
  - `bash scripts/e13-rust.sh FINEWEB_PARQUET E13_EXPORT_DIR WORK_DIR` gives the Rust store and selection.
  - `python -B python/v7_cost.py runs/phase10-e10/v7/v7-summary.json` gives view B.
  - `python -B python/e13g_robust.py` (numpy) gives robustness.
  - `python -B python/reconcile.py` gives COSTS.md's table.
- **Remaining artifacts:**
  - The Stage 5 105M shard indexes expire 25 Dec 2026 about 11:51-12:01 UTC ([runs/phase10-e10/stage5/artifacts.md](runs/phase10-e10/stage5/artifacts.md)). Any timing that needs them, such as an E12c-style store-resident run, must start before then.
  - `e13-doc-export` lasts 14 days.
- **Local disk:** tonight added about 240 MB in WSL (`~/se-runs/e13rust*`, `~/se-runs/e14rust`) plus 7.8 MB in the repo. D: has 15.8 GB free; the WSL disk file is 124.7 GB.
- **Outstanding changes:** none after this commit.

## I. Next three research directions (ranked; none started)

| Rank | Direction | P(meaningful) | Relevance gain | Monthly saving | Effort | Cost to test | Novelty |
|---:|---|---|---|---|---|---|---|
| 1 | **Judge serving for the peak:** cross-query batching (the queue assumed none), int8 or TensorRT MiniLM, or a 4-layer distilled judge; re-run the queue at measured speeds | high | none intended (must stay within 0.002 of MiniLM-L6) | makes E13g robust within $30k: removes the +$903 (3 GPUs) and covers one GPU down | low-medium | $0 (laptop GPU) | low |
| 2 | **Index bytes in a storage-bound fleet:** moderate static pruning or impact re-quantization of the 367 B/page index, since the judge re-ranks anyway. Every 32 B/page saved is one server pair | medium | small risk to R@160 | about $734 per 32 B/page; 20% of the index ≈ $1.8k | medium | $0 (runners, existing ladders) | medium |
| 3 | **E15 adaptive routing:** more ranges only for queries whose router scores are flat, aimed at the largest loss at 8.8M (routing, 0.16-0.21 of oracle) and the own-ranker gap | medium | +0.01 to +0.05 routed | none, or a small cost | medium | $0 (v1/v2 pools exist) | medium |

Rank 1 is first because it closes the one gap that blocks "robust" at the current price with the least work. Rank 2 creates budget margin for everything else. Rank 3 is the main path to the strict same-ranker reading of the quality target.
