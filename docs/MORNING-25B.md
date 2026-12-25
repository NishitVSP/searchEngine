# Morning note, 25B (25 Dec 2026)

**Cheapest supported 50 q/s row: Q+3/160 on 46+7, $26,697/month.** The same historical fleet now carries a guarded tail
in the tested model at runner CPU (g = 1): through-judge p99 ≤ 509 ms on all 205 cells of the 59-61 misses/s band. For
comparison, the 25A View-A 1 s row was 54+7, $29,634. The result is conditional on g ≤ 1.24 and on the simulated
network. It is not a measured 100B service.

- **What the runners measured (two EPYC 9V45 VMs, the real 104.9M-page shard).** The full priced shard search costs
  11.5 ms of CPU. Reusing the router's verified stored bounds (U) costs 8.2 ms: U/R = .712 and .706 on the two runners,
  with every head, certificate and retry identical, reads unchanged and p99 within 1.07×. Joined work per cache miss
  drops from 12.4 to 9.2 core-s. About 2.2 ms per search had sat outside E26's timed region; about 1.8 ms of it was
  redundant.
- **Still conditional.**
  - The AX102/runner factor g: 46 hosts keep 1 s up to 1.24, 54 hosts up to 1.46, and View A corresponds to 1.30.
  - One lost index host: it fails the judge-stage gate at 46.
  - The unmeasured 6 GB/s per-host read rate.
  - The simulated network.
- **The next binding constraint is the judge,** not index CPU. On 46+7 the judge-stage p99 reaches 250 ms at 51.25-51.75
  average q/s.
- **75 and 100 q/s (Q/160 with U).**
  - 75 q/s: 46+9, $27,300, band-guarded in both CPU views (historical $29,502).
  - 100 q/s: latency would allow 46 hosts at g = 1, but the counted reads need 60 hosts at the assumed 6 GB/s: 60+12,
    $33,341 (historical 70+12, $37,012).
- **E32** (burst rule): triggered, not retained. It fails the judge gate, narrows 28% of requests and loses .0032 dev.
- **E33** (selector clocks): default threads spin at 9.15× CPU per elapsed, so B19 missed. Native features with one-thread
  prediction take 2.77 ms and select exactly what Python selects.
- **Ledger:** 21 forecasts, 20 held, 1 missed (B19). The totals are now 370 / 277 / 93.
- **Incidents:** an accidental partial MS MARCO download on the laptop, stopped and deleted, never used; two E33 rounds
  contended by a build, kept, labelled and rerun.
- **Money and jobs:** $0 spent. No job is live.
- **Reviewer check:** `python3 scripts/verify.py --claims-only`.

**25C (E34), run after the 25B report.** At every fleet size from 46 to 100 hosts, healthy or with any one host lost,
the flow construction equalizes first-wave counts on the real placement. It brings no latency gain. Packing saves 1% of
contacts (it needed 10%), and flow balance helps utilization but not p99. So C0, alternating banks with redirection, stays.
G01-G04 missed and T01-T04 held, so the ledger is now 378 evaluated, 281 held, 97 missed. Report:
[DECISION-REPORT-25C.md](../DECISION-REPORT-25C.md).

Full report: [DECISION-REPORT-25B.md](../DECISION-REPORT-25B.md).
