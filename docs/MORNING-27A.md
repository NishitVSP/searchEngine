# Morning summary, 27A (27 Dec 2026)

Full report: [DECISION-REPORT-27A.md](../DECISION-REPORT-27A.md). Registered at 0bb4d12 before any measurement. $0,
two free runner jobs (3.25 h), no retries. Ledger 418 / 311 / 107. Nothing was promoted.

1. **E41:** one certificate changed. A dev query whose 14 shards all hit the scratch limit had been counted fully
   certified, so the count is now 551 (was 552). Every list and metric reproduces, and no proof violation was found.
   The sidecar is now bound to its generation by a manifest that refuses a stale or swapped file.
2. **E42 read and CPU overhead.** Deferring identity lookups removed +0.12 MB/request (Q+3) and +0.17 (Q). Streaming
   cut nomination CPU from 0.32 to 0.03 ms. Sidecar advice had no clear effect.
3. **E42 on the 104.9M shard: passes Rule 5 on all four groups.** The frozen stream-random build matches the oracle on
   2,000 of 2,000 requests. At Q+3 it runs CPU 0.998, reads 1.004 and p99 0.932 against U, and it meets the tighter
   engineering target. The served and rollback checks were not run, so this is a direct-bench result.
4. **E43 (training):** the 110 missed targets stop at W 26, S 45 and K 4; 35 are recovered. Branch S (send 16) fails
   its lexical screen (+1 against +5), so there was no judging. At the same budgets, an oracle range choice would hold
   93.8% of the missing whole-domain pages, so **range selection is the binding loss**.
5. **E44:** the second wave costs 0.98 MB per keyed repair contact (Q+3), 0.70 at Q, and 0.85 MB per batch of eight
   completions, all exact. At 6 GB/s, 50 q/s fits on disk even with a host lost (5.12 GB/s). 75 and 100 q/s fail on
   disk when a host is lost (6.04 and 6.23).
6. **E45 CPU accounting:** runner B was the same CPU model as the traces, with h = 1.29 measured. Under that matched
   accounting, 46 hosts hold to g ≈ 1.3-1.4 with a host lost (historical convention: 1.20-1.24). The production g, h
   and fault cost remain unknown.
7. **E45 loss scenarios:** 46+7 still fails each named host loss at the judge under both conventions. 46+8 passes
   healthy and losses 0, 23 and 10, each 205/205, with fixed coordinator workers.
8. **Frontier:** 46+7 $26,697.03 healthy; 46+8 $26,998.11 for failover ($208/M searches). 75 q/s Q costs $27,299.19
   and 100 q/s Q $33,341.55, both disk-limited with a loss. The $301.26 in 26A was a typo for $301.08; an erratum is
   added.
9. **E46:** depth 128 loses .0045 dev and .0110 DL20 for R, so its gate fails and the eighth judge stays.
10. **Next:** a better range router at the same budget, training only, $0. Kill if it recovers < 30% of the H-overlap
    deficit or costs > 2% first-wave CPU.

CI: see the last line.

---
CI: run 52006802600 on de95cca passed (rust, cost-model). `python3 scripts/verify.py --claims-only`: 71 of 71 checks pass.
