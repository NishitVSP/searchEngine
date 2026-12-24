# [the implementer] — continue 24F using the completed 24E results

This is my follow-up to ASTRA-24F-Which-128-Should-MiniLM-Read.md, which you already have. Proceed autonomously. Keep the original research question, gates, forecasts and stopping rules intact. I want the best measured quality, throughput and monthly cost at 100B pages. Treat $30k as a comparison point.

**Resume from your current state.** If a job is live, let it finish. If you already registered or started 24F, preserve that commit, outputs and all old decisions. Append a dated audit before new measurements. Classify any previously inspected check as retrospective. Never restart solely because of this message. If 24F already stopped, keep that result, complete the accounting audit and report why it stopped. No parallel checkout writer.

## 1. Use the right baselines

I reviewed [24E at e3d8a4c](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/DECISION-REPORT-24E.md). Check later commits first. Keep your reported decisions pending the audit.

| Objective | Comparator | 24E model |
|---|---|---:|
| Nominal 50 average q/s | Q+3/160 | $26,697, 46 index hosts + 7 billed judge GPUs |
| Higher quality at 50 | Q+3/320 | $29,539, 48+14, two-child serving still conditional |
| Combined stress at 50 | Q+1/160 | $28,768, 50+9 |
| Economical 75 and 100 | Q/160 | $29,502 and $37,012 |
| Mechanism isolation | Q+1 routing, certified 160, judge 160 | Compare at the same routing policy |

Keep Q+1 → 128 as the registered 24F primary. Do not implement a variable-depth predictor in parallel. The first question is whether selecting *which documents* to judge beats a cheap control. Compare both at equal work. Keep fixed 224 as a control. Preserve the Q and Q+3 transfer conditions in the original file.

**First action if artifacts are expiring.** Inventory the 24E trace manifests and the actual Stage 5 and E13h expiration times. Preserve already-authorized compact inputs for the accepted shallow replies, exact heads, parent IDs, store offsets, selected evidence, baseline frame times and checksums. Freeze any new capture before running it. Keep restricted tokens out of public commits. Do not rebuild the 105M shard until you know the cheap v1 pilot warrants it. Do not disturb any active process.

## 2. Resolve three accounting discrepancies before quoting a new QPS or price

These are source-review findings. Keep the historical tables and publish a reconciliation. No fresh relevance run is required for this audit.

### A. Same queue definition at every depth

[frontier_24e.py lines 52–65](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/python/frontier_24e.py#L52-L65) loads E20 for depth 160 and accepts parent tables only above 160. The [published frontier JSON](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/runs/phase24e/frontier/frontier-24e.json) lists parent depths 224 and 320. This explains why the old fixed-fleet maximum can differ from the new queue table.

- Seven billed, full transfer, depth 160. E20 gives 64.0625 peak misses/s, or 53.39 average q/s at 40% cache. [E26's 160 table](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/runs/phase24e/service/parent-160.json) gives 62.70, or 52.25 average q/s using the tabulated passing rate. These are judge limits. Reapply CPU, RAM and disk. Q+3's reported CPU ceiling is only 50.04 q/s.
- I computed the first billed count whose committed FIFO entry reaches 60 peak misses/s. The columns below use full, half and no transfer in that order.

| Depth | [24E report §4](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/DECISION-REPORT-24E.md#L98-L118) | First qualifying FIFO counts from committed tables |
|---|---|---|
| [160](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/runs/phase24e/service/parent-160.json) | 7 / 8 / 9 | 7 / 8 / 8 |
| [224](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/runs/phase24e/service/parent-224.json) | 10 / 11 / 12 | 10 / 10 / 11 |
| [320](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/runs/phase24e/service/parent-320.json) | 14 / 15 / 17 | 14 / 15 / 16 |

Check for an independent spare rule, different trace or an older summary. Show queue minimum, other billing minimum and final billed count separately. Do not automatically replace a fleet with the lower count.

**Boundary test.** [e26_queue.py](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/python/e26_queue.py#L85-L103) does nine bisections over 0–300, a resolution of 0.586 misses/s. Both 224 with 9 GPUs and 320 with 13 show 59.77 at full transfer. That is a passing lower bound. It does not establish that 60 fails. Run 60 directly for both, test the adjacent count and repeat at all disputed transfer cells. For 100 average q/s also directly test 160 at 120 peak misses/s with 11 and 12 GPUs. Preserve original seeds 7–11, H2, 1,800 seconds, one billed GPU down, zero drops, stable, utilization below one and every seed p99 below 250 ms. Save each seed. Test 70/90/105/140 where those traffic thresholds decide deployment. Use the actual worker count at each offered load, with the old fixed-worker replay as a bridge. Publish the last passing and first failing rates to ≤0.02 misses/s. Use exact load tests for decisions.

Reproduce the old cost and queue paths first. Add a separate consistent parent-queue path for **128, 160, 224 and 320**, with service evidence keyed by arm, backend, transfer, trace and schedule. Fail closed if the requested transfer is missing. Keep the matched E20 path as historical sensitivity. Never apply the depth multiplier to arrivals a second time.

### B. Separate index depth, certified depth, gathered rows and judge count

Currently [frontier_24e.py line 58](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/python/frontier_24e.py#L58) uses judge depth for the repair term. That shorthand is unsafe for 24F. Add explicit fields and regression tests.

```text
arm                       retained K   certified K   gather    judge   proven repair bound at m=4
genuine prefix128                 128           128      ≤128     128   32
24E H160 within one route         160           160      ≤160     160   40
24F packet reuse                  160           160      ≤320     128   40
24F exact-reserve comparison      320           320      ≤320     128   80
24E exact-deep                    320           320      ≤320     320   80
```

The count bound is ceil(certified_K / m). Charge the actual retries and replay costs where known, with K-specific B0 time and bytes for the bound scenario. The E26 exact B0 320 timing was 10.62 vs 9.56 ms for 160. Replicate the old common-unit scenario for comparison. Count bounds alone do not bound elapsed work. Log the realized gather count and the actual smaller judge count for genuinely short requests.

### C. Measure the actual admission path

[e26_queue.py lines 61–63](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/python/e26_queue.py#L61-L63) scale coordinator time by judge depth and independently sample coordinator and device rows. For 24F, decoding up to 320 then judging 128 breaks that proportional assumption. Capture per-parent tuples of gathered rows, fetch bytes, gather latency, decode, E13g selection, features, tree inference, encoding, dispatch, GPU service and return. Sample whole requests so lengths and costs stay correlated. Use the same arrivals for controls. Keep CPU busy time separate from elapsed waiting, and avoid adding the same phase twice.

[e26_service.py](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/python/e26_service.py#L20-L48) has no 128-row arm and its benchmark filters for complete 320-row inputs. Add distinct traces for genuine prefix128, learned 128 and H160. Use actual selected sequences. Keep shorter pools in the workload and report them separately. The old fixed4-B0 web trace is a backend calibration. It cannot establish the actual Q+1 reserve distribution. Report the selector's entire input cost before counting a saved GPU.

## 3. Run the original 24F gates, with these implementation clarifications

1. **Actual reserve first.** The 24E quality matrices came from exact B0 top 320. The [E26 trace notes](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/E26.md) say only 107 of 1,000 requests on one shallow Q+3 K320 trace contained all 320 rows. That single-shard trace cannot tell us what survives after distributed host aggregation. Evaluate Gate A on real accepted K160 replies on the registered 14-shard train layout. Freeze logical host groups, publish shard-only and actual grouped availability, and keep the exact certified head. No tail from partial scores, losing retries or synthetic packet reconstruction from exact B0. If actual transport is unimplemented, label the offline grouping as emulation and withhold a production reuse claim.
2. **Reuse what really matches.** Cache hits for training and scoring require identical corpus generation, qid, external ID, assembled inputs, evidence statistics, model revision, numerical backend, precision and tie policy. Fetch only missing pairs. Preserve the E15 seed-1515 split and the train-only fit. The 400 were used for 24E depth selection, so disclose that history. Do not touch test labels for training, early stopping or choosing C*.
3. **Run the original exact-X diagnostic.** 24E measured shallow K320/K160 CPU ratios 1.017 for Q+1 and 0.990 for Q+3. The former assumed 20% surcharge is obsolete. Exact retrieval still pays for replies, certification and evidence. If the original gates permit this diagnostic, use the same frozen selector on X, measure the quality lost by using packet leftovers, and price the two separately. A successful X-only result cannot rescue a failed packet gate.
4. **Keep the controls honest.** Use identical P, evidence and 128 slots for the learned controls. Include genuine prefix128 at its actual lower serving cost. If Credit fails the frozen comparison, retire the invention as specified. Only advance a simple control under the original permission and its own name. Do not switch to a new choice of pin count, budget or loss after inspecting a miss.
5. **Keep the quality and throughput decisions separate.** The following are rounded landmarks from the 14-shard [24E matrix](https://github.com/NishitVSP/searchEngine/blob/e3d8a4c/DECISION-REPORT-24E.md#L20-L69), applying 24F's existing same-quality tolerances for a possible replacement at 50. Compute decisions on exact scores.

| Metric | Q+1/160 | Q+3/160 | Minimum 24F score to replace Q+3 on this metric | Required delta vs Q+1 |
|---|---:|---:|---:|---:|
| dev MRR@10 | .3455 | .3520 | .3500 | +.0045 |
| DL19 nDCG@10 | .7027 | .7129 | .7079 | +.0052 |
| DL20 | .6573 | .6660 | .6610 | +.0037 |
| DL21 | .6125 | .6318 | .6268 | +.0143 |
| DL22 | .4632 | .4669 | .4619 | −.0013 |

DL21 is a demanding test. Q+1/320 reached .6313. Recovering .0143 of its .0188 observed depth gain is about 76%. This is a comparison, not a mathematical ceiling. Keep all other original criteria, including the document, recall and service checks. Do not mix 14-shard and single-index scores. For 75/100 the incumbent is Q/160, so the predeclared Q transfer matters if unlocked. Be willing to recommend different configurations at different loads.

## 4. Registration, limits and final answer

Record the accounting audit separately from the original 23 forecasts. The JSON comparisons above are known arithmetic. Do not count them as new successful predictions. Before any still-unseen direct boundary checks, register these additional forecasts if there is no existing registration for them.

- At 60 peak misses/s, full transfer and the original E26 simulation inputs, worst-seed p99 at 224 with 9 billed GPUs is 235–275 ms.
- At the same load, 320 with 13 billed GPUs is 235–275 ms.
- At 120 peak misses/s, full transfer, 160 with 11 billed GPUs is 235–275 ms.

The forecasts express uncertainty near the boundary. Only the original all-seed service rule decides feasibility. Run the original-input check before changing traces. For any previously observed cell, report it as a replication and do not re-register it.

Maintain $0 spend, no new page model, no paid GPU, no Colab dependency, ≤10 GB extra local disk, conservative WSL memory and free CPU runners for heavy work. Use the existing authorized single-writer process. Do not start another adaptive-depth experiment, reopen retired work or change the engine default during the trial. No new public upload of restricted text or token sequences.

**Deliver one 24F report with a 24E reconciliation appendix.** Give me the old and new rates, prices and exact boundary tests, the first gate to fail if any, the best simple control, the incremental gain attributable to credit versus extra candidates, then a recommendation at 50, 75 and 100 and under stress. For each recommendation, show the same configuration's quality, sustainable q/s, monthly bill and binding constraint. Distinguish fixed 46+7 from resized fleets. List misses, blockers, pending jobs, source commits and reproducible commands. If 24F fails, keep the corrected 24E choices. Stop there and report back.
