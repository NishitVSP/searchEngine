# Cost-model audits requested by directive 23c (23 Dec 2026)

Directive: [docs/astra-directive-2026-12-23c.md](docs/astra-directive-2026-12-23c.md), sections 3.2, 3.3 and 11. The historical tables are kept as they were; the corrected calculations are added beside them.

## 1. Usable RAM in the measurement view (§3.3)

**What the code did.** [python/v7_cost.py](python/v7_cost.py) interpolated query time and disk reads at the physical RAM per page, S × 128e9 / (2 × 100e9). The usable-RAM scenarios changed only the floor, which was 26.50 / ram_use. So at 90% usable RAM:
- the floor rose to 29.444 B/page;
- the timing was still read at the full 29.44.

**What is measured.** V6's exact memory groups (run 51090342315) were 3,089,104,896 / 2,934,964,224 / 2,780,823,552 bytes over 104,938,071 pages. That is **29.4374 / 27.9685 / 26.4996 B/page**, not the rounded 29.44 / 27.97 / 26.50.

**At 46 AX102:**

| Usable RAM | Effective B/page (128e9 bytes per server) | Inside V6's measured range? |
|---|---:|---|
| 100% | 29.440 | yes |
| 95% | 27.968 | yes, 0.0005 below the 27.9685 point, which is inside the range anyway |
| 90% | **26.496** | **no: 0.0036 B/page (0.014%) below the lowest measured cap**, 26.4996 |

So the two extra servers in the 90% scenario come from a real boundary, not from rounding 26.50. But the shortfall is 0.014%.

**A second unit question.** The cost model counts an AX102's 128 GB as 128×10⁹ bytes. DIMM capacities are binary: 128 GB of DDR5 is 128 GiB = 137.4×10⁹ bytes, and the kernel keeps about 1-2% of it. With 128 GiB, 46 servers give 31.6 B/page physical and 28.45 B/page at 90% usable, inside the measured range. The frozen convention (128×10⁹) is kept for the headline and the binary reading is reported as a sensitivity.

**The fix:**
- `v7_cost.price` takes `ram_use` and interpolates time and reads at the effective RAM per page: physical × usable.
- Below V7's lowest point, it scales V7's W values by V6's measured ratios at the same effective RAM.
- The floor is V6's exact lowest cap, 26.4996 B/page, unless V8 (below) measures further down.

**V8: W just below the boundary.** Preregistered 23 Dec 2026, before the run.
- Run with `e10-stage5`, reusing Stage 5's indexes (run 51045355503): W only, one memory group per setting, fresh warm-up queries, 3 repetitions.
- Caps: none, 29.44, 26.49, 26.00 and 25.00 B/page.

| # | Quantity | Prediction |
|---|---|---|
| V8.1 | W's model ms at 26.49 B/page, against its 29.44 value in the same run | 1.00-1.06× |
| V8.2 | the same at 26.00 | 1.00-1.10× |
| V8.3 | the same at 25.00 | 1.01-1.15× |
| V8.4 | every capped pass | oom_kill 0 |

The frozen pass rule is W's model ms ≤ 16.86. Each cap that passes becomes measured-feasible RAM, and the lowest passing cap becomes the new floor.

## 2. Disk reads scaled by CPU (§11)

**What the code did.** View B scaled the model time by `cpu_mult`, but kept W's fixed-4 read volume (`read_mb`) whatever the routing budget. E15's adaptive budgets (mean 6.7 ranges) and E19's E (mean 20.9) read more than fixed 4. Under the production cap, B0 at budget 16 reads 8.97 MB per shard-query against 2.16 MB at budget 4 (E17.md section 8a).

**The fix:**
- `price` takes `read_mult` (relative to fixed 4) or `measured_read_mb`.
- The disk check uses the policy's own reads.
- E19b supplies D's, E's and F's measured reads at production size.
- A CPU multiplier is no longer applied to reads.

## 3. Reporting below 25 q/s (§3.2)

**What the code did.** `capacity_frontier.max_qps` searched a grid from 25 q/s and returned 0.0 when no grid point passed. That only says "no evaluated point at or above 25 q/s passes", not zero capacity.

**The fix:**
- The grid now starts at 5 q/s.
- When even 5 q/s fails, the table reports "< 5 q/s", with the bill at 5 q/s showing why.
- The historical tables keep their "0.0" entries, read as "< 25 q/s".

## 4. V8 results (run 51340977571, 23 Dec 2026)

Data: [runs/phase10-e10/v8](runs/phase10-e10/v8). Model ms = the same run's uncapped time + extra major faults × 0.272 ms + routing, as in V6 and V7 (python/stage5.py).

| Cap | Exact B/page | W's mean ms | Major faults per query | Model ms | Against 29.44 |
|---|---:|---:|---:|---:|---:|
| none | | 13.29 | 7.97 | 13.41 | 0.922 |
| 29.44 | 29.4374 | 18.37 | 12.10 | 14.54 | 1.000 |
| 26.49 | 26.4901 | 14.70 | 13.69 | 14.98 | 1.030 |
| 26.00 | 25.9907 | 18.05 | 13.38 | 14.89 | 1.024 |
| **25.00** | **24.9908** | 15.19 | 13.64 | 14.97 | **1.029** |

- oom_kill was 0 in every capped pass.
- Every cap passes the frozen rule (≤ 16.86 ms).
- The raw means are noisy across memory groups (14.7-18.4 ms) because these runs use 4 threads. The fault-based model ms are stable.

**Predictions:** V8.1 1.030 (1.00-1.06), V8.2 1.024 (1.00-1.10), V8.3 1.029 (1.01-1.15) and V8.4 (oom_kill 0) all held.

**Consequence.** The lowest measured feasible RAM becomes 24.9908 B/page (2,501 MiB per 104,938,071 pages). For the corrected pricing, W below V6's lowest point is charged with V8's worst ratios: time 1.030× and major faults 1.131×.

At 46 servers, 90% usable RAM (26.496 B/page) and 95% (27.968) are now both inside the measured range. **The two extra servers of the 90%-usable-RAM scenario disappear.**
