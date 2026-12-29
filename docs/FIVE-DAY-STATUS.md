# Five-day campaign status (28D)

- **T0:** 2026-12-29 17:47:58 UTC (IST 2026-12-29 23:17:58). **Hard stop:** 2027-01-03 17:47:58 UTC (IST 2027-01-03 23:17:58).
  The clock never resets on resume. After the hard stop only safe stopping and reporting is allowed.
- **Target:** 100 average / 200 peak searches/s at 100B pages, strictly < $30,000 per 30-day month, R3 ranking unchanged,
  integrated p99 <= 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone: 75 / 150 under $28,500 with R3.
- **Start commit:** c757aea. Production index: run 51557419962, 20 s5idx partitions present, expiring 2027-03-24.
- **Production measurement jobs:** cap 4 for the campaign (tonight at most 1). Used: 0.
- **State:** day 1, preflight done; registration pending.
- **Next exact step:** read the posting and cursor source, then commit REGISTRY-28D.md and docs/registry-28d.json.
