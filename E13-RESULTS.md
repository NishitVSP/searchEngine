# E13 results (22 Dec 2026)

Pre-registration: [E13.md](E13.md) (commits 72f9841, b754d01).
- Candidates: the frozen 14,080 document pairs (43 DL19 + 45 DL20 queries), checked identical to run 51024789565. Exported by run 51105017282.
- Judging: all 11 configurations on the laptop GPU in one session ([python/e13_eval.py](python/e13_eval.py)). Data in [runs/phase13-e13/eval](runs/phase13-e13/eval), logits included.
- Controls: W192 reproduces the earlier CPU-judged scores exactly; W480 is within 0.0003 (DL20 0.599600 vs 0.599333).
- Gate, same backend: DL19 ≥ 0.606320, DL20 ≥ 0.589600.
- Intervals: paired bootstrap, 10,000 resamples.

| Configuration | DL19 | DL20 | Margin to gate, DL19 / DL20 | − W480, DL19 (95% CI) | − W480, DL20 (95% CI) | − W192, DL19 (95% CI) | − W192, DL20 (95% CI) | Candidates whose text changed | Gate |
|---|---:|---:|---|---|---|---|---|---:|---|
| W192 | 0.618427 | 0.583117 | +0.0121 / -0.0065 | +0.0021 (-0.021, +0.025) | -0.0165 (-0.033, -0.001) | +0.0000 (+0.000, +0.000) | +0.0000 (+0.000, +0.000) | 0.0% | fail |
| W480 | 0.616320 | 0.599600 | +0.0100 / +0.0100 | +0.0000 (+0.000, +0.000) | +0.0000 (+0.000, +0.000) | -0.0021 (-0.024, +0.020) | +0.0165 (+0.001, +0.033) | 0.0% | **pass** |
| W208 | 0.621874 | 0.584588 | +0.0156 / -0.0050 | +0.0056 (-0.016, +0.028) | -0.0150 (-0.034, +0.002) | +0.0034 (-0.005, +0.012) | +0.0015 (-0.005, +0.008) | 0.0% | fail |
| W216 | 0.624385 | 0.584677 | +0.0181 / -0.0049 | +0.0081 (-0.014, +0.031) | -0.0149 (-0.034, +0.002) | +0.0060 (+0.001, +0.012) | +0.0016 (-0.006, +0.008) | 0.0% | fail |
| W224 | 0.625417 | 0.586308 | +0.0191 / -0.0033 | +0.0091 (-0.013, +0.032) | -0.0133 (-0.032, +0.003) | +0.0070 (+0.000, +0.015) | +0.0032 (-0.004, +0.010) | 0.0% | fail |
| W240 | 0.628272 | 0.586996 | +0.0220 / -0.0026 | +0.0120 (-0.010, +0.034) | -0.0126 (-0.032, +0.005) | +0.0098 (+0.003, +0.018) | +0.0039 (-0.005, +0.012) | 0.0% | fail |
| W256 | 0.624485 | 0.587128 | +0.0182 / -0.0025 | +0.0082 (-0.014, +0.030) | -0.0125 (-0.031, +0.005) | +0.0061 (-0.002, +0.015) | +0.0040 (-0.004, +0.012) | 0.0% | fail |
| E13b-window | 0.647669 | 0.597217 | +0.0413 / +0.0076 | +0.0313 (+0.010, +0.052) | -0.0024 (-0.024, +0.017) | +0.0292 (+0.010, +0.050) | +0.0141 (-0.009, +0.037) | 40.0% | **pass** |
| E13b-lead+evidence | 0.635568 | 0.616730 | +0.0292 / +0.0271 | +0.0192 (-0.001, +0.040) | +0.0171 (-0.002, +0.037) | +0.0171 (+0.002, +0.032) | +0.0336 (+0.012, +0.057) | 48.3% | **pass** |
| E13c-16 | 0.617060 | 0.584797 | +0.0107 / -0.0048 | +0.0007 (-0.021, +0.023) | -0.0148 (-0.034, +0.003) | -0.0014 (-0.009, +0.005) | +0.0017 (-0.005, +0.009) | 7.3% | fail |
| E13c-16-continuation | 0.621879 | 0.585947 | +0.0156 / -0.0037 | +0.0056 (-0.016, +0.028) | -0.0137 (-0.030, +0.001) | +0.0035 (-0.005, +0.011) | +0.0028 (-0.001, +0.008) | 4.8% | fail |

## Decisions, by the pre-registered rules

**E13a, plain prefixes: fail.**
- The primary candidate, **W216, fails the gate on DL20** (0.584677, 0.0049 under 0.589600).
- Every plain prefix from 208 to 256 tokens also fails on DL20; all pass on DL19. Longer prefixes add only about 0.001-0.004 on DL20 over W192.
- **Plain prefixes between 192 and 256 tokens cannot be the production representation.**

**E13c, stored 16-token evidence span: fail.**
- It fails the gate (DL20 0.584797).
- **The mechanism criterion also fails:** E13c scores below the equal-storage continuation ablation on both sets (−0.0048 / −0.0011).
- Storing one query-independent 16-token span adds nothing over storing 16 more prefix tokens.

**E13b, query-time selection over the first 480 body tokens: both pass.** These are pre-specified diagnostics, judged once.
- **Matched window:** 0.647669 / 0.597217.
- **Lead + evidence:** 0.635568 / 0.616730.
  - It is above W480 on both sets: +0.0192 (CI −0.001 to +0.040) and +0.0171 (CI −0.002 to +0.037).
  - Against W192: +0.0171 (CI +0.002 to +0.032) and **+0.0336 (CI +0.012 to +0.057)**.
  - The judge input stays at 192 tokens, so it needs W192's judge speed, not W480's.
- **By the diagnostic rule, query-conditioned selection is the mechanism that works.** Showing the judge the part of a long page that matches the query matters more than storing a longer prefix.
- **Caution:** it needs the first 480 body tokens at query time. They are not in any representation priced so far, so it is not affordable until the cost of reading that text is established. Lexical windows can also favor repeated query words; DL19 rose too, so not obviously here.

**E13d (train2k-learned span selector): not run.**
- The pre-registered precondition holds: the full-text diagnostic works and the compact store fails.
- But E13c's failure against the continuation ablation shows the limit is the 16-token budget, not the choice of span. The working variant shows the judge 127 tokens chosen per query.
- A learned choice of 16 stored tokens cannot supply that. The text-access cost of E13b is the more direct question.

## Predictions

| Prediction | Predicted | Measured | Held? |
|---|---|---|---|
| W208 DL19 / DL20 | .605-.630 / .580-.597 | .6219 / .5846 | yes / yes |
| W216 DL19 / DL20 | .605-.630 / .581-.599 | .6244 / .5847 | yes / yes |
| W224 DL19 / DL20 | .605-.630 / .582-.602 | .6254 / .5863 | yes / yes |
| W240 DL19 / DL20 | .605-.630 / .583-.605 | .6283 / .5870 | yes / yes |
| W256 DL19 / DL20 | .605-.630 / .584-.607 | .6245 / .5871 | yes / yes |
| W208 / W216 / W224 / W240 size* | 245-260 / 251-268 / 258-278 / 270-295 B | 253.32 / 260.94 / 268.42 / 282.95 | yes ×4 |
| Matched window Δ vs W192, DL19 / DL20 | −.020 to +.015 / −.005 to +.030 | +.0292 / +.0141 | **no** (above) / yes |
| Lead + evidence Δ vs W192, DL19 / DL20 | −.012 to +.018 / .000 to +.030 | +.0171 / +.0336 | yes / **no** (above) |
| Candidates whose text changes (E13b) | 10-55% | 40.0% / 48.3% | yes / yes |
| E13c size | 248-270 B/page | 255.64 | yes |
| E13c candidates receiving evidence | 2-25% | 7.3% | yes |
| E13c Δ vs W192, DL19 / DL20 | −.008 to +.010 / +.001 to +.015 | −.0014 / +.0017 | yes / yes |
| E13c exact reconstruction, extra CPU | 100%; .10-2.00 ms | not measured: no Rust path built after the gate failed | untested |

\* The review set these size intervals before the sizes were measured; the sizes were measured before E13.md was committed.

Totals: 22 held, 2 missed, 2 untested, of 24 evaluated. Both misses are results above the predicted interval, better for the method than predicted. (Corrected 22 Dec 2026: this line first said 24 held, which was the number evaluated.)

## E13g in Rust: the 255-context store and query-time selection (22 Dec 2026)

Run with [scripts/e13-rust.sh](scripts/e13-rust.sh); outputs in [runs/phase13-e13/rust](runs/phase13-e13/rust). Times are from the laptop (i5-12450H, one thread).

**Context-coded store.** `se prefix-build --context-model` writes format version 2. The frozen 255-context model from E14b is stored in the file: 7.84 MB, sha256 39c81e26…; the decoder reads both versions.

| Third FineWeb sample (rows 200k-300k, 240 tokens) | Value |
|---|---:|
| Pages decoded exactly | 100,000 of 100,000 |
| File bytes | 33,631,395 |
| Bytes per page at a 105M-page shard (model counted once per shard) | **257.94** (Python: 257.94) |
| 160 random pages per request: total / p99 | 1.42 / 3.07 ms |
| Decode CPU per request | 1.33 ms |
| Major faults per request | 0.0002 |

**Selection.** `se e13-select` is a Rust port of `lead_plus_evidence` (crates/se/src/evidence.rs). Each request decodes the candidates' stored 240 tokens and picks what the judge reads.

| DL19 + DL20 document candidates (88 queries, 14,080 pairs) | Value |
|---|---:|
| Selections identical to Python | **14,080 of 14,080** (2,325 changed from the first 192 tokens in both) |
| Selection CPU per 160-page request, 5 runs | 2.35-2.91 ms (p99 5.4-7.1 ms) |
| Decode per 160-page request (long document pages) | 2.16-2.64 ms |
| First version, analyzing every word again | 11.5 ms per request |

Words are analyzed once and cached as interned stem ids. Query terms are then matched by scanning the query's few stem ids.

**Cost.** A miss now costs about 2.41 + 2.6 + 2.6 = 7.6 ms of coordinator CPU. The price stays the same: at 50 q/s the router fleet is 3 servers at 2.41 ms and still 3 at 10 ms. The E13g bill is still **$29,525**.

Python selection took about 3.7 ms per pair, which is why the Rust port was needed. Before it, the E13g price rested on code that would have needed about 590 ms per request.

## E13g robustness: rule and predictions (fixed 22 Dec 2026, before the computation)

The directive says not to declare victory below $30,000 until a set of checks has been made. This is the rule for those checks. It is applied to E13g (46 AX102 index servers + 6 judge GPUs, $29,525 in both views at 50 q/s).

**E13g is robust only if all four hold. Otherwise it is nominal, and the result lists what breaks it.**
1. Views A (frozen: 0.911 × 0.526 × 0.322 ns) and B (V7, with RAM per page and disk bandwidth solved together) are both under $30,000 at 50 q/s with nominal inputs: cache 40%, SMT 1.31, 2,143 judge pairs/s, measured Rust coordinator time.
2. Each single change, in both views, keeps the bill under $30,000:
   - cache 30%;
   - SMT 1.15;
   - judge at the laptop's 1,601 pairs/s;
   - coordinator at twice the measured Rust time.
3. The judge queue at the design peak (2 × average misses), with bursty arrivals (c² = 4) and one billed GPU down, has ρ < 1 and p99 under 250 ms. The host work counted in series per query is 1.71 + 2.64 + 2.91 ms.
4. Disk read at the 2× peak stays ≤ 6 GB/s per server with cache 30%.

**Predictions:**

| Check | Prediction |
|---|---|
| Cache 30% | over $30,000 in both views, $31-34k |
| SMT 1.15 | over $30,000 in view A, $30.5-33k |
| Judge at 1,601 pairs/s | 7 GPUs, under $30,000 (about $29.8k) |
| Coordinator × 2 | no change |
| Queue at peak, one GPU down, bursty, at 2,143 pairs/s | fails (p99 over 250 ms) |
| Disk at cache 30% | passes, 3-3.5 GB/s per server |
| Classification | **nominal** |

## E13g robustness: results (22 Dec 2026)

Script: [python/e13g_robust.py](python/e13g_robust.py). Data: [runs/phase13-e13/robust.json](runs/phase13-e13/robust.json).

**Verdict: E13g is nominal, not robust.** Checks 1 and 4 pass. Checks 2 and 3 fail.

| Case | View A | View B | Under $30k in both views | Highest average q/s under $30k in both |
|---|---|---|---|---:|
| Nominal | $29,525 (46 + 6 GPUs) | $29,525 (46 + 6 GPUs) | yes | 50.0 |
| Cache 30% | **$32,028** (52 + 7) | $29,826 (46 + 7) | **no** | 44.6 |
| SMT 1.15 | **$31,727** (52 + 6) | $29,525 (46 + 6) | **no** | 45.7 |
| Judge at the laptop's 1,601 pairs/s | $29,826 (46 + 7) | $29,826 (46 + 7) | yes | 50.0 |
| Coordinator time × 2 | $29,525 | $29,525 | yes | 50.0 |

**Why the views differ:**
- View A uses the frozen CPU time. It needs 46 servers for compute, exactly at the edge, so any extra load adds 6 servers.
- View B uses V7's measured W time (10.47 ms per shard). It needs only about 29 servers for compute (33 at SMT 1.15). Its 46 servers are set by storage: 625 B/page × 100B pages × 2 copies on 3.84 TB servers.
- So on current measurements E13g has compute to spare, and the frozen reading is what makes it fragile.

**Judge queues** (simulated; host work in series 7.26 ms per query):

| Judge pairs/s | Cache | Peak misses/s | GPUs | Bursty p99 | ρ | Stable |
|---:|---:|---:|---|---:|---:|---|
| 2,143 | 40% | 60 | 6 | 733 ms | 0.82 | yes |
| 2,143 | 40% | 60 | 5 (one down) | **5,194 ms** | 0.98 | yes, but saturated |
| 1,601 | 40% | 60 | 6 (one down) | 134 s | 1.07 | **no** |

At average load every case is under 250 ms p99 (106-237 ms).

**GPUs needed for p99 under 250 ms at the bursty 2× peak:**

| Judge pairs/s | Cache | All GPUs up | With one GPU down | Extra over the bill's 6 |
|---:|---:|---:|---:|---:|
| 2,143 | 40% | 8 | **9** | +3 GPUs = +$903 → $30,428 |
| 2,143 | 30% | 9 | 10 | |
| 1,601 | 40% | 10 | 11 | +5 = +$1,505 → $31,030 |

Disk read at the 2× peak with cache 30%: 3.15 GB/s per server, under the 6 GB/s limit.

**Predictions:** 6 of 7 held.

| Prediction | Result | Held? |
|---|---|---|
| Cache 30% over $30k in both views, $31-34k | A $32,028; **B $29,826 (under)** | **no** |
| SMT 1.15 over $30k in view A, $30.5-33k | $31,727 | yes |
| Laptop judge speed: 7 GPUs, about $29.8k | $29,826 | yes |
| Coordinator × 2: no change | no change | yes |
| Peak queue, one GPU down, bursty, at 2,143 pairs/s fails | p99 5.2 s | yes |
| Disk at cache 30% passes, 3-3.5 GB/s | 3.15 GB/s | yes |
| Classification nominal | nominal | yes |

**Cheapest change that makes E13g robust:**
- 3 more judge GPUs (+$903) fixes the peak queue in the nominal case. That alone takes the bill to $30,428.
- Robustness to cache 30% or SMT 1.15 under the frozen CPU reading also needs 6 more servers (+$2,202).
- Under current measurements (view B) the servers are already enough. The remaining gap is GPU capacity for bursty peaks with a GPU down.

**Statement for the report:** E13g is a nominal model-projected candidate at $29,525. It is not robust to the stated sensitivities. A robust version costs about $30.4k (view B) to $32.6k (view A).

## E13h: E13g end to end at 105M pages (rule and predictions fixed 23 Dec 2026, before the run)

Astra's 23 Dec decision ([docs/astra-directive-2026-12-23.md](docs/astra-directive-2026-12-23.md), section 2) asks for one production-representative end-to-end check before the Stage 5 shard indexes expire (25 Dec, about 11:50 UTC), or none.

**What exists so far:** E13g was measured piece by piece:
- search at 105M (Stage 5);
- the store on a 100k-page sample (cache-resident);
- selection on 88 DL document requests;
- the judge on the laptop.

**What is missing:** the CPU side run together, on real web candidates, with a store too large for memory.

> **Configuration error found by the audit (23 Dec 2026).**
> - The first E13h run (51268528667) built 192-token stores: `--max-tokens 240` was missing, and `prefix-check` compared only up to the store's maximum.
> - Its sizes (218.43 B/page) and its gather / decode / selection timings describe a 192-token store, not E13g.
> - The workflow was fixed, a guard added, and E13h re-run (51286933606).
> - The first run's results are kept, labelled "192-token store (configuration error)".

**What E13h runs.** (This run was first committed as "E13c", a name already used above for the 16-token stored span; it was renamed before its results. Its GitHub artifacts keep the e13c / e13prefix / e13shard names.) The workflow is [.github/workflows/e13h.yml](.github/workflows/e13h.yml).
- **Stores.** Each of the 20 shard runners re-streams its FineWeb files. It tokenizes each page exactly as E13g stores it, `tok(text[:12000])[:240]`, in the shard index's internal order. It codes the tokens with the frozen 255-context model ([runs/phase13-e13/context-model-255.bin](runs/phase13-e13/context-model-255.bin)) and checks every page.
- **Tokenizer shortcut.** To save time, a page is first tokenized only up to the last whitespace before character 3,000. That prefix is exact because the tokenizer splits on whitespace first. 1 in 50 pages is also tokenized in full and compared; any difference stops the job. Locally, 26,155 FineWeb pages gave 0 differences against full tokenization.
- **Search.** One runner merges the index, routes the 1,000 MS MARCO dev queries and takes W's top 160 with `--floor`, 4/64 routing and the frozen router.
- **Timing.** It times W's search, then E13g's gather + decode + evidence selection of those 160 pages. The selection is `se e13-select`, the Rust code that matched Python on 14,080 pairs. The 20 stores sit side by side and are read as random access.
- **Runs.** Each (repetition, cap, read mode) runs in its own memory group after the page cache is dropped, with warm-up on 1,000 other queries first:
  - 3 repetitions;
  - caps: none, and the RAM of 46 AX102 at 29.44 B/page (3.09 GB);
  - read modes: serial (a page is read when it is decoded) and prefetch (all 160 requested at once with MADV_WILLNEED, as a server would issue them).
- **Exports.** The selected judge inputs of the dev requests are exported, untimed, as real web requests for E16's profiling.

**Not covered:**
- No GPU: the judge is not run here.
- No relevance labels: FineWeb has none, so this is a systems check, not a quality check.
- The runner's disk is not a production NVMe drive: read latencies are the runner's.

**Predictions:**

| # | Quantity | Prediction |
|---|---|---|
| H1 | All 20 stores exact (`prefix-check`) and 0 tokenizer-shortcut differences | yes |
| H2 | Store size over 104.9M pages | 250-266 B/page |
| H3 | Share of the 160,000 dev pairs whose selection differs from the plain first tokens | 8-30% |
| H4 | Selection CPU per request (runner EPYC), mean / p99 | 1.5-4 ms / 3-9 ms |
| H5 | Gather + decode per request, capped, prefetch: mean / p99 | 4-30 ms / 10-80 ms |
| H6 | Gather + decode per request, capped, serial: mean | 20-120 ms |
| H7 | 4 KB disk reads per request, capped, prefetch (from `fs_in`) | 100-170 |
| H8 | W search per query, capped, median of repetitions | 10-20 ms (Stage 5 at its 5% cap: 14.71 ms) |

**Decision rule:**
- The cost model charges 2.64 + 2.91 ms of coordinator CPU per miss for decode and selection.
- If E13h's measured CPU for gather + decode + selection, (user + sys) / requests, is at most twice that, 11.1 ms, the charge stands. The coordinator-×2 robustness case already showed no change in price.
- Otherwise, every design that uses selection is re-priced with the measured CPU.
- The read latency, capped and prefetched, is added to the query's latency budget, not to the cost.


## E13h results, part 1: the stores (23 Dec 2026)

**The first run (51268528667) was a configuration error.**
- Its stores held 192 tokens: 218.43 B/page.
- Its timing describes a 192-token store, where E13g selects nothing (0 pairs changed).
- Those results are kept, labelled, and not used for E13g.

**The re-run (51286933606) at 240 tokens, with the guard:**

| # | Prediction | Result | Held? |
|---|---|---|---|
| H1 | all 20 stores exact; 0 tokenizer-shortcut differences | 104,938,071 / 104,938,071 exact; 0 differences in 2,098,770 pages re-tokenized in full; the guard confirms every token stored | yes |
| H2 | 250-266 B/page | 258.34 with one model per shard (259.77 as built) | yes |

H3-H8 (selection, gather and decode timing, disk reads, W search) come from the re-run's timing job.

**The audit.** [runs/phase13-e13/audit.json](runs/phase13-e13/audit.json) compares the 100k sample and the corpus at 192 and 240 tokens. Same mean length: 211.5 vs 211.7 tokens per page at 240. Same bits per token: 9.64 vs 9.66.

## E13h results, part 2: timing at 105M (240-token stores, run 51286933606)

Data: [runs/phase13-e13/e13h](runs/phase13-e13/e13h). Setup:
- 1,000 MS MARCO dev queries; W's top 160 over the merged 104.9M-page index;
- E13g's gather + decode + selection from the 20 real stores;
- 3 repetitions per (cap, read mode), page cache dropped before each;
- a 4-vCPU AMD EPYC 9V74 runner.

| RAM cap | Read mode | Gather + decode mean / p99 ms | Selection mean / p99 ms | Total p50 / p99 ms | 512 B blocks read per request |
|---|---|---|---|---|---:|
| 46 AX102 (29.44 B/page) | prefetch | 3.45 / 5.08 | 1.34 / 3.03 | 4.72 / 9.04 | 2,126 |
| 46 AX102 | serial | 18.08 / 21.80 | 1.49 / 3.49 | 19.73 / 24.07 | 2,179 |
| none | prefetch | 3.48 / 4.65 | 1.36 / 2.71 | 4.78 / 6.95 | 879 |
| none | serial | 12.77 / 18.24 | 1.32 / 3.13 | 14.52 / 20.25 | 879 |

- Selection changed 30,390 of the 160,000 dev pairs (19.0%).
- W's search at the cap: 10.72 ms mean per query, 4 threads; V7 measured 10.47. Uncapped: 9.28 ms.

**Predictions:** 4 of 8 held. Every miss is the result doing better than predicted, except H7, which reads more.

| # | Prediction | Result | Held? |
|---|---|---|---|
| H1 | all stores exact, 0 shortcut differences | yes | yes |
| H2 | 250-266 B/page | 258.34 | yes |
| H3 | 8-30% of pairs changed | 19.0% | yes |
| H4 | selection mean / p99: 1.5-4 / 3-9 ms | 1.34 / 3.03 | **no** (mean lower) |
| H5 | capped prefetch gather + decode: mean 4-30 / p99 10-80 ms | 3.45 / 5.08 | **no** (lower) |
| H6 | capped serial gather + decode mean: 20-120 ms | 18.08 | **no** (lower) |
| H7 | 100-170 4 KB reads per request, capped prefetch | 266 (2,126 blocks of 512 B) | **no** (higher) |
| H8 | W capped: 10-20 ms | 10.72 | yes |

**Decision rule** ((user + sys) / requests at most 11.1 ms, or re-price):
- The process-level CPU is 11.4-13.0 ms per request capped and 11.0-11.9 ms uncapped, so the rule as written fails.
- That figure includes opening the 20 stores, which builds 257 decode tables each. Inside the request loop, the wall time per request is 4.7 ms (p50).
- **Re-priced as the rule requires**, with 2.41 + 12.3 ms of coordinator CPU per miss. The router fleet stays at 3 servers at 50 and 100 q/s, so **no price changes**: the same result as the earlier coordinator-×2 sensitivity.

**Disk.**
- Capped, a request reads about 1.09 MB: 266 pages of 4 KB for 160 records of about 258 B. Most of that is the store's offset and count tables, faulted in whole pages.
- At the 2× peak, 60 misses/s, that is about 65 MB/s per serving fleet: negligible against 6 GB/s per server.
