# DECISION REPORT 28H/28I · capacity economics, an all-interval late-parent bound, and disk on the critical path

- **Clock.** T0 2026-12-29 17:47:58 UTC; experiments end 2027-01-02 17:47:58 UTC; hard stop 2027-01-03 17:47:58 UTC.
- **Registration.** 28H at 0edf3f9 (REGISTRY-28H.md, docs/registry-28h.json), pushed before any E71 grid output and
  before any E72 or E73 output on real traces. Results batch 28I.
- **Scope.** Local work on frozen traces and committed aggregates. No measurement workflow was dispatched (all four
  production jobs were already spent), no hardware rented, nothing fetched. Spend $0. R3 stays the deployment default.
- **Labels.** measured (runner jobs 1–4), analytical (conservation bounds, static owner loads), simulated (queue
  replays of measured per-request traces), projected (the 100B bill, 27A price vintage).

## Decisions

1. **The public headline is downgraded.** Every advertised rate (50, 58, 60, 65, 75 q/s) passed the registered
   CPU-only replay, the static disk check and the binned burst test. It **fails** a stricter registered sensitivity
   that queues disk work per host at 6 GB/s on the same parents (E73). Even the original goal, 50 q/s on 46+8 on the
   jobs-1–2 input, fails: 0 of 120 coupled screen cells pass, worst p99 1.74 s, while all 120 CPU-only twins pass. The
   older gates stay as scored. The stricter result is printed beside every headline from now on.
2. **100 q/s is excluded below $30,000 for this architecture** before any placement or queue is modelled. Perfect
   balancing on the 32 KiB input needs at least 58 index hosts (first wave alone) and 9 judges: $31,704.15.
3. **The all-interval bound (E72) is verified and adopted as the necessary deadline screen.** It equals a quadratic
   oracle on 1,000 fixtures in three implementations. It dominates the binned E56 in every state and roughly doubles
   the certified late count. It also excluded two fleet rows that E56 passed: 85 q/s on 52 hosts and 75 q/s on 46 hosts.
4. **The highest rate passing every E71 screen is 80 q/s on 50+10 ($29,068.59)**, and the full 4,100-cell band passes (worst p99 .808 s, judge .213 s). Under E73 it fails like
   the rest (worst coupled p99 12.2 s). It does not replace the 50 q/s original goal as the headline, and nothing is
   deployed.
5. **What would make 75 q/s defensible:** about 9 GB/s of sustained per-host read bandwidth in the coupled model (the
   smallest tested value passing the primary panel), or fewer bytes, or a real device whose service under bursts beats
   a fluid FIFO. Only a measurement on a fully occupied host can decide (docs/TARGET-HOST-REPLICATION.md).

## 1. Evidence repairs (section 1 of the directive)

- **Citation correction (dated 2026-12-31).** The 28F report cited "Zamani et al., UMass CIIR report 1452" and marked it
  unverified because the PDF fetch failed during 28F; that record stays. The verified reference is: Hamed Zamani,
  Michael Bendersky, Donald Metzler, Honglei Zhuang and Xuanhui Wang. 2022. *Stochastic Retrieval-Conditioned
  Reranking.* ICTIR '22, pp. 81–91, doi:10.1145/3539813.3545141 (publisher record; author copies at Google Research and
  UMass CIIR). It analyzes expected reranking effectiveness conditional on first-stage retrieval and develops a loss.
  E67's balanced actions and E70's exact admission counter are **not** attributed to it. DECISION-REPORT-28F.md is
  hash-locked by the 28F manifest, so the correction lives here and on the reviewer page.
- **"Highest verified" replaced by its scope.** 65 q/s on 50+12 at $29,670.75 is the highest completed 28E grid point on
  the jobs-1–2 read input (3.597 MB). 75 q/s on 48+10 at $28,334.43 passed the registered 28F checks on the job-4 32 KiB
  input (2.937 MB) from one VM. These are different input scenarios, shown side by side.
- **Denominators** (checked from the manifests): jobs 1–3 222,000 timed responses (57,000 of arm D), 30,000
  independently rescored. Job 4 108,000 (90,000 in the five D arms), 18,000 rescored, 90,000 digest-checked. Total
  **330,000 timed responses, 48,000 rescored, 282,000 compared through normalized reply digests.** These are
  repetitions of a fixed request population, not distinct queries. The reply digest covers the routed range list, each
  hit's external id and score, and the per-range certificates. The normalized wire record drops only the two elapsed
  clocks (`us`, `cpu_ns`).
- **Layered storage.** The 2 MiB example on the reviewer page is a constructed illustration of an ambiguity. On job 4,
  legacy/leaf = 1.00 on a plain VM. Job 3's data cannot determine its layer attribution, and its bytes are never divided
  by two. Calibrated counters are "guest-visible backing-device reads".
- **RAM caveat kept.** At 128 KiB with the 10% reserve probe (3.834 MB), 58 and 65 q/s fail their static disk gate.
  The 32 KiB input is the worst measured cohort/cap median, not a universal request cost. The 32% throughput gain is
  for the four-outstanding served-shard benchmark on job 4, not fleet throughput.
- **Price and band audit** (`python/e28h_audit.py`, runs/phase28h/audit-bands.json): all five committed bands recount exactly: 50 on 46+8 4,100/4,100 in 20 states; 58 on 46+8 4,100/20; 60 on 48+10 3,280/16; 65 on 50+12 4,100/20; 75 on 48+10 at 32 KiB 3,280/16. Each state has 205 cells with unique keys. The active counts taken from the labels are {G − 1, G}, and the paired cells' GPU utilization ratio is G/(G − 1) in every pair. Coordinator workers were bought at the centre rate (45 for 50–65 q/s, 44 at 75). Bills equal 7,703.79 + 367.08 H + 301.08 G to the cent, with three routers at every q ≤ 100.
- **Active judges** are now a typed integer field in every new output, validated against {G, G − 1}. In old outputs
  the count appears only in the label. The audit recovers it from the label and checks it against the paired cells'
  GPU utilization ratio G/(G − 1).
- **Exactness wording.** A shard returns a shallow certified result plus a retained list over its routed ranges, and the
  coordinator can require repairs. "Exactly equal to the exhaustive whole corpus" is false. R3 against H (every range,
  same judge depth): dev MRR@10 .3520 vs .3739 (−.0219); DL19 .7129 vs .7435 (−.0306); DL20 .6660 vs .6968 (−.0308);
  DL21 .6318 vs .6615 (−.0297); DL22 .4669 vs .5027 (−.0358). Readahead changes no relevance.

## 2. E71 · what the purchased machines can carry

**Analytic** (`runs/phase28h/e71-analytic.json`; the directive's arithmetic reproduced to the stated digits):
W = 2,839.063 MB per miss and λW = 343.527 GB/s at 100 q/s, so H ≥ 59 under one loss (60 for two equal banks). The
first wave alone is 338.698 GB/s (H ≥ 58). E[s] = .06347 s of judge GPU per parent, identical in the 25B trace and the
25A cohort, so λE[s] = 7.68 at 100 q/s and at least 9 judges are billed. The relaxed cheapest fleet is 58 + 9 at
$31,704.15. One assumption at a time on 50+12: f ≤ 2.508 MB (−14.6%), 7.01 GB/s per host, 59 hosts, or a 48.7% hit
rate. Removing 14.6% of identical first-wave shard requests at 50 hosts would close the bytes under perfect balancing.
No routing method is claimed to achieve that. The real C0 hottest-owner break-even at 50+12 is 2.377 MB against
2.508 for perfect balancing, a 5.2% placement gap. The price envelope's best relaxed pair is 54 + 8 ($29,934.75),
bounded at 91.07 q/s by the judges.

**Grid and screen** (`runs/phase28h/e71-static.json`, `e71-screen.json`, write-once manifest sha256 fa92e99d…):

| q | Static | Screened pairs (first three by bill) | Outcome |
|---:|---|---|---|
| 100, 95, 90 | no pair | — | aggregate disk or judges exclude every priced pair |
| 85 | 52+8 … 52+10, 54+8 | 52+8, 52+9, 52+10 | all **excluded by E72** (lost 10, seed 49105: 1,673 > 1,664; E56 1,170 of 1,849) |
| 80 | 50+8 … 50+13, 52+8 … 52+10, 54+8 | 50+8, 50+9, 50+10 | 50+8 and 50+9 fail the judge guard (p99 566, 264 ms); **50+10 passes**: E56 and E72, guard (worst 202 ms), 300 E34 cells (worst p99 .835 s) |
| 75 | 46+8 … 46+12, 48+8 … 48+10, 50+8 | 46+8, 46+9, 46+10 + anchor 48+10 | 46-host pairs **excluded by E72** (lost 0, seed 49105: 1,494 > 1,468; E56 1,019 of 1,631); anchor passes (240 E34 cells, worst .737 s) |

Frozen: **80 q/s on 50+10**; alternate: 75 on 48+10, already confirmed by the 28F band. Unscreened eligible pairs
(beyond the first three at their q): 85/54+8; 80/50+11 … 50+13, 52+8 … 52+10, 54+8. H04 exception: the guard at 80 with 10
billed **passes**, so H04 missed.

**Confirmation** (full 28E band, typed active fields): The complete 28E band **passes 4,100/4,100** (20 states: judges 10 and 9 active as typed fields, historical and matched, C0 healthy and lost 0/10/23 plus the static worst loss 26). Worst p99 .808 s, judge .213 s, utilization .798; keys unique, configuration and trace hashes stored (runs/phase28h/e71-confirm-80-50-10.json, cells gzipped). The alternate was not needed. Like every row, it inherits the one-VM storage caveat, and it fails the stricter E73 screen.

## 3. E72 · an all-interval lower bound for late fan-out requests

Lemma, proof, algorithm and verification are in docs/MANUSCRIPT-28H.md §7. **Verification claim earned:** 1,000 toy
fixtures (seed 72031) with 0 differences across Python, numpy and Rust debug/release. 370 relaxation fixtures with 0
violations. Six mutants caught, witnesses independently re-verified, real reconstruction within one byte, numpy = Rust
on the primary panel, 0 dominance violations in 60 states, and 0 differences between the integer matched E56 on all
arrivals and the archived float E56. **Tightening claim earned:** primary median E72 − matched E56 = 153 parents (rule
needed ≥ max(10, 11.5)), positive on 5 of 5 seeds. **New exclusions:** none among the registered panel states. Two in
the E71 screen (above), both on seed 49105 at the upper tick, where matched E56 ≤ allowed < E72. Primary per seed
(allowed / matched E56 / E72): 1,460/115/215, 1,467/76/191, 1,480/121/316, 1,473/47/200, 1,468/219/406. The longest
witness interval spans 41.0 s, wider than E56's 30 s window cap. The busiest host has at most 14 distinct positive work
levels. On N ≈ 146,000 the Rust kernel takes .56–.61 s, the numpy matched E56 .24–.29 s, and quantization about 3 s per
state. On small inputs the quadratic oracle takes 0.077 s at N = 100 against 0.0008 s for the recurrence. Population:
the scored suffix (n − n//10 parents), with the stream, ordinals, turns and repair draws reconstructed on the full
stream first. A restarted repair stream is detected.

## 4. E73 · disk on the critical path

**Validation:** 48 zero-disk regression cells give 0 differences against e34_replay.cell. Per-parent completions are
bit-identical to e31_replay.waves (max difference 0.0 s). 300 synthetic cases match the slow reference with 0 errors;
the serialized mutant mismatched 299 and the no-barrier mutant 225; all hand cases pass. Work totals equal
N·953f, N·40r and N·160z, with no work on lost owners. E72 stayed at or below the coupled late counts on every primary
seed.

**Primary** (75/48+10, 32 KiB input, historical CPU, host 0 lost, 9 active, λ = 91): CPU-only p99 .667–.734 s
(passes); coupled p99 3.770–5.963 s, judge p99 .477–.542 s, busiest disk utilization .940–.953, 58,705–72,452 late
parents out of about 147,000. All five fail. Sampled evidence: −.0015 to 0 s. Correlated bytes: median +.135 s;
permuted: −.19 to +.43 s. Evidence disk omitted entirely: p99 2.57–3.95 s, still failing. **Bandwidth tree:** at
4,500 MB/s all diverge (disk utilization 1.25–1.27). At 6,000 all fail. At 7,500 p99 is .85–.94 s but judge p99
.30–.32 s fails. At **9,000** all pass (p99 .69–.76 s, judge .20–.21 s): smallest tested passing bandwidth, 9 GB/s.
First-wave reads alone at the busiest owner (the lost host's partner) are about 240,000 operations per second at job
4's 125.5 reads per shard request. Repair and evidence IOPS are unknown.

**Mandatory screens** (120 coupled cells each, CPU-only twins on the same parents):

| Point | CPU-only | Coupled | Worst coupled p99 | Worst judge | Busiest disk |
|---|---:|---:|---:|---:|---:|
| 50 on 46+8, jobs-1–2 input | 120/120 | **0/120** | 1.743 s | .416 s | .817 |
| 50 on 46+8, calibrated 128 KiB + reserve | 120/120 | 0/120 | 2.972 s | .481 s | .870 |
| 65 on 50+12, jobs-1–2 input | 120/120 | 0/120 | 11.431 s | .326 s | .988 |
| 75 on 48+10, 32 KiB | 120/120 | 0/120 | 5.963 s | .545 s | .953 |
| 80 on 50+10, 32 KiB (E71 winner) | 120/120 | 0/120 | 12.189 s | .633 s | .992 |

Every coupled failure is a new disk-driven tail failure (CPU-only passed on the same case). The best 50 q/s coupled
cell has p99 1.034 s. **Bands:** none triggered; the registered condition was a passing set of mandatory screens.
Mechanism: the static check accepts any busiest-owner load up to 6 GB/s, which is a utilization up to 1. The replay's
arrivals are bursty (hyperexponential interarrivals, squared coefficient of variation exactly 4), and each parent
waits for the slowest disk among the hosts it touches. A fluid disk at 80–95% utilization then queues for seconds.

**Classification:** 50, 58, 60, 65 q/s on their inputs and 75 on 32 KiB: *replayed legacy gate* passed, *new scenario
screen* failed. 80/50+10: *complete legacy band* passed (4,100/4,100), new scenario screen failed. 85, and 75 on 46 hosts: excluded by the E72 bound. 100:
*analytical exclusion*. Unresolved: how a real NVMe host serves bursts at 80–95% load.

## 5. Decision matrix

| Rate | Fleet, bill | Measured inputs | Analytical | Legacy gates (CPU-only replay) | Stricter test (E73, 6 GB/s fluid disk) | Missing evidence |
|---|---|---|---|---|---|---|
| 50 | 46+8, $26,998.11 | 3.597 MB (jobs 1–2) | static 4.88 GB/s ≤ 6 | full 4,100-cell band passes | **fails** (p99 1.03–1.74 s) | target-host reads and service curve |
| 65 | 50+12, $29,670.75 | 3.597 MB | 5.89 GB/s | band passes | fails (to 11.4 s) | same |
| 75 | 48+10, $28,334.43 | 2.937 MB (one VM) | 5.69 GB/s | band passes | fails (3.8–6.0 s); passes at 9 GB/s | replication of 32 KiB on target |
| 80 | 50+10, $29,068.59 | 2.937 MB | 5.92 GB/s at 50+12 | full 4,100-cell band passes (.808 s) | fails (to 12.2 s) | same |
| 85 | 52+8 … | 2.937 MB | static passes | — | — | excluded by E72 |
| 100 | ≥ 58+9, ≥ $31,704 | 2.937 MB | conservation bound fails | — | — | architecture change |

## 6. Forecasts (H01–H20, registered at 0edf3f9)

| ID | Value | Interval | Status |
|---|---:|---|---|
| H01 grid.static_highest_q | 85 | [80, 85] | held |
| H02 grid.screen_highest_q | 80 | [75, 80] | held |
| H03 grid.q80_50_12.worst_gbps | 5.924 | [5.7, 6.1] | held |
| H04 grid.q80_52_10.judge_pass | 1 | [0, 0] | **missed** (the guard passes with 10 judges at 80) |
| H05 bound.ref_errors | 0 | [0, 0] | held |
| H06 bound.primary.max_levels | 14 | [3, 28] | held |
| H07 bound.primary.median_gain_parents | 153 | [1, 350] | held |
| H08 bound.primary.excluding_seeds | 0 | [0, 1] | held |
| H09 bound.primary.longest_s | 41.01 | [1, 300] | held |
| H10 bound.control100.excluding_seeds | 5 | [5, 5] | held |
| H11 coupled.regression_errors | 0 | [0, 0] | held |
| H12 coupled.primary.median_p99_s | 4.602 | [.55, 2.50] | **missed** (above) |
| H13 coupled.primary.median_delta_s | 3.910 | [.03, 1.50] | **missed** (above) |
| H14 coupled.primary.max_judge_s | .542 | [.12, .40] | **missed** (above) |
| H15 coupled.primary.failed_seeds | 5 | [0, 3] | **missed** (above) |
| H16 coupled.orig50.screen_worst_s | 1.743 | [.25, .90] | **missed** (above) |
| H17 coupled.orig50.screen_pass | 0 | [1, 1] | **missed** |
| H18 coupled.primary.positive_corr_delta_s | .135 | [−.05, .55] | held |
| H19 coupled.primary.random_ev_delta_s | −.0010 | [−.15, .15] | held |
| H20 coupled.primary.at4500_failed | 5 | [5, 5] | held |

20 evaluated: 13 held, 7 missed, none blocked or untriggered. Six of the misses are adverse: the coupled model is far
worse than forecast. The ledger moves from 562 / 440 / 122 to **582 / 453 / 129**.

## 7. Attempts, deviations and untriggered branches

Every run is listed in runs/phase28h/attempts.json with its source hashes. Deviations: (1) the E72 toy suite (H05)
ran once before its source hashes were appended; the hashes were taken immediately after, of the same files. (2)
test_e72.py later gained an output-path switch (`E72_WRITE`) so that verifier runs cannot overwrite the committed
result; the tests themselves did not change. (3) The evidence-omitted primary case ran as the registered "third case",
because the coordinator trace term (decode + select + encode) may already include warm evidence reads. Untriggered:
every E73 band, the E71 alternate band, and the bandwidth values beyond the registered four.

## 8. Resources

$0. C: scratch at most about 2.08 GB of 3,072 MB (2,055 MB at the start, of which 1,779 MB is a rebuildable Rust target).
D: free minimum 7.171 GB (decimal; floor 6.0), sampled every 30 s (586 samples). VHDX unchanged at 133.638 GB. One heavy
process group at a time, at most two compute threads. Elapsed 02:41–10:45 UTC, including about 3.5 h with the laptop asleep.

## 9. Next measurement

The binding unknown is how a fully occupied target host serves bursty shard reads at 80–95% of its bandwidth: the
bottom-layer bytes and the service curve, not the mean. The protocol is in docs/TARGET-HOST-REPLICATION.md. It is
unexecuted and needs separate authorization.
