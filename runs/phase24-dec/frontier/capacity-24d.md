| Profile | Architecture | Scenario | Max avg q/s under $30k, view A | view B |
|---|---|---|---:|---:|
| legacy | m16 | nominal | 51.5 | 51.5 |
| legacy | m16 | cache 0% | 30.9 | 30.9 |
| legacy | m16 | cache 20% | 38.6 | 38.6 |
| legacy | m16 | cache 30% | 44.1 | 44.1 |
| legacy | m16 | cache 50% | 61.8 | 61.8 |
| legacy | m16 | disk 2 GB/s | 17.9 | 51.5 |
| legacy | m16 | disk 3 GB/s | 26.8 | 51.5 |
| legacy | m16 | disk 4 GB/s | 34.3 | 51.5 |
| legacy | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 35.4 | 35.4 |
| legacy | m4 | nominal | 53.4 | 53.4 |
| legacy | m4 | cache 0% | 32.0 | 32.0 |
| legacy | m4 | cache 20% | 40.0 | 40.0 |
| legacy | m4 | cache 30% | 45.8 | 45.8 |
| legacy | m4 | cache 50% | 64.1 | 64.1 |
| legacy | m4 | disk 2 GB/s | 33.5 | 53.4 |
| legacy | m4 | disk 3 GB/s | 50.3 | 53.4 |
| legacy | m4 | disk 4 GB/s | 53.4 | 53.4 |
| legacy | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 35.4 | 35.4 |
| legacy | m4s | nominal | 53.4 | 53.4 |
| legacy | m4s | cache 0% | 32.0 | 32.0 |
| legacy | m4s | cache 20% | 40.0 | 40.0 |
| legacy | m4s | cache 30% | 45.8 | 45.8 |
| legacy | m4s | cache 50% | 64.1 | 64.1 |
| legacy | m4s | disk 2 GB/s | 35.5 | 53.4 |
| legacy | m4s | disk 3 GB/s | 53.2 | 53.4 |
| legacy | m4s | disk 4 GB/s | 53.4 | 53.4 |
| legacy | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 35.4 | 35.4 |
| legacy | m4@44 | nominal | 69.5 | 87.6 |
| legacy | m4@44 | cache 0% | 41.7 | 52.5 |
| legacy | m4@44 | cache 20% | 52.1 | 65.7 |
| legacy | m4@44 | cache 30% | 59.6 | 75.1 |
| legacy | m4@44 | cache 50% | 83.4 | 105.1 |
| legacy | m4@44 | disk 2 GB/s | 32.9 | 87.6 |
| legacy | m4@44 | disk 3 GB/s | 49.4 | 87.6 |
| legacy | m4@44 | disk 4 GB/s | 63.0 | 87.6 |
| legacy | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 52.3 | 60.0 |
| fixed | m16 | nominal | 60.4 | 60.4 |
| fixed | m16 | cache 0% | 36.2 | 36.2 |
| fixed | m16 | cache 20% | 45.3 | 45.3 |
| fixed | m16 | cache 30% | 51.8 | 51.8 |
| fixed | m16 | cache 50% | 72.5 | 72.5 |
| fixed | m16 | disk 2 GB/s | 20.9 | 60.4 |
| fixed | m16 | disk 3 GB/s | 30.6 | 60.4 |
| fixed | m16 | disk 4 GB/s | 40.3 | 60.4 |
| fixed | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 49.8 | 49.9 |
| fixed | m4 | nominal | 82.0 | 109.4 |
| fixed | m4 | cache 0% | 49.2 | 65.6 |
| fixed | m4 | cache 20% | 61.5 | 82.0 |
| fixed | m4 | cache 30% | 70.3 | 93.8 |
| fixed | m4 | cache 50% | 98.4 | 131.3 |
| fixed | m4 | disk 2 GB/s | 39.4 | 109.4 |
| fixed | m4 | disk 3 GB/s | 59.1 | 109.4 |
| fixed | m4 | disk 4 GB/s | 75.8 | 109.4 |
| fixed | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 60.0 | 86.4 |
| fixed | m4s | nominal | 87.1 | 115.6 |
| fixed | m4s | cache 0% | 52.3 | 69.4 |
| fixed | m4s | cache 20% | 65.3 | 86.7 |
| fixed | m4s | cache 30% | 74.7 | 99.1 |
| fixed | m4s | cache 50% | 104.6 | 138.7 |
| fixed | m4s | disk 2 GB/s | 41.6 | 115.6 |
| fixed | m4s | disk 3 GB/s | 62.4 | 115.6 |
| fixed | m4s | disk 4 GB/s | 80.2 | 115.6 |
| fixed | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 63.0 | 91.8 |
| fixed | m4@44 | nominal | 82.2 | 107.4 |
| fixed | m4@44 | cache 0% | 49.3 | 64.4 |
| fixed | m4@44 | cache 20% | 61.6 | 80.5 |
| fixed | m4@44 | cache 30% | 70.4 | 92.0 |
| fixed | m4@44 | cache 50% | 98.6 | 128.9 |
| fixed | m4@44 | disk 2 GB/s | 38.7 | 107.4 |
| fixed | m4@44 | disk 3 GB/s | 58.0 | 107.4 |
| fixed | m4@44 | disk 4 GB/s | 74.4 | 107.4 |
| fixed | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 60.0 | 86.5 |
| reserve | m16 | nominal | 58.2 | 58.2 |
| reserve | m16 | cache 0% | 34.9 | 34.9 |
| reserve | m16 | cache 20% | 43.6 | 43.6 |
| reserve | m16 | cache 30% | 49.9 | 49.9 |
| reserve | m16 | cache 50% | 69.8 | 69.8 |
| reserve | m16 | disk 2 GB/s | 20.1 | 58.2 |
| reserve | m16 | disk 3 GB/s | 30.2 | 58.2 |
| reserve | m16 | disk 4 GB/s | 38.8 | 58.2 |
| reserve | m16 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 47.9 | 47.9 |
| reserve | m4 | nominal | 78.9 | 105.0 |
| reserve | m4 | cache 0% | 47.3 | 63.0 |
| reserve | m4 | cache 20% | 59.2 | 78.8 |
| reserve | m4 | cache 30% | 67.6 | 90.0 |
| reserve | m4 | cache 50% | 94.7 | 126.0 |
| reserve | m4 | disk 2 GB/s | 37.9 | 105.0 |
| reserve | m4 | disk 3 GB/s | 56.9 | 105.0 |
| reserve | m4 | disk 4 GB/s | 72.9 | 105.0 |
| reserve | m4 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 59.4 | 85.7 |
| reserve | m4s | nominal | 83.8 | 111.0 |
| reserve | m4s | cache 0% | 50.3 | 66.6 |
| reserve | m4s | cache 20% | 62.8 | 83.2 |
| reserve | m4s | cache 30% | 71.8 | 95.1 |
| reserve | m4s | cache 50% | 100.5 | 133.2 |
| reserve | m4s | disk 2 GB/s | 40.1 | 111.0 |
| reserve | m4s | disk 3 GB/s | 60.1 | 111.0 |
| reserve | m4s | disk 4 GB/s | 77.1 | 111.0 |
| reserve | m4s | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 60.5 | 87.1 |
| reserve | m4@44 | nominal | 79.0 | 103.1 |
| reserve | m4@44 | cache 0% | 47.4 | 61.8 |
| reserve | m4@44 | cache 20% | 59.3 | 77.3 |
| reserve | m4@44 | cache 30% | 67.7 | 88.4 |
| reserve | m4@44 | cache 50% | 94.8 | 123.7 |
| reserve | m4@44 | disk 2 GB/s | 37.2 | 103.1 |
| reserve | m4@44 | disk 3 GB/s | 55.8 | 103.1 |
| reserve | m4@44 | disk 4 GB/s | 71.6 | 103.1 |
| reserve | m4@44 | combined (cache 30%, SMT 1.15, 90% RAM, judge 2,143) | 59.4 | 85.7 |
