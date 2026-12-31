# Target-host replication protocol (unexecuted)

**Status: a written protocol only.** Nothing in this file has been run. No server was requested, rented, accessed or
configured, and no money was spent. Running it needs a separate authorization from the owner, an operator who controls
the host, and a budget line; the 28H campaign stops before any of that.

## What it would decide

Every fleet figure in this repository depends on one input: the bytes the bottom storage layer reads per shard
request on a fully occupied index host. Three runners gave three answers: 3.597 MB (jobs 1–2, sum of reported cgroup
device reads), 7.22 MB (job 3, layers unknown) and 2.937–3.834 MB (job 4, calibrated leaf reads at 32 and 128 KiB
readahead, one VM serving one shard). The replication measures that input on the hardware class the bill assumes,
under the occupancy the fleet model assumes, and decides which of the scenarios in `docs/REVIEWER-100B.md` applies.

## Host and occupancy

- **Hardware class:** the priced index host (AX102 class: 16 cores, 128 GB RAM, 2 × 1.92 TB NVMe), shared by every
  shard copy it would hold in production. A VM, a container on a busy host or a different SSD model is a different
  experiment and must be labelled as such.
- **Occupancy:** the full lexical and evidence data of the largest per-host share in the row being tested, with the OS
  reserve the RAM audit names (10% unless the operator measures another):

| Fleet row | Index hosts | Lexical copies per host (⌈953 / (H/2)⌉) |
|---|---:|---:|
| 50 q/s and 58 q/s | 46 | 42 |
| 60 and 75 q/s | 48 | 40 |
| 65 and 80 q/s | 50 | 39 |
| 85 q/s | 52 | 37 |

- **Distinct indexes:** each copy must be its own shard (distinct postings, documents and evidence files). Identical
  hard-linked or reflinked files, or one shard replicated so that the copies share a page cache, are **invalid
  substitutes**: they hide exactly the cache pressure being measured. If fewer distinct shards exist than copies, the
  run must say so and is a lower bound on cache pressure, not a replication.
- **Query assignment:** per copy, the routed requests the C0 schedule would send it, drawn from the frozen request
  population; a warm population (repeats from the trace) and a fresh population (requests never seen by that copy),
  reported separately.
- **Background work:** concurrent repair (40 keyed contacts per miss) and evidence (160 documents per miss) reads at
  the rates of the row's upper tick, plus the evidence and log writes the service would do.

## Instrumentation (from 28F)

- Device topology of the filesystem holding the data (`findmnt -T`, `st_dev`, sysfs `slaves` walk), recorded once.
- Per cell: cgroup `io.stat` per device, `/proc/diskstats` sectors, `vmstat`, settled snapshots before the mark and
  after the server exits (two equal readings 250 ms apart, at most 5 s), outside the timed window.
- **Layer calibration** before any timed cell: a fresh 256 MiB incompressible file read three times with
  `dd iflag=direct,fullblock` and once by an mmap walk; legacy, top, leaf and guest bytes per read. Accounting is valid
  only if direct leaf reads are within ±5% of the file size and leaf/guest within 10%.
- Readahead state of the one device (`blockdev --getra`) and its BDI record at start and end.

## Arms and procedure

1. Native readahead (expected 128 KiB) and 32 KiB, paired in a Williams-balanced block order, **changed only by the
   operator** with written authority, on the one data device, restored and read back after every block and on any
   failure. No other kernel, scheduler, mount or firmware setting changes.
2. Per arm and population: bottom-layer MB per shard request (leaf and guest), I/O operations per request and their
   size distribution, device MB/s and IOPS at the offered load, process CPU per request, p50/p99 per request at four
   outstanding requests per copy and at the row's per-copy offered rate, queue depths.
3. The same replies as the unoptimized path (normalized reply digests, plus an independent rescore of one full
   capture per arm).
4. **Independent repetition** on a second host of the same class with a fresh build; the two hosts' results are
   reported separately and pooled only if they agree within the registered tolerance.

## Registered decision (to be frozen before the first timed cell)

- The fleet input is the worst per-arm cohort median leaf MB across both hosts and both populations.
- The 32 KiB setting is adopted only if, on both hosts, leaf MB and p99 are lower and replies identical.
- The applicable scenario row is the one whose input bounds the measured value; if the measured value exceeds every
  scenario, every advertised rate is withdrawn until re-modelled.
- Target throughput per host: the row's upper-tick MB/s from `runs/phase28h/e71-static.json` and the IOPS implied by
  the measured operation size; both are checked against the device's measured service curve, not its datasheet.

## Rollback

Every change is reverted by the operator at the end of each block (readahead to its recorded native value, read
back in both units), and the host is returned to its pre-test state; the data directory is deleted only by the
operator. A failed restore stops the run.
