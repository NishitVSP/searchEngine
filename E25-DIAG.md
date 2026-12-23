# E25-DIAG: why DL22 falls with corpus size (preregistration, 23 Dec 2026, 19:10 UTC)

Directive: [docs/astra-directive-2026-12-24.md](docs/astra-directive-2026-12-24.md) §9.

**Inputs:** the e19v2 (run 51359687625; 138M) and e19v2ladder (run 51368879797; 3M, 10M) result artifacts, with merged runs, qrels, the judge and gather files.

**Decomposition:** per query, 1 − J_Q = (1 − O_H) + (O_H − O_Q) + (O_Q − J_Q), with the full-query IDCG, and slopes over log10 size.

**Bootstrap:** 10,000 draws, seed 2401, shared query resampling across sizes.

**Forecasts** (quoted): D1 DL22 H oracle decline 0.025-0.13 over 3M → 138M; D2 H ordering-loss change −0.04 to +0.08; D3 under 10% of Q160 candidates exceed 240 WordPieces at 138M; D4 the class-collapse change in the DL22 Q slope −0.020 to +0.020 per decade; D5 138M DL22 O320 − O160 0.005-0.080.

**Untestable cells stay untested.** For example, the duplicate-class mapping if absent, or O320 if the deeper pools were deleted.
