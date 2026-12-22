E11.4 B at full: Recall@160 (grade >= 2) and oracle nDCG@10 of three equal-budget pools of 160; judged queries only.

| Mode | Set | R@160 W | R@160 E11 | R@160 ablation | ΔR E11−W (95% CI) | oracle W | oracle E11 | oracle ablation | queries changed E11 / abl | replacements/query E11 / abl |
|---|---|---:|---:|---:|---|---:|---:|---:|---|---|
| full | dl21 | 0.3802 | 0.3846 | 0.3891 | +0.0044 (-0.0036, +0.0112) | 0.7910 | 0.7930 | 0.7941 | 100% / 100% | 13.2 / 10.5 |
| full | dl22 | 0.1631 | 0.1637 | 0.1646 | +0.0006 (-0.0068, +0.0070) | 0.6301 | 0.6329 | 0.6356 | 99% / 100% | 12.6 / 10.9 |
| routed | dl21 | 0.2610 | 0.2611 | 0.2632 | +0.0001 (-0.0081, +0.0085) | 0.6958 | 0.6954 | 0.6970 | 100% / 100% | 14.3 / 11.3 |
| routed | dl22 | 0.1095 | 0.1122 | 0.1116 | +0.0027 (-0.0011, +0.0063) | 0.5306 | 0.5348 | 0.5343 | 99% / 100% | 13.2 / 10.8 |

First 160 of each working pool reproduce W: 0 mismatching queries.

Gates (full mode):
1. ΔR@160 ≥ +.005 on both sets: **FAIL**
2. no reduction in oracle nDCG@10 on either set: **pass**
3. mean R@160 gain over the ablation ≥ +.002: -0.0027 **FAIL**

**E11.4 B: FAIL, retire E11**

| Prediction (E10-REVIEW E11.3) | Measured | Predicted | Held? |
|---|---:|---|---|
| replaced_queries | +0.9922 | +0.350 to +0.750 | **no** |
| replacements | +12.8295 | +3.000 to +14.000 | yes |
| dR_dl21 | +0.0044 | +0.003 to +0.015 | yes |
| dR_dl22 | +0.0006 | +0.002 to +0.012 | **no** |
| dR_routed_dl21 | +0.0001 | +0.002 to +0.015 | **no** |
| dR_routed_dl22 | +0.0027 | +0.002 to +0.015 | yes |
