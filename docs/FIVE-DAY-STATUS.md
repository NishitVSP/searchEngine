# Five-day campaign status (28D)

- **T0:** 2026-12-29 17:47:58 UTC (IST 2026-12-29 23:17:58). **Hard stop:** 2027-01-03 17:47:58 UTC (IST 2027-01-03 23:17:58).
  The clock never resets on resume. After the hard stop only safe stopping and reporting is allowed.
- **Target:** 100 average / 200 peak searches/s at 100B pages, strictly < $30,000 per 30-day month, R3 ranking unchanged,
  integrated p99 <= 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone: 75 / 150 under $28,500 with R3.
- **Production index:** run 51557419962, 20 s5idx partitions, expiring 2027-03-24.
- **Production measurement jobs:** cap 4. Used 1 (52583073108, E65, day 1). Remaining 3.
- **State after day 1:** E65 done: D is the only survivor (CPU-only: paid .805 / .816, reads .918 / .904, replies
  identical). E66 static: disk binds; 100 q/s needs <= 2.377 MB/request (D 3.597), 75 q/s needs <= 3.098; D passes 58
  statically. E67 X and T1 done; Tall pending (compiled DP). Ledger 524 / 406 / 118.
- **Day 1 also:** D band at 58 q/s on 46+8 passes 2,870/2,870 and the E56 certificate passes (amendment A2): 58 q/s is the
  highest verified grid point (simulated, analytical disk), pending the D replication. Nothing is running.
  Day-1 CI: 6baeb33 failed (a debug-only overflow in a test helper), corrective d1108ad green.
- **Next exact step (day 2):** `gh workflow run e65-served.yml --ref main -f registry=docs/registry-28d-a1.json` (the
  registered D replication, job 2 of 4), then the E67 T family: register its replay inputs, run two extra exact v1 replays per shard (budgets b-1 and b+1 on the
  I-ordered training routes), enumerate T1 directly, and count Tall with a compiled DP helper (pure Python is too slow
  for 616,227 vectors x 1,600 queries); validate Tall by full enumeration on the first two queries.
