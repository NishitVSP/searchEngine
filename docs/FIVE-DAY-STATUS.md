# Five-day campaign status (28D)

- **T0:** 2026-12-29 17:47:58 UTC (IST 2026-12-29 23:17:58). **Hard stop:** 2027-01-03 17:47:58 UTC (IST 2027-01-03 23:17:58).
  The clock never resets on resume. After the hard stop only safe stopping and reporting is allowed.
- **Target:** 100 average / 200 peak searches/s at 100B pages, strictly < $30,000 per 30-day month, R3 ranking unchanged,
  integrated p99 <= 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone: 75 / 150 under $28,500 with R3.
- **Start commit:** c757aea. Registration 1271586 (E65, E66). E65 code 210dee1.
- **Production index:** run 51557419962, 20 s5idx partitions present, expiring 2027-03-24.
- **Production measurement jobs:** cap 4. Used: 1 (run 52583073108, E65, dispatched day 1). Remaining: 3.
- **Day 1 state:** E65 dispatched (B, C, R, D, F; P blocked). E66 static with archived R3 inputs: 100 q/s on 50+12 needs
  first-wave reads <= 2.377 MB/request (now 3.985; disk 9.99 GB/s > 6) and CPU < 1 (1.0002 historical worst loss);
  75 q/s on 48+10 needs <= 3.098 MB (disk 7.70 GB/s). Standalone judges pass (12 at 100: 25A J1; 10 at 75: E66).
- **Next exact step:** when run 52583073108 ends, `gh run download 52583073108 -n e65-final -D <scratch>`, then
  `python3 python/e66_capacity.py runs/phase28d/e66.json <scratch>/e65/e65.json` and the report.
