# Morning summary, 24 Dec 2026

Full answers: [DECISION-REPORT-24D.md](../DECISION-REPORT-24D.md). Every number below has a registered forecast in the ledger (52 this round: 37 held, 15 missed).

## What changed overnight

1. **The bill was overstated.** The pipeline never calls the 6 page-encoder GPUs, the 2 navigation GPUs or the GPU training line the legacy bill carried; tests check this. Fixed profile: **$26,697/month (46 AX102 + 7 GEX45) at 50 q/s** for 100B pages. Legacy: $29,826.
2. **A free quality gain.** E21-Q's routing budgets were too small. Three extra ranges per shard-query (Q+3) cost the same fleet at 50 q/s, because storage sets the fleet there.

   | Set | Gain |
   |---|---|
   | v1 dev | +0.0125 |
   | v1 DL19 | +0.016 |
   | v1 DL20 | +0.018 |
   | v2 DL21 | +0.027 |
   | v2 DL22 | +0.002 |

   The production CPU cost, measured on the 105M shard, is ×1.36.
   - Q+3 does not survive the combined stress under $30k ($33,172).
   - Q+1 does ($29,502), and keeps about half the gain.
3. **The invention did not survive its control.** Threshold-guided range expansion (E23b) passed its pilot gates and its judged v1 trial (dev +0.0123). But routing the same number of extra ranges in plain route order did as well, so the selection machinery was retired, as the registered rule says.
4. **Depth-320 judging** helps on v2 at 138M: +0.025 DL22 for the routed policy, additive with the budget. Combined with Q+3 it comes within about 0.01 of the whole-shard ranker on DL21 and DL22, but costs $31,873 at 50 q/s, over budget.
5. **A real bug, fixed.** A 70,000-tie test showed B0 and repairs keeping the first-visited ties instead of the global winners. Pruning is now tie-safe: score lists unchanged on 2000/2000 real queries, +0.4% work.
6. **Repair bound** at production fan-out (953-shard stress): about 0.08 repaired shards per query at m4, against the bound of 40. All real replays are exact.
7. **44 hosts** (second evidence copy on the coordinators) prices at $25,963.
   - The store path is exact (0 mismatches in 452,216 sequences, failover included).
   - It is **conditional:** loopback-only evidence, one p99 gate failed, and the combined stress needs 46 hosts.
8. **The DL22 decline** with corpus size is candidate-side, and largely an artefact of the judged-enriched ladder.

## What I would do next

A 14-shard v2 run with Q+3 and depth-320 judging together, plus Q+1, so the robust and the best-quality points are both measured end to end on v2. Then a decision on which budget to deploy.
