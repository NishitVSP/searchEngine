# Decision report 25A (24-25 Dec 2026)

Directives: [overnight cover](docs/astra-directive-2026-12-25a-overnight.md), [25A](docs/astra-directive-2026-12-25a.md), [24F original](docs/ASTRA-24F-Which-128-Should-MiniLM-Read.md). Sources are verified by `python -B python/verify_sources.py`. Registry: [REGISTRY-25A.md](REGISTRY-25A.md), [E27.md](E27.md) and [docs/registry-25a.json](docs/registry-25a.json). Kickoff was 17:10 UTC; registration round 25A.0 is abf022b at 17:33 UTC.

## One line per result

- **24F ran as E27, and its first gate did run.** The original file was verified (72,339 bytes, SHA-256 5d0f396a…).
  - **A passed:** 99.7% of queries have ≥ 64 packet extras; tail recovery .652; relevant tail recovery .773.
  - **B passed:** the true-credit oracle is +.0413 MRR over H.
  - **C passed:** Credit is +.0123 over H160 and +.0022 over the LambdaRank C\* on the 400.
  - **First stop: the v1 mechanism gate.** On dev, Credit − C\* is −.0027 [−.0051, −.0005]; the gate requires ≥ +.001 with a lower bound > 0. The new loss is retired, and there is no v2.
  - **Gate D, run as a measured description, fails.** The Python feature + LightGBM step adds 127 ms per request (S2 138.8 ms against 8-22), so no 6-9 GPU count meets the p99 rule. With that step set to 0 ms, the selection would save one GPU at 50 q/s ($26,396 vs $26,697).
  - 10 of the 23 forecasts held (A1-A3, B1-B3, C1-C3, S4), and C6, S2, S5, S6 and S7 missed. C4, C5, C7-C9 are gated off; C10 is unavailable; S1 and S3 were not measured.
- **E29a pooled bound** (View A, 46 hosts, 2× peak): even with free rejection, 6.0% of requests miss 500 ms and 3.1% miss 1,000 ms. At 52 hosts it is 1.3%. N01-N03 held.
- **E29c replay.** At 46 hosts under View A, the index CPU runs at 100-102% during the 2× peak, so the first-stage p99 is 6-38 s. The rotation (B) is exactly balanced and cuts the 48-host p99 by 12% against alternating banks (B/A mean .877, descriptive). With σ = .75 the ratio is .898 (N05 held). Under View B the fleet runs at 64%, with a p99 of 160-210 ms.
- **E29 end-to-end** (first stage → coordinator → 7 judge GPUs). Under View A, no tested fleet up to 56 hosts meets a 500 ms p99 (56 hosts: 578-654 ms); 54 hosts meet 1,000 ms. Under View B, 46 hosts meet 500 ms (234-264 ms). The held-out seeds 25001-25005 confirm it: View B at 46 hosts gives 233-253 ms, View A at 54 hosts 759-960 ms. With one index host lost, View A at 46 hosts goes unstable (p99 76-121 s, hottest host at 106%) and needs 54 hosts (p99 0.9-1.9 s); View B at 46 hosts holds 182-233 ms. Fan-out rises from 23.6 to 34.3 hosts.
- **E30 evidence excerpts** (SQuAD 2.0 dev, 5,928 answerable questions). The new two-span selector covers .674 and **fails its gate**: −.035 against contiguous BM25 (.709) and −.051 against split BM25 (.725). The selection claim is retired. N08 and N09 held; N10, N11 and N12 missed; N13 is gated off.
- **Queue guard** (common random numbers, ±1 misses/s band, held-out seeds). J1: 100 q/s at depth 160 needs **12** GPUs, so 11 is not robust. J2: depth 224 under stress needs 13. J3: the 7-GPU fleet guards 61.5 misses/s, about 51.25 average q/s. All three held.
- **Reviewer path.** `python3 scripts/verify.py` passes 40/40 checks (35 at 06510d1 in CI; the five live, Gate D and E28 claims were added at the end of the round). The runner benchmark measured D1 .42 s, D2 .094 s and D3 .78 ms; all three are descriptive because a laptop preview was seen first.
- **Genuine prefix128** (cached 24E lists). Q+3: dev −.0045, DL20 −.0110, DL22 −.0017. Q: dev −.0026. P1-P4 held. It misses the dev ≥ −.002 bar, so no 160 row is replaced. Its K128 CPU was measured on the 105M shard: shallow 1.004×, B0 0.957× (P5 and P6 held).
- **E28 second-largest-attenuation reserve.**
  - **Training passed:** on the 1,600, it is +7 net solved over plain BM25/160 (1,067 vs 1,060; R2 held), with recall .6629 vs .6585 and the bounded reserve identical to the full one.
  - **The locked 400 failed:** 245 = 245 solved, recall delta .0000 [−.0125, +.0125] (R4 held).
  - **Not promoted.**
- **Live 160 path** (14 Rust shard servers, Python coordinator, real MiniLM judge, laptop).
  - The certified head equals the offline exact top 160 on all 4,800 validation requests.
  - **L1 held:** p99/median 3.2-4.5× at 2 misses/s.
  - **L2 missed:** with the registered fp32 reference judge (310 ms per request), 5 misses/s overloads the GPU, and no request finishes within 1 s.
  - **The judge the bill prices** (fp16 E16-opt, 82-93 ms; descriptive arm) completes 100% within 1 s at 5 misses/s, with p99 0.29-0.51 s. Its MRR@10 is within −.0004 [−.0013, +.0002] of fp32.
  - **Two-child serving: not built** (§8).

## Credibility check

Run `python3 scripts/verify.py` from a clean clone (Linux or WSL, Python 3 and Rust; no account, corpus, GPU or sudo). CI runs the same command on every push. Most recent passing run: 06510d1, run 51637994007.

**Claims (26 checks):**
- 18 manifest values from the committed result files ([docs/evidence-25a.json](docs/evidence-25a.json): file, LF-normalized SHA-256, JSON path, units, tolerance);
- two tamper cases, which must fail;
- the 50/75/100-q/s and stress bills recomputed from the audited inputs. This is a replay of the cost arithmetic, not a benchmark re-run.

**Local (14 checks):**
- 256 generated pages are parsed by the crawler's own HTML step (`crawl parse`), indexed as 8 shards, merged, and stored with zstd;
- `se verify` reports 0 mismatches;
- `se search` ranks the unique fact first;
- `se serve` on loopback returns evidence whose UTF-8 byte offsets round-trip, including multi-byte text;
- an update (changed fact, added URL, removed URL) goes through parse, build, swap and visibility;
- 30 alternating snapshot swaps under concurrent reads show no mixed or stale generation;
- rollback works, and an interrupted build is rejected.

**A returned excerpt** (a generated fixture, not web data):

```json
{"query": "velmora observatory founding year", "generation": "g1",
 "hit": {"rank": 1, "id": 7, "url": "https://fixture.test/observatory/7",
  "evidence": " narrow old northern narrow quiet narrow. Visitors note the observatory path near marker 49. The founding year of Velmora observatory is 1874.",
  "evidence_start": 264, "evidence_end": 406, "offset_unit": "utf8_bytes"}}
```

**Before and after the update.**
- Generation g1 answers 1874. After the swap, u1 answers 1921, the added page 256 appears, and the removed page 200 no longer does.
- Stamps from fetch acceptance: parsed +14 ms, built +109 ms, swapped +112 ms, visible +113 ms.
- This is a small full-snapshot replacement, not an incremental 100B updater.

**The first stage missing from a fully live path** is the routed 14-shard retrieval with live E17 certification and repairs in one process. Everything after it exists, and the real judge runs only in the offline gates. See §8.

## Capacity vs response time (E29, simulated)

**The 46-host assumption.**
- View A's CPU work per miss is W = 16.056 core-s. At 46 × 16 × 1.31 = 964.16 effective cores, the fleet carries 60.048 misses/s at the 2× peak, against 60 offered: 99.92% utilization.
- View B's W is 10.213 core-s, giving 64% utilization.

**Hottest host.**
- Alternating full banks put 966/953 = 1.0136× the mean on the heavy hosts.
- The rotation balances exactly: 953 tasks per host per 46 misses.
- Its mean fan-out is 23.565 hosts, about 2.46% more messages.

**Replay at 48 hosts, View A, mean of five seeds.** First-stage p99:

| Schedule | p99 |
|---|---:|
| A, alternating banks | 3,158 ms |
| B, rotation | 2,768 ms |
| C, coin | 3,454 ms |
| Pooled | 2,754 ms |

**End-to-end p99 by host count** (rotation, 7 judge GPUs, all five seeds):

| Hosts | View A | View B |
|---:|---:|---:|
| 46 | 6.3-16.4 s | 234-264 ms |
| 48 | 2.0-4.0 s | 229-258 ms |
| 50 | 1.2-2.1 s | 225-253 ms |
| 52 | 0.86-1.12 s | 226-254 ms |
| 54 | 0.69-0.83 s | 223-252 ms |
| 56 | 0.58-0.65 s | 221-249 ms |

**What extra hosts cost.** At the historical unit price, a pair of AX102s is $734.16/month: +2 hosts $734, +4 hosts $1,468, +6 hosts $2,202. Meeting a 1 s p99 under View A takes 54 hosts, +8 or $2,937/month, which puts Q+3/160 at about $29,634.

**Decision.** Rotation is promoted **only as a scheduling candidate, under View A**:
- it improves the 48-host p99 by 12% (≥ 5%) and loses no capacity;
- fan-out is ≤ 24;
- no shard is lost or duplicated (checked over the cycle).

Under View B it gains only 1-4%. The $26,697 capacity row is unchanged, but README now carries the scope qualifier: the bill sizes index CPU at the 2× peak with no queueing headroom in View A.

**What kind of evidence this is.** Simulated: the queue and fleet. Measured: the per-request coordinator and service costs, and W's inputs. Unsupported: real 953-way network fan-out, disk stalls, one-host loss (not run), and snippet service in the 100B model.

## Evidence delivered (E30)

| Arm | Coverage |
|---|---:|
| Article lead | .030 |
| Hit density | .535 |
| Contiguous BM25, 96 words | .709 |
| Split BM25, 2 × 48 | **.725** (best control) |
| New two-span selector | .674 |
| Production 280-byte window | .529 (at its own budget, about 45 words) |

- **Paired article-cluster intervals:** selector − BM25 −.035 [−.043, −.026]; selector − split −.051 [−.061, −.040].
- **Sizes:** about 611 bytes and 96 words per excerpt (p99 712-728 bytes). The production window is 280 bytes.
- **Where the text comes from.** The excerpt reads the stored page text: the text store line of the bill and the bundled 20 core-ms/query coordinator allowance. Request-time HDD reads are not established (cover §E30).
- **A win and a failure.** The candidate does beat the lead (+.644) and hit density (+.140). It loses to both BM25 controls, so the claim is retired.

## Status

| Item | Value |
|---|---|
| Registration commits | abf022b (25A.0), 36f98dc (25A.1), 238d75e (25A.2), 1493aeb (25A.3), 372ad36 (25A.4), 92569a2 (25A.5), a166199 (25A.6), a0e1f27 (25A.6b) |
| Results | runs/phase25a/{e27, e27/gated, e28, e29, e30, prefix, live160, verify} |
| Laptop | WSL with 2-4 GB peak (the live loop 1.4-2 GB); RTX 3050 at about 2.3 GB for the judge; under 1 GB of new data |
| Runners | e29 (3 + 1 + 1 jobs), e30, verify-bench, e26-depth (P5/P6), CI |
| Blockers | see §8 |
| Last verified commit | a0e1f27 (CI run 51660276893, success); this report's own commit follows it |
| Recommended next decision | which CPU view is right (§8) |

## 1. What a reviewer can verify now

**Commands.**
- `python3 scripts/verify.py` runs the claims and the local fixture: index, search, serve, evidence, update and rollback.
- `python3 scripts/verify.py --claims-only` needs no Rust.

**Where it runs.** In CI on every push (run 51637994007 on 06510d1, and every later commit), and on a free 4-vCPU runner (verify-bench run 51637890303).

**Measured on the runner:**
- five complete fixture checks with one update each: median 0.42 s;
- 30 alternating snapshot swaps: p95 fetch-to-visible 0.094 s;
- 1,000 loopback requests with ten snippets: p95 0.78 ms.

D1-D3 are descriptive because a laptop preview was seen first.

**What ran in each mode:**
- **Claims:** hash and value checks, plus the cost replay. No benchmark is re-run.
- **Local:** the real Rust index, merge, store, `se verify`, `se search`, `se serve`, `crawl parse` (the crawler's own HTML step) and the generation swap. On 256 generated pages only.
- **Live 160** (§4): Rust shard servers, Python coordination, the real MiniLM judge, on the 14 v1 shards.

## 2. What became of 24F

**The original and its registration.** 72,339 bytes, SHA-256 5d0f396a…; the committed copy restores the digest. Registered at abf022b (17:33 UTC), with Gates B/C at 36f98dc and the v1 test at 372ad36.

**Forecast states.** E27.md and docs/registry-25a.json are the source.
- Held: A1-A3, B1-B3, C1-C3, S4.
- Missed: C6, S2, S5, S6, S7.
- Gated off: C4, C5, C7, C8, C9, because v2 is not eligible.
- Unavailable: C10 (no body-only v1 pools).
- Not measured: S1 (identical shard passes; merge not timed) and S3 (no physical I/O counters).

**Gates.** A, B and C passed. **The first gate to fail was the v1 mechanism gate**: dev Credit − C\* = −.0027 [−.0051, −.0005], against a requirement of ≥ +.001 with a lower bound > 0.
- Known positives on the 400: Credit's selection holds 1.016× H160's.
- 8 queries gain a positive from outside H in the final ten.
- On the 1,600, the true-credit oracle brings 56 queries a new top-ten positive.

**Did Credit beat C\*?**
- On the 400: +.0022, not significant.
- On v1 dev: −.0027, significant against Credit.
- The preselected LambdaRank control (and Teacher, +.0055 over H160 on dev) win.
- The new loss is retired. Packet reuse itself is what gains: every reserve-reading selector beats H160, and judging all of P is +.0095.

**Genuine prefix128 control** (separate from E27): P1-P4 held, and it does not replace any 160 row.

## 3. How much relevance is still missing

Same ranker and depth, 14-shard v1 (24E):

| Cohort | Gap H − Q+3 | Exhaustive BM25 at 160 vs Q+3 |
|---|---:|---|
| Dev MRR@10 | .022 | .3739 vs .3520 |
| DL19 nDCG@10 | .031 | |
| DL20 nDCG@10 | .031 | |
| DL21 nDCG@10 (138M) | .030 (160), .014 (320) | |
| DL22 nDCG@10 (138M) | .036 (160), .047 (320) | |

- On the original single-index layout, Q+3 reaches parity on DL19 (.7427 vs .7424) but not DL20.
- **The 0.010 own-ranker objective is still unmet** on every cohort except single-index DL19. 25A's cheapest lever to narrow it was packet reuse: with the Teacher control it closes about a quarter of the dev gap, but that control is not registered for promotion.
- E25's decomposition: the candidate shortfall rises +.107 per decade on its enriched ladder, and the grade-2+ recall of Full/160 on DL22 at 138M is .163.
- E28 targets exactly that shortfall (§7).

## 4. How fast the system actually ran

**Live 160 path** ([REGISTRY-25A.md](REGISTRY-25A.md), "Live 160 results"; [runs/phase25a/live160](runs/phase25a/live160)).

**What ran.**
- 14 `se e17-serve` processes, one per v1 shard. They do the C2 shallow pass, then exact repairs.
- The Python coordinator applies the E23 keyed certificate and merges to the certified top 160.
- Evidence comes from a materialized subset, then one MiniLM batch.
- Open-loop exponential arrivals; 200 warm-up requests, then the 400; three seeds per rate.

| Arm | Misses/s | Client p50 | p99 | Within 1 s | GPU per request | Shallow + repair |
|---|---:|---:|---:|---:|---:|---:|
| fp32 reference (registered) | 2 | 424-473 ms | 1.36-2.14 s | .86-.92 | 290 ms | 15 ms |
| fp32 reference (registered) | 5 | 44-49 s | 67-72 s | **.000** | 313 ms | 13 ms |
| fp16 serving judge (descriptive) | 2 | 107-130 ms | 314-394 ms | 1.000 | 91 ms | 17 ms |
| fp16 serving judge (descriptive) | 5 | 109-112 ms | 291-514 ms | 1.000 | 82 ms | 15 ms |

**Checks.**
- Certified heads equal the offline exact heads on 4,800 of 4,800 requests, with zero errors and zero stale replies.
- A stalled shard and a killed shard each give an explicit error, never a partial ranking.

**Reading it.**
- Retrieval is about 15 ms of each request; the judge is the rest.
- The fp32 eager path is the quality reference, at 3.2 requests/s per laptop GPU.
- The fp16 compiled path is what the cost model prices. At the same 400 heads it gives MRR@10 .3066 against fp32's .3070 (−.0004 [−.0013, +.0002]), with the same top-ten set on 398 of 400.

**Not covered.**
- Network (pipes on one machine).
- The online router (routes precomputed).
- A full evidence store.
- The Rust E20 coordinator.
- Scale beyond 8.8M passages.

**Local fixture** (loopback, 256 pages): client p95 0.78 ms. Stages per request: search 0.03 ms, store 0.07 ms, snippet 0.29 ms.

**Stale-generation tests:** 4,648 concurrent reads across 30 swaps with zero mixed or stale results; rollback and the rejected interrupted build both pass.

## 5. What changed at the queue boundary

**Historical point rule** (AUDIT-24F): 11 GPUs at 100 q/s (depth 160); 12 under stress at depth 224.

**25A guard** (common random numbers, ±1 band, held-out seeds 25001-25005):
- J1: 12 GPUs at 100 q/s (depth 160);
- J2: 13 under stress (depth 224);
- J3: the 7-GPU fleet guards 61.5 misses/s, about 51.25 average q/s.

**What follows.**
- The robust counts are the ones billed: Q/160 at 100 q/s is $37,012 (70 + 12), not $36,711.
- The nominal 50 q/s rows are unchanged.
- The fixed 46+7 fleet carries Q+3 to 50.04 q/s (CPU, view A) and Q / Q+1 to 51.25 q/s by the guarded judge limit (52.72 at the old crossing).

**Hardware transfer.** GEX45 and AX102 timings stay projections.

**Both cost views carry everything forward.** E29 shows view A's CPU has no headroom at the 2× peak, which drives every latency number in §6.

## 6. Which operating points win

Each row uses one route, depth, admission policy, queue and fleet for both quality and price.

| Load | Configuration | Quality: dev / DL19 / DL20 / DL21 / DL22 | Bill (hosts + GPUs) | $/M | Binding | Latency evidence |
|---|---|---|---:|---:|---|---|
| 50 nominal | Q+3/160 | .3520 / .7129 / .6660 / .6318 / .4669 | **$26,697** (46+7) | 206 | CPU (view A) | view A no burst headroom; view B e2e p99 0.23-0.26 s |
| 50, quality | Q+3/320 | .3625 / .7193 / .6793 / .6496 / .4916 | $29,539 (48+14) | 228 | GPU queue | two-child serving unbuilt |
| 50, stress | Q+1/160 | .3455 / .7027 / .6573 / .6125 / .4632 | $28,768 (50+9) | 222 | CPU | |
| 50, view-A 1 s p99 | Q+3/160 on 54 hosts | as Q+3/160 | ≈ $29,634 (54+7) | ≈ 229 | latency (simulated) | e2e p99 0.69-0.96 s incl. held-out |
| 75 nominal | Q/160 | .3404 / .6973 / .6478 / .6062 / .4643 | $29,502 (52+9) | 152 | CPU | |
| 100 nominal | Q/160 | as above | $37,012 (70+12, guarded) | 143 | CPU | |
| 100, stress | Q/160 | as above | $45,991 (92+15) | | CPU | |

**Fixed 46+7 versus resized:**
- the fixed fleet carries Q+3 to 50.04 q/s;
- resized fleets under $30k reach 58.7 q/s (view A) and 87.4 (view B) for Q+3/160, and 76.0 and 109.4 for Q/160 (table path).

**Nothing changes at 50 q/s.** No learned or prefix row qualifies there.

**The learned 128 row** (Q+1 route, retained 160, gather 320, judge 128; Gate D, descriptive):

| Feature-step cost | Quality (dev / DL19 / DL20) | 50 q/s | 75 q/s | 100 q/s | Fixed 46+7 (A / B) |
|---|---|---:|---:|---:|---:|
| Measured Python, 127 ms | .3466 / .7070 / .6639 | no feasible count | no feasible count | no feasible count | 0 / 0 q/s |
| 0 ms (sensitivity) | same | $26,396 (46+6) | $31,403 (58+8) | unresolved | 61.3 / 66.2 q/s |
| Q+1/160 control | .3455 / .7027 / .6573 | $26,697 (46+7) | $31,704 (58+9) | $38,914 (76+11) | 52.7 / 52.7 q/s |

The learned row's quality is lower than the LambdaRank control's (dev .3493), which is why it stopped. It is not a candidate at any load.

## 7. E28

The question: **can a near-miss outside the first 160 overtake the cutoff document in two different ways?**
- **Method.** E28 uses the second-largest pairwise attenuation, an exact bound in rationals, to decide how far past 160 to look. It then fills 16 slots of the final 160 from the reserve.
- **Pilot:** survived (R1 6.545, R3 .555).
- **Steps 3-5:**
  - training passed (+7 net; R2 held);
  - on the locked 400 it ties plain BM25/160 exactly (245 solved each; R4 held at 0.0), so the gate failed;
  - it beats the coverage control (+.010 recall, interval above 0), which was not the selected control.
- **Where the reserve could end:**
  - it is provably complete by rank 320 on 55-57% of queries;
  - 174 of the 400 need exact scoring beyond 320;
  - the examined depth reaches 1,000 at the 95th percentile.
- **Cost:** reserve CPU is 122 ms p50 in Python; it was never priced.
- **Verdict:** no serving change. The bound itself (complete-by-320 on half the queries) is a reusable result for any deeper-candidate study.

Details: [REGISTRY-25A.md](REGISTRY-25A.md), E28 section.

## 8. What remains modelled or missing

**Modelled:**
- 953-way network fan-out, AX102 and GEX45 timings, cache behaviour, production refresh, full judge reliability;
- the end-to-end latency at 100B (E29 is a CPU queue simulation, with no network or disk stalls).

**Missing or unbuilt:**
- the Rust E20 live path: the live 160 loop uses a Python coordinator over Rust shard servers;
- the two-child 224/320 serving path: not started, since its live 160 prerequisite finished at 21:15 UTC with too little window left to register and build it;
- a native feature path for any learned selector (Gate D);
- a public server;
- spam and near-duplicate policy;
- continuous incremental updates (only full snapshots are swapped).

**Relevance scope.** Judged benchmark subsets, not open-web quality.

**Artifact decision.** The e13h-results preservation copy (artifact 17754933914) was deleted as decided; no other artifact was touched. admit24f now rebuilds queries on the runner.

**Failed predictions this round:** N10, N11, N12, C6, S2, S5, S6, S7, L2. **Stopped work:** E27 after the v1 mechanism gate; the E30 selection claim; prefix128 as a replacement.

**Pending jobs:** none. Every GitHub run of this round finished (runs/phase25a/manifest.json), and no local job is running. **Last verified commit before this report:** a0e1f27 (CI success).

**Recommended next decision: which CPU view is right?**
- View A (16.06 core-s per miss) and view B (10.21) decide between 46 and 54 index hosts, and whether the 50 q/s headline keeps a sub-second p99. View B gives 0.23-0.26 s at 46 hosts; view A needs 54 hosts for 1 s.
- The cheapest decisive test is per-miss shard CPU on the 105M shard under concurrent load, on a free runner, fed into the existing E29 simulation.
- On selection, the simple control won. If a learned selector is revisited, it should be the preselected LambdaRank ranker (dev +.0038 over H160), and only after a native feature path costs a few milliseconds.

## Appendix: the seven 24F questions

1. **Did the extra candidates survive transport?**
   - Every one of the 1,600 training queries carries a packet: 1,450 rows on average, about 23.2 KB at 16 B a row.
   - 99.7% of queries have at least 64 extras; the median is 160.
   - Cached logits match direct-batch rescoring (24F §9.1, 200 lists): max |Δlogit| 3.1e-5, zero order changes.
   - Tail recovery is .652, and relevant tail recovery .773.
   - The repair count does not change, because the shard passes are the same packets.
2. **Were there enough useful extras?**
   - The exact opportunity (true-credit oracle) is +.0413 MRR@10 over H on the 1,600, with 56 queries gaining a top-ten positive.
   - On the 400, the learned Credit model recovers +.0123 over H160 and +.0119 over P128. Judging all 320 gives +.0185.
3. **Did Credit beat the preselected simple control?**
   - On the 400: Credit .3193 against LambdaRank .3171 (+.0022, not significant).
   - On v1 dev: −.0027 [−.0051, −.0005]. Credit lost.
   - Known positives in the final ten: 1.016× H160's; 8 queries gain one.
   - The gain comes from candidate availability (every reader of the reserve beats H160), not from Credit's selection.
4. **Did the gain persist with size?** Not tested. C4/C5 (DL21/DL22 at 138M) were gated off by the v1 stop, and C10 has no body-only v1 pools. The ladder cannot establish persistence.
5. **How much work moved?**
   - GPU device time falls 16% (128 rows vs 160; S4 .8385).
   - The coordinator gains 127 ms of Python features and inference per request (S2 138.8 ms).
   - Shard CPU is unchanged by construction (S1 not timed), and evidence I/O was not measured (S3).
   - The measurement that would overturn this: a native feature scorer at a few milliseconds, after which the zero-cost sensitivity (one GPU saved at 50 q/s) becomes the bound to test.
6. **Which architecture wins?** See §6, where quality, q/s and bill all come from the same configuration.
   - Q+3/160 at fixed 46+7 and 50 q/s.
   - Q/160 at 75 and 100 q/s.
   - Q+1/160 under combined stress.
   - Q+3/320 as the quality option.
   - Views A and B are reported separately throughout. The measured, simulated and extrapolated parts are labelled in §§4-6.
7. **Predictions.**
   - Ledger rows 311-349, with every miss listed in §8.
   - The simple control (LambdaRank) won, so 24E's choices stand, and no test-set-tuned search followed the miss.

