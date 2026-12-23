# Cost reconciliation: every design, two views (22 Dec 2026)

Every architecture the project has priced, recomputed by one script: [python/reconcile.py](python/reconcile.py). Data: [runs/phase13-e13/reconcile.json](runs/phase13-e13/reconcile.json). All prices are monthly at the design load of 50 average q/s unless noted, for 100B pages, two copies, Hetzner list prices + 20% contingency.

**View A: the frozen rules as they were registered.** Nothing in them is changed here.
- BM25 rows use `ns_per_doc`: 0.322 before Stage 5 and 0.4888 after.
- FINAL uses Stage 5's RAM-consistent table, its only registered pricing.
- W rows use the frozen reading 0.911 × 0.526 × 0.322 ns, with the lowest measured RAM per page (26.50 B) as a floor.

**View B: current evidence** ([python/v7_cost.py](python/v7_cost.py)).
- Query times are V7's fresh-query measurements on one runner type, for every design.
- Fleet size, RAM per page, query time and disk bandwidth are solved together.
- No fleet may have less RAM per page than was measured.
- Disk read at the 2× peak must stay ≤ 6 GB/s per server: 2 × Micron 7450 at ~3.1 GB/s each in a third-party mixed-workload test. The last column uses 12 GB/s, closer to the vendor's 6.8 GB/s per drive sequential.

**Binding:** the constraints that fail at one fleet size smaller.

| Design | Quality | A: 50 q/s | A: 100 q/s | A: highest q/s under $30k | A: binding | **B: 50 q/s** | B fleet (servers + GPUs) | B: 100 q/s | B: highest q/s under $30k | B: binding | B with 12 GB/s disk |
|---|---|---:|---:|---:|---|---:|---|---:|---:|---|---:|
| Historical BM25 base (ns 0.322, before Stage 5) | superseded | $28,819 | $46,439 | 53.6 | compute | **$34,693** | 66 + 0 | $56,717 | 32.5 | disk bandwidth, compute | $34,693 |
| BM25 base, Stage 5 rule (ns 0.4888) | reference for routing | $37,629 | $64,793 | 35.3 | compute | **$34,693** | 66 + 0 | $56,717 | 32.5 | disk bandwidth, compute | $34,693 |
| FINAL (BM25 + 1-bit sketch) | incumbent | $32,226 | $41,036 | — | RAM-consistent (Stage 5) | **$32,960** | 58 + 0 | $45,441 | 35.8 | disk bandwidth | $31,492 |
| W96, fixed width (194 B) | rejected (Test 1) | $28,922 | $45,676 | 54.3 | compute | **$27,454** | 42 + 4 | $33,195 | 83.3 | RAM (no measurement at less RAM per page), storage | $27,454 |
| W192, fixed width (386 B) | rejected on documents | $33,195 | $46,880 | none | storage | **$33,195** | 56 + 6 | $34,400 | none | storage | $33,195 |
| W192, Huffman (237.70 B) | rejected on documents | $29,525 | $46,880 | 52.1 | storage | **$29,525** | 46 + 6 | $34,400 | 67.0 | storage | $29,525 |
| W208, Huffman (253.32 B) | fails DL20 gate | $29,525 | $47,182 | 52.1 | storage | **$29,525** | 46 + 6 | $34,701 | 62.4 | storage | $29,525 |
| W216, Huffman (260.94 B) | fails DL20 gate | $29,525 | $47,182 | 52.1 | storage | **$29,525** | 46 + 6 | $34,701 | 60.6 | storage | $29,525 |
| W224, Huffman (268.42 B) | fails DL20 gate | $30,259 | $47,182 | 40.1 | storage | **$30,259** | 48 + 6 | $34,701 | 40.1 | storage | $30,259 |
| W240, Huffman (282.95 B) | fails DL20 gate | $30,560 | $47,784 | 34.3 | storage | **$30,560** | 48 + 7 | $35,303 | 34.3 | storage | $30,560 |
| W256, Huffman (298.00 B) | fails DL20 gate | $31,595 | $48,085 | 8.3 | storage | **$31,595** | 50 + 8 | $35,604 | 8.3 | storage | $31,595 |
| W480, Huffman (453.17 B) | control (the gate's reference) | $36,470 | $50,493 | none | storage | **$36,470** | 60 + 12 | $39,481 | none | storage | $36,470 |
| E13b lead+evidence, 480 stored (453.17 B) | passes (DL20 +0.017 vs W480) | $34,664 | $46,880 | none | storage | **$34,664** | 60 + 6 | $35,868 | none | storage | $34,664 |
| E13g lead+evidence, 240 stored, 255-context code (257.94 B) | passes (DL20 margin +0.0019) | $29,525 | $46,880 | 52.1 | storage | **$29,525** | 46 + 6 | $34,400 | 67.0 | storage | $29,525 |

## What the table says

**1. No quality-valid design was under $30,000 before E13g; E13g is under in both views.**
- The quality-valid rows are the base, FINAL, W480, E13b and E13g.
- E13g is at $29,525 in both views (46 AX102 + 6 judge GPUs).
- It stays under $30k up to 52 q/s in view A and 67 q/s in view B.
- It is nominal, not robust ([E13-RESULTS.md](E13-RESULTS.md), robustness section):
  - cache 30% or SMT 1.15 break view A;
  - the bursty peak with one judge GPU down needs 9 GPUs, which costs $30,428.

**2. The historical $28,819 is superseded.**
- It came from an old BM25 time (0.322 ns per page). Stage 5 measured 0.4888 in the production layout, which gives $37,629.
- On current V7 measurements the same engine costs $34,693.
- The historical row is kept only so the change is visible.

**3. Storage, not CPU, now sets the W fleets.**
- In view B every W row is storage-bound: index plus prefix bytes × 100B pages × 2 copies on 3.84 TB servers.
- That is why compressing the prefix moved the price and making the code faster did not.
- From W192 Huffman (237.70 B) up to 260.94 B (W216) the price stays at $29,525 (46 servers). Above about 263 B per page it rises by a server pair, about $734 at a time.
- E13g's 257.94 B/page has 5.3 B of margin.

**4. Disk bandwidth matters for the BM25 designs.**
- Per query, the base reads 4-8 times as much from disk as W, and FINAL 3-6 times. The base scores 5/16 of the index and W 1/16. FINAL also scores 1/16; why it reads more than W was not measured.
- At 6 GB/s per server, disk bandwidth binds for both.
- At 12 GB/s, FINAL falls to $31,492. The base is unchanged because compute binds it at the same size.
- Neither falls under $30k.

**5. 100 q/s is out of reach for every qualit**6. Views A and B differ most for the BM25 base.**
- At 50 q/s: $37,629 frozen vs $34,693 measured.
- The difference comes from RAM. View A holds the query time at Stage 5's cap of 29.7 B/page: 26.98 ms per shard.
- View B lets the fleet's own RAM set the time. At 66 servers there is 42.2 B/page and the query takes 23.31 ms.
- View A stays the registered number.

The W96 row uses an unmeasured judge speed (4,000 pairs/s, Stage 5's assumption). W96 is rejected on quality either way.


## 23 Dec 2026: the four-way comparison with every constraint ([runs/phase16-e16/frontier.json](runs/phase16-e16/frontier.json))

[python/capacity_frontier.py](python/capacity_frontier.py) searches discrete fleets in both views. Each bill includes:
- whole-shard placement (953 shards × 2 copies on 3.84 TB × 75%);
- the RAM floor (V6's 26.50 B/page);
- AX102 index servers only;
- judge GPUs set by the frozen queue rule (2× bursty peak, one GPU down, p99 < 250 ms), simulated per judge speed.

Bytes per page are the measured 345.12 index + 22 + 10 + 258.34 store.

| Architecture | 50 q/s, view A / B | 100 q/s, view A / B | Highest q/s under $30k, A / B | Conservative q/s, B |
|---|---|---|---|---:|
| A: E13g (judge 2,143) | $30,428 (46 + 9) / $30,428 | $48,085 (90 + 14) / $35,604 (56 + 14) | 37.7 / 37.7 | 32.3 |
| B: A + E16 judge (2,553 projected) | $30,127 (46 + 8) / $30,127 | $47,483 / $35,002 | 47.9 / 47.9 | 33.0 |
| C: A + E17 (first stage × 0.522) | $30,428 / $30,428 | $32,667 (48 + 14) / $31,933 (46 + 14) | 37.7 / 37.7 | 32.3 |
| **D: A + E16 + E17 + E15** | **$30,127 (46 + 8)** / $30,127 | $32,065 (48 + 12) / $31,331 (46 + 12) | **47.9 / 47.9** | 33.0 |
| D′: D, decode and selection on the coordinator | $29,826 (46 + 7) / $29,826 | $31,764 / $31,030 | 53.4 / 53.4 | 36.2 |

**Reading:**
- At 50 q/s, E17 makes the index fleet storage-bound in both views. Cache 30% and SMT 1.15 no longer add servers in architecture D (46 in both).
- At 100 q/s, E17 saves 42 servers in the frozen view and 10 in the current one.
- What is left above $30k at 50 q/s is the judge fleet at the bursty peak with a GPU down.
- **Hardware fix:** once compute stops binding, the cost model's frozen view would choose its storage-dense AX162-4 option, which has no RAM-per-page measurement. The frontier now uses AX102 only in both views.
