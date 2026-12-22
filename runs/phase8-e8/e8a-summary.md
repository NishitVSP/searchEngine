### Autoencoder: plain (plain best W=0.3 A=1)

Concepts: 16,384, dead 19; longest posting list 8,841,823 pages, median 3,800 (ratio 2327x); top 1% of concepts hold 31% of postings.

| Method | DL19 | DL20 | dev | DL19 recall@1000 | + 1-bit re-rank of top 100 | ms/query (k=10) |
|---|---:|---:|---:|---:|---|---:|
| Words (BM25) | 0.506 | 0.477 | 0.184 | 0.763 | 0.693 / 0.626 / 0.303 | 1.75 |
| Concepts alone | 0.544 | 0.500 | 0.225 | 0.737 | 0.672 / 0.630 / 0.312 | 23.05 |
| Words + concepts | 0.619 | 0.570 | 0.273 | 0.848 | 0.678 / 0.652 / 0.320 | 32.42 |

### Autoencoder: bal (bal best W=0.1 A=1)

Concepts: 16,384, dead 148; longest posting list 518,957 pages, median 15,064 (ratio 34x); top 1% of concepts hold 7% of postings.

| Method | DL19 | DL20 | dev | DL19 recall@1000 | + 1-bit re-rank of top 100 | ms/query (k=10) |
|---|---:|---:|---:|---:|---|---:|
| Words (BM25) | 0.506 | 0.477 | 0.184 | 0.763 | 0.693 / 0.626 / 0.303 | 1.88 |
| Concepts alone | 0.548 | 0.527 | 0.239 | 0.682 | 0.641 / 0.635 / 0.304 | 13.49 |
| Words + concepts | 0.636 | 0.607 | 0.280 | 0.791 | 0.657 / 0.662 / 0.318 | 38.59 |

Tuning (MRR@10 on 2,000 training queries): bal-w0.1-a1 0.262, bal-w0.1-a2 0.249, bal-w0.1-a4 0.238, bal-w0.1-a8 0.228, bal-w0.3-a1 0.257, bal-w0.3-a2 0.245, bal-w0.3-a4 0.236, bal-w0.3-a8 0.233, bal-w1-a1 0.251, bal-w1-a2 0.240, bal-w1-a4 0.234, bal-w1-a8 0.230, plain-w0.1-a1 0.246, plain-w0.1-a2 0.245, plain-w0.1-a4 0.242, plain-w0.1-a8 0.223, plain-w0.3-a1 0.247, plain-w0.3-a2 0.242, plain-w0.3-a4 0.225, plain-w0.3-a8 0.216, plain-w1-a1 0.238, plain-w1-a2 0.226, plain-w1-a4 0.215, plain-w1-a8 0.208
