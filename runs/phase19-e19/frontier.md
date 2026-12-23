
### E: A + E16 + E17 + E19 routing (x1.028)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $30,127 (46 + 8) | $48,217 (92 + 12) | 47.8 |
| A | cache 30% | $33,063 (54 + 8) | $53,958 (106 + 14) | 41.0 |
| A | SMT 1.15 | $32,329 (52 + 8) | $52,622 (104 + 12) | 44.5 |
| A | 90% usable RAM | $30,861 (48 + 8) | $48,217 (92 + 12) | 28.1 |
| A | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $48,819 (92 + 14) | 38.5 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $36,602 (62 + 10) | $60,433 (122 + 16) | 0.0 |
| B | nominal | $30,127 (46 + 8) | $35,736 (58 + 12) | 47.8 |
| B | cache 30% | $30,127 (46 + 8) | $39,275 (66 + 14) | 41.0 |
| B | SMT 1.15 | $30,127 (46 + 8) | $37,938 (64 + 12) | 47.8 |
| B | 90% usable RAM | $30,127 (46 + 8) | $35,736 (58 + 12) | 47.8 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $36,338 (58 + 14) | 38.5 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,729 (46 + 10) | $42,813 (74 + 16) | 33.0 |
conservative max q/s: A 0.0, B 33.0; nominal (both views) 47.8

### E': E with decode + selection on the coordinator (secondary queue reading)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $29,826 (46 + 7) | $47,916 (92 + 11) | 50.7 |
| A | cache 30% | $33,063 (54 + 8) | $53,657 (106 + 13) | 43.4 |
| A | SMT 1.15 | $32,028 (52 + 7) | $52,321 (104 + 11) | 44.5 |
| A | 90% usable RAM | $30,560 (48 + 7) | $47,916 (92 + 11) | 31.5 |
| A | judge at 2,143 (no E16 transfer) | $30,127 (46 + 8) | $48,518 (92 + 13) | 42.2 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $36,301 (62 + 9) | $60,132 (122 + 15) | 0.0 |
| B | nominal | $29,826 (46 + 7) | $35,435 (58 + 11) | 53.5 |
| B | cache 30% | $30,127 (46 + 8) | $38,974 (66 + 13) | 45.9 |
| B | SMT 1.15 | $29,826 (46 + 7) | $37,637 (64 + 11) | 53.5 |
| B | 90% usable RAM | $29,826 (46 + 7) | $35,435 (58 + 11) | 53.5 |
| B | judge at 2,143 (no E16 transfer) | $30,127 (46 + 8) | $36,037 (58 + 13) | 42.2 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,428 (46 + 9) | $42,512 (74 + 15) | 36.2 |
conservative max q/s: A 0.0, B 36.2; nominal (both views) 50.7
