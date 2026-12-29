# 28A morning note · 29 Dec 2026

**Keep R3.** I0 passed the live shard test. The 46-index-host, eight-judge comparison stays at **$26,998.11/month** for 100B pages. No promotion or savings claimed.

- **Measured on 104,938,071 FineWeb pages.** I0 used 27% less paid CPU and 21–23% fewer read bytes across two cohorts. Client p99 fell 15–17%. All 18,000 replies passed the registered shard checks. The audit rescored 505,529 hits across 6,000 distinct arm/ordinal cases. Zero I0 retries or fallbacks.
- **Repair demand.** Probe contact fractions changed by −0.005 and −0.004. The 953-shard replay still charges 40 repair contacts. The true global count is unknown.
- **Simulated fleet.** All 6,560 cells passed, including the three named host losses with one judge down. Disk demand uses 3.084 measured MB per shard request, replacing the 3.047 MB estimate.

| Average q/s | Highest integrated p99 | Highest judge p99 | Worst modeled host read rate |
|---:|---:|---:|---:|
| 50 | 307 ms | 164 ms | 4.18 GB/s |
| 58 | 378 ms | 212 ms | 4.84 GB/s |

This assumes 40% cache hits and 6 GB/s per host. The disk check covers average bandwidth and leaves burst stalls unverified. A live 100B-page deployment remains untested.

**The next experiment** should recover v2 at depth 160 with frozen I0, R3 and R0 while the 14 rebuilt indexes still exist. The previous workflow discarded them. Transfer is blocked and judgments stayed sealed.

**Record.** 21 forecasts held, none missed, two blocked. Lifetime 371/488 held. The owner extended the window after artifact retrieval hit a usage limit. Rules stayed frozen. $0 spent.

[Decision report](../DECISION-REPORT-28A.md) · [Evidence](../runs/phase28a/summary.json) · [Runner](https://github.com/NishitVSP/searchEngine/actions/runs/52351306096) · `python3 scripts/reproduce_28a.py --check`
