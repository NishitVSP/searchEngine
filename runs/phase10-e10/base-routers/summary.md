The base (BM25, top 10, 20/64 ranges, safe threshold) on 8.8M MS MARCO passages, unrounded nDCG@10, with each router used in the project. The exhaustive unpruned index scores 0.505891 / 0.477707 / 0.230018.

| Router | DL19 | gap | DL20 | gap | dev | gap | Within 0.010 on all three? |
|---|---:|---:|---:|---:|---:|---:|---|
| E5d (cost model's probe_frac) | 0.496535 | −0.009356 | 0.473905 | −0.003802 | 0.220951 | −0.009067 | yes |
| E7b (REPORT's 0.495 row; E10 timing routes) | 0.495099 | **−0.010792** | 0.473905 | −0.003802 | 0.221248 | −0.008770 | **no (DL19)** |
| train2k (frozen 22 Dec; Stage 5 routes) | 0.509032 | +0.003142 | 0.476160 | −0.001547 | 0.220019 | −0.009999 | yes, by 0.0000007 on dev |
