# Decision report 24D: the 24 Dec directive's ten questions

Written 23-24 Dec 2026 (UTC), while Astra was away. The directive is [docs/astra-directive-2026-12-24.md](docs/astra-directive-2026-12-24.md); the registry is E22.md, E23.md, E24.md, E20B.md and E25-DIAG.md, all frozen in 2cca935 before any run.

**Headline:**
- With the code-fact billing correction, E21-Q m4+C2 serves 100B pages at 50 q/s for **$26,697.03/month (46 + 7)**. The legacy bill is $29,825.67, and the correction removes 8 GPUs and the training line that the measured pipeline never calls.
- The fixed-fleet capacity under $30k rises from 53.4 to **76.3 average q/s in view A** (109.4 in view B). Under the combined stress it is 57.4 q/s.
- A 44-host variant with independent evidence placement prices at $25,963.16 nominal. It stays **conditional**: its store path is exact but loopback-only, one p99 gate failed, and it falls back to 46 hosts under the combined stress.
- **Quality levers found:**
  - a depth-320 judge pool for the deployed routed policy gains DL22 +0.025 [0.008, 0.045] and DL21 +0.014 [0.0003, 0.028] at 138M, for $28,203 (46 + 12) in the fixed profile;
  - **E23b's judged v1 trial met its registered adoption rule:** dev +0.0123, DL19 +0.024, DL20 +0.016.
    - Its matched control (the same number of extra ranges, in plain route order) does as well: dev +0.0149, DL19 +0.021, DL20 +0.013. So the threshold-guided *selection* is retired.
    - What survives is a larger routing budget. At 50 q/s it costs **nothing** ($26,697, 46 + 7, fixed profile), because storage sets the fleet there.
    - It lowers the under-$30k capacity to 64.8 q/s.
    - A flat +3 ranges (Q+3, no planner) does about as well (dev +0.0125, DL19 +0.016, DL20 +0.018) at the same work.
    - Its v2 transfer is the next registered test. v2's existing policies show the same direction.
- **Combined** (larger budget + depth 320, D8): on v2 at 138M it reaches DL21 0.650 and DL22 0.495, against the whole-shard ranker's 0.660 and 0.503, about 0.01 from own-ranker parity.
  - With Q+3's cost measured on the production shard (CPU ×1.353, reads ×1.28, p99 ×1.34-1.43), it costs **$31,873 (56 + 12)** at 50 q/s. That is over $30k, and under $30k only up to 46 q/s.
  - **Q+3 alone stays free at 50 q/s** ($26,697, 46 + 7) and dominates Q there. It is not robust to the combined stress ($33,172).
  - **Q+1** (dev +0.0056, DL19 +0.005, DL20 +0.010; CPU ×1.132) is the largest budget that stays under $30k in the combined stress ($29,502). It dominates Q in both cases.
- The larger budget passed its v2 transfer test: DL21 +0.0265, DL22 +0.002.
- The E21-λ controls (penalties × 0.5 and × 0.75) do not beat the flat +3 rule.

## 1. What completed, failed, was stopped, remains running or is blocked?

**GitHub runs:**

| Run | What | Commit | Duration | Result |
|---|---|---|---:|---|
| [51415028475](https://github.com/NishitVSP/searchEngine/actions/runs/51415028475) | E23a Tier A: 19 configs under the fleet RAM caps | 0ea1b6d | 32 min | success, analysed (9716b6d) |
| [51415558061](https://github.com/NishitVSP/searchEngine/actions/runs/51415558061) | E23a 20-partition repair capture | bbc7d7e | 21 min | success, analysed (3cb7697) |
| [51416246192](https://github.com/NishitVSP/searchEngine/actions/runs/51416246192) | E23 trace (partitions + merged shard) | 17ad1fc | 37 min | success, analysed (549ab6e, d7efcea) |
| [51417216869](https://github.com/NishitVSP/searchEngine/actions/runs/51417216869) | E22 build benchmark | 47b9e36 | 24 min | success, analysed (35a6d2c) |
| [51428007884](https://github.com/NishitVSP/searchEngine/actions/runs/51428007884) | E23b production replay | b4175c7 | | **running** |
| [51429726897](https://github.com/NishitVSP/searchEngine/actions/runs/51429726897) | E24 store capture | 70d6eef | | **running**. The first launch, 51429625391, was cancelled by me for two workflow fixes. |

**Local work:**
- E22 reconcile and manifest (79b4483);
- E24 placement solver (46eb134);
- E20b screen (3f0349c);
- E25 decomposition and D6 (a052a67, 27a7054);
- 953-shard stress simulation (5d9dde4);
- E23b offline planning (549ab6e);
- frontier (f4035cf, d7efcea);
- ledger (9a4ba6e).

**Done after the first draft:**
- the E23b v1 pilot: 14 v1 shards on the laptop, gates passed (e1f06bf);
- the 65,537+ tie test, which exposed and fixed order-dependent tie pruning (6e321f5);
- D7 (0c1f860).

**Also done:** the E23b judged trial (8460101) and its matched control (aad2940), on the laptop.

**Not started:** Tier B's instrumented live loop, and the Rust generator execution (`expand.rs`).

**Artifact deadlines:**
- Stage 5 indexes: 25 Dec 11:48:03 UTC. Only the running replay needs them.
- E13h prefix stores: 26 Dec 08:57:42 UTC. Only the running store capture needs them.
- v2 results: 6 Jan.

## 2. Which of the eight inherited GPUs and the training reserve are still required?

**None, in the code as built** (E22, [runs/phase24-dec/audit](runs/phase24-dec/audit)). The pipeline makes 0 page-encoder calls per page and 0 generative calls per query, and schedules 0 GPU training.

| Profile (view A, 50 q/s) | Bill |
|---|---:|
| legacy | $29,825.67 |
| fixed (−6 page-encoder GPUs, −2 navigation GPUs, −$600 training, with contingency) | **$26,697.03** (−$3,128.64) |
| maintained reserve (keeps the $600 training reserve) | $27,417.03 |

The legacy headline used 3 builders. The 2-builder itemization is $29,458.59.

**Build capacity** (measured on a 4-vCPU EPYC runner):
- complete build (lexical + k-th tables + range stats + WordPiece store): 1,472 pages/s, against 3,735 for the lexical build;
- 59% of the complete build is Python tokenization;
- an AX102 projection of about 10,000 pages/s is labelled and unmeasured, so the 3-builder bill stays primary.

**Missing functionality, named and unpriced unless stated:**
- spam and quality filtering;
- near-duplicate removal;
- link-text and homepage fields (priced at 22 B/page, absent from the production index);
- incremental updates;
- snippet serving.

## 3. What happened to the 40-shard repair bound?

- **Adversarial case:** 953 shards each return four tied documents of score 7 with certificate 7. The original score-only planner requests all 953. The corrected full key (−score × unit, shard ordinal, internal id, with a range's best tied id lo = r · ceil(docs/64)) requests 40. The fixture passes.
- **Proof conditions:**
  - a shard counts as proven only if it retains ≥ m fully scored hits whose m-th score is at least every certificate it emitted;
  - unproven shards are counted apart, and the hybrid planner reruns them without the floor (charged both passes).
- **Real data, 20 partitions × 1,000 dev queries:**
  - all eight planner replays are exact (1000/1000), with 0 bound violations;
  - m16 repairs 3.4% of shard-queries, at 4.7% of shallow CPU;
  - m4 repairs 95.6%: with 20 shards, S · m = 80 < K = 160;
  - the hybrid planner is adopted.
- **953-shard stress, a scenario rather than a measurement:**
  - repairs fall to 0.078 shards per query at m4 and 0.006 at m16;
  - a concentrated case gives 0.47 and 0.055;
  - no bound violation in 98,000 fan-outs.
- **Pricing charges:**
  - m16 its measured +4.7%;
  - m4 the count bound (40/953 shards at B0 cost);
  - the stress result is never substituted for either.
- **Huge ties:** a 70,000-tie test in reverse route order showed that B0 and the repair's tie pass kept the first-visited ties, not the global winners.
  - The cause: pruning skipped bounds equal to the k-th score.
  - The fix is tie-safe thresholds in `exact_ranges`.
  - Score lists are unchanged on 2000/2000 real queries, and boundary ties are now canonical on 1.8% of queries.
  - Evaluated documents +0.4%; CPU within noise.

## 4. What is Q+C2's actual online work under each cap?

**Measured on the merged 105M shard, 1,000 dev queries, fresh cgroup per config, paired fixed4-B0 at the same cap** (E23.md Tier A):

| Cap | Q+C2 CPU | Physical read | Read I/Os | p99 |
|---|---:|---:|---:|---:|
| 2,946 MiB | 6.35 ms | 2.27 MB | 554 | 30.3 ms |
| 2,774 MiB (44 hosts) | 6.34 ms | 2.31 MB | 565 | 30.1 ms |
| 2,653 MiB (42 hosts) | 6.60 ms | 2.27 MB | 553 | 31.9 ms |
| 2,388 MiB (42 hosts at 90%) | 6.78 ms | 2.50 MB | 611 | 35.2 ms |

**Measured, outside that CPU:** routing work of 0.51 ms per shard-query (features 0.34 ms, policy 0.172 ms). It is now charged.

**Repair traffic:**
- m4: a count-bound scenario;
- m16: measured on 20 partitions.

**Evidence fetch and retries:** measured by the running E24 capture.

**Modelled, not measured:**
- the AX102 per-core speed;
- 953-way network fan-out;
- builder throughput on AX102.

## 5. How often did E23 find a new relevant document, displace one, or choose no expansion?

**v1 pilot** (14 shards, 400 screening train2k queries):
- 17 train-relevant passages entered the top 160 and 2 left: **net +15**, against the gate of ≥ 4;
- R@160 rose from 0.607 to 0.642;
- pools changed on 79% of queries;
- the B0 CPU upper bound is 1.20×.

**Judged trial** (dev1k, DL19, DL20; MiniLM over global top-160 pools):

| Set | Q | E23b | Control C-prefix (same extra-range count, route order) |
|---|---:|---:|---:|
| dev MRR@10 | 0.3290 | 0.3413 | **0.3439** |
| DL19 nDCG@10 | 0.6973 | 0.7209 | 0.7186 |
| DL20 nDCG@10 | 0.6478 | 0.6636 | 0.6607 |

- E23b − control on dev: −0.0026 [−0.0087, +0.0033].
- **No component beat the strongest equal-resource control,** so threshold-guided selection is retired by the registered rule.
- The control's gain is E21-Q's under-budgeting. At +19.5% work, it is free at 50 q/s on the frontier.

On production (20 FineWeb partitions), the replay changes the global top 160 on 88-90% of queries, with 33-43 new entrants, at a B0 CPU upper bound of 0.94-1.02×. The offline plan, with the global T from round one:
- admits 2.5-3.1 tail ranges per shard-query;
- admits none on 21-24% of shard-queries, and none for 6.5-8.7% of queries;
- finds 65-79% of the needed posting pages already requested by C2 and the domain scan, so the reuse claim holds.

Still to come:
- whether the global top 160 changes, with CPU, from the running replay;
- the quality metrics, which need the v1 pilot.

No component has yet beaten an equal-resource control.

## 6. Does E24 fit two full copies at 44 or 42 hosts with the actual other roles?

**Arithmetic and per-host cost:**
- 44 hosts fit with 0.38 TB per coordinator (42 backups), robust to +3% shard size;
- 42 hosts need 2.331 TB per coordinator and fail at +1%;
- 40 hosts are infeasible;
- every single-host failure keeps a readable copy of every shard, with ≤ 3 extra primaries per surviving host;
- per-shard CPU, reads and p99 at the 44-host cap equal the uncapped values.

**What fails first:**
- under the combined stress, the 90% RAM floor forces 46 hosts;
- under +5% shard size, 44 hosts are infeasible.

**Store path** (e24-store, two runs on one runner, owners as separate processes):
- 0 sequence changes in 452,216 checked sequences, including all failover paths and the coordinator-held backup;
- both copies readable, and no drops;
- healthy p99 equals the matched control on two traces (1.00×) but is 1.78× on the Q+C2 trace in one run (p50 1.08×);
- failover never raised p99, but that comparison is order-confounded;
- rebuild streaming triples p99 (31.6 → 94.8 ms), so rebuilds must be throttled.

**The 44-host bill stays conditional:** the evidence is loopback-only, one p99 gate failed, and the combined stress needs 46 hosts anyway.

## 7. Can E20b save a GPU at 70 misses/s?

**No. The eighth GPU remains preferable.**
- C0 reproduces E20 exactly.
- Measured four-way splitting (C1) is worse at the peak: 369.5 ms against 332.8 ms worst-seed p99 on 7 GPUs, and a sustainable rate 1-2% lower.
- An optimistic packing/splitting bound (exact quarters, no barrier, all padding removed) still fails on 7 GPUs at 70/s (257.9 ms).
- A real cross-request packer is bounded by the measured 2.7% padding, below the +5% bar.

Per-seed values are in E20B.md.

## 8. How much of DL22's decline comes from missing candidates, routing and ranking?

From 3M to 138M, J_Q falls 0.116: −0.072 per decade [−0.097, −0.047].

| Term | Change per decade |
|---|---|
| Candidate shortfall of the full-domain top 160 | **+0.107** [+0.085, +0.131] |
| Routing | +0.017 [−0.003, +0.039] (not significant) |
| Ordering loss | −0.053 (shrinks, with less to order) |

**The ladder is judged-enriched:**
- the judged share of Q's pool falls from 63% to 29%;
- 9.6% of the 138M top 10 is unjudged;
- so the slope overstates the production loss.

**Ruled out:**
- duplicates: about 1 near-duplicate pair per query at every size; the official class mapping is absent, so D4 is not evaluated;
- evidence length: 0.04% of candidates exceed 240 WordPieces.

**Depth:**
- depth 320 raises the 138M oracle by 0.068;
- the judge then gains **+0.036 on DL22** [+0.016, +0.058] and nothing on DL21, for the exhaustive H domain;
- **for the deployed routed E21-Q**, it gains DL22 +0.025 [+0.008, +0.045] and DL21 +0.014 [+0.0003, +0.028] (D7).

## 9. The frontier

Full table: [runs/phase24-dec/frontier/frontier-24d.md](runs/phase24-dec/frontier/frontier-24d.md); capacity: [capacity-24d.md](runs/phase24-dec/frontier/capacity-24d.md).

The fleet must satisfy both cost views, with the reliability contract throughout: 2 copies, 2× peak, one judge GPU down, bursty H2 arrivals, judge p99 < 250 ms. Routing work and repairs are charged.

| Architecture, profile | 50 q/s | 75 q/s | 100 q/s | Max q/s < $30k (A / B) | Combined stress at 50 | $/M queries at 50 / 100 |
|---|---:|---:|---:|---:|---:|---:|
| m16, legacy (historical primary) | $29,826 (46+7) | $38,504 | $47,483 | 51.5 / 51.5 | $34,099 | 230 / 183 |
| m4+C2, legacy | $29,826 (46+7) | $32,631 | $40,141 | 53.4 / 53.4 | $30,428 | 230 / 155 |
| **m4+C2, fixed** | **$26,697 (46+7)** | **$29,502 (52+9)** | $37,012 | **76.3 / 109.4** | $27,299 | 206 / 143 |
| m4+C2 at 44 hosts, fixed (conditional) | $25,963 (44+7) | $29,502 | $37,012 | 76.4 / 107.4 | $27,299 (46+9) | 200 / 143 |
| m16, fixed | $26,697 | $35,375 | $44,354 | 60.4 / 60.4 | $30,970 | 206 / 171 |
| m4+C2 + judge depth 320, fixed (D7 quality; K = 320 shard CPU assumed +20%) | $28,203 (46+12) | $35,280 | | 61.1 / 80.9 | $32,776 | 218 / |
| **m4+C2 + Q+3 budget, fixed** (v1: dev +0.0125, DL19 +0.016, DL20 +0.018; v2: DL21 +0.027, DL22 +0.002; production CPU ×1.353) | **$26,697 (46+7)** | $36,109 | | 59.4 / 87.6 | $33,172 | 206 / |
| m4+C2 + Q+1 budget, fixed (v1: dev +0.0056; CPU ×1.132) | $26,697 (46+7) | $31,704 | | 67.8 / 99.8 | **$29,502** | 206 / |
| m4+C2 + Q+2 budget, fixed (v1: dev +0.0113; CPU ×1.248) | $26,697 (46+7) | $33,907 | | 64.1 / 93.1 | $30,970 | 206 / |
| m4+C2 + Q+3 + judge depth 320, fixed (v2: DL21 0.650, DL22 0.495; K = 320 CPU +20% labelled) | $31,873 (56+12) | $42,622 | | 46.1 / 69.0 | $39,384 | 246 / |

**Binding resources:**
- at 50 q/s: storage/placement for servers, and the bursty-peak queue with one GPU down for GPUs;
- at 75-100 q/s: CPU for m4, disk bandwidth for m16;
- disk at 2 GB/s per host would cost +$8.8k at 50 q/s.

**Smallest unresolved uncertainty:** the E24 store-path p99 under a lost primary, which decides 44 against 46 hosts.

The quality axis is unchanged: E21-Q's dev MRR@10 is 0.327.

## 10. Predictions, reproduction, follow-up

**Predictions this round:** 52 evaluated, 37 held and 15 missed (LEDGER.md rows 239-290). Ledger totals are 290 / 207 / 83.

| Status | Predictions |
|---|---|
| Missed | A4 (build ratio), R2 and R4 (m4 at 20 shards), X2 (admissions above the interval), X3 (pools changed on 88-90%, not 8-55%), X5 (dev gain +0.0123, just above), the control's dev gain (+0.0149, above), D1 and D2 (the DL22 oracle fell more than forecast), D6 (DL22 depth gain larger than forecast) |
| Pending | X4 CPU (the generator execution is not built; selection retired) |
| Not evaluated | J-P1, J-P2, D4, X4 reads |

**Reproduction:** [docs/REPRODUCE-24D.md](docs/REPRODUCE-24D.md).

**Recommended follow-up:** a 14-shard v2 run with the larger routing budget and depth-320 judging together.
- Both levers are measured separately: v1 for the budget, v2 for depth.
- The budget lever is free at 50 q/s.
- The run would give the transfer test and the combined point on the frontier in one pass.

**For a hiring engineer.** Clone the repository and run `python -B -m unittest python/test_costs.py`, which checks the bill itself:
- the legacy total is $29,825.67 for 46 servers and 7 GPUs;
- the fixed profile is exactly $3,128.64 lower at the same counts.

Then download the public artifacts of run 51415558061 and run `python python/e23_sim.py run …`. At S = 20 it reproduces the real planner's 19.10 and 0.676 repaired shards per query. Every number in this report traces to a committed script and a public run. Every forecast was committed before its run (2cca935, a052a67), and the 7 misses are published beside the 12 hits.

---

## Correction, 24 Dec 2026, 03:40 UTC (directive 24E §2; the text above is preserved unchanged)

**1. Equal-depth parity: the DL22 near-parity claim is retracted.** The report compared Q+3 at depth 320 with H at depth 160, which are differently budgeted. At equal depth, H/320 is MiniLM over the full-domain BM25 top 320 (runs/phase24-dec/dl22/e25-depth.json):

| Set | H/320 | Q+3/320 | Full-set H − Q+3 if the missing queries are completed (coverage bounds, not CIs) |
|---|---:|---:|---:|
| DL21 | 0.65798965 on 52/53 | 0.64998423 on 53/53 | −0.00441 to +0.01446 (unresolved) |
| DL22 | 0.54003236 on 75/76 | 0.49537987 on 75/76 | **+0.03091 to +0.05722** |

Even the most favourable completion leaves DL22 at least 0.031 below the same-depth whole-shard ranker. The "about 0.01 from own-ranker parity" statement holds only against H at depth 160. Additivity of the budget and depth effects is **not established**: they were measured on different query subsets. Their interaction is estimated in E26 (§5).

**2. Cohorts:**
- The v1 routing-increment results are **dev1k (the first 1,000 dev queries) on the 14-shard layout**, with Q at 0.3290 there. They are not all 6,980 dev queries on the original single-index layout.
- 0.0125 must not be added to the separate single-index 0.3272.
- On v2, Q+3's DL22 gain of +0.0020 has a paired interval of [−0.0124, +0.0151], consistent with either sign. The registered average transfer rule passed through DL21.

**3. Costs:** Q+3 needs about **36% more measured first-stage CPU, 28% more physical reads and 34-47% higher shard p99.** The fleet is unchanged only at the stated operating point (50 average q/s, nominal).

| Fixed profile, view A | Q | Q+1 | Q+2 | Q+3 | Q+3 premium |
|---|---:|---:|---:|---:|---:|
| 75 q/s nominal | $29,502 | $31,704 | $33,907 | $36,109 | $6,607 |
| 100 q/s nominal | $37,012 | $39,949 | $42,886 | $45,088 | $8,076 |

**4. Capacity:**
- 76.3 and 59.4 q/s are **maximum average rates on fleets resized below a spending limit**, not the throughput of one 46+7 deployment.
- For the fixed 46+7 fleet, E20's seven-GPU check carries 64.0625 peak misses/s, which is 53.3854 average q/s at a 40% cache, before other limits. Per-policy fixed-fleet limits are computed separately in 24E, as labelled projections.

**5. DL22 diagnosis wording (E25-DIAG):**
- The decomposition identifies the decline in known relevant candidates on these subsets. A judgment-enriched ladder cannot establish the magnitude or the direction of the bias on the open web.
- Official nDCG with missing judgments is **not necessarily** a lower bound on fully judged nDCG, because IDCG can change too.
- A flat top-10 shingle count does not rule out duplicates in the top 320.
- The length result holds for these passages only.
- D4 stays unevaluated.

**6. Reconciliation:**
- The authoritative 24D counts are **37 held of 52 evaluated (15 missed); cumulative 207 of 290 held.**
- Statements in the report body such as "running", "still to come" and "next registered test" reflect the time of writing. All 24D runs have completed.
- **Two D8 bills:**
  - $29,671 is the earlier estimate, made with a routing proxy (+19.5% work, from v1 shards);
  - $31,873 is the later scenario, with Q+3's routing cost measured on the merged shard.
  - Both carry an unmeasured +20% for K = 320.
- **X4 CPU** is untested and retired: the threshold-guided selection was retired, so no generator execution is planned.
- **Not built:** the Tier B instrumented live loop and the generator execution (`expand.rs`). Not all originally proposed work was implemented.
- **$26,697** is a **projection for the measured scope**, including three builders. Spam filtering, some navigation fields, online updates and snippets remain incomplete.
- **AX102 builder capacity** cannot be inferred from runner thread counts. The "~10,000 pages/s" figure in E22 is withdrawn as an estimate, and 2×/3×/4× sensitivities replace it.
