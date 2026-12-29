# 28B morning note · 29 December 2026

**Keep R3.** All 14 free runners rebuilt 138,364,198 passages. Frozen I0 improved on the equal-budget R0 control twice. It lost to the wider R3 route on DL21 and missed the two-set rule.

| Measured nDCG@10 | R0 | R3 | I0 | I0 − R3 | Paired 95% interval |
|---|---:|---:|---:|---:|---:|
| DL21 | .6052 | .6312 | .6171 | −.01415 | [−.03037, +.00092] |
| DL22 | .4641 | .4667 | .4804 | +.01373 | [−.00357, +.03207] |

DL21 fell below −.003. The mean was −.00021 against a required +.005. Both intervals include zero. No change to the modeled **$26,998.11/month** at 50 q/s for 100B pages on 46 index hosts and eight judge GPUs. No live 100B test.

- **Why DL21 matters.** I0 improved recall@160 by .0045 but reduced the ideal ranking of those candidates by .0174. Counting relevant passages missed the loss at the top.
- **Validity.** All 258 global control lists matched 24E in order. We published the list hashes before one shared GPU pass on 25,304 pairs and one evaluation. The 14-shard repair replay recovered all 258 I0/R3 heads. Demand at 953 shards remains unknown.
- **E62.** Reusing scores for identical judge input would skip 10.96% of R3 rows. It changed 14 top-ten orders and three memberships in replay. Retire the policy.
- **Accounting.** $0 paid. Rebuild wall time 21m42s. Nine of ten forecasts held. DL21 missed below its range. The ledger now has 498 evaluated, 380 held and 118 missed.

**Next experiment** on train2k only. Test whether one range swap at fixed Q can protect the highest-gain passages without the cost of Q+3.

[Report](../DECISION-REPORT-28B.md) · [Registration](../REGISTRY-28B.md) · [Runner jobs](https://github.com/NishitVSP/searchEngine/actions/runs/52465205392) · [Review script](../scripts/reproduce_28b.py)
