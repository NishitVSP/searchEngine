## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 258 | 78,922 |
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
| Subtotal | | | 87,643 |
| Contingency 20% | | | 17,529 |
| **Total** | | | **105,172** |

index 75.8 TB, cores needed 4121, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 258 servers, $78,922, compute-bound
  index option AX162-4: 86 servers, $182,406, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 347 | - |
| text_bytes | 1115 | - |
| ns_per_doc | 0.388 | 0.0783 |
| probe_frac | 0.531 | 0.107 |
| qps | 100 | 20.2 |
| price_mult | 1 | 0.285 |
| pages | 1e+11 | 2.41e+10 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| ns_per_doc | 0.15 to 0.7 | 47,173 | 181,525 | 134,351 |
| probe_frac | 0.354 to 0.75 | 73,603 | 144,082 | 70,479 |
| price_mult | 0.95 to 1.4 | 99,913 | 147,241 | 47,327 |
| gpu_docs_s | 2200 to 570 | 104,570 | 107,882 | 3,312 |
| text_bytes | 900 to 2000 | 104,993 | 107,184 | 2,192 |
| anchor_bytes | 120 to 1070 | 105,122 | 107,188 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 104,592 | 106,042 | 1,451 |
| training_usd | 300 to 1500 | 104,812 | 106,252 | 1,440 |
| fetch_bytes | 40000 to 70000 | 104,882 | 105,752 | 870 |
| fetch_overhead | 1.15 to 1.6 | 105,027 | 105,607 | 580 |
| builder_docs_s | 24000 to 6000 | 105,172 | 105,539 | 367 |
| parse_pages_core_s | 2200 to 500 | 105,172 | 105,172 | 0 |
| nav_bytes | 15 to 45 | 105,172 | 105,172 | 0 |
| links_per_page | 60 to 120 | 105,172 | 105,172 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 105,172 | 105,172 | 0 |
| index_bytes | 286 to 420 | 105,172 | 105,172 | 0 |
| head_extra_bytes | 100 to 400 | 105,172 | 105,172 | 0 |

All inputs at cheap end: $31,834   all at expensive end: $367,232
Monte Carlo over the priors: P(total < $30k) = 0%, median $125,467, p90 $182,057

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 15,589 | 34,677 | 101,486 |
| 30B | 35,485 | 92,015 | 291,706 |
| 100B | 105,172 | 294,585 | 956,798 |
| 200B | 205,857 | 583,950 | 1,908,374 |
