# MORNING 28F/28G (one screen; details in DECISION-REPORT-28F.md, reviewer page docs/REVIEWER-100B.md)

1. **60 q/s:** committed: 60 on 48+10 passes 3,280/3,280 cells (worst p99 .426 s). At $182.19 per million it is
   dearer per search than 58 on 46+8 ($179.59) or 65 on 50+12 ($176.11), so the cheapest eligible row is unchanged.
2. **Job 4 ran** (52797239322): ext4 on a plain partition (no device-mapper), Intel Xeon 8370C. Readahead set on that
   one gendisk to 32/64/128 KiB per cell, read back in both units, native 128 KiB restored after every cell and at the
   end (verified).
3. **Counters:** legacy (all devices) = top = leaf = guest within 0.75% in every cell and within 0.25% on three direct
   256 MiB probes: single-layer reporting on this VM. Job 3's 2.07× stays unattributed (its stack is gone; no
   per-device records were kept); it is not halved anywhere.
4. **2,906 MiB:** 32 KiB vs 128 KiB reads .759/.759, paid CPU .954/.947, p99 .792/.760, throughput 1.33×.
   **2,615 MiB:** .755/.766, .949/.942, .774/.762, 1.33×. Joint gate passes in all four; one VM, unreplicated.
   Reserved RAM costs +6.6–7.6% reads (material). Readahead was worth changing on this VM.
5. Jobs-1–2 input (3.60 MB): 50, 58, 60, 65 pass; 75, 100 fail. Job-3 input (7.22): all fail. Job-4 128 KiB with
   reserve (3.83): 50 and 60 pass, **58 and 65 fail** (6.02 / 6.28 GB/s). Job-4 32 KiB with reserve (2.94): 50–75 pass
   static; 100 fails (−19%). **50 on 46+8 full band: 4,100/4,100 (original goal met in projection, $26,998.11).** **75 on 48+10 on the 32 KiB input: screens and the full 3,280-cell band pass (worst p99 .746 s): the 75 / $28,500 milestone is met in projection, conditional on one unreplicated VM.** **Safe headline:** "a model of 100B pages supports 65 q/s at a projected $29,671
   per 30 days on the lower measured storage input; the storage input decides it, and on one other runner it doubled."
6. **E70:** Global did not beat J meaningfully (+.0002 MRR@10, p5 −.0010), Local (+.00001) or Rank (−.0016); first
   positive moved on 34 queries. Retired. Reused training data; one exploratory test; counts need extra lists per query.
7. **$0**; elapsed T0 → close 27 h 22 min; D: min 6.69 GB; jobs 4 of 4; ledger 562 / 440 held / 122 missed (S09, S16
   favourable misses); CI runs on the 28G commit (the 28F commit was [skip ci] as registered); commits cb99cb9 (28F) and the 28G results commit after it. **Next measurement:** one fully occupied
   target NVMe host (42 shard copies, real cache and readahead): bottom-layer bytes, IOPS and throughput per request.
   No more production jobs.
