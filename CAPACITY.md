# Capacity, tail latency and infrastructure audit (100B pages)

Companion to [SCALING.md](SCALING.md) and [COSTS.md](COSTS.md). Each number is labelled: measured (on real data and hardware), modelled (from measured per-unit terms), or assumed (no measurement).

## 1. Throughput equation and the binding resources

```
QPS_max = min over resources r of  capacity_r / (demand_r per miss × (1 − cache hit) × 2)      (2 = design peak)
```
It must also pass the frozen judge queue rule: bursty arrivals, one GPU down, p99 under 250 ms.

The discrete search over fleets is [python/capacity_frontier.py](python/capacity_frontier.py), giving [runs/phase16-e16/frontier.json](runs/phase16-e16/frontier.json). It applies:
- whole-shard placement;
- the RAM floor;
- compute and disk in both cost views;
- the queue rule.

Its results are in section 4.

## 2. Distributed first-stage tail latency

[python/tail_latency.py](python/tail_latency.py), giving [runs/phase16-e16/tail.json](runs/phase16-e16/tail.json). This is modelled from measured per-query shard times:
- 953 shards; 23 serving servers (one copy of each shard); about 41 shard searches per server on 16 cores × 1.31 SMT;
- per-query shard times drawn from the 20 real partitions' measured times, scaled to V7's 10.47 ms per 104.9M shard;
- the first stage ends with the slowest server.

| Scenario | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|
| A single shard (for reference) | 7.5 | | 48.4 |
| Independent shards | 21.2 | 78.0 | 128.7 |
| Correlated slowdown (lognormal σ 0.25 per query) | 21.1 | 84.7 | 142.6 |
| One server 3× slow | 60.1 | 225.1 | 382.4 |
| One server down (its shards on their other copies) | 21.7 | 78.7 | 131.3 |

**Reading:**
- A query's first stage takes the slowest of 23 servers. Its p99 (129 ms) is 2.7 times one shard's.
- A single slow server dominates the tail. Hedged requests to the second copy, which every shard has, are the standard fix. They are not modelled here.
- End to end, the first stage, evidence (p99 9 ms, E13h) and the judge add up. The judge alone is the frozen queue rule's 250 ms. The whole-query p99 at the design peak is therefore above 250 ms, and the earlier rule never bounded it.

## 3. Infrastructure audit (the cost model's lines at 100B pages, 50 q/s)

| Service | Requirement at 100B | Fleet | Support |
|---|---|---|---|
| Search index | 127.1 TB (2 copies, 635.46 B/page); 953 shards | 46 AX102 (storage-bound in view B; compute-bound in the frozen view A) | **measured**: bytes per page and CPU per shard at 104.9M (Stage 5, V7, E13h) |
| Page text + link text | (1,115 + 180) B/page × 2 copies | 2 SX135 + off-site B2 | measured: zstd with a dictionary on 1M FineWeb pages; link text E6b |
| URL frontier + seen-set | | 1 SX135 | **assumed** |
| Crawlers | 8,359 new pages/s × 1.225 fetches = 10,240 fetches/s; 4.12 Gbit/s | 11 AX42 | fetch overhead and bytes measured (Common Crawl, E6a); **0.4 Gbit/s sustained per crawler assumed** |
| Refresh schedule | 100B every 180 days + 5B head every 30 days | | counted additively: the head pages are part of the 100B, so this overcounts by about 4% (8,038 page/s if the base cycle skipped them). Conservative |
| Parsing | 1,661 pages per core-s | (in crawlers) | measured |
| Page encoder GPUs | 8,359 pages/s at 1,500 per GPU | 6 GEX45 | sized for FINAL's sketches. E13g stores tokens, not encodings, so this line may be unnecessary for E13g. **Kept** (frozen view) |
| Index builders | 8,359 pages/s at 12,000 per AX102 | 2 AX102 (+1 spare) | measured: build 7-13k pages/s per machine (Phase 2) |
| Link-text sort | 8,359 × 80 links/s at 1.38e8 per AX102 | 1 AX102 | measured (E6a) |
| Query routers + coordinator | 20 core-ms per query + 14.7 ms per miss (merge 2.41 + E13g decode/selection, process-level) | 3 AX102 | measured: Rust merge and selection (E13h) |
| Judge (MiniLM) | 160 pairs per miss | 6 GEX45 by the billing rule; **9** by the frozen queue rule at 50 q/s | laptop measured (1,601 / E16); **GEX45 speed projected** (× 4,000 / 2,987) |
| Navigational generative index | | 2 GEX45 | not part of E13g's measured path. **Kept** (frozen view) |
| Network | about 2.7 MB/s into the coordinator at peak with server-local merging; 1 Gbit/s ports | (included) | modelled. **Server-local merging required** (SCALING.md §3) |
| Temporary rebuild space | one 66 GB shard copy at a time on a serving server | (inside the 75% fill) | measured index: 79 GB of headroom on the fullest server fits one swap. The cost model's index estimate leaves none at 46 servers |
| Failure headroom | one index server lost | | CPU at 50% utilization, so its twin can carry its load. Re-replicating its 42 shard copies fits at 74.7% of raw disk |
| Monitoring, failover IPs | | $150 | **assumed** |
| Staging | | 1 AX102 | assumed |

**Unverified assumptions with the largest effect on the bill:**
1. the GEX45 judge speed;
2. sustained crawler bandwidth;
3. the cache hit rate (40%);
4. the SMT gain (1.31);
5. the 6 GB/s disk limit per server.

## 4. Maximum q/s under $30,000

See section 4 of the final report ([DECISION-REPORT.md](DECISION-REPORT.md)). Each search is regenerated by `python -B python/capacity_frontier.py [JUDGE_PAIRS_S]` in WSL (numpy).
