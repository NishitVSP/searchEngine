
### A: E13g (index and store measured at 105M), judge 2,143
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $30,428 (46 + 9) | $48,085 (90 + 14) | 37.7 |
| A | cache 30% | $32,931 (52 + 10) | $53,826 (104 + 16) | 32.3 |
| A | SMT 1.15 | $32,630 (52 + 9) | $52,490 (102 + 14) | 37.7 |
| A | 90% usable RAM | $31,162 (48 + 9) | $48,085 (90 + 14) | 0.0 |
| A | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $48,085 (90 + 14) | 37.7 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $35,868 (60 + 10) | $58,965 (118 + 16) | 0.0 |
| B | nominal | $30,428 (46 + 9) | $35,604 (56 + 14) | 37.7 |
| B | cache 30% | $30,729 (46 + 10) | $39,143 (64 + 16) | 32.3 |
| B | SMT 1.15 | $30,428 (46 + 9) | $37,806 (62 + 14) | 37.7 |
| B | 90% usable RAM | $30,428 (46 + 9) | $35,604 (56 + 14) | 37.7 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $35,604 (56 + 14) | 37.7 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,729 (46 + 10) | $42,079 (72 + 16) | 32.3 |
conservative max q/s: A 0.0, B 32.3; nominal (both views) 37.7

### A': E13g, cost-model index (367.2), half-size shards
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $30,428 (46 + 9) | $48,085 (90 + 14) | 37.7 |
| A | cache 30% | $32,931 (52 + 10) | $53,826 (104 + 16) | 32.3 |
| A | SMT 1.15 | $32,630 (52 + 9) | $52,490 (102 + 14) | 37.7 |
| A | 90% usable RAM | $31,162 (48 + 9) | $48,085 (90 + 14) | 0.0 |
| A | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $48,085 (90 + 14) | 37.7 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $35,868 (60 + 10) | $58,965 (118 + 16) | 0.0 |
| B | nominal | $30,428 (46 + 9) | $35,604 (56 + 14) | 37.7 |
| B | cache 30% | $30,729 (46 + 10) | $39,143 (64 + 16) | 32.3 |
| B | SMT 1.15 | $30,428 (46 + 9) | $37,806 (62 + 14) | 37.7 |
| B | 90% usable RAM | $30,428 (46 + 9) | $35,604 (56 + 14) | 37.7 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $35,604 (56 + 14) | 37.7 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,729 (46 + 10) | $42,079 (72 + 16) | 32.3 |
conservative max q/s: A 0.0, B 32.3; nominal (both views) 37.7

### B: A + E16 judge (2,552 pairs/s, full transfer)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $30,127 (46 + 8) | $47,483 (90 + 12) | 47.8 |
| A | cache 30% | $32,329 (52 + 8) | $53,224 (104 + 14) | 41.0 |
| A | SMT 1.15 | $32,329 (52 + 8) | $51,888 (102 + 12) | 45.7 |
| A | 90% usable RAM | $30,861 (48 + 8) | $47,483 (90 + 12) | 28.1 |
| A | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $48,085 (90 + 14) | 38.5 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $35,868 (60 + 10) | $58,965 (118 + 16) | 0.0 |
| B | nominal | $30,127 (46 + 8) | $35,002 (56 + 12) | 47.8 |
| B | cache 30% | $30,127 (46 + 8) | $38,540 (64 + 14) | 41.0 |
| B | SMT 1.15 | $30,127 (46 + 8) | $37,204 (62 + 12) | 47.8 |
| B | 90% usable RAM | $30,127 (46 + 8) | $35,002 (56 + 12) | 47.8 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $35,604 (56 + 14) | 38.5 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,729 (46 + 10) | $42,079 (72 + 16) | 33.0 |
conservative max q/s: A 0.0, B 33.0; nominal (both views) 47.8

### C: A + E17 (first stage x0.717)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $30,428 (46 + 9) | $38,541 (64 + 14) | 37.7 |
| A | cache 30% | $30,729 (46 + 10) | $42,814 (74 + 16) | 32.3 |
| A | SMT 1.15 | $30,428 (46 + 9) | $42,211 (74 + 14) | 37.7 |
| A | 90% usable RAM | $31,162 (48 + 9) | $38,541 (64 + 14) | 0.0 |
| A | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $38,541 (64 + 14) | 37.7 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $31,463 (48 + 10) | $47,219 (86 + 16) | 0.0 |
| B | nominal | $30,428 (46 + 9) | $31,933 (46 + 14) | 37.7 |
| B | cache 30% | $30,729 (46 + 10) | $33,269 (48 + 16) | 32.3 |
| B | SMT 1.15 | $30,428 (46 + 9) | $32,667 (48 + 14) | 37.7 |
| B | 90% usable RAM | $30,428 (46 + 9) | $31,933 (46 + 14) | 37.7 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $31,933 (46 + 14) | 37.7 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,729 (46 + 10) | $35,472 (54 + 16) | 32.3 |
conservative max q/s: A 0.0, B 32.3; nominal (both views) 37.7

### D: A + E16 + E17 + E15 (x0.723)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $30,127 (46 + 8) | $37,939 (64 + 12) | 47.8 |
| A | cache 30% | $30,127 (46 + 8) | $42,946 (76 + 14) | 41.0 |
| A | SMT 1.15 | $30,127 (46 + 8) | $41,609 (74 + 12) | 47.8 |
| A | 90% usable RAM | $30,861 (48 + 8) | $37,939 (64 + 12) | 28.1 |
| A | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $38,541 (64 + 14) | 38.5 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $31,463 (48 + 10) | $47,219 (86 + 16) | 0.0 |
| B | nominal | $30,127 (46 + 8) | $31,331 (46 + 12) | 47.8 |
| B | cache 30% | $30,127 (46 + 8) | $32,667 (48 + 14) | 41.0 |
| B | SMT 1.15 | $30,127 (46 + 8) | $32,065 (48 + 12) | 47.8 |
| B | 90% usable RAM | $30,127 (46 + 8) | $31,331 (46 + 12) | 47.8 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $31,933 (46 + 14) | 38.5 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,729 (46 + 10) | $35,472 (54 + 16) | 33.0 |
conservative max q/s: A 0.0, B 33.0; nominal (both views) 47.8

### D': D with decode + selection on the coordinator (secondary queue reading)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $29,826 (46 + 7) | $37,637 (64 + 11) | 53.5 |
| A | cache 30% | $30,127 (46 + 8) | $42,645 (76 + 13) | 45.9 |
| A | SMT 1.15 | $29,826 (46 + 7) | $41,308 (74 + 11) | 53.5 |
| A | 90% usable RAM | $30,560 (48 + 7) | $37,637 (64 + 11) | 31.5 |
| A | judge at 2,143 (no E16 transfer) | $30,127 (46 + 8) | $38,240 (64 + 13) | 42.2 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $31,162 (48 + 9) | $46,918 (86 + 15) | 0.0 |
| B | nominal | $29,826 (46 + 7) | $31,030 (46 + 11) | 53.5 |
| B | cache 30% | $30,127 (46 + 8) | $32,366 (48 + 13) | 45.9 |
| B | SMT 1.15 | $29,826 (46 + 7) | $31,764 (48 + 11) | 53.5 |
| B | 90% usable RAM | $29,826 (46 + 7) | $31,030 (46 + 11) | 53.5 |
| B | judge at 2,143 (no E16 transfer) | $30,127 (46 + 8) | $31,632 (46 + 13) | 42.2 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $30,428 (46 + 9) | $35,171 (54 + 15) | 36.2 |
conservative max q/s: A 0.0, B 36.2; nominal (both views) 53.5
