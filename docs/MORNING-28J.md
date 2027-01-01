# Morning note · 28J/28K (15-hour follow-up after the closed campaign)

**In the coupled CPU, disk and judge replay (6 GB/s per host assumed), an ordinary first-wave pacer makes 50 average /
100 peak searches per second at 100B pages pass all 4,100 band cells on 46 index hosts + 8 judge GPUs for $26,998.11
per 30 days, on the original failing storage input and on the 32 KiB input; unchanged dispatch fails both.**

| Fleet | USD / 30 d | Offered avg / peak | Storage | Schedule | Cells | Worst p99 | Worst judge p99 | Class |
|---|---:|---|---|---|---:|---:|---:|---|
| 46+8 | 26,998.11 | 50 / 100 | A1 3.597 MB | S | 4,100 / 4,100 | .868 s | .102 s | full simulated pass |
| 46+8 | 26,998.11 | 50 / 100 | D32 2.937 MB (one VM) | S | 4,100 / 4,100 | .399 s | .125 s | full simulated pass |
| 46+8 | 26,998.11 | 50 / 100 | D32 | F (unchanged) | 3 of the first 400 fail | .573 s | .251 s | band rejected |
| 52+9 | 29,501.67 | 70 / 140 | D32 | S | 4,100 / 4,100 | .704 s | .128 s | full simulated pass |

1. **Unchanged 50/46+8 D32: no.** 28H never ran D32 at 50 q/s. The 120-cell screen passes 94: all 26 failures are judge
   p99 ≥ 250 ms with one judge down (first: historical, host 13 lost, 59/s, seed 49105, 7 judges); worst p99 .678 s. Its
   full band on the same fleet fails at a healthy 60.9/s cell (judge .251 s). The direct 58 and 60 q/s A1 controls
   reject 5/5 each.
2. **Same A1 input, pacer: yes.** M0 median p99 1.672 → .771 s, judge .40 → .10 s, 5/5 seeds; identical work per host.
   Admission wait moves the tail's waiting into one queue (722 ms mean in the worst 1%) and shortens the first wave,
   repairs and evidence from 599/584/512 ms to 39/24/18 ms; the median parent gets 142 ms faster. Unchanged dispatch needs
   52+10 ($29,802.75) on A1 and 46+9 ($27,299.19) on D32. The equally simple standard control (S) is the one that works.
3. **T did not survive its controls.** T/S .9944, T/K 1.0000 on M0 (required ≤ .95). The theorem holds (oracle 2,000/2,000,
   exhaustive minimum on 120, Rust bitwise, 7 mutants caught) but buys nothing over uniform spacing; its claim is retired.
4. **Cheapest complete 50:** 46+8 with S, both inputs ($208.32 per million offered searches). **Highest complete row under
   $30,000:** 70 q/s on 52+9, D32, S ($29,501.67; $162.60 per million). **75 q/s below $28,500: no;** no 75 row passes
   under $30,000 (the one surviving pre-screen, 54+8, fails the judge guard; nine GPUs cost $30,235.83). Most limiting
   assumption: 6 GB/s sustained per host under these bursts, with one-VM byte counts.
5. **Real processes (E77):** the Rust issuer drove two `se e38-serve` shards on a generated 2 × 8,192-row fixture: 24,000
   timed parents (50,400 shard replies), 0 missing, 0 invalid, 0 duplicate, normalized replies identical across F/S/K/T
   (18,900 comparisons), 0 early grants, T overshoot p99 2.45 ms, decision 3.5 ns. Twelve injected faults all failed
   explicitly (0 silent successes). `SE_BIN=... python3 scripts/demo_28j.py`.
6. **Strongest adverse:** on A1 the pacer fails with +10% realized bytes (2.47 s), 30% cache (2.42 s), SCV 7 (1.09 s) and
   4.5 GB/s (excluded by conservation); on D32 only 4.5 GB/s breaks it (2.93 s). A target host materially under 6 GB/s,
   or A1 bytes ~10% above calibration, reverses the A1 headline. All of it is simulation; `docs/TARGET-HOST-REPLICATION.md`
   stays unexecuted.
7. **Forecasts J01–J30: 28 held, 2 missed (J16, J24; both favourable), 0 unscored. Ledger 612 / 481 / 131.** Deviations:
   8-cell repro supplement, kernel temp in RAM, pre-screen before guard and bound, issuer CPU overrun (sensitivity at
   300 µs), J27 pooled over 6,300 grants, fourth band = matched F control. Jobs 0, spend $0, scratch peak 2.02 GiB, D:
   free minimum 7.17 GB, VHDX unchanged. Registration `3b01843`; results in the 28K commit; CI on that push. Nothing is
   left running.
8. **Next (not run):** one target-class host, the recorded paced 50 q/s grant sequence against one shard group: does it
   read ≤ 2.937 MB × 1.10 per shard-query at ≥ 6 GB/s sustained? Either failing removes the A1 margin. About a day of one
   rented host; needs the owner's authorization.
