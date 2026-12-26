# Advise the sidecar, then measure Zen 4

The best lever after round 26A costs one line of code. Linux's default fault read-around pulls a **128 KiB window around every cold page**, about 120 times the 1,088-byte list that range-champion nomination needs. Marking only the sidecar mapping `MADV_RANDOM` makes a cold fault read the one page that faulted. By my arithmetic that cuts E40's +0.22 MB of extra reads per request to about 0.01–0.03 MB, so a measured gain of **+.0085 dev MRR@10, +.0171 DL19 and +.0121 DL20 nDCG@10** can clear its cost gate. The second lever is bookkeeping, not hardware: the replay's SMT denominator decides whether 46 hosts survive a lost host more than any benchmark-based estimate of g does. The replay as run tolerates g ≤ 0.92 h. The same-runner alternative 26A computed tolerates about g ≤ 1.18 h. Free GitHub runners land on Zen 4 EPYC 9V74 parts on roughly a fifth of jobs, so h can be measured on the target's core design at $0. Third, the relevance work left is smaller than "61% of the gap" suggests. Against the ≤ .01 absolute target, E40 leaves **+.0034 dev, +.0036 DL19 and +.0088 DL20** to find, and the cheapest next step is to find where E40 loses whole-domain positives before building anything new. The drives support 5–6 GB/s comfortably only with reads of 64 KiB or more. The open risk is the kernel recycling about 1.2M page-cache pages a second, and no free runner can reproduce that. Finally, the failover miss is 253 ms against a 250 ms judge gate. Cutting judge depth from 160 to 128 only while the queue is backed up removes the 20% of device time at which six GPUs already pass, so the $301-a-month eighth GPU is probably avoidable. Three questions stay closed at $0: the AX102's true g, its 32-thread reclaim behaviour, and the judge's throughput on Blackwell.

## Ten levers ranked by value per day of work

The table ranks each lever by how much of an open problem it should resolve, divided by the effort to test it. The Evidence column separates three kinds of support. **M** means measured in this project, in 26A or an earlier round. **L** means published literature, kernel source or vendor documentation. **I** means my own inference or arithmetic, which the matching test must confirm.

| Rank | Lever | Problem | Expected value | Effort | Evidence |
|---|---|---|---|---|---|
| 1 | `MADV_RANDOM` (or pread + `FADV_RANDOM`) on the sidecar and the evidence store | 1, 3 | Reads +6.5% → est. +0.3–0.8%. Makes E40's measured relevance gain promotable. Returns ~0.3 GB/s of first-wave disk per host | Hours | M symptom, L kernel code, I size |
| 2 | Same-CPU SMT accounting, plus a Zen 4 (9V74) capture on free runners | 2 | Lost-host tolerance moves between g ≤ 0.92 h (replay) and ≈ 1.18 h (model A). Replaces the Intel h with a Zen 4 h | ~1 day | M, L, I |
| 3 | Attribute E40's missed whole-domain positives, then sweep the binding knob | 4 | Target needs +.0034 / .0036 / .0088. Shows which E40 limit binds | Hours, then 1–2 days | M, I |
| 4 | Posting-read trace and kernel CPU per GB, by read path | 3 | Decides whether 6 GB/s through mmap is defensible. The 50 q/s row already fails at 4.5 GB/s | 2–3 days | L, M, I |
| 5 | Cut judge depth 160 → 128 only while the queue is backed up | 5 | 46+7 survives a lost host or a lost GPU. Saves $301 a month (1.1%) | ~1 day | M, L, I |
| 6 | Time and count each nomination step, then prune exactly by range bound | 1 | CPU at Q: 1.069 → ≤ 1.05. Binds only the 75 and 100 q/s rows | 1–3 days | M, I |
| 7 | Oracle-range decomposition and the cost of certifying θ160 | 4 | Bounds what router work can buy. Certification is the only route to H by construction | 2–3 days | L, I |
| 8 | Variable judge depth at a mean of 160 | 4 | Up to the 320-depth gain if the gap is concentrated. Published priors are negative | Hours–1 day | L, M, I |
| 9 | io_uring + O_DIRECT for list bodies, with a frequency-ranked cache | 3 | 3–4× mmap under eviction. Pursue only if lever 4 fails | Weeks | L, I |
| 10 | Global lexical neighbour graph (GAR) | 4 | +.002 dev with a lexical graph in the literature. Costs 40 B/page and an extra judge round | Weeks | L, M |

Several popular levers should stay off the next directive:

- **Wrong for the sidecar:** `MADV_HUGEPAGE`, `MADV_SEQUENTIAL` and `MADV_WILLNEED`. The first reads 2 MiB or more per fault. The other two suit sequential scans, not random lookups.
- **Wrong for the relevance gap:** document expansion, RM3, dense first stages and LADR. Each raises the routed and the whole-domain lists together, adds CPU, or adds per-page storage that does not fit the budget. After MonoT5 reranking, BM25, Doc2Query and Doc2Query-- tied statistically on DL19 and DL20 ([Mackenzie et al., SIGIR 2024](https://jmmackenzie.io/pdf/mzzm24-sigir.pdf)).
- **Not real failover:** judging on the CPU at depth 160, an hourly "cold spare" GEX45, and hedged requests as a substitute for lost capacity. The reasons are in the judge section below.

## A one-line advice change should erase most of E40's read cost

**What 26A measured.** Range-champion nomination is exact: production nomination equals the oracle on 2,000 of 2,000 requests. The sidecar is 74,967,680 bytes, or **0.714 B/page**: 68,904 long lists × 64 ranges × 17 bytes, plus a 128-byte header. Its cost is the problem.
- **Reads.** Three alternating pairs at 2,906 MiB added +0.12, +0.31 and +0.25 MB per request at Q+3. The mean is +0.22 MB and the median ratio **1.065**.
- **CPU.** At the smallest budget, Q, paid CPU rose **1.069** while reads stayed at 1.000. At Q+3, CPU was 1.020.

The registered gate is 1.05 for both, so E40 stands as a measured relevance gain, not a promoted default ([DECISION-REPORT-26A](../DECISION-REPORT-26A.md)).

**What the kernel source establishes.**
- **Default advice.** A cold fault on a normally advised file mapping triggers "mmap read-around" in `do_sync_mmap_readahead()`. The window starts half a window before the faulting page and covers `ra_pages` pages ([mm/filemap.c](https://github.com/torvalds/linux/blob/0c2bc7e77f8a46125d6da37a048612fe7dd4be24/mm/filemap.c)). `ra_pages` is copied from the device's readahead setting, 128 KiB (32 pages) by default ([kernel API docs](https://docs.kernel.org/filesystems/api-summary.html)).
- **`MADV_RANDOM`.** A mapping with this flag returns before both the synchronous and the asynchronous readahead paths, so the fault reads only the folio that faulted (same source).
- **Fault-around.** It maps up to 16 neighbouring pages, but only pages already in the page cache, and issues no I/O ([mm/memory.c](https://github.com/torvalds/linux/blob/0c2bc7e77f8a46125d6da37a048612fe7dd4be24/mm/memory.c)).
- **`MADV_HUGEPAGE` is a trap.** On file systems with large folios it forces a 2 MiB read per cold fault, even when the mapping is also marked random (filemap.c).

The free `ubuntu-24.04` runner image runs kernel **7.0.0-1020-azure**, so these code paths are the ones under test ([runner-images](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md)). In Rust the change is `memmap2::Mmap::advise(Advice::Random)`, or `advise_range` for part of a file ([memmap2](https://docs.rs/memmap2/latest/memmap2/struct.Mmap.html)). The pread variant uses rustix's `fadvise` ([rustix](https://docs.rs/rustix/latest/rustix/fs/fn.fadvise.html)).

**The side effect is documented and real.** Since Linux 6.3, commit 8788f678 makes reclaim ignore accessed bits on mappings marked random or sequential ([kernel commit](https://github.com/torvalds/linux/commit/8788f6781486769d9598dcaedc3fe0eb12fc3e59)). Lucene made `MADV_RANDOM` its default in 10.0 and reverted to no advice in 10.3.0 ([Lucene news](https://lucene.apache.org/core/corenews.html)). Maintainers had reported random-advised pages being reclaimed eagerly, and a mostly hot index warming up "one at a time" ([apache/lucene#14408](https://github.com/apache/lucene/issues/14408)). Those are maintainer reports, not a controlled study. The risk here is that hot sidecar lists age out ahead of posting pages under the 2,906 MiB cap.

**What I infer.** The arithmetic supports the readahead explanation:
- +0.22 MB is about **1.7 read-around windows** per request.
- Under `MADV_RANDOM` a cold list costs about 5.1 KiB, because a quarter of 1,088-byte lists straddle a page boundary.
- Two cold lists per request then add about 10 KB, and six add about 31 KB. That is **+0.3% to +0.8%** of the 3.83 MB baseline.
- Each avoided window also stops about 31 useless sidecar pages from displacing posting pages, so the real drop could exceed the direct arithmetic.

One observation fits less neatly: reads rose at Q+3 but not at Q. On v1, Q routes about 11.8 ranges per shard and Q+3 about 14.8 ([E23](../E23.md)), and Q reads 3.01 MB per request against 3.83 MB, so Q puts less pressure on the page cache. Sidecar misses that depend on posting traffic would produce this pattern. So would plain displacement by a resident 71.5 MiB sidecar.

A cheap test separates the two. Put the sidecar on its own loop device with direct I/O. Its sector counters then report sidecar reads apart from posting reads, and its read_ahead_kb can be set to 0 without touching the posting disk.

Two code-reading details matter for the fallback:
- `posix_fadvise(POSIX_FADV_RANDOM)` on the file descriptor will not stop mmap read-around, because the fault path checks only the mapping's flags and the readahead size. This is untested.
- The pread path, `FADV_RANDOM` plus `read_at` into a stack buffer, does not pass through a random-flagged mapping, so it should keep normal LRU aging.

If both advice variants fail, three structural options remain:
- **Resident copy.** An anonymous copy costs 71.5 MiB, **2.46% of the cgroup**.
- **Hot prefix.** Order lists by query frequency and prefault the hot prefix with `MADV_POPULATE_READ`. In a 2026 Zipfian test, prefaulting a hot prefix kept it resident and raised throughput 1.37× ([Zussman, CIDR 2027 preprint](https://talzussman.com/papers/mmap_cidr2027.pdf)).
- **Narrower records.** With doc-id offsets of about 21 bits and byte-sized bounds rounded up, the table could shrink 3–4×. That is an estimate; the notes did not have the exact 17-byte schema.

**The CPU overhead at Q is a different mechanism from the reads.** 26A attributes it to scanning more records: +0.62 ms per request at Q against +0.21 ms at Q+3. Mean budgets of 11.8 and 14.8 ranges out of 64 on v1, though, mean the number of skipped ranges differs by only about 6% (52 against 49). A per-record scan would therefore give nearly equal overheads, not a 3× difference.

A unit cost points the same way. 0.62 ms over roughly 3–6 long lists × 52 skipped ranges is **2–4 µs per record**. That is ten or more times the 110–300 ns of a cached mapped access ([Zussman preprint](https://talzussman.com/papers/mmap_cidr2027.pdf)). I infer the cost scales with something else: cross-term candidate aggregation, bound arithmetic, or kernel time from minor faults. The first step is timers and counters, not SIMD.

The fix that preserves exactness uses the fact that each shard sends only its 8 best proposals by lower bound. A resident 64-byte summary per list holds each range's best champion impact. Nomination then visits skipped ranges in descending summed bound, iterating a u64 mask, and stops when the next bound cannot beat the current eighth-best lower bound. Its output equals the oracle's. A per-term cap K is cheaper but changes nomination, so it becomes a quality knob.

This lever ranks sixth because **the 50 q/s rows run at Q+3, where CPU already passes at 1.020**. The Q overhead binds only the 75 and 100 q/s rows, which run at Q (26A).

## Accounting, not benchmarks, sets the CPU margin

**What 26A measured.** Per-request CPU at Q+3 depends on the runner's CPU model:

| Runner CPU | CPU per request |
|---|---|
| EPYC 9V45 (the 25B traces) | 8.2 ms |
| Xeon 8573C | 9.5 ms |
| EPYC 7763 | 14.3 ms, about 6 ms of it kernel time |

The SMT gain on the 8573C, with pinned workers on in-RAM compute, is **h = 1.265**. Under the memory-capped service, two siblings on one core gave 1.80× the throughput of one, because the second thread hides fault latency.

The replay divides the 9V45's four-worker cost, 8.20 ms, by 16 × 1.31. In 25B those four workers kept only about 1.2 of 4 vCPUs busy, so that cost does not reflect fully loaded siblings. 26A's alternative, model A, starts from the one-worker cost of 6.36 ms with the measured h. It needs **0.80× the replay's host time**, which puts the lost-host break-even near g ≈ 1.49–1.54 instead of 1.20–1.24. 26A labels this indicative, because its two inputs came from different CPUs ([DECISION-REPORT-26A](../DECISION-REPORT-26A.md)).

**Why this matters more than g.** Write the fleet rule as a ceiling on g. I take 1.20 as the lost-host ceiling and carry model A's 0.80 factor to any h, rescaled by 1.265/h. The replay then allows g ≤ 0.916 h, and model A allows g ≤ 1.18 h:

| h on the AX102 | Max g with a host lost, replay as run | Max g with a host lost, model A |
|---|---|---|
| 1.10 (pessimistic floor) | 1.01 | 1.30 |
| 1.15 | 1.05 | 1.36 |
| 1.265 (8573C measured) | 1.16 | 1.49 |
| 1.30 (Zen 5 database geomean) | 1.19 | 1.53 |

The literature band for g, derived below, is about 0.95–1.10, with a tail to 1.15. Under the replay's accounting, the corner where g ≥ 1.05 and h ≤ 1.15 fails. Under model A, every corner passes. **Which denominator is right is therefore worth more than any proxy benchmark**, and it can be settled for free: measure the one-worker cost and the sibling-busy cost on the same CPU model that produced the traces, the 9V45.

**What the sources establish about g.** No public benchmark covers all of these CPUs together.
- **Spare Cores' Azure measurements** give PassMark single-thread scores of 3,782 for the 9V45, 2,916 for the 8573C and 2,390 for the 7763. DRAM latencies are 80, 56 and 63 ns ([D4as_v7](https://sparecores.com/server/azure/Standard_D4as_v7); [D4s_v6](https://sparecores.com/server/azure/Standard_D4s_v6); [D4ads_v5](https://sparecores.com/server/azure/Standard_D4ads_v5)).
- **PassMark** rates the 7950X3D at 4,145 single-thread ([PassMark](https://www.cpubenchmark.net/cpu.php?cpu=AMD+Ryzen+9+7950X3D+16-Core&id=5234)).
- **RunsOn's GitHub-runner medians** for Sep–Dec 2026 are lower: 3,556 for the 9V45 and 2,482 for the 8573C. RunsOn also shows six x64 models on one runner label, including the **Zen 4 EPYC 9V74 on 22% of 4-core and 19% of 2-core jobs** ([RunsOn](https://runs-on.com/benchmarks/github-actions-cpu-performance/)).
- **Clocks.** Under all-core L3 loads, the 7950X3D's V-Cache CCD held 4.8 GHz and the frequency CCD 5.15 GHz ([Chips and Cheese](https://chipsandcheese.com/p/amds-7950x3d-zen-4-gets-vcache)).
- **Memory.** AMD's launch-era AM5 specification gives DDR5-3600 at two DIMMs per channel ([Tom's Hardware](https://www.tomshardware.com/news/amd-confirms-ddr5-6000-ram-is-the-sweet-spot-for-ryzen-7000-cpus)). Hetzner lists 128 GB of DDR5 for the AX102 with no speed ([Hetzner AX102](https://www.hetzner.com/dedicated-rootserver/ax102/)).

**What the sources establish about h.** No public SMT on/off study of Zen 4 desktop parts was found.
- **Zen 5.** Phoronix measured +13% geomean on an EPYC 9575F across 120+ tests ([Phoronix](https://www.phoronix.com/review/amd-epyc-zen5-smt/6)). AMD's brief cites 1.30× for the database category on the 9755 ([AMD SMT brief](https://www.amd.com/content/dam/amd/en/documents/epyc-business-docs/white-papers/amd-epyc-smt-technology-brief.pdf)).
- **Zen 4 versus Zen 5.** The same brief says Zen 5 gives each SMT thread its own decode pipe, which implies Zen 4 threads share one.
- **No counters on runners.** Runners return EPERM from `perf_event_open` ([runner-images#4974](https://github.com/actions/runner-images/issues/4974), a 2022 report), and Hyper-V guests have no PMU unless the host grants one ([Microsoft](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/manage/performance-monitoring-hardware)). IPC and cache-miss transfer cannot be measured directly.
- **No paid shortcut.** Larger runners are billed even for public repositories ([GitHub pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing)).

**What I infer.** The project's own data calibrate how strongly this workload responds to core speed. The 8573C is 1.159× slower than the 9V45, against a PassMark gap of 1.297×. That gives an elasticity of e ≈ 0.57, or 0.41 with the RunsOn medians, so the workload responds less than one-for-one to core speed.

Single-core g is then (3,782/4,145)^0.57 ≈ **0.95**. All-core clock derating and two-channel memory push the full-load band to about **0.95–1.10**. That band has no confidence interval: it rests on one calibration point.

The 7763 shows why kernel time matters. Core speed alone predicts about 10.7 ms for it, against 14.3 ms measured. The excess of about 3.6 ms is the same order as its 6 ms of kernel time, which suggests the fault path varies across VM types more than user code does. Splitting user and system time on every runner type is therefore part of the g measurement, and it ties g to the read-path work in the next section.

For h, a branchy, stall-heavy integer workload on Zen 4 plausibly sits at **1.15–1.30**. That is an inference to be replaced by the 9V74 measurement.

Transferring a 9V74 result to the AX102 needs a clock step: 3.7 GHz turbo to about 4.8 GHz all-core is 1.30×, raised to e ≈ 0.4–0.67, or **1.11–1.19× faster per core**. Two refinements cost nothing:
- **Cachegrind** at a simulated last-level cache of 32 MB against 96 MB bounds the V-Cache effect without a PMU. Chips and Cheese saw IPC gains of 4.9–9.75% in workloads whose L3 hit rate V-Cache raised.
- **A pre-sales question to Hetzner** about the DIMM layout, 4 × 32 GB or 2 × 64 GB, settles whether memory runs at the two-DIMM-per-channel speed.

## Two drives have the bandwidth; the page-cache path is unproven

**What 26A measured.** First-wave reads on the hottest owner need:

| Row | First-wave need | Headroom per miss at 6 GB/s |
|---|---|---|
| 50 q/s, 46+7 healthy | **4.83 GB/s** | 19.5 MB |
| 50 q/s, 46+8 with one host lost | 5.06 GB/s | 15.7 MB |
| 75 q/s, 46+9 | 5.70 GB/s | 3.4 MB |
| 100 q/s, 60+12 | 5.79 GB/s | 1.8 MB |

The headroom is what remains for repairs, evidence and E40 completions. Every row fails at 3 and 4.5 GB/s and fits at 7.5 GB/s. The unfixed sidecar raises the 50 q/s needs to 5.14 and 5.39 GB/s. Repair and evidence reads are unmeasured (26A).

The 2,906 MiB runner cap works out to 29.05 bytes per page. The capacity model gives 29.44 bytes per page at 46 hosts, so the 3.83 MB per request was measured at the fleet's own RAM share to within about 1.3% (my arithmetic). It is not a conservative figure that a host's larger page cache would shrink. The cost model also counts **3.84 TB of raw NVMe per AX102** ([cost_model.py](../cost_model.py)). That assumes no per-host mirroring. The reviewed AX102 below ran its two drives in RAID, and a mirrored layout would halve usable capacity.

**What the sources establish about the device.** A November 2025 review of an AX102 identified its two drives as **Micron 7450 PRO U.3 1.92 TB** ([WebP Cloud review](https://blog.webp.se/hetzner-ax102-review-enterprise-nvme-vs-consumer-ssd-fsync-en/)). At that capacity Micron rates 800K random-read IOPS and 6,800 MB/s sequential ([Micron product brief](https://www.mouser.com/datasheet/2/671/7450_nvme_ssd_product_brief-3498712.pdf)), with 80 µs read latency ([Lenovo Press](https://lenovopress.lenovo.com/lp1590.pdf)). Its QoS figures are specified up to queue depth 64 ([Micron](https://www.micron.com/products/storage/ssd/data-center-ssd/7450-ssd)). Hetzner itself names only a "Datacenter Edition", so the model should be checked with `nvme list` on delivery.

Two drives give about **1.6M IOPS, or 6.5 GB/s at 4 KiB**, and about 13.6 GB/s for large reads. At 4 KiB, the 4.83–5.79 GB/s target is 1.18–1.41M IOPS, 74–88% of the rating and above the QoS envelope. At 128 KiB it is about 37K–44K IOPS, which is easy.

**What the sources establish about the kernel path.** The papers agree on where mmap fails:
- **Crotty, Leis and Pavlo (2022).** mmap random reads tracked direct I/O until eviction began, "dropped to nearly zero for about five seconds", then ran at about half the speed of direct I/O ([Crotty et al.](https://cs.brown.edu/people/acrotty/pubs/p13-crotty.pdf)).
- **vmcache (2023).** Vanilla Linux reached 1.51M fault-and-evict operations per second with 128 threads, spending 79% of its time in TLB-shootdown code. io_uring with fixed buffers saturated a 1.58M-IOPS drive with three threads ([vmcache](https://ibr.cs.tu-bs.de/vss/Publications/2023/leis_23_sigmod.pdf)).
- **Zussman (2027 preprint).** The five-second stall disappears with MGLRU and on Linux 7.1. At steady state mmap runs within 20% of synchronous direct I/O, while deep-queue io_uring stays 3–4× faster ([Zussman preprint](https://talzussman.com/papers/mmap_cidr2027.pdf)). The same study measured 4 KB random mmap reads under memory pressure at about **2.6 GB/s on 24 Zen 4 cores with no device I/O at all**.
- **Haas and Leis.** Synchronous faults yield about 10K IOPS per thread at flash latency ([Haas & Leis](https://www.vldb.org/pvldb/vol16/p2090-haas.pdf)).
- **Lucene.** Lucene added madvise-based prefetch because it issued "at most one I/O operation at a time per search thread" ([Elastic](https://www.elastic.co/search-labs/blog/apache-lucene-10-release-highlights)).
- **Caching.** On SSDs, hit ratio is the wrong objective for posting caches when miss costs differ, and bytes saved is the right one ([Wang et al., TOIS 2014](https://www.cs.purdue.edu/homes/csjgwang/pubs/TOIS14_SSDWebCache.pdf)).

**What I infer.** The binding resource at 5 GB/s is page-cache turnover, not the drives. Even when readahead keeps I/O at 128 KiB, the cache inserts and evicts about **1.2M 4-KiB pages a second** unless large folios cut that count. That is the same order as vmcache's vanilla ceiling, measured on a different operation. The 7763 runner's 6 ms or so of kernel time per request is, I infer, largely this mechanism at about a twelfth of the host's read rate: 107 requests a second × 3.83 MB ≈ 0.4 GB/s, on 4 vCPUs instead of 32 threads. A runner therefore cannot show whether it scales linearly across 32 threads, and a $0 pass is necessary but not sufficient.

The headroom is also thinner than it looks:
- **Repairs.** At 40 repair contacts per query over 46 hosts, each host gets about 0.87 contacts per miss. If a repair reads at least as much as a Q+3 shard request, that is **≥ 3.3 MB per host per miss before hot-owner skew**. It fits the 19.5 MB at 50 q/s but exceeds the 3.4 MB and 1.8 MB at 75 and 100 q/s.
- **Evidence.** Under default readahead, 160 scattered evidence lookups could pull about 20 MB per query fleet-wide. Random advice cuts that to about 1 MB, so lever 1 belongs on the evidence store too.

The test is a trace, which transfers exactly, and CPU cost per GB for each read path, which transfers after clock scaling. The runner's disk, about 209 MB/s ([Depot](https://depot.dev/blog/uncovering-disk-io-bottlenecks-github-actions-ci)), is too slow to measure anything else.

## DL20 needs +.0088 more, so attribute E40's losses first

**What 26A measured.** On the 14-shard v1 layout, judged at depth 160:

| Set | R (routed) | N (with E40) | H (whole domain) | P (Q+4, one more range) | Q+3 judged at 320 |
|---|---|---|---|---|---|
| Dev MRR@10 | .3520 | .3605 | .3739 | .3558 | .3625 |
| DL19 nDCG@10 | .7129 | .7299 | .7435 | .7215 | .7193 |
| DL20 nDCG@10 | .6660 | .6780 | .6968 | .6692 | .6793 |

Recall@160 of known dev positives rose from .641 to .660, against .699 for H. Of the 191 new dev positives, **187 are also in H's 160**. E40 also exchanges pages: 205 dev queries gain and 212 lose.

The merged list certifies its first 18.3 positions on average, and 552 dev queries are certified to 160. A within-shard lexical graph, the previous round's top relevance proposal, failed. Only 8.2% of routed-out positives share a shard with a seed under 953-way placement, and the local pilot lost .0028. A same-terms version spanning all 14 shards gained +.0091, with an interval of [−.0067, +.0257] on 400 training queries, and 84% of its edges cross shards ([DECISION-REPORT-26A](../DECISION-REPORT-26A.md)).

**The target reframes the work.** The quality rule is an absolute gap of ≤ .01 to exhaustive search on all three sets. After E40 the gaps are **.0134 dev, .0136 DL19 and .0188 DL20**, so the gains still needed are +.0034, +.0036 and +.0088 (my arithmetic). The rule is stated in nDCG@10 for all three sets, while 26A reports dev as MRR@10, so the dev figure needs recomputing in nDCG.

DL20 binds, and with 54 queries its E40 interval already spans about .03. No lever can show +.0088 on DL20 alone with significance. The pass rule should rest on dev for statistical power, with DL19 and DL20 as non-inferiority checks or point-estimate targets. Astra should fix that before the next run.

**What the literature bounds.**
- **Routing.** In selective search on ClueWeb09-B and Gov2, even an oracle shard ranking given oracle cutoffs reached only **.818 and .832 overlap** with the exhaustive top 100 ([Mohammad et al., SIGIR 2018](https://dl.acm.org/doi/pdf/10.1145/3209978.3210005)). Better routing alone does not reach exhaustive search at a fixed budget.
- **Rank-safe range processing.** On a clustered index with range-wise upper bounds, visiting ranges in BoundSum order until the top-k is guaranteed was faster than ordinary document-at-a-time processing for MaxScore and WAND. The bounds added 11–27% to index size ([Mackenzie, Petri & Moffat](https://arxiv.org/abs/2104.08976)).
- **Graphs.** GAR at a fixed budget of 100, with a MonoT5 judge, gained only +.002 RR@10 on MS MARCO dev with a BM25 graph, which is not significant. It gained +.013 with a dense TCT graph ([MacAvaney et al., CIKM 2022](https://arxiv.org/abs/2208.08942)).
- **Per-query depth.** Supervised ranked-list truncation showed no clear advantage over well-chosen fixed depths ([Meng et al., SIGIR 2024](https://arxiv.org/html/2404.18185v1)). A 2026 preprint found that oracle per-query depths improve effectiveness by more than 7% while most standard query-performance predictors fail to find them ([Huo et al.](https://arxiv.org/abs/2611.05908)).

**What I infer.** The remaining positives sit in skipped ranges, because H minus R inside the routed domain is 0. E40 can drop one at four points:
- it is not among the top-4 champions of any query term in its range;
- it is a champion but not among its shard's 8 proposals;
- it is proposed but not among the 64 completions;
- it is completed and then displaced from the 160 or misjudged.

The current results can sort every missed H positive into these stages offline, on training queries only, with cached logits and no GPU. Only then is it clear which knob to sweep: more champions per range, more proposals per shard, or more completions. Every option keeps exactness, reuses the existing oracle, and has a known cost: sidecar bytes per page and repair-like contacts. This diagnosis is the cheapest test with the most decision value in this section. It ranks third overall, ahead of anything that needs new code paths.

Two diagnostics come next:
- **Oracle routing.** Rank each shard's ranges by how many of H's BM25 top 160 they hold, keep the Q+3 budget, and judge at 160. The result splits what is left into the part a router could fix and the part only a larger budget can fix.
- **Certification cost.** The router already stores per-range maxima for every long list (26A re-verified all 68,904), which are the BoundSum ingredients. With a global θ160 broadcast, counting the ranges that certification visits prices the only lever that reaches H by construction. With lost-host CPU headroom near 20% at best, I expect full certification to fail on cost and a margin-gated version to be the realistic form.

Variable depth with a mean of 160 is nearly free to simulate, because 26A cached logits for the routed top 320. The published priors are negative, though. It also raises the variance of judge service time, and in an M/G/k queue that inflates waiting time by (C² + 1)/2 ([M/G/k](https://en.wikipedia.org/wiki/M/G/k_queue)), so any gain has to be priced in GPU headroom.

A global lexical graph (GAR) remains the weakest prospect. Its literature effect with a lexical graph is small, and its 14-shard hint is not significant. It needs about 40 B/page of graph, cross-shard text fetches, and a second judge round on the latency path.

## The 253 ms judge miss needs milliseconds, not a GPU

**What 26A measured.** With one index host lost and 7 judges, **2 of 15 cells miss** the 250 ms judge-stage gate, at 253 and 254 ms. With 8 judges every named loss passes, as do 205 of 205 guard cells. That costs $26,998 a month against $26,697.

The judge speed sweep at 50 q/s with full transfer (a healthy index fleet, as I read 26A) needs 6 GPUs at 0.6–0.8× the device time, 7 at 0.9–1.0× and 8 at 1.1–1.2×. Without transfer it needs 8 GPUs already at 1.0× (26A).

E16 has already harvested the standard serving fixes on the laptop ([E16](../E16.md)):
- `torch.compile` was adopted, for +26.7% sustained throughput.
- CUDA graphs alone gained less than compile, compile's CUDA-graph mode was within noise of it, and sorted length buckets were not adopted.
- INT8 and TensorRT were not tried.
- E16 also found that moving decode and selection off the GPU worker to the coordinator removed one GPU at full transfer under its older rule.

**What the sources establish.**
- **Price.** Hetzner lists the GEX45 at **€214 a month excluding VAT, €0.3429 an hour, plus a €209 setup fee** ([Hetzner GPU matrix](https://www.hetzner.com/dedicated-rootserver/matrix-gpu/)). Its USD price feed shows $249 a month ([Hetzner price API](https://website-price-api.hetzner.com/api/v1/products/ROBOT_1768%2BROBOT_1266)).
- **Card.** The RTX PRO 4000 Blackwell SFF has 24 GB of GDDR7, 432 GB/s, a 70 W board limit, and FP8 and INT8 tensor support ([NVIDIA](https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4000-sff/); [TechPowerUp](https://www.techpowerup.com/gpu-specs/rtx-pro-4000-blackwell-sff.c4329)).
- **Software.** For small cross-encoders, PyTorch fp16 is now the best GPU default, and FlashAttention-2 ran 20–45% slower on short inputs ([sbert](https://sbert.net/docs/cross_encoder/usage/efficiency.html)).
- **Smaller models.** MiniLM-L4 loses 1.26 nDCG@10 points on DL19, more than the whole quality budget ([model card](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)).
- **Degradation and hedging.** Google's guidance favours "good enough" results under load, and hedged requests that add only a few percent of load against stragglers ([Dean & Barroso](https://cacm.acm.org/research/the-tail-at-scale/)). Hedging adds work, so it cannot replace lost capacity.
- **Queueing.** DNN inference has predictable service times ([Clockwork](https://www.usenix.org/conference/osdi20/presentation/gujarati)). Two-moment queue approximations can be badly wrong at high variability ([Gupta et al.](https://www.cs.cmu.edu/~harchol/Papers/QUESTA09.pdf)), so the project's simulator, not a formula, should decide.
- **Early exit.** A non-learned early exit gave up to 3.5× speedups with limited loss across four cross-encoders ([SEE, SIGIR 2025](https://dl.acm.org/doi/10.1145/3726302.3729962)). A 6-layer judge has fewer layers to skip, and on a batched GPU the saving needs surviving pairs re-packed between layers (my inference).

**The price discrepancy needs reconciling, not choosing.** Three explanations are commonly raised: VAT, currency, or a stale GEX44 price. My reading of the cost model fits none of them. It prices a GEX45 at the USD feed's **$249 plus $1.90 for an IPv4 address, × 1.20 contingency = $301.08** ([cost_model.py](../cost_model.py)). That would make the €214 and $301 figures the same list price, seen before and after contingency. 26A prints $301.26, which leaves $0.18 unexplained. The €209 setup fee is a one-off and is not in the monthly line. The owner should confirm two things: that the 20% contingency is meant to apply to a marginal failover GPU, and where the $0.18 comes from. Either way the eighth GPU is **about 1.1% of the bill**. Avoiding it matters less for the money than for showing that 46+7 holds through a failure.

**What I infer.** The miss is 1.2–1.6% over the gate. Cutting depth to 128 is 0.8× the device time, the factor at which 6 GPUs pass healthy, so 7 GPUs should hold with a host lost if depth drops whenever the oldest queued request ages past a threshold.

One rule covers both failures. A lost GPU at 7 billed leaves 6, which passes at 0.8×. In a healthy fleet the rule should almost never fire, so the cost is the nDCG difference between depths 128 and 160, paid only during degraded windows. Cached logits measure that difference for free.

Gentler rungs follow the same logic:
- trimming judge inputs from 192 to 176 tokens saves about 8%;
- INT8, whose accuracy can be checked with simulated quantization on the laptop, though its Blackwell speed cannot be measured at $0.

Three alternatives do not work:
- **CPU fallback.** At about 6 GFLOP per 256-token pair, a 160-pair query needs 0.3–1 s on a desktop CPU.
- **An hourly cold spare.** It pays a €209 setup fee per order and has unknown provisioning time.
- **Hedging.** It adds load to a pool that is already short.

The larger risk to the GPU count is not failover but the unmeasured Blackwell device time. Between full transfer and no transfer, the healthy 50 q/s row moves from 7 to 8 GPUs, and a degraded-depth rule protects against both.

## Ten $0 tests with pass and fail rules fixed in advance

Each test uses only free GitHub runners, the laptop's RTX 3050, or both. The thresholds are proposals for Astra to tighten and register before any result is read, in line with the project's practice.

| Lever | Hardware | Protocol | Pass | Fail or kill |
|---|---|---|---|---|
| 1. Sidecar advice | Runner, 104.9M shard, 2,906 MiB | e40-prod at Q+3 and Q, five alternating E/U pairs per arm. Arms: default advice, `Advice::Random` on the sidecar only, pread + `FADV_RANDOM`. Sidecar on its own direct-I/O loop device so its reads are counted separately. Log `uname -r`, read_ahead_kb, lru_gen state and `fincore` residency every 100 requests | Reads ratio ≤ 1.02 at Q+3, sidecar-device reads ≤ 0.03 MB/request, CPU ratio ≤ 1.025, nomination equal to the oracle on 2,000/2,000 | Reads > 1.03 with low sidecar-device reads means displacement, not readahead: move to the compact or resident sidecar. If residency decays and CPU rises above 1.03, switch to the pread arm |
| 2. SMT accounting and Zen 4 | Runner, re-dispatched until `model name` is EPYC 9V45, then again for 9V74 | 26A's pinned matrix (1 CPU, 2 siblings, 2 cores, 4 workers), hot and capped, 3 rotated repetitions, with per-thread user and system time and fault counts. Also a `perf stat -e instructions true` probe and a 100-request cachegrind run at a 32 MB and a 96 MB last-level cache. Re-run the C0 replay with the denominator registered in advance: 9V45 sibling-busy cost in place of 8.20 ms / 1.31 | Zen 4 h ≥ 1.20 and lost-host break-even g ≥ 1.30 under the consistent model: 46 hosts hold across the 0.95–1.15 g band | Zen 4 h < 1.15 or break-even < 1.20: carry 48 hosts in the conditional bill (48+7 is $27,431 healthy; add the eighth judge for failover unless test 5 passes) |
| 3. E40 loss attribution | Laptop, v1 14-shard, training 1,600 only | Assign every H positive that N misses to a stage: not a champion / champion not proposed / proposed not completed / completed then displaced. Sweep the dominant knob (champions 4 → 8, proposals 8 → 16, completions 64 → 128) with cached logits at depth 160 | One arm gives N′ − N ≥ +.003 on training with one-sided 95% lower bound > 0, at ≤ 1.5 B/page and ≤ 128 completions: register the held-out run | Best arm < +.0015, or over half the misses are displacement: stop knob work and go to lever 7 |
| 4. Read path | Runner with sudo; laptop for the offline replay | (a) Log every posting read (file, offset, length, kind) for 2,000 Q+3 requests and derive IOPS per GB/s under 4 KiB faults, 128 KiB readahead, whole extents and 64/128/256 KiB blocks. (b) On a brd or memory-backed null_blk device with 80 µs latency, data 3–10× the cgroup cap, measure user, system and kswapd CPU per GB for mmap default, mmap random, mmap + WILLNEED, pread O_DIRECT and io_uring O_DIRECT at queue depths 32–256 | Required IOPS at 6 GB/s ≤ 960K (60% of the two-drive rating), and mmap's kernel CPU per GB ≤ 1.5× io_uring's: keep mmap, labelled "necessary, not sufficient" | Either condition fails: register lever 9 before claiming 6 GB/s, and mark the 75 and 100 q/s rows disk-conditional |
| 5. Degraded judge depth | Laptop: cached logits plus the e38 replay | Cached logits give nDCG/MRR at depths 160, 144 and 128 for R and N on all three sets. Replay rule: judge 128 while the oldest queued request is older than a threshold set from the healthy p95. Optional arm: INT8 simulated quantization on the RTX 3050 | 46+7 passes 15/15 lost-host cells and 205/205 guard cells; the rule fires on < 1% of healthy requests; depth 128 applied to every query costs ≤ .003 dev | Any lost-host cell misses at 7: keep 46+8 |
| 6. Nomination CPU | Runner (9V45 or 8370C), e40-prod Q cells | Step 1: per-request timers and counters (records read, candidates beating the threshold, proposals, completions), with the user and system split. Step 2: resident 64-byte range-bound summary, u64 skipped-range mask, early stop at the eighth-best lower bound | CPU ratio at Q ≤ 1.04, with nomination equal to the oracle on 2,000/2,000 | If timed nomination explains < 50% of the +0.62 ms, the cost is in faults or the merge: test lever 1's resident variant at Q |
| 7. Oracle ranges and certification | Laptop v1; runner for cost | (a) Per query, rank ranges by their count of H's BM25 top 160, keep Q+3's budget, E40 on, judge at 160. (b) Count the ranges visited to certify the global θ160 from stored range maxima in BoundSum order | Oracle routing closes ≥ 50% of the remaining N − H gap: router features are worth work. Certification costs ≤ 1.05× Q+3 first-wave CPU on ≥ 90% of queries: register a certified mode | Oracle < 30% and certification > 1.25×: stop router and certification work |
| 8. Variable depth | Laptop, cached top-320 logits | Depth set by router margin, or by the gap between the 160th routed key and the best unjudged champion, with the mean fixed at 160, fitted on training | ≥ +.003 dev at mean depth 160 with one-sided lower bound > 0, and judge service-time SCV ≤ 0.25 | Gain < +.0015, or the SCV breaks the 7-GPU replay |
| 9. io_uring bodies | Runner plus test 4's trace | Run only if test 4 fails: O_DIRECT reads of whole needed spans with one batched submission per shard request, and a frequency-ranked block cache sized to the cgroup | ≥ 2× lower kernel CPU per GB, shard p99 ≤ 1.05×, digests identical | Smaller gain: keep mmap and price disk at the measured ceiling |
| 10. Global graph | Laptop v1, training only | k = 8 neighbours from E39's term selection over all 14 shards; GAR alternation in two waves of 80 on top of N | ≥ +.005 training over N with lower bound > 0, in ≤ 2 judge rounds | Otherwise drop it. Record fetches per query and bytes per page either way |

Three numbers stay unmeasurable at $0, and the directive should say so:
- the AX102's own g and h for this workload. A short session costs about €130, per 26A, most of it the €129 setup fee on a €259-a-month server ([Hetzner AX102](https://www.hetzner.com/dedicated-rootserver/ax102/));
- whether page-cache reclaim scales to 1.2M pages a second across 32 threads;
- the judge's device time on Blackwell, where FP8 cannot be emulated on the Ampere laptop card or a Turing T4.

## Conclusion

Three of the five open problems share one cause: the mmap page-fault path. Sidecar readahead, the kernel time that makes per-request CPU swing 1.7× across runner models, and the page-cache turnover behind the 6 GB/s assumption are the same kernel work at different scales. One read-path change can therefore pay three times. Random advice applied per region comes first, and an explicit I/O path follows only if the trace demands it. Measuring user and system time separately on every run turns g from a single opaque factor into a core-speed part, which benchmarks can bound, and a fault-path part, which the engine controls.

The cheapest experiments also change what the paid session would mean. If same-CPU accounting confirms model A and a Zen 4 runner shows h ≥ 1.20, the 46-host claim holds across the whole plausible g band. The €130 AX102 session then confirms the claim rather than deciding it. On relevance, the binding constraint is now statistical as much as algorithmic. DL20's remaining +.0088 is smaller than its own confidence interval, so the next directive has to say how the ≤ .01 target is judged on 54 queries before any lever can be said to have met it.
