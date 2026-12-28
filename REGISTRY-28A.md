# 28A · Served interval routing

Base 271a027. Kickoff 28 Dec 2026 17:40 UTC, stop by 29 Dec 01:40 UTC. This commit freezes the design and the runner implementation before dispatch. R3 stays the default. No fitting or parameter selection. The two free standard jobs are one measurement job and one final serial CI job, each capped at 255 minutes. Keep the registration push separate from CI. No additional jobs or new corpus. Stop heavy local work on scratch or disk guard failure, keep completed evidence, and never replace a bad cell.

## E58 · Delivered replies

Use the Stage 5 generation from 51557419962 (104,938,071 pages), E54 prep, E38 request streams and server, four workers and four outstanding requests, m=4, K=160, C2 and floor. R3 runs U at frozen Q+3. I0 runs U at Q with the exact E53 fast implementation and frozen 41-column I-full, FNV64 7f75aef7eec26979. Enforce generation binding. Timing uses dev query text without judgments. Disjoint warm and measure, cwarm and load. Fresh 2,906 MiB cgroups, zero swap, drop caches before each warm-up. Order for measure 1,000 is RI IR RI IR RI. Load 2,000 uses RI IR. R means R3, I means I0.

Server process CPU between post-warm mark and end per measured request plus the same cohort's E54 common policy-thread and stem CPU is paid CPU. Physical decimal MB from cgroup read bytes over the same mark-to-end interval. Use E38 closed-loop client p99 from send to receive, nearest rank. Also report server p99, retries, fallback, throughput and raw CPU. Take within-adjacent-pair I/R ratios then median by cohort (midpoint of two for load). Require paid and read each <=.90 and client p99 <=1.10 on both cohorts. Each cell must be complete, valid and have <=1% fallback, zero unresolved proofs, bypass, OOM, swap, generation or reply error. Zero correctness mismatches required.

Capture the actual measured frame contents privately after the clock. Remove variable timestamps only. Check identical semantic replies on every repetition within an arm and cohort. Audit each distinct ordinal in both cohorts and arms against a reference route, local proof, exact certified prefix strictly above the largest certificate and independent point scores for every hit. Reject missing replies, malformed records or inconsistent identity. Verification runs outside timing. The claim concerns the shard response, not a new relevance measurement or real network latency.

## E59 · Repair demand

For each actual first-wave response apply E44's keyed plan on the returned domain at rank [1,4,16,open] by ordinal mod four (unavailable rank opens the threshold), and separately the local accepted rank 160. Count nonempty shard contacts and selected ranges, once per unique query per arm. Use E44 probe MB per nonempty contact for Q3 and Q respectively. Show the 40-contact stress at 953 shards with these coefficients. Probe probabilities are single-shard counterfactuals. The global cutoff is unobserved. Do not multiply single-shard probabilities by 953 or use local retry counts as global demand. Keep 40 in the main replay. Report a conservative Q3 repair-byte sensitivity for I0.

## E60 · Frontier

With complete validated inputs, rerun E57 accounting and the E57 C0 band. Use the median absolute measure MB/request per arm and the median paired served process CPU ratio on the Rust term only. Report load sensitivity and measured paired read ratio separately. Keep E57 policy, analysis, transfer, Q3 repair CPU and evidence assumptions. Disk uses E49 actual placement at the upper tick, healthy and worst of all single losses, I0 with the Q keyed coefficient and R3 with Q3. Keep the conservative Q3 byte sensitivity. Evaluate 46+8 at 50 and 58 q/s, 40% hits, twice-average peak, 8 and 7 active judges. Both historical and matched CPU, C0 healthy and lost 0/10/23, 41 ticks from -1 to +1 misses/s by .05, seeds 49201..49205. Reuse identical queue inputs where possible. Frozen E49 validity, finite completion, utilization <1, no growth, judge p99 <250 ms and integrated p99 <=1000 ms. Require all 205 cells per state and disk <=6 GB/s. A missing cell is unverified. On a price miss with valid data show diagnostic results only. No measured-input claim before these runs. No new capacity or bill adopted even on a pass.

## E61 · Conditional transfer

Only complete existing 24E indexes, route and feature inputs, and available judge inputs permit the 14-shard DL21/22 replay. Missing inputs block the stage. Freeze I0, R0 and R3 lists at 160 and commit hashes before opening any held-out judgments. Same MiniLM-L6 fbf9045 fp32 assembly, 32 pairs (16 then 8 only on OOM), no training. Evaluate nDCG@10 once. Require I0 minus R3 >=-.003 on each and mean >=+.005. Publish R0 and all misses. No substitute data.

## Forecasts

Point to summary.json under runs/phase28a. Both endpoints inclusive. Unavailable results remain blocked or untriggered. The earlier paired ratios, E44 contact inputs and E57 frontier motivate these ranges. Gates are independent of interval hits.

| ID | Endpoint | Unit | Min | Max |
|---|---|---|---:|---:|
| 28A-F01 | e58.measure.paid | ratio | 0.68 | 0.84 |
| 28A-F02 | e58.measure.read | ratio | 0.7 | 0.87 |
| 28A-F03 | e58.measure.p99 | ratio | 0.62 | 1.08 |
| 28A-F04 | e58.load.paid | ratio | 0.68 | 0.85 |
| 28A-F05 | e58.load.read | ratio | 0.7 | 0.89 |
| 28A-F06 | e58.load.p99 | ratio | 0.6 | 1.12 |
| 28A-F07 | e58.measure.I0_MB | MB/request | 2.7 | 3.38 |
| 28A-F08 | e58.measure.R3_MB | MB/request | 3.45 | 4.28 |
| 28A-F09 | e58.measure.I0_retries | requests per 1000 | 0 | 2 |
| 28A-F10 | e58.measure.I0_fallback | requests per 1000 | 0 | 4 |
| 28A-F11 | e58.correctness.mismatches | replies | 0 | 0 |
| 28A-F12 | e59.measure.probe_delta | I0 minus R3 contact fraction | -0.12 | 0.1 |
| 28A-F13 | e59.load.probe_delta | I0 minus R3 contact fraction | -0.12 | 0.1 |
| 28A-F14 | e59.measure.I0.probe_MB | modeled MB per probe parent | 0.1 | 0.6 |
| 28A-F15 | e60.disk.50.I0.worst | GB/s upper tick | 3.7 | 4.85 |
| 28A-F16 | e60.disk.58.I0.worst | GB/s upper tick | 4.25 | 5.55 |
| 28A-F17 | e60.disk.58.R3.worst | GB/s upper tick | 5.45 | 6.85 |
| 28A-F18 | e60.band.50.historical.down.healthy.passed | cells | 205 | 205 |
| 28A-F19 | e60.band.58.historical.down.lost0.passed | cells | 185 | 205 |
| 28A-F20 | e60.band.58.matched.down.lost23.max_judge_ms | ms | 180 | 253 |
| 28A-F21 | e60.band.58.historical.all.healthy.max_p99_ms | ms | 230 | 520 |
| 28A-F22 | e61.dl21.I0_R3 | nDCG@10 | -0.008 | 0.03 |
| 28A-F23 | e61.dl22.I0_R3 | nDCG@10 | -0.012 | 0.04 |

Label runner observations measured, trace outputs simulated, owner calculations analytical, borrowed rates assumed and unknown production behavior unverified. Record all failures and deviations. Stop after the report, verification and CI.
