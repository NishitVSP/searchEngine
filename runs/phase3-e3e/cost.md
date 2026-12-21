## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 106 | 32,425 |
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
| Subtotal | | | 41,147 |
| Contingency 20% | | | 8,229 |
| **Total** | | | **49,376** |

index 79.8 TB, cores needed 2190, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 106 servers, $32,425, compute-bound
  index option AX162-4: 36 servers, $76,356, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 367 | - |
| text_bytes | 1115 | - |
| ns_per_doc | 0.347 | 0.173 |
| probe_frac | 0.526 | 0.262 |
| qps | 100 | 49.8 |
| price_mult | 1 | 0.608 |
| pages | 1e+11 | 5.44e+10 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| ns_per_doc | 0.1 to 0.7 | 22,212 | 88,286 | 66,074 |
| price_mult | 0.95 to 1.4 | 46,907 | 69,126 | 22,219 |
| probe_frac | 0.45 to 0.75 | 43,503 | 65,527 | 22,025 |
| cache_hit | 0.55 to 0.3 | 39,832 | 55,249 | 15,417 |
| smt_gain | 1.45 to 1.15 | 45,705 | 54,515 | 8,810 |
| gpu_docs_s | 2200 to 570 | 48,774 | 52,086 | 3,312 |
| text_bytes | 900 to 2000 | 49,197 | 51,388 | 2,192 |
| anchor_bytes | 120 to 1070 | 49,326 | 51,392 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 48,796 | 50,246 | 1,451 |
| training_usd | 300 to 1500 | 49,016 | 50,456 | 1,440 |
| fetch_bytes | 40000 to 70000 | 49,086 | 49,956 | 870 |
| fetch_overhead | 1.15 to 1.6 | 49,231 | 49,811 | 580 |
| builder_docs_s | 24000 to 6000 | 49,376 | 49,743 | 367 |
| parse_pages_core_s | 2200 to 500 | 49,376 | 49,376 | 0 |
| nav_bytes | 15 to 45 | 49,376 | 49,376 | 0 |
| links_per_page | 60 to 120 | 49,376 | 49,376 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 49,376 | 49,376 | 0 |
| index_bytes | 330 to 440 | 49,376 | 49,376 | 0 |
| head_extra_bytes | 100 to 400 | 49,376 | 49,376 | 0 |

All inputs at cheap end: $17,188   all at expensive end: $234,643
Monte Carlo over the priors: P(total < $30k) = 1%, median $62,551, p90 $90,486

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 10,450 | 17,792 | 45,690 |
| 30B | 18,599 | 42,092 | 122,850 |
| 100B | 49,376 | 125,728 | 395,165 |
| 200B | 93,531 | 246,970 | 784,375 |
