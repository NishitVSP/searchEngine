## Bill of materials, base case

| Line | Hardware | Count | $/month |
|---|---|---:|---:|
| Search index, 2 replicas (compute-bound) | AX102 | 16 | 4,894 |
| Page text + link text, 2 copies | SX135 | 4 | 2,124 |
| URL frontier + seen-set | SX135 | 1 | 531 |
| Crawlers | AX42 | 11 | 1,330 |
| Page encoder GPUs (weights, quality, codes, shard) | GEX45 | 6 | 1,505 |
| Generative navigational index, serving | GEX45 | 2 | 502 |
| Model retraining, rented GPU hours | GPU | - | 600 |
| Index builders (+1 spare) | AX102 | 2 | 612 |
| Link text: outlinks sorted to their targets | AX102 | 1 | 306 |
| Query routers + reranker | AX102 | 3 | 918 |
| Staging | AX102 | 1 | 306 |
| Off-site copy of page text + link text | B2 | - | 1,519 |
| Monitoring, failover IPs | cloud | - | 150 |
| Subtotal | | | 15,296 |
| Contingency 20% | | | 3,059 |
| **Total** | | | **18,355** |

index 36.2 TB, cores needed 225, fetch 8,359 new pages/s, crawl 4.12 Gbit/s
  index option AX102: 16 servers, $4,894, compute-bound
  index option AX162-4: 6 servers, $12,726, compute-bound

## Break-even (one input moved, others at base)

| Input | Base | Break-even |
|---|---:|---:|
| index_bytes | 347 | 1.73e+03 |
| text_bytes | 1115 | 8.08e+03 |
| ns_per_doc | 0.388 | 1.27 |
| probe_frac | 0.05 | 0.164 |
| qps | 100 | 327 |
| price_mult | 1 | 1.63 |
| pages | 1e+11 | 2.02e+11 |

## Tornado (total $/month at each end of the prior range)

| Input | Range | Low end | High end | Swing |
|---|---|---:|---:|---:|
| probe_frac | 0.02 to 0.15 | 17,572 | 28,633 | 11,061 |
| price_mult | 0.95 to 1.4 | 17,437 | 25,697 | 8,260 |
| ns_per_doc | 0.15 to 0.7 | 17,572 | 22,026 | 4,454 |
| gpu_docs_s | 2200 to 570 | 17,753 | 21,065 | 3,312 |
| lsr_ns_mult | 0.45 to 0.85 | 17,621 | 20,558 | 2,937 |
| anchor_bytes | 120 to 1500 | 16,289 | 18,714 | 2,425 |
| lsr_bytes_mult | 0.38 to 0.75 | 18,355 | 20,558 | 2,202 |
| text_bytes | 900 to 2000 | 17,539 | 19,730 | 2,192 |
| crawler_gbps | 0.6 to 0.25 | 17,775 | 19,226 | 1,451 |
| training_usd | 300 to 1500 | 17,995 | 19,435 | 1,440 |
| fetch_bytes | 40000 to 70000 | 18,065 | 18,935 | 870 |
| fetch_overhead | 1.15 to 1.6 | 18,210 | 18,790 | 580 |
| builder_docs_s | 24000 to 6000 | 18,355 | 18,722 | 367 |
| parse_pages_core_s | 2200 to 500 | 18,355 | 18,355 | 0 |
| nav_bytes | 15 to 45 | 18,355 | 18,355 | 0 |
| links_per_page | 60 to 120 | 18,355 | 18,355 | 0 |
| link_sort_rate | 2.8e+08 to 3.5e+07 | 18,355 | 18,355 | 0 |
| index_bytes | 286 to 420 | 18,355 | 18,355 | 0 |
| head_extra_bytes | 100 to 400 | 18,355 | 18,355 | 0 |

All inputs at cheap end: $11,608   all at expensive end: $87,139
Monte Carlo over the priors: P(total < $30k) = 84%, median $23,989, p90 $32,199

## Cost vs. corpus size and load

| Pages | 100 QPS | 300 QPS | 1000 QPS |
|---|---:|---:|---:|
| 10B | 6,854 | 8,322 | 12,727 |
| 30B | 9,278 | 12,214 | 23,961 |
| 100B | 18,355 | 28,633 | 65,341 |
| 200B | 30,852 | 51,409 | 124,090 |
