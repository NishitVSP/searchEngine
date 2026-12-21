## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 74 | 22,637 |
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
| Subtotal | | | 31,358 |
| Contingency 20% | | | 6,272 |
| **Total** | | | **37,629** |

index 79.8 TB, cores needed 1551, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 74 servers, $22,637, compute-bound
  index option AX162-4: 26 servers, $55,146, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 367 | - |
| text_bytes | 1115 | - |
| ns_per_doc | 0.235 | 0.165 |
| probe_frac | 0.55 | 0.386 |
| qps | 100 | 70.3 |
| price_mult | 1 | 0.797 |
| pages | 1e+11 | 7.3e+10 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| ns_per_doc | 0.1 to 0.7 | 22,212 | 91,957 | 69,745 |
| price_mult | 0.95 to 1.4 | 35,748 | 52,681 | 16,933 |
| probe_frac | 0.45 to 0.75 | 33,224 | 47,908 | 14,683 |
| cache_hit | 0.55 to 0.3 | 31,022 | 42,768 | 11,747 |
| smt_gain | 1.45 to 1.15 | 35,427 | 42,034 | 6,607 |
| gpu_docs_s | 2200 to 570 | 37,027 | 40,339 | 3,312 |
| text_bytes | 900 to 2000 | 37,450 | 39,642 | 2,192 |
| anchor_bytes | 120 to 1070 | 37,579 | 39,646 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 37,049 | 38,500 | 1,451 |
| training_usd | 300 to 1500 | 37,269 | 38,709 | 1,440 |
| fetch_bytes | 40000 to 70000 | 37,339 | 38,210 | 870 |
| fetch_overhead | 1.15 to 1.6 | 37,484 | 38,065 | 580 |
| builder_docs_s | 24000 to 6000 | 37,629 | 37,996 | 367 |
| parse_pages_core_s | 2200 to 500 | 37,629 | 37,629 | 0 |
| nav_bytes | 15 to 45 | 37,629 | 37,629 | 0 |
| links_per_page | 60 to 120 | 37,629 | 37,629 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 37,629 | 37,629 | 0 |
| index_bytes | 330 to 440 | 37,629 | 37,629 | 0 |
| head_extra_bytes | 100 to 400 | 37,629 | 37,629 | 0 |

All inputs at cheap end: $17,188   all at expensive end: $234,643
Monte Carlo over the priors: P(total < $30k) = 2%, median $57,172, p90 $87,457

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 8,982 | 14,855 | 33,943 |
| 30B | 15,662 | 31,814 | 89,078 |
| 100B | 37,629 | 91,957 | 282,839 |
| 200B | 70,772 | 179,427 | 560,456 |
