# Prediction ledger: E10-E70 and their tests (as of 30 Dec 2026, 28G)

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
| 66-75 | E13a plain prefixes | W208/216/224/240/256 nDCG@10, DL19 and DL20 | .605-.630; DL20 .580-.607 by length | DL19 .6219-.6283, DL20 .5846-.5871 | | 10 held | Review | 72f9841 / 87b7b22 |
| 76-79 | E13a plain prefixes | compressed size, W208/216/224/240 | 245-260 / 251-268 / 258-278 / 270-295 B | 253.32 / 260.94 / 268.42 / 282.95 | | 4 held\* | Review | 72f9841 / 72f9841 |
| 80 | E13b matched window | Δ vs W192, DL19 | −.020 to +.015 | +.0292 | above | missed | Review | 72f9841 / 87b7b22 |
| 81 | E13b matched window | Δ vs W192, DL20 | −.005 to +.030 | +.0141 | | held | Review | 72f9841 / 87b7b22 |
| 82 | E13b lead + evidence | Δ vs W192, DL19 | −.012 to +.018 | +.0171 | | held | Review | 72f9841 / 87b7b22 |
| 83 | E13b lead + evidence | Δ vs W192, DL20 | .000 to +.030 | +.0336 | above | missed | Review | 72f9841 / 87b7b22 |
| 84-85 | E13b | candidates whose text changes, both variants | 10-55% | 40.0% / 48.3% | | 2 held | Review | 72f9841 / 87b7b22 |
| 86 | E13c | complete store, m = 16 | 248-270 B/page | 255.64 | | held | Review | 72f9841 / b754d01 |
| 87 | E13c | candidates receiving the span | 2-25% | 7.3% | | held | Review | 72f9841 / 87b7b22 |
| 88-89 | E13c | Δ vs W192, DL19 / DL20 | −.008 to +.010 / +.001 to +.015 | −.0014 / +.0017 | | 2 held | Review | 72f9841 / 87b7b22 |
| 90 | E14 | reduction over static Huffman | 3-15% | 6.9-7.1% | | held | Review | ce73c70 / ed6936d |
| 91-93 | E14 | store at 256 / 240 / 224 tokens | 255-290 / 242-275 / 230-265 B | 276.99 / 263.04 / 249.64 | | 3 held | Review | ce73c70 / ed6936d |
| 94 | E14 | exact reconstruction | 100% | 100% | | held | Review | ce73c70 / ed6936d |
| 95 | E14 | decoder cost, 160 candidates | 0.5-3.0 ms | 1.42 ms (Rust, 255 contexts; 2.2-2.6 ms on long document pages) | | held | Review | ce73c70 / 24e4b9e |
| 96 | E13f | Δ vs W192, DL19 | +.000 to +.020 | +.0031 | | held | Ours | ce73c70 / ed6936d |
| 97 | E13f | Δ vs W192, DL20 | .000 to +.025 | +.0114 | | held | Ours | ce73c70 / ed6936d |
| 98 | E13f | candidates whose text changes | 15-45% | 20.4% | | held | Ours | ce73c70 / ed6936d |
| 99 | E13g | Δ vs W192, DL19 | +.000 to +.020 | +.0081 | | held | Ours | 0971353 / ed6936d |
| 100 | E13g | Δ vs W192, DL20 | .000 to +.022 | +.0083 | | held | Ours | 0971353 / ed6936d |
| 101 | E13g | store on an independent sample | 260-268 B/page | 263.73 | | held | Ours | 0971353 / ed6936d |
| 102 | E14b | 255-context store, third sample | 257-261 B/page | 257.94 | | held | Ours | ed6936d / f2d1cb8 |
| 103 | V7 | base model ms at 29.44 B/page | 25-45 | 25.98 | | held | Ours | 20558da / bc1ebe3 |
| 104 | V7 | base model ms at 43.52 B/page | 20-40 | 23.04 | | held | Ours | 20558da / bc1ebe3 |
| 105 | V7 | W model ms at 29.44 B/page | 11-16 | 10.47 | below | missed | Ours | 20558da / bc1ebe3 |
| 106 | V7 | FINAL model ms at 29.44 B/page | 21-40 | 21.44 | | held | Ours | 20558da / bc1ebe3 |
| 107 | V7 | fresh reads ≥ repeated, median design | yes | 50.8 vs 49.2 | | held | Ours | 20558da / bc1ebe3 |
| 108 | V7 | oom_kill | 0 | 0 | | held | Ours | 20558da / bc1ebe3 |
| 109 | E13g robustness | cache 30% over $30k in both views | $31-34k in both | A $32,028; B $29,826 | B below | missed | Ours | cbb320e / 1d51457 |
| 110 | E13g robustness | SMT 1.15 over $30k, view A | $30.5-33k | $31,727 | | held | Ours | cbb320e / 1d51457 |
| 111 | E13g robustness | judge at 1,601 pairs/s | 7 GPUs, ~$29.8k | 7, $29,826 | | held | Ours | cbb320e / 1d51457 |
| 112 | E13g robustness | coordinator × 2 | no change | no change | | held | Ours | cbb320e / 1d51457 |
| 113 | E13g robustness | peak queue, one GPU down, bursty | fails | p99 5.2 s | | held | Ours | cbb320e / 1d51457 |
| 114 | E13g robustness | disk at peak, cache 30% | passes, 3-3.5 GB/s | 3.15 GB/s | | held | Ours | cbb320e / 1d51457 |
| 115 | E13g robustness | classification | nominal | nominal | | held | Ours | cbb320e / 1d51457 |

| 116 | E13h (105M, 240 tokens) | H1 stores exact, 0 shortcut differences | yes | yes (104,938,071 pages) | | held | Ours | a1ad307 / dd7b46f |
| 117 | E13h | H2 store bytes/page | 250-266 | 258.34 | | held | Ours | a1ad307 / dd7b46f |
| 118 | E13h | H3 pairs changed by selection | 8-30% | 19.0% | | held | Ours | a1ad307 / e91ce56 |
| 119 | E13h | H4 selection mean / p99 ms | 1.5-4 / 3-9 | 1.34 / 3.03 | below | missed | Ours | a1ad307 / e91ce56 |
| 120 | E13h | H5 capped prefetch gather+decode mean / p99 | 4-30 / 10-80 ms | 3.45 / 5.08 | below | missed | Ours | a1ad307 / e91ce56 |
| 121 | E13h | H6 capped serial gather+decode mean | 20-120 ms | 18.08 | below | missed | Ours | a1ad307 / e91ce56 |
| 122 | E13h | H7 4 KB reads per request, capped prefetch | 100-170 | 266 | above | missed | Ours | a1ad307 / e91ce56 |
| 123 | E13h | H8 W search capped | 10-20 ms | 10.72 | | held | Ours | a1ad307 / e91ce56 |
| 124 | E15 | dev MRR@10 over fixed 4 | +0.003 to +0.020 | +0.0242 (dev1k); +0.0244 (all 6,980) | above | missed | Review | 677dd49 / b9637e3 |
| 125 | E15 | DL19 nDCG@10 | −0.010 to +0.030 | +0.0282 | | held | Review | 677dd49 / b9637e3 |
| 126 | E15 | DL20 nDCG@10 | −0.010 to +0.030 | +0.0197 | | held | Review | 677dd49 / b9637e3 |
| 127 | E15 | first-stage CPU | 0.95-1.05× | 1.011 pooled | | held | Review | 677dd49 / b9637e3 |
| 128 | E15 | new page bytes | 0 | 0 | | held | Review | 677dd49 / a0d57c2 |
| 129 | E15 | policy overhead | ≤ 0.1 ms | 0.015 ms models; 0.18 ms in Python | above | missed | Review | 677dd49 / a0d57c2 |
| 130 | E15 | oracle gain on train2k (diagnostic) | +0.01 to +0.04 | +0.098 | above | missed | Review | 677dd49 / e04f4de |
| 131 | E17 | P1 reference mismatches | 0 | 0 (10,000 random + 15 adversarial) | | held | Review | e2480b8 / 1200243 |
| 132 | E17a | P2 T(4)/T(160) per shard | 0.55-0.85 | 0.343 | below | missed | Review | e2480b8 / f25dc57 |
| 133 | E17a | P3 T(16)/T(160) per shard | 0.65-0.90 | 0.463 | below | missed | Review | e2480b8 / f25dc57 |
| 134 | E17a | P4 repair share at m = 16 | 0-35% | 2.4% | | held | Review | e2480b8 / f25dc57 |
| 135 | E17a | P5 projected CPU at m = 16 | 0.70-1.05 | 0.534 | below | missed | Review | e2480b8 / f25dc57 |
| 136 | E17a | P6 m = 4 regime (projection) | 0.55-0.95 | ≈ 0.43 | below | missed | Review | e2480b8 / f25dc57 |
| 137 | E17a | P7 shards with a global winner | 8-20 of 20 | 19.88 | | held | Ours | e2480b8 / f25dc57 |
| 138 | E16 | G1 base reproduces stored DOC logits | bit for bit | 14,080 / 14,080 at the stored 6 decimals | | held | Ours | af3e8a0 / 7284338 |
| 139 | E16 | G4 len8 max logit diff / metric change on DOC | ≤ 0.02 / ≤ 0.001 | 0.0078 / 0 | | held | Ours | af3e8a0 / 7284338 |
| 140 | E16 | G6 best batch / gain over 32 | ≥ 48 / 1.00-1.10× | 160 / 1.057 | | held | Ours | af3e8a0 / 7284338 |
| 141 | E16 | G7 eager vs SDPA | 0.85-1.00× | 0.71 | below | missed | Ours | af3e8a0 / 7284338 |
| 142 | E16 | G8 CUDA graphs speedup; logits | 1.00-1.15×; identical | 1.021; identical | | held | Ours | af3e8a0 / 7284338 |
| 143 | E16 | G9 compile speedup / compile time / max diff | 1.00-1.30× / 30-300 s / ≤ 0.05 | 1.11 / 163 s cold / 0.0195 | | held | Ours | af3e8a0 / 7284338 |
| 144 | E16 | G10 overlap sustained speedup | 1.00-1.12× | 1.017 | | held | Ours | af3e8a0 / 7284338 |

| 145 | E16 (WEB, held out) | G11 opt vs base, sustained | 1.10-1.45× | 1.267 | | held | Ours | af3e8a0 / f1b0105 |
| 146 | E16 (WEB) | G12 laptop pairs/s: base / opt | 1,500-1,700 / 1,750-2,350 | 1,347 / 1,706 | below | missed | Ours | af3e8a0 / f1b0105 |
| 147 | E16 (WEB) | G13 opt p99 per request vs base | ≤ 10% worse | 97.6 vs 125.3 ms (better) | | held | Ours | af3e8a0 / f1b0105 |
| 148 | E16 | G17 every kept config within 0.001; DL20 document gate holds | yes | DOC: DL20 −0.00015; PASS: DL19 +0.00046; gate holds (0.59130 > 0.5896) | | held | Ours | af3e8a0 / 7284338 |
| 149 | E17c | exact agreement with the routed reference | 100% | 10,000 / 10,000 (canonical reference) | | held | Review | e2480b8 / 48b9256 |
| 150 | E17c | ranked doc-id mismatches | 0 | 0 against the canonical reference | | held | Review | e2480b8 / 48b9256 |
| 151 | E17c | extra judge evaluations / page passes / persistent bytes | 0 / 0 / 0 | 0 / 0 / 0 | | held | Review | e2480b8 / 48b9256 |
| 152 | E17c | first-stage CPU vs local 160 (about 14 shards, m near 23) | 0.70-1.05× | 0.522 (20 shards, m = 16) | below | missed | Review | e2480b8 / 48b9256 |
| 153 | E17c | share of shards repaired | 0-35% | 2.1% | | held | Review | e2480b8 / 48b9256 |
| 154 | E17c | fewer fully scored documents | 5-40% | 53.7% | above | missed | Review | e2480b8 / 48b9256 |

| 155 | E16 queue | G14 robust GPUs, cache 40%, frozen, full transfer, arch 1 | 8 (7-9) | 8 | | held | Ours | af3e8a0 / 73123fb |
| 156 | E16 queue | G15 the same, no transfer | 9 | 9 | | held | Ours | af3e8a0 / 73123fb |
| 157 | E16 queue | G16 arch 2 vs arch 1: p99 lower by / robust count lower by | 20-60% / 0-1 | 12% (at 8 GPUs) / 0 | below | missed | Ours | af3e8a0 / 73123fb |
| 158 | E16 | G18 primary success: not met by arch 1, met by arch 2 | as stated | met by neither (8 GPUs, $30,127) | | missed | Ours | af3e8a0 / 73123fb |
| 159 | E18 | fixed depth 96: every passage set within 0.010 of 160; DOC DL20 gate fails | as stated | DL20 −0.0117; gate holds (0.5981) | | missed | Ours | be0cf0f / b00b313 |
| 160 | E19 | Q1 r_local(16) / r_local(4) | 0.85-1.10 | 0.971 |  | held | Ours | 0ca88a5 / aeba727 |
| 161 | E19 | Q2 F's budget | 16 | 16 |  | held | Ours | 0ca88a5 / aeba727 |
| 162 | E19 | Q3 E's mean budget on dev | 12-20 | 20.9 | above | missed | Ours | 0ca88a5 / aeba727 |
| 163 | E19 | Q4 E − C, dev MRR@10 | +0.045 to +0.075 | +0.064 |  | held | Ours | 0ca88a5 / aeba727 |
| 164 | E19 | Q5 E − A, dev MRR@10 | +0.070 to +0.100 | +0.088 |  | held | Ours | 0ca88a5 / aeba727 |
| 165 | E19 | Q6 E's gap to the whole index, dev | 0.008-0.030 | 0.016 |  | held | Ours | 0ca88a5 / aeba727 |
| 166 | E19 | Q7 E − C, DL19 and DL20 | each −0.010 to +0.060 | +0.072, +0.100 | above | missed | Ours | 0ca88a5 / aeba727 |
| 167 | E19 | Q8 E's first-stage CPU with E17 vs A, dev | 0.90-1.05 | 1.028 |  | held | Ours | 0ca88a5 / aeba727 |
| 168 | E19 | Q9 E − F, dev | 0 to +0.015 | +0.007 |  | held | Ours | 0ca88a5 / aeba727 |
| 169 | E19 | Q10 highest nominal q/s under $30k | 47.9 | 47.8 | below | missed | Ours | 0ca88a5 / aeba727 |
| 170 | E17 cap | I1 blocks read, (shallow + repair) / B0 | 0.50-1.00 | 1.032 | above | missed | Ours | 1b6909a / b4ce243 |
| 171 | E17 cap | I2 CPU, (shallow + repair) / B0 | 0.45-0.75 | 0.717 |  | held | Ours | 1b6909a / b4ce243 |
| 172 | E17 cap | I3 median per-query wall ratio | 0.50-0.85 | 0.854 | above | missed | Ours | 1b6909a / b4ce243 |
| 173 | E17 cap | I4 B0 capped vs uncapped per shard-query | 1.0-2.5× | 3.34× (different CPUs) | above | missed | Ours | 1b6909a / b4ce243 |
| 174 | E17 105M | J1 m4 CPU ratio, budget 4, capped | 0.40-0.70 | 0.635 |  | held | Ours | b4ce243 / 9706040 |
| 175 | E17 105M | J2 m16 CPU ratio, budget 4, capped | 0.50-0.75 | 0.698 |  | held | Ours | b4ce243 / 9706040 |
| 176 | E17 105M | J3 blocks ratio, both m | 0.90-1.05 | 0.781 (m4), 0.944 (m16) | below | missed | Ours | b4ce243 / 9706040 |
| 177 | E17 105M | J4 B0 CPU vs V7's 8.8 ms | 0.8-1.3× | 1.22× |  | held | Ours | b4ce243 / 9706040 |
| 178 | E17 105M | J5 m16 ratio, budget 16 / budget 4 | 0.90-1.10 | 1.061 |  | held | Ours | b4ce243 / 9706040 |
| 179 | E17 105M | J6 B0 CPU, budget 16 / budget 4 | 1.6-2.2 | 2.648 | above | missed | Ours | b4ce243 / 9706040 |
| 180 | E19 v2 | T1 E, DL21 | 0.620-0.665 | 0.6497 |  | held | Review | f1dee15 / 1ed0a18 |
| 181 | E19 v2 | T2 E, DL22 | 0.455-0.510 | 0.4837 |  | held | Review | f1dee15 / 1ed0a18 |
| 182 | E19 v2 | T3 E − A, DL21 / DL22 | +0.015-0.070 / +0.015-0.075 | +0.051 / +0.047 |  | held | Review | f1dee15 / 1ed0a18 |
| 183 | E19 v2 | T4 E − D, DL21 / DL22 | −0.005-+0.050 / −0.005-+0.060 | +0.087 / +0.041 | above | missed | Review | f1dee15 / 1ed0a18 |
| 184 | E19 v2 | T5 gap to the whole index | 0.003-0.040 / 0.003-0.045 | 0.0106 / 0.0187 |  | held | Review | f1dee15 / 1ed0a18 |
| 185 | E19 v2 | T6 E's mean budget per shard-query | 15-23 | 19.6 / 20.7 |  | held | Ours | f1dee15 / 1ed0a18 |
| 186 | E19b | B1 E's mean budget on the web shard | 15-24 | 21.5 |  | held | Review | 9706040 / 1181d19 |
| 187 | E19b | B2 B0 CPU, fixed 24 / fixed 4 | 1.8-2.8× | 3.31× | above | missed | Review | 9706040 / 1181d19 |
| 188 | E19b | B3 E17 m16 / B0 CPU at fixed 24 | 0.45-0.80 | 0.743 |  | held | Review | 9706040 / 1181d19 |
| 189 | E19b | B4 E with E17, CPU / fixed 4 B0 | 0.95-1.65× | 2.149× | above | missed | Review | 9706040 / 1181d19 |
| 190 | E19b | B5 E with E17, reads / fixed 4 B0 | 1.5-4.5× | 4.42× |  | held | Review | 9706040 / 1181d19 |
| 191 | E19b | B6 E with E17, MB per shard-query | 6-12 | 9.55 |  | held | Ours | 9706040 / 1181d19 |
| 192 | E19b | B7 D with E17, CPU / fixed 4 B0 | 0.65-0.90 | 0.661 |  | held | Ours | 9706040 / 1181d19 |
| 193 | E19b | B8 D with E17, reads / fixed 4 B0 | 0.9-1.6 | 0.971 |  | held | Ours | 9706040 / 1181d19 |
| 194 | E19b | B9 fixed 16 with E17, CPU / fixed 4 B0 | 1.7-2.2 | 1.819 |  | held | Ours | 9706040 / 1181d19 |
| 195 | V8 | V8.1 W model ms at 26.49 / at 29.44 | 1.00-1.06 | 1.030 |  | held | Ours | 2c92295 / e330121 |
| 196 | V8 | V8.2 at 26.00 | 1.00-1.10 | 1.024 |  | held | Ours | 2c92295 / e330121 |
| 197 | V8 | V8.3 at 25.00 | 1.01-1.15 | 1.029 |  | held | Ours | 2c92295 / e330121 |
| 198 | V8 | V8.4 oom_kill in every capped pass | 0 | 0 |  | held | Ours | 2c92295 / e330121 |
| 199 | E17 pilot | P1 reads, random vs default | −5% to −35% | −50% to −72% | below | missed | Review | 2c92295 / 6582730 |
| 200 | E17 pilot | P2 CPU, random vs default | −15% to +15% | −3% to +19% | above | missed | Review | 2c92295 / 6582730 |
| 201 | E17 pilot | P3 added bytes per page | 0 | 0 |  | held | Review | 2c92295 / 6582730 |
| 202 | E17 pilot | P4 read I/Os | 1.5-4× | 0.28-0.50× | below | missed | Ours | 2c92295 / 6582730 |
| 203 | E17 pilot | P5 identical hits | yes | yes |  | held | Ours | 2c92295 / 6582730 |
| 204 | E20 | C1 coordinator preparation median | 3-10 ms | 6.22 |  | held | Review | 1ee88e4 / 6582730 |
| 205 | E20 | C2 preparation p99 | 6-25 ms | 15.44 |  | held | Review | 1ee88e4 / 6582730 |
| 206 | E20 | C3 transport p99 | 0.1-3 ms | 0.15 |  | held | Review | 1ee88e4 / 6582730 |
| 207 | E20 | C4 7 GPUs worst-seed p99 | 195-249 ms | 220.5 |  | held | Review | 1ee88e4 / 6582730 |
| 208 | E20 | C5 8 GPUs worst-seed p99 | 125-190 ms | 147.7 |  | held | Review | 1ee88e4 / 6582730 |
| 209 | E20 | C6 GPUs: 7 nominal, 8+ at 30% cache / incomplete transfer | as stated | 7; 8, 8, 9 |  | held | Review | 1ee88e4 / 6582730 |
| 210 | E20 | C7 added bytes per page | 0 | 0 |  | held | Review | 1ee88e4 / 6582730 |
| 211 | E20 | C8 ranking changes | 0 | 0 |  | held | Review | 1ee88e4 / 6582730 |
| 212 | E20 | C9 worker parse + assembly | 0.3-1.5 ms | 0.71 |  | held | Ours | 1ee88e4 / 6582730 |
| 213 | E20 | C10 live A p99 vs simulated | ±20% | +15.8% |  | held | Ours | 1ee88e4 / 6582730 |
| 214 | E21 | G1 E21-Q mean budget, dev | 6-10 | 11.1 | above | missed | Ours | e81afe3 / cc7960d |
| 215 | E21 | G2 E21-Q − D, dev | +0.005 to +0.025 | +0.033 | above | missed | Ours | e81afe3 / cc7960d |
| 216 | E21 | G3 E21-Q − D, DL19 / DL20 | each −0.010 to +0.030 | +0.065 / +0.032 | above | missed | Ours | e81afe3 / cc7960d |
| 217 | E21 | G4 E21-Q production CPU ×fixed 4 B0 | 0.80-1.04 | 0.854 |  | held | Ours | e81afe3 / cc7960d |
| 218 | E21 | G5 E21-Q physical reads per shard-query | 3.3-4.8 MB | 4.48 |  | held | Ours | e81afe3 / cc7960d |
| 219 | E21 | G6 E21-T CPU vs D | 0.80-1.00 | 1.01 | above | missed | Ours | e81afe3 / cc7960d |
| 220 | E21 | G7 E21-T − D, dev | −0.005 to +0.005 | −0.0001 |  | held | Ours | e81afe3 / cc7960d |
| 221 | E21 | G8 share of D's dev gap recovered | 10-35% | 42% | above | missed | Ours | e81afe3 / cc7960d |
| 222 | E21 v2 | G9 E21-Q − D, DL21 / DL22 | +0.020-0.090 / 0-0.050 | +0.043 / +0.021 |  | held | Ours | b635f3c / cc7960d |
| 223 | E21 v2 | G10 E21-Q − A, DL21 / DL22 | each +0.005-0.050 | +0.007 / +0.028 |  | held | Ours | b635f3c / cc7960d |
| 224 | E21 v2 | G11 E − E21-Q, DL21 / DL22 | each 0-0.040 | +0.044 / +0.019 | above | missed | Ours | b635f3c / cc7960d |
| 225 | E19 ladder | L1 E − A at 3M and 10M | each +0.010-0.070 | +0.027 to +0.046 |  | held | Ours | 0ce5bcb / 466e31b |
| 226 | E19 ladder | L2 E's gap to H at 3M and 10M | each 0-0.030 | 0.006-0.024 |  | held | Ours | 0ce5bcb / 466e31b |
| 227 | E19 ladder | L3 E21-Q − D at 3M and 10M | each −0.010-+0.050 | −0.004 to +0.024 |  | held | Ours | 0ce5bcb / 466e31b |
| 228 | E19 ladder | L4 E per decade, DL21 / DL22 | −0.040-+0.010 / −0.070-−0.020 | −0.009 / −0.061 |  | held | Ours | 0ce5bcb / 466e31b |
| 229 | E17 pilot C | K1 reads, lookahead vs default | 0.45-0.85× | 0.49-0.64× |  | held | Ours | 78b9c80 / 0f9f2bc |
| 230 | E17 pilot C | K2 CPU | 0.97-1.08× | 0.79-1.05× | below | missed | Ours | 78b9c80 / 0f9f2bc |
| 231 | E17 pilot C | K3 mean latency | 0.9-1.3× | 1.23-1.96× | above | missed | Ours | 78b9c80 / 0f9f2bc |
| 232 | E17 pilot C | K4 p99 | 0.9-1.3× | 1.37-3.44× | above | missed | Ours | 78b9c80 / 0f9f2bc |
| 233 | E17 pilot C | K5 identical results | yes | yes |  | held | Ours | 78b9c80 / 0f9f2bc |
| 234 | E17 pilot C | K6 E21-Q reads with lookahead | 2.2-3.9 MB | 2.58 |  | held | Ours | 78b9c80 / 0f9f2bc |
| 235 | E17 pilot C | K7 reads, C2 vs default | 0.50-0.90× | 0.56-0.66× |  | held | Ours | 78b9c80 / 0f9f2bc |
| 236 | E17 pilot C | K8 CPU, C2 | 0.90-1.08× | 0.873-1.008× | below | missed | Ours | 78b9c80 / 0f9f2bc |
| 237 | E17 pilot C | K9 p99, C2 | 0.8-1.3× | 0.99-1.28× |  | held | Ours | 78b9c80 / 0f9f2bc |
| 238 | E17 pilot C | K10 E21-Q reads with C2 | 2.4-4.1 MB | 2.66 |  | held | Ours | 78b9c80 / 0f9f2bc |
| 239 | E22 build | A4 complete / lexical build pages/s | 0.40-0.95× | 0.351-0.394 | below | missed | Ours | 2cca935 / 35a6d2c |
| 240 | E22 audit | A5 net saving after builder resizing | $1,300-3,129 | $3,128.64 |  | held | Ours | 2cca935 / 35a6d2c |
| 241 | E23a capture | R2 m4 repaired share, 20 partitions | 1-35% | 95.6% | above | missed | Ours | 2cca935 / 3cb7697 |
| 242 | E23a capture | R3 m16 repaired share | 0-8% | 3.4% |  | held | Ours | 2cca935 / 3cb7697 |
| 243 | E23a capture | R4 m4 replay CPU / shallow | 1-35% | 101% | above | missed | Ours | 2cca935 / 3cb7697 |
| 244 | E23a Tier A | R5 Q+C2 m4 CPU / paired B0, 42-host cap | 0.60-0.90 | 0.722 |  | held | Ours | 2cca935 / 9716b6d |
| 245 | E23a Tier A | R5 Q+C2 m4 physical read, 42-host cap | 1.8-3.6 MB | 2.27 |  | held | Ours | 2cca935 / 9716b6d |
| 246 | E23a Tier A | R6 online router/domain work per shard | 0.25-1.8 ms | 0.51 |  | held | Ours | 2cca935 / d7efcea |
| 247 | E23b offline | X2 admitted ranges per shard-query | 0.2-2.5 | 2.51-3.13 | above | missed | Ours | 2cca935 / 549ab6e |
| 248 | E24 solver | S1 coordinator space at 44 hosts | 0.25-0.70 TB | 0.38 |  | held | Ours | 2cca935 / 46eb134 |
| 249 | E24 solver | S2 coordinator space at 42 hosts | 2.0-2.6 TB | 2.331 |  | held | Ours | 2cca935 / 46eb134 |
| 250 | E20b screen | J-P3 GPUs saved at 70 misses/s | 0 or 1 | 0 |  | held | Ours | 2cca935 / 3f0349c |
| 251 | E20b screen | J-P4 GPUs, no transfer + 30% cache | ≥ 8 | 9 |  | held | Ours | 2cca935 / 3f0349c |
| 252 | E25-DIAG | D1 DL22 H oracle decline 3M → 138M | 0.025-0.13 | 0.175 | above | missed | Ours | 2cca935 / a052a67 |
| 253 | E25-DIAG | D2 H ordering-loss change | −0.04 to +0.08 | −0.088 | below | missed | Ours | 2cca935 / a052a67 |
| 254 | E25-DIAG | D3 Q160 candidates > 240 WordPieces | < 10% | 0.04% |  | held | Ours | 2cca935 / a052a67 |
| 255 | E25-DIAG | D5 138M DL22 O320 − O160 | 0.005-0.080 | 0.068 |  | held | Ours | 2cca935 / a052a67 |
| 256 | E25-DIAG | D6 DL22 J_H gain at depth 320 | +0.000 to +0.030 | +0.036 | above | missed | Ours | a052a67 / 27a7054 |
| 257 | E25-DIAG | D6 DL21 J_H gain at depth 320 | −0.010 to +0.020 | −0.000 |  | held | Ours | a052a67 / 27a7054 |
| 258 | E23b replay | X3 queries whose top 160 changes | 8-55% | 88-90% | above | missed | Ours | 2cca935 / 7bb91af |
| 259 | E25-DIAG | D7 DL22 J_Q gain at depth 320 | +0.000 to +0.035 | +0.025 |  | held | Ours | 899d29a / 0c1f860 |
| 260 | E25-DIAG | D7 DL21 J_Q gain at depth 320 | −0.010 to +0.020 | +0.014 |  | held | Ours | 899d29a / 0c1f860 |
| 261 | E23b v1 trial | X5 dev MRR@10 gain | +0.001 to +0.012 | +0.0123 | above | missed | Ours | 2cca935 / 8460101 |
| 262 | E23b v1 trial | X6 DL19 nDCG@10 gain | −0.008 to +0.025 | +0.024 |  | held | Ours | 2cca935 / 8460101 |
| 263 | E23b v1 trial | X6 DL20 nDCG@10 gain | −0.008 to +0.025 | +0.016 |  | held | Ours | 2cca935 / 8460101 |
| 264 | E23b control | C-prefix − Q dev MRR@10 | +0.002 to +0.012 | +0.0149 | above | missed | Ours | 8460101 / aad2940 |
| 265 | E23b control | E23b − C-prefix dev MRR@10 | −0.003 to +0.006 | −0.0026 |  | held | Ours | 8460101 / aad2940 |
| 266 | E23b control | E23b − C-prefix DL19 nDCG@10 | −0.015 to +0.020 | +0.0023 |  | held | Ours | 8460101 / aad2940 |
| 267 | E23b control | E23b − C-prefix DL20 nDCG@10 | −0.015 to +0.020 | +0.0029 |  | held | Ours | 8460101 / aad2940 |
| 268 | E23b control | Q+3 − C-prefix dev MRR@10 | −0.004 to +0.004 | −0.0024 |  | held | Ours | b72486e / 506c6fc |
| 269 | E23b control | Q+3 − C-prefix DL19 nDCG@10 | −0.015 to +0.015 | −0.0058 |  | held | Ours | b72486e / 506c6fc |
| 270 | E23b control | Q+3 − C-prefix DL20 nDCG@10 | −0.015 to +0.015 | +0.0053 |  | held | Ours | b72486e / 506c6fc |
| 271 | E23b control | Q+3 B0 evaluated vs Q | 1.15-1.35× | 1.195× |  | held | Ours | b72486e / 506c6fc |
| 272 | E23 v2 transfer | Q3 − Q DL21 nDCG@10 | +0.000 to +0.025 | +0.0265 | above | missed | Ours | 988c793 / 89a7a81 |
| 273 | E23 v2 transfer | Q3 − Q DL22 nDCG@10 | −0.005 to +0.015 | +0.0020 |  | held | Ours | 988c793 / 89a7a81 |
| 274 | E21-λ control | mean budget over Q at λ×0.5 | +1 to +6 | +4.49 |  | held | Ours | 87bc5ba / 0f3355a |
| 275 | E21-λ control | mean budget over Q at λ×0.75 | +0.5 to +4 | +2.04 |  | held | Ours | 87bc5ba / 0f3355a |
| 276 | E21-λ control | (λ×0.5) − (Q+3) dev MRR@10 | −0.006 to +0.006 | −0.0056 |  | held | Ours | 87bc5ba / 0f3355a |
| 277 | E21-λ control | (λ×0.5) − (Q+3) DL19 nDCG@10 | −0.015 to +0.015 | +0.0153 | above | missed | Ours | 87bc5ba / 0f3355a |
| 278 | E21-λ control | (λ×0.5) − (Q+3) DL20 nDCG@10 | −0.015 to +0.015 | +0.0019 |  | held | Ours | 87bc5ba / 0f3355a |
| 279 | E25-DIAG | D8 DL22 Q3 depth-320 gain | +0.000 to +0.035 | +0.0246 |  | held | Ours | 7bac18c / c580b19 |
| 280 | E25-DIAG | D8 DL21 Q3 depth-320 gain | −0.010 to +0.020 | +0.0173 |  | held | Ours | 7bac18c / c580b19 |
| 281 | Q+3 production | CPU over Q, merged shard | 1.10-1.30× | 1.353-1.376× | above | missed | Ours | 0747ff3 / 04c8acd |
| 282 | Q+3 production | physical reads over Q | 1.05-1.30× | 1.28× |  | held | Ours | 0747ff3 / 04c8acd |
| 283 | Q+3 production | p99 over Q | 1.00-1.30× | 1.34-1.43× | above | missed | Ours | 0747ff3 / 04c8acd |
| 284 | Q+1 v1 trial | dev MRR@10 gain over Q | +0.002 to +0.008 | +0.0056 |  | held | Ours | 9689d18 / 0017e1d |
| 285 | Q+2 v1 trial | dev MRR@10 gain over Q | +0.005 to +0.012 | +0.0113 |  | held | Ours | 9689d18 / 0017e1d |
| 286 | Q+1 production | CPU over Q, merged shard | 1.08-1.18× | 1.132× |  | held | Ours | 9689d18 / 0017e1d |
| 287 | Q+2 production | CPU over Q, merged shard | 1.18-1.30× | 1.248× |  | held | Ours | 9689d18 / 0017e1d |
| 288 | E24 store | S3 sequence changes | 0 | 0 |  | held | Ours | 2cca935 / 3518eaf |
| 289 | E24 store | S4 p99 added by secondary reads, one lost primary | 0 to +8 ms | −22 to −39 ms | below | missed | Ours | 2cca935 / 3518eaf |
| 290 | E24 store | S5 nominal hosts after all checks | 42-46 | 44 (conditional) |  | held | Ours | 2cca935 / 3518eaf |
| 291 | E26a K sweep | A1 identical shallow evaluated counts, K160 vs K320 | identical | 1000/1000 × 4 policies |  | held | Review | 6220315 / 6b1d897 |
| 292 | E26a K sweep | A2 Q+3 K320/K160 shallow CPU | 0.98-1.12× | 0.990× |  | held | Review | 6220315 / 6b1d897 |
| 293 | E26a K sweep | A3 physical read ratio | 0.95-1.10× | 1.018× |  | held | Review | 6220315 / 6b1d897 |
| 294 | E26a K sweep | A4 p99 ratio | 0.90-1.25× | 0.973× |  | held | Review | 6220315 / 6b1d897 |
| 295 | E26a K sweep | A5 reply payload ratio | 1.0-2.1× | 1.270× |  | held | Review | 6220315 / 6b1d897 |
| 296 | E26b v2 | B2 Q+1/160 − Q/160 DL21 | +0.002 to +0.020 | +0.0063 |  | held | Review | 6220315 / 72e9b79 |
| 297 | E26b v2 | B2 Q+1/160 − Q/160 DL22 | −0.008 to +0.012 | −0.0011 |  | held | Review | 6220315 / 72e9b79 |
| 298 | E26b v2 | B3 Q+2/160 − Q/160 DL21 | +0.007 to +0.030 | +0.0251 |  | held | Review | 6220315 / 72e9b79 |
| 299 | E26b v2 | B3 Q+2/160 − Q/160 DL22 | −0.008 to +0.015 | −0.0034 |  | held | Review | 6220315 / 72e9b79 |
| 300 | E26b v2 | B5 Q+3/224 share of the DL22 320 gain | 20-75% | 50.2% |  | held | Review | 6220315 / 72e9b79 |
| 301 | E26b v1 | B1 Q+3/160 − Q/160, dev1k complement MRR | +0.004 to +0.018 | +0.0114 |  | held | Review | 6220315 / 24E final commit |
| 302 | E26b v1 | B4 Q+3/320 − Q+3/160, full v1 dev | −0.003 to +0.014 | +0.0106 |  | held | Review | 6220315 / 24E final commit |
| 303 | E26b v1 | B6 Q+2 share of Q+3's full-dev gain | 60-110% | 81% |  | held | Review | 6220315 / 24E final commit |
| 304 | E26c queue | C1 depth-320 GPUs at 50 q/s | 11-15 | 14 |  | held | Review | 6220315 / 24E final commit |
| 305 | E26c queue | C2 depth-224 GPUs at 50 q/s | 8-11 | 10 |  | held | Review | 6220315 / 24E final commit |
| 306 | E26c frontier | C3 Q+3/320 same-fleet price at 50 q/s | $28k-$35k | $29,539 |  | held | Review | 6220315 / 24E final commit |
| 307 | E26c queue | C4 worst-seed p99, 320, 12 GPUs, 60/s, FIFO | 170-350 ms | 343.0 ms |  | held | Review | 6220315 / 24E final commit |
| 308 | AUDIT-24F boundary | F1 worst-seed p99, 224, 9 GPUs, 60/s, full transfer | 235-275 ms | 261.5 ms (cell fails) |  | held | Review | dff5de4 / 24F audit commit |
| 309 | AUDIT-24F boundary | F2 worst-seed p99, 320, 13 GPUs, 60/s, full transfer | 235-275 ms | 261.7 ms (cell fails) |  | held | Review | dff5de4 / 24F audit commit |
| 310 | AUDIT-24F boundary | F3 worst-seed p99, 160, 11 GPUs, 120/s, full transfer | 235-275 ms | 248.3 ms (cell passes) |  | held | Review | dff5de4 / 24F audit commit |
| 311 | E27 Gate A | A1 training share with ≥64 packet extras | .75-1.00 | .9969 |  | held | Review | abf022b / 25A.1 |
| 312 | E27 Gate A | A2 training tail ID recovery | .40-.92 | .6521 |  | held | Review | abf022b / 25A.1 |
| 313 | E27 Gate A | A3 training relevant tail recovery (97 eligible queries) | .35-.95 | .7732 |  | held | Review | abf022b / 25A.1 |
| 314 | E29a bound | N01 optimistic miss fraction at 500 ms, 46 hosts, View A | .020-.120 | .0600 |  | held | Review | abf022b / 25A.2 |
| 315 | E29a bound | N02 same at 1,000 ms | .008-.080 | .0310 |  | held | Review | abf022b / 25A.2 |
| 316 | E29a bound | N03 500 ms optimistic bound at 52 hosts | .000-.025 | .0128 |  | held | Review | abf022b / 25A.2 |
| 317 | E29c replay | N05 B/A p99 ratio, 48 hosts, shared lognormal σ = .75 | .75-1.15 | .8978 |  | held | Review | abf022b / 25A.2 |
| 318 | E30 | N08 contiguous BM25 micro coverage at 96 words | .35-.78 | .7088 |  | held | Review | abf022b / 25A.2 |
| 319 | E30 | N09 candidate minus contiguous BM25 | -.06 to +.06 | -.0348 |  | held | Review | abf022b / 25A.2 |
| 320 | E30 | N10 candidate minus split BM25 | -.03 to +.09 | -.0506 | below | missed | Review | abf022b / 25A.2 |
| 321 | E30 | N11 candidate minus article lead | +.12 to +.55 | +.6437 | above | missed | Review | abf022b / 25A.2 |
| 322 | E30 | N12 share of queries returning two excerpts | .10-.70 | .7988 | above | missed | Review | abf022b / 25A.2 |
| 323 | Queue guard | J1 160, full, 120/s, smallest verified count from 11 | 11-12 | 12 |  | held | Review | abf022b / 25A.2 |
| 324 | Queue guard | J2 224, none, 70/s, from 12 | 12-13 | 13 |  | held | Review | abf022b / 25A.2 |
| 325 | Queue guard | J3 160, 7 GPUs, highest guarded center 59-66 | 60.0-63.5 | 61.5 |  | held | Review | abf022b / 25A.2 |
| 326 | E27 Gate B | B1 true-credit oracle MRR gain vs H, train 1,600 | +.010 to +.095 | +.0413 |  | held | Review | 36f98dc / 25A.4 |
| 327 | E27 Gate C | B2 learned ΔMRR vs P128, validation 400 | -.003 to +.014 | +.0119 |  | held | Review | 36f98dc / 25A.4 |
| 328 | E27 Gate C | B3 median admitted rows from outside H, validation | 5-38 | 25 |  | held | Review | 36f98dc / 25A.4 |
| 329 | 25A P5 | m4 Q+3 K128/K160 shallow CPU, 105M, 2,946 MiB (paired median, 3 reps) | .97-1.04 | 1.004 |  | held | Review | abf022b / 25A.4 |
| 330 | 25A P6 | B0 K128/K160 CPU, same session | .90-1.00 | .957 |  | held | Review | abf022b / 25A.4 |
| 331 | E27 v1 | C1 ΔMRR@10 vs Q+1/160, full 6,980 dev | -.003 to +.007 | +.0011 |  | held | Review | 372ad36 / 25A.5 |
| 332 | E27 v1 | C2 ΔnDCG@10 vs Q+1/160, DL19 | -.010 to +.014 | +.0043 |  | held | Review | 372ad36 / 25A.5 |
| 333 | E27 v1 | C3 same, DL20 | -.012 to +.014 | +.0066 |  | held | Review | 372ad36 / 25A.5 |
| 334 | E27 v1 | C6 ΔMRR@10 vs C* (Ranker), dev | -.002 to +.005 | -.0027 | below | missed | Review | 372ad36 / 25A.5 |
| 335 | 25A P1 | Q+3/prefix128 - Q+3/160, v1 dev MRR@10 | -.008 to -.001 | -.0045 |  | held | Review | abf022b / 25A.5 |
| 336 | 25A P2 | same, DL20 nDCG@10 | -.016 to +.004 | -.0110 |  | held | Review | abf022b / 25A.5 |
| 337 | 25A P3 | same, 138M DL22 nDCG@10 | -.020 to +.002 | -.0017 |  | held | Review | abf022b / 25A.5 |
| 338 | 25A P4 | Q/prefix128 - Q/160, dev MRR@10 | -.008 to .000 | -.0026 |  | held | Review | abf022b / 25A.5 |
| 339 | E28 pilot | R1 mean slots from rank >160 among the final 160 | 1-12 | 6.545 |  | held | Review | abf022b / 25A.5 |
| 340 | E28 pilot | R3 share of queries with the reserve certified by B320 | .30-.90 | .555 |  | held | Review | abf022b / 25A.5 |
| 341 | E27 Gate D | S2 p50 per-miss coordinator CPU, ms | 8-22 | 138.8 |  | missed | Review | abf022b / 25A.6 |
| 342 | E27 Gate D | S4 judge device time 128/160, web trace | .78-.94 | .8385 |  | held | Review | abf022b / 25A.6 |
| 343 | E27 Gate D | S5 billed GPUs at 50 q/s, full transfer | 6-7 | none feasible within +3 |  | missed | Review | abf022b / 25A.6 |
| 344 | E27 Gate D | S6 fixed 46+7 q/s ratio vs Q+1/160, both views | 1.00-1.16 | 0 / 0 |  | missed | Review | abf022b / 25A.6 |
| 345 | E27 Gate D | S7 bill delta vs Q+1/160 at 50 q/s | -$302 to +$368 | no valid bill |  | missed | Review | abf022b / 25A.6 |
| 346 | E28 | R2 net solved vs plain 160, 1,600 training | -10 to +12 | +7 |  | held | Review | abf022b / 25A.6 |
| 347 | E28 | R4 recall@160 delta vs best cheap control, locked 400 | -.008 to +.010 | .0000 |  | held | Review | abf022b / 25A.6 |
| 348 | 25A live | L1 p99 / median client time at 2 misses/s, real 160 path, three runs | 1.2-6.0× | 4.53 / 3.21 / 3.23 |  | held | Review | abf022b / 25A.6 |
| 349 | 25A live | L2 share within 1 s at 5 misses/s, errors included | .85-1.00 | .000 (×3) |  | missed | Review | abf022b / 25A.6 |
| 350 | E31 | B01 R shard CPU per request, primary | 8.5-18.0 ms | 11.506 |  | held | Review | 003ed16 / 25B |
| 351 | E31 | B02 R 4-worker / 1-worker CPU per request | 0.92-1.40 | 1.215 |  | held | Review | 003ed16 / 25B |
| 352 | E31 | B03 R throughput 4 vs 1 worker | 1.65-3.85× | 1.946 |  | held | Review | 003ed16 / 25B |
| 353 | E31 | B04 R share with a no-floor retry | 0-3.0% | 0.5% |  | held | Review | 003ed16 / 25B |
| 354 | E31 | B05 S/R shard CPU | 0.76-0.99 | .841 |  | held | Review | 003ed16 / 25B |
| 355 | E31 | B06 U/R shard CPU | 0.60-0.93 | .712 |  | held | Review | 003ed16 / 25B |
| 356 | E31 | B07 U/S shard CPU | 0.73-1.00 | .847 |  | held | Review | 003ed16 / 25B |
| 357 | E31 | B08 U/R physical read bytes per request | 0.70-1.08 | 1.002 |  | held | Review | 003ed16 / 25B |
| 358 | E31 | B09 U/R service p99, 4 workers (median of rounds) | 0.65-1.12 | 1.072 |  | held | Review | 003ed16 / 25B |
| 359 | E31 | B10 U/R shard CPU, independent runner | 0.60-0.96 | .706 |  | held | Review | 003ed16 / 25B |
| 360 | E31 | B11 R joined work, g=1 | 9.0-18.5 core-s | 12.378 |  | held | Review | 003ed16 / 25B |
| 361 | E31 | B12 U joined work, g=1 | 7.0-14.5 core-s | 9.223 |  | held | Review | 003ed16 / 25B |
| 362 | E31 | B13 U/R joined work | 0.66-0.96 | .745 |  | held | Review | 003ed16 / 25B |
| 363 | E31 | B14 U 2,615 / 2,906 MiB read bytes per request | 0.97-1.35 | 1.055 |  | held | Review | 003ed16 / 25B |
| 364 | E31d | B15 smallest passing count, R, g=1, 60/s, healthy | 46-56 | 50 |  | held | Review | 003ed16 / 25B |
| 365 | E31d | B16 same for U, A-anchored | 46-56 | 48 |  | held | Review | 003ed16 / 25B |
| 366 | E32 | B17 share switched to Q, 46 hosts | 0.01-0.35 | .280 |  | held | Review | 003ed16 / 25B |
| 367 | E32 | B18 p99 / better matched control | 0.58-1.03 | .842 |  | held | Review | 003ed16 / 25B |
| 368 | E33 | B19 default Python p50 process CPU / p50 elapsed | 0.90-6.0 | 9.15 |  | missed | Review | 003ed16 / 25B |
| 369 | E33 | B20 single-thread Python p50 elapsed | 6-45 ms | 11.29 |  | held | Review | 003ed16 / 25B |
| 370 | E33 | B21 native p50 elapsed | 0.35-5.0 ms | 2.77 |  | held | Review | 003ed16 / 25B |
| 371 | E34 | G01 70 healthy: mean packed first-wave contacts - 35 | 0.10-3.50 | 6.171 |  | missed | Review | e1dad2c / 25C |
| 372 | E34 | G02 70 healthy: packed / spread contacts, same flow | 0.72-0.96 | 0.990 |  | missed | Review | e1dad2c / 25C |
| 373 | E34 | G03 92 healthy: mean packed contacts - 46 | 0.10-4.0 | 7.815 |  | missed | Review | e1dad2c / 25C |
| 374 | E34 | G04 70 primary loss: packed - C0 contacts | -1.0 to +4.0 | 4.986 |  | missed | Review | e1dad2c / 25C |
| 375 | E34 | T01 70 healthy: hottest-host utilization packed / C0 | 0.955-1.010 | 0.973 |  | held | Review | e1dad2c / 25C |
| 376 | E34 | T02 70 primary loss: the same ratio | 0.89-1.00 | 0.954 |  | held | Review | e1dad2c / 25C |
| 377 | E34 | T03 70 healthy: mean p99 packed / spread | 0.90-1.12 | 1.005 |  | held | Review | e1dad2c / 25C |
| 378 | E34 | T04 70 healthy: repair / first-wave contacts, packed | 0.35-0.90 | 0.595 |  | held | Review | e1dad2c / 25C |
| 379 | E38 | A01 serialized service / direct p99 at .85 offered load (median of 3) | 1.00-1.25 | 0.951 | below | missed | Review | 8a361e7 / 26A |
| 380 | E38 | A02 serialized service / direct CPU per request at .85 (median of 3) | 1.00-1.14 | 1.038 |  | held | Review | 8a361e7 / 26A |
| 381 | E38 | A03 two sibling workers / one, same core, hot compute throughput | 1.02-1.40 | 1.265 |  | held | Review | 8a361e7 / 26A |
| 382 | E38 | A04 physical MB/request, 4-worker U-Q+3 first wave (bench pass mean) | 3.15-4.80 | 3.83 |  | held | Review | 8a361e7 / 26A |
| 383 | E38 | A05 C0 46+7 Q+3 g=1, worst through-judge p99, five screening seeds | 320-900 ms | 493 ms |  | held | Review | 8a361e7 / 26A |
| 384 | E38 | A06 C0 46+8 Q+3 g=1, hottest first-bank host lost: passing seeds | 4-5 of 5 | 5 of 5 |  | held | Review | 8a361e7 / 26A |
| 385 | E39 | A07 14-way micro reach of H-only train positives from the best 8 seeds | .25-.70 | .336 |  | held | Review | 8a361e7 / 26A |
| 386 | E39 | A08 mean O(H u R) - O(R), training | .010-.090 | .067 |  | held | Review | 8a361e7 / 26A |
| 387 | E39 | A09 reduced local-neighbour pilot, MRR vs split R (400 train) | -.020 to +.008 | -.0028 |  | held | Review | 8a361e7 / 26A |
| 388 | E40 | A10 R-negative training queries rescuable by proposals | 2-45 of 1,600 | 44 |  | held | Review | 8a361e7 / 26A |
| 389 | E40 | A11 N - R net positive-bearing pools, training | -4 to +18 | +24 | above | missed | Review | 8a361e7 / 26A |
| 390 | E40 | A12 mean newly admitted off-domain hits in the final 160, training | 1-22 | 8.82 |  | held | Review | 8a361e7 / 26A |
| 391 | E40 | A13 N - R training MRR@10 | -.003 to +.009 | +.0061 |  | held | Review | 8a361e7 / 26A |
| 392 | E40 | A14 105M first-wave CPU with sidecar nomination / plain U-Q+3 | 1.005-1.15 | 1.020 |  | held | Review | 8a361e7 / 26A |
| 393 | E40 | A15 N - R full dev MRR@10 | -.002 to +.008 | +.0085 | above | missed | Review | 8a361e7 / 26A |
| 394 | E40 | A16 N - R DL19 nDCG@10 | -.010 to +.016 | +.0171 | above | missed | Review | 8a361e7 / 26A |
| 395 | E40 | A17 N - R DL20 nDCG@10 | -.011 to +.019 | +.0121 |  | held | Review | 8a361e7 / 26A |
| 396 | E40 | A18 N - C full dev MRR@10 | -.002 to +.003 | +.0001 |  | held | Review | 8a361e7 / 26A |
| 397 | E41 | 27A-F01 Dev parents with an E40 fallback on >=1 of 14 shards, archived trace | 1-4 | 1 |  | held | Review | 0bb4d12 / 27A |
| 398 | E41 | 27A-F02 Old fully certified dev N lists losing full certification under E41 | 0-3 | 1 |  | held | Review | 0bb4d12 / 27A |
| 399 | E42 | 27A-F03 E42 pilot Q+3 mean paired legacy-defer settled read MB/request, two rotations | -0.04 to 0.24 | 0.1211 |  | held | Review | 0bb4d12 / 27A |
| 400 | E42 | 27A-F04 E42 pilot Q median paired stream-normal/defer paid CPU ratio | 0.92-1.02 | 0.9827 |  | held | Review | 0bb4d12 / 27A |
| 401 | E42 | 27A-F05 E42 pilot Q+3 median paired stream-random/stream-normal physical read ratio | 0.94-1.04 | 1.0470 | above | missed | Review | 0bb4d12 / 27A |
| 402 | E42 | 27A-F06 Chosen stream/U Q+3 2906 MiB 700 median of five CPU ratios | 1-1.04 | 0.9976 | below | missed | Review | 0bb4d12 / 27A |
| 403 | E42 | 27A-F07 Same group median of five physical read ratios | 0.985-1.045 | 1.0040 |  | held | Review | 0bb4d12 / 27A |
| 404 | E42 | 27A-F08 Same group median of five service p99 ratios | 0.85-1.17 | 0.9323 |  | held | Review | 0bb4d12 / 27A |
| 405 | E42 | 27A-F09 Chosen stream/U Q 2906 MiB 700 median of five CPU ratios | 1-1.05 | 0.9974 | below | missed | Review | 0bb4d12 / 27A |
| 406 | E42 | 27A-F10 Same Q group median of five physical read ratios | 0.98-1.05 | 1.0085 |  | held | Review | 0bb4d12 / 27A |
| 407 | E42 | 27A-F11 Chosen stream/U Q+3 2000 confirmation mean of two read ratios | 0.98-1.06 | 1.0004 |  | held | Review | 0bb4d12 / 27A |
| 408 | E43 | 27A-F12 E43 exclusive W count among the original 107 | 25-66 | 25 |  | held | Review | 0bb4d12 / 27A |
| 409 | E43 | 27A-F13 E43 exclusive S count | 5-40 | 44 | above | missed | Review | 0bb4d12 / 27A |
| 410 | E43 | 27A-F14 E43 selected branch - C net positive-bearing queries on 1600 | -3 to 10 | 1 |  | held | Review | 0bb4d12 / 27A |
| 411 | E44 | 27A-F17 E44 Q+3 keyed probe median incremental read MB per nonempty contact | -0.1 to 3.8 | 0.9844 |  | held | Review | 0bb4d12 / 27A |
| 412 | E44 | 27A-F18 E44 Q keyed probe, same estimator | -0.1 to 3.3 | 0.7029 |  | held | Review | 0bb4d12 / 27A |
| 413 | E45 | 27A-F19 Runner B matched hot U-Q+3 h2 median four/spread throughput | 1.05-1.4 | 1.2922 |  | held | Review | 0bb4d12 / 27A |
| 414 | E44 | 27A-F20 Runner B delayed Q+3 eight-nominee completion median incremental MB per nonempty batch | -0.05 to 0.9 | 0.8463 |  | held | Review | 0bb4d12 / 27A |
| 415 | E43 | 27A-F21 T7 sum(overlap_oracle-overlap_R)/sum(len(H)-overlap_R) training | 0.35-0.9 | 0.9382 | above | missed | Review | 0bb4d12 / 27A |
| 416 | E45 | 27A-F22 E45 fixed-worker 46+8 loss-0 center matched g1=1 passing seeds of five | 0-4 | 5 | above | missed | Review | 0bb4d12 / 27A |
| 417 | E45 | 27A-F23 Same row through-judge p99 seed 45101 ms if stable | 320-1200 | 384.6 |  | held | Review | 0bb4d12 / 27A |
| 418 | E46 | 27A-F24 Cached C lexical-prefix 128 - C160 dev MRR@10 | -0.008 to -0.001 | -0.0040 |  | held | Review | 0bb4d12 / 27A |
| 419 | E48 | 27B-F01 E48 out-of-fold G(M), Q+3, training 1,600 | -0.06 to 0.15 | 0.0586 |  | held | Review | 5e69b62 / 27B |
| 420 | E48 | 27B-F02 E48 out-of-fold G(Witness) | 0.06-0.35 | 0.4506 | above | missed | Review | 5e69b62 / 27B |
| 421 | E48 | 27B-F03 E48 out-of-fold G(I) | 0.10-0.40 | 0.4738 | above | missed | Review | 5e69b62 / 27B |
| 422 | E48 | 27B-F04 G(I) - G(Witness) | -0.010 to 0.050 | 0.0232 |  | held | Review | 5e69b62 / 27B |
| 423 | E48 | 27B-F05 I - R global top-10 coverage, pooled | -0.010 to 0.035 | 0.0767 | above | missed | Review | 5e69b62 / 27B |
| 424 | E48 | 27B-F06 I - R local top-one coverage, pooled | -0.015 to 0.050 | 0.0797 | above | missed | Review | 5e69b62 / 27B |
| 425 | E48 | 27B-F07 All-range extractor fallbacks of 22,400 shard-queries | 0-30 | 0 |  | held | Review | 5e69b62 / 27B |
| 426 | E48 | 27B-F08 I - R net positive-bearing training queries after routed retrieval | 5 to 55 | 55 |  | held | Review | 5e69b62 / 27B |
| 427 | E48 | 27B-F09 Out-of-fold I - R MRR@10 | -0.002 to 0.014 | 0.0124 |  | held | Review | 5e69b62 / 27B |
| 428 | E48 | 27B-F12 Web shard local top-four coverage I - R, 256 queries | -0.030 to 0.060 | 0.0488 |  | held | Review | 5e69b62 / 27B |
| 429 | E49 | 27B-F13 Spread/C0 mean through-judge p99, 75 Q 46+9 lost 0, five center seeds | 0.97-1.10 | 0.9952 |  | held | Review | 5e69b62 / 27B |
| 430 | E49 | 27B-F14 Same treatment, passing integrated center cells of five | 3-5 | 5 |  | held | Review | 5e69b62 / 27B |
| 431 | E49 | 27B-F15 Same treatment, lost-0 guard successes of 205 | 180-205 | 205 |  | held | Review | 5e69b62 / 27B |
| 432 | E49 | 27B-F16 Combined stress 50 Q+3 46+10 loss 0 spread, center passes of five | 1-5 | 0 | below | missed | Review | 5e69b62 / 27B |
| 433 | E49 | 27B-F17 First passing billed judge count 9..12, standalone 70 misses/s no transfer | 10-11 | 10 |  | held | Review | 5e69b62 / 27B |
| 434 | E49 | 27B-F18 Highest passing healthy Q+3 rate 50..60 for 46+9, CPU-only diagnostic | 54-60 | 60 |  | held | Review | 5e69b62 / 27B |
| 435 | E51 | 27B-F25 Evidence-only singleton physical decimal kB per fetched page, 2,906 MiB | 4-180 | 3.327 | below | missed | Review | 5e69b62 / 27B |
| 436 | E52 | 27B-F26 R coverage of the pooled top-160 windows at m = 1 | 0.38-0.77 | 0.7093 |  | held | Review | 5e69b62 / 27B |
| 437 | E52 | 27B-F27 I - R coverage slope per decade of pages | -0.030 to 0.080 | 0.0163 |  | held | Review | 5e69b62 / 27B |
| 438 | E53 | 27C-F01 Stable five-fold training G(I3) | .440-.500 | .4744 |  | held | Review | 00e7740 / 27C |
| 439 | E53 | 27C-F02 Stable training G(I3) - G(W3) | +.012 to +.033 | +.0229 |  | held | Review | 00e7740 / 27C |
| 440 | E53 | 27C-F03 Stable I0 at Q, fraction of all H slots covered | .830-.870 | .8510 |  | held | Review | 00e7740 / 27C |
| 441 | E53 | 27C-F04 Training coverage, rescored I0 minus truncating stable I3 at Q | -.004 to +.004 | 0.0000 |  | held | Review | 00e7740 / 27C |
| 442 | E53 | 27C-F05 Training out-of-fold I3 - R3 MRR@10 | +.007 to +.017 | +.0124 |  | held | Review | 00e7740 / 27C |
| 443 | E53 | 27C-F06 Training out-of-fold I0 - R3 MRR@10 | -.004 to +.010 | +.0058 |  | held | Review | 00e7740 / 27C |
| 444 | E53 | 27C-F07 Stable I3 - W3 training MRR@10 | -.002 to +.004 | +.0019 |  | held | Review | 00e7740 / 27C |
| 445 | E54 | 27C-F08 A, optimized incremental route wall mean on 1,000, ms | .130-.350 | .1119 | below | missed | Review | 00e7740 / 27C |
| 446 | E54 | 27C-F09 A, I3/R3 paid CPU, median five pairs | .990-1.065 | 1.0141 |  | held | Review | 00e7740 / 27C |
| 447 | E54 | 27C-F10 A, I3/R3 read ratio, median five pairs | .970-1.075 | 1.0033 |  | held | Review | 00e7740 / 27C |
| 448 | E54 | 27C-F11 A, I3/R3 service p99 ratio, median five pairs | .90-1.15 | 1.0185 |  | held | Review | 00e7740 / 27C |
| 449 | E54 | 27C-F12 B, I0/R3 paid CPU, median five pairs | .68-.86 | .7228 |  | held | Review | 00e7740 / 27C |
| 450 | E54 | 27C-F13 B, I0/R3 read ratio, median five pairs | .73-.91 | .7718 |  | held | Review | 00e7740 / 27C |
| 451 | E54 | 27C-F14 B, I0/R3 service p99 ratio, median five pairs | .68-1.06 | .8153 |  | held | Review | 00e7740 / 27C |
| 452 | E54 | 27C-F15 B, I0/R0 paid CPU, two diagnostic measure pairs, mean | .99-1.11 | 1.0327 |  | held | Review | 00e7740 / 27C |
| 453 | E54 | 27C-F16 A, first 256 web top-1 coverage I3 - R3 | +.025 to +.110 | +.0742 |  | held | Review | 00e7740 / 27C |
| 454 | E54 | 27C-F17 B, first 256 web top-1 coverage I0 - R3 | -.035 to +.080 | +.0195 |  | held | Review | 00e7740 / 27C |
| 455 | E55 | 27C-F19 t2kval I0 - R3 MRR@10 | -.012 to +.019 | +.0132 |  | held | Review | 00e7740 / 27C |
| 456 | E55 | 27C-F25 dev I0 - R3 MRR@10 | -.004 to +.008 | +.0114 | above | missed | Review | 00e7740 / 27C |
| 457 | E55 | 27C-F26 DL19 I0 - R3 nDCG@10 | -.015 to +.020 | +.0203 | above | missed | Review | 00e7740 / 27C |
| 458 | E55 | 27C-F27 DL20 I0 - R3 nDCG@10 | -.019 to +.021 | +.0275 | above | missed | Review | 00e7740 / 27C |
| 459 | E55 | 27C-F28 dev I0 - R0 MRR@10 | +.007 to +.027 | +.0230 |  | held | Review | 00e7740 / 27C |
| 460 | E55 | 27C-F29 dev I0 - W0 MRR@10 | -.002 to +.004 | +.0020 |  | held | Review | 00e7740 / 27C |
| 461 | E56 | 27C-F30 58 Q+3 loss 0 spread at 6 GB/s, seeds with a positive late-parent bound | 4-5 of 5 | 5 |  | held | Review | 00e7740 / 27C |
| 462 | E56 | 27C-F31 75 Q loss 0 spread at 6 GB/s, seeds whose certificate rules out <= 1 s p99 | 0-3 of 5 | 0 |  | held | Review | 00e7740 / 27C |
| 463 | E56 | 27C-F32 50 Q+3 C0 healthy at 6 GB/s, seeds whose certificate rules out <= 1 s p99 | 0 of 5 | 0 |  | held | Review | 00e7740 / 27C |
| 464 | E56 | 27C-F33 FIFO sensitivity, median disk-only p99 at 75 Q spread loss 0, s | .30-8.00 | 2.90 |  | held | Review | 00e7740 / 27C |
| 465 | E57 | 27C-F34 I0 first-wave served MB estimate, R3 x primary direct ratio | 2.83-3.55 | 3.002 |  | held | Review | 00e7740 / 27C |
| 466 | E57 | 27C-F35 Optional 50 q/s screen for I0, historical healthy C0 46+8, center seeds passing | 4-5 of 5 | 5 |  | held | Review | 00e7740 / 27C |
| 467 | E57 | 27C-F36 Optional 58 q/s screen for I0, historical C0 46+8 lost 0, center seeds passing | 3-5 of 5 | 5 |  | held | Review | 00e7740 / 27C |
| 468 | E58 | 28A-F01 measure.paid, ratio | 0.68 to 0.84 | 0.725305 |  | held | Ours | 3b91c8f / 28A |
| 469 | E58 | 28A-F02 measure.read, ratio | 0.7 to 0.87 | 0.787004 |  | held | Ours | 3b91c8f / 28A |
| 470 | E58 | 28A-F03 measure.p99, ratio | 0.62 to 1.08 | 0.82966 |  | held | Ours | 3b91c8f / 28A |
| 471 | E58 | 28A-F04 load.paid, ratio | 0.68 to 0.85 | 0.731418 |  | held | Ours | 3b91c8f / 28A |
| 472 | E58 | 28A-F05 load.read, ratio | 0.7 to 0.89 | 0.769041 |  | held | Ours | 3b91c8f / 28A |
| 473 | E58 | 28A-F06 load.p99, ratio | 0.6 to 1.12 | 0.848457 |  | held | Ours | 3b91c8f / 28A |
| 474 | E58 | 28A-F07 measure.I0_MB, MB/request | 2.7 to 3.38 | 3.083567 |  | held | Ours | 3b91c8f / 28A |
| 475 | E58 | 28A-F08 measure.R3_MB, MB/request | 3.45 to 4.28 | 3.812561 |  | held | Ours | 3b91c8f / 28A |
| 476 | E58 | 28A-F09 measure.I0_retries, requests per 1000 | 0 to 2 | 0 |  | held | Ours | 3b91c8f / 28A |
| 477 | E58 | 28A-F10 measure.I0_fallback, requests per 1000 | 0 to 4 | 0 |  | held | Ours | 3b91c8f / 28A |
| 478 | E58 | 28A-F11 correctness.mismatches, replies | 0 to 0 | 0 |  | held | Ours | 3b91c8f / 28A |
| 479 | E59 | 28A-F12 measure.probe_delta, I0 minus R3 contact fraction | -0.12 to 0.1 | -0.005 |  | held | Ours | 3b91c8f / 28A |
| 480 | E59 | 28A-F13 load.probe_delta, I0 minus R3 contact fraction | -0.12 to 0.1 | -0.004 |  | held | Ours | 3b91c8f / 28A |
| 481 | E59 | 28A-F14 measure.I0.probe_MB, modeled MB per probe parent | 0.1 to 0.6 | 0.483577 |  | held | Ours | 3b91c8f / 28A |
| 482 | E60 | 28A-F15 disk.50.I0.worst, GB/s upper tick | 3.7 to 4.85 | 4.178488 |  | held | Ours | 3b91c8f / 28A |
| 483 | E60 | 28A-F16 disk.58.I0.worst, GB/s upper tick | 4.25 to 5.55 | 4.836086 |  | held | Ours | 3b91c8f / 28A |
| 484 | E60 | 28A-F17 disk.58.R3.worst, GB/s upper tick | 5.45 to 6.85 | 5.98671 |  | held | Ours | 3b91c8f / 28A |
| 485 | E60 | 28A-F18 band.50.historical.down.healthy.passed, cells | 205 to 205 | 205 |  | held | Ours | 3b91c8f / 28A |
| 486 | E60 | 28A-F19 band.58.historical.down.lost0.passed, cells | 185 to 205 | 205 |  | held | Ours | 3b91c8f / 28A |
| 487 | E60 | 28A-F20 band.58.matched.down.lost23.max_judge_ms, ms | 180 to 253 | 211.56255 |  | held | Ours | 3b91c8f / 28A |
| 488 | E60 | 28A-F21 band.58.historical.all.healthy.max_p99_ms, ms | 230 to 520 | 317.701951 |  | held | Ours | 3b91c8f / 28A |
| 489 | E61 | 28A-F22 e61.dl21.I0_R3, nDCG@10 | -0.008 to 0.03 | -0.014146 | below | missed | Ours | 3b91c8f + 2f9290f / 44d5bf6 |
| 490 | E61 | 28A-F23 e61.dl22.I0_R3, nDCG@10 | -0.012 to 0.04 | 0.013726 |  | held | Ours | 3b91c8f + 2f9290f / 44d5bf6 |
| 491 | E61 | 28B-F01 repair.I0.contacts_mean, nonempty contacts per query of 14 (diagnostic) | 5 to 13.5 | 12.883721 |  | held | Ours | 2f9290f / 44d5bf6 |
| 492 | E61 | 28B-F02 repair.R3.contacts_mean, nonempty contacts per query of 14 (diagnostic) | 5 to 13.5 | 12.821705 |  | held | Ours | 2f9290f / 44d5bf6 |
| 493 | E61 | 28B-F03 repair.reconstruction_mismatches, ordered heads across 258 arm-query cases | 0 to 0 | 0 |  | held | Ours | 2f9290f / 44d5bf6 |
| 494 | E62 | E62-F01 R3.saved_fraction, fraction of 20640 document rows | 0.02 to 0.3 | 0.109593 |  | held | Ours | 44d5bf6 / 28B |
| 495 | E62 | E62-F02 I0.saved_fraction, fraction of 20640 document rows | 0.02 to 0.3 | 0.111822 |  | held | Ours | 44d5bf6 / 28B |
| 496 | E62 | E62-F03 R3.order_changes, queries of 129 | 1 to 45 | 14 |  | held | Ours | 44d5bf6 / 28B |
| 497 | E62 | E62-F04 I0.order_changes, queries of 129 | 1 to 45 | 12 |  | held | Ours | 44d5bf6 / 28B |
| 498 | E62 | E62-F05 R3.max_spread, absolute logit | 0 to 0.00005 | 0.000005 |  | held | Ours | 44d5bf6 / 28B |
| 499 | E63 | 28C-F01 train.eligible_fraction, eligible proposals / 22,400 | 0.55 to 1 | 0.99987 |  | held | Review | 4c65cb8 / 28C |
| 500 | E63 | 28C-F02 train.new_reachable, queries | 4 to 65 | 9 |  | held | Review | 4c65cb8 / 28C |
| 501 | E63 | 28C-F03 train.A_minus_B_hits, net positive-bearing queries | -40 to 16 | -16 |  | held | Review | 4c65cb8 / 28C |
| 502 | E63 | 28C-F04 train.lexical_top10_changes, queries | 40 to 1050 | 354 |  | held | Review | 4c65cb8 / 28C |
| 503 | E63 | 28C-F05 train.A_minus_B_mrr, MRR@10 | -0.016 to 0.006 | -0.00519 |  | held | Review | 4c65cb8 / 28C |
| 504 | E63 | 28C-F06 train.M_swap_fraction, accepted / eligible | 0.02 to 0.55 | 0.05014 |  | held | Review | 4c65cb8 / 28C |
| 505 | E63 | 28C-F07 train.M_minus_B_hits, net positive-bearing queries | -7 to 20 | 0 |  | held | Review | 4c65cb8 / 28C |
| 506 | E63 | 28C-F08 train.M_minus_B_mrr, MRR@10 | -0.003 to 0.006 | +0.00053 |  | held | Review | 4c65cb8 / 28C |
| 507 | E63 | 28C-F09 train.M_minus_L_mrr, MRR@10 | -0.0025 to 0.003 | +0.00117 |  | held | Review | 4c65cb8 / 28C |
| 508 | E63 | 28C-F10 train.M_minus_A_mrr, MRR@10 | -0.003 to 0.014 | +0.00572 |  | held | Review | 4c65cb8 / 28C |
| 509 | E65 | D01 audit.semantic_mismatches | 0 to 0 | 0 |  | held | Review | 1271586 / 28D |
| 510 | E65 | D02 measure.B.absolute_MB | 2.9 to 5.3 | 3.86117 |  | held | Review | 1271586 / 28D |
| 511 | E65 | D03 measure.C.read | 0.68 to 1.02 | 0.98038 |  | held | Review | 1271586 / 28D |
| 512 | E65 | D04 measure.R.read | 0.45 to 0.99 | 0.87193 |  | held | Review | 1271586 / 28D |
| 513 | E65 | D05 measure.R.p99 | 0.9 to 2.2 | 2.03804 |  | held | Review | 1271586 / 28D |
| 514 | E65 | D06 measure.D.cpu | 0.67 to 0.98 | 0.80476 |  | held | Review | 1271586 / 28D |
| 515 | E65 | D07 measure.D.read | 0.62 to 0.98 | 0.91810 |  | held | Review | 1271586 / 28D |
| 516 | E65 | D08 measure.F.read | 0.5 to 0.9 | 0.76387 |  | held | Review | 1271586 / 28D |
| 517 | E66 | D16 capacity.primary.break_even_MB | 1.85 to 2.7 | 2.37698 |  | held | Review | 1271586 / 28D |
| 518 | E66 | D17 capacity.milestone.break_even_MB | 2.45 to 3.35 | 3.09784 |  | held | Review | 1271586 / 28D |
| 519 | E66 | D18 capacity.primary.B58_worst | 8.0 to 11.5 | 9.98872 |  | held | Review | 1271586 / 28D |
| 520 | E67 | E67-F01 synthetic.mismatches | 0 to 0 | 0 |  | held | Review | 34cff13 / 28D |
| 521 | E67 | E67-F02 X.best_minus_B_mrr | 0.001 to 0.04 | 0.00586 |  | held | Review | 34cff13 / 28D |
| 522 | E67 | E67-F03 X.uniform_minus_B_mrr | -0.012 to 0.002 | -0.00277 |  | held | Review | 34cff13 / 28D |
| 523 | E67 | E67-F07 X.share_of_oracle_gain_from_B_positive | 0.2 to 1.0 | 0.50326 |  | held | Review | 34cff13 / 28D |
| 524 | E67 | E67-F04 T1.additional_positive_bearing | 3 to 60 | 13 |  | held | Review | 34cff13 / 28D |
| 525 | E67 | E67-F05 Tall.best_minus_B_mrr | 0.002 to 0.065 | 0.00794 |  | held | Review | 34cff13 / 905591f |
| 526 | E67 | E67-F06 Tall.uniform_minus_B_mrr | -0.012 to 0.004 | -0.00137 |  | held | Review | 34cff13 / 905591f |
| 527 | E67 | E67-F08 Tall.queries_oracle_beats_B | 10 to 350 | 49 |  | held | Review | 34cff13 / 905591f |
| 528 | E67 | E67-F09 new_judged_pairs (both families) | 0 to 60,000 | 4,992 |  | held | Review | 34cff13 / 905591f |
| 529 | E67 | E67-F10 Tall.reference_histogram_differences | 0 to 0 | 0 |  | held | Review | 34cff13 / 905591f |
| 530 | E67 | T11 tall.share_one | 0.25 to 1.0 | 0.767 |  | held | Review | baf95da / 02003f8 |
| 531 | E68 pilot | N02 avoidable_fraction | 0.05 to 0.40 | 0.1789 |  | held | Review | baf95da / a959297 |
| 532 | E68 pilot | N03 near_fraction (F non-initial refills) | 0.30 to 0.98 | undefined (0 refills) | below | missed | Review | baf95da / a959297 |
| 533 | E68 pilot | N04 requests_with_near | 0.10 to 0.85 | 0 | below | missed | Review | baf95da / a959297 |
| 534 | E68 pilot | N05 semantic_mismatches | 0 to 0 | 0 |  | held | Review | baf95da / a959297 |
| 535 | E68 job 3 | N09 screen.lazy.measure.read_over_parent (Ld/D) | 0.80 to 1.01 | 0.9585 |  | held | Review | baf95da / eeb199c |
| 536 | E68 job 3 | N10 screen.lazy.load.p99_over_parent | 0.85 to 1.35 | 0.9610 |  | held | Review | baf95da / eeb199c |
| 537 | E68 job 3 | N11 screen.lazy.load.paid_over_parent | 0.85 to 1.15 | 0.9942 |  | held | Review | baf95da / eeb199c |
| 538 | E68 job 3 | N12 screen.max_reply_mismatches | 0 to 0 | 0 |  | held | Review | baf95da / eeb199c |
| 539 | 28E coverage | N15 confirmed_D.band58.worst_total_s | 0.32 to 0.98 | 0.494 |  | held | Review | baf95da / 28E |
| 540 | 28E coverage | N16 confirmed_D.band58.worst_judge_s | 0.16 to 0.2499 | 0.218 |  | held | Review | baf95da / 28E |
| 541 | E69 job 4 | S01 calibration.max_direct_leaf_rel_error | 0 to 0.05 | 0.002472 |  | held | Review | cb99cb9 / 28G |
| 542 | E69 job 4 | S02 calibration.max_mmap_leaf_guest_rel_error | 0 to 0.1 | 0.0002441 |  | held | Review | cb99cb9 / 28G |
| 543 | E69 job 4 | S03 accounting.max_integrity_faults | 0 to 0 | 0 |  | held | Review | cb99cb9 / 28G |
| 544 | E69 job 4 | S04 accounting.plain_legacy_over_leaf | 0.95 to 1.05 | 1 |  | held | Review | cb99cb9 / 28G |
| 545 | E69 job 4 | S06 reference.d128_worst_leaf_MB | 3 to 4.6 | 3.6 |  | held | Review | cb99cb9 / 28G |
| 546 | E69 job 4 | S07 reference.d128_worst_paid_over_B | 0.7 to 0.9 | 0.7519 |  | held | Review | cb99cb9 / 28G |
| 547 | E69 job 4 | S08 treatment.d32_read_over_d128 | 0.68 to 0.98 | 0.7663 |  | held | Review | cb99cb9 / 28G |
| 548 | E69 job 4 | S09 treatment.d32_p99_over_d128 | 0.95 to 1.7 | 0.7922 | below | missed | Review | cb99cb9 / 28G |
| 549 | E69 job 4 | S10 treatment.d32_paid_over_d128 | 0.94 to 1.15 | 0.9535 |  | held | Review | cb99cb9 / 28G |
| 550 | E69 job 4 | S11 treatment.d64_read_over_d128 | 0.78 to 1.02 | 0.8691 |  | held | Review | cb99cb9 / 28G |
| 551 | E69 job 4 | S12 memory.d128_low_over_high | 1 to 1.2 | 1.071 |  | held | Review | cb99cb9 / 28G |
| 552 | E69 job 4 | S13 memory.d32_low_over_high | 1 to 1.25 | 1.076 |  | held | Review | cb99cb9 / 28G |
| 553 | E69 job 4 | S14 treatment.d32_worst_leaf_MB | 2.55 to 3.95 | 2.937 |  | held | Review | cb99cb9 / 28G |
| 554 | E69 job 4 | S16 treatment.d32_static75 | 0 to 0 | 1 | above | missed | Review | cb99cb9 / 28G |
| 555 | E69 job 4 | S17 treatment.d32_static100 | 0 to 0 | 0 |  | held | Review | cb99cb9 / 28G |
| 556 | E70 | Q01 quality.reference_differences | 0 to 0 | 0 |  | held | Review | cb99cb9 / 28G |
| 557 | E70 | Q02 quality.share_displaced | 0.005 to 0.25 | 0.0263 |  | held | Review | cb99cb9 / 28G |
| 558 | E70 | Q03 quality.changed_global_local | 5 to 220 | 25 |  | held | Review | cb99cb9 / 28G |
| 559 | E70 | Q04 quality.global_minus_J | -0.003 to 0.0025 | 0.0001771 |  | held | Review | cb99cb9 / 28G |
| 560 | E70 | Q05 quality.global_minus_Local | -0.0015 to 0.0015 | 1.116e-05 |  | held | Review | cb99cb9 / 28G |
| 561 | E70 | Q06 quality.global_minus_Rank | -0.003 to 0.0025 | -0.001573 |  | held | Review | cb99cb9 / 28G |
| 562 | E70 | Q07 quality.wins_global_J | 1 to 45 | 12 |  | held | Review | cb99cb9 / 28G |
| 563 | E71 | H01 grid.static_highest_q | 80 to 85 | 85 |  | held | Review | 0edf3f9 / 28I |
| 564 | E71 | H02 grid.screen_highest_q | 75 to 80 | 80 |  | held | Review | 0edf3f9 / 28I |
| 565 | E71 | H03 grid.q80_50_12.worst_gbps | 5.7 to 6.1 | 5.924 |  | held | Review | 0edf3f9 / 28I |
| 566 | E71 | H04 grid.q80_52_10.judge_pass | 0 to 0 | 1 | above | missed | Review | 0edf3f9 / 28I |
| 567 | E72 | H05 bound.ref_errors | 0 to 0 | 0 |  | held | Review | 0edf3f9 / 28I |
| 568 | E72 | H06 bound.primary.max_levels | 3 to 28 | 14 |  | held | Review | 0edf3f9 / 28I |
| 569 | E72 | H07 bound.primary.median_gain_parents | 1 to 350 | 153 |  | held | Review | 0edf3f9 / 28I |
| 570 | E72 | H08 bound.primary.excluding_seeds | 0 to 1 | 0 |  | held | Review | 0edf3f9 / 28I |
| 571 | E72 | H09 bound.primary.longest_s | 1 to 300 | 41.01 |  | held | Review | 0edf3f9 / 28I |
| 572 | E72 | H10 bound.control100.excluding_seeds | 5 to 5 | 5 |  | held | Review | 0edf3f9 / 28I |
| 573 | E73 | H11 coupled.regression_errors | 0 to 0 | 0 |  | held | Review | 0edf3f9 / 28I |
| 574 | E73 | H12 coupled.primary.median_p99_s | 0.55 to 2.5 | 4.602 | above | missed | Review | 0edf3f9 / 28I |
| 575 | E73 | H13 coupled.primary.median_delta_s | 0.03 to 1.5 | 3.91 | above | missed | Review | 0edf3f9 / 28I |
| 576 | E73 | H14 coupled.primary.max_judge_s | 0.12 to 0.4 | 0.5423 | above | missed | Review | 0edf3f9 / 28I |
| 577 | E73 | H15 coupled.primary.failed_seeds | 0 to 3 | 5 | above | missed | Review | 0edf3f9 / 28I |
| 578 | E73 | H16 coupled.orig50.screen_worst_s | 0.25 to 0.9 | 1.743 | above | missed | Review | 0edf3f9 / 28I |
| 579 | E73 | H17 coupled.orig50.screen_pass | 1 to 1 | 0 | below | missed | Review | 0edf3f9 / 28I |
| 580 | E73 | H18 coupled.primary.positive_corr_delta_s | -0.05 to 0.55 | 0.1349 |  | held | Review | 0edf3f9 / 28I |
| 581 | E73 | H19 coupled.primary.random_ev_delta_s | -0.15 to 0.15 | -0.0009992 |  | held | Review | 0edf3f9 / 28I |
| 582 | E73 | H20 coupled.primary.at4500_failed | 5 to 5 | 5 |  | held | Review | 0edf3f9 / 28I |
| 583 | E74 | J01 fifo.d32_50.pass_cells | 60 to 120 | 94 |  | held | Review | 3b01843 / 28K |
| 584 | E74 | J02 fifo.d32_50.worst_total_s | 0.48 to 1.4 | 0.677559 |  | held | Review | 3b01843 / 28K |
| 585 | E74 | J03 fifo.d32_50.worst_judge_s | 0.16 to 0.36 | 0.268419 |  | held | Review | 3b01843 / 28K |
| 586 | E74 | J04 fifo.a1_58.upper_fail_count | 4 to 5 | 5 |  | held | Review | 3b01843 / 28K |
| 587 | E74 | J05 fifo.a1_60.upper_fail_count | 4 to 5 | 5 |  | held | Review | 3b01843 / 28K |
| 588 | E74 | J06 m0.f_overtaken_fraction | 0.35 to 1 | 1 |  | held | Review | 3b01843 / 28K |
| 589 | E75 | J07 gate.a1_46.pair_ms | 24 to 32 | 27.2221 |  | held | Review | 3b01843 / 28K |
| 590 | E75 | J08 gate.a1_46.adjacent_ms | 0.05 to 4 | 1.23927 |  | held | Review | 3b01843 / 28K |
| 591 | E75 | J09 gate.oracle_disagreements | 0 to 0 | 0 |  | held | Review | 3b01843 / 28K |
| 592 | E75 | J10 gate.prefix_causality_errors | 0 to 0 | 0 |  | held | Review | 3b01843 / 28K |
| 593 | E76 | J11 replay.native_max_abs_s | 0 to 1e-08 | 0 |  | held | Review | 3b01843 / 28K |
| 594 | E76 | J12 m0.s_over_f | 0.23 to 0.78 | 0.458841 |  | held | Review | 3b01843 / 28K |
| 595 | E76 | J13 m0.t_over_s | 0.9 to 1.16 | 0.9944 |  | held | Review | 3b01843 / 28K |
| 596 | E76 | J14 m0.t_over_k | 0.9 to 1.14 | 1 |  | held | Review | 3b01843 / 28K |
| 597 | E76 | J15 m0.t_total_s | 0.3 to 1.1 | 0.765023 |  | held | Review | 3b01843 / 28K |
| 598 | E76 | J16 m0.t_judge_s | 0.12 to 0.29 | 0.101753 |  | missed | Review | 3b01843 / 28K |
| 599 | E76 | J17 m0.t_specific_pass | 0 to 0 | 0 |  | held | Review | 3b01843 / 28K |
| 600 | E76 | J18 m1.t_over_f | 0.32 to 1.05 | 0.61222 |  | held | Review | 3b01843 / 28K |
| 601 | E76 | J19 m3.t_over_f | 0.25 to 0.95 | 0.531274 |  | held | Review | 3b01843 / 28K |
| 602 | E76 | J20 m4.t_over_f | 0.18 to 0.9 | 0.505326 |  | held | Review | 3b01843 / 28K |
| 603 | E76 | J21 screen.d32_50_46_8.any_pass | 1 to 1 | 1 |  | held | Review | 3b01843 / 28K |
| 604 | E76 | J22 confirm.d32_50.first_sealed_pass | 1 to 1 | 1 |  | held | Review | 3b01843 / 28K |
| 605 | E76 | J23 confirm.a1_50.first_sealed_pass | 1 to 1 | 1 |  | held | Review | 3b01843 / 28K |
| 606 | E76 | J24 confirm.d32_above50.first_sealed_pass | 0 to 0 | 1 |  | missed | Review | 3b01843 / 28K |
| 607 | E77 | J25 live.reply_errors | 0 to 0 | 0 |  | held | Review | 3b01843 / 28K |
| 608 | E77 | J26 live.dispatch_early_count | 0 to 0 | 0 |  | held | Review | 3b01843 / 28K |
| 609 | E77 | J27 live.t_overshoot_p99_ms | 0.01 to 8 | 2.44696 |  | held | Review | 3b01843 / 28K |
| 610 | E77 | J28 live.core_raw_ns | 1 to 250 | 3.4579 |  | held | Review | 3b01843 / 28K |
| 611 | E77 | J29 live.silent_fault_successes | 0 to 0 | 0 |  | held | Review | 3b01843 / 28K |
| 612 | E76 | J30 stress.m0_scv7_over4 | 1.08 to 4.5 | 1.4262 |  | held | Review | 3b01843 / 28K |
| 613 | E78 | L01 busy.D32_50.worst_mean_ms | 0.03 to 1.6 | 0.813424 |  | held | Review | fec7251 / 28L |
| 614 | E78 | L02 busy.A1_50.worst_mean_ms | 0.03 to 1.6 | 0.818464 |  | held | Review | fec7251 / 28L |
| 615 | E78 | L03 busy.D32_70.worst_mean_ms | 0.03 to 1.6 | 0.780031 |  | held | Review | fec7251 / 28L |
| 616 | E78 | L04 panel.D32_50.total_ratio | 1 to 1.65 | 1.1285 |  | held | Review | fec7251 / 28L |
| 617 | E78 | L05 panel.A1_50.total_ratio | 1 to 2.3 | 1.3907 |  | held | Review | fec7251 / 28L |
| 618 | E78 | L06 panel.D32_70.total_ratio | 1 to 2.6 | 1.4573 |  | held | Review | fec7251 / 28L |
| 619 | E78 | L07 panel.D32_50.ack_pass_cells | 76 to 80 | 80 |  | held | Review | fec7251 / 28L |
| 620 | E78 | L08 panel.A1_50.ack_pass_cells | 35 to 80 | 48 |  | held | Review | fec7251 / 28L |
| 621 | E78 | L09 panel.D32_70.ack_pass_cells | 30 to 80 | 56 |  | held | Review | fec7251 / 28L |
| 622 | E78 | L10 band.D32_50.pass | 1 to 1 | 1 |  | held | Review | fec7251 / 28L |
| 623 | E79 | P01 gate.reference_errors (validation) | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 624 | E79 | P02 gate.bracket_errors (validation) | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 625 | E79 | P03 pilot.D50.v_pass | 80 to 80 | 80 |  | held | Review | ef52ddd / 29 |
| 626 | E79 | P04 pilot.A50.v_pass | 74 to 80 | 80 |  | held | Review | ef52ddd / 29 |
| 627 | E79 | P05 pilot.D70.v_pass | 72 to 80 | 80 |  | held | Review | ef52ddd / 29 |
| 628 | E79 | P06 pilot.A50.v_over_a | 0.53 to 0.86 | 0.719739 |  | held | Review | ef52ddd / 29 |
| 629 | E79 | P07 pilot.D70.v_over_a | 0.52 to 0.88 | 0.687672 |  | held | Review | ef52ddd / 29 |
| 630 | E79 | P08 pilot.A50.v_over_c | 0.89 to 1.14 | 0.957904 |  | held | Review | ef52ddd / 29 |
| 631 | E79 | P09 pilot.A50.v_over_w | 0.72 to 1.08 | 0.920547 |  | held | Review | ef52ddd / 29 |
| 632 | E79 | P10 pilot.A50.v_specific | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 633 | E80 | P11 live.real_reply_errors (validation) | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 634 | E80 | P12 live.D50.v_mean_b_ms | 0.12 to 1.85 | 1.1638 |  | held | Review | ef52ddd / 29 |
| 635 | E80 | P13 live.D70.v_overshoot_p99_ms | 0.01 to 3.5 | 0.715672 |  | held | Review | ef52ddd / 29 |
| 636 | E80 | P14 live.silent_faults (validation) | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 637 | E81 | P15 geometry.valid_states | 149 to 149 | 149 |  | held | Review | ef52ddd / 29 |
| 638 | E81 | P16 geometry.max_window_excess_calls (validation) | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 639 | E81 | P17 geometry.H52.gap_ms | 9.44 to 9.5 | 9.46367 |  | held | Review | ef52ddd / 29 |
| 640 | E81 | P18 geometry.H46.gap_ms | 13.07 to 13.15 | 13.1024 |  | held | Review | ef52ddd / 29 |
| 641 | E81 | P19 geometry.H52.healthy_contact_ratio (analytical) | 1.99 to 2.01 | 2 |  | held | Review | ef52ddd / 29 |
| 642 | E82 | P20 wire.D50.c0.mean_b_ms | 0.1 to 2.8 | 1.1557 |  | held | Review | ef52ddd / 29 |
| 643 | E82 | P21 wire.D75.quota.mean_b_ms | 0.15 to 3.5 | 1.14827 |  | held | Review | ef52ddd / 29 |
| 644 | E82 | P22 wire.D75.quota.mean_bytes (analytical) | 80000 to 92000 | 83312 |  | held | Review | ef52ddd / 29 |
| 645 | E82 | P23 wire.D75.quota.max_mean_excess_ms | 0 to 0.45 | 0.00131878 |  | held | Review | ef52ddd / 29 |
| 646 | E82 | P24 wire.logical_errors (validation) | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 647 | E81/E83 | P25 order.D75.quota_over_spread | 0.82 to 1.16 | 0.910637 |  | held | Review | ef52ddd / 29 |
| 648 | E81/E83 | P26 order.D75.quota_over_shuffle | 0.93 to 1.07 | 0.998732 |  | held | Review | ef52ddd / 29 |
| 649 | E81/E83 | P27 order.D75.specific_pilot | 0 to 0 | 0 |  | held | Review | ef52ddd / 29 |
| 650 | E83 | P28 screen.D50.c0_successes | 78 to 80 | 80 |  | held | Review | ef52ddd / 29 |
| 651 | E83 | P29 screen.A50.c0_successes | 60 to 80 | 80 |  | held | Review | ef52ddd / 29 |
| 652 | E83 | P30 screen.D70.c0_successes | 55 to 80 | 80 |  | held | Review | ef52ddd / 29 |
| 653 | E83 | P31 screen.D75.quota_upper_p99_s | 0.56 to 1.3 | 0.671047 |  | held | Review | ef52ddd / 29 |
| 654 | E83 | P32 band.D50.primary_pass | 1 to 1 | 1 |  | held | Review | ef52ddd / 29 |
| 655 | E83 | P33 band.A50.primary_pass | 1 to 1 | 1 |  | held | Review | ef52ddd / 29 |
| 656 | E83 | P34 band.D70.primary_pass | 1 to 1 | 1 |  | held | Review | ef52ddd / 29 |
| 657 | E84 | P36 stress.D50.disk45_successes | 0 to 2 | 0 |  | held | Review | ef52ddd / 29 |
| 658 | E84 | P37 stress.D50.cache30_successes | 3 to 5 | 5 |  | held | Review | ef52ddd / 29 |
| 659 | E84 | P38 stress.D50.ack3_successes | 0 to 3 | 5 |  | missed | Review | ef52ddd / 29 |

\* The review set the size intervals before the sizes were measured; the sizes were measured before E13.md was committed, in the same commit.

**Totals of evaluated predictions: 659, of which 527 held and 132 missed.** Rows 623–659 are round 29 (P01–P38, registered at ef52ddd before any new measured output, category Review; validation and analytical IDs labelled): 36 held, 1 missed; misses: P38 (5 vs 0–3). Untriggered (a band or panel that was never run): P35. Rows 613–622 are 28L (L01–L12, registered at fec7251 before any E78 capture, category Review): 10 held, 0 missed; misses: none. Untriggered (band not run because its screen failed): L11, L12. J27 (row 609) is interval-certified by the 28L removal bound (docs/CORRECTIONS-28L.md); its row is unchanged and no row was added for the proof. Rows 583–612 are 28J/28K (J01–J30, registered at 3b01843 before any E74–E77 endpoint, category Review): 28 held, 2 missed; misses: J16 (0.101753 vs 0.12–0.29), J24 (1 vs 0–0). Unscored (untriggered or without their full denominator): none. Rows 563–582 are 28H/28I (H01–H20, registered at 0edf3f9 before any E71 grid, E72 or E73 real-trace output, category Review): 13 held, 7 missed. H04 missed (the judge guard at 80 q/s passes with 10 judges); H12–H17 missed adversely: the coupled CPU + disk queue is far worse than forecast (75 q/s primary median p99 4.60 s, judge .54 s, all five seeds failing; the original 50 q/s screen fails 120 of 120 cells, worst 1.74 s). None was blocked or untriggered. Rows 541–562 are 28F/28G (S01–S17 and Q01–Q07, registered at cb99cb9 before job 4 and before any E70 output, category Review): 20 held, 2 missed, both favourably (S09 below: the 32 KiB readahead lowered client p99 more than forecast; S16 above: 75 q/s fits the static disk check on the 32 KiB input, forecast not to). S05 (stacked topology) and S15 (native fallback) were not triggered. Rows 535–540 are the 28E job-3 screen (N09–N12: Ld against D and reply equality) and the coverage extension (N15, N16: worst integrated and judge p99 over the 20 mandatory states at 58 q/s on 46+8), all held. N13 and N14 (job-4 confirmation) were not triggered. Rows 525–534 are 28E day 1: the five remaining E67 Tall forecasts (registered at 34cff13) and T11 (registered at baf95da before any Tall statistic), all held (T11's separate claim rule failed: share .767, bootstrap p5 .601 < .75); and the E68 pilot (N02–N05, registered at baf95da before the pilot): N02 and N05 held, N03 and N04 missed below (F made no non-initial refill on the v1 shards, so the near fraction is undefined and is counted as a miss). N06–N08 (the W screen) were not triggered (early refill ineligible). Rows 509–524 are 28D day 1 (D01–D08, D16–D18 registered at 1271586 and E67-F01–F03, F07 at 34cff13, all before their measurements, category Review): all 16 held (row 524, E67-F04, is the T1 panel run under amendment E67-A1). D09–D15 (the P arm) were blocked at registration; E67-F05, F06 and F08–F10 (Tall) were not triggered on day 1. Rows 499–508 are 28C (F01–F10 quoted from the 28C directive, registered at 4c65cb8 before any 28C measurement, category Review): all 10 held. F11–F17 were not triggered (Decision B failed on M − B +.00053 < +.0010, so the 400 and E64 stayed closed) and are not counted. Rows 489–493 resolve the two blocked 28A transfer predictions once and add three 28B repair predictions. Four held. DL21 missed below its interval. Rows 494–498 cover the separate E62 score reuse test. All five forecasts held, including the predicted changes to top-ten order that disqualify reuse. [28B decisions](DECISION-REPORT-28B.md).

Rows 468–488 cover 28A at 3b91c8f. 21 held and 0 missed. F22 and F23 were blocked at the 28A close and excluded from that subtotal. The owner extended the local replay and reporting window after an interruption. The original gates and intervals stand.

Rows 438-467 are 27C (F01-F36 quoted from the 27C directive, registered at 00e7740 before any 27C endpoint, category Review): 26 held, 4 missed (F08 below: the fast route is quicker than forecast; F25, F26 and F27 above: I0 gained more over R3 on dev and both DL sets than forecast). Excluding F34 (correlated with F13), 25 of 29 held. F18 and F20-F24 were not triggered (I3 failed its price gate, so it was never judged on held-out data) and are not counted. Rows 419-437 are 27B (F01-F27 quoted from the 27B directive, registered at 5e69b62 before any 27B endpoint, category Review): 13 held, 6 missed (F02, F03, F05, F06 above: the router recovered more than forecast; F16 and F25 below). F10, F11 and F19-F22 were not evaluated (runner A timed out before its timing steps) and F23-F24 were not run (the mixed evidence job was not attempted); they are not counted. Rows 397-418 are 27A (F01-F24 quoted from the 27A protocol, registered at 0bb4d12 before any 27A endpoint, category Review): 16 held, 6 missed (F05 above, F06 and F09 below by under .003, F13, F21 and F22 above). F15 and F16 were not triggered (the E43 lexical screen failed before any judging) and are not counted. 27A gate outcomes are in the gate table, not here. Rows 379-396 are 26A (A01-A18 quoted from Astra's 26A directive, registered at 8a361e7 before any endpoint, category Review): 14 held, 4 missed (A01 below; A11, A15, A16 above, all three E40 results better than forecast). Gates that failed in 26A are not predictions: production rule 5 (E40 cost), the N − C attribution, the E39 pilot's viability and 46+7 with one host lost. Rows 371-378 are 25C (G01-G04 and T01-T04 quoted from Astra's 25C cover, registered at e1dad2c before any production geometry or trace, category Review): 4 held, 4 missed. Rows 350-370 are 25B (B01-B21 quoted from Astra's 25B directive, registered at 003ed16 before measurement, category Review): 20 held, 1 missed. Rows 311-349 are 25A (E27 quoted from 24F, the 25A and overnight forecasts quoted from Astra, category Review). Descriptive (not counted): N04, N06 (a cell seen before registration), D1-D3 (a laptop preview of the runner measurement). Not evaluated: N07 (no host-row trace), N13 (gated off: E30 gate failed), N14 (optional, not run). Rows 308-310 are the AUDIT-24F boundary forecasts (quoted from the 24F follow-up, category Review): 3 held. The original 24F directive's 23 forecasts are not registered here: that file was never received. Rows 239-290 are the 24 Dec round (24D): 37 held, 15 missed. Rows 291-307 are 24E (forecasts quoted from the directive, category Review): 17 held, 0 missed. Code facts (A1-A3, X1) and the regression invariant R1 are not counted.
- Rows 1-115: 89 held.
- This round's rows 116-238: 81 of 123 held. They cover E13h, E15, E16, E17 (with its capped run), E18 and E19, with Astra's predictions marked Review.
- Most of this round's misses are results better than predicted: E17's CPU savings, E13h's timings and E15's dev gain.
- The unfavourable misses:
  - E16's laptop throughput (G12);
  - E16's arch-2 tail gain (G16);
  - E16's primary success (G18);
  - E13h's disk reads per request (H7);
  - eager attention (G7);
  - E15's Python policy overhead.

By category (rows 1-115):

| Category | Held / evaluated | Of which E13-E14 and after |
|---|---|---|
| E10 | 0 / 2 | |
| W96 | 6 / 8 | |
| E10→W | 6 / 8 | |
| Review (incl. W192: 10 / 10; E13: 22 / 24; E14: 6 / 6) | 48 / 56 | 28 / 30 |
| Ours | 29 / 41 | 18 / 20 |

**Correction (22 Dec 2026):** the previous version of this table gave Review 22 / 28 and Ours 13 / 21. Counting its own rows gives 20 / 26 and 11 / 21. The 43 / 65 total was right.

**Where the misses point:**
- Most of the 26 misses come from predictions that were too pessimistic. W and its first stage did better than predicted (Test 2, the Stage 5 ratios, V7's W time).
- So did query-time evidence (E13b: both misses are results above the interval).
- The novel mechanisms did worse than predicted (E10, E11).
- From E13 on, 46 of 50 predictions held.
- The four misses are E13b's two, V7's W time and one cost sensitivity. In each the result came out better for the design than predicted.

## Not evaluated

| Experiment | Predictions | Why |
|---|---|---|
| 28F E69 | S05 (stacked legacy/leaf), S15 (native fallback) | not triggered: job 4 ran on a plain stack and the controlled branch |
| 28E job 4 confirmation | N13, N14 (winner worst MB, read-ratio drift) | not triggered: no job-3 candidate qualified (Ld failed its mechanism gate vs D, .959/.963 > .95, and the 75 static check) |
| 28E E68 W screen | N06–N08 (W read, load p99 and paid ratios) | not triggered: the pilot found no non-initial F refill (early refill ineligible); job 3 ran B, D, Ld |
| 28C E63 validation and E64 | F11–F17 (validation M − B, M − R3, mixed-head mismatches; native CPU, p99, action mismatches) | not triggered: Decision B failed on the training screen |
| E10 stages 1-5 (the exchange itself: D2 slopes, pool sizes, exchange gains, costs) | all of E10.md's later predictions | stopped at stage 0a by its own gate |
| E11 C and D | ΔnDCG@10 vs W (DL21, DL22), relative first-stage CPU, recall slope, persistent bytes | retired at gate B |
| V5 | anonymous memory as share of the cap at 5% (5-35%) | not measurable from dumps taken between processes; estimated ~5% |
| E12c | store size 225-263 B/page at 105M, 100% exact, gather + decode CPU, disk reads per gather, W model ms with the store resident | not launched: the body-only replay failed W192 (third review, Case B) |
| E13c | exact reconstruction; extra query CPU for 160 candidates (0.10-2.00 ms) | no Rust path built after its quality gate failed |
| E13d (learned selector) | none registered | skipped: E13b's rule-based selection already passed, and no free GPU time to train one |
| 27B E48 production timing and E50 served path | F10, F11 (I/U CPU and reads), F19-F22 (served C CPU, p99, reads, completion RPC) | runner A 52177547766 timed out in the untimed E48 check; every later step was skipped; not rerun (third run not authorized) |
| 27B E51 mixed evidence job | F23, F24 (incremental kB per page next to the index) | not attempted: peak storage on one runner not established; evidence-only proxy measured instead |
| 27C E55 I3 held-out panels | F18 (t2kval I3 - R3), F20-F24 (dev/DL I3 - R3, I3 - W3, I3 - C) | untriggered: I3 failed the E54 price gate on the load cohort (paid 1.0229 > 1.020) and was closed before t2kval |

## Pending (pre-registered, not yet measured)

| Experiment | Predictions | State |
|---|---|---|
| E23b planned execution | X4 CPU 1.02-1.18× | untested and retired: selection retired by its control; no generator execution planned (24E §2) |
| E23b v2 transfer | X7-X9 (expansion's DL21/DL22, R@160, slope) | not run: selection retired; the budget lever's v2 transfer was registered and run separately (rows 272-273) |

Not evaluated in the 24 Dec round: J-P1 and J-P2 (E20b's J2 was not built, since its optimistic bound already failed the bar), D4 (no official duplicate-class mapping), and X4 reads (a requested page is not a physical read).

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
| E13a plain prefixes 208-256 within .010 of W480 on DL19 and DL20 | fail (all on DL20) |
| E13b diagnostic rule (stored query-dependent windows worth building) | pass (both variants) |
| E13c gate (16-token stored span) | fail (DL20 .5848) |
| E13f gate (lead + evidence within 256) | pass (DL20 +.0049) |
| E14 kill gate, 256 tokens ≤ 263.0 B | fail (276.99) |
| E13g rule 1 (quality) / rule 2 (independent-sample size ≤ 263.200) | pass (DL20 +.0019) / fail (263.73) |
| E14b rule (third sample ≤ 263.200, exact) | pass (257.94): E13g nominal at $29,525 |
| Rust E13g selection identical to Python | pass (14,080 / 14,080) |
| E13g robustness (all four checks) | fail on 2 and 3: **nominal**, not robust |
| 26A E38 live-handler pass rule (exactness, p99/CPU/throughput at .85) | pass (0.951 / 1.038 / 1.00) |
| 26A C0 46+7, one host lost, 7 judges | fail (judge, 2 of 15 cells) |
| 26A C0 46+8, hottest owner lost, guarded band | pass (205 / 205) |
| 26A E39 local pilot viability (≥ 2 pools, ≥ +.005) | fail (−1 pool, −.0028): no graph |
| 26A E40 stop rules 1-4 (discoverability, pools, judge reuse, train/locked) | pass |
| 26A E40 rule 5, production cost (≤ 1.05 CPU and reads, ≤ 1.10 p99, ≤ 1 B/page) | **fail** (reads 1.065 at Q+3, CPU 1.069 at Q): not promoted |
| 26A E40 held-out N vs R (dev ≥ +.005 with lower bound > 0; DL each ≥ −.003, mean ≥ +.005) | pass (+.0085; +.0171 / +.0121) |
| 26A E40 N vs C attribution (≥ +.001, lower bound > 0) | fail: need ordering retired |
| 26A E40 N vs P (≥ .002 on dev) | relevance pass (+.0047); no efficiency claim (P unmeasured) |
| 27A E41 strict join, certificates against H ordered keys, subtle proof | pass (one dev parent's full certificate withdrawn: 552 → 551) |
| 27A E42 Rule 5 replication (stream-random, all four groups) | pass |
| 27A E42 engineering target (reads ≤ 1.02, CPU ≤ 1.04, ≥ 4/5 pairs) | pass |
| 27A E42 served check and rollout/rollback | not run |
| 27A E43 branch (largest exclusive bucket) | S (44) |
| 27A E43 S lexical screen (≥ +5 net positive-bearing queries) | fail (+1): no judging, W and K skipped |
| 27A E44 exactness (probes, local plans, completions) | pass (0 mismatches) |
| 27A E45 replay reproduction of 26A | pass (identical decisions, 0.0 ms) |
| 27A E45 46+8 fixed-worker guards (healthy, losses 0, 23, 10), historical and matched | pass (205/205 each) |
| 27A E45 46+7 named losses | fail (judge, both conventions) |
| 27A E46 R depth-128 gate | fail (dev −.0045, DL20 −.0110) |
| 27B E47 audit (capacity rows, multipliers, trace path, guard panels) | confirmed: the quoted disk rows are C 8x8 (no status change); Q rows at 0.722 as reported; gzip trace unreadable by its loader; panels complete |
| 27B E48 Gate 0 integrity | pass (identity on 1,600 queries; 0 of 4,300,800 interval violations; 0 fallbacks; byte-identical rebuild) |
| 27B E48 Gate 1 viability (G(I) >= .300, p5 > 0, >= 4/5 folds, top-10 and local top-1 losses <= .002) | pass (.474; 5/5 folds; +.077 / +.080) |
| 27B E48 Gate 2 mechanism (I - M >= .030, I - W >= .015, p5 > 0) | pass (+.415, +.0232; p5 +.397, +.0177) |
| 27B E48 Gate 3 actual retrieval (>= +10 net positive-bearing, >= C, exact identity) | pass (+55 vs C +24; 231,135 = 231,135) |
| 27B E48 Gate 4 judge (I - R >= .006 lower > 0; I - C >= .001 lower >= -.001) | pass (+.0124 / +.0063; lower +.0059 / +.0015) |
| 27B E48 Gate 5 price | correctness pass (bit-exact tree walk; production features and served replies exact); CPU and reads unverified (pairs not run); overhead flag raised (0.434 ms > 0.164 ms) |
| 27B E49 75 Q disk remedy (spread fits where C0 fails incl. upper tick; p99 <= +5%; contacts <= +15%) | **fail** on contacts (+21-22%); disk and p99 components pass |
| 27B E49 75 Q 46+9 spread incident guards (historical) | pass (205/205 healthy, loss 0, 10, 23) |
| 27B E49 50 Q+3 combined stress (SMT 1.15, 30% cache, no transfer) | 46 and 48 hosts fail (index CPU); 50+10 cheapest pass (205/205 x4) |
| 27B E49 same-quality Q+3 frontier on 46 hosts | 58 q/s on 46+8 guarded (205/205 x4; served-byte mean disk fits; 1 s bursts exceed 6 GB/s); 60 q/s on 46+9 guarded on CPU but fails served-byte disk |
| 27B E50 nomination-only engineering screen | not run on the production shard; laptop milestone (v1) pass |
| 27B E52 stability screen (14-shard gain > 0, slope >= -.005) | holds (+.087; +.0163 per decade) |
| 27C E53 screens, both budgets (G(I) >= .300, p5 > 0, >= 4 folds positive, coverage losses <= .002) | pass at Q+3 (G .4744) and Q (G .4042) |
| 27C E53 mechanism (I - M >= .030, I - W >= .015, lower > 0) | pass at both budgets (I - W +.0229 at Q+3, +.0227 at Q) |
| 27C E53 I0 vs R3 coverage (>= +.010, p5 > 0) | pass (+.0355, p5 +.0311) |
| 27C E53 parity (Rust stable = Python bitwise; fast = reference; LightGBM raw scores <= 1e-10) | pass (0 mismatching cells; 0 fast mismatches; all fold and full models exact) |
| 27C E53 training judgment (I3: +.006 vs R3, +.001 vs C, +10 net; I0: >= R3 positives, >= -.003) | pass (I3 +.0124, +.0063, +55; I0 +.0058, 1090 vs 1060) |
| 27C E54 correctness on the 104.9M shard (1,000 requests, every returned hit re-scored) | pass on both jobs (A 87,178 and B 83,574 returned hits re-scored, in and outside the top 160; 0 mismatches) |
| 27C E54 I3 price (paid, Rust <= 1.020; reads <= 1.020; p99 <= 1.10; both cohorts) | **fail**: load paid 1.0229, Rust 1.0238 (measure 1.0141 / 1.0146 pass) |
| 27C E54 I0 price (paid, Rust <= .900; reads <= .950; p99 <= 1.10; both cohorts) | pass (measure .7228 / .7129 / .7718 / .8153; load .7280 / .7184 / .7838 / .8618) |
| 27C E55 t2kval I0 (>= -.010 vs R3, >= 0 vs R0, positive-hit loss <= .010) | pass (+.0132, +.0205, +.0225 gain) |
| 27C E55 I0 qualification (dev >= -.002 vs R3 with p2.5 >= -.005; DL >= -.005; positive-hit loss <= .005; dev vs R0 >= +.005, p2.5 > 0) | **pass** (dev +.0114, p2.5 +.0073; DL19 +.0203, DL20 +.0275; positive-hit +.0288; vs R0 +.0230, p2.5 +.0183) |
| 27C E55 descriptive: added value over C (dev >= +.001, p5 > 0; DL >= -.003) | holds (dev +.0030, p5 +.0002; DL19 +.0032, DL20 +.0154) |
| 27C E55 descriptive: interval attribution I0 - W0 (dev >= +.001, p2.5 > 0; DL not below by > .003) | holds (dev +.0020, p2.5 +.0001; DL19 -.0005, DL20 +.0044) |
| 27C E55 descriptive: own-ranker parity abs(I0 - H) <= .010 | fails on dev (-.0106) and DL19 (-.0103); DL20 holds (-.0033) |
| 27C E56 certificate (rules out p99 <= 1 s when the necessary late-parent bound exceeds 1% of parents) | rules out 75 Q C0 lost 0 (3/5 seeds) and 58 Q+3 C0 lost 0 (2/5); spread rows positive but inconclusive |
| 27C E57 optional I0 center screen 46+8 (50 and 58 q/s, C0, losses 0/10/23) | pass (40/40, historical) |
| 27C E57 optional I0 band, 58 q/s 46+8 (205 cells x 7 states x 2 views; simulated, read input estimated) | pass (2,870/2,870); spread contacts +21-22% unchanged |
| 28A E58 shard contract and price | Pass on both cohorts. Zero mismatches in 18,000 replies. Paid CPU 0.7253 / 0.7314, reads 0.7870 / 0.7690, client p99 0.8297 / 0.8485. |
| 28A E60 46+8 C0, 8 and 7 active judges, both views | Pass in all 6,560 simulated cells. Analytical disk peaks of 4.1785 / 4.8361 GB/s for I0 at 50 / 58 q/s use measured shard reads. |
| 28A E61 v2 quality | Blocked at the 28A close. Resolved in 28B. |
| 28B E61 transfer | Failed on DL21 and on the two-set mean. Retain R3. |
| 28B E62 identical input score reuse | Retired. Top-ten order changed on 14 R3 queries and 12 I0 queries. |
| 28C E63 Gate A (exact controls; ≥ 8 new reachable; ≥ 40 top-ten changes) | Pass (9 new reachable; 354 changes; all controls exact). |
| 28C E63 Decision B (training screen, opens the 400) | **Fail** on M − B +.00053 < +.0010. The other eight checks pass (M − L +.00117, M − A +.00572, swap 5.0%). |
| 28C Decision C (locked validation screen) | Not opened. |
| 28C E64 native cost | Not triggered. |
| 28D E65 systems survivor (reads <= .90, paid CPU <= 1.03, p99 <= 1.10, >= 7/10 blocks, both cohorts) | None. C reads .98/.99; R p99 2.04/1.55; D reads .918/.904; F load p99 1.37. |
| 28D E65 CPU-only survivor (paid CPU <= .85, reads <= 1.00, p99 <= 1.10) | **D passes** (paid .805 / .816, reads .918 / .904, p99 .95 / .80); replication registered (28D-A1). |
| 28D E66 static, 100 q/s on 50+12 | Fails on disk for every arm (D 9.03 GB/s; break-even 2.377 MB/request vs D's 3.597). |
| 28D E66 static, 75 q/s on 48+10 | Fails for D (6.96 GB/s); passes only for F, which failed its own load p99 gate. |

No prediction made after its result was seen is counted above. The post hoc items are the D4 gates applied to stages 0-4, the extrapolation bootstrap and the error decomposition; they are reported where they appear and labelled as post hoc.
