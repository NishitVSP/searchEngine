## Phase 3: 104,938,071 pages in 20 of 20 shards

| Bytes/page | built | final | hybrid |
|---|---:|---:|---:|
| weighted mean | 407 | 329 | 296 |

| Layout | single shard p50 / p99 ms | fan-out p50 / p95 / p99 ms | recall vs exhaustive: merged / per shard / candidates | ties at 10th |
|---|---:|---:|---:|---:|
| base-dev | 1.11 / 15.11 | 2.19 / 10.87 / 19.47 | reference | 0.034 |
| final-dev | 0.94 / 15.02 | 1.81 / 9.93 / 19.22 | 0.792 / 0.798 / 0.997 | 0.112 |
| any-b8 | 0.31 / 3.04 | 0.52 / 2.32 / 4.19 | 0.429 / 0.233 / 0.458 | 0.098 |
| any-b16 | 0.47 / 5.11 | 0.80 / 3.63 / 6.77 | 0.550 / 0.385 / 0.608 | 0.103 |

| Navigation | domains | hit@1 | per shard hit@1 | MRR@10 |
|---|---:|---:|---:|---:|
| base-nav-top | 484 | 0.977 | 0.999 | 0.985 |
| base-nav-mid | 452 | 0.969 | 0.996 | 0.984 |
| base-nav-h1-top | 484 | 0.979 | 0.999 | 0.986 |
| base-nav-h1-mid | 452 | 0.969 | 0.996 | 0.984 |
| base-nav-h2-top | 484 | 0.979 | 0.999 | 0.986 |
| base-nav-h2-mid | 452 | 0.969 | 0.996 | 0.984 |
| base-nav-h2s1-top | 484 | 0.977 | 0.999 | 0.985 |
| base-nav-h2s1-mid | 452 | 0.969 | 0.996 | 0.983 |
| base-nav-h2t1c-top | 484 | 0.977 | 0.999 | 0.985 |
| base-nav-h2t1c-mid | 452 | 0.967 | 0.996 | 0.983 |
| base-nav-h3-top | 484 | 0.979 | 0.999 | 0.986 |
| base-nav-h3-mid | 452 | 0.969 | 0.996 | 0.984 |
| base-nav-off-top | 484 | 0.132 | 0.462 | 0.190 |
| base-nav-off-mid | 452 | 0.308 | 0.876 | 0.413 |
| base-nav-t1-top | 484 | 0.963 | 0.995 | 0.976 |
| base-nav-t1-mid | 452 | 0.960 | 0.990 | 0.974 |
| final-nav-top | 484 | 0.973 | 0.999 | 0.983 |
| final-nav-mid | 452 | 0.973 | 0.998 | 0.986 |
| final-nav-h1-top | 484 | 0.971 | 0.999 | 0.982 |
| final-nav-h1-mid | 452 | 0.971 | 0.998 | 0.985 |
| final-nav-h2-top | 484 | 0.971 | 0.999 | 0.982 |
| final-nav-h2-mid | 452 | 0.971 | 0.998 | 0.985 |
| final-nav-h2s1-top | 484 | 0.973 | 0.999 | 0.983 |
| final-nav-h2s1-mid | 452 | 0.971 | 0.998 | 0.984 |
| final-nav-h2t1c-top | 484 | 0.973 | 0.999 | 0.983 |
| final-nav-h2t1c-mid | 452 | 0.971 | 0.998 | 0.985 |
| final-nav-h3-top | 484 | 0.971 | 0.999 | 0.982 |
| final-nav-h3-mid | 452 | 0.971 | 0.998 | 0.985 |
| final-nav-off-top | 484 | 0.124 | 0.348 | 0.173 |
| final-nav-off-mid | 452 | 0.308 | 0.807 | 0.404 |
| final-nav-t1-top | 484 | 0.963 | 0.995 | 0.976 |
| final-nav-t1-mid | 452 | 0.962 | 0.992 | 0.975 |

| Shard | CPU | pages | B/page built → final | build s (pages/s) | bisection s | peak GB | final p50 / p99 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| shard-0 | INTEL(R) XEON(R) PLATINUM 8573C | 5,284,054 | 405 → 327 | 569 (9,292) | 1,297 | 3.4 | 1.13 / 18.35 |
| shard-1 | AMD EPYC 9V74 80-Core Processor | 5,277,910 | 406 → 327 | 488 (10,809) | 1,306 | 3.4 | 0.97 / 14.77 |
| shard-2 | AMD EPYC 9V74 80-Core Processor | 5,262,151 | 407 → 329 | 553 (9,510) | 1,438 | 3.4 | 0.92 / 14.58 |
| shard-3 | AMD EPYC 7763 64-Core Processor | 5,264,040 | 407 → 328 | 618 (8,523) | 1,639 | 3.4 | 1.06 / 17.07 |
| shard-4 | AMD EPYC 9V45 96-Core Processor | 5,265,134 | 407 → 329 | 423 (12,445) | 961 | 3.4 | 0.72 / 11.42 |
| shard-5 | AMD EPYC 7763 64-Core Processor | 5,262,097 | 407 → 329 | 606 (8,678) | 1,484 | 3.4 | 1.07 / 16.78 |
| shard-6 | Intel(R) Xeon(R) 6975P-C | 5,261,130 | 407 → 329 | 456 (11,546) | 1,071 | 3.4 | 0.91 / 14.08 |
| shard-7 | Intel(R) Xeon(R) 6975P-C | 5,252,080 | 408 → 329 | 451 (11,652) | 1,054 | 3.4 | 0.89 / 14.66 |
| shard-8 | AMD EPYC 9V45 96-Core Processor | 5,245,081 | 408 → 329 | 393 (13,340) | 894 | 3.4 | 0.71 / 11.05 |
| shard-9 | INTEL(R) XEON(R) PLATINUM 8573C | 5,238,098 | 408 → 330 | 563 (9,297) | 1,272 | 3.3 | 1.35 / 17.53 |
| shard-10 | Intel(R) Xeon(R) 6975P-C | 5,254,280 | 407 → 329 | 412 (12,761) | 979 | 3.4 | 0.87 / 14.02 |
| shard-11 | AMD EPYC 9V45 96-Core Processor | 5,253,229 | 407 → 328 | 449 (11,701) | 1,148 | 3.4 | 0.77 / 11.87 |
| shard-12 | Intel(R) Xeon(R) 6975P-C | 5,250,230 | 407 → 328 | 441 (11,908) | 1,065 | 3.4 | 0.91 / 13.87 |
| shard-13 | AMD EPYC 7763 64-Core Processor | 5,245,266 | 407 → 329 | 605 (8,674) | 1,743 | 3.4 | 1.03 / 15.99 |
| shard-14 | Intel(R) Xeon(R) 6975P-C | 5,237,220 | 407 → 329 | 472 (11,087) | 991 | 3.4 | 0.89 / 14.20 |
| shard-15 | Intel(R) Xeon(R) 6975P-C | 5,235,331 | 407 → 329 | 425 (12,315) | 1,020 | 3.4 | 0.89 / 13.89 |
| shard-16 | AMD EPYC 7763 64-Core Processor | 5,210,097 | 408 → 329 | 595 (8,757) | 1,427 | 3.4 | 1.03 / 16.51 |
| shard-17 | AMD EPYC 7763 64-Core Processor | 5,208,032 | 408 → 329 | 649 (8,020) | 1,565 | 3.4 | 1.06 / 16.69 |
| shard-18 | AMD EPYC 9V45 96-Core Processor | 5,212,318 | 407 → 328 | 382 (13,652) | 887 | 3.5 | 0.77 / 10.61 |
| shard-19 | AMD EPYC 7763 64-Core Processor | 5,220,293 | 407 → 328 | 607 (8,599) | 1,495 | 3.4 | 1.18 / 16.54 |
