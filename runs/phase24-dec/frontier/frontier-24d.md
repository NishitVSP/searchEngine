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
| legacy | m4b | nominal | 75 | $36,301.11 (62+9) | $30,428.16 (46+9) | **$36,301.44** (62+9) | $186.74 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 100 | $44,545.95 (82+12) | $35,002.24 (56+12) | **$44,546.32** (82+12) | $171.86 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | nominal | 150 | $60,433.47 (122+16) | $45,750.24 (82+16) | **$60,433.47** (122+16) | $155.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 0% | 25 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $460.28 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 0% | 50 | $38,804.67 (68+10) | $30,729.16 (46+10) | **$38,804.92** (68+10) | $299.42 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 0% | 75 | $52,188.63 (102+13) | $39,708.16 (68+13) | **$52,188.88** (102+13) | $268.46 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 50 | $33,364.47 (54+9) | $30,428.16 (46+9) | **$33,364.80** (54+9) | $257.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 75 | $44,545.95 (82+12) | $35,002.24 (56+12) | **$44,546.32** (82+12) | $229.15 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 20% | 100 | $54,692.19 (108+14) | $42,211.16 (74+14) | **$54,692.19** (108+14) | $211.00 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 25 | $29,223.51 (46+5) | $29,223.08 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 50 | $30,860.91 (48+8) | $30,127.16 (46+8) | **$30,861.32** (48+8) | $238.13 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 75 | $40,272.99 (72+10) | $31,463.16 (48+10) | **$40,273.08** (72+10) | $207.17 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 30% | 100 | $49,986.15 (96+13) | $38,239.24 (64+13) | **$49,986.15** (96+13) | $192.85 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 25 | $28,922.43 (46+4) | $28,922.08 (46+4) | **$28,922.43** (46+4) | $446.33 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 75 | $32,329.23 (52+8) | $30,127.16 (46+8) | **$32,329.64** (52+8) | $166.30 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 100 | $38,804.67 (68+10) | $30,729.16 (46+10) | **$38,804.92** (68+10) | $149.71 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | cache 50% | 150 | $52,188.63 (102+13) | $39,708.16 (68+13) | **$52,188.88** (102+13) | $134.23 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 50 | $43,040.55 (82+7) | $29,826.16 (46+7) | **$43,041.04** (82+7) | $332.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 75 | $58,325.91 (122+9) | $30,428.16 (46+9) | **$58,326.24** (122+9) | $300.03 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 100 | $74,646.51 (164+12) | $35,002.24 (56+12) | **$74,646.88** (164+12) | $287.99 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 2 GB/s | 150 | $105,217.23 (244+16) | $45,750.24 (82+16) | **$105,217.23** (244+16) | $270.62 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 50 | $33,496.47 (56+7) | $29,826.16 (46+7) | **$33,496.96** (56+7) | $258.46 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 75 | $43,642.71 (82+9) | $30,428.16 (46+9) | **$43,643.04** (82+9) | $224.50 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 100 | $54,824.19 (110+12) | $35,002.24 (56+12) | **$54,824.56** (110+12) | $211.51 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 3 GB/s | 150 | $75,850.83 (164+16) | $45,750.24 (82+16) | **$75,850.83** (164+16) | $195.09 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 25 | $29,223.51 (46+5) | $29,223.16 (46+5) | **$29,223.51** (46+5) | $450.98 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 50 | $29,825.67 (46+7) | $29,826.16 (46+7) | **$29,826.16** (46+7) | $230.14 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 75 | $36,301.11 (62+9) | $30,428.16 (46+9) | **$36,301.44** (62+9) | $186.74 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 100 | $44,545.95 (82+12) | $35,002.24 (56+12) | **$44,546.32** (82+12) | $171.86 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | disk 4 GB/s | 150 | $60,433.47 (122+16) | $45,750.24 (82+16) | **$60,433.47** (122+16) | $155.44 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $29,524.59 (46+6) | $29,524.16 (46+6) | **$29,524.59** (46+6) | $455.63 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $33,364.47 (54+9) | $30,428.16 (46+9) | **$33,364.80** (54+9) | $257.44 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $44,545.95 (82+12) | $33,533.24 (52+12) | **$44,545.95** (82+12) | $229.15 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $54,993.27 (108+15) | $40,310.24 (68+15) | **$54,993.44** (108+15) | $212.17 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | nominal | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | nominal | 50 | $32,799.39 (50+12) | $31,331.56 (46+12) | **$32,799.88** (50+12) | $253.09 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | nominal | 75 | $42,813.63 (74+16) | $33,269.72 (48+16) | **$42,813.80** (74+16) | $220.24 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 0% | 25 | $30,728.91 (46+10) | $30,729.40 (46+10) | **$30,729.40** (46+10) | $474.22 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 20% | 25 | $30,427.83 (46+9) | $30,427.40 (46+9) | **$30,427.83** (46+9) | $469.57 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 20% | 50 | $39,274.83 (66+14) | $31,933.56 (46+14) | **$39,275.16** (66+14) | $303.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 30% | 25 | $30,126.75 (46+8) | $30,126.32 (46+8) | **$30,126.75** (46+8) | $464.92 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 30% | 50 | $36,037.11 (58+13) | $31,632.56 (46+13) | **$36,037.52** (58+13) | $278.07 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 50% | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 50% | 50 | $30,728.91 (46+10) | $30,729.40 (46+10) | **$30,729.40** (46+10) | $237.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | cache 50% | 75 | $37,505.43 (62+13) | $31,632.56 (46+13) | **$37,505.84** (62+13) | $192.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 2 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 2 GB/s | 50 | $44,545.95 (82+12) | $31,331.56 (46+12) | **$44,546.44** (82+12) | $343.72 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 2 GB/s | 75 | $60,433.47 (122+16) | $33,269.72 (48+16) | **$60,433.64** (122+16) | $310.87 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 3 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 3 GB/s | 50 | $35,001.87 (56+12) | $31,331.56 (46+12) | **$35,002.36** (56+12) | $270.08 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 3 GB/s | 75 | $45,750.27 (82+16) | $33,269.72 (48+16) | **$45,750.44** (82+16) | $235.34 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 4 GB/s | 25 | $29,825.67 (46+7) | $29,825.32 (46+7) | **$29,825.67** (46+7) | $460.27 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 4 GB/s | 50 | $32,799.39 (50+12) | $31,331.56 (46+12) | **$32,799.88** (50+12) | $253.09 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | disk 4 GB/s | 75 | $42,813.63 (74+16) | $33,269.72 (48+16) | **$42,813.80** (74+16) | $220.24 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $30,427.83 (46+9) | $30,427.40 (46+9) | **$30,427.83** (46+9) | $469.57 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| legacy | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $38,841.75 (64+15) | $32,234.64 (46+15) | **$38,842.08** (64+15) | $299.71 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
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
| fixed | m4b | nominal | 75 | $33,172.47 (62+9) | $27,299.16 (46+9) | **$33,172.47** (62+9) | $170.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 100 | $41,417.31 (82+12) | $31,873.24 (56+12) | **$41,417.32** (82+12) | $159.79 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | nominal | 150 | $57,304.83 (122+16) | $42,621.24 (82+16) | **$57,304.83** (122+16) | $147.39 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 0% | 25 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $411.99 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 0% | 50 | $35,676.03 (68+10) | $27,600.16 (46+10) | **$35,676.03** (68+10) | $275.28 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 0% | 75 | $49,059.99 (102+13) | $36,579.16 (68+13) | **$49,059.99** (102+13) | $252.37 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 50 | $30,235.83 (54+9) | $27,299.16 (46+9) | **$30,235.83** (54+9) | $233.30 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 75 | $41,417.31 (82+12) | $31,873.24 (56+12) | **$41,417.32** (82+12) | $213.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 20% | 100 | $51,563.55 (108+14) | $39,083.16 (74+14) | **$51,563.88** (108+14) | $198.93 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 25 | $26,094.87 (46+5) | $26,095.08 (46+5) | **$26,095.08** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 50 | $27,732.27 (48+8) | $26,998.16 (46+8) | **$27,732.32** (48+8) | $213.98 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 75 | $37,144.35 (72+10) | $28,334.16 (48+10) | **$37,144.35** (72+10) | $191.07 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 30% | 100 | $46,857.51 (96+13) | $35,111.24 (64+13) | **$46,857.80** (96+13) | $180.78 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 25 | $25,793.79 (46+4) | $25,794.08 (46+4) | **$25,794.08** (46+4) | $398.06 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 75 | $29,200.59 (52+8) | $26,998.16 (46+8) | **$29,200.64** (52+8) | $150.21 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 100 | $35,676.03 (68+10) | $27,600.16 (46+10) | **$35,676.03** (68+10) | $137.64 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | cache 50% | 150 | $49,059.99 (102+13) | $36,579.16 (68+13) | **$49,059.99** (102+13) | $126.18 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 50 | $39,911.91 (82+7) | $26,697.16 (46+7) | **$39,912.04** (82+7) | $307.96 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 75 | $55,197.27 (122+9) | $27,299.16 (46+9) | **$55,197.27** (122+9) | $283.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 100 | $71,517.87 (164+12) | $31,873.24 (56+12) | **$71,517.88** (164+12) | $275.92 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 2 GB/s | 150 | $102,088.59 (244+16) | $42,621.24 (82+16) | **$102,088.59** (244+16) | $262.57 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 50 | $30,367.83 (56+7) | $26,697.16 (46+7) | **$30,367.96** (56+7) | $234.32 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 75 | $40,514.07 (82+9) | $27,299.16 (46+9) | **$40,514.07** (82+9) | $208.41 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 100 | $51,695.55 (110+12) | $31,873.24 (56+12) | **$51,695.56** (110+12) | $199.44 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 3 GB/s | 150 | $72,722.19 (164+16) | $42,621.24 (82+16) | **$72,722.19** (164+16) | $187.04 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 25 | $26,094.87 (46+5) | $26,095.16 (46+5) | **$26,095.16** (46+5) | $402.70 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 50 | $26,697.03 (46+7) | $26,697.16 (46+7) | **$26,697.16** (46+7) | $206.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 75 | $33,172.47 (62+9) | $27,299.16 (46+9) | **$33,172.47** (62+9) | $170.64 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 100 | $41,417.31 (82+12) | $31,873.24 (56+12) | **$41,417.32** (82+12) | $159.79 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | disk 4 GB/s | 150 | $57,304.83 (122+16) | $42,621.24 (82+16) | **$57,304.83** (122+16) | $147.39 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $26,395.95 (46+6) | $26,396.16 (46+6) | **$26,396.16** (46+6) | $407.35 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,235.83 (54+9) | $27,299.16 (46+9) | **$30,235.83** (54+9) | $233.30 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $41,417.31 (82+12) | $30,405.24 (52+12) | **$41,417.64** (82+12) | $213.05 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $51,864.63 (108+15) | $37,181.24 (68+15) | **$51,864.63** (108+15) | $200.10 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | nominal | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | nominal | 50 | $29,670.75 (50+12) | $28,202.56 (46+12) | **$29,670.88** (50+12) | $228.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | nominal | 75 | $39,684.99 (74+16) | $30,140.72 (48+16) | **$39,684.99** (74+16) | $204.14 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 0% | 25 | $27,600.27 (46+10) | $27,600.40 (46+10) | **$27,600.40** (46+10) | $425.93 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 20% | 25 | $27,299.19 (46+9) | $27,299.40 (46+9) | **$27,299.40** (46+9) | $421.29 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 20% | 50 | $36,146.19 (66+14) | $28,804.56 (46+14) | **$36,146.19** (66+14) | $278.91 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 30% | 25 | $26,998.11 (46+8) | $26,998.32 (46+8) | **$26,998.32** (46+8) | $416.64 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 30% | 50 | $32,908.47 (58+13) | $28,503.56 (46+13) | **$32,908.52** (58+13) | $253.92 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 50% | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 50% | 50 | $27,600.27 (46+10) | $27,600.40 (46+10) | **$27,600.40** (46+10) | $212.97 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | cache 50% | 75 | $34,376.79 (62+13) | $28,503.56 (46+13) | **$34,376.84** (62+13) | $176.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 2 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 2 GB/s | 50 | $41,417.31 (82+12) | $28,202.56 (46+12) | **$41,417.44** (82+12) | $319.58 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 2 GB/s | 75 | $57,304.83 (122+16) | $30,140.72 (48+16) | **$57,304.83** (122+16) | $294.78 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 3 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 3 GB/s | 50 | $31,873.23 (56+12) | $28,202.56 (46+12) | **$31,873.36** (56+12) | $245.94 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 3 GB/s | 75 | $42,621.63 (82+16) | $30,140.72 (48+16) | **$42,621.63** (82+16) | $219.25 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 4 GB/s | 25 | $26,697.03 (46+7) | $26,697.32 (46+7) | **$26,697.32** (46+7) | $412.00 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 4 GB/s | 50 | $29,670.75 (50+12) | $28,202.56 (46+12) | **$29,670.88** (50+12) | $228.94 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | disk 4 GB/s | 75 | $39,684.99 (74+16) | $30,140.72 (48+16) | **$39,684.99** (74+16) | $204.14 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,299.19 (46+9) | $27,299.40 (46+9) | **$27,299.40** (46+9) | $421.29 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| fixed | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $35,713.11 (64+15) | $29,105.64 (46+15) | **$35,713.11** (64+15) | $275.56 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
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
| reserve | m4b | nominal | 75 | $33,892.47 (62+9) | $28,019.16 (46+9) | **$33,892.47** (62+9) | $174.34 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 100 | $42,137.31 (82+12) | $32,593.24 (56+12) | **$42,137.32** (82+12) | $162.57 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | nominal | 150 | $58,024.83 (122+16) | $43,341.24 (82+16) | **$58,024.83** (122+16) | $149.24 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 0% | 25 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $423.10 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 0% | 50 | $36,396.03 (68+10) | $28,320.16 (46+10) | **$36,396.03** (68+10) | $280.83 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 0% | 75 | $49,779.99 (102+13) | $37,299.16 (68+13) | **$49,779.99** (102+13) | $256.07 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 50 | $30,955.83 (54+9) | $28,019.16 (46+9) | **$30,955.83** (54+9) | $238.86 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 75 | $42,137.31 (82+12) | $32,593.24 (56+12) | **$42,137.32** (82+12) | $216.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 20% | 100 | $52,283.55 (108+14) | $39,803.16 (74+14) | **$52,283.88** (108+14) | $201.71 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 25 | $26,814.87 (46+5) | $26,815.08 (46+5) | **$26,815.08** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 50 | $28,452.27 (48+8) | $27,718.16 (46+8) | **$28,452.32** (48+8) | $219.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 75 | $37,864.35 (72+10) | $29,054.16 (48+10) | **$37,864.35** (72+10) | $194.78 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 30% | 100 | $47,577.51 (96+13) | $35,831.24 (64+13) | **$47,577.80** (96+13) | $183.56 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 25 | $26,513.79 (46+4) | $26,514.08 (46+4) | **$26,514.08** (46+4) | $409.17 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 75 | $29,920.59 (52+8) | $27,718.16 (46+8) | **$29,920.64** (52+8) | $153.91 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 100 | $36,396.03 (68+10) | $28,320.16 (46+10) | **$36,396.03** (68+10) | $140.42 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | cache 50% | 150 | $49,779.99 (102+13) | $37,299.16 (68+13) | **$49,779.99** (102+13) | $128.03 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 50 | $40,631.91 (82+7) | $27,417.16 (46+7) | **$40,632.04** (82+7) | $313.52 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 75 | $55,917.27 (122+9) | $28,019.16 (46+9) | **$55,917.27** (122+9) | $287.64 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 100 | $72,237.87 (164+12) | $32,593.24 (56+12) | **$72,237.88** (164+12) | $278.70 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 2 GB/s | 150 | $102,808.59 (244+16) | $43,341.24 (82+16) | **$102,808.59** (244+16) | $264.43 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 50 | $31,087.83 (56+7) | $27,417.16 (46+7) | **$31,087.96** (56+7) | $239.88 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 75 | $41,234.07 (82+9) | $28,019.16 (46+9) | **$41,234.07** (82+9) | $212.11 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 100 | $52,415.55 (110+12) | $32,593.24 (56+12) | **$52,415.56** (110+12) | $202.22 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 3 GB/s | 150 | $73,442.19 (164+16) | $43,341.24 (82+16) | **$73,442.19** (164+16) | $188.89 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 25 | $26,814.87 (46+5) | $26,815.16 (46+5) | **$26,815.16** (46+5) | $413.81 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 50 | $27,417.03 (46+7) | $27,417.16 (46+7) | **$27,417.16** (46+7) | $211.55 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 75 | $33,892.47 (62+9) | $28,019.16 (46+9) | **$33,892.47** (62+9) | $174.34 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 100 | $42,137.31 (82+12) | $32,593.24 (56+12) | **$42,137.32** (82+12) | $162.57 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | disk 4 GB/s | 150 | $58,024.83 (122+16) | $43,341.24 (82+16) | **$58,024.83** (122+16) | $149.24 | servers: CPU/storage model/disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $27,115.95 (46+6) | $27,116.16 (46+6) | **$27,116.16** (46+6) | $418.46 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $30,955.83 (54+9) | $28,019.16 (46+9) | **$30,955.83** (54+9) | $238.86 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 75 | $42,137.31 (82+12) | $31,125.24 (52+12) | **$42,137.64** (82+12) | $216.76 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 100 | $52,584.63 (108+15) | $37,901.24 (68+15) | **$52,584.63** (108+15) | $202.87 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | nominal | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | nominal | 50 | $30,390.75 (50+12) | $28,922.56 (46+12) | **$30,390.88** (50+12) | $234.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | nominal | 75 | $40,404.99 (74+16) | $30,860.72 (48+16) | **$40,404.99** (74+16) | $207.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 0% | 25 | $28,320.27 (46+10) | $28,320.40 (46+10) | **$28,320.40** (46+10) | $437.04 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 20% | 25 | $28,019.19 (46+9) | $28,019.40 (46+9) | **$28,019.40** (46+9) | $432.40 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 20% | 50 | $36,866.19 (66+14) | $29,524.56 (46+14) | **$36,866.19** (66+14) | $284.46 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 30% | 25 | $27,718.11 (46+8) | $27,718.32 (46+8) | **$27,718.32** (46+8) | $427.75 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 30% | 50 | $33,628.47 (58+13) | $29,223.56 (46+13) | **$33,628.52** (58+13) | $259.48 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 50% | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 50% | 50 | $28,320.27 (46+10) | $28,320.40 (46+10) | **$28,320.40** (46+10) | $218.52 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | cache 50% | 75 | $35,096.79 (62+13) | $29,223.56 (46+13) | **$35,096.84** (62+13) | $180.54 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 2 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 2 GB/s | 50 | $42,137.31 (82+12) | $28,922.56 (46+12) | **$42,137.44** (82+12) | $325.13 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 2 GB/s | 75 | $58,024.83 (122+16) | $30,860.72 (48+16) | **$58,024.83** (122+16) | $298.48 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 3 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 3 GB/s | 50 | $32,593.23 (56+12) | $28,922.56 (46+12) | **$32,593.36** (56+12) | $251.49 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 3 GB/s | 75 | $43,341.63 (82+16) | $30,860.72 (48+16) | **$43,341.63** (82+16) | $222.95 | servers: disk bandwidth; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 4 GB/s | 25 | $27,417.03 (46+7) | $27,417.32 (46+7) | **$27,417.32** (46+7) | $423.11 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 4 GB/s | 50 | $30,390.75 (50+12) | $28,922.56 (46+12) | **$30,390.88** (50+12) | $234.50 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | disk 4 GB/s | 75 | $40,404.99 (74+16) | $30,860.72 (48+16) | **$40,404.99** (74+16) | $207.84 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 25 | $28,019.19 (46+9) | $28,019.40 (46+9) | **$28,019.40** (46+9) | $432.40 | servers: CPU/storage model/placement; GPUs: queue (bursty peak, one GPU down) |
| reserve | m4b320 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 50 | $36,433.11 (64+15) | $29,825.64 (46+15) | **$36,433.11** (64+15) | $281.12 | servers: CPU/storage model; GPUs: queue (bursty peak, one GPU down) |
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
