"""27C E53 fixtures: the stable tie rule, the realized-budget column and their rejections (numpy only)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e53_stable as E  # noqa: E402


def test_stable_ties():
    ub = [5, 3, 5, 0, 3, 5]
    mass = [1, 1, 1, 1, 1, 1]
    x = E.stable11(ub, mass)
    # equal values ordered by range ID: the three 5s get 0, 1, 2 in ID order, then the 3s, then the 0
    assert list(x[:, 1] * 6) == [0, 3, 1, 5, 4, 2]
    assert list(x[:, 3] * 6) == [0, 1, 2, 3, 4, 5]
    for bad in (([], []), ([1, 2], [1]), ([1, float("nan")], [1, 1])):
        try:
            E.stable11(*bad)
        except ValueError:
            continue
        raise AssertionError("accepted")


def test_budget_column():
    x = np.zeros((3, 41), np.float32)
    v = E.assemble_budget(x, [4, 0, 64], [64, 64, 64])
    assert v[0, 12] == np.float32(4 / 64) and v[1, 12] == 0 and v[2, 12] == 1 and x[0, 12] == 0
    for b, n in (([65, 0, 0], [64, 64, 64]), ([-1, 0, 0], [64, 64, 64]), ([1, 1], [64, 64]), ([1, 1, 1], [0, 64, 64])):
        try:
            E.assemble_budget(x, b, n)
        except ValueError:
            continue
        raise AssertionError("accepted")
    assert E.frozen_size([0, 3, 2, 0], [3, 2, 1, 0], 0) == 2
    assert E.frozen_size([0, 3, 2, 0], [3, 2, 1, 0], 1) == 1
    assert E.frozen_size([0, 0, 0], [0, 1, 2], 5) == 0


def test_reversed_tie_and_reused_budget_refused():
    # a reversed tie order (ties by descending range ID) gives a different rank vector than the stable reference
    ub = [5, 3, 5, 0, 3, 5]
    x = E.stable11(ub, [1] * 6)
    rev = [sorted(range(6), key=lambda r: (-ub[r], -r)).index(r) / 6 for r in range(6)]
    assert list(x[:, 1]) != rev
    # reusing Q+3 rows at Q: the realized-size column changes with the budget, so a reused Q+3 row differs from Q's
    base = np.zeros((2, 41), np.float32)
    q3 = E.assemble_budget(base, [7, 7], [64, 64])
    q = E.assemble_budget(base, [4, 4], [64, 64])
    assert not np.array_equal(q3, q) and (q3[:, 12] != q[:, 12]).all()


if __name__ == "__main__":
    test_stable_ties()
    test_budget_column()
    test_reversed_tie_and_reused_budget_refused()
    print("ok")
