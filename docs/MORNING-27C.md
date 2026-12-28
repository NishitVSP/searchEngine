# 28 Dec 2026: 27C in one screen

Full report: DECISION-REPORT-27C.md. Nothing is running. $0 spent.

1. **The learned router at the small budget (I0) qualifies for the next stage.**
   - Compared with today's route R3, which visits more ranges, on held-out data:

     | Set | Gain over R3 |
     |---|---:|
     | dev MRR@10 | **+.0114** (2.5th percentile +.0073) |
     | DL19 nDCG@10 | **+.0203** |
     | DL20 nDCG@10 | **+.0275** |

   - On the 104.9M-page shard it costs **0.72×** R3's CPU and **0.77×** its disk reads (measured, paired).
   - All eight registered economy rules pass.
   - Lists and logits were hashed and committed before any judgment was read, then evaluated once.
2. **The same router at the larger budget (I3) fails its price gate.**
   - Load-cohort CPU is 1.0229× R3 against a limit of 1.020, so I3 was never judged on held-out data.
3. **R3 stays deployed.** The directive authorizes no promotion this round.
4. **Where the gain comes from.**
   - I0 closes 52% of dev's gap to whole-domain search (C: 38%). It beats C (+.0030) and the simpler witness router W0
     (+.0020), both narrowly.
   - W0 alone gets 82% of the gain.
   - I0 is still .0106 (dev) and .0103 (DL19) below whole-domain: own-ranker parity misses by a hair.
5. **Disk deadline (E56, analytical bound).** A one-second p99 is ruled out for C0 with a host lost: 75 Q in 3/5 seeds,
   58 Q+3 in 2/5. Spread rows are inconclusive; FIFO gives 2.9 s at 75 Q.
6. **Frontier (E57, conditional).**
   - The bill stays $26,998.11 for 46+8; no machine is removed.
   - I0's estimated reads would bring the 58 q/s worst-loss disk from 6.11 to 4.80 GB/s, under 6.
   - Queue replay passes 40/40 center cells at 50 and 58 q/s, and the 205-cell band too (see report §6).
   - Headroom only.
7. **Forecasts:** 26 held, 4 missed (I0 gained more than forecast on all three sets; the route step is faster than
   forecast), 6 not triggered. **Ledger 467 / 350 / 117.**

**Your decision:** approve a production-path stage for I0. It would measure served I0 reads and CPU in the real
coordinator path, with matched repair demand and one judge down, then run an independent v2 transfer test (report §7).
Or keep R3.
