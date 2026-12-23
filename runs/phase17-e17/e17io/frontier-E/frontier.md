
### E: A + E16 + E17 + E19 routing (x1.456)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $37,468 (66 + 8) | $62,166 (130 + 12) | 35.8 |
| A | cache 30% | $41,139 (76 + 8) | $70,844 (152 + 14) | 30.7 |
| A | SMT 1.15 | $40,405 (74 + 8) | $68,773 (148 + 12) | 31.4 |
| A | 90% usable RAM | $37,468 (66 + 8) | $62,166 (130 + 12) | 28.1 |
| A | judge at 2,143 (no E16 transfer) | $37,769 (66 + 9) | $62,768 (130 + 14) | 35.8 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $45,412 (86 + 10) | $78,787 (172 + 16) | 0.0 |
| B | nominal | $30,127 (46 + 8) | $43,077 (78 + 12) | 47.8 |
| B | cache 30% | $31,595 (50 + 8) | $48,084 (90 + 14) | 41.0 |
| B | SMT 1.15 | $30,861 (48 + 8) | $46,748 (88 + 12) | 47.8 |
| B | 90% usable RAM | $30,127 (46 + 8) | $43,077 (78 + 12) | 47.8 |
| B | judge at 2,143 (no E16 transfer) | $30,428 (46 + 9) | $43,679 (78 + 14) | 38.5 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $33,665 (54 + 10) | $53,826 (104 + 16) | 33.0 |
conservative max q/s: A 0.0, B 33.0; nominal (both views) 35.8

### E': E with decode + selection on the coordinator (secondary queue reading)
| View | Scenario | Bill at 50 q/s (servers + GPUs) | Bill at 100 q/s | Highest average q/s under $30k |
|---|---|---|---|---:|
| A | nominal | $37,167 (66 + 7) | $61,865 (130 + 11) | 35.8 |
| A | cache 30% | $41,139 (76 + 8) | $70,543 (152 + 13) | 30.7 |
| A | SMT 1.15 | $40,104 (74 + 7) | $68,472 (148 + 11) | 31.5 |
| A | 90% usable RAM | $37,167 (66 + 7) | $61,865 (130 + 11) | 31.5 |
| A | judge at 2,143 (no E16 transfer) | $37,468 (66 + 8) | $62,467 (130 + 13) | 35.8 |
| A | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $45,111 (86 + 9) | $78,486 (172 + 15) | 0.0 |
| B | nominal | $29,826 (46 + 7) | $42,776 (78 + 11) | 53.5 |
| B | cache 30% | $31,595 (50 + 8) | $47,783 (90 + 13) | 45.9 |
| B | SMT 1.15 | $30,560 (48 + 7) | $46,447 (88 + 11) | 48.6 |
| B | 90% usable RAM | $29,826 (46 + 7) | $42,776 (78 + 11) | 53.5 |
| B | judge at 2,143 (no E16 transfer) | $30,127 (46 + 8) | $43,378 (78 + 13) | 42.2 |
| B | combined (cache 30%, SMT 1.15, 90% RAM, 2,143) | $33,364 (54 + 9) | $53,525 (104 + 15) | 36.2 |
conservative max q/s: A 0.0, B 36.2; nominal (both views) 35.8
