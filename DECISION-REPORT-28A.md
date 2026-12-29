# 28A decision · Served interval routing

29 December 2026 · [Registration](REGISTRY-28A.md) · [Evidence](runs/phase28a/summary.json) · [Morning note](docs/MORNING-28A.md)

**Keep R3 as the default.** I0 passed its served correctness and price tests on a 104.9M-page shard. It used 27% less paid CPU and 21–23% fewer physical read bytes. All **6,560** latency simulations passed at 50 and 58 q/s, including the registered combinations of an index-host loss and one unavailable judge. At 58 q/s the maximum simulated integrated p99 was **378.25 ms**. The worst modeled disk demand was **4.836 GB/s per host** against an assumed 6 GB/s.

The 100B-page result is conditional on the workload and hardware assumptions. The experiment did not serve a 100B-page fleet. The historical 46+8 bill remains **$26,998.11/month**. There is no fleet reduction, no new quality measurement and no promotion. Transfer to the second corpus is unresolved.

## 1. Did the served path keep its cost advantage?

**Yes on both cohorts.** [Registration](REGISTRY-28A.md) at [3b91c8f](https://github.com/NishitVSP/searchEngine/commit/3b91c8faebb0f3edb46431f3474d4085c88bb58e) froze the gates. Each arm ran in the live E38 handler on the same 104,938,071-page FineWeb shard. R3 used U with E21-Q+3. I0 used U at Q with the fast, 41-feature I-full router, FNV64 `7f75aef7eec26979`. The judge depth stays 160. This benchmark ends at the first-wave reply.

**Measured** on one four-vCPU AMD EPYC 9V45 runner, four workers, four outstanding requests, m=4, floor and C2. Each cell had a fresh 2,906 MiB cgroup, zero swap, caches dropped before disjoint warm-up. All 14 cells passed the validity checks. The client and shard ran on the same machine. Use the paired comparisons within this job.

| Measured I0/R3 | Measure, 5 × 1,000 per arm | Load, 2 × 2,000 per arm | Gate |
|---|---:|---:|---:|
| Paid CPU | 0.725305 | 0.731418 | ≤ 0.90 |
| Physical read bytes | 0.787004 | 0.769041 | ≤ 0.90 |
| Client p99 | 0.829660 | 0.848457 | ≤ 1.10 |
| Server process CPU | 0.716983 | 0.723688 | input |
| Server p99 | 0.816654 | 0.844405 | descriptive |
| Closed-loop shard requests/s | 1.265518 | 1.299906 | descriptive |

Paid CPU is process CPU per request after the warm marker plus the cohort's common policy and stemming CPU (0.271041 and 0.265415 ms). The median process times R3 → I0 were 9.0493 → 6.4174 ms on measure and 9.2179 → 6.6694 ms on load. The gate takes the median of adjacent-pair ratios. For two pairs use their midpoint. Each absolute disk input is the median of that arm's own physical MB/request. Dividing those two absolute measure medians gives 0.80879, a different statistic from the paired 0.78700.

| Cohort and pair | Order | R3 paid ms | I0 paid ms | R3 MB | I0 MB | R3 p99 ms | I0 p99 ms | CPU ratio | Read ratio | p99 ratio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| measure 1 | RI | 9.1938 | 6.7098 | 3.8135 | 2.9252 | 122.2714 | 92.0044 | 0.7298 | 0.7671 | 0.7525 |
| measure 2 | IR | 9.3203 | 6.6885 | 3.8003 | 2.9231 | 116.1824 | 87.8557 | 0.7176 | 0.7692 | 0.7562 |
| measure 3 | RI | 9.2169 | 6.6851 | 3.8126 | 3.0836 | 122.1711 | 101.3605 | 0.7253 | 0.8088 | 0.8297 |
| measure 4 | IR | 9.5212 | 6.6219 | 3.7911 | 3.0844 | 117.8965 | 99.8298 | 0.6955 | 0.8136 | 0.8468 |
| measure 5 | RI | 9.3979 | 6.8955 | 3.9226 | 3.0871 | 116.5520 | 100.7650 | 0.7337 | 0.7870 | 0.8645 |
| load 1 | RI | 9.3619 | 6.9556 | 3.9756 | 3.0665 | 119.6466 | 101.1654 | 0.7430 | 0.7713 | 0.8455 |
| load 2 | IR | 9.6046 | 6.9140 | 3.9945 | 3.0628 | 117.9143 | 100.3898 | 0.7199 | 0.7668 | 0.8514 |

RI runs R3 first. IR reverses the order. MB and GB are decimal. [Cell counters and audit totals](runs/phase28a/served/) include server p99 and throughput.

## 2. Were the replies exact?

**Yes for the registered shard contract.** Zero mismatches across 18,000 timed replies. The four distinct arm/cohort combinations contain 6,000 ordinal cases. For each, the [untimed checker](crates/se/src/e58.rs) compared the captured wire response with reference routing, the full domain and proof metadata, certificates, retained tuples and digest. It checked ordered hits strictly above the maximum certificate against an exhaustive search of the routed domain. It also independently rescored **all 505,529 retained hits** and checked range membership and external IDs. Repeat captures matched the first capture's SHA-256 per arm and cohort after removal of timing fields.

| Measured once per arm and ordinal | Retained | Certified prefix | Outside local top 160 | Retries | Fallback |
|---|---:|---:|---:|---:|---:|
| Measure R3 | 89,306 | 2,705 | 48,637 | 5/1,000 | 0 |
| Measure I0 | 83,574 | 2,707 | 43,189 | 0/1,000 | 0 |
| Load R3 | 170,563 | 5,539 | 88,972 | 5/2,000 | 0 |
| Load I0 | 162,086 | 5,559 | 80,759 | 0/2,000 | 0 |

There were zero unproved replies, bypasses, invalid cells, OOM events or fallbacks. The fallback limit was 1%. Only 16,510 hits were in the strict certified prefix. The shallow response can carry precisely scored candidates outside the local top 160. A global result still needs the distributed proof and any necessary repairs. The benchmark verifies implementation fidelity within each arm. It gives no new relevance scores.

[27C held-out results](DECISION-REPORT-27C.md) remain the quality evidence. I0 gained 0.0114 MRR@10 on dev and 0.0203 / 0.0275 nDCG@10 on DL19 / DL20 over R3. The gaps to whole-domain H on dev and DL19 were 0.0106 and 0.0103, both beyond 0.010. I3's earlier price failure stands.

### E59. How much repair work did those domains imply?

The [E44 planner](crates/se/src/e44.rs) used the actual served domains. By ordinal modulo four it probed rank 1, 4, 16 or an open threshold. Unavailable ranks also open the threshold. Each row counts a shard contact if at least one range needs repair. The second probe uses the local retained rank 160 when present. Contact and range counts are observed on one shard under those counterfactual thresholds. **MB are modeled** from E44.

| Cohort | Arm | Probe contacts / parents | Probe ranges / parent | Probe MB / parent | Local-160 contact fraction | Local-160 ranges / parent | Local-160 MB / parent |
|---|---|---:|---:|---:|---:|---:|---:|
| Measure | R3 | 693/1,000 | 6.802 | 0.68216 | 1 | 13.550 | 1.46849 |
| Measure | I0 | 688/1,000 | 5.348 | 0.48358 | 1 | 10.550 | 1.21867 |
| Load | R3 | 1,386/2,000 | 6.6375 | 0.68216 | 1 | 13.0835 | 1.46849 |
| Load | I0 | 1,378/2,000 | 5.1325 | 0.48428 | 1 | 10.0840 | 1.21867 |

Probe contact fractions moved by only −0.005 and −0.004. Most of the estimated MB reduction comes from the assumed per-contact price. Holding contacts at 40 per 953-shard parent costs 40 × 0.7028736 = **28.115 MB** for I0 and 40 × 0.9843580 = **39.374 MB** for R3. Reusing R3's coefficient for I0 removes this repair savings assumption. Actual global thresholds and contact counts remain unknown. Local proof retries are separate and no probe fraction was multiplied by 953.

## 3. What changed at 50 and 58 q/s?

### Disk and cost, analytical

The measured served value **3.083567 MB** replaces 27C's priced estimate of 3.047 MB (+1.2%). Its other estimator had yielded 3.002 MB. At 58 q/s worst-loss demand moves from an estimated 4.80 to 4.836 GB/s for I0 and from 6.11 to 5.987 GB/s for R3. Both arms now use the same runner. R3 clears the assumed 6 GB/s limit by just 0.0133 GB/s on measure, and misses by 0.2546 GB/s using load. I0 has 1.164 GB/s of modeled margin on measure.

The [owner calculation](python/e60_account.py) enumerates C0 healthy and all 46 single-host losses for 953 shards. For each owner, average its shard count over the two turns, multiply by first-wave MB plus 40 × repair MB / 953, then add its share of 160 evidence reads at 0.00332737 MB per page. Winner shards and repair targets are assumed uniform. Multiply by misses/s and divide by 1,000. At a 40% hit rate and a 2× peak the centers are 60 and 69.6 misses/s, upper ticks 61 and 70.6. Active judge count leaves disk demand unchanged.

| q/s | Input | First MB/request | Healthy upper GB/s | Worst loss center GB/s | Worst loss upper GB/s | ≤ 6 |
|---:|---|---:|---:|---:|---:|---|
| 50 | R3 | 3.81256 | 4.93753 | 5.08786 | 5.17265 | yes |
| 50 | I0 | 3.08357 | 3.98856 | 4.10999 | 4.17849 | yes |
| 50 | I0 with Q+3 repair bytes | 3.08357 | 4.00369 | 4.12558 | 4.19434 | yes |
| 50 | I0 load sensitivity | 3.06462 | 3.96428 | 4.08497 | 4.15306 | yes |
| 50 | R3 load sensitivity | 3.98501 | 5.15844 | 5.31549 | 5.40408 | yes |
| 58 | R3 | 3.81256 | 5.71459 | 5.90191 | 5.98671 | yes |
| 58 | I0 | 3.08357 | 4.61626 | 4.76759 | 4.83609 | yes |
| 58 | I0 with Q+3 repair bytes | 3.08357 | 4.63378 | 4.78568 | 4.85444 | yes |
| 58 | I0 load sensitivity | 3.06462 | 4.58817 | 4.73857 | 4.80665 | yes |
| 58 | R3 load sensitivity | 3.98501 | 5.97026 | 6.16597 | 6.25456 | no |

At 58 q/s the worst I0 placement loses host 13 and puts 68.49924 MB/parent on host 23. The registered queue simulations use losses 0, 10 and 23. They cover three specific failures, while the disk calculation covers every single loss.

[Static accounting](runs/phase28a/frontier.json) keeps the 46-host placement feasible with 0.7144 extra bytes per page per lexical copy, a 90,998-byte model and 0.0932 TB minimum free usable space on the tightest host. The historical **46 AX102 + 8 GEX45** comparison costs **$26,998.11/month**, with zero adopted savings. Seven active judges still cost eight billed units. At continuous 50 and 58 q/s that fixed bill divides to $208.32 and $179.59 per million searches on a 30-day month. The latter is a unit-cost scenario. Neither the maximum supported rate nor real production pricing was measured.

### Latency, simulated with measured first-wave inputs

E60 applies the measured 0.71698264 process ratio only to the U3 Rust arm in the 25B trace. Policy and analysis remain separate. Q+3 repair CPU, 40 repair contacts, the coordinator, network and judge trace stay frozen. Historical CPU uses SMT 1.31. Matched CPU uses SMT 1 and multiplies the first wave by 0.68643 and repairs by 0.61089. Each state uses five seeds 49201–49205 and 41 rates spaced 0.05 misses/s over center ±1. Each trace spans 1,800 s with the first 10% of parents trimmed for latency. The paired judge cases share arrivals, index work and repairs.

Every cell requires finite completion, utilization below one, no registered queue growth, judge-stage p99 <250 ms and integrated p99 ≤1,000 ms. A panel needs all 205 cells plus the separate disk gate. Table entries are maxima of cell p99s in ms. Judge-stage latency includes coordinator and transport after shard completion. Maxima can occur in different cells.

| q/s | CPU | Active judges | Healthy integrated / judge | Loss 0 | Loss 10 | Loss 23 | Passed |
|---:|---|---:|---:|---:|---:|---:|---:|
| 50 | historical | 8 | 267.63 / 116.22 | 289.33 / 128.70 | 289.37 / 128.25 | 292.43 / 129.56 | 820/820 |
| 50 | historical | 7 | 278.97 / 144.91 | 300.17 / 161.37 | 301.56 / 160.59 | 306.92 / 163.68 | 820/820 |
| 50 | matched | 8 | 223.99 / 116.99 | 239.86 / 127.28 | 240.53 / 126.83 | 240.81 / 129.54 | 820/820 |
| 50 | matched | 7 | 236.59 / 145.97 | 254.97 / 159.93 | 255.30 / 159.57 | 257.58 / 163.26 | 820/820 |
| 58 | historical | 8 | 317.70 / 136.64 | 346.03 / 154.24 | 346.80 / 153.59 | 351.49 / 151.13 | 820/820 |
| 58 | historical | 7 | 341.09 / 190.05 | 374.38 / 207.95 | 374.74 / 208.13 | 378.25 / 208.40 | 820/820 |
| 58 | matched | 8 | 259.14 / 138.39 | 281.30 / 152.60 | 281.19 / 152.02 | 282.58 / 154.66 | 820/820 |
| 58 | matched | 7 | 284.14 / 194.45 | 313.83 / 206.11 | 312.88 / 206.67 | 314.03 / 211.56 | 820/820 |

**Both registered rates pass the measured-input simulation.** Every state passed 205/205. Peak integrated p99 was 306.92 ms at 50 q/s and 378.25 ms at 58. Peak judge p99 was 163.68 and 211.56 ms respectively. Across the grid the maxima for host, GPU and coordinator utilization were 55.03%, 64.03% and 1.02%. No cell crossed the growth rule. [Band aggregates](runs/phase28a/band.json) and [the individual cells](runs/phase28a/cells.json.gz) retain the full panel.

The [Rust numerical loop](scripts/e60_kernel.rs) shares first and repair waves across the two judge counts. [Sixteen full comparisons](runs/phase28a/reference.json) covered both rates, both CPU views and every named placement at the center with seed 49201, alternating judge counts. Compared with the original Python simulation, both latency errors were zero and the largest utilization difference was 2.77 × 10⁻¹⁴ or less. The driver stops at 10⁻⁸ or on disagreement about parent counts, growth or decisions.

**Limits.** These are I0 queue simulations. R3 is the contemporaneous shard and disk control. The queue uses the earlier trace scaled by a within-run process ratio. It does not insert a separate measured disk queue or reproduce correlated stalls across 953 machines. Disk is a mean bandwidth check. The E56 warning about burst latency still applies. The 40% hit rate, CPU and GPU transfer, production network, repair distribution and sustained 6 GB/s remain assumed or unverified. The earlier E57 pricing dictionary retains its original spread-schedule label for a unit-cost example. All 28A placements here use C0.

## 4. Did I0 transfer to v2?

**Blocked by missing inputs.** [Inventory](runs/phase28a/e61.json) and the [24E artifact-producing run](https://github.com/NishitVSP/searchEngine/actions/runs/51500186535) establish what survived. For all shards 0–13 the 24E graph-bisected postings, dictionary, document IDs and scoring metadata are missing. The DL21 and DL22 feature JSONL streams with 64-range bounds and mass were outside the uploaded directory. No equivalent interval observations or residual caps survived. The job deleted the rewritten index before upload. The local inventory found no v2 shard among 530 metadata records.

The old routes, budgets and cached judge union cannot score an unseen range. Coverage of new I0 pairs is unknown. No corpus was downloaded, no new lists were generated and no held-out judgments were opened. Both transfer forecasts remain unscored. The rule still requires I0 minus R3 ≥ −0.003 on each set and ≥ +0.005 on average.

## 5. One next experiment

**Recover the frozen E61 transfer test.** In a separately authorized rebuild of the 14 v2 shards, run R0, R3 and I0 together while each index exists. Verify that R0 and R3 reproduce the 24E controls. Retain private first-wave evidence and the union of required candidate text before shard cleanup. Merge at 160, commit only list hashes, then score the union once with the frozen judge and evaluate DL21 and DL22 against the unchanged rule. Preserve the same model, thresholds, local statistics and attribution of misses. This resolves whether the single-corpus quality gain survives the jump to 138M passages. No rebuild or promotion was started in 28A.

## 6. Predictions, execution and review

[Machine registration](docs/registry-28a.json) uses inclusive intervals. Values below are rounded for display. **21 held, 0 missed, 2 blocked, 0 untriggered.** The two blocked outcomes count toward neither successes nor misses. [Ledger](LEDGER.md) rows 468–488 bring the totals to 488 evaluated, 371 held and 117 missed. Several endpoints share the same measurement.

| ID | Summary path | Unit | Frozen interval | Result | Status |
|---|---|---|---|---:|---|
| 28A-F01 | `e58.measure.paid` | ratio | [0.68, 0.84] | 0.725305 | held |
| 28A-F02 | `e58.measure.read` | ratio | [0.7, 0.87] | 0.787004 | held |
| 28A-F03 | `e58.measure.p99` | ratio | [0.62, 1.08] | 0.82966 | held |
| 28A-F04 | `e58.load.paid` | ratio | [0.68, 0.85] | 0.731418 | held |
| 28A-F05 | `e58.load.read` | ratio | [0.7, 0.89] | 0.769041 | held |
| 28A-F06 | `e58.load.p99` | ratio | [0.6, 1.12] | 0.848457 | held |
| 28A-F07 | `e58.measure.I0_MB` | MB/request | [2.7, 3.38] | 3.083567 | held |
| 28A-F08 | `e58.measure.R3_MB` | MB/request | [3.45, 4.28] | 3.812561 | held |
| 28A-F09 | `e58.measure.I0_retries` | requests per 1000 | [0, 2] | 0 | held |
| 28A-F10 | `e58.measure.I0_fallback` | requests per 1000 | [0, 4] | 0 | held |
| 28A-F11 | `e58.correctness.mismatches` | replies | [0, 0] | 0 | held |
| 28A-F12 | `e59.measure.probe_delta` | I0 minus R3 contact fraction | [-0.12, 0.1] | -0.005 | held |
| 28A-F13 | `e59.load.probe_delta` | I0 minus R3 contact fraction | [-0.12, 0.1] | -0.004 | held |
| 28A-F14 | `e59.measure.I0.probe_MB` | modeled MB per probe parent | [0.1, 0.6] | 0.483577 | held |
| 28A-F15 | `e60.disk.50.I0.worst` | GB/s upper tick | [3.7, 4.85] | 4.178488 | held |
| 28A-F16 | `e60.disk.58.I0.worst` | GB/s upper tick | [4.25, 5.55] | 4.836086 | held |
| 28A-F17 | `e60.disk.58.R3.worst` | GB/s upper tick | [5.45, 6.85] | 5.98671 | held |
| 28A-F18 | `e60.band.50.historical.down.healthy.passed` | cells | [205, 205] | 205 | held |
| 28A-F19 | `e60.band.58.historical.down.lost0.passed` | cells | [185, 205] | 205 | held |
| 28A-F20 | `e60.band.58.matched.down.lost23.max_judge_ms` | ms | [180, 253] | 211.56255 | held |
| 28A-F21 | `e60.band.58.historical.all.healthy.max_p99_ms` | ms | [230, 520] | 317.701951 | held |
| 28A-F22 | `e61.dl21.I0_R3` | nDCG@10 | [-0.008, 0.03] | — | blocked |
| 28A-F23 | `e61.dl22.I0_R3` | nDCG@10 | [-0.012, 0.04] | — | blocked |

### Execution record

- [Measurement job](https://github.com/NishitVSP/searchEngine/actions/runs/52351306096/job/161919395135) on the [Stage 5 generation](https://github.com/NishitVSP/searchEngine/actions/runs/51557419962) ran 17:49:08–18:34:28 UTC on 28 Dec, **45 min 20 s**. One attempt, no cells replaced. The second and last job is [serial CI on the results push](https://github.com/NishitVSP/searchEngine/actions/workflows/ci.yml?query=branch%3Amain+event%3Apush). Both jobs use the free standard runner with a 255-minute limit. Registration skipped CI. **$0 spent**, no laptop GPU use, corpus acquisition or fitting.
- [Interruption and attempts](runs/phase28a/attempts.json). Kickoff 28 Dec 17:40:15 UTC. The runner finished before the registered stop on 29 Dec at 01:40:15. A usage limit blocked artifact retrieval. The owner authorized a time-only extension before the local replay. The measured-input band completed at 06:17:51 UTC, **12 h 37 min 36 s elapsed** from kickoff including the interruption. Its configuration was written at 06:13:43. Reporting and final CI follow that cutoff. The registration, model, queries and gates stayed fixed.
- [Laptop log summary](runs/phase28a/resources.json). Monitoring every 30 seconds plus scan time during the two active windows through 06:19:49 UTC. Minimum free space D drive 7,189,184,512 bytes, C drive 54,853,648,384 bytes. Peak scratch 2,147,669,321 bytes. The WSL virtual disk stayed at 143,494,479,872 bytes at every sample. No measurements cover the gap between windows. Heavy local computation ran offline in one 5G scope at a time with at most two threads.
- Local review passed 117 checks on Windows and Linux. The Rust workspace tests, formatting, Clippy and the live fixture passed. The fixture alters a retained score and supplies a truncated model to exercise rejection. Offline mutations cover broken pairs, proofs, counters, model and generation identity, price limits, missing or duplicated cells and queue boundaries.

### Reproduction

```sh
python3 -B scripts/reproduce_28a.py --check
# Optional full CPU replay on Linux with NumPy and Rust. Supply a new scratch path.
python3 -B scripts/reproduce_28a.py --replay /tmp/e60-review
```

The offline check recomputes both cohort gates, the E44 proxy and placement, all queue decisions from archived cells and every forecast. The optional replay regenerates the two views and compares individual cells. The [measurement workflow](.github/workflows/e58-served.yml) and [runner script](scripts/e58-runner.sh) specify the live path. A fresh shard measurement needs the original index generation or an equivalent reconstruction. Raw queries, per-query document lists and wire captures remain private. The public evidence supports independent accounting and a synthetic protocol check. Rechecking production point scores from scratch requires that index and the input streams.
