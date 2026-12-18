Base (BM25 web inputs): index 369 B/page, 0.388 ns/page, $20,573/month

| Model | Layout | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@10 | Bytes vs BM25 production | Time vs BM25 production | $/month at 100B |
|---|---|---:|---:|---:|---:|---:|---:|
| BM25 | built | 0.506 | 0.477 | 0.184 | 1.09x | 1.12x | 21,308 |
| deepimpact | built | 0.687 | 0.629 | 0.326 | 2.25x | 3.77x | 44,067 |
| deepimpact | bp | 0.687 | 0.629 | 0.326 | 2.13x | 3.92x | 45,535 |
| deepimpact | bp-p0.95 | 0.667 | 0.619 | 0.323 | 1.93x | 2.62x | 33,788 |
| deepimpact | bp-p0.95-q6 | 0.669 | 0.621 | 0.318 | 1.72x | 2.59x | 33,788 |
| deepimpact | bp-p0.8 | 0.622 | 0.589 | 0.317 | 1.54x | 1.49x | 25,713 |
| splade-pp-ed | built | 0.731 | 0.720 | 0.383 | 3.85x | 88.56x | 798,783 |
| splade-pp-ed | bp | 0.731 | 0.720 | 0.383 | 3.49x | 88.55x | 798,783 |
| splade-pp-ed | bp-p0.95 | 0.732 | 0.718 | 0.381 | 2.62x | 74.05x | 669,571 |
| splade-pp-ed | bp-p0.95-q6 | 0.729 | 0.714 | 0.382 | 2.31x | 74.24x | 671,773 |
| unicoil | built | 0.701 | 0.673 | 0.351 | 2.07x | 4.95x | 55,079 |
| unicoil | bp | 0.701 | 0.673 | 0.351 | 1.98x | 6.72x | 70,496 |
| unicoil | bp-p0.95 | 0.701 | 0.676 | 0.351 | 1.81x | 5.78x | 62,421 |
| unicoil | bp-p0.95-q6 | 0.700 | 0.677 | 0.351 | 1.60x | 5.92x | 63,155 |
| unicoil | bp-p0.8 | 0.686 | 0.677 | 0.345 | 1.45x | 4.57x | 51,408 |
| unicoil-noexp | built | 0.645 | 0.654 | 0.315 | 1.53x | 3.97x | 46,269 |
| unicoil-noexp | bp | 0.645 | 0.654 | 0.315 | 1.48x | 4.48x | 50,674 |
| unicoil-noexp | bp-p0.95 | 0.642 | 0.654 | 0.314 | 1.32x | 3.46x | 41,130 |
| unicoil-noexp | bp-p0.95-q6 | 0.645 | 0.658 | 0.314 | 1.18x | 3.44x | 41,130 |
| unicoil-noexp | bp-p0.8 | 0.651 | 0.653 | 0.311 | 1.04x | 2.33x | 31,586 |
