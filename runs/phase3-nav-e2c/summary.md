## Phase 3: 21,088,155 pages in 4 of 4 shards

| Bytes/page | built | final | hybrid |
|---|---:|---:|---:|
| weighted mean | 406 | 328 | 295 |

| Layout | single shard p50 / p99 ms | fan-out p50 / p95 / p99 ms | recall vs exhaustive: merged / per shard / candidates | ties at 10th |
|---|---:|---:|---:|---:|
| base-dev | 0.84 / 14.78 | 0.92 / 7.76 / 15.57 | reference | 0.162 |
| final-dev | 0.75 / 14.81 | 0.83 / 7.66 / 15.94 | 0.743 / 0.770 / 0.944 | 0.411 |
| any-b8 | 0.29 / 3.69 | 0.35 / 2.15 / 4.12 | 0.212 / 0.203 / 0.220 | 0.371 |
| any-b16 | 0.43 / 6.05 | 0.51 / 3.39 / 6.97 | 0.378 / 0.371 / 0.408 | 0.379 |
| base-dev-adopted | 0.84 / 14.80 | 0.92 / 7.71 / 15.56 | reference | 0.162 |
| final-dev-adopted | 0.75 / 14.78 | 0.83 / 7.64 / 16.05 | 0.743 / 0.770 / 0.944 | 0.411 |
| base-dev-h2t1 | 1.18 / 16.15 | 1.63 / 9.39 / 17.44 | reference | 0.142 |
| final-dev-h2t1 | 1.03 / 16.71 | 1.39 / 9.05 / 18.02 | 0.792 / 0.798 / 0.972 | 0.368 |

| Navigation | domains | hit@1 | per shard hit@1 | MRR@10 |
|---|---:|---:|---:|---:|
| base-nav-top | 127 | 0.165 | 0.340 | 0.242 |
| base-nav-mid | 120 | 0.467 | 0.870 | 0.618 |
| base-nav-adopted-top | 127 | 1.000 | 1.000 | 1.000 |
| base-nav-adopted-mid | 120 | 1.000 | 1.000 | 1.000 |
| final-nav-top | 127 | 0.142 | 0.233 | 0.194 |
| final-nav-mid | 120 | 0.492 | 0.821 | 0.617 |
| final-nav-adopted-top | 127 | 0.992 | 1.000 | 0.996 |
| final-nav-adopted-mid | 120 | 1.000 | 1.000 | 1.000 |

| Shard | CPU | pages | B/page built → final | build s (pages/s) | bisection s | peak GB | final p50 / p99 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| shard-0 | AMD EPYC 7763 64-Core Processor | 5,284,054 | 405 → 327 | 631 (8,372) | 1,655 | 3.4 | 0.77 / 15.29 |
| shard-1 | AMD EPYC 7763 64-Core Processor | 5,277,910 | 406 → 327 | 607 (8,694) | 1,483 | 3.4 | 0.77 / 15.37 |
| shard-2 | AMD EPYC 7763 64-Core Processor | 5,262,151 | 407 → 329 | 615 (8,553) | 1,517 | 3.4 | 0.78 / 15.56 |
| shard-3 | AMD EPYC 9V74 80-Core Processor | 5,264,040 | 407 → 328 | 495 (10,625) | 1,363 | 3.4 | 0.68 / 13.12 |
