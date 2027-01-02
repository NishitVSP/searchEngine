# Target-host readiness checklist (28L; nothing ordered or provisioned)

[TARGET-HOST-REPLICATION.md](TARGET-HOST-REPLICATION.md) stays the protocol. This checklist records which of its
prerequisites exist today. **Status: not ready.** At most an exploratory single-host, single-copy pilot would be
possible. That would not be a replication.

## Occupancy that a genuine test must reproduce

953 logical shards sit in two replica banks; each host holds up to ⌈953 / (H/2)⌉ lexical copies. The counts below were
checked against `e49_capacity.placement(H)` (each shard's two owners).

| Fleet | Copies per host (placement min / max) | Distinct page slots on the busiest host | Index bytes on that host at 635.46 B/page |
|---|---:|---:|---:|
| 46 index hosts | 41 / 42 | 42 × 104,938,071 = 4,407,398,982 (≈ 4.407B) | ≈ 2.80 TB |
| 52 index hosts | 36 / 37 | 37 × 104,938,071 = 3,882,708,627 (≈ 3.883B) | ≈ 2.47 TB |

The copies must be **distinct full-size shards**. An index cloned, hard-linked or reflinked behind shared page-cache
pages does not qualify. A single shard's 20 input partitions are not 20 independent full-size indexes.

## Checklist

| Prerequisite | Needed | Have | Status |
|---|---|---|---|
| Distinct prepared full-size shards | 42 (46 hosts) or 37 (52 hosts), distinct data | 1 merged 104,938,071-page shard was built on free runners (28B/27B E13h lineage); whether its artifacts are retained is unknown | **missing 36–41+** |
| Byte inventory per copy (postings, sidecars, stores) | audited per shard | measured only for the one shard: 635.46 B/page per copy (CAPACITY.md) | partial |
| Build time and cost for the missing shards | measured | ≈ 20 free-runner jobs per shard in Phase 3; not budgeted for 36–41 more | **unknown** |
| Corpus for distinct shards | ≥ 3.9–4.4B distinct pages | the project used 100–105M pages | **missing** |
| Timed read workload with paced grants for each plan | the recorded S grant sequence for 50/D32, 50/A1, 70/D32 | the replay can emit it; E78 measured the issuer loop on a laptop | ready as a script, not as a host run |
| Separate leaf and guest CPU accounting | per host | method written (28F instrumentation) | unexecuted |
| Keyed repair (40 × .984 MB) and evidence (160 × .0033 MB) traffic | concurrent with first waves | modeled only | unexecuted |
| RAM reserve (10%) and cache state | per host | modeled; 28G one-VM result | unexecuted |
| Drive service curve under these bursts | measured on the target class | 6 GB/s is an assumption; only 4.5 GB/s was tested as a sensitivity | **unknown** |
| Two independent target-class hosts | 2 (same class, fresh builds) | 0 | **missing** |
| Complete price quote (setup, data preparation, transfer, days of rent) | before any order | none requested | **unknown; not requested** |
| Owner's authorization to spend | required | $0 budget in force | **absent** |

## What is possible without spending

- Regenerate the paced grant sequences and the E78 issuer-loop measurement on any machine (`python/e78_ack.py`).
- Re-run the coupled replay with different assumed device curves, as a sensitivity and not as evidence.
- Nothing available at $0 can measure a target host's sustained read rate with 37–42 distinct shard copies. That
  remains the missing input.

An exploratory pilot on one host with one shard copy could check the issuer and dispatch path on real NVMe. It cannot
measure cache pressure or occupancy. It would be labelled a pilot and would not decide the A1 margin.
