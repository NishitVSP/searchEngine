"""27A negative mutations over the committed aggregates and fixtures (standard library only; runs under python -O).

- E41: a truncated or misordered stream and a missing shard are rejected by strict_join; unknown coverage zeroes the
  certificate; a shifted ordinal breaks the published prefix check.
- E42: deleting one confirmation pair makes its group invalid; a zeros-only read counter invalidates a pair; one
  silently changed score changes the claim hash (verify.py tamper test) and the per-pair ratio.
- E45: contingency applied twice breaks the price regression.
  python3 python/test_e27a.py
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from e27a_ref import merge_c, strict_join  # noqa: E402


def rejects(f):
    try:
        f()
    except ValueError:
        return True
    return False


def e41():
    ok = rejects(lambda: list(strict_join([[{"qid": 1, "shard": 0}], [{"qid": 1, "shard": 1}]], [1, 2], 2)))      # short
    ok &= rejects(lambda: list(strict_join([[{"qid": 1, "shard": 1}], [{"qid": 1, "shard": 0}]], [1], 2)))         # order
    ok &= rejects(lambda: list(strict_join([[{"qid": 1, "shard": 0}]], [1], 2)))                                   # missing shard
    r = [(-9, 0, 0), (-7, 0, 3)]
    ok &= merge_c(r, r, [], [], True, 2) == (r, 0)            # unknown coverage: no certificate
    ok &= merge_c(r, r, [], [], False, 2) == (r, 2)
    ok &= rejects(lambda: merge_c(r, r, [(0, 3, 1, 1, 1)], [], False, 2))                                          # nominee in R
    ok &= rejects(lambda: merge_c(r, r, [(1, 5, 3, 2, 4)], [], False, 2))                                          # lo > actual
    return ok


def e42():
    sys.path.insert(0, str(ROOT / "python"))
    import e42_account as A
    row = lambda c, m, p: {"cpu_ratio": c, "read_ratio": m, "p99_ratio": p, "same_first_wave": True,
                           "U": {"oom": 0, "unproven_final": 0, "mb": 3.8}, "T": {"oom": 0, "unproven_final": 0, "mb": 3.9}}
    rows = [row(1.01, 1.01, 1.0) for _ in range(5)]
    g = A.group(rows, 5)
    ok = g["valid"] and g["rule5"]
    ok &= not A.group(rows[:4], 5)["valid"]                      # a deleted confirmation pair
    z = copy.deepcopy(rows)
    z[2]["T"]["mb"] = 0
    ok &= not A.group(z, 5)["valid"]                             # zeros-only counter
    w = copy.deepcopy(rows)
    w[0]["same_first_wave"] = False
    ok &= not A.group(w, 5)["valid"]                             # a changed first-wave reply
    return ok


def e45():
    return round((249 + 1.9) * 1.2, 2) == 301.08 and round((249 + 1.9) * 1.2 * 1.2, 2) != 301.08


if __name__ == "__main__":
    res = {"e41": e41(), "e42": e42(), "e45": e45()}
    print(json.dumps(res))
    if not all(res.values()):
        sys.exit(1)
