## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 72 | 22,025 |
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
| Subtotal | | | 30,746 |
| Contingency 20% | | | 6,149 |
| **Total** | | | **36,895** |

index 79.8 TB, cores needed 1483, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 72 servers, $22,025, compute-bound
  index option AX162-4: 24 servers, $50,904, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 367 | - |
| text_bytes | 1115 | - |
| ns_per_doc | 0.235 | 0.173 |
| probe_frac | 0.526 | 0.386 |
| qps | 100 | 73.5 |
| price_mult | 1 | 0.813 |
| pages | 1e+11 | 7.63e+10 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| ns_per_doc | 0.1 to 0.7 | 22,212 | 88,286 | 66,074 |
| price_mult | 0.95 to 1.4 | 35,050 | 51,653 | 16,603 |
| probe_frac | 0.45 to 0.75 | 33,224 | 47,908 | 14,683 |
| cache_hit | 0.55 to 0.3 | 30,288 | 41,300 | 11,012 |
| smt_gain | 1.45 to 1.15 | 33,958 | 40,566 | 6,607 |
| gpu_docs_s | 2200 to 570 | 36,293 | 39,605 | 3,312 |
| text_bytes | 900 to 2000 | 36,716 | 38,907 | 2,192 |
| anchor_bytes | 120 to 1070 | 36,845 | 38,912 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 36,315 | 37,766 | 1,451 |
| training_usd | 300 to 1500 | 36,535 | 37,975 | 1,440 |
| fetch_bytes | 40000 to 70000 | 36,605 | 37,475 | 870 |
| fetch_overhead | 1.15 to 1.6 | 36,750 | 37,330 | 580 |
| builder_docs_s | 24000 to 6000 | 36,895 | 37,262 | 367 |
| parse_pages_core_s | 2200 to 500 | 36,895 | 36,895 | 0 |
| nav_bytes | 15 to 45 | 36,895 | 36,895 | 0 |
| links_per_page | 60 to 120 | 36,895 | 36,895 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 36,895 | 36,895 | 0 |
| index_bytes | 330 to 440 | 36,895 | 36,895 | 0 |
| head_extra_bytes | 100 to 400 | 36,895 | 36,895 | 0 |

All inputs at cheap end: $17,188   all at expensive end: $234,643
Monte Carlo over the priors: P(total < $30k) = 2%, median $56,579, p90 $86,473

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 8,982 | 14,121 | 33,209 |
| 30B | 14,928 | 30,345 | 86,142 |
| 100B | 36,895 | 89,020 | 271,092 |
| 200B | 68,569 | 172,820 | 536,963 |
