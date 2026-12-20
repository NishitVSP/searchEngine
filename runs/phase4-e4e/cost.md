## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (storage-bound) | AX102 | 28 | 8,565 |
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
| Subtotal | | | 17,286 |
| Contingency 20% | | | 3,457 |
| **Total** | | | **20,744** |

index 75.8 TB, cores needed 388, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 28 servers, $8,565, storage-bound
  index option AX162-4: 10 servers, $21,210, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 347 | 717 |
| text_bytes | 1115 | 6.16e+03 |
| ns_per_doc | 0.388 | 0.832 |
| probe_frac | 0.05 | 0.107 |
| qps | 100 | 214 |
| price_mult | 1 | 1.45 |
| pages | 1e+11 | 1.63e+11 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| probe_frac | 0.02 to 0.15 | 20,646 | 37,629 | 16,983 |
| price_mult | 0.95 to 1.4 | 19,706 | 29,041 | 9,335 |
| ns_per_doc | 0.15 to 0.7 | 20,646 | 26,617 | 5,971 |
| gpu_docs_s | 2200 to 570 | 20,141 | 23,453 | 3,312 |
| index_bytes | 286 to 420 | 20,009 | 22,212 | 2,202 |
| text_bytes | 900 to 2000 | 20,564 | 22,756 | 2,192 |
| anchor_bytes | 120 to 1070 | 20,694 | 22,760 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 20,163 | 21,614 | 1,451 |
| training_usd | 300 to 1500 | 20,384 | 21,824 | 1,440 |
| fetch_bytes | 40000 to 70000 | 20,453 | 21,324 | 870 |
| nav_bytes | 15 to 45 | 20,009 | 20,744 | 734 |
| head_extra_bytes | 100 to 400 | 20,009 | 20,744 | 734 |
| fetch_overhead | 1.15 to 1.6 | 20,599 | 21,179 | 580 |
| builder_docs_s | 24000 to 6000 | 20,744 | 21,111 | 367 |
| parse_pages_core_s | 2200 to 500 | 20,744 | 20,744 | 0 |
| links_per_page | 60 to 120 | 20,744 | 20,744 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 20,744 | 20,744 | 0 |

All inputs at cheap end: $15,793   all at expensive end: $96,915
Monte Carlo over the priors: P(total < $30k) = 58%, median $28,684, p90 $40,754

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 7,513 | 8,982 | 16,323 |
| 30B | 9,789 | 14,928 | 34,750 |
| 100B | 20,744 | 37,629 | 100,767 |
| 200B | 36,266 | 70,038 | 195,579 |
