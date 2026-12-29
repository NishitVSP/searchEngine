# Five-day campaign status (28D)

- **T0:** 2026-12-29 17:47:58 UTC (IST 2026-12-29 23:17:58). **Hard stop:** 2027-01-03 17:47:58 UTC (IST 2027-01-03 23:17:58).
  The clock never resets on resume. After the hard stop only safe stopping and reporting is allowed.
- **Target:** 100 average / 200 peak searches/s at 100B pages, strictly < $30,000 per 30-day month, R3 ranking unchanged,
  integrated p99 <= 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone: 75 / 150 under $28,500 with R3.
- **Production index:** run 51557419962, 20 s5idx partitions, expiring 2027-03-24.
- **Production measurement jobs:** cap 4. Used 1 (52583073108, E65, day 1). Remaining 3.
- **State after day 1:** E65 done: D is the only survivor (CPU-only: paid .805 / .816, reads .918 / .904, replies
  identical). E66 static: disk binds; 100 q/s needs <= 2.377 MB/request (D 3.597), 75 q/s needs <= 3.098; D passes 58
  statically. E67 X family done; T family pending. Ledger 523 / 405 / 118.
- **Next exact step (day 2):** `gh workflow run e65-served.yml --ref main -f registry=docs/registry-28d-a1.json` (the
  registered D replication, job 2 of 4), then the 58 q/s 205-cell band for D:
  `python3 python/e57_screen.py <scratch>/band --views historical,matched --band` adapted to D's measured process ratio
  (register its inputs first), then the E67 T family (two extra exact v1 replays per shard).
