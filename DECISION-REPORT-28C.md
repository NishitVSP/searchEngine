# DECISION REPORT 28C · Can one range swap protect the best passages at I0's budget? (E63, E64)

Registered at 4c65cb8 (REGISTRY-28C.md, docs/registry-28c.json) before any 28C measurement, from main at 71e1872.
Kickoff 2026-12-29 15:34 UTC; measurements 15:41-15:57 UTC; report the same evening. $0 spent: laptop only, no runner,
no dispatch, one CI run on the final push.

## Decision

**Retire the merge-aware swap for this round. R3 stays deployed.**

- **The opportunity gate passed, barely.** With one swap per shard, only **9 more of 1,600** training queries can reach a
  judged positive (Gate A needed ≥ 8).
- **Decision B failed** on its first inequality: training M − B = **+.00053** MRR@10 against the required +.0010.
- **The 400 reused validation queries were never opened**, and E64 (native cost) was not triggered.
- **The accounting for the global cutoff did help.** M beats the identical local-only model L by +.00117 (p5 +.00005)
  and the unconditional swap A by +.00572. But M barely moves the baseline: it changes 10 queries' MRR, recovers 2
  positive-bearing queries and loses 2.

| Arm (training 1,600, OOF) | MRR@10 | Positive-bearing @160 | Macro recall@160 | Proxy U | H overlap | Swap rate |
|---|---:|---:|---:|---:|---:|---:|
| B = I0 at Q | .34142 | 1,090 | .6763 | .76966 | .8510 | — |
| A = swap everywhere | .33623 | 1,074 | .6663 | .75816 | .8293 | 100% (22,397) |
| L = local-membership model | .34078 | 1,089 | .6757 | .76924 | .8504 | 3.0% (682) |
| M = merge-aware model | .34195 | 1,090 | .6760 | .76938 | .8493 | 5.0% (1,123) |
| R3 (Q+3) | .33562 | 1,060 | .6568 | .74749 | .8154 | — |
| H (whole domain) | .35495 | 1,142 | .7078 | .80565 | 1 | — |

Paired training differences (xorshift32 seed 48051, 20,000 draws, sorted query-ID order, shared indices):

| Difference | Mean | [p2.5, p97.5] | p5 | Wins / ties / losses | Net positive-bearing | Folds ≥ 0 |
|---|---:|---|---:|---|---:|---:|
| M − B | **+.00053** | [−.00025, +.00158] | −.00016 | 5 / 1,590 / 5 | 0 | 5/5 |
| M − L | +.00117 | [−.00009, +.00293] | +.00005 | 6 / 1,589 / 5 | +1 | 5/5 |
| M − A | +.00572 | [+.00102, +.01079] | +.00173 | 31 / 1,540 / 29 | +16 | 5/5 |
| A − B | −.00519 | [−.01034, −.00042] | −.00949 | 32 / 1,533 / 35 | −16 | 0/5 |
| L − B | −.00064 | [−.00208, +.00018] | −.00189 | 1 / 1,597 / 2 | −1 | 3/5 |
| M − R3 | +.00633 | [−.00142, +.01396] | −.00018 | 64 / 1,459 / 77 | +30 | 4/5 |
| H − B | +.01353 | [+.00643, +.02085] | +.00758 | 68 / 1,475 / 57 | +52 | 5/5 |

M − B by fold: +.0010, +.0001, +.0016, 0, −.0000. These are cross-fitted training screens on the historical cross-fitted
I0 (the upstream folds overlap), not an independent estimate.

## 1 · How many extra positive-bearing queries were reachable, and what did the policy recover?

- **Exact bound** (E63a, over all 2^14 combinations of B/A per query, witness masks re-merged directly):
  - **1,099** training queries can have a judged positive in the global 160, against B's 1,090: **9 new**.
  - Of the 9 rescues: 1 needs only the owner shard's swap, 1 needs only competitors removed elsewhere, 7 need both.
- **What the unconditional swap does.** A loses 24 of B's positive-bearing queries and gains 8 (net −16, F03 held).
- **The learned policy recovered almost none of the opportunity.**
  - M gains 2 and loses 2 positive-bearing queries (net 0).
  - L gains 1 and loses 2.
- **The cap is small.** 9 rescues are .56% of the panel in positive coverage. Even a perfect oracle in this family could
  add at most 9 queries with a positive, far from the H − B gap of +52 net queries and +.0135 MRR@10.

## 2 · Did accounting for the other shards' competition help?

Yes, relative to the same model with local labels:
- M − L is +.00117 MRR@10 (p5 +.00005) and +1 net positive-bearing query, positive in all five folds.
- On the fixed survival proxy, M − L is +.00014.
- The two label kinds disagree in sign on only 7 of 22,397 rows. They differ mostly in magnitude: what the swap costs
  elsewhere.
- M also beats the unconditional swap A clearly (+.00572, p5 +.00173).

But the comparison that decides the question is against the baseline, and M − B (+.00053) did not reach +.0010. The
claim of added value over local membership is supported only as a training screen. With Decision B failed it is not
carried further.

## 3 · Does the survival proxy agree with judged MRR?

Not on the queries that matter:
- M's mean proxy is slightly **below** B's (ΔU −.00028) while its MRR is above (+.00053).
- 54 queries change U and 10 change MRR. On the 9 where both change, the signs agree on only 4. On 2, U rises while MRR
  falls; on 3, U falls while MRR rises.
- For A: 360 queries change U and 67 change MRR. The signs agree on 30 of 67; 13 have U up and MRR down, 24 U down and
  MRR up.

U rewards survival of the teacher's top ten and of every known positive equally within its 0.6/0.4 split. MRR rewards
only the first relevant passage the judge ranks highly. Most swaps move passages the judge does not put at rank one.
This is evidence (small counts, descriptive) that the proxy rewarded some of the wrong passages. It is also why its
gains did not convert to MRR.

## 4 · Gates, drift and exposure

| Gate or check | Outcome |
|---|---|
| Inputs, routes and controls | **exact** |
| Gate A (≥ 8 new reachable, ≥ 40 top-ten changes) | **pass** (9; 354) |
| Survival DP | **exact** |
| Decision B | **fail**: M − B +.00053 < +.0010; the other eight checks pass |
| Decision C (validation) | **not opened** |
| E64 | **not triggered** |

- **Inputs, routes and controls.**
  - Routes: 22,400 groups; Q visits 255,792 (R3 322,971) reproduce; all 22,400 archived I0 training routes match.
  - Lists: no domain mismatch in either arm; B and R3 global heads equal the 27C archived heads on all 1,600 queries;
    0 external-ID conflicts; 0 short heads.
  - Score anchors: I0 MRR drift 0.0, R3 drift 5.6e−17 (limits .0005); positive-bearing 1,090 and 1,060 exact.
- **Survival DP.**
  - 500 seeded fixtures (seed 63001; 1-7 shards, ties, uneven units, short and empty lists, identical actions),
    4,460 targets, every mask enumerated, 0 mismatches.
  - Real queries: all 16,384 masks of the first two eligible training queries, 344,064 target-mask checks, 0 mismatches;
    1,344 direct-merge spot checks (masks 257·j), 0 mismatches.
  - Adversarial cases pass: tie after unit conversion, A-only positive, benefit on a non-owner shard, absent document,
    rank 160 vs 161, contradictory ownership, masked no-op, a mixed winner absent from both pure heads.
- **Exposure.**
  - Training only. No t2kval list, score or label was read.
  - 0 duplicate normalized training texts and 0 normalized-text overlaps with t2kval (texts only).
  - The training labels were seen before (26A-27C). The models are cross-fitted on E53's five fixed query folds.
- **Deviation (logged in attempts.json).** The first screen bootstrapped in roster order instead of E55's sorted order.
  The registered sorted-order intervals are published; the first output is kept beside them. Every point estimate and
  the verdict are unchanged.

## 5 · Cost

- **Measured locally.**
  - Exact replay of the two arms on the 14 v1 shards: about 80 s each (2 threads, 5 GiB cap).
  - 2,685 new MiniLM pairs (2,568 for A heads, 117 for L/M mixed heads), batch 32, peak 201 MB GPU.
  - Targets, ten fits and the screen took under 5 minutes.
- **Not spent:** no runner minutes, no storage change, $0.
- **Unknown, because nothing was measured:**
  - Production implications: CPU and bytes of a swap decision, served routing, 953-shard behavior.
  - The modeled $26,998.11/month for 46+8 at 50 q/s is unchanged.
  - Realized Q per shard-query was fixed by construction, so ranges stay equal; CPU and bytes were not measured.

## 6 · Accounting

- **Forecasts.** 10 evaluated, **10 held**, 0 missed (F01 .99987, F02 9, F03 −16, F04 354, F05 −.00519, F06 .0501,
  F07 0, F08 +.00053, F09 +.00117, F10 +.00572). F11-F17 were not triggered.
- **Ledger:** 498 / 380 / 118 → **508 / 390 / 118** (rows 499-508).
- **Disk and memory.**
  - Minimum D: free 7.188 GB (≥ 6.0).
  - The WSL virtual disk stayed at 143,493,431,296 bytes (no growth).
  - Scratch peak 0.26 GB (cap 3.0).
  - All heavy work ran under the 5 GiB cap.
- **Failed attempts:** one synthetic-fixture bug before registration (a lazy generator), and the bootstrap order.
- **Commits:** registration 4c65cb8; results in the following commit; CI on that SHA.

**Reproduce:** `python3 scripts/reproduce_28c.py --check` (offline, stdlib); `--bootstrap` (numpy, 9 s); no argument
prints the private commands.

## 7 · One next experiment

Within this family at fixed Q, the exact bound caps the gain at 9 queries. So the lever is not which range enters a
shard, but **how many ranges each shard gets**.

Next, run a training-only exact opportunity audit of cross-shard budget reallocation:
- Move one range from the shard with the least competitive mass to the one with the most, at equal total Q per query.
- Use this round's simulator to compute the same reachable-positive bound.
- Gate it the same way before any model or judge work.

If its bound is also under about 1% of queries, routing at fixed Q is near its ceiling, and the remaining H gap needs
more ranges (cost) rather than better choices.
