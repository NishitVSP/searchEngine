# REGISTRY 28C · Can one range swap protect the best passages at I0's budget? (E63, E64)

Registered 2026-12-29 before any 28C measurement, from main at 71e18721d24b05e999dd899f82cd0482c47af29d (clean tree,
no other writer, no running job). Kickoff 15:34 UTC; hard stop 23:34 UTC; the final 45 minutes (from 22:49) are for
review and reporting. IDs E63 and E64 were unassigned. Machine-readable copy: `docs/registry-28c.json`.

**R3 stays deployed whatever happens.** Authorized: E63 on the 1,600 training queries and, conditionally, the 400 reused
validation queries (a reused validation screen, never a held-out test); E64 (native inference and cost) only after
Decision C passes. No dev or DL retrieval, no v2 rebuild, no promotion, no fleet or price change.

Before this registration only inventory, prior evidence and synthetic code tests were used (`python/test_e63.py`: 500
seeded fixtures, every mask enumerated). No training opportunity, list, score or label was computed.

## Inputs (fingerprints in `docs/registry-28c.json`)

14 v1 indexes `~/se-runs/e23b-v1/p{0..13}/idx`; `~/se-runs/e27/{t2ktrain,t2kval}.tsv` and side files (q.route,
q.feat.jsonl, budgets-E21-Q.tsv, budgets-q3.tsv); archived E40 records and judge caches `~/se-runs/e40`; 27C E53 stable
matrix and OOF scores (read-only from the 27C scratch: stable.npz sha 6b4e8a2b…, oof-I-Q.npy sha 12f960db…, build
anchors stable_X3 10a9aa24…, bq b61e7a45…); 27C new judge pairs (t2ktrain 33,230, t2kval 7,918); frozen
`runs/phase27c/models/I-full.txt` (sha b0418169…, FNV64 7f75aef7eec26979) for validation only; `train2k.qrels` (shared by
both splits: split by allowlisted qid before parsing). Binary `~/se-target/release/se` sha256 93f45756….

## Arms and the one allowed action

Per (query, shard): B = realized I0 at Q (first b_Q eligible ranges by decreasing raw I score, then route position, then
range ID; training scores = 27C out-of-fold oof-I-Q, validation = I-full); R = realized R3 at Q+3 (first b_Q3 eligible
ranges in native route order). Eligible = UB > 0; budget 0 = unbounded; E53 fallback and missing-route conventions kept
(0 fallback groups in both splits). `proposal(B, R, fallback)`: incoming = the earliest R-only range in native R order,
outgoing = B's last range; none when B is empty, fallback, or R ⊆ B. A route file swaps the two positions in the
I-ordered route and keeps every other ID once; replay must realize B[:-1] + [add].

| Arm | Rule |
|---|---|
| B | no exchange (I0), primary baseline |
| A | every eligible proposal accepted (unconditional control) |
| L | same model as M, label = local membership change on the shard (ignores the global cutoff) |
| M | primary: exact uniform-average survival marginal through the global top-160 merge |
| R3, H | archived wider route (Q+3) and whole-domain lexical pool (diagnostic) |

## E63a · exact opportunity (training only, before any new judge inference)

Exact v1 replay (`se e40v1`, b0 rows [score, internal_doc, external_id], `--floor`, density-scaled cutoff,
lookahead-heads 32 kB) of B and A with the identical Q budgets. Mixed global heads merge the two local K-lists per shard
by (−score × unit_s, s, internal_doc); exactness is proven (a row below local rank 160 has 160 better rows) and tested.
Controls: 22,400 groups, Q visits 255,792 (R3 322,971), B and R3 global heads equal 27C's archived training heads.
For each known training positive (grade ≥ 1): best_rank(d) = 1 + min_{a ∋ d} c[o,a] + Σ_{s≠o} min(c[s,0], c[s,1]); the
witnessing mask is re-merged directly.

**Gate A:** all identity and exactness checks pass; ≥ 8 additional reachable training queries over B; ≥ 40 training
queries whose ordered BM25 top ten differ between B and A. Fail → retire this action family for the round (no other
incoming range is tried); still publish the simulator, witnesses, tests and report. Invalid controls = blocked.

## E63b · fixed survival target (only after Gate A)

One frozen training score map (E55 cache, judge.tsv precedence, 1e-4 tolerance, only missing pairs scored; MiniLM-L6
fbf9045, fp32, TF32 off, E13g 240 tokens, batch 32/16/8 on OOM). T = top ten of the union of global B, A, R3, H heads
by logit desc, then lexical key, then numeric external ID. P = all known positives.
w(d) = 0.6·1[d∈P]/max(1,|P|) + 0.4·1[d∈T]·disc(rank_T(d))/Σ_{j≤|T|} disc(j), disc(j) = 1/log2(1+j).
Target y_s = 1000·E_{others fair B/A}[U(s=A) − U(s=B)], computed exactly by the integer-count DP (owner count forced to
K when the action lacks d). DP validated on ≥ 500 seeded fixtures (seed 63001) and on all 16,384 masks of the first two
eligible training queries (direct-merge spot check of masks 257·j, j = 0..63); one mismatch stops model fitting.

## E63c · models and Decision B (training screen)

126 float32 columns: X[add], X[drop], X[add] − X[drop] (E53 41 stable features at Q), z[add], z[drop], z[add] − z[drop]
(raw I0 scores; the last difference in binary64 before casting). LightGBM 4.7.0 regression L2, 48 rounds, lr .06,
max_depth 3, 7 leaves, min_data_in_leaf 128, lambda_l2 8, max_bin 63, feature/bagging fraction 1, bagging_freq 0,
deterministic, force_col_wise, 2 threads, seed 63017; row weight 1/(eligible proposals of its query), rescaled to mean 1.
Accept A when the raw prediction is strictly > +0.10. E53's five fixed query folds (cross-fitting; first stage is the
historical OOF I0). Mixed heads of B/A/L/M are scored with fresh logits for missing pairs (never zero).
Bootstrap: `e48_eval.xs_indices(48051, 20000, 1600)`, shared indices, ceiling-index percentiles.

**Decision B** opens the 400 only if all hold: (1) M − B ≥ +.0010 MRR@10, net positive-bearing ≥ 0, ≥ 3/5 folds ≥ 0,
paired p5 ≥ −.0015; (2) M − A ≥ +.0005 and M − L ≥ +.0005 MRR@10 and mean M − L survival proxy U > 0 (a tie fails);
(3) M accepts ≥ 2% and ≤ 60% of eligible proposals; no domain, exactness or feature failures.

## Decision C (single locked validation screen, only after B)

Freeze both full-training models (fit once on all 1,600 OOF rows), scorer, threshold, registration digest and code SHA.
Generate all six 400-query lists without labels; verify visits and an independent Rust replay of M; commit SHA-256 of
ordered `[qid,[decimal_external_id_strings]]` rows per arm (compact UTF-8 JSON, roster order, no trailing newline);
freeze the score map; one single-use evaluation. Controls: B .3267311507936508 (254 positive-bearing), R3
.3135069444444445 (245), drift ≤ .0005 and exact counts, else invalid. PCG64 seed 55001, 20,000 draws, 64-row blocks,
stored stream digest. Provisional pass: M − B ≥ +.0010 with p5 ≥ −.0040 and positive-bearing ≥ B; M − R3 ≥ 0; M > L
and M > A; all 400 present; M heads equal the Rust replay; no realized Q increase. Strongest allowed conclusion:
candidate for a separate held-out study.

## E64 · native inference and cost (only after C, ≥ 100 min left)

`crates/se/src/e63.rs`: pure swap, fixed 126-column packing, checked tree scorer; zero action differences against
Python, exact domains and top 160 on every validation request; paired AB BA AB BA AB single-thread timing of B and M
(m = 4, K = 160, floor, lookahead-heads) on 400 × 14 requests. Gate: median total CPU ratio ≤ 1.03, wall p99 ratio
≤ 1.10, no new index field or remote call. Production reads stay unverified.

## Forecasts (inclusive; canonical file runs/phase28c/summary.json)

| ID | JSON path | Unit | Low | High |
|---|---|---|---:|---:|
| 28C-F01 | train.eligible_fraction | eligible proposals / 22,400 | .55 | 1 |
| 28C-F02 | train.new_reachable | additional queries over B by exact bound | 4 | 65 |
| 28C-F03 | train.A_minus_B_hits | net positive-bearing queries of 1,600 | −40 | 16 |
| 28C-F04 | train.lexical_top10_changes | queries whose ordered BM25 top ten differ B vs A | 40 | 1050 |
| 28C-F05 | train.A_minus_B_mrr | MRR@10 | −.016 | +.006 |
| 28C-F06 | train.M_swap_fraction | accepted / eligible | .02 | .55 |
| 28C-F07 | train.M_minus_B_hits | net positive-bearing queries | −7 | 20 |
| 28C-F08 | train.M_minus_B_mrr | MRR@10 | −.003 | +.006 |
| 28C-F09 | train.M_minus_L_mrr | MRR@10 | −.0025 | +.003 |
| 28C-F10 | train.M_minus_A_mrr | MRR@10 | −.003 | +.014 |
| 28C-F11 | val.M_minus_B_mrr | MRR@10 | −.009 | +.011 |
| 28C-F12 | val.M_minus_B_hits | net positive-bearing queries | −5 | 7 |
| 28C-F13 | val.M_minus_R3_mrr | MRR@10 | +.002 | +.026 |
| 28C-F14 | val.mixed_head_mismatches | ordered lists | 0 | 0 |
| 28C-F15 | native.total_cpu_ratio | paired M/B | .97 | 1.055 |
| 28C-F16 | native.total_p99_ratio | paired M/B | .88 | 1.18 |
| 28C-F17 | native.action_mismatches | decisions | 0 | 0 |

F01-F04 count when the opportunity audit is valid (F03 needs the training judgment map at the B/A heads; it is scored
in E63b, or blocked if Gate A stops scoring), F05-F10 need training judgment, F11-F14 validation, F15-F17 native.
States: held, missed, blocked, not_triggered. Validity checks (exactness, resources, leakage) are separate from forecasts.

## Limits

$0; local only from existing inputs; one serial CI run on the final push (`[skip ci]` before). No dispatch, rental,
Colab, downloads. One heavy group under `systemd-run --user --scope -p MemoryMax=5G`, ≤ 2 compute threads. Scratch
`C:\Users\LENOVO\AppData\Local\Temp\se-28c-71e1872`, cap 3.0 GB (shed at 2.5 GB); D: ≥ 6.0 GB free (7.189 at kickoff);
no growth of the WSL virtual disk (143,493,431,296 bytes at kickoff); C/D/VHDX/scratch logged every 30 s. GPU RTX 3050,
≤ 3.5 GiB. Validation labels never enter a training process; split by qid allowlist before parsing qrels. Amendments
are dated, precede the run they affect and go to `runs/phase28c/attempts.json`.

## Results (29 Dec 2026, after the run; the sections above are unchanged)

- E63a: controls exact; Gate A passes (9 new reachable training queries, 354 top-ten changes) — `runs/phase28c/e63a.json`.
- E63b/c: DP exact on fixtures and on all masks of two real queries; **Decision B fails** on M − B +.00053 < +.0010
  (M − L +.00117, M − A +.00572, swap 5.0%) — `runs/phase28c/e63b.json`, `runs/phase28c/summary.json`.
- Decision C not opened; E64 not triggered. Forecasts: F01-F10 held, F11-F17 not triggered. LEDGER rows 499-508.
- Deviation: the first screen bootstrapped in roster order; the registered sorted-order intervals are published
  (`runs/phase28c/attempts.json`).
