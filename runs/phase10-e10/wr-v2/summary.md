nDCG@10, DL21 / DL22. Every size is 14 shards (graph-bisected, 64 ranges each); routed = 4/64 per shard with the frozen train2k router.

| Passages | BM25 full | W full | FINAL full | **W routed** | FINAL routed |
|---:|---|---|---|---|---|
| 138,364,198 | 0.430 / 0.259 | 0.659 / 0.502 | 0.605 / 0.440 | **0.599 / 0.439** | 0.553 / 0.362 |

### Controls reproduce (D4.1, within .001 of stage 4)

- Wfull dl21: 0.6588 vs stage 4 0.6589 (-0.0001)
- Wfull dl22: 0.5020 vs stage 4 0.5021 (-0.0000)
- Ffull dl21: 0.6052 vs stage 4 0.6052 (+0.0000)
- Ffull dl22: 0.4399 vs stage 4 0.4399 (+0.0000)
- B dl21: 0.4302 vs stage 4 0.4302 (+0.0000)
- B dl22: 0.2595 vs stage 4 0.2595 (+0.0000)
D4.1: **pass**

### Pass rule for routed W at 138M (E10-REVIEW Test 2)

| Set | W routed | predicted | W - FINAL routed | predicted | W - BM25 full | own-ranker gap (W routed - W full) | D4.3 97.5% lower bound of W - FINAL |
|---|---:|---|---:|---|---:|---:|---:|
| dl21 | 0.5992 | 0.490-0.570 **miss** | +0.0457 pass | +0.015-+0.065 ok | +0.1690 pass | -0.0597 | +0.0190 pass |
| dl22 | 0.4388 | 0.335-0.420 **miss** | +0.0765 pass | +0.015-+0.070 **miss** | +0.1793 pass | -0.0633 | +0.0520 pass |

**Test 2 at 138,364,198 passages: PASS** (W beats routed FINAL by ≥ .010, W ≥ exhaustive BM25 − .010, and the bootstrap lower bound > −.010 on both sets).

### E11.4 A: opportunity in the merged working pool of 320 (first 128 protected, oracle choice of 32 from ranks 129-320)

| Mode | Set | R@160, W160 pool | R@160, oracle 128 + 32 | additional | oracle nDCG@10, W160 pool | oracle nDCG@10, 320 pool |
|---|---|---:|---:|---:|---:|---:|
| full | dl21 | 0.3802 | 0.4762 | +0.0960 | 0.7910 | 0.8317 |
| full | dl22 | 0.1631 | 0.2205 | +0.0574 | 0.6301 | 0.7089 |
| routed | dl21 | 0.2610 | 0.3085 | +0.0475 | 0.6958 | 0.7278 |
| routed | dl22 | 0.1095 | 0.1409 | +0.0314 | 0.5306 | 0.5899 |

E11.4 A (full mode, ≥ .005 additional achievable R@160 on both sets): **continue E11**.
