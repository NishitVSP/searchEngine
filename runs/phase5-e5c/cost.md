## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 166 | 50,779 |
| Page text + link text, 2 copies | SX135 | 2 | 1,062 |
| URL frontier + seen-set | SX135 | 1 | 531 |
| Crawlers | AX42 | 11 | 1,330 |
| Page encoder GPUs (weights, quality, codes, shard) | GEX45 | 6 | 1,505 |
| Generative navigational index, serving | GEX45 | 2 | 502 |
| Model retraining, rented GPU hours | GPU | - | 600 |
| Index builders (+1 spare) | AX102 | 2 | 612 |
| Link text: outlinks sorted to their targets | AX102 | 1 | 306 |
| Query routers + reranker | AX102 | 3 | 918 |
| Staging | AX102 | 1 | 306 |
| Off-site copy of page text + link text | B2 | - | 900 |
| Monitoring, failover IPs | cloud | - | 150 |
| Subtotal | | | 59,501 |
| Contingency 20% | | | 11,900 |
| **Total** | | | **71,401** |

index 75.8 TB, cores needed 2632, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 166 servers, $50,779, compute-bound
  index option AX162-4: 56 servers, $118,776, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 347 | - |
| text_bytes | 1115 | - |
| ns_per_doc | 0.235 | 0.0743 |
| probe_frac | 0.56 | 0.177 |
| qps | 100 | 31.6 |
| price_mult | 1 | 0.42 |
| pages | 1e+11 | 3.65e+10 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| ns_per_doc | 0.1 to 0.7 | 36,895 | 191,069 | 154,174 |
| probe_frac | 0.41 to 0.75 | 55,249 | 91,957 | 36,708 |
| price_mult | 0.95 to 1.4 | 67,831 | 99,961 | 32,130 |
| gpu_docs_s | 2200 to 570 | 70,798 | 74,110 | 3,312 |
| text_bytes | 900 to 2000 | 71,221 | 73,413 | 2,192 |
| anchor_bytes | 120 to 1070 | 71,351 | 73,417 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 70,820 | 72,271 | 1,451 |
| training_usd | 300 to 1500 | 71,041 | 72,481 | 1,440 |
| fetch_bytes | 40000 to 70000 | 71,110 | 71,981 | 870 |
| fetch_overhead | 1.15 to 1.6 | 71,256 | 71,836 | 580 |
| builder_docs_s | 24000 to 6000 | 71,401 | 71,768 | 367 |
| parse_pages_core_s | 2200 to 500 | 71,401 | 71,401 | 0 |
| nav_bytes | 15 to 45 | 71,401 | 71,401 | 0 |
| links_per_page | 60 to 120 | 71,401 | 71,401 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 71,401 | 71,401 | 0 |
| index_bytes | 286 to 420 | 71,401 | 71,401 | 0 |
| head_extra_bytes | 100 to 400 | 71,401 | 71,401 | 0 |

All inputs at cheap end: $26,255   all at expensive end: $367,232
Monte Carlo over the priors: P(total < $30k) = 0%, median $108,812, p90 $175,188

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 12,653 | 24,399 | 67,715 |
| 30B | 25,206 | 61,914 | 188,924 |
| 100B | 71,401 | 191,803 | 615,413 |
| 200B | 137,580 | 379,119 | 1,224,871 |
