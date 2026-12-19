## Phase 3: 40,000,000 pages in 1 of 1 shards

| Bytes/page | built | final | hybrid |
|---|---:|---:|---:|
| weighted mean | 390 | 309 | 276 |

| Layout | single shard p50 / p99 ms | fan-out p50 / p95 / p99 ms | recall vs exhaustive: merged / per shard / candidates | ties at 10th |
|---|---:|---:|---:|---:|
| base-dev | 5.94 / 94.81 | 5.94 / 44.57 / 94.81 | reference | 0.000 |
| final-dev | 2.23 / 54.76 | 2.23 / 26.22 / 54.76 | 0.711 / 0.711 / 0.711 | 0.000 |
| any-b8 | 0.92 / 13.65 | 0.92 / 6.44 / 13.65 | 0.173 / 0.173 / 0.173 | 0.000 |
| any-b16 | 1.31 / 21.09 | 1.31 / 10.04 / 21.09 | 0.303 / 0.303 / 0.303 | 0.000 |
| base-dev-adopted | 5.94 / 90.30 | 5.94 / 44.73 / 90.30 | reference | 0.000 |
| final-dev-adopted | 2.24 / 54.98 | 2.24 / 26.36 / 54.98 | 0.712 / 0.712 / 0.712 | 0.000 |

| Navigation | domains | hit@1 | per shard hit@1 | MRR@10 |
|---|---:|---:|---:|---:|
| base-nav-top | 227 | 0.286 | 0.286 | 0.357 |
| base-nav-mid | 199 | 0.714 | 0.714 | 0.795 |
| base-nav-adopted-top | 227 | 0.978 | 0.978 | 0.988 |
| base-nav-adopted-mid | 199 | 0.995 | 0.995 | 0.997 |
| final-nav-top | 227 | 0.159 | 0.159 | 0.214 |
| final-nav-mid | 199 | 0.593 | 0.593 | 0.690 |
| final-nav-adopted-top | 227 | 0.978 | 0.978 | 0.988 |
| final-nav-adopted-mid | 199 | 0.990 | 0.990 | 0.995 |

| Shard | CPU | pages | B/page built → final | build s (pages/s) | bisection s | peak GB | final p50 / p99 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| shard-0 | 12th Gen Intel(R) Core(TM) i5-12450H | 40,000,000 | 390 → 309 | 18,289 (2,187) | 19,651 | 7.1 | 2.23 / 54.73 |
