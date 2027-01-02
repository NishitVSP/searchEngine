# Round 30 registration: a harder test of 75 q/s, Quota at 77.5 q/s, fresh arrival seeds, an exact block-bound reader and the 100 q/s budget

Registered before any new measured outcome. The machine-readable copy is `docs/registry-30.json` (rows, branch specs, seeds, splits, gates, forecasts and input hashes). Round 29 and everything before it stay frozen: `runs/phase29/bands.json` is not edited, no old record is rewritten, and all new output goes to `runs/phase30/`.

## 1. Clock, anchor and limits

- **T30** 2027-01-02 19:42:51 UTC (2027-01-03 01:12:51 IST). T29 stays 2027-01-02 05:14:45 UTC.
- **Handoff deadline** min(T30 + 10 h, outer stop 2027-01-04 05:14:45 UTC) = **2027-01-03 05:42:51 UTC**. Heavy computation ends by **04:27:51 UTC**.
- **Anchor** `main` = `origin/main` = `9f12c40` (registry `ef52ddd`, CI run 53316659740 success), clean tree, no other writer, no live job.
- **Limits** $0; no cloud, rental, Actions measurement, download, sudo, GPU work, history rewrite, automation or new session. One heavy group at a time in a 5 GiB `systemd-run --user --scope`, two compute threads (`E31_POOL=2` only for replay), BLAS/OpenMP single-threaded, offline flags set.
- **Disk** D: free ≥ 6.0 GB (target 6.5). WSL virtual disk stays at 143,492,382,720 bytes. C: scratch cap 3 GiB with 64 MiB kept spare. Scratch is counted the same way as round 29: the retained 28J/28L folder `se-28d-c757aea` (including its Cargo target) plus the round-29 and round-30 folders. At T30 that was 3,044,194,823 bytes, leaving about 110 MB. Older round folders (`se-27c`, `se-28a`, `se-28b`, `se-28c`) predate the rule and are not counted; they are disclosed here. Short-lived build products, kernel blobs and traces go to `/dev/shm` inside the memory limit.
- **Monitor** A Windows sampler writes every 30 s: D: and C: free space, virtual-disk length, the measured retained-target size, and the total and per-folder scratch. On any breach it stops this round's own `r30-*` scopes. Memory peaks are read from the cgroup before each group exits.
- **Confirmation bands** 5 used in round 29. Round 30 adds at most **3**, early failures included. The count lives in a new write-once manifest, `runs/phase30/bands.json`, which carries forward the five with the digest of the old file.
- **Rust** Neither retained target has a `deps` folder, so no dependency rlib can be linked. The E87 reader is built as a std-only `rustc` program plus the `fst` 0.4.7, `bitpacking` 0.9.3 and `crunchy` 0.2.4 sources already in the local Cargo registry, compiled by `rustc` into `/dev/shm`: no Cargo, no download, no general rebuild. The engine's own `codec.rs` is included by path. If that build fails, a Python adapter is used and its results are labelled as such.

## 2. Names reconciled (no outcome measured)

| Label | Row source | q avg / peak | Center / upper misses/s | Fleet | Gap S, B (ns) |
|---|---|---|---|---|---|
| D77b Quota | `e83_grid.EXTRA_ROWS["D77b"]` + `_spec_extra` | 77.5 / 155 | 93 / 94 | 52 index + 10 paid judges, 9 or 10 active | 9,463,668, 3,154,556 |
| D80b Quota | `EXTRA_ROWS["D80b"]` | 80 / 160 | 96 / 97 | same | same |
| D75b Spread | registry-29 row D75b | 75 / 150 | 90 / 91 | same | same |

- **Tick convention** Tick t means 2q(1 − .40) + t misses/s. Screens use integer ticks −1, 0 and +1; the band uses −1 to +1 in steps of .05. "Upper 94" means 94 misses/s at the 77.5 upper tick.
- **Grid sizes** The old generators are reused unchanged: pilot5 5, anchor80 80, extended 360, allloss 52, replication 40, band 4,920.
- **Timing** D77b Quota uses the E82 busy owner-transport captures of **D75 Quota at S 9,463,668** (states h, 4 and 26; seeds 82101–82103). These are valid for the same H, plan, S, B, frame schema, source and policy, and they are not Spread's overhead. Losses 0, 10 and 23 borrow the captured loss stream with the greatest mean excess, but only if both owners per parent and serialized bytes per parent stay within the captured loss envelope. For this frame schema, bytes = 136 × owners + 80 × 953, so the captured envelope is 51 owners and 83,176 bytes. This is checked analytically and against the captures. A missing or mismatched capture blocks the row.
- **Historical checks** Each must reproduce exactly to ≤1e−8 s:
  - the rejected Spread cell (D77b Spread, historical, loss 26, tick +1, seed 49105, 9 active, p99 1002.2616231617576 ms);
  - one passing D75b Quota pilot cell (seed 49101);
  - D50_467 band cell 1234.
- **Routes and budgets** `budgets-q3.tsv` = `budgets-E21-Q.tsv` + 3 for all 22,400 (shard, query) pairs. The maximum is 27, so no clamp is reached. The 14 t2ktrain `q.route` files equal the hashes frozen in `docs/registry-28c.json`.

## 3. E85: Quota at 77.5 q/s, the fully charged 75 and a conditional 80

**Motivation, stated plainly.** 77.5 with Spread was rejected in round 29 (79/80 anchor cells, 353/360 extended) and stays a miss. Quota is tried now because it was a known near miss: on D75 it had a paired p99 ratio of about .911 against Spread, although it tied its own shuffle (.999), so no ordering claim is reopened. Nothing from round 29 is changed: not the failing tick, loss 26, the 2% reservation, the release rule, the queue cutoffs or the workload. Quota contacts every live owner, and that cost is charged in full.

**Branch specs**, in `runs/phase30/branches/`:

| Branch | Row | Plan | Role |
|---|---|---|---|
| `D77b-quota-V-30` | D77b | quota | primary |
| `D75b-spread-V-charged` | D75b | spread | credibility test; the E82 last-owner receipt residual and the additive coordinator CPU charge in the same cell |
| `D80b-quota-V-30` | D80b | quota | only if D77b passes its full band |

All three use policy V, source `e82:V`, timing row D75, G 10, worst loss 26, candidate worst 4, and grids pilot5, anchor80, extended, allloss and replication.

**Eligibility.** Every one of these must hold before a band:
- inherited static gates: price, GPU minimum, aggregate bytes, disk and CPU;
- the 77.5/10 standalone guard, reused read-only only if its key and inputs match and a sample replays numerically;
- a fresh independent E72/E56 bound on the Quota tables, with the correct phase table, counts and owner-specific repairs (a Spread bound does not count);
- the owner and byte envelope check;
- plan assertions: the table reaches `index_plan` byte for byte, repairs use the parent's row, and each of the 953 assignments occurs once per row;
- every screen cell passing: 5/5, 80/80, 360/360, 52/52 and 40/40.

**Cell rule.** At the exact tick:
- end-to-end p99 ≤ 1,000 ms and judge p99 < 250 ms;
- CPU, disk, gate and judge utilization all < 1;
- no growth, no dropped work, no deadline or certificate violation;
- all scored parents are counted, including those completing after the 1,800 s of arrivals.

**Band.**
- Seal the branch write-once under `runs/phase30` before any confirmation output.
- Count the attempt atomically just before dispatch.
- Build the 4,920 keys independently: 41 ticks × seeds 49201–49205 × historical and matched views × 10 and 9 active × states h, 0, 4, 10, 23 and 26.
- A pass requires 100%. If time is tight, stop at the first failing cell.

**Order and cuts.**
1. Reproductions.
2. D77b prerequisites, then its screen, then its band if eligible.
3. The D75b charged screen, then its band if eligible and a slot and time remain.
4. D80b, only if the D77b band passed.

If the night runs late, cut D80b first, then the charged-75 band. E86 stays blind to the E85 selection and cannot change it.

## 4. E86: fresh arrival streams and the missing cheap-fleet stress tests

**Seeds.** 86001–86064. No earlier use was found in `python/`, `scripts/`, any `docs/registry-*.json` or any `REGISTRY-*.md`. These are synthetic SCV-4 common-parent streams: one replay observation per seed, with the full 1,800 s and the same offset rule. They are not hardware or relevance data.

**Rows.** All historical CPU, tick +1, one judge unavailable, C0 plan unless named.

| Row | Fleet | Rate (misses/s) | Loss states | Active judges |
|---|---|---|---|---|
| D50_467 | 46+7 | 61 | 13 | 6 |
| D50 | 46+8 | 61 | 13 | 7 |
| A50 | 46+8 (A1 input and gap) | 61 | 13 | 7 |
| D75b Spread | 52+10 | 91 | 4, 26 | 9 |
| D77b Quota | 52+10 | 94 | 4, 26 | 9 |
| D80b Quota | 52+10 | 97 | 4, 26 | 9 (only if D80b became eligible) |

D77b Quota runs whether or not it passes its screen.

**Rules.**
- A seed fails a row if any of its loss states fails the cell rule. Seed blocks are counted, not cells.
- Only sanitized aggregates are stored.

**Reported per row:**
- failed seeds out of 64, and the fraction passing;
- median and worst p99, and median and worst judge p99;
- the fraction of late parents within each seed;
- failure reasons by count;
- paired discordance between D50_467 and D50;
- a paired bootstrap of the p99 and judge-p99 differences (whole seeds, 10,000 draws, seed 86991);
- the exact one-sided 95% upper bound on the per-stream failure probability (0/64 gives .04573). This is not an outage rate.

**Labels.** "Passed the original band", "passed the new-seed check" (0/64 in every named state) and "supported under both". A miss is published as a miss. No fleet is swapped or augmented on these seeds.

**Stress (§4.2).** D50_467 and D50, paired. Each cell is historical, tick +1, loss 13, one judge unavailable, seeds 49101–49105. The seven `e84_margin.variants()` are unchanged:
- `disk_5250`
- `f_x1.1`
- `cache_30` (71/s)
- `service_no_judge_transfer`
- `timing_plus_3ms`
- `service_overlap_loss_25pct`
- `combined` (cache .35, f × 1.05, 5,500 MB/s, +.25 ms)

The nominal S stays fixed. D50 must replay `runs/phase29/e84-D50.json` to 1e−8 s.

Each case also gets its applicable standalone guard:

| Case | Guard |
|---|---|
| cache_30 | `queue25a.guard(160, full, 70, G, .30)` |
| combined | `(160, full, 65, G, .35)` |
| service_no_judge_transfer | `(160, none, 60, G, .40)` |
| all others | the nominal `(160, full, 60, G, .40)` |

A panel pass is reported separately from a guard-qualified point.

**Decision.** 46+7 stays the nominal price if its band is sound. 46+8 is recommended as the higher-margin point only if it clears a named stress or new-seed case where 46+7 fails, with no regression on the matched checks. Otherwise the two fleets are reported as indistinguishable.

## 5. E87: an exact per-document block bound in 18 spare bits

**Substrate.** The 14 v1 shards `~/se-runs/e23b-v1/p{0..13}/idx`, read-only (hybrid doc codec, 8-bit impacts). Queries are t2ktrain only and no qrels are read.

**Splits.** Sort the IDs by (sha256(`30e87:` + id), id). Digests:
- pilot: the first 128 (`ef0c5e83…`);
- confirmation: the next 512 (`8bd024a1…`);
- untouched: the remaining 960 (`97dc2aa6…`).

**Route.** `q.route` and `budgets-q3.tsv`, 64 ranges. The frozen domain is the first `budget` route ranges with a positive scalar bound. Routing always uses the original scalar maxima.

**Reference.** `se e17-shard` with the retained release binary: `--ranges 64 --budgets budgets-q3.tsv --m 4 --k 160 --reps 1`. This gives the domain, the exact b0 top 160, the stock shallow retained set and the certificates.

**Format.** The experimental descriptor uses exactly the §5.2 packing. It is laboratory only, held in RAM as a shadow table, labelled shadow, and never touches an index file. The profile is checked per multi-block entry:
- impacts 1–255;
- last_doc < 2^28, offset < 2^30 and bits_imp ≤ 8;
- bits_doc unchanged.

Unsupported entries keep the scalar bound and are counted.

**Arms.** All arms share the same traversal (§5.5), anchor schedule, heaps, decoder and page ledger (§5.8):
- M: scalar block max;
- L: fixed family 0;
- Q4 and Q8: equally sized quantized maxima with the family bits;
- X: the proposal;
- A64: a larger diagnostic, with its auxiliary bytes charged separately;
- O: an oracle diagnostic.

**Tests before any real query:**
- every bit field round-trips;
- list lengths 1, 127, 128, 129, 255, 256 and 257;
- 2,048 generated cases (seed 870031) and the exhaustive tiny domain;
- 256 synthetic 953-shard merges;
- each corruption is rejected;
- the intentionally unsafe cap-only counterexample is caught.

The Appendix A oracle must print `synthetic cases 984 entry bytes 12 fixture 070000100000000064080007`. This is a check, not a forecast.

**Gates.** All must hold; denominators positive, all keys present.

| Gate | Requirement |
|---|---|
| Validity | complete 128 × 14 |
| Safety | 0 understated bounds, corrupt decodes, invalid witnesses, unproven omissions, wrong repairs, or mismatched final ordered heads and scores |
| Real work | X/M distinct nonanchor multi-block payload block touches ≤ .90 **and** first-wave logical page union ≤ .98 |
| Distinctive | X first-wave pages ≤ .99 × min(L, Q4, Q8); ties fail |
| Cost | (first-wave + charged repair pages) X/M ≤ .99, with no X-attributable fallback |

If X fails, the diagnosis runs on the same 128 queries: disjoint page categories and the compulsory fixed-schedule floor.

**E88.** Runs only if every E87 gate passes. The 512 confirmation queries are run once under the same gates plus a paired query-block bootstrap (10,000 draws, seed 880031): the one-sided 95% upper limit of the X/M first-wave page ratio must be ≤ 1, and X must strictly improve on each of L, Q4 and Q8 in ≥ 95% of draws. No adoption and no production workflow follows from any result.

## 6. E89: the 100 q/s budget

**Prices.** cents = 770379 + 36708 H + 30108 G, with the §7 asserts.

**Judge guard.**
- Run `queue25a.guard(160, full, 120, G, .40)` for G = 7, 8, … in increasing order until the first pass.
- The 25A J1 record (11 fails, 12 passes) is reused only after a sample replays numerically.

**Layout search and cuts.**
- Consider every even H ≥ 46 with cents < 3,000,000, under the storage, RAM, placement and coordinator constraints.
- Compute f at 6, 5.25 and 4.5 GB/s, and at the 30% cache upper tick of 141 misses/s; the judge count and price are rechecked first for the adverse cache.
- Compute the per-owner necessary bound for every legal placement, healthy plus every single loss and every phase, using the keyed repairs.
- Apply the registered cuts {0, 10, 15, 20, 25, 30, 35, 40}% at the largest legal H and the minimum guard-qualified G, checking conservation, owner, CPU, coordinator, issue capacity (1.02 reservation) and E72/E56.

No 100 q/s band is run, no price claim comes from the sensitivity grid, and no v1 ratio is extrapolated to the web.

## 7. Forecasts P01–P31

Forecasts are as in the directive's §8 with inclusive endpoints. The selectors refer to `runs/phase30/summary.json` and are listed in `docs/registry-30.json`. Gates are decisions, not forecasts.

- **P29** The 100 q/s minimum of 12 paid judges is already published (25A J1). P29 is scored only if a lower count passes. Otherwise it is a previously known check and is excluded from the totals.
- **D50 stress** The D50 (46+8) stress panels are replays of round-29 values, not forecasts.

Each row ends as held, missed, blocked, untriggered or previously known. The ledger starts from 659 evaluated, 527 held and 132 missed.

## 8. Stop

Stop after the morning note, the final results push and the recorded CI state, or at the deadline. No continuation is scheduled and the session is not archived.
