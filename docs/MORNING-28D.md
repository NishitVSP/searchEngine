# 28D day 1 · 30 December 2026

**R3 replies unchanged; nothing reaches 75 or 100 q/s yet.** One production job (of four), $0.

| vs B, measure / load | Reads | Paid CPU | p99 | Verdict |
|---|---|---|---|---|
| C exact list-end hints | .98 / .99 | 1.00 / 1.00 | .92 / 1.41 | no |
| R + MADV_RANDOM | .87 / .90 | 1.00 / 1.03 | 2.04 / 1.55 | no (tail) |
| **D range-clipped, direct-start cursors** | .92 / .90 | **.81 / .82** | .95 / .80 | **CPU survivor** |
| F as D at 8 KiB | .76 / .75 | .82 / .84 | .92 / 1.37 | no (load tail) |

- **Correctness.** 150,000 replies, all byte-identical to B, and the original R3 audit found 0 mismatches.
- **The code finding was real.** B's hints asked for 4.64 TB past list ends; physical reads were bounded by the kernel.
- **Binding inequality.** The hottest host's disk. 100 q/s on 50+12 ($29,670.75) needs ≤ 2.377 MB/request at 6 GB/s,
  but D reads 3.597 (9.03 GB/s). 75 q/s on 48+10 ($28,334.43) needs ≤ 3.098. **58 q/s on 46+8 ($179.59 per million) now verifies with D:**
  static disk and CPU, a 2,870/2,870 queue band, and the E56 certificate all pass (simulated; replication pending). The
  judges are not binding (12 pass at 100, 10 at 75).
- **E67 (training oracle).**
  - The best of 16,384 legal routes beats B by +.0059 MRR@10, while a random route loses .0028.
  - **Half the oracle gain comes from queries that already had a positive:** distractor removal, not recall.
- **E67 conserved budget (T1).** One donor/receiver move matches X's oracle (+.0061 with 183 candidates): 13 new
  positive-bearing queries.
- **Forecasts.** 16 held, 0 missed. Ledger 524 / 406 / 118.

**Next (day 2):** replicate D on a fresh runner (registered as 28D-A1) and run the E67 conserved-
budget family. Deadline 2027-01-03 17:47:58 UTC.

[Report](../DECISION-REPORT-28D.md) · [Registration](../REGISTRY-28D.md) · [Status](FIVE-DAY-STATUS.md)
