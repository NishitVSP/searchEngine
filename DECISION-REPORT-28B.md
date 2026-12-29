# 28B · Frozen I0 transfer to 138 million passages

29 December 2026 · [Registration](REGISTRY-28B.md) · [Measured results](runs/phase28b/summary.json) · [14-shard run](https://github.com/NishitVSP/searchEngine/actions/runs/52465205392) · [Morning note](docs/MORNING-28B.md)

**Keep R3.** I0 beat the existing router at the same range count on both sets. Against the deployed, wider R3 route it lost 0.01415 on DL21 and gained 0.01373 on DL22. The equal-set mean was −0.000210. Both parts of the transfer rule failed. Leave the router, serving code path, judge and fleet unchanged.

## 1. E61 decision

Measured nDCG@10 on all 129 original MS MARCO v2 passage topics. Each route supplies 160 candidates to the same frozen MiniLM-L6 judge. R0 uses the original Q budget, R3 uses Q+3, and I0 spends exactly Q ranges with the frozen interval model.

| Set | Topics | R0 | R3 | I0 | I0 − R3 | Paired 95% interval | I0 wins / losses / ties vs R3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DL21 | 53 | 0.605237 | 0.631199 | 0.617053 | −0.014146 | [−0.030372, +0.000924] | 9 / 19 / 25 |
| DL22 | 76 | 0.464137 | 0.466693 | 0.480419 | +0.013726 | [−0.003569, +0.032071] | 25 / 14 / 37 |

- The [28A rule](REGISTRY-28A.md) required each delta ≥ −0.003. DL21 missed by 0.011146. DL22 passed.
- The arithmetic mean of the two deltas had to reach +0.005. It fell short by 0.005210. The script compares full precision before rounding.
- Both paired intervals contain zero. The decision follows the frozen point estimates. The evidence leaves uncertainty about the direction of each population effect.
- Against R0, I0 gained +0.011816 on DL21 and +0.016283 on DL22. The paired intervals [−0.004834, +0.029010] and [−0.002047, +0.034885] also contain zero. The registered comparator remains R3.

## 2. Where the difference arose

Measured with the same candidate lists and one evaluation. Recall counts judgments of grade ≥2. The pool ceiling ranks those 160 by true grade with whole-set ideal DCG as denominator. The ordering gap is the ceiling minus MiniLM nDCG@10. H overlap is the fraction of the whole-domain lexical top 160 present in the routed pool.

| Set | Route | Mean ranges per shard | H overlap | Recall@160 | Pool ceiling | Ordering gap | Unjudged@10 |
|---|---|---:|---:|---:|---:|---:|---:|
| DL21 | R3 | 11.66 | .7598 | .3298 | .8230 | .1918 | .0415 |
| DL21 | I0 | 8.66 | .7689 | .3343 | .8055 | .1885 | .0698 |
| DL22 | R3 | 13.21 | .7350 | .1384 | .6645 | .1978 | .0868 |
| DL22 | I0 | 10.21 | .7836 | .1519 | .6772 | .1967 | .0737 |

**DL21 is the important counterexample.** I0 raised recall by .00450 yet lowered the best possible judged top ten by .01744. The smaller ordering gap recovered .00329, leaving the observed .01415 loss. On DL22 the ceiling rose .01266 and the smaller gap added .00107. Broad recall and H overlap alone would have selected the wrong winner on DL21. These are arithmetic decompositions under incomplete judgments. More unjudged results in I0's DL21 top ten limit causal interpretation.

[27C](DECISION-REPORT-27C.md) measured v1 gains over R3 on all three sets. [28A](DECISION-REPORT-28A.md) measured a roughly 27% paid CPU reduction and 21–23% fewer read bytes on one 104.9M-page FineWeb shard. Those results stand. Neither determines the quality of the results a different corpus returns.

## 3. What was frozen and checked

1. **Before rebuild** we extended the blocked 28A test in [2f9290f](https://github.com/NishitVSP/searchEngine/commit/2f9290f) with the same model, cohorts, thresholds and comparison. [The workflow](.github/workflows/e61-v2.yml) ran [one script per shard](scripts/e61-runner.sh) on standard public runners. Each loaded five consecutive members of the 70-member [passage tar](https://msmarco.z22.web.core.windows.net/msmarcoranking/msmarco_v2_passage.tar) by byte range. The full collection path skipped judged-document selection. Only member offsets were extracted from the mixed topics archive on runners.
2. **Index and routing.** The 14 shards totaled 138,364,198 passages. Each used `text:1:0.4`, graph bisection, shard-local statistics, 64 ranges, and the E55 list cutoff `ceil(4096 × shard_pages / 104938071)`. The fast I0 model was [I-full](runs/phase27c/models/I-full.txt), FNV64 `7f75aef7eec26979`. Its SHA-256 is in the [registry](docs/registry-28b.json). The opt-in `e48-check --exact-out` export preserves the full routed-domain top 160 separately from the first wave. E48 reference, manifest, route, score and certificate checks passed. No fallback. R0 and R3 reused archived schedules and domains.
3. **Controls.** All 3,612 local control lists (14 × 129 × 2) and 258 ordered global control lists matched [24E](https://github.com/NishitVSP/searchEngine/actions/runs/51500186535). Merge order is decreasing integer score times shard unit, then increasing shard and internal ID. Every global list has 160 distinct passages. All 14 encrypted packets matched the hashes in the job logs. [b6516e4](https://github.com/NishitVSP/searchEngine/commit/b6516e4) published [the ordered-list hashes](runs/phase28b/heads.json) before inference or opening grades.
4. **One evaluation.** The union contained 25,304 unique set/query/passage rows. The offline RTX 3050 ran MiniLM-L6 revision `fbf9045` in fp32, TF32 off, batch 32. E13g sums each query term's document frequency across shards. It takes at most 29 query tokens and 240 body tokens. For bodies longer than 192 tokens it joins the lead to a selected evidence span. The score digest and candidate hashes were checked before grading. The 24E metric uses linear gains and stable candidate order on tied logits. [Paired intervals](runs/phase28b/bootstrap.json) use 10,000 draws with shared query indices and seed 2406. [44d5bf6](https://github.com/NishitVSP/searchEngine/commit/44d5bf6) recorded the results. No training, threshold changes, new dataset selection or second evaluation occurred.

## 4. Repair demand on these 14 shards

The [replay](python/e61_merge.py) uses the merged first-wave cutoff including shard and document tie order. A short head leaves the cutoff open. A nonempty certificate qualifies if the best score and earliest ID in its range can reach that cutoff. Count each shard once, then add exact local top-160 hits from the selected ranges to the retained hits, deduplicate and remerge. The replay used actual certificates. It neither timed repair requests nor supplied any candidates to E61.

| Route | Mean contacts out of 14 | Median / p99 | Mean ranges queried for repair | Already exact out of 129 | Local retries | Wrong reconstructed orders |
|---|---:|---:|---:|---:|---:|---:|
| R3 | 12.8217 | 13 / 14 | 135.35 | 2 | 17 | 0 |
| I0 | 12.8837 | 13 / 14 | 108.95 | 5 | 0 | 0 |

I0 selected 19.5% fewer repair ranges while contacting eight more shards in total across the 129 queries. Local retries count a different event. The pruning threshold tracks four hits per shard, only 56 across 14 shards against a target of 160. The separate retained heap can still return up to 160 per shard. The geometry changes at 953 shards. The production repair allowance remains unverified.

## 5. Numerical drift and the separate E62 experiment

**Post hoc control check.** The earlier 24E CPU and current GPU fp32 runs used identical candidate controls. R0/R3 nDCG changes were −.000963/−.000645 on DL21 and −.000181/−.000181 on DL22. The [logit audit](runs/phase28b/drift.json) found no absolute change above .0001 on either control. The largest was .000021. Even so, 19 DL21 and 15 DL22 R3 queries changed order at ten. All E61 comparisons use scores from the same new pass.

**Separately registered follow-up.** After observing those small differences, we committed [E62](E62.md) in 44d5bf6 before counting repeated inputs. Within each arm and query, [the offline check](python/e62_reuse.py) groups exactly equal unpadded token tuples with matching segment boundaries. It assigns the earliest candidate's saved score to each member, then applies the original stable ranking. It uses no grades and performs no new inference. All 84 R3 positions differing between 24E and 28B contained different passage IDs with identical model inputs. This is distinct from the following within-run reuse test.

| Route | Rows that could be skipped out of 20,640 | Max within-group spread | Changed orders / 129 | Changed memberships / 129 | Decision |
|---|---:|---:|---:|---:|---|
| R3 | 2,262 (10.96%) | .000005 | 14 | 3 | Retire |
| I0 | 2,308 (11.18%) | .000005 | 12 | 0 | Retire |

Both arms meet the ≥5% row reduction and ≤.0001 spread limits. Both violate zero order changes. [Results](runs/phase28b/reuse.json) describe a saved-score counterfactual. Repacking live batches can move other scores too. No speedup, GPU savings or relevance effect is claimed.

## 6. Forecast audit

Intervals are inclusive. The two 28A forecasts enter the ledger once, here. E61 held four of five. The DL21 delta was .006146 below its lower bound. E62 held all five, including the prediction that the policy would change ordering. No forecasts remain unscored in this round.

| ID | Endpoint | Interval | Observed | Result |
|---|---|---|---:|---|
| 28A-F22 | DL21 I0 − R3 nDCG@10 | [−.008, +.030] | −.014146 | **Missed** |
| 28A-F23 | DL22 I0 − R3 nDCG@10 | [−.012, +.040] | +.013726 | Held |
| 28B-F01 | I0 contacts per query | [5, 13.5] | 12.883721 | Held |
| 28B-F02 | R3 contacts per query | [5, 13.5] | 12.821705 | Held |
| 28B-F03 | Incorrect reconstructed heads | [0, 0] | 0 | Held |
| E62-F01 | R3 skipped fraction | [.02, .30] | .109593 | Held |
| E62-F02 | I0 skipped fraction | [.02, .30] | .111822 | Held |
| E62-F03 | R3 changed orders | [1, 45] | 14 | Held |
| E62-F04 | I0 changed orders | [1, 45] | 12 | Held |
| E62-F05 | R3 max logit spread | [0, .00005] | .000005 | Held |

The [E61 checkpoint](runs/phase28b/summary.json) ends at 493. The [ledger](LEDGER.md) after E62 totals **498 evaluated, 380 held, 118 missed**.

## 7. Execution, limitations and reproduction

- **$0 paid.** [All 14 jobs](runs/phase28b/attempts.json) finished on attempt one. The rebuild ran from 06:32:46 to 06:54:28 UTC, 21m42s elapsed and 3h34m41s summed job time. Job lengths ranged from 10m42s to 21m40s. Encrypted outputs totaled 49,206,784 bytes. Indexes were temporary on the runners. The laptop received candidate data only.
- **Local time and resources.** Work began at 06:25:57 UTC. A long interruption separated the unjudged merge from the list-hash commit. Work resumed around 14:55 UTC using the same packets. The [sample record](runs/phase28b/resources.json) covers the active windows through report preparation, with a gap during the interruption. Sampled C and D free space stayed above 56.75 and 7.18 GB, scratch below 1.25 GB. The virtual disk length stayed at 143,493,431,296 bytes in all samples. The heavy scope was capped at 5 GiB and two threads. [GPU inference](runs/phase28b/metrics.json) including setup took 62.27 s with 421,527,552 bytes peak reserved by PyTorch and no OOM. A synthetic fixture missing its sets field was corrected before the data run.
- **Public review.** Run the first command with the standard library and the second with NumPy. They check published hashes and aggregates, recompute decisions, challenge the verifier with invalid records and reproduce uncertainty from anonymous paired values. Neither command reopens grades or contacts a runner.

```bash
python3 scripts/reproduce_28b.py --check
python3 scripts/reproduce_28b.py --bootstrap
```

- **Private reconstruction.** Running `python3 scripts/reproduce_28b.py` without flags prints the packet generation and merge procedure. This depends on the original [24E workflow](.github/workflows/e26v2.yml) archives, including topics artifact `17733485628` and per-shard workloads from run `51500186535`. Those archives expire. Once unavailable, reconstruction requires regenerating matching 24E inputs and checking hashes. Rebuilt packets have two-day retention and require the recipient key. Private keys, candidate lists, queries, passage text and grades are excluded from this publication. Public review cannot independently recover the private inputs.
- **Original execution order.** After `e61_merge.py unpack`, `merge`, the seal commit and `check`, we used the following stages. These document the historical run. A guard refuses to overwrite published metrics or re-evaluate the same sealed work directory. The final two commands are the later audits, separated by the E62 registration.

```bash
python3 -B python/e61_eval.py judge "$W"
python3 -B python/e61_eval.py extract-grades "$W"
python3 -B python/e61_eval.py score "$W"
python3 -B python/e61_results.py --write
python3 -B python/e61_drift.py "$W"
# E61 results and E62 registration committed here.
python3 -B python/e62_reuse.py "$W"
```

## 8. Deployment and one next experiment

R3 remains the reference at **$26,998.11/month** for 46 index hosts and eight judge GPUs at 50 q/s over 100B pages. This is the prior model with 40% assumed cache hits and unverified 6 GB/s host bandwidth. This round changes the cost by $0. It provides no live 100B latency or throughput measurement.

**Next, test one range substitution at fixed Q on train2k only.** On a training split, compare the last I0 range with the best R3-only range using pre-search features. Estimate the incremental gain in the ideal top ten of the *merged* pool after a swap. Use out-of-fold estimates and a no-swap option. Compare with plain I0 and an unconditional swap on an untouched training split at equal counts. Register judged quality, pool ceiling and extra CPU and read limits before running. This directly tests whether protecting a small number of high-gain candidates can recover quality without paying for Q+3 throughout. Do not choose any threshold on DL21 or DL22.
