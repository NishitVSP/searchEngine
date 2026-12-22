Stage 5 at 104,938,071 FineWeb pages (unpruned, bisected, 8-bit impacts, hybrid codec, text + URL), 1,000 MS MARCO dev queries, medians of 5 interleaved repetitions. caps: 12% = 7121M, 5% = 2967M (12% and 5% of 593 B/page); warm-up and measured passes in one capped group.

| Config | ms, all in RAM | ms, 12% | ms, 5% | disk reads/query, none / 12% / 5% | model ms, 12% | model ms, 5% | q/s, 4 threads, 5% |
|---|---:|---:|---:|---|---:|---:|---:|
| base | 12.30 | 32.18 | 56.34 | 0.0 / 18.7 / 54.0 | 17.39 | 26.98 | 32.1 |
| W | 7.42 | 7.44 | 14.71 | 0.0 / 0.0 / 4.0 | 7.42 | 8.51 | 276.9 |
| FINAL | 7.96 | 7.95 | 50.48 | 0.0 / 0.0 / 49.2 | 7.96 | 21.34 | 38.8 |

Routing per shard-query (features from rstats-64.bin + router model): 0.020 / 0.018 / 0.028 ms (features, none / 12% / 5%) + 0.105 ms model (Python LightGBM).
Prefix gather, 160 records: 0.23 / 0.23 / 0.24 ms, 0.0 disk reads at 5%; coordinator merge 1.774 ms.

Model ms = time with all in RAM + extra disk reads x 0.272 ms (E3g local SSD). The model's base is 17.77 ms per query at this size (0.526 x 0.322 ns/page).

| Ratio | Value |
|---|---:|
| existing | 0.911 |
| rel_r12 | 0.434 |
| abs_r12 | 0.424 |
| rel_r5 | 0.320 |
| abs_r5 | 0.486 |

**Conservative ratio r* = 0.911** (limit 0.990). Coordinator charge per miss: 2.00 ms.
