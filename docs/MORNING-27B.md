# Morning, 28 Dec 2026: 27B in one screen

Full report: DECISION-REPORT-27B.md. Nothing is running. $0 spent.

1. **A new router recovers almost half of the pages routing misses.**
   - E48 routes each fixed budget by per-range score intervals built from the four stored champions and residual caps.
   - Out of fold on the training 1,600, it recovers **47.4%** of the 47,252 whole-domain top-160 pages the current route
     misses, at the identical number of ranges.
   - For comparison: C 24.8%, the retrained old router 5.9%, witness features alone 45.1%.
   - All five gates through judging pass:
     - exact Rust retrieval;
     - +55 net queries with a positive (C +24);
     - MRR@10 .3480 vs .3356 (R) and .3417 (C); whole-domain is .3549.
   - This is training-set cross-validation; the held-out round is the next step.
2. **Production correctness passed; production cost is unknown.**
   - On the 104.9M-page shard, features and served replies are exact on 1,000 requests.
   - Local top-1 coverage on web queries rises .313 → .383.
   - The router step takes 0.434 ms per request, above the 0.164 ms flag.
   - The timing pairs never ran: runner A's untimed check hit my 40-minute step limit and all later steps were skipped.
     That also skipped E50 on the production shard.
   - Not rerun (a third job is not authorized).
3. **E49 capacity, from replay plus an owner model (disk is modeled, not measured).**
   - The same Q+3 quality is **guarded at 58 q/s on the current 46+8** (205/205 in four states): $179.59 per million
     searches vs $208.32 at 50. The disk fit is a mean-rate model; 1 s bursts on the hottest host exceed 6 GB/s.
   - 75 Q on 46+9 is fully guarded with one host lost and fits 6 GB/s only with spread.
   - Spread's +21% fan-out fails the registered remedy gate (15%).
   - The 50 q/s combined stress is index-CPU-bound: extra GPUs do not help, and 50+10 ($29,068.59) is the cheapest guarded row.
4. **E51 evidence reads cost 3.33 kB per fetched page** (evidence-only proxy, 11.7× logical, same for every batch shape).
   - Depth-160 calls have a 191 ms p99.
   - The fetcher needs about 2.2 GB of RAM.
5. **E50 served champions worked on a small v1 shard only.**
   - Frames equal direct, completions are exact, and 23 rejection cases behave.
   - U→C→U rollback is exact.
   - A real startup hole was fixed: the champion manifest is now bound to the generation stamp.
6. **E47 audit.** 27A's disk figures were the C rows (6.042 vs 6.028 no-C); no pass status changes. The committed 25B trace
   is gzip and its loader reads text.
7. **E52.** The routing advantage grows from +.069 to +.087 coverage as groups go from 1 to 14 shards (+.016 per decade).
8. **Ledger 437 / 324 / 113** (19 new: 13 held, 6 missed). Not evaluated: F10, F11, F19-F24.

**Your decision:** approve the next round, which re-times E48 on the production shard and runs the held-out judged validation
(see report §10). Or do something else.
