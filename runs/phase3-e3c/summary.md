## E3c: one shard vs joined indexes (MS MARCO dev questions)

| Index | Pages | Bytes/page | Mean ms | p99 ms | ns per page | Pages scored per query |
|---|---:|---:|---:|---:|---:|---:|
| s1 | 5,284,054 | 318.8 | 1.93 | 15.4 | 0.3658 | 82,034 |
| m4 | 21,088,155 | 311.9 | 5.37 | 45.3 | 0.2549 | 240,630 |
| m10 | 52,611,775 | 308.9 | 11.06 | 97.0 | 0.2102 | 518,936 |
| m20 | 104,938,071 | 306.3 | 21.47 | 181.6 | 0.2046 | 952,488 |

Latency exponent (fit over all points): 0.797; first to last: 0.806; time per page, last vs first: 0.559x
