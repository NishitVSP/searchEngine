# Morning note · 28L (local review of the live pacer; $0)

**The real S issuer adds about 0.7–0.8 ms of grant-to-ACK service to every backlogged interval on the laptop fixture.
Charged in the frozen coupled replay, 50 average / 100 peak q/s on 46+8 ($26,998.11 / 30 d) still passes its full
4,100-cell band on the one-VM D32 input (worst p99 .454 s). The A1 50 q/s row and the 70 q/s row no longer pass their
screens.**

| Row | Gap S | 28J ideal band | 28L ACK screen (80 cells) | 28L ACK band |
|---|---:|---|---|---|
| 50 q/s, 46+8, D32 | 11.141758 ms | 4,100/4,100, .399 s | 80/80, .471 s; p99 ×1.129 | **4,100/4,100, .454 s, judge .117 s** |
| 50 q/s, 46+8, A1 | 13.611053 ms | 4,100/4,100, .868 s | **48/80**, 1.291 s; ×1.391 | not run |
| 70 q/s, 52+9, D32 | 9.875697 ms | 4,100/4,100, .704 s | **56/80**, 1.212 s; ×1.457 | not run |

1. **Full pass vs screen.** The D32 50 q/s band is the only full pass with the measured issuer loop. It assumes 6 GB/s
   per host, a 40% cache, frozen demand and one-VM bytes. The A1 and 70 q/s rows stand as ideal-dispatch simulations
   only. The 28J FIFO fleets 52+10 and 46+9 were screen survivors, never confirmed
   ([corrections](CORRECTIONS-28L.md)).
2. **Grant-to-ACK cost.** The worst per-seed mean b = o + h is .813 / .818 / .780 ms. Of that, o (timer overshoot) is
   about .18 ms and h (the GRANT → dispatch → ACK round trip) about .55 ms. It is elapsed time, not CPU: the issuer
   used 1.5–2.6% of wall. Upper-tick load λ(S + b) ≤ .906.
   - All 9 captures were valid: 0 record faults, 0 empty-queue tickets, and exact reconstruction of all 36,000 timed
     issuer records.
   - Replies equal F on every parent; 0 missing; latency measured from intended arrival.
   - Charging b moves the paired p99 by ×1.13 (D32 50), ×1.39 (A1 50) and ×1.46 (70 q/s). The admission queue is
     what grows.
3. **Against 953 shards.** The fixture has 2 small shards, one Python client and WSL2 on a laptop. A real fan-out's
   ACK path would be longer, not shorter. No $0 route measures the target host's read rate with 37–42 distinct
   shards.
4. **J27.** From the pooled 6,300 grants (300 warm-ups): .329997 ≤ timed p99 ≤ 2.746160 ms, inside [.01, 8]. The
   classification "held" is implied; the exact timed value was never kept. Strict count: 27 held directly, 2 missed,
   1 interval-certified.
5. **Host replication: not ready.** The project has 1 of 37–42 distinct full-size shards, 0 of 2 hosts, no quote and
   no authorization ([checklist](TARGET-HOST-READINESS-28L.md)). Nothing was ordered.
6. **Spend $0, 0 workflows.**
   - Registration `fec7251` (03:08:04Z, before the first capture at 03:08:34Z), then the results commit.
   - L01–L12: 10 held, 0 missed, 2 untriggered (L11, L12: their bands were not run). Ledger 622 / 491 / 131.
   - D: free minimum 7.166 GB; scratch peak 1.988 GiB; VHDX unchanged.
   - Nothing is left running or scheduled.

**Supportable headline:** simulated, with 6 GB/s per host and the measured live issuer loop charged, 50/100 q/s at
100B pages on 46+8 for $26,998.11 per 30 days on the one-VM 32 KiB input. **Unverified:** target-host read rate and
occupancy, real fan-out ACK cost, the D32 bytes on other machines, and any hardware result.

Check: `python3 -B python/test_e28l.py && python3 -B python/e28l_summary.py --check`. Report:
[DECISION-REPORT-28L.md](../DECISION-REPORT-28L.md).
