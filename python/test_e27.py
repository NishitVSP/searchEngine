"""E27 (24F §13): the directive's independent checks (enumeration, pool merge, feature span, label reordering).
Synthetic correctness obligations, not empirical forecasts.  python -B python/test_e27.py"""
import sys
from itertools import combinations
from math import comb, isclose
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e27_credit import admission_labels, make_targets  # noqa: E402
from e27_features import features  # noqa: E402
from e27_pool import choose, make_pool  # noqa: E402


def brute(f, y, k, ref, lam=0.5, beta=0.05):
    opt = [i for i, v in enumerate(f) if not v]
    total = count = 0
    inc = [0.0] * len(f)
    for s in combinations(opt, k):
        kept = [i for i, v in enumerate(f) if v or i in s]
        rr = next((1 / r for r, i in enumerate(kept[:10], 1) if y[i]), 0.0)
        u = rr - lam * max(0.0, ref - rr) + beta * sum(i < 10 for i in kept) / 10
        total += u
        count += 1
        for i in s:
            inc[i] += u
    b = [0.0] * len(f)
    n = len(opt)
    if 0 < k < n:
        for i in opt:
            win = inc[i] / comb(n - 1, k - 1)
            lose = (total - inc[i]) / comb(n - 1, k)
            b[i] = (n - 1) / n * (win - lose)
    return total / count, b, count

def verify():
    rng = Random(271003)
    err = 0.0
    sets = 0
    N = 4096
    for case in range(N):
        m = rng.randrange(17)
        f = [rng.random() < (case % 6) / 5 for _ in range(m)]
        y = [rng.random() < (case % 7) / 6 for _ in range(m)]
        k = rng.randrange(m - sum(f) + 1)
        ref = rng.choice([0.0, 0.1, 0.25, 0.5, 1.0])
        v, b = admission_labels(f, y, k, ref)
        v2, b2, count = brute(f, y, k, ref)
        sets += count
        err = max([err, abs(v - v2), abs(sum(b))] +
                  [abs(a - c) for a, c in zip(b, b2)])
    print(N, sets, err)
    assert err < 1e-9
    # A decoy above a forced positive competes with a harmless document below.
    _, b = admission_labels([0,1,0], [0,1,0], 1, 1.0, 0.0, 0.0)
    assert all(isclose(x, z) for x, z in zip(b, [-0.25, 0.0, 0.25]))
    # At actual width, an optional singleton surrounded by lower-scoring
    # negatives is at rank 1 if selected. Disable both regularizers.
    v, b = admission_labels([0]*272 + [1]*48, [1] + [0]*319, 80, 0, 0, 0)
    assert isclose(v, 80/272) and isclose(b[0], 271/272)
    assert max(abs(x + 1/272) for x in b[1:272]) < 1e-12
    assert not any(b[272:])
    print("OK")
    return N, sets, err

def verify_pool():
    rng = Random(271004)
    for j in range(1000):
        n = rng.randrange(721)
        keys = sorted((-rng.randint(1, 5), rng.randrange(14), i)
                      for i in range(n))
        packets = [[x for x in keys if x[1] == s and rng.random() < 0.75][:160]
                   for s in range(14)]
        head = keys[:160]
        pool = make_pool(head, packets)
        assert pool == sorted(set(head).union(*packets))[:320]
        pred = [rng.randint(0, 2) for _ in pool[48:]]
        result = choose(pool, pred)
        assert len(set(result)) == min(n,128)
        assert result[:48] == keys[:48]
        assert result == sorted(result)
        assert choose(pool, [0]*len(pred)) == keys[:128]
    for bad in ([[(-2,0,0)]], [[(-2,0,1)]], [[(-0.5,0,1)]]):
        try:
            make_pool([(-1,0,0)], bad)
        except ValueError:
            continue
        raise AssertionError("bad packet accepted")
    print("1000 pool checks + 3 rejection cases OK")

def verify_features():
    from math import isfinite
    rng = Random(271005)
    assert features([],[],[]) == []
    for _ in range(500):
        q = [rng.randrange(1, 16) for _ in range(rng.randrange(12))]
        d = [rng.randrange(1, 16) for _ in range(rng.randrange(37))]
        z = features(q, [d], [1.0])[0]
        assert len(z) == 22 and all(isfinite(a) for a in z)
        present = set(d) & set(q)
        t = min((j-i for i in range(len(d)) for j in range(i+1,len(d)+1)
                  if present and present <= set(d[i:j])), default=193)
        assert abs(t - z[19]*193) < 1e-10
    print("500 feature span checks OK")

def verify_order():
    pool = [(-320+i, 0, i) for i in range(320)]
    logits = [0.0]*320
    logits[217] = 1
    rel = [int(i == 217) for i in range(320)]
    ref, mean, b = make_targets(pool, logits, rel, 0, 0)
    assert ref == 0 and abs(mean - 80/272) < 1e-12
    assert b.index(max(b)) + 48 == 217
    assert pool[217] in choose(pool, b)
    assert make_targets([], [], []) == (0.0, 0.0, [])
    print("label reordering OK")


if __name__ == "__main__":
    verify()
    verify_pool()
    verify_features()
    verify_order()
