| Profile | Architecture | Scenario | q/s | View A | View B | Same fleet, both views | $ per million queries (both) | Binding (view A) |
|---|---|---|---:|---:|---:|---:|---:|---|
| legacy | m16 | nominal | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | nominal | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | nominal | 75 | $38,503.59 (68+9) | $38,503.16 (68+9) | **$38,503.59** (68+9) | $198.06 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | nominal | 100 | $47,482.59 (90+12) | $47,482.24 (90+12) | **$47,482.59** (90+12) | $183.19 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | nominal | 150 | $65,572.59 (136+16) | $65,572.24 (136+16) | **$65,572.59** (136+16) | $168.65 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 0% | 50 | $41,741.31 (76+10) | $41,741.16 (76+10) | **$41,741.31** (76+10) | $322.08 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 0% | 75 | $55,859.43 (112+13) | $55,859.16 (112+13) | **$55,859.43** (112+13) | $287.34 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 20% | 50 | $35,566.95 (60+9) | $35,567.16 (60+9) | **$35,567.16** (60+9) | $274.44 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 20% | 75 | $47,482.59 (90+12) | $47,482.24 (90+12) | **$47,482.59** (90+12) | $244.25 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 20% | 100 | $59,097.15 (120+14) | $59,097.16 (120+14) | **$59,097.16** (120+14) | $228.00 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 30% | 50 | $33,063.39 (54+8) | $33,063.16 (54+8) | **$33,063.39** (54+8) | $255.12 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 30% | 75 | $43,209.63 (80+10) | $43,209.16 (80+10) | **$43,209.63** (80+10) | $222.27 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 30% | 100 | $53,656.95 (106+13) | $53,657.24 (106+13) | **$53,657.24** (106+13) | $207.01 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 50% | 75 | $33,797.55 (56+8) | $33,797.16 (56+8) | **$33,797.55** (56+8) | $173.86 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 50% | 100 | $41,741.31 (76+10) | $41,741.16 (76+10) | **$41,741.31** (76+10) | $161.04 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | cache 50% | 150 | $55,859.43 (112+13) | $55,859.16 (112+13) | **$55,859.43** (112+13) | $143.67 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 2 GB/s | 25 | $37,299.27 (68+5) | $29,223.16 (46+5) | **$37,299.27** (68+5) | $575.61 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 2 GB/s | 50 | $62,862.87 (136+7) | $29,826.16 (46+7) | **$62,863.36** (136+7) | $485.06 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 2 GB/s | 75 | $87,692.31 (202+9) | $38,503.16 (68+9) | **$87,692.31** (202+9) | $451.09 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 2 GB/s | 100 | $113,556.99 (270+12) | $47,482.24 (90+12) | **$113,556.99** (270+12) | $438.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 2 GB/s | 150 | $163,950.03 (404+16) | $65,572.24 (136+16) | **$163,950.03** (404+16) | $421.68 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 3 GB/s | 50 | $45,977.19 (90+7) | $29,826.16 (46+7) | **$45,977.68** (90+7) | $354.77 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 3 GB/s | 75 | $63,465.03 (136+9) | $38,503.16 (68+9) | **$63,465.03** (136+9) | $326.47 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 3 GB/s | 100 | $80,519.79 (180+12) | $47,482.24 (90+12) | **$80,519.79** (180+12) | $310.65 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 3 GB/s | 150 | $114,761.31 (270+16) | $65,572.24 (136+16) | **$114,761.31** (270+16) | $295.17 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 4 GB/s | 50 | $37,901.43 (68+7) | $29,826.16 (46+7) | **$37,901.92** (68+7) | $292.45 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 4 GB/s | 75 | $50,984.31 (102+9) | $38,503.16 (68+9) | **$50,984.31** (102+9) | $262.26 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 4 GB/s | 100 | $64,368.27 (136+12) | $47,482.24 (90+12) | **$64,368.27** (136+12) | $248.33 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | disk 4 GB/s | 150 | $89,799.87 (202+16) | $65,572.24 (136+16) | **$89,799.87** (202+16) | $230.97 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $34,098.63 (56+9) | $33,364.16 (54+9) | **$34,098.63** (56+9) | $263.11 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $45,280.11 (84+12) | $43,812.24 (80+12) | **$45,280.56** (84+12) | $232.92 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $56,461.59 (112+15) | $54,259.24 (106+15) | **$56,461.72** (112+15) | $217.83 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | nominal | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | nominal | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | nominal | 75 | $32,630.31 (52+9) | $30,428.16 (46+9) | **$32,630.64** (52+9) | $167.85 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | nominal | 100 | $40,140.99 (70+12) | $31,331.24 (46+12) | **$40,141.16** (70+12) | $154.87 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | nominal | 150 | $53,826.03 (104+16) | $41,345.24 (70+16) | **$53,826.03** (104+16) | $138.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 0% | 50 | $35,133.87 (58+10) | $30,729.16 (46+10) | **$35,134.12** (58+10) | $271.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 0% | 75 | $46,315.35 (86+13) | $36,037.16 (58+13) | **$46,315.40** (86+13) | $238.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 20% | 50 | $30,427.83 (46+9) | $30,428.16 (46+9) | **$30,428.16** (46+9) | $234.79 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 20% | 75 | $40,140.99 (70+12) | $31,331.24 (46+12) | **$40,141.16** (70+12) | $206.49 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 20% | 100 | $48,818.91 (92+14) | $37,806.16 (62+14) | **$48,818.91** (92+14) | $188.34 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 30% | 50 | $30,126.75 (46+8) | $30,127.16 (46+8) | **$30,127.16** (46+8) | $232.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 30% | 75 | $35,868.03 (60+10) | $30,729.16 (46+10) | **$35,868.28** (60+10) | $184.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 30% | 100 | $44,112.87 (80+13) | $34,569.24 (54+13) | **$44,113.32** (80+13) | $170.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 50% | 75 | $30,126.75 (46+8) | $30,127.16 (46+8) | **$30,127.16** (46+8) | $154.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 50% | 100 | $35,133.87 (58+10) | $30,729.16 (46+10) | **$35,134.12** (58+10) | $135.55 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | cache 50% | 150 | $46,315.35 (86+13) | $36,037.16 (58+13) | **$46,315.40** (86+13) | $119.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 2 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 2 GB/s | 50 | $38,635.59 (70+7) | $29,826.16 (46+7) | **$38,636.08** (70+7) | $298.12 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 2 GB/s | 75 | $51,718.47 (104+9) | $30,428.16 (46+9) | **$51,718.80** (104+9) | $266.04 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 2 GB/s | 100 | $65,102.43 (138+12) | $31,331.24 (46+12) | **$65,102.60** (138+12) | $251.17 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 2 GB/s | 150 | $91,268.19 (206+16) | $41,345.24 (70+16) | **$91,268.19** (206+16) | $234.74 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 3 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 3 GB/s | 75 | $39,237.75 (70+9) | $30,428.16 (46+9) | **$39,238.08** (70+9) | $201.84 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 3 GB/s | 100 | $48,216.75 (92+12) | $31,331.24 (46+12) | **$48,216.92** (92+12) | $186.02 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 3 GB/s | 150 | $66,306.75 (138+16) | $41,345.24 (70+16) | **$66,306.75** (138+16) | $170.54 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 4 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 4 GB/s | 75 | $32,630.31 (52+9) | $30,428.16 (46+9) | **$32,630.64** (52+9) | $167.85 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 4 GB/s | 100 | $40,140.99 (70+12) | $31,331.24 (46+12) | **$40,141.16** (70+12) | $154.87 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | disk 4 GB/s | 150 | $53,826.03 (104+16) | $41,345.24 (70+16) | **$53,826.03** (104+16) | $138.44 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,427.83 (46+9) | $30,428.16 (46+9) | **$30,428.16** (46+9) | $234.79 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $39,406.83 (68+12) | $31,331.24 (46+12) | **$39,407.00** (68+12) | $202.71 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $49,119.99 (92+15) | $36,639.24 (58+15) | **$49,119.99** (92+15) | $189.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | nominal | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | nominal | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | nominal | 75 | $31,896.15 (50+9) | $30,428.16 (46+9) | **$31,896.48** (50+9) | $164.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | nominal | 100 | $38,672.67 (66+12) | $31,331.24 (46+12) | **$38,672.84** (66+12) | $149.20 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | nominal | 150 | $51,623.55 (98+16) | $39,877.24 (66+16) | **$51,623.80** (98+16) | $132.78 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 0% | 50 | $33,665.55 (54+10) | $30,729.16 (46+10) | **$33,665.80** (54+10) | $259.77 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 0% | 75 | $44,847.03 (82+13) | $35,303.16 (56+13) | **$44,847.24** (82+13) | $230.70 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 20% | 50 | $30,427.83 (46+9) | $30,428.16 (46+9) | **$30,428.16** (46+9) | $234.79 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 20% | 75 | $38,672.67 (66+12) | $31,331.24 (46+12) | **$38,672.84** (66+12) | $198.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 20% | 100 | $46,616.43 (86+14) | $36,338.16 (58+14) | **$46,616.43** (86+14) | $179.85 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 30% | 50 | $30,126.75 (46+8) | $30,127.16 (46+8) | **$30,127.16** (46+8) | $232.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 30% | 75 | $35,133.87 (58+10) | $30,729.16 (46+10) | **$35,134.12** (58+10) | $180.73 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 30% | 100 | $42,644.55 (76+13) | $33,834.24 (52+13) | **$42,644.55** (76+13) | $164.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 50% | 75 | $30,126.75 (46+8) | $30,127.16 (46+8) | **$30,127.16** (46+8) | $154.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 50% | 100 | $33,665.55 (54+10) | $30,729.16 (46+10) | **$33,665.80** (54+10) | $129.88 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | cache 50% | 150 | $44,847.03 (82+13) | $35,303.16 (56+13) | **$44,847.24** (82+13) | $115.35 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 2 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 2 GB/s | 50 | $37,167.27 (66+7) | $29,826.16 (46+7) | **$37,167.76** (66+7) | $286.79 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 2 GB/s | 75 | $49,515.99 (98+9) | $30,428.16 (46+9) | **$49,516.32** (98+9) | $254.71 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 2 GB/s | 100 | $62,165.79 (130+12) | $31,331.24 (46+12) | **$62,165.96** (130+12) | $239.84 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 2 GB/s | 150 | $87,597.39 (196+16) | $39,877.24 (66+16) | **$87,597.64** (196+16) | $225.30 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 3 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 3 GB/s | 75 | $37,769.43 (66+9) | $30,428.16 (46+9) | **$37,769.76** (66+9) | $194.29 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 3 GB/s | 100 | $46,748.43 (88+12) | $31,331.24 (46+12) | **$46,748.60** (88+12) | $180.36 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 3 GB/s | 150 | $63,370.11 (130+16) | $39,877.24 (66+16) | **$63,370.36** (130+16) | $162.99 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 4 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 4 GB/s | 75 | $31,896.15 (50+9) | $30,428.16 (46+9) | **$31,896.48** (50+9) | $164.08 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 4 GB/s | 100 | $38,672.67 (66+12) | $31,331.24 (46+12) | **$38,672.84** (66+12) | $149.20 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | disk 4 GB/s | 150 | $51,623.55 (98+16) | $39,877.24 (66+16) | **$51,623.80** (98+16) | $132.78 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,427.83 (46+9) | $30,428.16 (46+9) | **$30,428.16** (46+9) | $234.79 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $38,672.67 (66+12) | $31,331.24 (46+12) | **$38,672.84** (66+12) | $198.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $46,917.51 (86+15) | $35,905.24 (56+15) | **$46,917.64** (86+15) | $181.01 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | nominal | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | nominal | 50 | $31,331.07 (46+12) | $31,331.56 (46+12) | **$31,331.56** (46+12) | $241.76 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | nominal | 75 | $38,408.67 (62+16) | $32,535.72 (46+16) | **$38,409.00** (62+16) | $197.58 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 0% | 25 | $30,728.91 (46+10) | $30,729.40 (46+10) | **$30,729.40** (46+10) | $474.22 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 20% | 25 | $30,427.83 (46+9) | $30,427.40 (46+9) | **$30,427.83** (46+9) | $469.57 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 20% | 50 | $35,604.03 (56+14) | $31,933.56 (46+14) | **$35,604.36** (56+14) | $274.73 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 30% | 25 | $30,126.75 (46+8) | $30,126.32 (46+8) | **$30,126.75** (46+8) | $464.92 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 30% | 50 | $32,366.31 (48+13) | $31,632.56 (46+13) | **$32,366.72** (48+13) | $249.74 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 50% | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 50% | 50 | $30,728.91 (46+10) | $30,729.40 (46+10) | **$30,729.40** (46+10) | $237.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | cache 50% | 75 | $33,834.63 (52+13) | $31,632.56 (46+13) | **$33,835.04** (52+13) | $174.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 2 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 2 GB/s | 50 | $40,140.99 (70+12) | $31,331.56 (46+12) | **$40,141.48** (70+12) | $309.73 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 2 GB/s | 75 | $53,826.03 (104+16) | $32,535.72 (46+16) | **$53,826.36** (104+16) | $276.88 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 3 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 3 GB/s | 50 | $31,331.07 (46+12) | $31,331.56 (46+12) | **$31,331.56** (46+12) | $241.76 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 3 GB/s | 75 | $41,345.31 (70+16) | $32,535.72 (46+16) | **$41,345.64** (70+16) | $212.68 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 4 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 4 GB/s | 50 | $31,331.07 (46+12) | $31,331.56 (46+12) | **$31,331.56** (46+12) | $241.76 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | disk 4 GB/s | 75 | $38,408.67 (62+16) | $32,535.72 (46+16) | **$38,409.00** (62+16) | $197.58 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $30,427.83 (46+9) | $30,427.40 (46+9) | **$30,427.83** (46+9) | $469.57 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4d320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $35,905.11 (56+15) | $32,234.64 (46+15) | **$35,905.44** (56+15) | $277.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 75 | $39,237.75 (70+9) | $30,428.16 (46+9) | **$39,238.08** (70+9) | $201.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 100 | $48,216.75 (92+12) | $35,736.24 (58+12) | **$48,216.96** (92+12) | $186.02 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 150 | $66,306.75 (138+16) | $47,953.24 (88+16) | **$66,307.24** (138+16) | $170.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 0% | 50 | $41,741.31 (76+10) | $32,197.16 (50+10) | **$41,741.31** (76+10) | $322.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 0% | 75 | $56,593.59 (114+13) | $41,910.16 (74+13) | **$56,593.59** (114+13) | $291.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 50 | $36,301.11 (62+9) | $30,428.16 (46+9) | **$36,301.44** (62+9) | $280.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 75 | $48,216.75 (92+12) | $35,736.24 (58+12) | **$48,216.96** (92+12) | $248.03 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 100 | $59,831.31 (122+14) | $43,680.16 (78+14) | **$59,831.68** (122+14) | $230.83 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 50 | $33,063.39 (54+8) | $30,127.16 (46+8) | **$33,063.80** (54+8) | $255.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 75 | $43,209.63 (80+10) | $32,931.16 (52+10) | **$43,209.63** (80+10) | $222.27 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 100 | $54,391.11 (108+13) | $39,708.24 (68+13) | **$54,391.44** (108+13) | $209.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 75 | $34,531.71 (58+8) | $30,127.16 (46+8) | **$34,532.12** (58+8) | $177.63 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 100 | $41,741.31 (76+10) | $32,197.16 (50+10) | **$41,741.31** (76+10) | $161.04 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 150 | $56,593.59 (114+13) | $41,910.16 (74+13) | **$56,593.59** (114+13) | $145.56 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 50 | $45,243.03 (88+7) | $29,826.16 (46+7) | **$45,243.52** (88+7) | $349.10 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 75 | $61,996.71 (132+9) | $30,428.16 (46+9) | **$61,997.04** (132+9) | $318.91 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 100 | $78,317.31 (174+12) | $35,736.24 (58+12) | **$78,317.52** (174+12) | $302.15 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 150 | $111,824.67 (262+16) | $47,953.24 (88+16) | **$111,825.16** (262+16) | $287.62 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 50 | $34,230.63 (58+7) | $29,826.16 (46+7) | **$34,231.12** (58+7) | $264.13 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 75 | $45,845.19 (88+9) | $30,428.16 (46+9) | **$45,845.52** (88+9) | $235.83 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 100 | $57,026.67 (116+12) | $35,736.24 (58+12) | **$57,026.88** (116+12) | $220.01 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 150 | $79,521.63 (174+16) | $47,953.24 (88+16) | **$79,522.12** (174+16) | $204.53 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 75 | $39,237.75 (70+9) | $30,428.16 (46+9) | **$39,238.08** (70+9) | $201.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 100 | $48,216.75 (92+12) | $35,736.24 (58+12) | **$48,216.96** (92+12) | $186.02 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 150 | $66,306.75 (138+16) | $47,953.24 (88+16) | **$66,307.24** (138+16) | $170.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $36,301.11 (62+9) | $30,428.16 (46+9) | **$36,301.44** (62+9) | $280.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $48,216.75 (92+12) | $35,736.24 (58+12) | **$48,216.96** (92+12) | $248.03 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $60,132.39 (122+15) | $42,512.24 (74+15) | **$60,132.39** (122+15) | $231.99 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | nominal | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | nominal | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | nominal | 75 | $34,832.79 (58+9) | $30,428.16 (46+9) | **$34,833.12** (58+9) | $179.18 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | nominal | 100 | $43,077.63 (78+12) | $33,533.24 (52+12) | **$43,077.63** (78+12) | $166.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | nominal | 150 | $58,230.99 (116+16) | $43,548.24 (76+16) | **$58,231.44** (116+16) | $149.77 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 0% | 50 | $37,336.35 (64+10) | $30,729.16 (46+10) | **$37,336.60** (64+10) | $288.09 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 0% | 75 | $49,986.15 (96+13) | $38,239.16 (64+13) | **$49,986.15** (96+13) | $257.13 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 20% | 50 | $32,630.31 (52+9) | $30,428.16 (46+9) | **$32,630.64** (52+9) | $251.78 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 20% | 75 | $43,077.63 (78+12) | $33,533.24 (52+12) | **$43,077.63** (78+12) | $221.59 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 20% | 100 | $53,223.87 (104+14) | $40,009.16 (68+14) | **$53,224.04** (104+14) | $205.34 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 30% | 50 | $30,126.75 (46+8) | $30,127.16 (46+8) | **$30,127.16** (46+8) | $232.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 30% | 75 | $38,804.67 (68+10) | $30,729.16 (46+10) | **$38,804.92** (68+10) | $199.61 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 30% | 100 | $47,783.67 (90+13) | $36,771.24 (60+13) | **$47,783.67** (90+13) | $184.35 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 50% | 75 | $30,860.91 (48+8) | $30,127.16 (46+8) | **$30,861.32** (48+8) | $158.75 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 50% | 100 | $37,336.35 (64+10) | $30,729.16 (46+10) | **$37,336.60** (64+10) | $144.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | cache 50% | 150 | $49,986.15 (96+13) | $38,239.16 (64+13) | **$49,986.15** (96+13) | $128.57 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 2 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 2 GB/s | 50 | $40,838.07 (76+7) | $29,826.16 (46+7) | **$40,838.56** (76+7) | $315.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 2 GB/s | 75 | $55,389.27 (114+9) | $30,428.16 (46+9) | **$55,389.60** (114+9) | $284.93 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 2 GB/s | 100 | $70,241.55 (152+12) | $33,533.24 (52+12) | **$70,241.55** (152+12) | $270.99 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 2 GB/s | 150 | $98,609.79 (226+16) | $43,548.24 (76+16) | **$98,610.24** (226+16) | $253.63 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 3 GB/s | 50 | $32,028.15 (52+7) | $29,826.16 (46+7) | **$32,028.64** (52+7) | $247.13 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 3 GB/s | 75 | $41,440.23 (76+9) | $30,428.16 (46+9) | **$41,440.56** (76+9) | $213.17 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 3 GB/s | 100 | $51,887.55 (102+12) | $33,533.24 (52+12) | **$51,887.55** (102+12) | $200.18 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 3 GB/s | 150 | $71,445.87 (152+16) | $43,548.24 (76+16) | **$71,446.32** (152+16) | $183.76 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 4 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 4 GB/s | 75 | $34,832.79 (58+9) | $30,428.16 (46+9) | **$34,833.12** (58+9) | $179.18 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 4 GB/s | 100 | $43,077.63 (78+12) | $33,533.24 (52+12) | **$43,077.63** (78+12) | $166.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | disk 4 GB/s | 150 | $58,230.99 (116+16) | $43,548.24 (76+16) | **$58,231.44** (116+16) | $149.77 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $32,630.31 (52+9) | $30,428.16 (46+9) | **$32,630.64** (52+9) | $251.78 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $43,077.63 (78+12) | $32,799.24 (50+12) | **$43,077.63** (78+12) | $221.59 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $52,790.79 (102+15) | $38,842.24 (64+15) | **$52,791.28** (102+15) | $203.67 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | nominal | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | nominal | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | nominal | 75 | $37,035.27 (64+9) | $30,428.16 (46+9) | **$37,035.60** (64+9) | $190.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | nominal | 100 | $46,014.27 (86+12) | $34,267.24 (54+12) | **$46,014.27** (86+12) | $177.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | nominal | 150 | $62,635.95 (128+16) | $45,750.24 (82+16) | **$62,635.95** (128+16) | $161.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 0% | 50 | $40,272.99 (72+10) | $30,729.16 (46+10) | **$40,273.24** (72+10) | $310.75 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 0% | 75 | $53,656.95 (106+13) | $39,708.16 (68+13) | **$53,657.20** (106+13) | $276.01 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 20% | 50 | $34,832.79 (58+9) | $30,428.16 (46+9) | **$34,833.12** (58+9) | $268.77 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 20% | 75 | $46,014.27 (86+12) | $34,267.24 (54+12) | **$46,014.27** (86+12) | $236.70 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 20% | 100 | $56,894.67 (114+14) | $41,477.16 (72+14) | **$56,894.67** (114+14) | $219.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 30% | 50 | $31,595.07 (50+8) | $30,127.16 (46+8) | **$31,595.48** (50+8) | $243.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 30% | 75 | $41,007.15 (74+10) | $31,463.16 (48+10) | **$41,007.24** (74+10) | $210.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 30% | 100 | $51,454.47 (100+13) | $38,239.24 (64+13) | **$51,454.47** (100+13) | $198.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 50% | 75 | $33,063.39 (54+8) | $30,127.16 (46+8) | **$33,063.80** (54+8) | $170.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 50% | 100 | $40,272.99 (72+10) | $30,729.16 (46+10) | **$40,273.24** (72+10) | $155.38 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | cache 50% | 150 | $53,656.95 (106+13) | $39,708.16 (68+13) | **$53,657.20** (106+13) | $138.01 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 2 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 2 GB/s | 50 | $43,040.55 (82+7) | $29,826.16 (46+7) | **$43,041.04** (82+7) | $332.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 2 GB/s | 75 | $58,325.91 (122+9) | $30,428.16 (46+9) | **$58,326.24** (122+9) | $300.03 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 2 GB/s | 100 | $73,912.35 (162+12) | $34,267.24 (54+12) | **$73,912.35** (162+12) | $285.16 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 2 GB/s | 150 | $104,483.07 (242+16) | $45,750.24 (82+16) | **$104,483.07** (242+16) | $268.73 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 3 GB/s | 50 | $32,762.31 (54+7) | $29,826.16 (46+7) | **$32,762.80** (54+7) | $252.80 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 3 GB/s | 75 | $43,642.71 (82+9) | $30,428.16 (46+9) | **$43,643.04** (82+9) | $224.50 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 3 GB/s | 100 | $54,090.03 (108+12) | $34,267.24 (54+12) | **$54,090.03** (108+12) | $208.68 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 3 GB/s | 150 | $75,116.67 (162+16) | $45,750.24 (82+16) | **$75,116.67** (162+16) | $193.20 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 4 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 4 GB/s | 75 | $37,035.27 (64+9) | $30,428.16 (46+9) | **$37,035.60** (64+9) | $190.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 4 GB/s | 100 | $46,014.27 (86+12) | $34,267.24 (54+12) | **$46,014.27** (86+12) | $177.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | disk 4 GB/s | 150 | $62,635.95 (128+16) | $45,750.24 (82+16) | **$62,635.95** (128+16) | $161.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $34,098.63 (56+9) | $30,428.16 (46+9) | **$34,098.96** (56+9) | $263.11 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $45,280.11 (84+12) | $34,267.24 (54+12) | **$45,280.11** (84+12) | $232.92 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $56,461.59 (112+15) | $41,044.24 (70+15) | **$56,461.60** (112+15) | $217.83 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | nominal | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | nominal | 50 | $35,001.87 (56+12) | $31,331.56 (46+12) | **$35,002.36** (56+12) | $270.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | nominal | 75 | $45,750.27 (82+16) | $34,737.72 (52+16) | **$45,750.27** (82+16) | $235.34 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 0% | 25 | $30,728.91 (46+10) | $30,729.40 (46+10) | **$30,729.40** (46+10) | $474.22 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 20% | 25 | $30,427.83 (46+9) | $30,427.40 (46+9) | **$30,427.83** (46+9) | $469.57 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 20% | 50 | $42,211.47 (74+14) | $32,667.56 (48+14) | **$42,211.64** (74+14) | $325.71 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 30% | 25 | $30,126.75 (46+8) | $30,126.32 (46+8) | **$30,126.75** (46+8) | $464.92 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 30% | 50 | $38,239.59 (64+13) | $31,632.56 (46+13) | **$38,240.00** (64+13) | $295.06 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 50% | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 50% | 50 | $30,728.91 (46+10) | $30,729.40 (46+10) | **$30,729.40** (46+10) | $237.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 50% | 75 | $39,707.91 (68+13) | $31,632.56 (46+13) | **$39,708.32** (68+13) | $204.26 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 2 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 2 GB/s | 50 | $46,748.43 (88+12) | $31,331.56 (46+12) | **$46,748.92** (88+12) | $360.72 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 2 GB/s | 75 | $64,104.27 (132+16) | $34,737.72 (52+16) | **$64,104.27** (132+16) | $329.75 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 3 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 3 GB/s | 50 | $35,736.03 (58+12) | $31,331.56 (46+12) | **$35,736.52** (58+12) | $275.74 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 3 GB/s | 75 | $47,952.75 (88+16) | $34,737.72 (52+16) | **$47,952.75** (88+16) | $246.67 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 4 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 4 GB/s | 50 | $35,001.87 (56+12) | $31,331.56 (46+12) | **$35,002.36** (56+12) | $270.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 4 GB/s | 75 | $45,750.27 (82+16) | $34,737.72 (52+16) | **$45,750.27** (82+16) | $235.34 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $30,427.83 (46+9) | $30,427.40 (46+9) | **$30,427.83** (46+9) | $469.57 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $42,512.55 (74+15) | $32,968.64 (48+15) | **$42,512.72** (74+15) | $328.03 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | nominal | 25 | $28,489.35 (44+5) | $28,489.16 (44+5) | **$28,489.35** (44+5) | $439.65 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | nominal | 50 | $29,091.51 (44+7) | $29,091.16 (44+7) | **$29,091.51** (44+7) | $224.47 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | nominal | 75 | $32,630.31 (52+9) | $29,694.16 (44+9) | **$32,630.80** (52+9) | $167.85 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | nominal | 100 | $40,140.99 (70+12) | $32,065.24 (48+12) | **$40,141.00** (70+12) | $154.86 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | nominal | 150 | $53,826.03 (104+16) | $41,345.24 (70+16) | **$53,826.03** (104+16) | $138.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 0% | 25 | $29,091.51 (44+7) | $29,091.16 (44+7) | **$29,091.51** (44+7) | $448.94 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 0% | 50 | $35,133.87 (58+10) | $29,995.16 (44+10) | **$35,134.28** (58+10) | $271.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 0% | 75 | $46,315.35 (86+13) | $36,771.16 (60+13) | **$46,315.35** (86+13) | $238.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 20% | 25 | $28,790.43 (44+6) | $28,790.16 (44+6) | **$28,790.43** (44+6) | $444.30 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 20% | 50 | $30,427.83 (46+9) | $29,694.16 (44+9) | **$30,428.32** (46+9) | $234.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 20% | 75 | $40,140.99 (70+12) | $32,065.24 (48+12) | **$40,141.00** (70+12) | $206.49 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 20% | 100 | $48,818.91 (92+14) | $38,541.16 (64+14) | **$48,819.40** (92+14) | $188.35 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 30% | 25 | $28,489.35 (44+5) | $28,489.08 (44+5) | **$28,489.35** (44+5) | $439.65 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 30% | 50 | $29,392.59 (44+8) | $29,392.16 (44+8) | **$29,392.59** (44+8) | $226.79 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 30% | 75 | $35,868.03 (60+10) | $29,995.16 (44+10) | **$35,868.44** (60+10) | $184.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 30% | 100 | $44,112.87 (80+13) | $35,303.24 (56+13) | **$44,113.16** (80+13) | $170.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 50% | 25 | $28,188.27 (44+4) | $28,188.08 (44+4) | **$28,188.27** (44+4) | $435.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 50% | 50 | $29,091.51 (44+7) | $29,091.16 (44+7) | **$29,091.51** (44+7) | $224.47 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 50% | 75 | $29,392.59 (44+8) | $29,392.16 (44+8) | **$29,392.59** (44+8) | $151.20 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 50% | 100 | $35,133.87 (58+10) | $29,995.16 (44+10) | **$35,134.28** (58+10) | $135.55 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | cache 50% | 150 | $46,315.35 (86+13) | $36,771.16 (60+13) | **$46,315.35** (86+13) | $119.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 2 GB/s | 25 | $28,489.35 (44+5) | $28,489.16 (44+5) | **$28,489.35** (44+5) | $439.65 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 2 GB/s | 50 | $38,635.59 (70+7) | $29,091.16 (44+7) | **$38,635.59** (70+7) | $298.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 2 GB/s | 75 | $52,452.63 (106+9) | $29,694.16 (44+9) | **$52,453.12** (106+9) | $269.82 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 2 GB/s | 100 | $65,836.59 (140+12) | $32,065.24 (48+12) | **$65,836.60** (140+12) | $254.00 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 2 GB/s | 150 | $92,736.51 (210+16) | $41,345.24 (70+16) | **$92,736.51** (210+16) | $238.52 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 3 GB/s | 25 | $28,489.35 (44+5) | $28,489.16 (44+5) | **$28,489.35** (44+5) | $439.65 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 3 GB/s | 50 | $30,559.83 (48+7) | $29,091.16 (44+7) | **$30,559.83** (48+7) | $235.80 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 3 GB/s | 75 | $39,237.75 (70+9) | $29,694.16 (44+9) | **$39,238.24** (70+9) | $201.84 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 3 GB/s | 100 | $48,950.91 (94+12) | $32,065.24 (48+12) | **$48,950.92** (94+12) | $188.85 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 3 GB/s | 150 | $67,040.91 (140+16) | $41,345.24 (70+16) | **$67,040.91** (140+16) | $172.43 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 4 GB/s | 25 | $28,489.35 (44+5) | $28,489.16 (44+5) | **$28,489.35** (44+5) | $439.65 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 4 GB/s | 50 | $29,091.51 (44+7) | $29,091.16 (44+7) | **$29,091.51** (44+7) | $224.47 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 4 GB/s | 75 | $33,364.47 (54+9) | $29,694.16 (44+9) | **$33,364.96** (54+9) | $171.63 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 4 GB/s | 100 | $40,140.99 (70+12) | $32,065.24 (48+12) | **$40,141.00** (70+12) | $154.86 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | disk 4 GB/s | 150 | $54,560.19 (106+16) | $41,345.24 (70+16) | **$54,560.19** (106+16) | $140.33 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $28,790.43 (44+6) | $28,790.16 (44+6) | **$28,790.43** (44+6) | $444.30 | servers: CPU/storage model/RAM floor/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,427.83 (46+9) | $29,694.16 (44+9) | **$30,428.32** (46+9) | $234.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $39,406.83 (68+12) | $31,331.24 (46+12) | **$39,407.00** (68+12) | $202.71 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $49,119.99 (92+15) | $36,639.24 (58+15) | **$49,119.99** (92+15) | $189.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | nominal | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | nominal | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | nominal | 75 | $35,374.95 (68+9) | $35,375.16 (68+9) | **$35,375.16** (68+9) | $181.97 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | nominal | 100 | $44,353.95 (90+12) | $44,354.24 (90+12) | **$44,354.24** (90+12) | $171.12 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | nominal | 150 | $62,443.95 (136+16) | $62,444.24 (136+16) | **$62,444.24** (136+16) | $160.61 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 0% | 50 | $38,612.67 (76+10) | $38,613.16 (76+10) | **$38,613.16** (76+10) | $297.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 0% | 75 | $52,730.79 (112+13) | $52,731.16 (112+13) | **$52,731.16** (112+13) | $271.25 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 20% | 50 | $32,438.31 (60+9) | $32,438.16 (60+9) | **$32,438.31** (60+9) | $250.30 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 20% | 75 | $44,353.95 (90+12) | $44,354.24 (90+12) | **$44,354.24** (90+12) | $228.16 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 20% | 100 | $55,968.51 (120+14) | $55,968.16 (120+14) | **$55,968.51** (120+14) | $215.93 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 30% | 50 | $29,934.75 (54+8) | $29,935.16 (54+8) | **$29,935.16** (54+8) | $230.98 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 30% | 75 | $40,080.99 (80+10) | $40,081.16 (80+10) | **$40,081.16** (80+10) | $206.18 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 30% | 100 | $50,528.31 (106+13) | $50,528.24 (106+13) | **$50,528.31** (106+13) | $194.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 50% | 75 | $30,668.91 (56+8) | $30,669.16 (56+8) | **$30,669.16** (56+8) | $157.76 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 50% | 100 | $38,612.67 (76+10) | $38,613.16 (76+10) | **$38,613.16** (76+10) | $148.97 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | cache 50% | 150 | $52,730.79 (112+13) | $52,731.16 (112+13) | **$52,731.16** (112+13) | $135.63 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 2 GB/s | 25 | $34,170.63 (68+5) | $26,095.16 (46+5) | **$34,170.92** (68+5) | $527.33 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 2 GB/s | 50 | $59,734.23 (136+7) | $26,697.16 (46+7) | **$59,734.36** (136+7) | $460.91 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 2 GB/s | 75 | $84,563.67 (202+9) | $35,375.16 (68+9) | **$84,563.88** (202+9) | $435.00 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 2 GB/s | 100 | $110,428.35 (270+12) | $44,354.24 (90+12) | **$110,428.64** (270+12) | $426.04 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 2 GB/s | 150 | $160,821.39 (404+16) | $62,444.24 (136+16) | **$160,821.68** (404+16) | $413.64 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 3 GB/s | 50 | $42,848.55 (90+7) | $26,697.16 (46+7) | **$42,848.68** (90+7) | $330.62 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 3 GB/s | 75 | $60,336.39 (136+9) | $35,375.16 (68+9) | **$60,336.60** (136+9) | $310.37 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 3 GB/s | 100 | $77,391.15 (180+12) | $44,354.24 (90+12) | **$77,391.44** (180+12) | $298.58 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 3 GB/s | 150 | $111,632.67 (270+16) | $62,444.24 (136+16) | **$111,632.96** (270+16) | $287.12 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 4 GB/s | 50 | $34,772.79 (68+7) | $26,697.16 (46+7) | **$34,772.92** (68+7) | $268.31 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 4 GB/s | 75 | $47,855.67 (102+9) | $35,375.16 (68+9) | **$47,855.88** (102+9) | $246.17 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 4 GB/s | 100 | $61,239.63 (136+12) | $44,354.24 (90+12) | **$61,239.92** (136+12) | $236.27 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | disk 4 GB/s | 150 | $86,671.23 (202+16) | $62,444.24 (136+16) | **$86,671.52** (202+16) | $222.92 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,969.99 (56+9) | $30,236.16 (54+9) | **$30,970.32** (56+9) | $238.97 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $42,151.47 (84+12) | $40,683.24 (80+12) | **$42,151.56** (84+12) | $216.83 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $53,332.95 (112+15) | $51,130.24 (106+15) | **$53,332.95** (112+15) | $205.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | nominal | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | nominal | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | nominal | 75 | $29,501.67 (52+9) | $27,299.16 (46+9) | **$29,501.67** (52+9) | $151.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | nominal | 100 | $37,012.35 (70+12) | $28,202.24 (46+12) | **$37,012.35** (70+12) | $142.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | nominal | 150 | $50,697.39 (104+16) | $38,216.24 (70+16) | **$50,697.39** (104+16) | $130.39 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 0% | 50 | $32,005.23 (58+10) | $27,600.16 (46+10) | **$32,005.23** (58+10) | $246.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 0% | 75 | $43,186.71 (86+13) | $32,908.16 (58+13) | **$43,186.71** (86+13) | $222.15 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 20% | 50 | $27,299.19 (46+9) | $27,299.16 (46+9) | **$27,299.19** (46+9) | $210.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 20% | 75 | $37,012.35 (70+12) | $28,202.24 (46+12) | **$37,012.35** (70+12) | $190.39 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 20% | 100 | $45,690.27 (92+14) | $34,678.16 (62+14) | **$45,690.56** (92+14) | $176.28 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 30% | 50 | $26,998.11 (46+8) | $26,998.16 (46+8) | **$26,998.16** (46+8) | $208.32 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 30% | 75 | $32,739.39 (60+10) | $27,600.16 (46+10) | **$32,739.39** (60+10) | $168.41 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 30% | 100 | $40,984.23 (80+13) | $31,440.24 (54+13) | **$40,984.32** (80+13) | $158.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 50% | 75 | $26,998.11 (46+8) | $26,998.16 (46+8) | **$26,998.16** (46+8) | $138.88 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 50% | 100 | $32,005.23 (58+10) | $27,600.16 (46+10) | **$32,005.23** (58+10) | $123.48 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | cache 50% | 150 | $43,186.71 (86+13) | $32,908.16 (58+13) | **$43,186.71** (86+13) | $111.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 2 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 2 GB/s | 50 | $35,506.95 (70+7) | $26,697.16 (46+7) | **$35,507.08** (70+7) | $273.97 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 2 GB/s | 75 | $48,589.83 (104+9) | $27,299.16 (46+9) | **$48,589.83** (104+9) | $249.95 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 2 GB/s | 100 | $61,973.79 (138+12) | $28,202.24 (46+12) | **$61,973.79** (138+12) | $239.10 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 2 GB/s | 150 | $88,139.55 (206+16) | $38,216.24 (70+16) | **$88,139.55** (206+16) | $226.70 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 3 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 3 GB/s | 75 | $36,109.11 (70+9) | $27,299.16 (46+9) | **$36,109.11** (70+9) | $185.75 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 3 GB/s | 100 | $45,088.11 (92+12) | $28,202.24 (46+12) | **$45,088.11** (92+12) | $173.95 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 3 GB/s | 150 | $63,178.11 (138+16) | $38,216.24 (70+16) | **$63,178.11** (138+16) | $162.50 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 4 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 4 GB/s | 75 | $29,501.67 (52+9) | $27,299.16 (46+9) | **$29,501.67** (52+9) | $151.76 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 4 GB/s | 100 | $37,012.35 (70+12) | $28,202.24 (46+12) | **$37,012.35** (70+12) | $142.79 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | disk 4 GB/s | 150 | $50,697.39 (104+16) | $38,216.24 (70+16) | **$50,697.39** (104+16) | $130.39 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $27,299.19 (46+9) | $27,299.16 (46+9) | **$27,299.19** (46+9) | $210.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $36,278.19 (68+12) | $28,202.24 (46+12) | **$36,278.19** (68+12) | $186.62 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $45,991.35 (92+15) | $33,510.24 (58+15) | **$45,991.35** (92+15) | $177.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | nominal | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | nominal | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | nominal | 75 | $28,767.51 (50+9) | $27,299.16 (46+9) | **$28,767.51** (50+9) | $147.98 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | nominal | 100 | $35,544.03 (66+12) | $28,202.24 (46+12) | **$35,544.03** (66+12) | $137.13 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | nominal | 150 | $48,494.91 (98+16) | $36,748.24 (66+16) | **$48,494.91** (98+16) | $124.73 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 0% | 50 | $30,536.91 (54+10) | $27,600.16 (46+10) | **$30,536.91** (54+10) | $235.62 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 0% | 75 | $41,718.39 (82+13) | $32,174.16 (56+13) | **$41,718.39** (82+13) | $214.60 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 20% | 50 | $27,299.19 (46+9) | $27,299.16 (46+9) | **$27,299.19** (46+9) | $210.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 20% | 75 | $35,544.03 (66+12) | $28,202.24 (46+12) | **$35,544.03** (66+12) | $182.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 20% | 100 | $43,487.79 (86+14) | $33,209.16 (58+14) | **$43,487.79** (86+14) | $167.78 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 30% | 50 | $26,998.11 (46+8) | $26,998.16 (46+8) | **$26,998.16** (46+8) | $208.32 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 30% | 75 | $32,005.23 (58+10) | $27,600.16 (46+10) | **$32,005.23** (58+10) | $164.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 30% | 100 | $39,515.91 (76+13) | $30,706.24 (52+13) | **$39,516.16** (76+13) | $152.45 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 50% | 75 | $26,998.11 (46+8) | $26,998.16 (46+8) | **$26,998.16** (46+8) | $138.88 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 50% | 100 | $30,536.91 (54+10) | $27,600.16 (46+10) | **$30,536.91** (54+10) | $117.81 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | cache 50% | 150 | $41,718.39 (82+13) | $32,174.16 (56+13) | **$41,718.39** (82+13) | $107.30 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 2 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 2 GB/s | 50 | $34,038.63 (66+7) | $26,697.16 (46+7) | **$34,038.76** (66+7) | $262.64 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 2 GB/s | 75 | $46,387.35 (98+9) | $27,299.16 (46+9) | **$46,387.35** (98+9) | $238.62 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 2 GB/s | 100 | $59,037.15 (130+12) | $28,202.24 (46+12) | **$59,037.15** (130+12) | $227.77 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 2 GB/s | 150 | $84,468.75 (196+16) | $36,748.24 (66+16) | **$84,468.75** (196+16) | $217.26 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 3 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 3 GB/s | 75 | $34,640.79 (66+9) | $27,299.16 (46+9) | **$34,640.79** (66+9) | $178.19 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 3 GB/s | 100 | $43,619.79 (88+12) | $28,202.24 (46+12) | **$43,619.79** (88+12) | $168.29 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 3 GB/s | 150 | $60,241.47 (130+16) | $36,748.24 (66+16) | **$60,241.47** (130+16) | $154.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 4 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 4 GB/s | 75 | $28,767.51 (50+9) | $27,299.16 (46+9) | **$28,767.51** (50+9) | $147.98 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 4 GB/s | 100 | $35,544.03 (66+12) | $28,202.24 (46+12) | **$35,544.03** (66+12) | $137.13 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | disk 4 GB/s | 150 | $48,494.91 (98+16) | $36,748.24 (66+16) | **$48,494.91** (98+16) | $124.73 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $27,299.19 (46+9) | $27,299.16 (46+9) | **$27,299.19** (46+9) | $210.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $35,544.03 (66+12) | $28,202.24 (46+12) | **$35,544.03** (66+12) | $182.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $43,788.87 (86+15) | $32,776.24 (56+15) | **$43,788.87** (86+15) | $168.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | nominal | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | nominal | 50 | $28,202.43 (46+12) | $28,202.56 (46+12) | **$28,202.56** (46+12) | $217.61 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | nominal | 75 | $35,280.03 (62+16) | $29,406.72 (46+16) | **$35,280.03** (62+16) | $181.48 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 0% | 25 | $27,600.27 (46+10) | $27,600.40 (46+10) | **$27,600.40** (46+10) | $425.93 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 20% | 25 | $27,299.19 (46+9) | $27,299.40 (46+9) | **$27,299.40** (46+9) | $421.29 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 20% | 50 | $32,475.39 (56+14) | $28,804.56 (46+14) | **$32,475.39** (56+14) | $250.58 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 30% | 25 | $26,998.11 (46+8) | $26,998.32 (46+8) | **$26,998.32** (46+8) | $416.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 30% | 50 | $29,237.67 (48+13) | $28,503.56 (46+13) | **$29,237.72** (48+13) | $225.60 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 50% | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 50% | 50 | $27,600.27 (46+10) | $27,600.40 (46+10) | **$27,600.40** (46+10) | $212.97 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | cache 50% | 75 | $30,705.99 (52+13) | $28,503.56 (46+13) | **$30,706.04** (52+13) | $157.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 2 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 2 GB/s | 50 | $37,012.35 (70+12) | $28,202.56 (46+12) | **$37,012.48** (70+12) | $285.59 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 2 GB/s | 75 | $50,697.39 (104+16) | $29,406.72 (46+16) | **$50,697.39** (104+16) | $260.79 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 3 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 3 GB/s | 50 | $28,202.43 (46+12) | $28,202.56 (46+12) | **$28,202.56** (46+12) | $217.61 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 3 GB/s | 75 | $38,216.67 (70+16) | $29,406.72 (46+16) | **$38,216.67** (70+16) | $196.59 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 4 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 4 GB/s | 50 | $28,202.43 (46+12) | $28,202.56 (46+12) | **$28,202.56** (46+12) | $217.61 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | disk 4 GB/s | 75 | $35,280.03 (62+16) | $29,406.72 (46+16) | **$35,280.03** (62+16) | $181.48 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,299.19 (46+9) | $27,299.40 (46+9) | **$27,299.40** (46+9) | $421.29 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4d320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $32,776.47 (56+15) | $29,105.64 (46+15) | **$32,776.47** (56+15) | $252.90 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 75 | $36,109.11 (70+9) | $27,299.16 (46+9) | **$36,109.11** (70+9) | $185.75 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 100 | $45,088.11 (92+12) | $32,607.24 (58+12) | **$45,088.11** (92+12) | $173.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 150 | $63,178.11 (138+16) | $44,824.24 (88+16) | **$63,178.24** (138+16) | $162.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 0% | 50 | $38,612.67 (76+10) | $29,068.16 (50+10) | **$38,612.67** (76+10) | $297.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 0% | 75 | $53,464.95 (114+13) | $38,782.16 (74+13) | **$53,465.36** (114+13) | $275.03 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 50 | $33,172.47 (62+9) | $27,299.16 (46+9) | **$33,172.47** (62+9) | $255.96 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 75 | $45,088.11 (92+12) | $32,607.24 (58+12) | **$45,088.11** (92+12) | $231.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 100 | $56,702.67 (122+14) | $40,551.16 (78+14) | **$56,702.68** (122+14) | $218.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 50 | $29,934.75 (54+8) | $26,998.16 (46+8) | **$29,934.80** (54+8) | $230.98 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 75 | $40,080.99 (80+10) | $29,803.16 (52+10) | **$40,081.40** (80+10) | $206.18 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 100 | $51,262.47 (108+13) | $36,579.24 (68+13) | **$51,262.47** (108+13) | $197.77 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 75 | $31,403.07 (58+8) | $26,998.16 (46+8) | **$31,403.12** (58+8) | $161.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 100 | $38,612.67 (76+10) | $29,068.16 (50+10) | **$38,612.67** (76+10) | $148.97 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 150 | $53,464.95 (114+13) | $38,782.16 (74+13) | **$53,465.36** (114+13) | $137.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 50 | $42,114.39 (88+7) | $26,697.16 (46+7) | **$42,114.52** (88+7) | $324.96 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 75 | $58,868.07 (132+9) | $27,299.16 (46+9) | **$58,868.07** (132+9) | $302.82 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 100 | $75,188.67 (174+12) | $32,607.24 (58+12) | **$75,188.67** (174+12) | $290.08 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 150 | $108,696.03 (262+16) | $44,824.24 (88+16) | **$108,696.16** (262+16) | $279.57 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 50 | $31,101.99 (58+7) | $26,697.16 (46+7) | **$31,102.12** (58+7) | $239.99 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 75 | $42,716.55 (88+9) | $27,299.16 (46+9) | **$42,716.55** (88+9) | $219.74 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 100 | $53,898.03 (116+12) | $32,607.24 (58+12) | **$53,898.03** (116+12) | $207.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 150 | $76,392.99 (174+16) | $44,824.24 (88+16) | **$76,393.12** (174+16) | $196.48 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 75 | $36,109.11 (70+9) | $27,299.16 (46+9) | **$36,109.11** (70+9) | $185.75 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 100 | $45,088.11 (92+12) | $32,607.24 (58+12) | **$45,088.11** (92+12) | $173.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 150 | $63,178.11 (138+16) | $44,824.24 (88+16) | **$63,178.24** (138+16) | $162.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $33,172.47 (62+9) | $27,299.16 (46+9) | **$33,172.47** (62+9) | $255.96 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $45,088.11 (92+12) | $32,607.24 (58+12) | **$45,088.11** (92+12) | $231.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $57,003.75 (122+15) | $39,384.24 (74+15) | **$57,004.08** (122+15) | $219.92 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | nominal | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | nominal | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | nominal | 75 | $31,704.15 (58+9) | $27,299.16 (46+9) | **$31,704.15** (58+9) | $163.09 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | nominal | 100 | $39,948.99 (78+12) | $30,405.24 (52+12) | **$39,949.32** (78+12) | $154.13 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | nominal | 150 | $55,102.35 (116+16) | $40,419.24 (76+16) | **$55,102.44** (116+16) | $141.72 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 0% | 50 | $34,207.71 (64+10) | $27,600.16 (46+10) | **$34,207.71** (64+10) | $263.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 0% | 75 | $46,857.51 (96+13) | $35,111.16 (64+13) | **$46,857.72** (96+13) | $241.04 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 20% | 50 | $29,501.67 (52+9) | $27,299.16 (46+9) | **$29,501.67** (52+9) | $227.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 20% | 75 | $39,948.99 (78+12) | $30,405.24 (52+12) | **$39,949.32** (78+12) | $205.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 20% | 100 | $50,095.23 (104+14) | $36,880.16 (68+14) | **$50,095.23** (104+14) | $193.27 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 30% | 50 | $26,998.11 (46+8) | $26,998.16 (46+8) | **$26,998.16** (46+8) | $208.32 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 30% | 75 | $35,676.03 (68+10) | $27,600.16 (46+10) | **$35,676.03** (68+10) | $183.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 30% | 100 | $44,655.03 (90+13) | $33,642.24 (60+13) | **$44,655.03** (90+13) | $172.28 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 50% | 75 | $27,732.27 (48+8) | $26,998.16 (46+8) | **$27,732.32** (48+8) | $142.66 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 50% | 100 | $34,207.71 (64+10) | $27,600.16 (46+10) | **$34,207.71** (64+10) | $131.97 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | cache 50% | 150 | $46,857.51 (96+13) | $35,111.16 (64+13) | **$46,857.72** (96+13) | $120.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 2 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 2 GB/s | 50 | $37,709.43 (76+7) | $26,697.16 (46+7) | **$37,709.56** (76+7) | $290.97 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 2 GB/s | 75 | $52,260.63 (114+9) | $27,299.16 (46+9) | **$52,260.63** (114+9) | $268.83 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 2 GB/s | 100 | $67,112.91 (152+12) | $30,405.24 (52+12) | **$67,113.24** (152+12) | $258.92 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 2 GB/s | 150 | $95,481.15 (226+16) | $40,419.24 (76+16) | **$95,481.24** (226+16) | $245.58 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 3 GB/s | 50 | $28,899.51 (52+7) | $26,697.16 (46+7) | **$28,899.64** (52+7) | $222.99 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 3 GB/s | 75 | $38,311.59 (76+9) | $27,299.16 (46+9) | **$38,311.59** (76+9) | $197.08 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 3 GB/s | 100 | $48,758.91 (102+12) | $30,405.24 (52+12) | **$48,759.24** (102+12) | $188.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 3 GB/s | 150 | $68,317.23 (152+16) | $40,419.24 (76+16) | **$68,317.32** (152+16) | $175.71 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 4 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 4 GB/s | 75 | $31,704.15 (58+9) | $27,299.16 (46+9) | **$31,704.15** (58+9) | $163.09 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 4 GB/s | 100 | $39,948.99 (78+12) | $30,405.24 (52+12) | **$39,949.32** (78+12) | $154.13 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | disk 4 GB/s | 150 | $55,102.35 (116+16) | $40,419.24 (76+16) | **$55,102.44** (116+16) | $141.72 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $29,501.67 (52+9) | $27,299.16 (46+9) | **$29,501.67** (52+9) | $227.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $39,948.99 (78+12) | $29,671.24 (50+12) | **$39,949.48** (78+12) | $205.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $49,662.15 (102+15) | $35,713.24 (64+15) | **$49,662.28** (102+15) | $191.60 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | nominal | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | nominal | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | nominal | 75 | $33,906.63 (64+9) | $27,299.16 (46+9) | **$33,906.63** (64+9) | $174.42 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | nominal | 100 | $42,885.63 (86+12) | $31,139.24 (54+12) | **$42,885.80** (86+12) | $165.45 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | nominal | 150 | $59,507.31 (128+16) | $42,621.24 (82+16) | **$59,507.31** (128+16) | $153.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 0% | 50 | $37,144.35 (72+10) | $27,600.16 (46+10) | **$37,144.35** (72+10) | $286.61 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 0% | 75 | $50,528.31 (106+13) | $36,579.16 (68+13) | **$50,528.31** (106+13) | $259.92 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 20% | 50 | $31,704.15 (58+9) | $27,299.16 (46+9) | **$31,704.15** (58+9) | $244.63 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 20% | 75 | $42,885.63 (86+12) | $31,139.24 (54+12) | **$42,885.80** (86+12) | $220.61 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 20% | 100 | $53,766.03 (114+14) | $38,349.16 (72+14) | **$53,766.52** (114+14) | $207.43 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 30% | 50 | $28,466.43 (50+8) | $26,998.16 (46+8) | **$28,466.48** (50+8) | $219.65 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 30% | 75 | $37,878.51 (74+10) | $28,334.16 (48+10) | **$37,878.51** (74+10) | $194.85 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 30% | 100 | $48,325.83 (100+13) | $35,111.24 (64+13) | **$48,326.12** (100+13) | $186.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 50% | 75 | $29,934.75 (54+8) | $26,998.16 (46+8) | **$29,934.80** (54+8) | $153.99 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 50% | 100 | $37,144.35 (72+10) | $27,600.16 (46+10) | **$37,144.35** (72+10) | $143.30 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | cache 50% | 150 | $50,528.31 (106+13) | $36,579.16 (68+13) | **$50,528.31** (106+13) | $129.96 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 2 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 2 GB/s | 50 | $39,911.91 (82+7) | $26,697.16 (46+7) | **$39,912.04** (82+7) | $307.96 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 2 GB/s | 75 | $55,197.27 (122+9) | $27,299.16 (46+9) | **$55,197.27** (122+9) | $283.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 2 GB/s | 100 | $70,783.71 (162+12) | $31,139.24 (54+12) | **$70,783.88** (162+12) | $273.09 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 2 GB/s | 150 | $101,354.43 (242+16) | $42,621.24 (82+16) | **$101,354.43** (242+16) | $260.69 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 3 GB/s | 50 | $29,633.67 (54+7) | $26,697.16 (46+7) | **$29,633.80** (54+7) | $228.66 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 3 GB/s | 75 | $40,514.07 (82+9) | $27,299.16 (46+9) | **$40,514.07** (82+9) | $208.41 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 3 GB/s | 100 | $50,961.39 (108+12) | $31,139.24 (54+12) | **$50,961.56** (108+12) | $196.61 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 3 GB/s | 150 | $71,988.03 (162+16) | $42,621.24 (82+16) | **$71,988.03** (162+16) | $185.15 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 4 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 4 GB/s | 75 | $33,906.63 (64+9) | $27,299.16 (46+9) | **$33,906.63** (64+9) | $174.42 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 4 GB/s | 100 | $42,885.63 (86+12) | $31,139.24 (54+12) | **$42,885.80** (86+12) | $165.45 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | disk 4 GB/s | 150 | $59,507.31 (128+16) | $42,621.24 (82+16) | **$59,507.31** (128+16) | $153.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,969.99 (56+9) | $27,299.16 (46+9) | **$30,969.99** (56+9) | $238.97 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $42,151.47 (84+12) | $31,139.24 (54+12) | **$42,151.64** (84+12) | $216.83 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $53,332.95 (112+15) | $37,915.24 (70+15) | **$53,332.95** (112+15) | $205.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | nominal | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | nominal | 50 | $31,873.23 (56+12) | $28,202.56 (46+12) | **$31,873.36** (56+12) | $245.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | nominal | 75 | $42,621.63 (82+16) | $31,609.72 (52+16) | **$42,622.12** (82+16) | $219.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 0% | 25 | $27,600.27 (46+10) | $27,600.40 (46+10) | **$27,600.40** (46+10) | $425.93 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 20% | 25 | $27,299.19 (46+9) | $27,299.40 (46+9) | **$27,299.40** (46+9) | $421.29 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 20% | 50 | $39,082.83 (74+14) | $29,538.56 (48+14) | **$39,082.83** (74+14) | $301.57 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 30% | 25 | $26,998.11 (46+8) | $26,998.32 (46+8) | **$26,998.32** (46+8) | $416.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 30% | 50 | $35,110.95 (64+13) | $28,503.56 (46+13) | **$35,111.00** (64+13) | $270.92 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 50% | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 50% | 50 | $27,600.27 (46+10) | $27,600.40 (46+10) | **$27,600.40** (46+10) | $212.97 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 50% | 75 | $36,579.27 (68+13) | $28,503.56 (46+13) | **$36,579.32** (68+13) | $188.17 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 2 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 2 GB/s | 50 | $43,619.79 (88+12) | $28,202.56 (46+12) | **$43,619.92** (88+12) | $336.57 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 2 GB/s | 75 | $60,975.63 (132+16) | $31,609.72 (52+16) | **$60,976.12** (132+16) | $313.66 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 3 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 3 GB/s | 50 | $32,607.39 (58+12) | $28,202.56 (46+12) | **$32,607.52** (58+12) | $251.60 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 3 GB/s | 75 | $44,824.11 (88+16) | $31,609.72 (52+16) | **$44,824.60** (88+16) | $230.58 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 4 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 4 GB/s | 50 | $31,873.23 (56+12) | $28,202.56 (46+12) | **$31,873.36** (56+12) | $245.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 4 GB/s | 75 | $42,621.63 (82+16) | $31,609.72 (52+16) | **$42,622.12** (82+16) | $219.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,299.19 (46+9) | $27,299.40 (46+9) | **$27,299.40** (46+9) | $421.29 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $39,383.91 (74+15) | $29,839.64 (48+15) | **$39,383.91** (74+15) | $303.89 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | nominal | 25 | $25,360.71 (44+5) | $25,361.16 (44+5) | **$25,361.16** (44+5) | $391.38 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | nominal | 50 | $25,962.87 (44+7) | $25,963.16 (44+7) | **$25,963.16** (44+7) | $200.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | nominal | 75 | $29,501.67 (52+9) | $26,565.16 (44+9) | **$29,501.80** (52+9) | $151.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | nominal | 100 | $37,012.35 (70+12) | $28,936.24 (48+12) | **$37,012.35** (70+12) | $142.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | nominal | 150 | $50,697.39 (104+16) | $38,216.24 (70+16) | **$50,697.39** (104+16) | $130.39 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 0% | 25 | $25,962.87 (44+7) | $25,963.16 (44+7) | **$25,963.16** (44+7) | $400.67 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 0% | 50 | $32,005.23 (58+10) | $26,866.16 (44+10) | **$32,005.28** (58+10) | $246.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 0% | 75 | $43,186.71 (86+13) | $33,642.16 (60+13) | **$43,186.71** (86+13) | $222.15 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 20% | 25 | $25,661.79 (44+6) | $25,662.16 (44+6) | **$25,662.16** (44+6) | $396.02 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 20% | 50 | $27,299.19 (46+9) | $26,565.16 (44+9) | **$27,299.32** (46+9) | $210.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 20% | 75 | $37,012.35 (70+12) | $28,936.24 (48+12) | **$37,012.35** (70+12) | $190.39 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 20% | 100 | $45,690.27 (92+14) | $35,412.16 (64+14) | **$45,690.40** (92+14) | $176.27 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 30% | 25 | $25,360.71 (44+5) | $25,361.08 (44+5) | **$25,361.08** (44+5) | $391.37 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 30% | 50 | $26,263.95 (44+8) | $26,264.16 (44+8) | **$26,264.16** (44+8) | $202.66 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 30% | 75 | $32,739.39 (60+10) | $26,866.16 (44+10) | **$32,739.44** (60+10) | $168.41 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 30% | 100 | $40,984.23 (80+13) | $32,174.24 (56+13) | **$40,984.23** (80+13) | $158.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 50% | 25 | $25,059.63 (44+4) | $25,060.08 (44+4) | **$25,060.08** (44+4) | $386.73 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 50% | 50 | $25,962.87 (44+7) | $25,963.16 (44+7) | **$25,963.16** (44+7) | $200.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 50% | 75 | $26,263.95 (44+8) | $26,264.16 (44+8) | **$26,264.16** (44+8) | $135.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 50% | 100 | $32,005.23 (58+10) | $26,866.16 (44+10) | **$32,005.28** (58+10) | $123.48 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | cache 50% | 150 | $43,186.71 (86+13) | $33,642.16 (60+13) | **$43,186.71** (86+13) | $111.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 2 GB/s | 25 | $25,360.71 (44+5) | $25,361.16 (44+5) | **$25,361.16** (44+5) | $391.38 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 2 GB/s | 50 | $35,506.95 (70+7) | $25,963.16 (44+7) | **$35,507.24** (70+7) | $273.98 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 2 GB/s | 75 | $49,323.99 (106+9) | $26,565.16 (44+9) | **$49,324.12** (106+9) | $253.72 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 2 GB/s | 100 | $62,707.95 (140+12) | $28,936.24 (48+12) | **$62,707.95** (140+12) | $241.93 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 2 GB/s | 150 | $89,607.87 (210+16) | $38,216.24 (70+16) | **$89,607.87** (210+16) | $230.47 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 3 GB/s | 25 | $25,360.71 (44+5) | $25,361.16 (44+5) | **$25,361.16** (44+5) | $391.38 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 3 GB/s | 50 | $27,431.19 (48+7) | $25,963.16 (44+7) | **$27,431.48** (48+7) | $211.66 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 3 GB/s | 75 | $36,109.11 (70+9) | $26,565.16 (44+9) | **$36,109.24** (70+9) | $185.75 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 3 GB/s | 100 | $45,822.27 (94+12) | $28,936.24 (48+12) | **$45,822.27** (94+12) | $176.78 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 3 GB/s | 150 | $63,912.27 (140+16) | $38,216.24 (70+16) | **$63,912.27** (140+16) | $164.38 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 4 GB/s | 25 | $25,360.71 (44+5) | $25,361.16 (44+5) | **$25,361.16** (44+5) | $391.38 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 4 GB/s | 50 | $25,962.87 (44+7) | $25,963.16 (44+7) | **$25,963.16** (44+7) | $200.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 4 GB/s | 75 | $30,235.83 (54+9) | $26,565.16 (44+9) | **$30,235.96** (54+9) | $155.53 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 4 GB/s | 100 | $37,012.35 (70+12) | $28,936.24 (48+12) | **$37,012.35** (70+12) | $142.79 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | disk 4 GB/s | 150 | $51,431.55 (106+16) | $38,216.24 (70+16) | **$51,431.55** (106+16) | $132.28 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $25,661.79 (44+6) | $25,662.16 (44+6) | **$25,662.16** (44+6) | $396.02 | servers: CPU/storage model/RAM floor/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $27,299.19 (46+9) | $26,565.16 (44+9) | **$27,299.32** (46+9) | $210.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $36,278.19 (68+12) | $28,202.24 (46+12) | **$36,278.19** (68+12) | $186.62 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $45,991.35 (92+15) | $33,510.24 (58+15) | **$45,991.35** (92+15) | $177.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | nominal | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | nominal | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | nominal | 75 | $36,094.95 (68+9) | $36,095.16 (68+9) | **$36,095.16** (68+9) | $185.67 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | nominal | 100 | $45,073.95 (90+12) | $45,074.24 (90+12) | **$45,074.24** (90+12) | $173.90 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | nominal | 150 | $63,163.95 (136+16) | $63,164.24 (136+16) | **$63,164.24** (136+16) | $162.46 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 0% | 50 | $39,332.67 (76+10) | $39,333.16 (76+10) | **$39,333.16** (76+10) | $303.50 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 0% | 75 | $53,450.79 (112+13) | $53,451.16 (112+13) | **$53,451.16** (112+13) | $274.95 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 20% | 50 | $33,158.31 (60+9) | $33,158.16 (60+9) | **$33,158.31** (60+9) | $255.85 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 20% | 75 | $45,073.95 (90+12) | $45,074.24 (90+12) | **$45,074.24** (90+12) | $231.86 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 20% | 100 | $56,688.51 (120+14) | $56,688.16 (120+14) | **$56,688.51** (120+14) | $218.71 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 30% | 50 | $30,654.75 (54+8) | $30,655.16 (54+8) | **$30,655.16** (54+8) | $236.54 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 30% | 75 | $40,800.99 (80+10) | $40,801.16 (80+10) | **$40,801.16** (80+10) | $209.88 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 30% | 100 | $51,248.31 (106+13) | $51,248.24 (106+13) | **$51,248.31** (106+13) | $197.72 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 50% | 75 | $31,388.91 (56+8) | $31,389.16 (56+8) | **$31,389.16** (56+8) | $161.47 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 50% | 100 | $39,332.67 (76+10) | $39,333.16 (76+10) | **$39,333.16** (76+10) | $151.75 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | cache 50% | 150 | $53,450.79 (112+13) | $53,451.16 (112+13) | **$53,451.16** (112+13) | $137.48 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 2 GB/s | 25 | $34,890.63 (68+5) | $26,815.16 (46+5) | **$34,890.92** (68+5) | $538.44 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 2 GB/s | 50 | $60,454.23 (136+7) | $27,417.16 (46+7) | **$60,454.36** (136+7) | $466.47 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 2 GB/s | 75 | $85,283.67 (202+9) | $36,095.16 (68+9) | **$85,283.88** (202+9) | $438.70 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 2 GB/s | 100 | $111,148.35 (270+12) | $45,074.24 (90+12) | **$111,148.64** (270+12) | $428.81 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 2 GB/s | 150 | $161,541.39 (404+16) | $63,164.24 (136+16) | **$161,541.68** (404+16) | $415.49 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 3 GB/s | 50 | $43,568.55 (90+7) | $27,417.16 (46+7) | **$43,568.68** (90+7) | $336.18 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 3 GB/s | 75 | $61,056.39 (136+9) | $36,095.16 (68+9) | **$61,056.60** (136+9) | $314.08 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 3 GB/s | 100 | $78,111.15 (180+12) | $45,074.24 (90+12) | **$78,111.44** (180+12) | $301.36 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 3 GB/s | 150 | $112,352.67 (270+16) | $63,164.24 (136+16) | **$112,352.96** (270+16) | $288.97 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 4 GB/s | 50 | $35,492.79 (68+7) | $27,417.16 (46+7) | **$35,492.92** (68+7) | $273.87 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 4 GB/s | 75 | $48,575.67 (102+9) | $36,095.16 (68+9) | **$48,575.88** (102+9) | $249.88 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 4 GB/s | 100 | $61,959.63 (136+12) | $45,074.24 (90+12) | **$61,959.92** (136+12) | $239.04 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | disk 4 GB/s | 150 | $87,391.23 (202+16) | $63,164.24 (136+16) | **$87,391.52** (202+16) | $224.77 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $31,689.99 (56+9) | $30,956.16 (54+9) | **$31,690.32** (56+9) | $244.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $42,871.47 (84+12) | $41,403.24 (80+12) | **$42,871.56** (84+12) | $220.53 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $54,052.95 (112+15) | $51,850.24 (106+15) | **$54,052.95** (112+15) | $208.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | nominal | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | nominal | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | nominal | 75 | $30,221.67 (52+9) | $28,019.16 (46+9) | **$30,221.67** (52+9) | $155.46 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | nominal | 100 | $37,732.35 (70+12) | $28,922.24 (46+12) | **$37,732.35** (70+12) | $145.57 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | nominal | 150 | $51,417.39 (104+16) | $38,936.24 (70+16) | **$51,417.39** (104+16) | $132.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 0% | 50 | $32,725.23 (58+10) | $28,320.16 (46+10) | **$32,725.23** (58+10) | $252.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 0% | 75 | $43,906.71 (86+13) | $33,628.16 (58+13) | **$43,906.71** (86+13) | $225.86 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 20% | 50 | $28,019.19 (46+9) | $28,019.16 (46+9) | **$28,019.19** (46+9) | $216.20 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 20% | 75 | $37,732.35 (70+12) | $28,922.24 (46+12) | **$37,732.35** (70+12) | $194.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 20% | 100 | $46,410.27 (92+14) | $35,398.16 (62+14) | **$46,410.56** (92+14) | $179.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 30% | 50 | $27,718.11 (46+8) | $27,718.16 (46+8) | **$27,718.16** (46+8) | $213.87 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 30% | 75 | $33,459.39 (60+10) | $28,320.16 (46+10) | **$33,459.39** (60+10) | $172.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 30% | 100 | $41,704.23 (80+13) | $32,160.24 (54+13) | **$41,704.32** (80+13) | $160.90 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 50% | 75 | $27,718.11 (46+8) | $27,718.16 (46+8) | **$27,718.16** (46+8) | $142.58 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 50% | 100 | $32,725.23 (58+10) | $28,320.16 (46+10) | **$32,725.23** (58+10) | $126.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | cache 50% | 150 | $43,906.71 (86+13) | $33,628.16 (58+13) | **$43,906.71** (86+13) | $112.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 2 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 2 GB/s | 50 | $36,226.95 (70+7) | $27,417.16 (46+7) | **$36,227.08** (70+7) | $279.53 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 2 GB/s | 75 | $49,309.83 (104+9) | $28,019.16 (46+9) | **$49,309.83** (104+9) | $253.65 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 2 GB/s | 100 | $62,693.79 (138+12) | $28,922.24 (46+12) | **$62,693.79** (138+12) | $241.87 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 2 GB/s | 150 | $88,859.55 (206+16) | $38,936.24 (70+16) | **$88,859.55** (206+16) | $228.55 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 3 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 3 GB/s | 75 | $36,829.11 (70+9) | $28,019.16 (46+9) | **$36,829.11** (70+9) | $189.45 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 3 GB/s | 100 | $45,808.11 (92+12) | $28,922.24 (46+12) | **$45,808.11** (92+12) | $176.73 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 3 GB/s | 150 | $63,898.11 (138+16) | $38,936.24 (70+16) | **$63,898.11** (138+16) | $164.35 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 4 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 4 GB/s | 75 | $30,221.67 (52+9) | $28,019.16 (46+9) | **$30,221.67** (52+9) | $155.46 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 4 GB/s | 100 | $37,732.35 (70+12) | $28,922.24 (46+12) | **$37,732.35** (70+12) | $145.57 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | disk 4 GB/s | 150 | $51,417.39 (104+16) | $38,936.24 (70+16) | **$51,417.39** (104+16) | $132.25 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $28,019.19 (46+9) | $28,019.16 (46+9) | **$28,019.19** (46+9) | $216.20 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $36,998.19 (68+12) | $28,922.24 (46+12) | **$36,998.19** (68+12) | $190.32 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $46,711.35 (92+15) | $34,230.24 (58+15) | **$46,711.35** (92+15) | $180.21 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | nominal | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | nominal | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | nominal | 75 | $29,487.51 (50+9) | $28,019.16 (46+9) | **$29,487.51** (50+9) | $151.68 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | nominal | 100 | $36,264.03 (66+12) | $28,922.24 (46+12) | **$36,264.03** (66+12) | $139.91 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | nominal | 150 | $49,214.91 (98+16) | $37,468.24 (66+16) | **$49,214.91** (98+16) | $126.58 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 0% | 50 | $31,256.91 (54+10) | $28,320.16 (46+10) | **$31,256.91** (54+10) | $241.18 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 0% | 75 | $42,438.39 (82+13) | $32,894.16 (56+13) | **$42,438.39** (82+13) | $218.30 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 20% | 50 | $28,019.19 (46+9) | $28,019.16 (46+9) | **$28,019.19** (46+9) | $216.20 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 20% | 75 | $36,264.03 (66+12) | $28,922.24 (46+12) | **$36,264.03** (66+12) | $186.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 20% | 100 | $44,207.79 (86+14) | $33,929.16 (58+14) | **$44,207.79** (86+14) | $170.55 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 30% | 50 | $27,718.11 (46+8) | $27,718.16 (46+8) | **$27,718.16** (46+8) | $213.87 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 30% | 75 | $32,725.23 (58+10) | $28,320.16 (46+10) | **$32,725.23** (58+10) | $168.34 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 30% | 100 | $40,235.91 (76+13) | $31,426.24 (52+13) | **$40,236.16** (76+13) | $155.23 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 50% | 75 | $27,718.11 (46+8) | $27,718.16 (46+8) | **$27,718.16** (46+8) | $142.58 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 50% | 100 | $31,256.91 (54+10) | $28,320.16 (46+10) | **$31,256.91** (54+10) | $120.59 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | cache 50% | 150 | $42,438.39 (82+13) | $32,894.16 (56+13) | **$42,438.39** (82+13) | $109.15 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 2 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 2 GB/s | 50 | $34,758.63 (66+7) | $27,417.16 (46+7) | **$34,758.76** (66+7) | $268.20 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 2 GB/s | 75 | $47,107.35 (98+9) | $28,019.16 (46+9) | **$47,107.35** (98+9) | $242.32 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 2 GB/s | 100 | $59,757.15 (130+12) | $28,922.24 (46+12) | **$59,757.15** (130+12) | $230.54 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 2 GB/s | 150 | $85,188.75 (196+16) | $37,468.24 (66+16) | **$85,188.75** (196+16) | $219.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 3 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 3 GB/s | 75 | $35,360.79 (66+9) | $28,019.16 (46+9) | **$35,360.79** (66+9) | $181.90 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 3 GB/s | 100 | $44,339.79 (88+12) | $28,922.24 (46+12) | **$44,339.79** (88+12) | $171.06 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 3 GB/s | 150 | $60,961.47 (130+16) | $37,468.24 (66+16) | **$60,961.47** (130+16) | $156.79 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 4 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 4 GB/s | 75 | $29,487.51 (50+9) | $28,019.16 (46+9) | **$29,487.51** (50+9) | $151.68 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 4 GB/s | 100 | $36,264.03 (66+12) | $28,922.24 (46+12) | **$36,264.03** (66+12) | $139.91 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | disk 4 GB/s | 150 | $49,214.91 (98+16) | $37,468.24 (66+16) | **$49,214.91** (98+16) | $126.58 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $28,019.19 (46+9) | $28,019.16 (46+9) | **$28,019.19** (46+9) | $216.20 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $36,264.03 (66+12) | $28,922.24 (46+12) | **$36,264.03** (66+12) | $186.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $44,508.87 (86+15) | $33,496.24 (56+15) | **$44,508.87** (86+15) | $171.72 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | nominal | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | nominal | 50 | $28,922.43 (46+12) | $28,922.56 (46+12) | **$28,922.56** (46+12) | $223.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | nominal | 75 | $36,000.03 (62+16) | $30,126.72 (46+16) | **$36,000.03** (62+16) | $185.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 0% | 25 | $28,320.27 (46+10) | $28,320.40 (46+10) | **$28,320.40** (46+10) | $437.04 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 20% | 25 | $28,019.19 (46+9) | $28,019.40 (46+9) | **$28,019.40** (46+9) | $432.40 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 20% | 50 | $33,195.39 (56+14) | $29,524.56 (46+14) | **$33,195.39** (56+14) | $256.14 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 30% | 25 | $27,718.11 (46+8) | $27,718.32 (46+8) | **$27,718.32** (46+8) | $427.75 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 30% | 50 | $29,957.67 (48+13) | $29,223.56 (46+13) | **$29,957.72** (48+13) | $231.16 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 50% | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 50% | 50 | $28,320.27 (46+10) | $28,320.40 (46+10) | **$28,320.40** (46+10) | $218.52 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | cache 50% | 75 | $31,425.99 (52+13) | $29,223.56 (46+13) | **$31,426.04** (52+13) | $161.66 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 2 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 2 GB/s | 50 | $37,732.35 (70+12) | $28,922.56 (46+12) | **$37,732.48** (70+12) | $291.15 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 2 GB/s | 75 | $51,417.39 (104+16) | $30,126.72 (46+16) | **$51,417.39** (104+16) | $264.49 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 3 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 3 GB/s | 50 | $28,922.43 (46+12) | $28,922.56 (46+12) | **$28,922.56** (46+12) | $223.17 | servers: CPU/storage model/disk bandwidth/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 3 GB/s | 75 | $38,936.67 (70+16) | $30,126.72 (46+16) | **$38,936.67** (70+16) | $200.29 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 4 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 4 GB/s | 50 | $28,922.43 (46+12) | $28,922.56 (46+12) | **$28,922.56** (46+12) | $223.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | disk 4 GB/s | 75 | $36,000.03 (62+16) | $30,126.72 (46+16) | **$36,000.03** (62+16) | $185.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $28,019.19 (46+9) | $28,019.40 (46+9) | **$28,019.40** (46+9) | $432.40 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4d320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $33,496.47 (56+15) | $29,825.64 (46+15) | **$33,496.47** (56+15) | $258.46 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 75 | $36,829.11 (70+9) | $28,019.16 (46+9) | **$36,829.11** (70+9) | $189.45 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 100 | $45,808.11 (92+12) | $33,327.24 (58+12) | **$45,808.11** (92+12) | $176.73 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 150 | $63,898.11 (138+16) | $45,544.24 (88+16) | **$63,898.24** (138+16) | $164.35 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 0% | 50 | $39,332.67 (76+10) | $29,788.16 (50+10) | **$39,332.67** (76+10) | $303.49 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 0% | 75 | $54,184.95 (114+13) | $39,502.16 (74+13) | **$54,185.36** (114+13) | $278.73 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 50 | $33,892.47 (62+9) | $28,019.16 (46+9) | **$33,892.47** (62+9) | $261.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 75 | $45,808.11 (92+12) | $33,327.24 (58+12) | **$45,808.11** (92+12) | $235.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 100 | $57,422.67 (122+14) | $41,271.16 (78+14) | **$57,422.68** (122+14) | $221.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 50 | $30,654.75 (54+8) | $27,718.16 (46+8) | **$30,654.80** (54+8) | $236.53 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 75 | $40,800.99 (80+10) | $30,523.16 (52+10) | **$40,801.40** (80+10) | $209.88 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 100 | $51,982.47 (108+13) | $37,299.24 (68+13) | **$51,982.47** (108+13) | $200.55 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 75 | $32,123.07 (58+8) | $27,718.16 (46+8) | **$32,123.12** (58+8) | $165.24 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 100 | $39,332.67 (76+10) | $29,788.16 (50+10) | **$39,332.67** (76+10) | $151.75 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 150 | $54,184.95 (114+13) | $39,502.16 (74+13) | **$54,185.36** (114+13) | $139.37 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 50 | $42,834.39 (88+7) | $27,417.16 (46+7) | **$42,834.52** (88+7) | $330.51 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 75 | $59,588.07 (132+9) | $28,019.16 (46+9) | **$59,588.07** (132+9) | $306.52 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 100 | $75,908.67 (174+12) | $33,327.24 (58+12) | **$75,908.67** (174+12) | $292.86 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 150 | $109,416.03 (262+16) | $45,544.24 (88+16) | **$109,416.16** (262+16) | $281.42 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 50 | $31,821.99 (58+7) | $27,417.16 (46+7) | **$31,822.12** (58+7) | $245.54 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 75 | $43,436.55 (88+9) | $28,019.16 (46+9) | **$43,436.55** (88+9) | $223.44 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 100 | $54,618.03 (116+12) | $33,327.24 (58+12) | **$54,618.03** (116+12) | $210.72 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 150 | $77,112.99 (174+16) | $45,544.24 (88+16) | **$77,113.12** (174+16) | $198.34 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 75 | $36,829.11 (70+9) | $28,019.16 (46+9) | **$36,829.11** (70+9) | $189.45 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 100 | $45,808.11 (92+12) | $33,327.24 (58+12) | **$45,808.11** (92+12) | $176.73 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 150 | $63,898.11 (138+16) | $45,544.24 (88+16) | **$63,898.24** (138+16) | $164.35 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $33,892.47 (62+9) | $28,019.16 (46+9) | **$33,892.47** (62+9) | $261.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $45,808.11 (92+12) | $33,327.24 (58+12) | **$45,808.11** (92+12) | $235.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $57,723.75 (122+15) | $40,104.24 (74+15) | **$57,724.08** (122+15) | $222.70 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | nominal | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | nominal | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | nominal | 75 | $32,424.15 (58+9) | $28,019.16 (46+9) | **$32,424.15** (58+9) | $166.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | nominal | 100 | $40,668.99 (78+12) | $31,125.24 (52+12) | **$40,669.32** (78+12) | $156.90 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | nominal | 150 | $55,822.35 (116+16) | $41,139.24 (76+16) | **$55,822.44** (116+16) | $143.58 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 0% | 50 | $34,927.71 (64+10) | $28,320.16 (46+10) | **$34,927.71** (64+10) | $269.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 0% | 75 | $47,577.51 (96+13) | $35,831.16 (64+13) | **$47,577.72** (96+13) | $244.74 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 20% | 50 | $30,221.67 (52+9) | $28,019.16 (46+9) | **$30,221.67** (52+9) | $233.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 20% | 75 | $40,668.99 (78+12) | $31,125.24 (52+12) | **$40,669.32** (78+12) | $209.20 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 20% | 100 | $50,815.23 (104+14) | $37,600.16 (68+14) | **$50,815.23** (104+14) | $196.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 30% | 50 | $27,718.11 (46+8) | $27,718.16 (46+8) | **$27,718.16** (46+8) | $213.87 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 30% | 75 | $36,396.03 (68+10) | $28,320.16 (46+10) | **$36,396.03** (68+10) | $187.22 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 30% | 100 | $45,375.03 (90+13) | $34,362.24 (60+13) | **$45,375.03** (90+13) | $175.06 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 50% | 75 | $28,452.27 (48+8) | $27,718.16 (46+8) | **$28,452.32** (48+8) | $146.36 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 50% | 100 | $34,927.71 (64+10) | $28,320.16 (46+10) | **$34,927.71** (64+10) | $134.75 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | cache 50% | 150 | $47,577.51 (96+13) | $35,831.16 (64+13) | **$47,577.72** (96+13) | $122.37 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 2 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 2 GB/s | 50 | $38,429.43 (76+7) | $27,417.16 (46+7) | **$38,429.56** (76+7) | $296.52 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 2 GB/s | 75 | $52,980.63 (114+9) | $28,019.16 (46+9) | **$52,980.63** (114+9) | $272.53 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 2 GB/s | 100 | $67,832.91 (152+12) | $31,125.24 (52+12) | **$67,833.24** (152+12) | $261.70 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 2 GB/s | 150 | $96,201.15 (226+16) | $41,139.24 (76+16) | **$96,201.24** (226+16) | $247.43 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 3 GB/s | 50 | $29,619.51 (52+7) | $27,417.16 (46+7) | **$29,619.64** (52+7) | $228.55 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 3 GB/s | 75 | $39,031.59 (76+9) | $28,019.16 (46+9) | **$39,031.59** (76+9) | $200.78 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 3 GB/s | 100 | $49,478.91 (102+12) | $31,125.24 (52+12) | **$49,479.24** (102+12) | $190.89 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 3 GB/s | 150 | $69,037.23 (152+16) | $41,139.24 (76+16) | **$69,037.32** (152+16) | $177.57 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 4 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 4 GB/s | 75 | $32,424.15 (58+9) | $28,019.16 (46+9) | **$32,424.15** (58+9) | $166.79 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 4 GB/s | 100 | $40,668.99 (78+12) | $31,125.24 (52+12) | **$40,669.32** (78+12) | $156.90 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | disk 4 GB/s | 150 | $55,822.35 (116+16) | $41,139.24 (76+16) | **$55,822.44** (116+16) | $143.58 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,221.67 (52+9) | $28,019.16 (46+9) | **$30,221.67** (52+9) | $233.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $40,668.99 (78+12) | $30,391.24 (50+12) | **$40,669.48** (78+12) | $209.21 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b1 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $50,382.15 (102+15) | $36,433.24 (64+15) | **$50,382.28** (102+15) | $194.38 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | nominal | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | nominal | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | nominal | 75 | $34,626.63 (64+9) | $28,019.16 (46+9) | **$34,626.63** (64+9) | $178.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | nominal | 100 | $43,605.63 (86+12) | $31,859.24 (54+12) | **$43,605.80** (86+12) | $168.23 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | nominal | 150 | $60,227.31 (128+16) | $43,341.24 (82+16) | **$60,227.31** (128+16) | $154.91 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 0% | 50 | $37,864.35 (72+10) | $28,320.16 (46+10) | **$37,864.35** (72+10) | $292.16 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 0% | 75 | $51,248.31 (106+13) | $37,299.16 (68+13) | **$51,248.31** (106+13) | $263.62 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 20% | 50 | $32,424.15 (58+9) | $28,019.16 (46+9) | **$32,424.15** (58+9) | $250.19 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 20% | 75 | $43,605.63 (86+12) | $31,859.24 (54+12) | **$43,605.80** (86+12) | $224.31 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 20% | 100 | $54,486.03 (114+14) | $39,069.16 (72+14) | **$54,486.52** (114+14) | $210.21 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 30% | 50 | $29,186.43 (50+8) | $27,718.16 (46+8) | **$29,186.48** (50+8) | $225.20 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 30% | 75 | $38,598.51 (74+10) | $29,054.16 (48+10) | **$38,598.51** (74+10) | $198.55 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 30% | 100 | $49,045.83 (100+13) | $35,831.24 (64+13) | **$49,046.12** (100+13) | $189.22 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 50% | 75 | $30,654.75 (54+8) | $27,718.16 (46+8) | **$30,654.80** (54+8) | $157.69 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 50% | 100 | $37,864.35 (72+10) | $28,320.16 (46+10) | **$37,864.35** (72+10) | $146.08 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | cache 50% | 150 | $51,248.31 (106+13) | $37,299.16 (68+13) | **$51,248.31** (106+13) | $131.81 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 2 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 2 GB/s | 50 | $40,631.91 (82+7) | $27,417.16 (46+7) | **$40,632.04** (82+7) | $313.52 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 2 GB/s | 75 | $55,917.27 (122+9) | $28,019.16 (46+9) | **$55,917.27** (122+9) | $287.64 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 2 GB/s | 100 | $71,503.71 (162+12) | $31,859.24 (54+12) | **$71,503.88** (162+12) | $275.86 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 2 GB/s | 150 | $102,074.43 (242+16) | $43,341.24 (82+16) | **$102,074.43** (242+16) | $262.54 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 3 GB/s | 50 | $30,353.67 (54+7) | $27,417.16 (46+7) | **$30,353.80** (54+7) | $234.21 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 3 GB/s | 75 | $41,234.07 (82+9) | $28,019.16 (46+9) | **$41,234.07** (82+9) | $212.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 3 GB/s | 100 | $51,681.39 (108+12) | $31,859.24 (54+12) | **$51,681.56** (108+12) | $199.39 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 3 GB/s | 150 | $72,708.03 (162+16) | $43,341.24 (82+16) | **$72,708.03** (162+16) | $187.01 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 4 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 4 GB/s | 75 | $34,626.63 (64+9) | $28,019.16 (46+9) | **$34,626.63** (64+9) | $178.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 4 GB/s | 100 | $43,605.63 (86+12) | $31,859.24 (54+12) | **$43,605.80** (86+12) | $168.23 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | disk 4 GB/s | 150 | $60,227.31 (128+16) | $43,341.24 (82+16) | **$60,227.31** (128+16) | $154.91 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $31,689.99 (56+9) | $28,019.16 (46+9) | **$31,689.99** (56+9) | $244.52 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $42,871.47 (84+12) | $31,859.24 (54+12) | **$42,871.64** (84+12) | $220.53 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b2 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $54,052.95 (112+15) | $38,635.24 (70+15) | **$54,052.95** (112+15) | $208.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | nominal | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | nominal | 50 | $32,593.23 (56+12) | $28,922.56 (46+12) | **$32,593.36** (56+12) | $251.49 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | nominal | 75 | $43,341.63 (82+16) | $32,329.72 (52+16) | **$43,342.12** (82+16) | $222.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 0% | 25 | $28,320.27 (46+10) | $28,320.40 (46+10) | **$28,320.40** (46+10) | $437.04 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 20% | 25 | $28,019.19 (46+9) | $28,019.40 (46+9) | **$28,019.40** (46+9) | $432.40 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 20% | 50 | $39,802.83 (74+14) | $30,258.56 (48+14) | **$39,802.83** (74+14) | $307.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 30% | 25 | $27,718.11 (46+8) | $27,718.32 (46+8) | **$27,718.32** (46+8) | $427.75 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 30% | 50 | $35,830.95 (64+13) | $29,223.56 (46+13) | **$35,831.00** (64+13) | $276.47 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 50% | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 50% | 50 | $28,320.27 (46+10) | $28,320.40 (46+10) | **$28,320.40** (46+10) | $218.52 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 50% | 75 | $37,299.27 (68+13) | $29,223.56 (46+13) | **$37,299.32** (68+13) | $191.87 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 2 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 2 GB/s | 50 | $44,339.79 (88+12) | $28,922.56 (46+12) | **$44,339.92** (88+12) | $342.13 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 2 GB/s | 75 | $61,695.63 (132+16) | $32,329.72 (52+16) | **$61,696.12** (132+16) | $317.37 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 3 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 3 GB/s | 50 | $33,327.39 (58+12) | $28,922.56 (46+12) | **$33,327.52** (58+12) | $257.16 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 3 GB/s | 75 | $45,544.11 (88+16) | $32,329.72 (52+16) | **$45,544.60** (88+16) | $234.28 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 4 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 4 GB/s | 50 | $32,593.23 (56+12) | $28,922.56 (46+12) | **$32,593.36** (56+12) | $251.49 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 4 GB/s | 75 | $43,341.63 (82+16) | $32,329.72 (52+16) | **$43,342.12** (82+16) | $222.95 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $28,019.19 (46+9) | $28,019.40 (46+9) | **$28,019.40** (46+9) | $432.40 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $40,103.91 (74+15) | $30,559.64 (48+15) | **$40,103.91** (74+15) | $309.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | nominal | 25 | $26,080.71 (44+5) | $26,081.16 (44+5) | **$26,081.16** (44+5) | $402.49 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | nominal | 50 | $26,682.87 (44+7) | $26,683.16 (44+7) | **$26,683.16** (44+7) | $205.89 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | nominal | 75 | $30,221.67 (52+9) | $27,285.16 (44+9) | **$30,221.80** (52+9) | $155.46 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | nominal | 100 | $37,732.35 (70+12) | $29,656.24 (48+12) | **$37,732.35** (70+12) | $145.57 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | nominal | 150 | $51,417.39 (104+16) | $38,936.24 (70+16) | **$51,417.39** (104+16) | $132.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 0% | 25 | $26,682.87 (44+7) | $26,683.16 (44+7) | **$26,683.16** (44+7) | $411.78 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 0% | 50 | $32,725.23 (58+10) | $27,586.16 (44+10) | **$32,725.28** (58+10) | $252.51 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 0% | 75 | $43,906.71 (86+13) | $34,362.16 (60+13) | **$43,906.71** (86+13) | $225.86 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 20% | 25 | $26,381.79 (44+6) | $26,382.16 (44+6) | **$26,382.16** (44+6) | $407.13 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 20% | 50 | $28,019.19 (46+9) | $27,285.16 (44+9) | **$28,019.32** (46+9) | $216.20 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 20% | 75 | $37,732.35 (70+12) | $29,656.24 (48+12) | **$37,732.35** (70+12) | $194.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 20% | 100 | $46,410.27 (92+14) | $36,132.16 (64+14) | **$46,410.40** (92+14) | $179.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 30% | 25 | $26,080.71 (44+5) | $26,081.08 (44+5) | **$26,081.08** (44+5) | $402.49 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 30% | 50 | $26,983.95 (44+8) | $26,984.16 (44+8) | **$26,984.16** (44+8) | $208.21 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 30% | 75 | $33,459.39 (60+10) | $27,586.16 (44+10) | **$33,459.44** (60+10) | $172.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 30% | 100 | $41,704.23 (80+13) | $32,894.24 (56+13) | **$41,704.23** (80+13) | $160.90 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 50% | 25 | $25,779.63 (44+4) | $25,780.08 (44+4) | **$25,780.08** (44+4) | $397.84 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 50% | 50 | $26,682.87 (44+7) | $26,683.16 (44+7) | **$26,683.16** (44+7) | $205.89 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 50% | 75 | $26,983.95 (44+8) | $26,984.16 (44+8) | **$26,984.16** (44+8) | $138.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 50% | 100 | $32,725.23 (58+10) | $27,586.16 (44+10) | **$32,725.28** (58+10) | $126.25 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | cache 50% | 150 | $43,906.71 (86+13) | $34,362.16 (60+13) | **$43,906.71** (86+13) | $112.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 2 GB/s | 25 | $26,080.71 (44+5) | $26,081.16 (44+5) | **$26,081.16** (44+5) | $402.49 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 2 GB/s | 50 | $36,226.95 (70+7) | $26,683.16 (44+7) | **$36,227.24** (70+7) | $279.53 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 2 GB/s | 75 | $50,043.99 (106+9) | $27,285.16 (44+9) | **$50,044.12** (106+9) | $257.43 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 2 GB/s | 100 | $63,427.95 (140+12) | $29,656.24 (48+12) | **$63,427.95** (140+12) | $244.71 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 2 GB/s | 150 | $90,327.87 (210+16) | $38,936.24 (70+16) | **$90,327.87** (210+16) | $232.32 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 3 GB/s | 25 | $26,080.71 (44+5) | $26,081.16 (44+5) | **$26,081.16** (44+5) | $402.49 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 3 GB/s | 50 | $28,151.19 (48+7) | $26,683.16 (44+7) | **$28,151.48** (48+7) | $217.22 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 3 GB/s | 75 | $36,829.11 (70+9) | $27,285.16 (44+9) | **$36,829.24** (70+9) | $189.45 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 3 GB/s | 100 | $46,542.27 (94+12) | $29,656.24 (48+12) | **$46,542.27** (94+12) | $179.56 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 3 GB/s | 150 | $64,632.27 (140+16) | $38,936.24 (70+16) | **$64,632.27** (140+16) | $166.24 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 4 GB/s | 25 | $26,080.71 (44+5) | $26,081.16 (44+5) | **$26,081.16** (44+5) | $402.49 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 4 GB/s | 50 | $26,682.87 (44+7) | $26,683.16 (44+7) | **$26,683.16** (44+7) | $205.89 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 4 GB/s | 75 | $30,955.83 (54+9) | $27,285.16 (44+9) | **$30,955.96** (54+9) | $159.24 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 4 GB/s | 100 | $37,732.35 (70+12) | $29,656.24 (48+12) | **$37,732.35** (70+12) | $145.57 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | disk 4 GB/s | 150 | $52,151.55 (106+16) | $38,936.24 (70+16) | **$52,151.55** (106+16) | $134.13 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,381.79 (44+6) | $26,382.16 (44+6) | **$26,382.16** (44+6) | $407.13 | servers: CPU/storage model/RAM floor/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $28,019.19 (46+9) | $27,285.16 (44+9) | **$28,019.32** (46+9) | $216.20 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $36,998.19 (68+12) | $28,922.24 (46+12) | **$36,998.19** (68+12) | $190.32 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $46,711.35 (92+15) | $34,230.24 (58+15) | **$46,711.35** (92+15) | $180.21 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
