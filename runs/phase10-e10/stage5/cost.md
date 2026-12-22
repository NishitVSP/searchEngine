**Frozen W rule:** r* = 0.911 (limit 0.990): not rejected on CPU. e10_cost.py on the cost model as it stood: $28,922 at 50 q/s, $45,676 at 100 (46 index servers, 4 judge GPUs). W96 is already suspended by Test 1.

**Frozen base rule:** ns_per_doc 0.322 -> **0.4888** (base at 5%: 26.98 model ms per 104.9M pages; at 12%: 0.3151), index_bytes + 0.215. Headline $28,819 -> **$37,629** at 50 q/s, $64,793 at 100.

RAM-consistent pricing (sensitivity beside the frozen rules): fleet size, hardware, RAM per page and query time solved together; no fleet with less RAM per page than the 5% cap (29.65 B) is allowed, since it is unmeasured.

| Design | 50 q/s: $/month | servers | RAM per page (% of its layout) | ms per 105M shard | judge GPUs | 100 q/s: $/month | servers | ms |
|---|---:|---|---|---:|---:|---:|---|---:|
| base | 35,427 | 68 AX102 | 43.5 B (11.2%) | 23.90 |  | 48,642 | 104 AX102 | 18.58 |
| FINAL | 32,226 | 56 AX102 | 35.8 B (8.2%) | 19.47 |  | 41,036 | 80 AX102 | 14.52 |
| W96 | 29,657 | 48 AX102 | 30.7 B (5.3%) | 8.61 | 4 | 30,259 | 48 AX102 | 8.61 |
| W192 | 33,195 | 56 AX102 | 35.8 B (4.6%) | 8.47 | 6 | 34,400 | 56 AX102 | 8.47 |
| W192, judge at laptop speed | 33,496 | 56 AX102 | 35.8 B (4.6%) | 8.47 | 7 | 35,303 | 56 AX102 | 8.47 |
