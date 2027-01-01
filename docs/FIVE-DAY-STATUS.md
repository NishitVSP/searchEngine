# Five-day campaign status (28D)

- **T0:** 2026-12-29 17:47:58 UTC (IST 2026-12-29 23:17:58). **Hard stop:** 2027-01-03 17:47:58 UTC (IST 2027-01-03 23:17:58).
  The clock never resets on resume. After the hard stop only safe stopping and reporting is allowed.
- **Target:** 100 average / 200 peak searches/s at 100B pages, strictly < $30,000 per 30-day month, R3 ranking unchanged,
  integrated p99 <= 1,000 ms, judge p99 < 250 ms, two replicas, adverse states. Milestone: 75 / 150 under $28,500 with R3.
- **Production index:** run 51557419962, 20 s5idx partitions, expiring 2027-03-24.
- **Production measurement jobs:** cap 4. Used 2: 52583073108 (E65); 52684038337 (A1 D replication, dispatched
  2026-12-30 05:06:18 UTC at 03fb4cb, registry docs/registry-28d-a1.json sha256 231ea968...). Remaining 2.
- **28E directive (2026-12-30):** phases are dependency order, not calendar locks; all experiments end by
  2027-01-02 17:47:58 UTC; the final 24 hours are for reproduction, writing and closeout.
- **State after day 1:** E65 done: D is the only survivor (CPU-only: paid .805 / .816, reads .918 / .904, replies
  identical). E66 static: disk binds; 100 q/s needs <= 2.377 MB/request (D 3.597), 75 q/s needs <= 3.098; D passes 58
  statically. E67 X and T1 done (T1 is final: no rerun or rescoring); Tall sealed (03fb4cb), counting. Ledger 524 / 406 / 118.
- **Day 1 also:** D band at 58 q/s on 46+8 passes 2,870/2,870 and the E56 certificate passes (amendment A2): 58 q/s is the
  highest verified grid point (simulated, analytical disk), pending the D replication. Nothing is running.
  Day-1 CI: 6baeb33 failed (a debug-only overflow in a test helper), corrective d1108ad green.
- **Next exact step (day 2):** `gh workflow run e65-served.yml --ref main -f registry=docs/registry-28d-a1.json` (the
  registered D replication, job 2 of 4), then the E67 T family: register its replay inputs, run two extra exact v1 replays per shard (budgets b-1 and b+1 on the
  I-ordered training routes), enumerate T1 directly, and count Tall with a compiled DP helper (pure Python is too slow
  for 616,227 vectors x 1,600 queries); validate Tall by full enumeration on the first two queries.

## 28E progress (2026-12-30, UTC)

- 05:06 A1 replication dispatched (run 52684038337, job 2 of 4). 28E registration baf95da; job-3 registration and code 2759f1c (CI green).
- E67 Tall done (905591f): oracle +.00794, uniform -.00137 vs B, 49 queries improved; validated (T1 subset = direct on all
  1,600 queries; full 616,227-vector enumeration = DP on two queries). T11 (02003f8): one moved range captures .767
  (p5 .601): the "most" claim rule fails. E67 new judged pairs: 2,839 + 1,068 + 1,085 = 4,992.
- A2 coverage audit: all 2,870 cells ran with 7 active judges (billed - 1); no all-8-active cell, no static worst loss (13).
- E68 pilot (a959297): avoidable fraction .1789 (lazy eligible); F refills 0 on the v1 shards (early refill ineligible:
  zero denominator). Job 3 arms: B, D, Ld (36 cells). Ld exact on 22,400 local requests; mutants caught.
- Running: A1 on the runner; burst-budget analysis locally (runs/phase28e/burst-D1.json).
- Next exact steps: when A1 ends, `gh run download 52684038337 -n e65-final -D <scratch>/a1`, account with
  `E65_REG=docs/registry-28d-a1.json python3 python/e65_account.py summarize <root>`, apply the A1 predicate; then
  dispatch job 3: `gh workflow run e68-served.yml --ref main -f registry=docs/registry-28e-job3.json`; then the coverage
  extension at 58 on the conservative replicated inputs.
- 05:50 A1 complete: D replicated. Job 2 paid .842/.812, reads .908/.902, p99 .943/.921 (measure/load); lower paid CPU
  in 5/5 and 2/2 blocks; 0 violations over 18,000 responses. Conservative inputs over both jobs: 3.5974 MB (job 1 load),
  process ratio .8372 (job 2 measure). runs/phase28e/a1-replication.json.
- 06:25 Burst budget done (runs/phase28e/burst.json): A2 and the 27C control reproduce; largest permitted MB at the
  upper tick 3.80 (58, loss 13), 3.125 (75, loss 0), 2.42 (100, loss 26); static targets 3.098 / 2.377 bind.
- 06:25 Coverage extension started locally (4,100 cells, 58 q/s on 46+8; Python e34 path, two workers).
- 06:43 Job 3 complete (run 52690020082, 1aa6d31, Intel Xeon 6975P-C, /dev/mapper/cow-root): 54,000 responses, 0
  mismatches. Ld systems survivor vs B (reads .876/.882), mechanism gate vs D fails (.959/.963 > .95): job 4 conserved
  (jobs used 3 of 4). Absolute bytes ~2.07x jobs 1-2 on this storage stack (disclosed sensitivity).
- Next: ingest coverage (N15/N16); ladder screen then bands for 60 on 48+10 and 65 on 50+12
  (`python3 python/e28e_ladder.py screen runs/phase28e/ladder-screen.json`); window fractions
  (`python3 python/e28e_windows.py runs/phase28e/windows.json`); T11 per-m bands for figure 2; morning note.
- 08:31 Coverage extension 4,100/4,100 (58 on 46+8). 08:56 ladder screen: 65 on 50+12 and 60 on 48+10 pass E56 and the
  judge guard. 11:20 65 on 50+12 band 4,100/4,100 (worst p99 .439 s): highest verified grid point.
- 12:30 Close-out while the 60 on 48+10 band was still running (the laptop had to sleep). Restart:
  `E31_POOL=2 python3 python/e28e_ladder.py band 60 48 10 <scratch>/lad60` (about 2 h), then add its row.

## 28F/28G (2026-12-30, UTC)

- 16:58 28F registration cb99cb9 (REGISTRY-28F.md, docs/registry-28f.json sha256 51d6514a...) pushed with [skip ci];
  job 4 dispatched once: run 52797239322 (elapsed from T0: 23 h 10 min). Jobs used 4 of 4.
- 17:02 28E 60 q/s band on 48+10 finished (3,280/3,280) after resuming from a laptop sleep.
- 17:06-17:09 E70 phase 1 (labels blocked) sealed; 17:09 phase 2 evaluated once: continue rule fails (retired).
- 17:13 50 q/s screen passes (E56, judge guard); 4,100-cell band started (original-goal check).
- 18:21 Job 4 complete: plain stack, calibration valid, controlled branch, 108,000 responses, 0 differences; 32 KiB
  readahead passes the joint primary gate (reads .76); memory penalty material (+7% at 2,615 MiB); native restored.
- Queued after the 50 band: 75 q/s on 48+10 screen and band on the 32 KiB scenario (runs/phase28f/scenario-d32.json).
  Restart if interrupted: `E31_POOL=2 python3 python/e28e_ladder.py band 75 48 10 <scratch>/lad75 runs/phase28f/scenario-d32.json`
  (screen first: `python3 python/e28e_ladder.py screen-point 75 48 10 runs/phase28f/screen75-d32.json runs/phase28f/scenario-d32.json`).
- Disk minima: D: 6.69 GB free; scratch on C: 2.0-2.1 GB; no VHDX growth.
- 18:58 50 q/s band on 46+8 complete: 4,100/4,100 (worst p99 .386 s): the original goal is met in projection.
- 19:01-21:06 75 q/s on 48+10 on the 32 KiB scenario: screens pass, full band 3,280/3,280 (worst p99 .746 s):
  the 75 / $28,500 milestone is met in projection, conditional on one unreplicated VM. 100 q/s not eligible.
- 21:10 Close-out (T0 + 27 h 22 min): verifier 181 checks, manifest 137 claims (28E manifest kept as
  docs/evidence-28e.json); ledger 562 / 440 / 122. Nothing running. No production jobs remain; no fifth job.


## 28H/28I progress (2026-12-31, UTC; final round, local only)

- 02:41 Inventory: HEAD c25ea82 = upstream, CI green; D: 6.68 GiB free; scratch 2,055 MB; VHDX 133.638 GB.
- 28H registration pushed at 0edf3f9 (REGISTRY-28H.md, docs/registry-28h.json; forecasts H01–H20) before any grid,
  E72 or E73 real-trace output.
- 02:55 E72 suite: 1,000 fixtures, 0 differences (Python, numpy, Rust debug and release); 370 relaxation fixtures, 0
  violations; six mutants caught.
- 03:10 E72 panel, 60 states: primary median gain +153 over matched E56; no primary exclusion; 0 dominance violations.
- 03:11 E71 static grid: highest static q 85; 80/50+12 worst 5.924 GB/s.
- 03:14 E73 regression: 48 cells, 0 differences (bit-identical index completions). Primary 75/48+10: CPU-only passes,
  coupled fails on all five seeds (p99 3.8–6.0 s); 9 GB/s is the smallest tested passing bandwidth.
- 03:18–04:05 E71 screen: 85 excluded by E72; 80/50+10 passes every screen; 75 on 46 hosts excluded by E72; the 75
  anchor passes. Frozen 80/50+10, alternate 75/48+10 (already confirmed). Manifest sha256 fa92e99d….
- 04:06–04:27 E73 mandatory screens: every coupled screen fails (600/600 cells), every CPU-only twin passes. No coupled
  band triggered.
- 04:32 Confirmation band for 80/50+10 started (4,100 cells, e28e_coverage protocol, typed active fields).
- 10:28 Confirmation band complete: 80 q/s on 50+10 passes 4,100/4,100 (worst p99 .808 s, judge .213 s), the highest
  rate passing every legacy gate on the 32 KiB input; it fails the stricter E73 screen like every row.
- 10:30 Band audit: the 50, 58, 60, 65 and 75 bands recount exactly from committed cells; bills, workers, routers and
  active fields check. Ledger 582 / 453 / 129. D: free minimum 7.171 GB; scratch at most about 2.08 GB; VHDX unchanged.
- **Final status (2026-12-31):** the five-day campaign is closed. No experiment, band or job is running; all four
  production slots were used before 28H; no fifth job. The next useful external action is the unexecuted, separately
  authorized protocol in docs/TARGET-HOST-REPLICATION.md.

## Follow-up 28J/28K (2027-01-01, owner-requested after the close; separate registry, the record above unchanged)

- 12:17 J0. 12:26 registration `3b01843` pushed (`[skip ci]`) before any endpoint.
- 12:29 E74: unchanged FIFO 50/46+8 D32 screen 94/120; 58 and 60 q/s A1 controls 5/5 rejected each.
- 12:34–12:37 E75 suite passes (oracle, exhaustive minimum, Rust bitwise, mutants); M0–M4 panel: S/F .459 on M0,
  T/S .994, T/K 1.000; challenger frozen as S.
- 12:40–13:26 50 q/s anchors: S passes the extended screen at 46+8 on D32 and A1; FIFO first passes at 46+9 (D32) and
  52+10 (A1).
- 14:27 D32 50 band 4,100/4,100 (S). 15:27 A1 50 band 4,100/4,100 (S). 15:51 throughput winner 70 q/s on 52+9.
- 16:01 E77 live: 24,000 timed parents, 0 reply errors, identical replies; faults all explicit.
- 17:01 70 q/s band 4,100/4,100 (S). 17:14 sensitivities and counterfactuals. 17:19 matched FIFO control band rejected.
- No measurement workflow, $0, D: free minimum 7.17 GB, scratch peak 2.02 GiB, VHDX unchanged. Nothing left running
  after the 28K commit.
