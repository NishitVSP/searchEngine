"""28L (REGISTRY-28L.md) tests, stdlib + numpy: the J27 removal bound (exhaustive, with ties), the ACK recurrence
and its independent checker with deliberate mutations, the zero-delta identity, record validation, and that the
replay's latency keeps admission (offered-arrival origin)."""
import itertools
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e78_ack as E  # noqa: E402
import e75_gate as EG  # noqa: E402


def t_removal():
    n_checked = 0
    for n in range(1, 9):
        for X in itertools.product((0, 1, 2), repeat=n):
            Xs = sorted(X)
            for m in range(0, n):
                for rem in itertools.combinations(range(n), m):
                    Y = sorted(x for i, x in enumerate(X) if i not in rem)
                    for k in range(1, n - m + 1):
                        lo, hi = E.removal_bounds(Xs, m, k)
                        assert lo <= Y[k - 1] <= hi, (X, rem, k)
                        n_checked += 1
    # the bound is tight in both directions for some removal
    X = [1, 2, 3, 4, 5, 6]
    assert sorted(X[2:])[0] == E.removal_bounds(X, 2, 1)[1] and sorted(X[:4])[0] == E.removal_bounds(X, 2, 1)[0]
    r = E.j27()
    assert r["classification"] == "held (interval-certified)" and r["interval_ms"] == [0.329997, 2.74616], r["interval_ms"]
    assert r["timed_p99_rank"] == 5940 and r["enclosing_pooled_ranks"] == [5940, 6240] and r["ranks_in_pooled"]["p50"] == 3150
    assert r["exact_timed_value"] is None
    return n_checked


def trace(rng, n, S, warm):
    """A synthetic issuer trace produced by the live rule: queued, earliest=max(q, prev_ack+S), write, ack."""
    rows, prev, q = [], None, 0
    for j in range(n):
        q += rng.choice((0, 1, S // 3, S, 3 * S)) if j else 0
        e = q if prev is None else max(q, prev + S)
        w = e + rng.randrange(0, 900_000)
        a = w + rng.randrange(1, 700_000)
        rows.append([j, q, e, w, a])
        prev = a
    return rows


def t_recurrence():
    rng = random.Random(28101)
    S, warm, n = 11_141_758, 10, 80
    muts = 0
    for _ in range(200):
        rows = trace(rng, n, S, warm)
        f, o, h, bl, qd, pa = E.validate(rows, S, warm, n)
        assert sum(f.values()) == 0
        rec = E.reconstruct(qd, o, h, S, pa)
        assert [tuple(r[2:5]) for r in rows[warm:]] == rec
        # mutation 1: previous WRITE replaces previous ACK
        m1 = E.reconstruct(qd, o, h, S, pa, boundary="write")
        muts += m1 != rec
        # mutation 2: warm-up counted (all rows treated as timed from a fresh gate)
        f2, o2, h2, bl2, qd2, _ = E.validate(rows, S, 0, n)
        m2 = E.reconstruct(qd2, o2, h2, S, None)
        muts += len(m2) != len(rec) or m2[warm:] != rec or len(o2) != len(o)
        # mutation 3: o and h shuffled independently
        o3, h3 = o[:], h[:]
        rng.shuffle(o3)
        rng.shuffle(h3)
        muts += E.reconstruct(qd, o3, h3, S, pa) != rec
    assert muts == 600, muts
    # validation refuses an early grant, a missing record, a reordered stamp and a wrong ordinal
    rows = trace(rng, n, S, warm)
    bad = [r[:] for r in rows]
    bad[20][2] -= 1
    assert E.validate(bad, S, warm, n)[0]["recurrence"] >= 1
    assert E.validate(rows[:-1], S, warm, n)[0]["count"] == 1
    bad = [r[:] for r in rows]
    bad[30][3] = bad[30][2] - 1
    assert E.validate(bad, S, warm, n)[0]["order"] >= 1
    bad = [r[:] for r in rows]
    bad[40][0] = 41
    assert E.validate(bad, S, warm, n)[0]["ordinals"] >= 1
    return muts


def t_schedule():
    rng = random.Random(28102)
    for row in E.ORDER:
        G, d, S = E.plan(row)
        for _ in range(50):
            a = sorted(rng.randrange(0, 2 * 10**9) for _ in range(300))
            elig = EG.issuer(a)
            w, k = E.ack_schedule(elig, S, [(0, 0)], 0)
            assert k == EG.release("S", G, d, elig) == w            # zeroed deltas = the 28J S schedule, bitwise
            pairs = [(rng.randrange(0, 400_000), rng.randrange(1, 900_000)) for _ in range(17)]
            w, k = E.ack_schedule(elig, S, pairs, 5)
            for j in range(1, len(k)):
                assert k[j] - k[j - 1] >= S + sum(pairs[(5 + j) % 17])  # history advances at ACK
                assert w[j] >= k[j - 1] + S and w[j] <= k[j]
            ideal = EG.release("S", G, d, elig)
            assert all(x >= y for x, y in zip(k, ideal))
            # mutant: history at the previous write instead of the previous ACK is strictly earlier somewhere
            prev, mut = None, []
            for j, e in enumerate(elig):
                ob, ah = pairs[(5 + j) % 17]
                ea = e if prev is None else max(e, prev + S)
                mut.append(ea + ob + ah)
                prev = ea + ob
            assert mut != k and all(x <= y for x, y in zip(mut, k))
    assert E.offset_for(49101, 6000) == (7919 * 49101 + 97) % 6000


def t_admission_kept():
    import numpy as np
    import e73_replay as X
    import e76_replay as R
    seen = {}

    def fake_finish(spec, T, times, ids, done, cpu, io, active, keep_lat=False):
        seen["times"] = list(times)
        lat = (np.asarray(done) - np.asarray(times)) * 1e3
        return {"passes": True, "p99": float(np.sort(lat)[-1]), "_lat": lat}

    real = X.finish
    X.finish = fake_finish
    try:
        times = [j * .01 for j in range(50)]
        rel = [t + .02 * (j % 5) for j, t in enumerate(times)]
        r = {"done": [u + .005 for u in rel], "cpu_busy": [], "io_busy": []}
        m = R.metrics({"rate": 61.0}, None, times, None, r, rel, 7, 11_141_758)
        assert seen["times"] == times and m["admit_p99_ms"] > 0 and m["p99"] >= 85.0 - 1e-9
        m2 = R.metrics({"rate": 61.0}, None, rel, None, r, rel, 7, 11_141_758)   # mutant: admission dropped
        assert m2["admit_p99_ms"] == 0 and m2["p99"] < m["p99"]
    finally:
        X.finish = real


if __name__ == "__main__":
    n = t_removal()
    m = t_recurrence()
    t_schedule()
    t_admission_kept()
    print(f"ok 28L removal bound on {n} (array, removal, rank) cases; {m} recurrence mutations refused; zero-delta identity; admission kept")
