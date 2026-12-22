| W | DL19 | DL20 | dev | R@160 (DL19 / DL20 / dev) | FINAL | beats FINAL on all three? |
|---|---:|---:|---:|---|---|---|
| full | 0.7422 | 0.6909 | 0.3723 | 0.580 / 0.607 / 0.708 | 0.704 / 0.635 / 0.306 | yes |
| routed | 0.5970 | 0.5813 | 0.2750 | 0.410 / 0.453 / 0.494 | 0.574 / 0.516 / 0.234 | yes |

| Prediction (addendum) | Interval | Measured | Held? |
|---|---|---|---|
| W full, dl19 | 0.696-0.745 | 0.7422 | yes |
| W full, dl20 | 0.652-0.719 | 0.6909 | yes |
| W full, dev | 0.335-0.381 | 0.3723 | yes |
| W routed, dl19 | 0.557-0.632 | 0.5970 | yes |
| W routed, dl20 | 0.510-0.606 | 0.5813 | yes |
| W routed, dev | 0.242-0.297 | 0.2750 | yes |

Judge on the laptop: 2,972 pairs/s (median of 5; 53.8 ms per 160-pair request). GEX45 estimate min(4000, 4.4T) = 4,000; stress min(4000, 2T) = 4,000.
Same session, one thread: W routed first stage (top 160, floor) = 0.911x the base; FINAL (top 200 + sketch, floor) = 1.074x.

W routed, central judge (4,000 pairs/s): $28,922/month at 50 q/s (46 AX102, 4 judge GPUs)
W routed, central judge (4,000 pairs/s): $45,676/month at 100 q/s (90 AX102, 6 judge GPUs)
W routed, stress judge (4,000 pairs/s): $28,922/month at 50 q/s (46 AX102, 4 judge GPUs)
W routed, stress judge (4,000 pairs/s): $45,676/month at 100 q/s (90 AX102, 6 judge GPUs)
