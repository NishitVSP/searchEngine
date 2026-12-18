## Phase 3: 104,938,071 pages in 20 of 20 shards

| Bytes/page | built | final | hybrid |
|---|---:|---:|---:|
| weighted mean | 407 | 329 | 296 |

| Layout | single shard p50 / p99 ms | fan-out p50 / p95 / p99 ms | recall vs exhaustive: merged / per shard / candidates | ties at 10th |
|---|---:|---:|---:|---:|
| base-dev | 1.13 / 15.12 | 2.23 / 11.17 / 19.60 | reference | 0.038 |
| final-dev | 0.96 / 15.09 | 1.86 / 10.18 / 19.54 | 0.784 / 0.797 / 0.997 | 0.122 |
| any-b8 | 0.31 / 3.07 | 0.53 / 2.39 / 4.18 | 0.423 / 0.233 / 0.457 | 0.107 |
| any-b16 | 0.47 / 5.13 | 0.82 / 3.75 / 6.86 | 0.540 / 0.385 / 0.602 | 0.106 |

| Navigation | domains | hit@1 | per shard hit@1 | MRR@10 |
|---|---:|---:|---:|---:|
| base-nav-top | 484 | 0.837 | 0.980 | 0.901 |
| base-nav-mid | 452 | 0.938 | 0.992 | 0.966 |
| base-nav-h1-top | 484 | 0.845 | 0.980 | 0.908 |
| base-nav-h1-mid | 452 | 0.940 | 0.992 | 0.966 |
| base-nav-h2-top | 484 | 0.845 | 0.980 | 0.908 |
| base-nav-h2-mid | 452 | 0.940 | 0.992 | 0.966 |
| base-nav-h2s1-top | 484 | 0.843 | 0.980 | 0.906 |
| base-nav-h2s1-mid | 452 | 0.945 | 0.992 | 0.968 |
| base-nav-h2t1c-top | 484 | 0.837 | 0.980 | 0.901 |
| base-nav-h2t1c-mid | 452 | 0.934 | 0.992 | 0.964 |
| base-nav-h3-top | 484 | 0.845 | 0.980 | 0.908 |
| base-nav-h3-mid | 452 | 0.940 | 0.992 | 0.966 |
| base-nav-off-top | 484 | 0.132 | 0.462 | 0.190 |
| base-nav-off-mid | 452 | 0.308 | 0.876 | 0.413 |
| base-nav-t1-top | 484 | 0.715 | 0.925 | 0.790 |
| base-nav-t1-mid | 452 | 0.923 | 0.984 | 0.947 |
| final-nav-top | 484 | 0.851 | 0.984 | 0.911 |
| final-nav-mid | 452 | 0.947 | 0.994 | 0.971 |
| final-nav-h1-top | 484 | 0.837 | 0.984 | 0.906 |
| final-nav-h1-mid | 452 | 0.947 | 0.994 | 0.970 |
| final-nav-h2-top | 484 | 0.837 | 0.984 | 0.906 |
| final-nav-h2-mid | 452 | 0.947 | 0.994 | 0.970 |
| final-nav-h2s1-top | 484 | 0.835 | 0.984 | 0.905 |
| final-nav-h2s1-mid | 452 | 0.940 | 0.994 | 0.967 |
| final-nav-h2t1c-top | 484 | 0.851 | 0.984 | 0.911 |
| final-nav-h2t1c-mid | 452 | 0.942 | 0.994 | 0.968 |
| final-nav-h3-top | 484 | 0.837 | 0.984 | 0.906 |
| final-nav-h3-mid | 452 | 0.947 | 0.994 | 0.970 |
| final-nav-off-top | 484 | 0.124 | 0.348 | 0.173 |
| final-nav-off-mid | 452 | 0.308 | 0.807 | 0.404 |
| final-nav-t1-top | 484 | 0.717 | 0.912 | 0.795 |
| final-nav-t1-mid | 452 | 0.927 | 0.984 | 0.949 |

| Shard | CPU | pages | B/page built → final | build s (pages/s) | bisection s | peak GB | final p50 / p99 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| shard-0 | Intel(R) Xeon(R) 6975P-C | 5,284,054 | 405 → 327 | 477 (11,067) | 1,089 | 3.4 | 0.88 / 14.60 |
| shard-1 | AMD EPYC 7763 64-Core Processor | 5,277,910 | 406 → 327 | 602 (8,773) | 1,557 | 3.4 | 1.11 / 17.13 |
| shard-2 | INTEL(R) XEON(R) PLATINUM 8573C | 5,262,151 | 407 → 329 | 583 (9,029) | 1,429 | 3.4 | 1.15 / 18.94 |
| shard-3 | AMD EPYC 9V74 80-Core Processor | 5,264,040 | 407 → 329 | 513 (10,266) | 1,421 | 3.4 | 0.93 / 14.74 |
| shard-4 | AMD EPYC 9V74 80-Core Processor | 5,265,134 | 407 → 329 | 561 (9,377) | 1,521 | 3.4 | 0.95 / 14.69 |
| shard-5 | AMD EPYC 9V45 96-Core Processor | 5,262,097 | 407 → 329 | 435 (12,085) | 1,074 | 3.4 | 0.78 / 11.73 |
| shard-6 | AMD EPYC 7763 64-Core Processor | 5,261,130 | 407 → 329 | 606 (8,677) | 1,528 | 3.4 | 1.10 / 16.89 |
| shard-7 | AMD EPYC 9V45 96-Core Processor | 5,252,080 | 408 → 330 | 421 (12,467) | 1,141 | 3.5 | 0.75 / 11.83 |
| shard-8 | Intel(R) Xeon(R) 6975P-C | 5,245,081 | 408 → 329 | 462 (11,360) | 1,092 | 3.4 | 0.89 / 13.99 |
| shard-9 | INTEL(R) XEON(R) PLATINUM 8573C | 5,238,098 | 408 → 330 | 580 (9,035) | 1,428 | 3.3 | 1.40 / 18.04 |
| shard-10 | AMD EPYC 9V74 80-Core Processor | 5,254,280 | 407 → 329 | 536 (9,795) | 1,428 | 3.4 | 0.95 / 14.52 |
| shard-11 | AMD EPYC 9V74 80-Core Processor | 5,253,229 | 407 → 328 | 536 (9,810) | 1,387 | 3.4 | 0.92 / 14.34 |
| shard-12 | AMD EPYC 9V45 96-Core Processor | 5,250,230 | 407 → 329 | 472 (11,117) | 1,140 | 3.4 | 0.80 / 11.88 |
| shard-13 | AMD EPYC 9V74 80-Core Processor | 5,245,266 | 407 → 329 | 504 (10,401) | 1,296 | 3.4 | 0.90 / 13.97 |
| shard-14 | Intel(R) Xeon(R) 6975P-C | 5,237,220 | 407 → 329 | 502 (10,426) | 1,115 | 3.4 | 0.90 / 14.33 |
| shard-15 | INTEL(R) XEON(R) PLATINUM 8573C | 5,235,331 | 407 → 329 | 530 (9,886) | 1,193 | 3.4 | 1.13 / 17.31 |
| shard-16 | AMD EPYC 9V74 80-Core Processor | 5,210,097 | 408 → 329 | 512 (10,175) | 1,362 | 3.4 | 0.91 / 14.19 |
| shard-17 | AMD EPYC 9V45 96-Core Processor | 5,208,032 | 408 → 329 | 447 (11,645) | 1,015 | 3.4 | 0.75 / 11.70 |
| shard-18 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 5,212,318 | 407 → 328 | 658 (7,917) | 1,848 | 3.4 | 1.25 / 17.39 |
| shard-19 | AMD EPYC 9V74 80-Core Processor | 5,220,293 | 407 → 328 | 517 (10,096) | 1,289 | 3.4 | 1.02 / 14.28 |
