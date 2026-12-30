# Five-day campaign status (28D)

- **T0:** 2026-12-29 17:47:58 UTC (IST 2026-12-29 23:17:58). **Hard stop:** 2027-01-03 17:47:58 UTC (IST 2027-01-03 23:17:58).
  The clock never resets on resume. After the hard stop only safe stopping and reporting is allowed.
- **Target:** 100 average / 200 peak searches/s at 100B pages, strictly < $30,000 per 30-day month, R3 ranking unchanged,
  integrated p99 <= 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone: 75 / 150 under $28,500 with R3.
- **Production index:** run 51557419962, 20 s5idx partitions, expiring 2027-03-24.
- **Production measurement jobs:** cap 4. Used 2: 52583073108 (E65); 52684038337 (A1 D replication, dispatched
  2026-12-30 05:06:18 UTC at 03fb4cb, registry docs/registry-28d-a1.json sha256 231ea968...). Remaining 2.
- **28E directive (2026-12-30):** phases are dependency order, not calendar locks; all experiments end by
  2027-01-02 17:47:58 UTC; the final 24 hours are for reproduction, writing and closeout.
- **State after day 1:** E65 done: D is the only survivor (CPU-only: paid .805 / .816, reads .918 / .904, replies
  identical). E66 static: disk binds; 100 q/s needs <= 2.377 MB/request (D 3.597), 75 q/s needs <= 3.098; D passes 58
  statically. E67 X and T1 done (T1 is final: no rerun or rescoring); Tall sealed (03fb4cb), counting. Ledger 524 / 406 / 118.
- **Day 1 also:** D band at 58 q/s on 46+8 passes 2,870/2,870 and the E56 certificate passes (amendment A2): 58 q/s is the
  highest verified grid point (simulated, analytical disk), pending the D replication. Nothing is running.
  Day-1 CI: 6baeb33 failed (a debug-only overflow in a test helper), corrective d1108ad green.
- **Next exact step (day 2):** `gh workflow run e65-served.yml --ref main -f registry=docs/registry-28d-a1.json` (the
  registered D replication, job 2 of 4), then the E67 T family: register its replay inputs, run two extra exact v1 replays per shard (budgets b-1 and b+1 on the
  I-ordered training routes), enumerate T1 directly, and count Tall with a compiled DP helper (pure Python is too slow
  for 616,227 vectors x 1,600 queries); validate Tall by full enumeration on the first two queries.

## 28E progress (2026-12-30, UTC)

- 05:06 A1 replication dispatched (run 52684038337, job 2 of 4). 28E registration baf95da; job-3 registration and code 2759f1c (CI green).
- E67 Tall done (905591f): oracle +.00794, uniform -.00137 vs B, 49 queries improved; validated (T1 subset = direct on all
  1,600 queries; full 616,227-vector enumeration = DP on two queries). T11 (02003f8): one moved range captures .767
  (p5 .601): the "most" claim rule fails. E67 new judged pairs: 2,839 + 1,068 + 1,085 = 4,992.
- A2 coverage audit: all 2,870 cells ran with 7 active judges (billed - 1); no all-8-active cell, no static worst loss (13).
- E68 pilot (a959297): avoidable fraction .1789 (lazy eligible); F refills 0 on the v1 shards (early refill ineligible:
  zero denominator). Job 3 arms: B, D, Ld (36 cells). Ld exact on 22,400 local requests; mutants caught.
- Running: A1 on the runner; burst-budget analysis locally (runs/phase28e/burst-D1.json).
- Next exact steps: when A1 ends, `gh run download 52684038337 -n e65-final -D <scratch>/a1`, account with
  `E65_REG=docs/registry-28d-a1.json python3 python/e65_account.py summarize <root>`, apply the A1 predicate; then
  dispatch job 3: `gh workflow run e68-served.yml --ref main -f registry=docs/registry-28e-job3.json`; then the coverage
  extension at 58 on the conservative replicated inputs.
- 05:50 A1 complete: D replicated. Job 2 paid .842/.812, reads .908/.902, p99 .943/.921 (measure/load); lower paid CPU
  in 5/5 and 2/2 blocks; 0 violations over 18,000 responses. Conservative inputs over both jobs: 3.5974 MB (job 1 load),
  process ratio .8372 (job 2 measure). runs/phase28e/a1-replication.json.
- 06:25 Burst budget done (runs/phase28e/burst.json): A2 and the 27C control reproduce; largest permitted MB at the
  upper tick 3.80 (58, loss 13), 3.125 (75, loss 0), 2.42 (100, loss 26); static targets 3.098 / 2.377 bind.
- 06:25 Coverage extension started locally (4,100 cells, 58 q/s on 46+8; Python e34 path, two workers).
- 06:43 Job 3 complete (run 52690020082, 1aa6d31, Intel Xeon 6975P-C, /dev/mapper/cow-root): 54,000 responses, 0
  mismatches. Ld systems survivor vs B (reads .876/.882), mechanism gate vs D fails (.959/.963 > .95): job 4 conserved
  (jobs used 3 of 4). Absolute bytes ~2.07x jobs 1-2 on this storage stack (disclosed sensitivity).
- Next: ingest coverage (N15/N16); ladder screen then bands for 60 on 48+10 and 65 on 50+12
  (`python3 python/e28e_ladder.py screen runs/phase28e/ladder-screen.json`); window fractions
  (`python3 python/e28e_windows.py runs/phase28e/windows.json`); T11 per-m bands for figure 2; morning note.
- 08:31 Coverage extension 4,100/4,100 (58 on 46+8). 08:56 ladder screen: 65 on 50+12 and 60 on 48+10 pass E56 and the
  judge guard. 11:20 65 on 50+12 band 4,100/4,100 (worst p99 .439 s): highest verified grid point.
- 12:30 Close-out while the 60 on 48+10 band was still running (the laptop had to sleep). Restart:
  `E31_POOL=2 python3 python/e28e_ladder.py band 60 48 10 <scratch>/lad60` (about 2 h), then add its row.

