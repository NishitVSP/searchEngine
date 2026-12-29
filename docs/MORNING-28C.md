# 28C morning note · 29 December 2026

**Retire the one-range swap. Keep R3.** Training screen only; the 400 validation queries were never opened.

| Training 1,600 | MRR@10 | Positive-bearing | vs B |
|---|---:|---:|---:|
| B = I0 | .34142 | 1,090 | — |
| A = swap everywhere | .33623 | 1,074 | −.00519 |
| L = local-label model | .34078 | 1,089 | −.00064 |
| M = merge-aware model | .34195 | 1,090 | **+.00053** (needed +.0010) |
| R3 | .33562 | 1,060 | −.00580 |

- **The opportunity is tiny.** The exact bound over every combination of swaps allows only **9 more of 1,600** queries
  to reach a judged positive (gate ≥ 8).
- **Merge awareness helps a little.** M beats the identical local-only model by +.00117 and the blind swap by +.0057, but
  it gains 2 and loses 2 positive-bearing queries.
- **The proxy target disagrees with MRR** on most changed queries (4 of 9 same sign).
- **Validity.** All controls are exact: routes, visits, heads equal to 27C, score anchors at zero drift. The DP matched
  brute force on 500 fixtures and on all 16,384 masks of two real queries.
- **Cost.** $0, about 20 minutes of laptop compute, no disk growth.
- **Ledger:** 10 held, 0 missed → 508 / 390 / 118.

**Next:** a training-only exact audit of moving one range between shards at equal total Q. It reuses this simulator and
the same gate.

[Report](../DECISION-REPORT-28C.md) · [Registration](../REGISTRY-28C.md) · [Review script](../scripts/reproduce_28c.py)
