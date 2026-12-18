## Phase 3: 104,938,071 pages in 20 of 20 shards

| Bytes/page | built | final | hybrid |
|---|---:|---:|---:|
| weighted mean | 398 | 320 | 287 |

| Layout | single shard p50 / p99 ms | fan-out p50 / p95 / p99 ms | recall vs exhaustive: merged / per shard / candidates | ties at 10th |
|---|---:|---:|---:|---:|
| base-dev | 0.85 / 14.94 | 1.08 / 8.75 / 17.51 | reference | 0.057 |
| final-dev | 0.75 / 14.67 | 0.96 / 8.50 / 17.50 | 0.697 / 0.771 / 0.983 | 0.159 |
| any-b8 | 0.30 / 3.64 | 0.44 / 2.48 / 4.70 | 0.229 / 0.209 / 0.244 | 0.130 |
| any-b16 | 0.43 / 5.97 | 0.60 / 3.89 / 7.57 | 0.375 / 0.369 / 0.426 | 0.149 |

Navigation over the whole corpus (484 domains): base-nav hit@1 0.132 (per shard 0.462), MRR@10 0.190, final-nav hit@1 0.124 (per shard 0.348), MRR@10 0.173

| Shard | CPU | pages | B/page built → final | build s (pages/s) | bisection s | peak GB | final p50 / p99 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| shard-0 | Intel(R) Xeon(R) 6975P-C | 5,284,054 | 397 → 319 | 406 (13,003) | 1,016 | 3.3 | 0.68 / 13.40 |
| shard-1 | AMD EPYC 9V45 96-Core Processor | 5,277,910 | 397 → 319 | 362 (14,600) | 1,008 | 3.3 | 0.59 / 11.46 |
| shard-2 | Intel(R) Xeon(R) 6975P-C | 5,262,151 | 399 → 321 | 382 (13,786) | 1,030 | 3.4 | 0.70 / 13.56 |
| shard-3 | Intel(R) Xeon(R) 6975P-C | 5,264,040 | 398 → 320 | 390 (13,510) | 1,053 | 3.3 | 0.71 / 13.50 |
| shard-4 | INTEL(R) XEON(R) PLATINUM 8573C | 5,265,134 | 399 → 321 | 425 (12,391) | 1,126 | 3.3 | 0.85 / 16.41 |
| shard-5 | AMD EPYC 7763 64-Core Processor | 5,262,097 | 399 → 321 | 483 (10,898) | 1,481 | 3.4 | 0.81 / 15.35 |
| shard-6 | AMD EPYC 7763 64-Core Processor | 5,261,130 | 399 → 321 | 511 (10,296) | 1,600 | 3.3 | 0.81 / 15.72 |
| shard-7 | INTEL(R) XEON(R) PLATINUM 8573C | 5,252,080 | 399 → 321 | 433 (12,126) | 1,073 | 3.3 | 0.78 / 15.13 |
| shard-8 | AMD EPYC 7763 64-Core Processor | 5,245,081 | 399 → 321 | 512 (10,250) | 1,580 | 3.3 | 0.81 / 15.40 |
| shard-9 | AMD EPYC 9V74 80-Core Processor | 5,238,098 | 399 → 321 | 557 (9,398) | 1,285 | 3.3 | 0.71 / 12.88 |
| shard-10 | INTEL(R) XEON(R) PLATINUM 8573C | 5,254,280 | 398 → 320 | 459 (11,444) | 1,191 | 3.3 | 0.87 / 16.57 |
| shard-11 | Intel(R) Xeon(R) 6975P-C | 5,253,229 | 398 → 320 | 386 (13,603) | 1,017 | 3.3 | 0.68 / 13.37 |
| shard-12 | AMD EPYC 7763 64-Core Processor | 5,250,230 | 398 → 320 | 499 (10,514) | 1,440 | 3.3 | 0.79 / 15.02 |
| shard-13 | Intel(R) Xeon(R) 6973P-C | 5,245,266 | 398 → 320 | 414 (12,675) | 1,032 | 3.3 | 0.65 / 12.41 |
| shard-14 | AMD EPYC 7763 64-Core Processor | 5,237,220 | 399 → 320 | 484 (10,815) | 1,517 | 3.3 | 0.81 / 15.59 |
| shard-15 | AMD EPYC 9V74 80-Core Processor | 5,235,331 | 399 → 321 | 438 (11,951) | 1,247 | 3.3 | 0.75 / 13.58 |
| shard-16 | AMD EPYC 9V74 80-Core Processor | 5,210,097 | 399 → 320 | 465 (11,202) | 1,307 | 3.3 | 0.70 / 13.17 |
| shard-17 | AMD EPYC 7763 64-Core Processor | 5,208,032 | 399 → 320 | 513 (10,149) | 1,565 | 3.3 | 0.81 / 15.51 |
| shard-18 | AMD EPYC 7763 64-Core Processor | 5,212,318 | 398 → 320 | 469 (11,103) | 1,407 | 3.3 | 0.80 / 15.13 |
| shard-19 | AMD EPYC 7763 64-Core Processor | 5,220,293 | 398 → 319 | 461 (11,316) | 1,387 | 3.3 | 0.81 / 15.31 |
