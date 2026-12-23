# Decision report for directive 23c (23 Dec 2026)

This answers [docs/astra-directive-2026-12-23c.md](docs/astra-directive-2026-12-23c.md), section 15. It supersedes the bill in [DECISION-REPORT.md](DECISION-REPORT.md), which is kept as written.

**What is measured, and where:**
- on GitHub runners: the 104.9M-page FineWeb shard under the production RAM cap, the separate coordinator processes, and MS MARCO v2 at 138M;
- on the laptop: MS MARCO v1 quality at 8.8M.

**What is modelled:** the 100B fleet and its bill. The GPU service time on the GEX45 is a projection of E16's laptop measurements.

## The result in one paragraph

**The headline.** The best measured design is **E13g + E17 + E21-Q routing + E20 serving**. At 50 average q/s it costs **$29,826 a month for 100B pages: 46 AX102 index servers and 7 GEX45 judge GPUs**. Every constraint is enforced in both cost views:
- whole-shard placement;
- the RAM floor;
- disk bandwidth;
- the frozen judge check (2× bursty peak, one GPU down, p99 < 250 ms).

Its highest nominal load under $30k is **53.4 q/s**.

**Quality** (8.8M v1, against the same judge over the whole index):

| | dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 |
|---|---:|---:|---:|
| E21-Q | 0.3272 | 0.7094 | 0.6251 |
| gap to the whole index | 0.047 | 0.032 | 0.071 |
| E15's policy (D), same cost | 0.2938 | 0.6443 | 0.5934 |

**Not robust:** a 30% cache costs $31,595 (disk), and no transfer of E16's speedup to the GEX45 costs $30,127.

**Update after the I/O pilot** (E17.md §11a). At m = 4, the production heuristic for 953 shards, with option C2 prefetch adopted for it, E21-Q reads 2.26 MB per shard-query (CPU 0.89×, p99 unchanged). A 30% cache then costs **$30,127 (46 + 8)**: the 8th GPU, not disk. The frozen m = 16 pricing stays primary.

**Not met:** the 0.01 own-ranker parity target. Only configuration E comes close: 0.016 / 0.025 / 0.003. At production size E costs 2.15× the CPU and 4.4× the reads, about $50k.

## Answers

1. **Did merged-index E17 pass the frozen disk gate?** Yes. At production size (104.9M pages, the 2,946 MB cap), E17 reads 0.944× B0 at m = 16 and 0.781× at m = 4, both ≤ 1.00 (E17.md §8a). On 5.25M partitions it read 1.032× and failed; that verdict stands for that granularity.

2. **The capped m = 16 CPU ratio:** **0.698** at budget 4. It is 0.740 at budget 16 and 0.743 at budget 24. m = 4: 0.635.

3. **The priced ratio, with repairs: 0.722** (0.698 + 0.024). With repair allowances of 0, 4.2%, 8.4% and 12.6%, it is 0.698, 0.740, 0.782 and 0.824.
   - Measured repair facts: 2.1% of shard-queries at budget 4 and 1.5% at budget 24 (20 partitions); repair CPU 1.2-1.7% of the shallow passes.
   - Repair disk bytes at 953 shards are not measured.

4. **Does E17 stay economically useful?** Yes:
   - D's first stage falls from 0.864× to 0.661× fixed 4 B0, and E21-Q's to 0.854× (0.726× at m = 4).
   - Without E17, E21-Q would exceed the 46-server CPU ceiling (E's B0 / E17 ratio is 1.40, so E21-Q B0 ≈ 1.2×). E17 is what makes E21-Q affordable.
   - Its saving under the cap (28-36%) is smaller than memory-resident (48%).

5. **Did E keep its quality and CPU acceptance at production size?**
   - **Quality: yes.** It transfers to MS MARCO v2 at 138M: DL21 0.6497, DL22 0.4837; +0.05 over fixed 4 and +0.10 / +0.12 over routed FINAL.
   - **CPU and disk: no.** 2.149× fixed 4 B0 (allowance 1.05×) and 9.55 MB per shard-query (ceiling 4.83). E19's acceptance used memory-resident 8.8M costs (E19B.md).

6. **E's disk demand:**
   - 9.55 MB per 105M-shard query as counted by the process, and 10.69 MB physically (readahead included).
   - That is 4.4× fixed 4.
   - At 50 q/s it needs about 102 index servers for disk bandwidth alone: $50,382 with E20.

7. **Did the frozen E policy transfer to DL21 / DL22 at 138M?** **Yes:**
   - E − fixed 4: +0.051 (+0.013, +0.098) / +0.047 (+0.014, +0.084);
   - E − D: +0.087 / +0.041;
   - E − exhaustive BM25: +0.22;
   - its gap to the whole index: 0.0106 / 0.0187.

   E21-Q also transfers against D (+0.043 / +0.021), but against fixed 4 only +0.007 on DL21 (the criterion was +0.010) and +0.028 on DL22.

8. **Did the physical coordinator separation work?** **Yes.**
   - Separate Rust coordinator and Python worker processes, versioned binary frames over TCP, 114,151 requests.
   - The selected sequences equal E13h's Rust export byte for byte on 1,000 × 160.
   - Preparation: median 6.2 ms, p99 15.4. Transport: p99 0.15 ms. Worker: 0.71 ms.

9. **The seven-GPU worst-seed p99 after measured coordinator work:** **220.5 ms** (5 seeds × 1,800 s; per seed 202-221). A live 600 s test with sleeping GPU workers gave 234.5 ms.

10. **Can seven GPUs meet the bursty peak with one GPU down?** **Yes**, at a 40% cache with the full E16 transfer. They cannot at a 30% cache or with half or no transfer; those need 8 GPUs, and 9 for a 30% cache with no transfer.

11. **The fleet price at 50 average q/s** (corrected pricing, both views; [runs/phase23c/frontier](runs/phase23c/frontier/frontier.md)):

    | Architecture | E16 frozen queue | E20 queue | 30% cache, E20 | combined stress, E20 |
    |---|---|---|---|---|
    | D (E15 + E17) | $30,127 (46 + 8) | **$29,826 (46 + 7)** | $30,127 | $30,428 |
    | **E21-Q + E17** | $30,127 (46 + 8) | **$29,826 (46 + 7)** | $31,595 (50 + 8) | $32,630 |
    | E21-Q30 + E17 | $30,127 | $29,826 | $30,127 | $30,428 |
    | E (E19 + E17) | $50,683 (102 + 8) | $50,382 | $57,291 | $60,528 |
    | F (fixed 16 + E17) | $45,544 (88 + 8) | $45,243 | $50,683 | $53,187 |
    | fixed 4 + E17 | $30,127 | $29,826 | $30,127 | $30,428 |

    "Combined stress" is a 30% cache, SMT 1.15, 90% RAM and no E16 transfer together.

12. **Highest average q/s under $30k:**

    | | view A | view B | both | conservative (worst stress), both |
    |---|---:|---:|---:|---:|
    | E21-Q / D / fixed 4 + E20 | 53.4 | 53.4 | 53.4 | 35.4 |
    | the same with E16's frozen queue | 47.9 | 47.9 | 47.9 | 33.0 |
    | E + E20 | 23.6 | 23.6 | 23.6 | 19.0 |
    | F + E20 | 27.7 | 27.7 | 27.7 | 21.5 |

13. **Which resource binds:**
    - at 50 q/s, the 7th judge GPU at the bursty peak, with storage setting the 46-server floor;
    - above 53.4 q/s, the 8th GPU;
    - for E21-Q at a 30% cache, disk bandwidth (4.48 MB against the 4.14 MB ceiling);
    - for E and F, disk, then CPU.

14. **Does any architecture meet all three own-ranker parity requirements?** **No.** E meets DL20 (0.003) and misses dev (0.016) and DL19 (0.025), and it is unaffordable.

15. **The smallest remaining gap** for the affordable E21-Q is DL19 at 0.032; dev is 0.047 and DL20 0.071. Over all configurations it is E's DL20 at 0.003.

16. **The updated scaling equations** (SCALING.md §8):
    - **Storage:** Bytes(N) = 2 · N · 635.46 B, in whole 104.9M-page shards. The RAM floor is 24.99 B/page (V8).
    - **Query CPU per 105M shard under the cap:** CPU(b) ∝ b^0.669 and reads ∝ b^0.747 (B0). E17 at m = 16 is 0.70-0.74×, plus 0.024 for repairs; at m = 4 it is 0.64×.
    - **Distributed:** CPU_total = S(N) · T_shard(b) · r(m) + repairs, with m(S) = max(4, ⌈2K/S⌉).
    - **Quality** (8.8M, judged): dev MRR@10 ≈ 0.182 + 0.061 ln b, concave above b = 16.
    - **Quality against corpus size** (v2 at 3M, 10M, 138M): E21-Q changes by −0.017 per decade on DL21 and −0.072 on DL22, close to the judge's whole-index ceiling (−0.016 / −0.053). Extrapolated to 100B, DL22 reaches exhaustive BM25's level. That is the main quality risk of the claim (E19V2.md §6).
    - **Serving:** GPUs = the smallest count whose measured two-stage queue passes the frozen check at 2 · q · (1 − cache) requests/s. 7 GPUs hold up to 64 requests/s.

17. **Still unverified:**
    - the GEX45's judge speed (2,553 pairs/s projected from the laptop);
    - the 40% cache hit rate;
    - 6 GB/s of disk per AX102 under this load;
    - network latency between machines (loopback only);
    - repair CPU and disk at 953 shards (measured at 20 partitions);
    - quality at 100B pages (extrapolated);
    - E21's per-query disk costs used in fitting (calibrated, though its aggregate production cost is measured);
    - E20 at GEX45 scale (the queue used E16's per-request GPU times; a real-GPU run on the laptop, E20.md §7, returned identical logits through the protocol);
    - CPU differences between runners (each ratio is taken within one run).

18. **Predictions:** **238 evaluated, 170 held, 68 missed, none pending** ([LEDGER.md](LEDGER.md)). In this round's E17-E21 work, the misses are mostly wider effects than predicted: E21's gains, E19b's costs, and the pilot's read savings.

19. **The latest commit** follows this report. CI runs on every push: Rust fmt, clippy and tests (26 unit + 12 integration, including the protocol's malformed-frame tests), and the cost model with its new regression tests.

20. **The next highest-value opportunity: I/O-aware certified retrieval (step C).**
    - The pilot showed that readahead doubles or triples the physical reads. Without it, reads fall 50-72%, but synchronous faults triple latency.
    - Asynchronous reads of exactly the posting blocks a query will decode would keep both savings.
    - That would bring E21-Q under the 30%-cache disk ceiling (4.14 MB), making the $29,826 design robust to the cache.
    - It would also let routing approach E's budgets (and its 0.016 dev gap) within the 46-server envelope.
    - Second: E21-Q's weak DL21 transfer (+0.007 over fixed 4 at 138M), which a v2-calibrated policy (a new experiment) could address.

## Changed since the 23 Dec decision report

| | Then | Now |
|---|---|---|
| Bill at 50 q/s, primary reading | $30,127 (46 + 8) | **$29,826 (46 + 7)**, with E20 measured, not a secondary reading |
| Routing | E15 (dev 0.294) | **E21-Q (dev 0.327)**, at the same bill |
| E17's priced ratio | 0.522 (memory-resident) | **0.722** (production cap) |
| 90% usable RAM | 48 servers | **46** (V8 measured to 24.99 B/page) |
| Disk bandwidth | checked only in view B, with W's fixed-4 reads | **both views**, each configuration's measured reads |
