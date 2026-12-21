## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 98 | 29,978 |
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
| Subtotal | | | 38,699 |
| Contingency 20% | | | 7,740 |
| **Total** | | | **46,439** |

index 79.8 TB, cores needed 2032, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 98 servers, $29,978, compute-bound
  index option AX162-4: 34 servers, $72,114, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 367 | - |
| text_bytes | 1115 | - |
| ns_per_doc | 0.322 | 0.173 |
| probe_frac | 0.526 | 0.282 |
| qps | 100 | 53.6 |
| price_mult | 1 | 0.646 |
| pages | 1e+11 | 5.78e+10 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| ns_per_doc | 0.1 to 0.7 | 22,212 | 88,286 | 66,074 |
| price_mult | 0.95 to 1.4 | 44,117 | 65,015 | 20,898 |
| probe_frac | 0.45 to 0.75 | 41,300 | 61,857 | 20,556 |
| cache_hit | 0.55 to 0.3 | 37,629 | 52,312 | 14,683 |
| smt_gain | 1.45 to 1.15 | 42,768 | 51,578 | 8,810 |
| gpu_docs_s | 2200 to 570 | 45,837 | 49,149 | 3,312 |
| text_bytes | 900 to 2000 | 46,260 | 48,451 | 2,192 |
| anchor_bytes | 120 to 1070 | 46,389 | 48,456 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 45,859 | 47,310 | 1,451 |
| training_usd | 300 to 1500 | 46,079 | 47,519 | 1,440 |
| fetch_bytes | 40000 to 70000 | 46,149 | 47,020 | 870 |
| fetch_overhead | 1.15 to 1.6 | 46,294 | 46,874 | 580 |
| builder_docs_s | 24000 to 6000 | 46,439 | 46,806 | 367 |
| parse_pages_core_s | 2200 to 500 | 46,439 | 46,439 | 0 |
| nav_bytes | 15 to 45 | 46,439 | 46,439 | 0 |
| links_per_page | 60 to 120 | 46,439 | 46,439 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 46,439 | 46,439 | 0 |
| index_bytes | 330 to 440 | 46,439 | 46,439 | 0 |
| head_extra_bytes | 100 to 400 | 46,439 | 46,439 | 0 |

All inputs at cheap end: $17,188   all at expensive end: $234,643
Monte Carlo over the priors: P(total < $30k) = 1%, median $61,226, p90 $89,448

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 9,716 | 17,058 | 42,753 |
| 30B | 17,865 | 39,155 | 114,774 |
| 100B | 46,439 | 117,653 | 367,267 |
| 200B | 87,657 | 230,084 | 729,313 |
