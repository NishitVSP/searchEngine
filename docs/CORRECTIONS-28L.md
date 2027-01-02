# 28L corrections to the 28J/28K record (interpretation only; no new measurement)

The 28J/28K files stay exactly as committed in `3b01843` and `a94b06a`: registry, outputs, ledger rows 583–612 and
hashes. This note sets each statement that needs a narrower reading next to that reading. Where the two disagree,
this note is the one to cite.

## 1.1 What the 28J evidence supports

| Scenario | S spacing per cache miss | Fleet | Cost / 30 d | Band | Worst total p99 | Worst judge p99 |
|---|---:|---:|---:|---:|---:|---:|
| 50 avg / 100 peak, A1 | 13.611053 ms | 46+8 | $26,998.11 | 4,100/4,100 | .868 s | .102 s |
| 50 avg / 100 peak, D32 | 11.141758 ms | 46+8 | $26,998.11 | 4,100/4,100 | .399 s | .125 s |
| 70 avg / 140 peak, D32 | 9.875697 ms | 52+9 | $29,501.67 | 4,100/4,100 | .704 s | .128 s |

These are conditional coupled simulations. They assume:

- 6,000 MB/s per surviving host;
- a 40% result cache;
- frozen demand inputs, failure states and synthetic bursts.

D32 comes from a single VM. Each row has its own minimum gap; no universal 13.6 ms spacing exists. The E77 live
fixture used only the 50/D32 plan (22,283,516 / 1,014,787 ns).

| Original text (file:line) | Reading to use |
|---|---|
| "one grant every ⌈G/2⌉ = 13.611 ms" (DECISION-REPORT-28J.md:48, MANUSCRIPT-28J.md:17, REVIEWER-100B.md:14) | 13.611053 ms is the A1 46-host gap only. The D32 46-host gap is 11.141758 ms, and the D32 52-host gap is 9.875697 ms. |
| "A1: needs 52+10, $29,802.75" (DECISION-REPORT-28J.md:15); "FIFO needs 46+9" (:68); "Unchanged dispatch needs 52+10 … and 46+9" (MORNING-28J.md item 2; MANUSCRIPT-28J.md:19; REVIEWER-100B.md:16; the 28K commit message) | On the same 46+8 fleet, unchanged FIFO fails on both inputs. That is a legitimate paired result. 52+10 (A1) and 46+9 (D32) are the lowest-priced **screen survivors among the tested FIFO fleets**: each passed its 300-cell extended screen, and neither got a full confirmation band. The $2,804.64 and $301.08 are price differences to those screened rows, not proven minimum savings. FIFO is not shown to need either fleet. Confirming them belongs to another campaign. |
| 50 q/s and 70 q/s rows presented together | The headline is the 50 q/s simulation. 70 q/s on 52+9 is the highest complete point on the tested D32 grid. 75 q/s has no passing row under $30,000, a separate miss. There is no global optimum, no guaranteed throughput and no hardware-validated 100B claim. |
| "24,000 timed parents (25,200 with warm-up), 50,400 shard replies" and "all 18,900 parent × arm comparisons" (DECISION-REPORT-28J.md:138–139; MORNING-28J.md:28–30) | Timed shard responses: 4 arms × 3 seeds × 2,000 timed parents × 2 shards = **48,000**. The 100 warm-ups per arm and seed add 2,400, giving 50,400. Of the 18,900 comparisons against F, **18,000** concern timed parents. The generated two-shard test checks transport and reply equivalence, not speed at scale. |
| "service under those bursts falls below 6,000 MB/s, either of which takes the A1 margin away" (DECISION-REPORT-28J.md:248; similar at :200) | The only slower disk tested was 4.5 GB/s: excluded by conservation on A1, p99 2.93 s on D32. One failure at 4.5 GB/s does not establish a sharp threshold at 6.0 GB/s, and A1 and D32 have different service margins. The tested adverse cases on A1 are +10% realized bytes (2.47 s), 30% cache (2.42 s), SCV 7 (1.09 s) and 4.5 GB/s (excluded). On D32 only 4.5 GB/s failed. |
| Uniform pacing as the contribution | The $0 work produced evidence for **matching a schedule to a multi-stage search workload**; uniform pacing itself is not new. The two-gap reduction (T) and its exhaustive check are worth documenting together with its failed advantage test (T/S .9944, T/K 1.0000 on M0; claim retired). |

## 1.2 J27: what is provable

`python/e77_live.py::pct` is nearest rank: the one-based rank is ⌈n·p⌉. The saved T overshoot summary
(`e77-live.json` → `t_overshoot_ms`) pools **6,300** grants: 3 seeds × 2,100, warm-ups included. The checks confirm:

- each T seed has 2,100 overshoot entries and 2,100 grants;
- 0 parents are missing;
- exactly 3 × 100 = 300 warm-ups are in the pool.

The registered statistic is over the other 6,000 timed grants.

Let X be the sorted pooled sample and Y the sorted timed subset, both one-based. For any removal of exactly 300
entries, X[k] ≤ Y[k] ≤ X[k+300]. The timed p99 rank is k = ⌈.99 × 6000⌉ = 5940, so:

```text
.329997 = X[3150] ≤ X[5940] ≤ Y[5940] ≤ X[6240] ≤ X[6300] = 2.746160 ms
```

X[3150] is the pooled median and X[6300] the pooled maximum. The whole interval lies inside the registered [.01, 8]
ms. **J27's classification (held) is therefore logically recoverable. Its exact timed-only value is not.** 2.446959 ms
is the pooled p99 only.

`python/test_e28l.py` tests the bound exhaustively: every array of length 1–8 over {0, 1, 2} (ties included), every
removal and every rank, 7,860,603 cases. The certificate is written to `runs/phase28l/j27-interval.json`.

Reporting:

- **Historical:** 28 of 30 held, one of them (J27) interval-certified.
- **Strict direct measurement:** 27 held directly, 2 missed (J16, J24), 1 endpoint not retained exactly (J27).

J27's value is not changed to a new run's value, and no ledger row is added for this proof. The procedural deviation
(pooling warm-ups) stays visible.

## 1.3 Host test

See [TARGET-HOST-READINESS-28L.md](TARGET-HOST-READINESS-28L.md). Nothing was ordered, quoted or provisioned.
