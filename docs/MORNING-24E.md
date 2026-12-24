# Morning summary, 24E (24 Dec 2026)

Full answers: [DECISION-REPORT-24E.md](../DECISION-REPORT-24E.md). Registry: [E26.md](../E26.md). **All 17 registered 24E forecasts held.**

1. **Corrected first:**
   - The DL22 "near parity" with depth 320 was against the wrong baseline. At equal depth the whole shard still leads by **0.047**.
   - Q+3 is free only at 50 q/s. It costs $6,607 more at 75 and $8,076 more at 100.
2. **Promoted: Q+3/160** (E21-Q's routing budget + 3 ranges) as the 50 q/s configuration. It needs the same 46+7 fleet at **$26,697/month**. Measured on complete cohorts:
   - v1 full dev (6,980 queries) +0.0116 MRR@10, interval [+0.0085, +0.0149];
   - DL19 +0.016, DL20 +0.018, DL21 +0.026, DL22 +0.003.
   - Q/160 stays the rollback and the 75-100 q/s choice.
3. **Q+2 lost its comparison** with Q+3 (dev −0.0022, DL19 −0.009). **Q+1** is the option for the combined stress ($28,768).
4. **K = 320 costs nothing on the shard.** The certified shallow pass does identical work at K160 and K320 on 1000/1000 queries (CPU 0.99×). The assumed +20% was not real. Replies grow 27% and exact replays 11%.
5. **Depth 320 judging** adds dev +0.011, DL21 +0.018 and DL22 +0.025 on top of Q+3, with no interaction. With measured parent-request queues it needs **14 GPUs**: $29,539 (48+14). It is a quality option, not the default.
   - The train2k-locked depth 224 needs 10 GPUs but recovers only half of DL22's gain, so it did not earn a frontier slot.
6. **Scale check** (3M → 10M → 138M, descriptive): the routing and depth gains grow with size, and DL22's gap to the whole shard grows faster.

**Next question:** per-query judge depth, spending 320 only where round one says it matters, against a fixed-224 control.
