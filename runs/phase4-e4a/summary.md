# E4a: learned term weights in our engine (MS MARCO passages)

| Model | Layout | Bytes/page | Postings/page | Query terms | Dev MRR@10 | DL19 nDCG@10 | DL20 nDCG@10 | Dev R@1000 | Mean ms | p99 ms | Mean vs BM25 (same machine) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bm25 (deepimpact machine) | built | 76 | 30.0 | 4.4 | 0.184 | 0.506 | 0.477 | 0.857 | 1.81 | 13.1 | 1.00x |
| deepimpact | built | 158 | 71.1 | 4.2 | 0.326 | 0.687 | 0.629 | 0.948 | 6.08 | 48.0 | 3.36x |
| deepimpact | bp | 149 | 71.1 | 4.2 | 0.326 | 0.687 | 0.629 | 0.948 | 6.32 | 48.6 | 3.49x |
| deepimpact | bp-p0.95 | 136 | 60.1 | 4.2 | 0.323 | 0.667 | 0.619 | 0.946 | 4.22 | 29.3 | 2.33x |
| deepimpact | bp-p0.95-q6 | 120 | 60.1 | 4.2 | 0.318 | 0.669 | 0.621 | 0.946 | 4.17 | 29.1 | 2.30x |
| deepimpact | bp-p0.8 | 108 | 42.5 | 4.2 | 0.317 | 0.622 | 0.589 | 0.942 | 2.40 | 14.0 | 1.32x |
| bm25 (splade-pp-ed machine) | built | 76 | 30.0 | 4.4 | 0.184 | 0.506 | 0.477 | 0.857 | 2.35 | 16.6 | 1.00x |
| splade-pp-ed | built | 270 | 118.7 | 43.9 | 0.383 | 0.731 | 0.720 | 0.983 | 185.50 | 677.4 | 78.79x |
| splade-pp-ed | bp | 245 | 118.7 | 43.9 | 0.383 | 0.731 | 0.720 | 0.983 | 185.50 | 655.4 | 78.79x |
| splade-pp-ed | bp-p0.95 | 184 | 84.8 | 43.9 | 0.381 | 0.732 | 0.718 | 0.983 | 155.13 | 529.0 | 65.89x |
| splade-pp-ed | bp-p0.95-q6 | 162 | 84.8 | 43.9 | 0.382 | 0.729 | 0.714 | 0.983 | 155.52 | 533.3 | 66.06x |
| bm25 (unicoil machine) | built | 76 | 30.0 | 4.4 | 0.184 | 0.506 | 0.477 | 0.857 | 1.44 | 10.0 | 1.00x |
| unicoil | built | 146 | 66.4 | 6.6 | 0.351 | 0.701 | 0.673 | 0.958 | 6.34 | 57.8 | 4.41x |
| unicoil | bp | 139 | 66.4 | 6.6 | 0.351 | 0.701 | 0.673 | 0.958 | 8.60 | 73.3 | 5.98x |
| unicoil | bp-p0.95 | 127 | 57.9 | 6.6 | 0.351 | 0.701 | 0.676 | 0.958 | 7.39 | 59.3 | 5.14x |
| unicoil | bp-p0.95-q6 | 112 | 57.9 | 6.6 | 0.351 | 0.700 | 0.677 | 0.957 | 7.57 | 60.4 | 5.27x |
| unicoil | bp-p0.8 | 102 | 42.4 | 6.6 | 0.345 | 0.686 | 0.677 | 0.955 | 5.84 | 43.2 | 4.06x |
| bm25 (unicoil-noexp machine) | built | 76 | 30.0 | 4.4 | 0.184 | 0.506 | 0.477 | 0.857 | 2.35 | 16.7 | 1.00x |
| unicoil-noexp | built | 107 | 45.0 | 6.5 | 0.315 | 0.645 | 0.654 | 0.924 | 8.29 | 99.3 | 3.53x |
| unicoil-noexp | bp | 104 | 45.0 | 6.5 | 0.315 | 0.645 | 0.654 | 0.924 | 9.36 | 106.5 | 3.98x |
| unicoil-noexp | bp-p0.95 | 92 | 37.7 | 6.5 | 0.314 | 0.642 | 0.654 | 0.923 | 7.23 | 75.6 | 3.08x |
| unicoil-noexp | bp-p0.95-q6 | 83 | 37.7 | 6.5 | 0.314 | 0.645 | 0.658 | 0.924 | 7.20 | 76.7 | 3.06x |
| unicoil-noexp | bp-p0.8 | 73 | 27.4 | 6.5 | 0.311 | 0.651 | 0.653 | 0.922 | 4.87 | 42.1 | 2.07x |

Checks:

- deepimpact: {"built-devbasic.quality.json": {"nDCG@10": 0.36870554983130066, "MRR@10": 0.31162959930868134, "R@1000": 0.9398042024832856}, "deepimpact-query-check.json": {"queries": 6980, "same_word_set": 0.15702005730659027, "word_recall": 0.9993829699712052}}

Machines: deepimpact: Intel(R) Xeon(R) 6975P-C; splade-pp-ed: AMD EPYC 9V74 80-Core Processor; unicoil: AMD EPYC 9V45 96-Core Processor; unicoil-noexp: INTEL(R) XEON(R) PLATINUM 8573C
