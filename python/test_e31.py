"""25B checks (REGISTRY-25B.md), standard library only:
the directive's unit arithmetic and the E29 work reproduction; the two-wave replay kernel against the directive's
oracle (with and without repairs, 0 and 5 ms outside delay) and E29's stored lost-host cell; CPU conservation; the
failed-host remap; the paired bootstrap's determinism.
  python -B python/test_e31.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import e31_account as EA  # noqa: E402  (check_units runs on import)
import e31_analyze as AN  # noqa: E402
import e31_replay as ER  # noqa: E402


def main():
    EA.checks()
    ER.checks_stdlib()
    # the bootstrap is paired and seeded: the same statistic and seed give the same interval
    xs = [1.0 + (i % 7) / 10 for i in range(200)]
    f = lambda ix: sum(xs[i] for i in ix) / len(ix)
    a, b = AN.boot(f, 200, draws=2000), AN.boot(f, 200, draws=2000)
    assert a == b and a[0] < f(list(range(200))) < a[1], (a, f(list(range(200))))
    print("test_e31 passed")


if __name__ == "__main__":
    main()
