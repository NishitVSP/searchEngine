# MORNING 28E (one screen; details in DECISION-REPORT-28E.md)

1. **D replicated.** Job 2 (fresh AMD EPYC runner): paid CPU .842 / .812 of B, reads .908 / .902, p99 .943 / .921
   (measure / load); lower paid CPU in 5/5 and 2/2 blocks; 0 violations in 18,000 responses. Closest margin: .842
   against the .85 gate. Job 3 replicated it again (.760 / .744 paid, .921 / .916 reads).
2. **Coverage at 58 on 46+8:** A2's 2,870 cells covered only 7 active judges. The extension ran all 20 states
   (8 and 7 active, historical and matched, C0 healthy and lost 0/10/13/23, simultaneous outages included) on the
   conservative inputs: 4,100/4,100 pass, worst p99 .494 s, judge .218 s. Later evidence that weakens the claim: job
   3's runner read 2.07× the bytes per request on a device-mapper root; on those bytes even 50 q/s fails static disk.
3. **Disk budget after the burst check** (MB first-wave reads per shard request): 75 needs ≤ 3.098 (static binds; E56
   allows 3.125), 100 needs ≤ 2.377 (E56 allows 2.42). D reads 3.597: 13.9% and 33.9% too much. Blocking observation:
   the hottest index host's physical reads (75: host 0 lost, owner 24; 100: host 26 lost, owner 1).
4. **Early refill** never triggered: F made no non-initial refill on the v1 shards (W not run). **Lazy opening** is a
   systems survivor vs B on job 3 (reads .876 / .882) but adds only ~4% over D (.959 / .963 > .95 gate), so no
   independent job confirmed anything; job 4 was conserved.
5. **Tall:** one moved range captures .767 of the oracle gain (+.00609 of +.00794 MRR@10; p5 .601); validated (DP =
   enumeration on all T1 vectors of 1,600 queries and all 616,227 vectors of two). Supportable claim: on this routed
   system the attainable gain from moving ranges at fixed budget is small (≤ .008 MRR@10 for a label oracle) and only
   partly concentrated in single moves; a blind mixture loses .0014.
6. **Supported:** R3 with D at 58 q/s on 46+8, $26,998.11 / 30 days ($179.59 per million searches): measured engine
   ratios on three runners, simulated queue on the full mandatory grid, analytical disk and burst checks, all
   projected to 100B pages and conditional on jobs-1–2-like storage. Original goal 50 q/s under $30k: met at
   $26,998.11 (same caveat). New goal 100 q/s under $30k: **not met** (50+12 $29,670.75 fails disk by 33.9%);
   75/$28,500 milestone: **not met**. Ladder: **65 q/s on 50+12 verified** ($29,670.75, $176.11 per million; 4,100/4,100 band cells, worst p99 .439 s); 60 on 48+10 passed its screens, band unfinished.
7. **Failed or missed:** N03, N04 (no F refills), Ld's mechanism gate, the T11 "most" claim rule, 75 and 100.
   **Never triggered:** W (N06–N08), job 4 (N13, N14). **Spent:** $0; jobs 3 of 4 (52583073108, 52684038337,
   52690020082). Ledger 540 / 420 held / 120 missed. **Next action:** finish the 60 q/s band on 48+10 (`python3 python/e28e_ladder.py band 60 48 10 OUT`), then stop; no new hypothesis. The only route to 75/100 within budget is fewer bytes per request (−14% / −34%), and the storage-stack readahead must be measured on the target servers.
