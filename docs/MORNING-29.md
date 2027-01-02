# Morning note · round 29 (48-hour window; computation finished at T29 + 9.6 h)

**At 50 average / 100 peak q/s the model passed 4,100/4,100 cells on 46+7 for $26,697.03 per 30 days. At 75 / 150
q/s it passed 4,920/4,920 cells on 52+10 for $29,802.75. Both use the one-VM D32 input (2.937 MB per first-wave shard
request), an assumed 6 GB/s per index host, a 40% cache, and dispatch timing measured on this laptop through the
bounded grant clock V and a real 953-assignment owner fan-out.** We ran local processes and sockets only. The target
hardware assumptions are not validated: 37–42 distinct full-size shards per host, a sustained 6 GB/s, and the real
network.

1. **A1 at 50 and D32 at 70: restored in the more demanding simulation.**
   - **Timing.** The measured grant-to-ACK cost b is 1.10–1.27 ms per grant through the owner fan-out, against B = ⌊S/3⌋
     = 4.54 ms (A1) and 3.29 ms (D70). V's saturated interval therefore equals the nominal gap: 13.611 ms on A1 and
     9.876 ms on D70. Strict A would spend S + b, or 14.32 and 10.59 ms on the frozen pairs.
   - **Bands.** A1 50 on 46+8 passes 4,100/4,100 (worst .870 s). D70 on 52+9 passes 4,100/4,100 (.705 s). Strict A on
     the same inputs fails its screens (8/80 each, worst 1.68 and 2.01 s).
   - **Headroom and breakpoints.** Over 66 busy V owner-transport captures the mean excess over B stays ≤ .018 ms, with b p99 ≤ 2.03 ms and one 39.4 ms scheduler stall that V absorbed. +1 ms per
     grant still passes everywhere. +3 ms passes D50 but fails A1 50 and D75b.
2. **D50 survived the larger sender test.**
   - **Result.** 4,100/4,100, worst .401 s, judge .125 s, on 46+8 ($26,998.11), against .454 s in 28L's two-server
     ACK run.
   - **What carried it:** V, C0, owner-transport timing, 6 GB/s and D32 bytes. Its margin is real: it passes to 5.25
     GB/s, +10% bytes, 30% cache, SCV 7, +3 ms and 25% lost overlap, and every single loss at five seeds (230/230).
   - **Cheaper fleet.** The same path passes on 46+7 (4,100/4,100, judge .172 s): $301.08 cheaper.
3. **The replica table exists for every fixed loss.**
   - **Validity.** All 149 states (H = 46, 48, 52) were built by integral flow on the real E24 pairs and independently
     checked, with 0 window excess.
   - **Theorem.** Over any k consecutive turns every host serves ⌊kN/m⌋ or ⌈kN/m⌉ first-wave calls, the minimum
     possible maximum.
   - **Cost.** Healthy owners per parent double (×2.0), and frames grow from 79 KB to 83 KB.
   - **Against the controls.**
     - Versus Spread, Quota wins .911 (5/5). Versus its own shuffled rows it ties (.999, 3/5), so the ordering claim is
       retired (P27 = 0).
     - The gain comes from the shorter equalized-cycle gap (9.464 vs 9.876 ms), which E34 Spread already gives.
     - Spread is the plan that carried 75 q/s.
4. **75 q/s is confirmed below $30k; the old $28,500 target is not.**
   - 75 on 52+10 Spread passes (4,920/4,920, .823 s).
   - 75 on 52+9 is excluded by the judge guard (251 ms at 9 GPUs).
   - 77.5 on 52+10 fails its screen (79/80; extended 353/360, worst 1.004 s).
   - The old 75/$28,500 milestone stays missed: 52+10 costs $29,802.75.
   - Highest tested confirmed rate: 75 q/s. Cheapest confirmed 50: 46+7, $26,697.03. This is a list of measured cases,
     not a proof of an optimum.
5. **100 q/s fails at aggregate conservation.** W = 2,839.06 MB per parent and λ_upper = 121/s. At 52 hosts each
   survivor needs 6,736 MB/s even with perfect balancing. Staying at 6 GB/s would need first-wave bytes of ≤ 2.612 MB
   per shard request (−11.08%). No (H, G) under $30k fits; 54+9 is $30,235.83. 100 q/s needs fewer bytes or faster
   disks.
6. **What ran where:**

   | Evidence | Data, size and clock |
   |---|---|
   | Real two-shard search engine (E80) | two `se e38-serve` processes on 2 × 8,192 generated rows, plus a true two-copy replica check; issuer CPU 2–3% |
   | Synthetic owner endpoints (E82) | 953 logical assignments framed to 46–52 local sockets, 80-byte records, 79–83 KB per parent; fan-out CPU 0.8–1.1 ms per parent |
   | Old runner measurements (inherited) | the per-request CPU traces and D32 / A1 bytes (the one-VM job-4 input) |
   | Simulation | everything else: the E73 CPU + disk queues, GPUs, repairs, evidence, 6 GB/s |

7. **Reviewer path.**
   - `python3 scripts/demo_29.py` runs offline in under 1 s.
   - `python3 scripts/reproduce_29.py --check` and `--proof` need only the standard library. `--cell` recomputes a
     saved band cell exactly.
   - Page: [reviewer/interval-schedule.html](reviewer/interval-schedule.html). Note:
     [MANUSCRIPT-29.md](MANUSCRIPT-29.md). Registry: [REGISTRY-29.md](../REGISTRY-29.md). Report:
     [DECISION-REPORT-29.md](../DECISION-REPORT-29.md). Ledger rows 623–659.
8. **Forecasts, spend and state.**
   - **Forecasts:** 36 held, 1 missed (P38, favourable: +3 ms passed 5/5), 0 blocked, 1 untriggered (P35). Ledger
     659 / 527 / 132.
   - **Spend:** $0; 0 measurement workflows; 5 of 8 band slots used.
   - **Resources:** D: free minimum 7.16 GB; scratch peak 2.84 GiB including retained; memory peak 1.48 GiB; VHDX
     unchanged.
   - **Git:** registration `ef52ddd`, then the results commit; CI is reported after the push. Nothing is left running.
   - **Not done:** optional item 3, the 953 per-shard frames against owner-batched frames.
9. **Next, not executed.** Replay the sealed 50 q/s D32 grant sequence against one shard group on one target-class
   NVMe host holding distinct shards.
   - **Falsifier:** sustained reads below 5.25 GB/s at the paced D50 rate, or first-wave bytes above 2.937 MB × 1.10
     per shard request. Either removes D50's tested margin.
   - **Prerequisites:** 37–42 distinct full-size shards and two hosts (the project has 1 shard and 0 hosts). No rental
     is authorized.
