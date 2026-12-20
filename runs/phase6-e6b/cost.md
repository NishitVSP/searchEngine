## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 16 | 4,894 |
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
| Subtotal | | | 13,616 |
| Contingency 20% | | | 2,723 |
| **Total** | | | **16,339** |

index 36.2 TB, cores needed 225, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 16 servers, $4,894, compute-bound
  index option AX162-4: 6 servers, $12,726, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 347 | 1.73e+03 |
| text_bytes | 1115 | 8.97e+03 |
| ns_per_doc | 0.388 | 1.43 |
| probe_frac | 0.05 | 0.185 |
| qps | 100 | 370 |
| price_mult | 1 | 1.84 |
| pages | 1e+11 | 2.35e+11 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| probe_frac | 0.02 to 0.15 | 15,556 | 26,617 | 11,061 |
| price_mult | 0.95 to 1.4 | 15,522 | 22,874 | 7,352 |
| ns_per_doc | 0.15 to 0.7 | 15,556 | 20,009 | 4,454 |
| gpu_docs_s | 2200 to 570 | 15,736 | 19,048 | 3,312 |
| lsr_ns_mult | 0.45 to 0.85 | 15,604 | 18,541 | 2,937 |
| lsr_bytes_mult | 0.38 to 0.75 | 16,339 | 18,541 | 2,202 |
| text_bytes | 900 to 2000 | 16,159 | 18,351 | 2,192 |
| anchor_bytes | 120 to 1070 | 16,289 | 18,355 | 2,066 |
| crawler_gbps | 0.6 to 0.25 | 15,758 | 17,209 | 1,451 |
| training_usd | 300 to 1500 | 15,979 | 17,419 | 1,440 |
| fetch_bytes | 40000 to 70000 | 16,048 | 16,919 | 870 |
| fetch_overhead | 1.15 to 1.6 | 16,194 | 16,774 | 580 |
| builder_docs_s | 24000 to 6000 | 16,339 | 16,706 | 367 |
| parse_pages_core_s | 2200 to 500 | 16,339 | 16,339 | 0 |
| nav_bytes | 15 to 45 | 16,339 | 16,339 | 0 |
| links_per_page | 60 to 120 | 16,339 | 16,339 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 16,339 | 16,339 | 0 |
| index_bytes | 286 to 420 | 16,339 | 16,339 | 0 |
| head_extra_bytes | 100 to 400 | 16,339 | 16,339 | 0 |

All inputs at cheap end: $11,608   all at expensive end: $86,637
Monte Carlo over the priors: P(total < $30k) = 87%, median $23,099, p90 $31,260

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 6,779 | 8,248 | 12,653 |
| 30B | 9,055 | 11,991 | 23,738 |
| 100B | 16,339 | 26,617 | 63,325 |
| 200B | 27,456 | 48,013 | 120,695 |
