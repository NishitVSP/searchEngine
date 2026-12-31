# When does an exact distributed search optimization survive storage and tail-latency constraints?

*Technical manuscript draft (not submitted). Repository: NishitVSP/searchEngine. All numbers below are re-read from
committed files by `scripts/verify.py`; section 12 lists the commands.*

## Abstract

We built a Rust lexical search engine with a cross-encoder judge and measured one 104.9-million-page web shard on
free cloud runners. A model of 953 such shards (100 billion pages, two replicas) gives a fleet bill per throughput
level. Per-shard results are certified exact over the ranges a query is routed to, and every optimization returned
replies byte-identical to the unoptimized path in 330,000 timed responses. The fleet question is whether those
optimizations survive the storage system and the end-to-end tail. Three results. (1) A conservation argument shows
that 100 average queries per second needs at least 58 index hosts and 9 judges under the measured 32 KiB-readahead
input even with perfect balancing. That fleet costs $31,704.15 per 30 days, so 100 q/s is excluded below $30,000 for
the unchanged architecture. (2) We replace a binned one-second deadline test with an exact scan of **every** contiguous
interval of request arrivals: a clipped-demand lower bound computed by a prefix recurrence in O(N × levels). It agrees
with a quadratic oracle on 1,000 fixtures and roughly doubles the certified late-request count on the primary panel
(median +153 parents). It also excludes two fleet rows the binned test passed. (3) Putting disk work on the critical
path changes the answer. The CPU-only replay passes 75 q/s on 48+10 with p99 ≈ .7 s. A replay with a 6 GB/s fluid disk
queue per host puts p99 at 3.8–6.0 s on all five seeds, because the busiest disk runs at 94–95% utilization under bursty
arrivals; 9 GB/s per host would be needed. We report the original goal, 50 q/s on 46+8 at $26,998.11, with the
stricter test's outcome beside it.

## 1. Question

An exact pruning optimization changes per-query cost. A fleet only benefits if the saving survives three constraints
that a per-query benchmark does not see: the bytes the storage stack actually reads, the capacity of the busiest host,
and the 99th-percentile end-to-end latency under bursty arrivals. We ask, for a fixed architecture and a fixed price
vintage, which throughput levels survive each constraint, and how much each stricter test changes the answer.

## 2. System and the exactness boundary

Each query goes to a router that assigns a per-shard range budget (frozen E21-Q+3 routing). Each of 953 shards
returns a certified top-k over its routed ranges (a bound proves no unvisited document in those ranges can enter) and
a retained candidate list. The coordinator merges, may request 40 keyed repair contacts, reads evidence for 160
documents, and sends them to a MiniLM cross-encoder judge at depth 160, which returns the top 10.

**Exact within the routed domain, not against the whole index.** Routing skips ranges, so the result is not equal to
an exhaustive whole-corpus search. Deployed default R3 against searching every range at the same judge depth (H):

| Set | R3 | H | H − R3 |
|---|---:|---:|---:|
| MS MARCO v1 dev, MRR@10 | .3520 | .3739 | .0219 |
| DL19, nDCG@10 | .7129 | .7435 | .0306 |
| DL20, nDCG@10 | .6660 | .6968 | .0308 |
| DL21 (v2), nDCG@10 | .6318 | .6615 | .0297 |
| DL22 (v2), nDCG@10 | .4669 | .5027 | .0358 |

No storage setting in this manuscript changes relevance: readahead and queueing change reads and time, not replies.

## 3. Evidence and method

Every experiment was registered (forecast intervals, gates, decision rules) and committed before its endpoint was
observed. The prediction ledger holds every scored forecast, misses included (`LEDGER.md`). We separate **measured**
quantities (four timed jobs on free GitHub-hosted runners, one shard each), **analytical** stages (placement, owner
loads, conservation bounds), **simulated** queues (replays of measured per-request traces) and **projected** bills
(the 27A price vintage: 7,703.79 + 367.08 H + 301.08 G USD per 30 days, three routers for q ≤ 100). No server of the
priced class was rented. The research budget was $0.

**Timed responses.** Jobs 1–3: 222,000 timed responses (57,000 of arm D), 30,000 independently rescored. Job 4: 108,000
(90,000 in the five D arms), 18,000 rescored. Total 330,000 timed responses, 48,000 rescored, 282,000 compared through
normalized reply digests. Responses are repetitions of a fixed request population, not 330,000 distinct queries. The
digest covers the routed range list, every hit's external id and score, and the per-range certificates. The private
normalized wire record excludes only the two elapsed clocks (`us`, `cpu_ns`). Zero differences.

## 4. Scaling laws (per shard, measured ranges)

Search latency grew as n^0.68 [0.67, 0.70] over 300K–6M FineWeb pages and held at 40M on a server (n^0.686). In the
built layout, the 40M point sat 1.5× above the 300K–14M fit (n^0.69), unexplained and recorded as missed. Index bytes
per page fell as 639 − 21.3 ln n. Routing 16 of 64 ranges was 2.3× faster at 40M, with top-10 overlap falling from .77
to .71 as shards grew. The 100B estimate does not extrapolate an exponent: it uses 953 shards of the measured 104.9M
size, and models placement, repairs, replicas, losses and queues separately.

## 5. Storage accounting and readahead (job 4)

The old per-request metric summed reads over every device in the cell's cgroup. On a stacked device the sum can count
one read twice, while on a plain device two real reads give the same sum. The reviewer example
(`docs/reviewer/e69_accounting_example.py`) is a **constructed illustration of that ambiguity**, not a measurement.
Job 4 ran on a plain partition. Calibrated direct reads were within .25% at the bottom layer and legacy/leaf was 1.00,
so the old metric was single-layer there. Job 3's doubled bytes (7.22 MB per shard request against 3.597 MB on jobs
1–2) remain unattributed and are never halved. On job 4, lowering readahead from 128 KiB to 32 KiB cut guest-visible
backing-device reads to .76 of the 128 KiB value, with lower p99 and identical replies. Throughput rose 1.33× in the
**four-outstanding served-shard benchmark**, which is not fleet throughput. The 32 KiB fleet input, 2.937 MB per shard
request, is the worst of the four measured cohort/cap medians, not a universal request cost. With the 10% RAM-reserve
probe at 128 KiB (3.834 MB), 58 and 65 q/s fail their static disk gate. One VM, unreplicated.

## 6. Capacity economics (E71)

**Conservation bound.** Every cache miss reaches all 953 shards once. With f the first-wave MB per shard request,
r = .9843580491 MB per keyed repair and z = .0033273695320745866 MB per evidence document, a miss costs
W = 953 f + 40 r + 160 z. At the upper tick λ = 2q(1 − c) + 1 with c = .40, and with one index host unavailable,
perfect balancing needs H ≥ 1 + ⌈λW / 6000⌉. At 100 q/s on the 32 KiB input, W = 2,839.063 MB and λW = 343.527 GB/s, so
H ≥ 59 (60 for two equal banks). Ignoring every repair and evidence read still needs 338.698 GB/s, so H ≥ 58. The judge
needs active GPUs A > λE[s] with E[s] = .06347 s per parent (the 25B trace and the 25A cohort agree), so G ≥ 9 billed
with one unavailable. The cheapest relaxed fleet, 58 + 9, costs **$31,704.15**: 100 q/s is excluded below $30,000 before
any placement or queue is modelled. One assumption at a time, 100 q/s on 50+12 would need first-wave reads cut by
14.6% (to 2.508 MB), 7.01 GB/s per host, 59 hosts, or a 48.7% cache hit rate. This is a conditional statement about
the unchanged all-shards architecture, measured-input scenario, 40% cache, 6 GB/s per host, outage rule and cost
vintage. It is not a proof that 100 q/s is impossible for web search.

**Grid.** On q ∈ {75, …, 100}, H ∈ {46, …, 60}, G ∈ {8, …, 13}, price, placement, static disk (healthy and every single
loss) and static CPU leave 85 q/s as the highest statically feasible rate (52+8 to 52+10, 54+8). The screen tree then
applies the archived E56 and the new E72 bound, the standalone judge guard and 300 E34 endpoint cells per pair:

| q | Pairs screened | Outcome |
|---:|---|---|
| 85 | 52+8, 52+9, 52+10 | **excluded by E72** (seed 49105, lost 10, upper tick: 1,673 certified late > 1,664 allowed; E56 1,170 of its 1,849) |
| 80 | 50+8, 50+9, 50+10 | 50+8 and 50+9 fail the judge guard (p99 566 and 264 ms); **50+10 passes** every screen ($29,068.59; worst p99 .835 s) |
| 75 | 46+8, 46+9, 46+10, anchor 48+10 | 46-host pairs **excluded by E72** (1,494 > 1,468; E56 1,019 of 1,631); anchor 48+10 passes (240 E34 cells, worst .737 s) |

The frozen pair, 80 q/s on 50+10 ($29,068.59), then passes the complete 4,100-cell legacy band (20 states, worst p99
.808 s, judge .213 s), so it is the highest rate passing every legacy gate on the 32 KiB input. Section 8 shows it fails
the stricter test.

## 7. An all-interval lower bound for late fan-out requests (E72)

**Setting.** Parents (cache misses) j = 1…N arrive in time order. Parent j must receive w_jh ≥ 0 bytes from host h. A
parent is on time if its whole fan-out completes within one second of arrival. Each host serves B bytes per second. In
capacity coordinates, begin_j = ⌊B t_j⌋ and finish_j = ⌈B (t_j + 1)⌉ (outward rounding makes the test slightly easier).
The p99 ≤ 1 s gate on N scored parents allows N − ⌈99N/100⌉ late parents, so any certified count above that allowance
excludes the gate.

**Lemma 1 (one host, one interval).** For a host h and an interval [i, j] with capacity C = finish_j − begin_i, let ℓ*
be the fewest parents whose removal leaves Σ w ≤ C. Then ℓ* = max over a of ⌈(Σ_k min(w_kh, a) − C) / a⌉⁺, with a
ranging over the distinct positive values of w_·h. *Proof.* (≥) If removing a set R leaves at most C, then
Σ min(w, a) ≤ C + |R|·a for every a > 0. (≤) If ℓ* > 0, take a = the ℓ*-th largest weight. The ℓ* largest weights clip
to a and the rest stay unchanged, so Σ min(w, a) − C = (ℓ* − 1)a + (a + Σ_{k>ℓ*} w_k − C). The bracket is positive
because removing only ℓ* − 1 parents leaves more than C, and at most a because removing ℓ* leaves at most C. The
ceiling is therefore exactly ℓ*, ties included. ∎

**Lemma 2 (validity).** In any schedule, on-time parents of [i, j] receive their bytes at h inside
[begin_i, finish_j], so the late parents of the interval form a removal set at every host simultaneously:
|late ∩ [i, j]| ≥ max_h ℓ*_h(i, j). One delayed parent can relieve two hosts at once, so the hosts' counts are maximized,
never summed (the reviewer example shows summing exceeds the true minimum). Disjoint **parent-index** intervals have
disjoint late sets, so their bounds add, even when their wall-clock windows overlap. ∎

**Theorem (prefix recurrence).** Let D[0] = 0 and D[j] = max(D[j − 1], max_{i ≤ j} D[i − 1] + L(i, j)), with L the
Lemma 1 bound maximized over hosts. Define P_ha(j) = Σ_{k ≤ j} min(w_kh, a) and S_ha(j) = max_{i ≤ j}
(a·D[i − 1] − P_ha(i − 1) + begin_i). Then D[j] = max(D[j − 1], max_{h,a} ⌈(P_ha(j) − finish_j + S_ha(j)) / a⌉). *Proof.*
D[i − 1] is an integer, so D[i − 1] + ⌈X/a⌉ = ⌈(a·D[i − 1] + X)/a⌉, and the ceiling is monotone, so the maximum over i
moves inside. Nonpositive terms are dominated by the carry, because D is nondecreasing. S is updated for the start
i = j from the old prefix and D[j − 1] **before** w_jh is added, and no host's update at step j feeds another host at
the same j. ∎ Cost: O(N × Σ_h levels_h) time and O(Σ_h levels_h) state, plus O(N) for witnesses. On the real
matrices each host has at most 14 distinct positive work levels (two C0 turns × the observed repair counts, plus a
fixed evidence share). With arbitrary per-request byte counts the level count could grow with N, and the complexity
with it. The method is an exact reformulation of a necessary bound built from standard ideas (interval demand,
knapsack-cover-style truncation, interval dynamic programming); we claim no priority. It is a bound, not a schedule,
a service guarantee or an exact multi-host minimum-late-jobs solver.

**Verification.** 1,000 toy fixtures (seed 72031; N 1–28, 1–6 hosts, ties, zero hosts, spans over 30 s, a giant
arrival, exact capacity and one byte over): the Python recurrence, a numpy implementation and the Rust kernel (debug
and release) equal a quadratic all-interval oracle, with 0 differences. On 370 fixtures with N ≤ 10, D never exceeds
the minimum omissions of the per-host preemptive relaxation (exhaustive subset enumeration). Six mutants are caught by
constructed counterexamples: a current-state update, a missing witness level, floor for ceiling, summed hosts, a
restarted repair stream after the warm-up trim, and rejection at equality. Every recorded witness chain is re-checked
by an independent direct routine. On real traces, the integer work matches the float E28E arrays within one byte, and
the numpy and Rust results are identical. The quadratic oracle takes 0.077 s at N = 100 against 0.0008 s for the
recurrence in Python; at N ≈ 146,000 the Rust kernel takes 0.6 s.

**Why maximize over hosts and add only disjoint parent sets.**

```
host 0  |#1 8|#2 6|#3 1 |#4 9|#5 3|   capacity per unit: 10
host 1  |#1 2|#2 2|#3 9 |#4 6|#5 6|
         t=0   t=0  t=.5  t=1  t=1
interval [4,5]: host 0 needs 12 > 10, host 1 needs 12 > 10 -> delaying #4 alone relieves BOTH: count 1, not 2
interval [1,2] and [4,5]: disjoint parent sets -> counts add (1 + 1 = 2)
interval [1,5] and [3,5]: overlapping parent sets (#3-#5 shared) -> counts must not add
```

**Hand-worked example** (`docs/reviewer/e72_example.py`). Two hosts, capacity 10 bytes per unit, deadline 1 unit.
Parents arrive at 0, 0, .5, 1, 1 with (host 0, host 1) bytes (8, 2), (6, 2), (1, 9), (9, 6), (3, 6). Interval [1, 2] needs one
removal at host 0 (14 > 10), and interval [4, 5] needs one removal at each host (12 > 10 both), so it counts **one**,
not two. D = 2, which equals the exhaustive minimum (parents 1 and 4 late). Summing hosts would claim 3, which is
impossible.

**Results.** Primary panel: 75 q/s on 48+10, 32 KiB input, λ = 91, host 0 lost, scored suffix, seeds 49101–49105.

| Seed | Scored parents | Allowed late | Matched E56 | E72 | Witnesses |
|---:|---:|---:|---:|---:|---:|
| 49101 | 146,079 | 1,460 | 115 | 215 | 15 |
| 49102 | 146,711 | 1,467 | 76 | 191 | 11 |
| 49103 | 148,012 | 1,480 | 121 | 316 | 16 |
| 49104 | 147,350 | 1,473 | 47 | 200 | 15 |
| 49105 | 146,863 | 1,468 | 219 | 406 | 14 |

The median gain over the matched control (the same integer work, rounding and population) is 153 parents and is
positive on all five seeds, which meets the registered tightening rule. No primary seed is excluded. The longest
selected interval spans 41.0 s, far wider than the old 30 s window cap. E72 dominated the matched control in all 60
panel states. The integer matched control on all arrivals equals the archived float E56 in all 60, so no rounding
difference exists. Controls: at 100 q/s on 50+12 every seed is excluded (E72 18,446–19,402 vs ≈1,950 allowed). At
65 q/s on 50+12 (jobs-1–2 input), E72 reaches 1,236 of 1,266 allowed. **Changed decisions:** in the E71 screen, E72
excluded 85 q/s on 52 hosts and 75 q/s on 46 hosts, where the archived E56 passed. A tighter certificate earns no
throughput; it removes rows.

## 8. Disk on the critical path (E73)

**Model.** The E34 replay queues first-wave and repair CPU per host, then the coordinator and the judge, and checks
disk separately and statically. E73 gives every live index host a CPU FIFO and a fluid disk FIFO at B MB/s. A host's
completion of a stage is the later of the two, which is optimistic because CPU and disk overlap fully. Stages run
first wave → 40 keyed repairs → evidence (disk only). Index completions then go through the same end-to-end join. With
zero disk work the kernel reproduces `e31_replay.waves` bit for bit, and the E34 cell's p99, judge p99, utilizations
and pass flags exactly, on 48 regression cells. The kernel also equals an independent slow event simulation on 300
synthetic cases. A serialized-CPU-and-disk mutant and a no-repair-barrier mutant are both caught.

**Primary panel** (75 q/s, 48+10, 32 KiB input, historical CPU, host 0 lost, 9 of 10 judges, λ = 91):

| Seed | CPU-only p99 | Coupled p99 | Coupled judge p99 | Busiest disk utilization | Late parents (coupled) |
|---:|---:|---:|---:|---:|---:|
| 49101 | .734 s | 4.973 s | .499 s | .940 | 62,795 |
| 49102 | .667 s | 4.129 s | .519 s | .944 | 58,705 |
| 49103 | .691 s | 4.602 s | .542 s | .953 | 72,452 |
| 49104 | .709 s | 3.770 s | .477 s | .948 | 61,373 |
| 49105 | .670 s | 5.963 s | .478 s | .945 | 71,170 |

All five seeds fail the coupled gates although the CPU-only replay passes them: a **new disk-driven tail failure**
under the stated model. The static check required only that the busiest owner stay at or below 6 GB/s at the upper tick,
so it admits utilizations near 1. With bursty arrivals (the replay's arrival process has an interarrival squared
coefficient of variation near 4), a disk at 94–95% utilization queues for seconds. The E72 bound (191–406) stays below the
coupled late counts, as it must. Sensitivities on the same parents: sampled whole-document evidence changes p99 by
−.0015 to 0 s. A correlated per-request byte construction changes it by −.36 to +.34 s (median +.13 s), and its
permutation by −.19 to +.43 s. At 4.5 GB/s every seed diverges (disk utilization 1.25–1.27). At 7.5 GB/s p99 is
.85–.94 s but judge p99 .30–.32 s fails. At **9 GB/s** all five seeds pass (p99 .69–.76 s, judge .20–.21 s). The
smallest tested per-host bandwidth for this point is therefore 9 GB/s. At the measured 125.5 read operations per shard
request (job 4, 32 KiB, worst cohort), the first-wave reads alone at the busiest owner (the lost host's partner: 1,911 shard requests
per second) come to about 240,000 read operations per second; repair and evidence IOPS are not measured, and the
VM's operation size is not a target-SSD service guarantee.

**Mandatory screens** (120 coupled cells each: centre ±1, C0 healthy and the static worst loss, five seeds, G and G − 1
judges, both CPU views; CPU-only twins on the same parents): 50 on 46+8 (jobs-1–2 input) 0/120, worst p99 1.743 s, best
1.034 s, busiest disk .817; 50 on 46+8 (128 KiB + reserve) 0/120, 2.972 s; 65 on 50+12 0/120, 11.431 s; 75 on 48+10 0/120,
5.963 s; 80 on 50+10 0/120, 12.189 s. Every CPU-only twin passes (600/600), so all 600 are new disk-driven tail failures.
No coupled band was triggered.

**Figures** (aggregate data in runs/phase28h/fig5-data.json and fig6-data.json, with CSV copies; code
`python/e28h_figures.py`). *Figure 5* plots disk demand per index host (GB/s) against average q/s for 46, 48, 50 and
52 hosts on the 32 KiB input. Solid lines show the static hottest owner over healthy and every single loss, dashed lines
perfect balancing over H − 1 hosts, and a dotted line the 6 GB/s assumption. Each fleet crosses 6 GB/s a few q/s
earlier than perfect balancing would allow. *Figure 6* (left) pairs, per seed, the CPU-only p99 (.67–.73 s, below the
1 s line) with the coupled p99 (3.8–6.0 s, above it) on a log-seconds axis. Its right panel shows, per seed, the
matched E56 and E72 certified late counts beside the allowance (counts axis): E72 is about twice E56, and both are far
below the allowance and far below the coupled late counts.

## 9. Negative results and ablations

Lazy opening (Ld) cut reads about 4% beyond D, short of its registered 5%, and was not adopted. An exact count of
candidate survival under every balanced range move (E70) did not beat simpler controls (+.0002 MRR@10, p5 −.0010) and
was retired. A label oracle over 985,518,750 balanced range moves could gain at most +.0079 MRR@10 at fixed budget. In
28H, 20 forecasts were registered; section 12 of the decision report lists every miss.

## 10. Limitations

All fleet results are models. The 6 GB/s per host is an assumption, not a measured service curve. The 32 KiB input comes
from one VM serving one shard, unreplicated. The fluid disk ignores operation size, device parallelism and SSD
internals. Evidence is a fluid share or a uniform sample, not a measured per-request size distribution. CPU transfer
to the target server, judge throughput on the target GPU and failure independence are assumptions. The coupled model
is optimistic in overlapping CPU and disk and pessimistic in serving every parent's whole bank through one FIFO. Its
6 GB/s failure could turn into a pass on a device with more parallelism, or into a worse failure with real tail
service times. Only a fully occupied target host can decide (`docs/TARGET-HOST-REPLICATION.md`).

## 11. Related work

Dean and Barroso's *The Tail at Scale* (CACM 2013) explains why large fan-out amplifies tail latency, which is the
mechanism behind section 8. Vakhania (Operations Research Letters 37(6):405–410, 2009) gives a polynomial algorithm
for minimizing the number of late jobs on **one** machine with release times and preemption. E72 instead computes a
necessary lower bound across several hosts with a common relative deadline, and solves no scheduling problem exactly.
Clipped sums of the form Σ min(w, a) are the truncation behind knapsack cover inequalities; Bazzi, Fiorini, Huang and
Svensson (arXiv:1609.03737) give small extended formulations for them. We use the truncation only to count deletions
exactly per interval. Mackenzie, Petri and Moffat (ACM TOIS 40(1), arXiv:2104.08976) show anytime ranking on
document-ordered indexes for tail control; our engine prunes by certified bounds per routed range instead. Zamani,
Bendersky, Metzler, Zhuang and Wang (*Stochastic Retrieval-Conditioned Reranking*, ICTIR '22, pp. 81–91,
doi:10.1145/3539813.3545141) analyze expected reranking effectiveness conditional on the first-stage retrieval and
develop a loss for it. Our balanced-action counts (E67) and exact admission counter (E70) are not drawn from that paper.

## 12. Reproduction

`python3 scripts/verify.py --claims-only` re-reads every claimed number from its committed file and hash and runs the
28H validators. With numpy and rustc it also runs the E72 and E73 suites. `python3 scripts/reproduce_28h.py --check`
recomputes the summary and the analytic bounds. `python3 docs/reviewer/e72_example.py` runs the hand-worked bound with
no dependencies. The full replays (`python/e71_grid.py`, `python/e72_bound.py panel`, `python/e73_replay.py`) run on a
laptop under WSL with two threads.

## References

1. J. Dean, L. A. Barroso. The Tail at Scale. Communications of the ACM 56(2), 2013. https://research.google/pubs/the-tail-at-scale/
2. N. Vakhania. Scheduling jobs with release times preemptively on a single machine to minimize the number of late jobs. Operations Research Letters 37(6):405–410, 2009. https://doi.org/10.1016/j.orl.2009.09.003
3. A. Bazzi, S. Fiorini, S. Huang, O. Svensson. Small Extended Formulation for Knapsack Cover Inequalities from Monotone Circuits. arXiv:1609.03737, 2016.
4. J. Mackenzie, M. Petri, A. Moffat. Anytime Ranking on Document-Ordered Indexes. ACM TOIS 40(1); arXiv:2104.08976, 2021.
5. H. Zamani, M. Bendersky, D. Metzler, H. Zhuang, X. Wang. Stochastic Retrieval-Conditioned Reranking. ICTIR '22, 81–91, 2022. https://doi.org/10.1145/3539813.3545141
