# 28B · Rebuild and frozen E61 transfer

29 Dec 2026. Base 738deaf. The owner authorized the 14-shard corpus rebuild after the [28A inventory](runs/phase28a/e61.json) blocked transfer. This changes only input availability and the job allowance for this round. Keep 28A as published. [Original gates](REGISTRY-28A.md) and [machine registration](docs/registry-28b.json). Commit before dispatch.

## Primary test

- Rebuild all 138,364,198 v2 passages from the 70 MS MARCO tar members in stored order, five per free standard runner, 14 shards as in run 51500186535. No corpus on the laptop. Use the 24E text field, graph bisection, 64 ranges, shard-local scores and 24E frozen query text, routes and Q/Q+3 budgets from the earlier shard records. The assessed roster is the original Q K160 row order (53 DL21, 76 DL22). Extract only members.json from the topics archive. Do not open judgments.
- R0 is Q, R3 is Q+3. I0 is Q with the frozen I-full model 7f75aef7eec26979 using the fast Rust route and the E55 list rule ceil(4096 × shard docs / 104938071). No model, label, threshold or query changes. Use exact top 160 per routed shard. Check the optimized features and serving domain against the E48 reference and proof checks. Require verified index generations, matching query statistics, matching R0/R3 domains, unchanged selected size I0 vs R0, clean checks and complete panels. Report fallback and any local control differences.
- Use the 24E merge order by decreasing integer score times the shard unit, then increasing shard and internal ID. Require 160 distinct pages for every head. Require ordered global R0 and R3 controls to agree with archived Q and Q+3 on every query. Stop before judging on mismatch or incomplete inputs. Hash canonical JSON of ordered [qid, list of decimal external ID strings] rows separately per set and arm, UTF-8 compact separators, no trailing newline. Commit and push digests before opening judgments. The encrypted private artifacts contain the candidate texts and waves. Publish only aggregates, anonymous paired measurements and hashes.
- Score the full deduplicated union once, same backend on all arms, via e19v2.judge. Frozen MiniLM-L6 fbf9045, fp32, no TF32, offline on laptop, batch 32 (16 then 8 only after OOM), 3.5 GiB limit. E13g uses the summed query dfs, lead plus evidence on 240 stored tokens. Use the exact 24E evaluate_prefix gain, tie order and denominator over all assessed queries. Score held-out judgments once after the list freeze. Report paired 95% bootstrap intervals via e26_matrix.boot (seed 2406, 10,000 shared draws), wins, losses, ties, control drift vs 24E, H overlap, grade ≥2 recall at 160 and the ideal within-pool ranking as descriptive diagnostics.
- **Pass** iff I0 minus R3 is ≥ −0.003 on each set and ≥ +0.005 for the arithmetic mean of the two deltas. Decide on unrounded point estimates. An interval crossing zero limits the interpretation. No automatic production switch, pricing change, tuning or additional corpus trial.

## Additional unjudged check on the same packets

Measure the E44 keyed contact requirement at the actual 14-shard merged shallow rank 160, for I0 and R3. Use the same global key including tie order. Open if fewer than 160 retained hits. For each nonempty certificate take its best possible key using the first document in the range. Select ranges whose best key can meet the cutoff. Count a shard once if any range qualifies. Test whether augmenting the retained hits with exact local head entries in the selected ranges, deduplicating and merging, recovers the ordered exact 160. Report every mismatch. This is a replay of demand and correctness on 14 shards only. No timing, savings, 953-shard inference or change to E61. Keep the exact candidate lists independent of this diagnostic.

| ID | Inclusive prediction | Scope |
|---|---|---|
| 28A-F22 | [−0.008, +0.030] | DL21 I0−R3 nDCG@10 |
| 28A-F23 | [−0.012, +0.040] | DL22 I0−R3 nDCG@10 |
| 28B-F01 | [5, 13.5] | I0 mean contacted shards per query, 129 queries |
| 28B-F02 | [5, 13.5] | R3 same endpoint |
| 28B-F03 | [0, 0] | Exact reconstruction mismatches across 258 heads |

Count each inherited forecast once on resolution. Record misses and all attempts. Pilot checks before registration are synthetic wire tests, model availability, encryption and the old unjudged artifact schema. No rebuilt index or new transfer endpoint was inspected.

## Resources and stops

One free ubuntu-latest matrix with 14 jobs, 255 minutes each, then serial CI. Only transport, environment or implementation failures permit a logged recovery of failed work on identical inputs. No selecting machines or replacing a valid result. Skip CI for the registration and hash-only checkpoints. Standard runner costs only, $0 paid. Keep private scratch below 3 GB on C, D free ≥6 GB, no WSL virtual disk growth, one 5G heavy group, two local threads. A missing shard, wrong generation, missing pair, broken seal, or failed validity gate blocks dependent conclusions. Preserve all failures and never impute a score.
