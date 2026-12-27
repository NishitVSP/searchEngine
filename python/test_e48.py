"""E48 (27B) fixtures: the registered reference interval rule (directive section 4.5) with its exhaustive randomized
check, the recovery ratio, and, when the private dump exists (WSL), the differential check of the Rust export against
the reference on the first 30 training queries of shard 0. Standard library only for the fixtures."""
import json
import sys
from itertools import product
from pathlib import Path
from random import Random


def range_summary(first, stop, caps, obs, K=16):
    if not 0 <= first < stop or K < 1 or any(c < 0 for c in caps):
        raise ValueError("geometry")
    S = sum(caps)
    lower, upper = [], []
    for d, terms in sorted(obs.items()):
        if not first <= d < stop or any(t < 0 or t >= len(caps) for t in terms):
            raise ValueError("invalid doc or term")
        if not terms or min(terms.values()) <= 0:
            raise ValueError("nonpositive observation")
        lo = sum(terms.values())
        hi = lo + S - sum(caps[t] for t in terms)
        lower.append((-lo, d))
        upper.append((-hi, d))
    if S:
        found = 0
        for d in range(first, stop):
            if d not in obs:
                upper.append((-S, d))
                found += 1
                if found == K:
                    break
    return sorted(lower)[:K], sorted(upper)[:K]


def interval_counts(rows, ks=(1, 4, 16)):
    K = max(ks)
    global_keys = [sorted((neg, d, r) for r, pair in enumerate(rows) for neg, d in pair[side][:K])[:2 * K]
                   for side in (0, 1)]
    result = []
    for r, pair in enumerate(rows):
        q = []
        for side in (0, 1):
            own = [(neg, d, 1) for neg, d in pair[side][:K]]
            opp = [(neg, d, 0) for neg, d, t in global_keys[1 - side] if t != r][:K]
            selected = sorted(own + opp)[:K]
            q.append(tuple(sum(v[2] for v in selected[:k]) for k in ks))
        result.append(tuple(q))
    return result


def test_intervals():
    assert range_summary(7, 10, [4, 2], {7: {0: 8}, 9: {1: 9}}) == ([(-9, 9), (-8, 7)], [(-13, 9), (-10, 7), (-6, 8)])
    assert range_summary(5, 6, [3], {5: {0: 7}}) == ([(-7, 5)], [(-7, 5)])
    assert range_summary(5, 6, [0], {}) == ([], [])
    rng = Random(4801)
    ks = (1, 2, 3)
    for _ in range(1000):
        data = [(d // 2, d, rng.randrange(5), rng.randrange(5)) for d in range(6)]
        data = [(r, d, min(a, b), max(a, b)) for r, d, a, b in data]
        rows = [tuple(sorted((-t[i], t[1]) for t in data if t[0] == r and t[i]) for i in (2, 3)) for r in range(3)]
        bounds = interval_counts(rows, ks)
        for pick in product((2, 3), repeat=6):
            order = sorted((-t[j], t[1], t[0]) for t, j in zip(data, pick) if t[j])
            for r, (low, high) in enumerate(bounds):
                for i, k in enumerate(ks):
                    z = sum(t[2] == r for t in order[:k])
                    assert low[i] <= z <= high[i]
    rows = [([(-10, d) for d in range(16)], [(-10, d) for d in range(16)]), ([(-9, 16)], [(-9, 16)])]
    assert interval_counts(rows)[0] == ((1, 4, 16), (1, 4, 16))


def recovery(overlap, base, full):
    if not len(base) == len(full) == len(overlap):
        raise ValueError("alignment")
    if any(not 0 <= x <= h or not 0 <= b <= h for x, b, h in zip(overlap, base, full)):
        raise ValueError("count")
    den = sum(full) - sum(base)
    if den <= 0:
        raise ValueError("no deficit")
    return (sum(overlap) - sum(base)) / den


def test_recovery():
    assert recovery([10, 9], [6, 10], [10, 10]) == .75
    assert recovery([9, 7], [6, 10], [10, 10]) == 0
    for bad in (([1], [1, 1], [1, 1]), ([3], [1], [2])):
        try:
            recovery(*bad)
        except ValueError:
            continue
        raise AssertionError("accepted")


def differential(path):
    """Rust export vs the reference on the dumped queries: summaries and counts, every range."""
    n = bad = 0
    for line in open(path):
        o = json.loads(line)
        rows, rust = [], []
        for x in o["ranges"]:
            obs = {d: {t: v for t, v in terms} for d, terms in x["obs"]}
            lo, hi = range_summary(x["first"], x["stop"], x["caps"], obs)
            if [(-a, b) for a, b in x["lower"]] != lo or [(-a, b) for a, b in x["upper"]] != hi:
                bad += 1
            rows.append((lo, hi))
            rust.append((tuple(x["counts"][0]), tuple(x["counts"][1])))
        ref = interval_counts(rows)
        bad += sum(a != b for a, b in zip(ref, rust))
        n += len(rows)
    return n, bad


if __name__ == "__main__":
    test_intervals()
    test_recovery()
    out = {"fixtures": True}
    p = Path.home() / "se-runs/e48/dump-0.jsonl"
    if len(sys.argv) > 1 or p.exists():
        n, bad = differential(sys.argv[1] if len(sys.argv) > 1 else p)
        out["differential"] = {"ranges": n, "mismatches": bad}
        assert n > 0 and bad == 0, out
    print(json.dumps(out))
