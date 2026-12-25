"""E34 (25C) tests: the directive's check_small, then structural assertions on a few production geometries (healthy and
every one-host loss). Run with assertions enabled:  python -B python/test_e34.py [H ...]"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e34_plan as P  # noqa: E402


def production(H):
    pairs, _ = P.e24_pairs(H)
    assert pairs is not None, f"E24 places no layout at {H}"
    h = H // 2
    for lost in [None] + list(range(H)):
        a = P.survivor_plan(pairs, h, lost, True)
        b = P.survivor_plan(pairs, h, lost, False)
        for _, rows, _ in (a, b):
            alive = [u for u in range(H) if u != lost]
            assert all(len(r) == P.N and lost not in r for r in rows)
            assert all(r[s] in pairs[s] for r in rows for s in range(P.N))
            assert Counter(x for r in rows for x in r) == Counter({u: 2 * P.N for u in alive})
        occ = lambda rows: Counter((s, x) for r in rows for s, x in enumerate(r))
        assert occ(a[1]) == occ(b[1]), (H, lost)      # identical (shard, host) occurrence counts between packers
        assert a[2]["changed"] == b[2]["changed"]
    if P.N >= h * h:                                  # E29's rotation, where legal, is itself a valid balanced schedule
        import e29_fleet as F
        _, plan = F.make_plan(P.N, h, rotate=True)
        assert Counter(x for r in plan for x in r) == Counter({u: P.N for u in range(H)})
    print(f"{H}: healthy and {H} one-host losses valid for both packers")


if __name__ == "__main__":
    P.check_small()
    for H in [int(x) for x in sys.argv[1:]] or (46, 52, 70):
        production(H)
