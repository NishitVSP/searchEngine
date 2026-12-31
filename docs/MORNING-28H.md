# Morning note · 28H/28I (final campaign round)

**1. What a reviewer can say about each rate** (projected bills per 30 days; models, not deployments)

- **50 q/s, 46+8, $26,998.11, jobs-1–2 input (3.597 MB):** passes every legacy gate (full 4,100-cell CPU-only band,
  static 4.88 GB/s ≤ 6, burst test). **Fails** the stricter disk-queue screen: 0/120 cells, p99 1.03–1.74 s against
  ≤ 1 s, judge p99 ≥ .264 s against < .25 s. The busiest disk runs at .82 utilization.
- **65 q/s, 50+12, $29,670.75, same input:** passes the legacy band. Coupled p99 reaches 11.4 s at .988 disk
  utilization.
- **75 q/s, 48+10, $28,334.43, job-4 32 KiB input (2.937 MB, one VM):** passes the legacy band. Coupled p99 is
  3.8–6.0 s on all five primary seeds. The smallest tested bandwidth that passes is 9 GB/s per host.
- **80 q/s, 50+10, $29,068.59, 32 KiB:** passes every E71 screen and the complete 4,100-cell legacy
  band (worst p99 .808 s, judge .213 s). Coupled p99 reaches 12.2 s.
- **100 q/s:** analytically excluded. Perfect balancing needs ≥ 58 hosts and ≥ 9 judges, $31,704.15 > $30,000.

**2. The conservation bound excludes 100 before any placement.** λW = 343.527 GB/s against 6 GB/s per surviving host.
One change at a time on 50+12: 14.6% fewer first-wave bytes (2.508 MB), or 7.01 GB/s per host, or 59 hosts, or a
48.7% cache hit rate.

**3. The all-interval bound is verified.** 1,000 fixtures equal the quadratic oracle (Python, numpy, Rust debug and
release); 370 relaxation fixtures show 0 violations; six mutants are caught; 0 dominance violations. It tightened the
certified late count by a median of 153 parents on the primary panel (5 of 5 seeds). It changed two decisions:
85 q/s on 52 hosts (1,673 > 1,664, where E56 gave 1,170) and 75 q/s on 46 hosts (1,494 > 1,468, where E56 gave 1,019)
are excluded, although E56 had passed them.

**4. The CPU-only replay did not survive the coupled disk model.** On the same parents (seeds 49101–49105, 75/48+10,
host 0 lost, 9 judges), p99 rose from .67–.73 s to 3.77–5.96 s, judge p99 to .48–.54 s, at busiest disk utilization
.94–.95 (host 24, the lost host's partner). Sampled evidence changes p99 by ≤ .0015 s; omitting evidence disk still
fails (2.6–4.0 s). In coverage, every mandatory screen fails, 600 of 600 coupled cells, while every CPU-only twin
passes. No coupled band was triggered. Still unmeasured: the target host's bytes, its service curve under bursts, its
IOPS, and the CPU transfer.

**5. Strongest original contribution:** a verified, fast, exact reformulation of a necessary deadline bound for
fan-out requests, and a coupled replay showing that a static bandwidth check at the mean is not sufficient for p99 under
bursty arrivals. What failed: every throughput claim under the stricter queue, and H04 (judges are less binding than
forecast). Reviewer page `docs/REVIEWER-100B.md`; manuscript `docs/MANUSCRIPT-28H.md`; scripts `python/e71_grid.py`,
`e72_bound.py`, `e73_replay.py`, `scripts/e72_bound.rs`, `scripts/e73_kernel.rs`; protocol
`docs/TARGET-HOST-REPLICATION.md`.

**6. Totals and state.** 28H forecasts: 20 scored, 13 held, 7 missed, 0 blocked, 0 untriggered. Ledger 582 / 453 / 129.
Spend $0. D: free minimum 7.171 GB (floor 6.0); C: scratch at most about 2.08 GB of 3.07 GB; VHDX unchanged (133.638 GB).
Commits 0edf3f9 (28H registration) and the 28I commit that adds this note; CI runs on that push. All four
production slots were spent before this round; none was used. Nothing is running, and the campaign is closed.
