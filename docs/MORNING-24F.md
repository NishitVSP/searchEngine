# Morning summary, 24F follow-up (24 Dec 2026)

Full answers: [DECISION-REPORT-24F.md](../DECISION-REPORT-24F.md). Audit: [AUDIT-24F.md](../AUDIT-24F.md).

1. **24F's gates did not run.** "ASTRA-24F-Which-128-Should-MiniLM-Read.md" was never received: it is not in the repo, on the laptop or in any session record. No 24F forecast, gate or selector exists yet. The corrected 24E choices stand.
2. **Preserved, not rebuilt.**
   - The 105M-page Stage 5 indexes (38 GB) were due to expire 25 Dec 11:48 UTC, and the E13h stores (27 GB) on 26 Dec.
   - Both are copied to runs 51557419962 and 51557427656, sha256-verified, kept until 24 Mar 2027.
3. **Astra's discrepancy A is real, but the prices hold.**
   - Report §4's half and no-transfer GPU counts were a transcription error (the tables say 7/8/8, 10/10/11, 14/15/16). No price used them.
   - Depth 160 was priced on E20's queue and 224/320 on E26's. On one definition, the 46+7 judge limit is 52.3-52.7 q/s, not 53.4.
4. **All three boundary forecasts held:** 261.5, 261.7 and 248.3 ms against 235-275.
   - Direct tests at every decision rate give 11 GPUs (not 12) at 100 q/s with depth 160, and 23 (not 22) with depth 320.
   - The edge is a band, not a threshold. Pass and fail interleave over about 1.5 misses/s because the simulated arrival stream changes with the rate. So the two "one fewer GPU" cells are fragile, and 24E's counts are kept for them.
5. **Repairs now follow certified K.** Depth-224 arms that certify 320 pay 80 repairs: +2 hosts at 75 and 100 q/s.
6. **The coordinator was measured** on the real 1,000 requests at 128/160/224/320 rows, with exact selection. It costs 0.94-0.97 of the d/160 scaling. With whole-request sampling, no robust GPU count moves.
7. **Genuine prefix128** costs 0.805× the GPU time of 160 rows (same session). Its quality is not computed: it is a 24F control, and its protocol is in the missing file.

**Next:** send the original 24F directive. Then Gate A runs on the 14-shard train layout, with the preserved stores, the 128-row service lists, the admission capture and the consistent cost path ready.
