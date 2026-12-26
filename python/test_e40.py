"""26A fixtures (standard library only): the directive's test_budget / test_reach / test_shadow_oracle, plus negative
mutations that each check must catch.

  python3 python/test_e40.py
"""
import sys
from math import ceil
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e40_ref as E  # noqa: E402


def mutations():
    # 1. the certificate binds: on some corpora the merged answer differs from the full top k beyond the proven prefix,
    #    so a mutation that claimed the whole answer would be wrong there
    rng, beyond = Random(264003), 0
    for _ in range(400):
        g, k = rng.randint(1, 8), rng.randint(1, 15)
        shards = []
        for s in range(rng.randint(1, 4)):
            n = rng.randint(4, 60); step = ceil(n / g)
            dom = [r for r in range(ceil(n / step)) if rng.randrange(2)]
            lists = [(rng.randint(1, 3), {d: rng.randint(1, 5) for d in range(n) if rng.randrange(4) == 0}) for _ in range(rng.randint(0, 6))]
            shards.append((rng.choice([.125, .25, .5, 1.0]), n, dom, lists))
        base, ans, full, cert, _ = E.top_rows(shards, k, 1, g, 1, 2, "need", short_below=rng.randint(1, 12))
        assert ans[:cert] == full[:cert]
        beyond += ans != full
    assert beyond > 0, "the proof prefix never bound: the fixture cannot detect an over-claim"
    # 2. a wrong placement input changes the answer: 32 B/page more cannot keep 46 hosts
    assert E.co_located(0)[0] == 46 and E.co_located(32)[0] != 46
    # 3. reach depends on the owner map: a swapped shard map changes the hit count
    rows = [([0, 1], [0, 3, 4], {0, 3, 4})]
    assert E.reach(rows, lambda x: x % 3)["hits"] != E.reach(rows, lambda x: (x + 1) % 5)["hits"]
    # 4. the bandwidth check rejects an odd fleet
    try:
        E.disk_check(47, 121, 1.0, 0, 0)
        raise AssertionError("odd fleet accepted")
    except ValueError:
        pass
    print(f"mutations caught (proof bound on {beyond} of 400 corpora)")


def main():
    E.test_budget()
    E.test_reach()
    E.test_shadow_oracle()
    mutations()


if __name__ == "__main__":
    main()
