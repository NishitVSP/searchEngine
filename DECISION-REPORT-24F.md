# Decision report 24F (24 Dec 2026): the 24E accounting audit; 24F's gates not run

Directive: [docs/astra-directive-2026-12-24f-followup.md](docs/astra-directive-2026-12-24f-followup.md). Audit, registration and every number below: [AUDIT-24F.md](AUDIT-24F.md). Data: [runs/phase24e/audit](runs/phase24e/audit).

## 1. Where 24F stands

**24F did not run.**
- The original directive, "ASTRA-24F-Which-128-Should-MiniLM-Read.md", never reached this repository, this laptop or any session record. The follow-up was the first 24F text received.
- So no 24F forecast, gate, selector or capture was registered. No gate ran, and none failed.
- None of these exist yet:
  - the best simple control;
  - the split of any gain between credit and extra candidates;
  - Gate A's availability of shallow accepted replies.
- Following the follow-up's own rule for a 24F that does not succeed, the **corrected 24E choices stand** (§2).

**What did run is everything the follow-up asks for independently of the original file:**
- the artifact inventory and preservation;
- three boundary forecasts, all held;
- audits A, B and C;
- the serving cost of genuine prefix128.

**Prefix128 quality was deliberately not computed.** It could be read from the 24E judge scores, but prefix128 is a 24F control. Evaluating it on the test cohorts before the 24F protocol is in hand could break that protocol's rules on test-label use.

## 2. Recommendations: the corrected 24E choices

**Quality** is from the 24E matrix on identical qids: v1 14-shard dev MRR@10, and nDCG@10 on DL19, DL20 (v1) and DL21, DL22 (v2).

**Prices:**
- fixed-model profile, the same fleet for both cost views;
- reliability contract unchanged: 2 copies, 2× peak, one GPU down, H2 c² = 4, all five seeds, judge p99 < 250 ms;
- GPU counts by direct all-seed tests at each decision rate.

**Hosts are CPU-bound** in every row of this table.

| Load | Configuration | Quality: dev / DL19 / DL20 / DL21 / DL22 | On the fixed 46+7 fleet | Resized bill (hosts + GPUs) | $/M queries | What binds |
|---|---|---|---|---:|---:|---|
| **50 q/s** | **Q+3/160** | .3520 / .7129 / .6660 / .6318 / .4669 | carries **50.04 q/s** (CPU, view A); judge limit 52.25 robust | **$26,697** (46+7) | $206 | CPU at 46 hosts; queue at 7 GPUs |
| 50, quality option | Q+3/320 | .3625 / .7193 / .6793 / .6496 / .4916 | 18.9 q/s (judge) | $29,539 (48+14) | $228 | GPU queue |
| 50, combined stress | Q+1/160 | .3455 / .7027 / .6573 / .6125 / .4632 | 35.2 q/s robust (judge) | $28,768 (50+9) | | CPU 50 hosts; queue 9 |
| 50, stress with a hard 46 hosts | Q/160 | .3404 / .6973 / .6478 / .6062 / .4643 | | $27,299 (46+9) | | |
| **75 q/s** | **Q/160** | as above | | **$29,502** (52+9) | $152 | CPU |
| 75, stress | Q/160 | | | $37,012 (70+12) | | CPU |
| **100 q/s** | **Q/160** | | | **$37,012** (70+12); the exact rule admits 11 GPUs ($36,711), not robustly | $143 | CPU |
| 100, stress | Q/160 | | | $45,991 (92+15) | | CPU |

**Resized maximum under $30k** (table path, labelled; view A / B):

| Configuration | Max q/s |
|---|---|
| Q/160 | 76.0 / 109.4 |
| Q+3/160 | 58.7 / 87.4 |
| Q+3/320 | 50.2 / 71.3 |

**The 46+7 fleet**, unresized:
- carries Q+3/160 to 50.04 q/s, CPU-bound in view A;
- carries Q, Q+1 and Q+2 to 52.25-52.72 q/s, judge-bound. 52.72 is the bisected crossing, 52.25 the robust limit; 24E printed 53.39 from E20's table.

## 3. Genuine prefix128: what it costs to serve

Genuine prefix128 judges rows 0-127 of the same requests.

**Measurements:**
- **Laptop GPU:** 71.30 ms per request vs 88.59 ms for 160 rows in the same session, **0.805×**. The 160-row control drifted −1.4% from 24E's session.
- **GEX45 projection** (E16's method, full transfer): 51.13 ms vs 63.47 ms.
- **Coordinator:** 5.06 ms per parent vs 6.50 ms, captured on 1,000 requests with exact selection.

**Queue:** a 128-row table on the same service file. The direct all-seed decisions match the table at every decision rate, and the captured coordinator with whole-request pairing gives the same counts.

| Load | Peak misses/s, transfer | Q+3/160 GPUs | Prefix128 GPUs |
|---|---|---:|---:|
| 50 q/s | 60, full | 7 | 6 |
| 75 q/s | 90, full | 9 | 8 |
| 100 q/s | 120, full | 11-12 | 9 |
| 50 q/s stress | 70, none | 9 | 8 |
| 75 q/s stress | 105, none | 12 | 10 |
| 100 q/s stress | 140, none | 15 | 12 |

- The 6-GPU edge is 68.1 peak misses/s, a margin of 8/s at 50 q/s.
- The fixed 46+7 judge limit at 128 is 71.35 q/s, so hosts bind.

**Bills (same-fleet, fixed profile):**

| Configuration | 50 q/s | 75 q/s | 100 q/s |
|---|---:|---:|---:|
| Q+3/prefix128 | **$26,396 (46+6)** | $35,808 (70+8) | $44,185 (92+9) |
| Q/prefix128 | $26,396 (46+6) | $29,201 (52+8) | $35,375 (68+9) |

- Q+3/prefix128 under combined stress at 50 q/s: $32,871 (62+8).
- On 46+7, Q+3/prefix128 carries 50.48 q/s, CPU-bound in view A.

**Labelled assumptions:**
- K128's shallow CPU is charged at the measured K160 (the K320/K160 ratios are 0.99-1.02).
- Repairs: 32 at 9.34 ms, interpolated between the measured K160 and K320.

**What this is worth:** prefix128 saves one GPU ($301/month) at 50 q/s, and $301-$903 at 75-100 q/s. Whether it keeps quality is 24F's question. It has no quality number here.

## 4. Misses, blockers, pending work, sources

- **Misses:** none. F1-F3 held: 261.5, 261.7 and 248.3 ms against 235-275 (ledger rows 308-310; totals 310 / 227 held / 83 missed).
- **Blocker:** the original 24F directive. With it, Gate A can run on the registered 14-shard train layout, then the controls, the selector and the 24F forecasts.
- **Ready for that run:**
  - the preserved Stage 5 and E13h stores (until 24 Mar 2027);
  - the 128-row service lists;
  - the admission capture at 128/160/224/320;
  - the consistent queue and frontier path.
- **Pending jobs:** none.
- **Sources:**
  - registration dff5de4 (09:37 UTC, before every new measurement);
  - capture specification c8e6fc1 (before the capture run);
  - results in the 24F audit commit.
- **Runs:**
  - preservation 51557419962 and 51557427656;
  - capture 51562203332.
- **Reproduce** (WSL venv with numpy; the frontier steps also run on plain Python):

```bash
python -B python/audit24f.py counts runs/phase24e/audit/counts.json
python -B python/audit24f.py billing runs/phase24e/depth/sweep/summary.json runs/phase24e/audit/billing.json runs/phase24e/service/parent-224.json runs/phase24e/service/parent-320.json
python -B python/audit24f.py cells runs/phase24e/audit/cells.json
python -B python/audit24f.py boundary runs/phase24e/audit/boundary.json
python -B python/audit24f.py band runs/phase24e/audit/band.json
python -B python/audit24f.py decide runs/phase24e/audit/decisions-160-320.json runs/phase24e/audit/service-24f.json "runs/phase24e/service/parent-{d}.json"
python -B python/audit24f.py captured runs/phase24e/audit/captured-160-320.json runs/phase24e/audit/service-24f.json 160,224,320
python -B python/audit24f.py service128 runs/phase24e/audit/service-24f.json            # needs the laptop benches in ~/se-runs/e26/svc/bench24f
python -B python/e26_queue.py table runs/phase24e/audit/service-24f.json runs/phase20-e20/run/seq-capped.jsonl runs/phase24e/audit/tables/parent-128.json 128 24 4
python -B python/audit24f.py decide runs/phase24e/audit/decisions-128.json runs/phase24e/audit/service-24f.json "runs/phase24e/audit/tables/parent-{d}.json"
python -B python/audit24f.py captured runs/phase24e/audit/captured-128.json runs/phase24e/audit/service-24f.json 128
python -B python/frontier_24f.py runs/phase24e/depth/sweep/summary.json runs/phase24e/audit/frontier runs/phase24e/audit/tables-consistent.json runs/phase24e/audit/decisions.json runs/phase24e/audit/boundary-all.json
python -B python/test_costs.py
```

## Appendix: the 24E reconciliation

Full detail is in [AUDIT-24F.md](AUDIT-24F.md) R0-R3. In brief:

1. **Report §4's half and no-transfer GPU counts were a transcription error.**
   - The committed tables give 7/8/8, 10/10/11 and 14/15/16.
   - No price used the wrong cells.
   - The final billed count always equals the queue minimum. The cost model's own minimum is 2-6 GPUs lower, and no spare rule exists.
2. **Depth 160 used E20's tables, 224/320 the E26 tables.** The consistent path uses E26 at every depth.
   - The fixed 46+7 judge limit at 160 becomes 52.72 at the crossing and 52.25 robust, instead of 53.39.
   - No 50 q/s decision changes.
3. **Direct tests at the decision rates** change four billed counts (AUDIT-24F R1):
   - 160 at 100 q/s: 12 → 11, fragile;
   - 224 under 50 q/s stress: 13 → 12, fragile;
   - 320 at 100 q/s: 22 → 23;
   - 320 at 100 q/s under stress: 30 (off the 24E table).
   - The feasibility edge is a band about 1.5 misses/s wide, not a threshold: pass and fail interleave because the random stream depends on the rate.
4. **Repairs follow certified K.** Arms that certify 320 but judge 224 now pay 80 repairs at 10.62 ms, not 56 at the B0/160 cost: +2 hosts at 75 and 100 q/s.
5. **The coordinator scales a little below d/160** (0.94-0.97×) on 1,000 captured requests with exact selection. With whole-request sampling, no robust billed count moves.
