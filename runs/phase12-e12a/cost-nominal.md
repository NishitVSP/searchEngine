Compressed W192: 237.7 B/page; W at 8.51 model ms + 0.126 routing per shard (C); A = 0.911 x frozen reference.

| Scenario | A: $/month | A: servers, GPUs | C: $/month | C: servers, GPUs | under $30k? (A / C) |
|---|---:|---|---:|---|---|
| Nominal: 6 judge GPUs at 2,254 pairs/s (cost model's count) | 29,525 | 46 AX102, 6 | 29,525 | 46 AX102, 6 | yes / yes |
| 7 judge GPUs (conservative) | 29,826 | 46 AX102, 7 | 29,826 | 46 AX102, 7 | yes / yes |
| 8 judge GPUs | 30,127 | 46 AX102, 8 | 30,127 | 46 AX102, 8 | **no** / **no** |
| Judge at 1,683 pairs/s (laptop measured) | 29,826 | 46 AX102, 7 | 29,826 | 46 AX102, 7 | yes / yes |
| 95% of RAM usable (OS and services) | 30,993 | 50 AX102, 6 | 30,993 | 50 AX102, 6 | **no** / **no** |
| 90% of RAM usable | 31,727 | 52 AX102, 6 | 31,727 | 52 AX102, 6 | **no** / **no** |
| SMT gain 1.15 (not 1.31) | 31,727 | 52 AX102, 6 | 29,525 | 46 AX102, 6 | **no** / yes |
| Result cache 30% (not 40%) | 31,727 | 52 AX102, 6 | 29,525 | 46 AX102, 6 | **no** / yes |
| Coordinator 10x (20 ms per miss) | 29,525 | 46 AX102, 6 | 29,525 | 46 AX102, 6 | yes / yes |
| Cold prefix gather: + 160 reads x 0.272 ms per miss | 29,525 | 46 AX102, 6 | 29,525 | 46 AX102, 6 | yes / yes |
| Index builders at half speed (6,000 pages/s) | 29,525 | 46 AX102, 6 | 29,525 | 46 AX102, 6 | yes / yes |
| 100 q/s, nominal | 46,880 | 90 AX102, 10 | 31,463 | 48 AX102, 10 | **no** / **no** |
