"""E56 (27C, REGISTRY-27C.md): can each host's disk meet a one-second deadline on the E49 miss stream? A necessary
lower bound on late parents (and an optional FIFO scenario). Existing replay inputs only.

  e56_disk.py run OUT.json [--rows required|all] [--fifo]
  e56_disk.py test

Work of parent j on host h (decimal MB): owner count of its turn (j mod L) x served first-wave MB + its assigned keyed
repairs x repair MB + the uniform evidence share 160 x (shards whose live evidence copy is on h) / 953 x E51's
3.3273695320745866 kB/page. Releases: the original queue25a arrivals at lambda = 2 q (1 - cache). Certificate: for every
window [a, b) of release bins (0.5 s boundaries, widths 0.5-30 s) and host h, at least the fewest largest parent demands
covering W - B (b - a + 1) are late; per window the max over hosts; disjoint windows summed by dynamic programming.
"""
import gzip
import hashlib
import json
import sys
from math import ceil, fsum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
N = 953
F = {"Q3": 3.89, "Q": 3.06}
REPAIR = {"Q3": 0.9843580491, "Q": 0.7028736}
Z_MB = 3.3273695320745866 / 1000.0
WIDTHS = (1, 2, 4, 10, 20, 40, 60)   # in half-second bins: 0.5, 1, 2, 5, 10, 20, 30 s
TRACE_SHA_GUNZIPPED = "43b7fa680059cf7e9290b0691cf30d2801b4fc68849e28aae8b27479eb8a59c8"


def must_be_late(mb, capacity_mb):
    if capacity_mb < 0 or any(x < 0 for x in mb):
        raise ValueError("negative work")
    total = fsum(mb)
    need = total - capacity_mb - 1e-10 * max(1., total)
    if need <= 0:
        return 0
    paid = 0.
    for i, x in enumerate(sorted(mb, reverse=True), 1):
        paid += x
        if paid >= need:
            return i
    raise AssertionError("accounting error")


def cover_bound(nbins, windows):
    end = [[] for _ in range(nbins + 1)]
    for a, b, host_counts in windows:
        if not 0 <= a < b <= nbins:
            raise ValueError("bad interval")
        end[b].append((a, max(host_counts, default=0)))
    d = [0] * (nbins + 1)
    for b in range(1, nbins + 1):
        d[b] = max([d[b - 1]] + [d[a] + v for a, v in end[b]])
    return d[-1]


def test():
    assert must_be_late([3., 4., 3.], 10.) == 0
    assert must_be_late([3., 4., 3.], 6.) == 1
    assert must_be_late([3., 4., 3.], 5.9) == 2
    assert cover_bound(4, [(0, 2, [3, 3]), (1, 3, [4, 1]), (2, 4, [1, 2])]) == 5
    assert cover_bound(4, [(0, 2, [3, 3]), (0, 4, [6, 2]), (2, 4, [1, 2])]) == 6
    # brute force: the fewest late parents of a host must at least cover the excess (subset search on tiny cases)
    from itertools import combinations
    from random import Random
    rng = Random(56001)
    for _ in range(600):
        mb = [rng.randrange(1, 9) / 2 for _ in range(rng.randrange(1, 7))]
        cap = rng.randrange(0, 20) / 2
        k = must_be_late(mb, cap)
        best = next(i for i in range(len(mb) + 1) if any(fsum(mb) - fsum(c) <= cap + 1e-12 for c in combinations(mb, i)))
        assert k == best, (mb, cap, k, best)
    print("e56 fixtures ok")


def traces():
    p = ROOT / "runs/phase25b/replay/traces.json.gz"
    raw = gzip.open(p).read()
    if hashlib.sha256(raw).hexdigest() != TRACE_SHA_GUNZIPPED:
        raise ValueError("trace digest")
    return json.loads(raw)


def demand(q, pol, H, cache, seed, sched, lost):
    """(release times, parent x host MB matrix) for one state."""
    import numpy as np
    import e31_replay as ER
    import e34_replay as E
    import e49_capacity as C
    import queue25a as QA
    T = traces()
    lam = 2 * q * (1 - cache)
    arr = list(QA.at_rate(QA.master(seed), lam, len(T["policy_ms"])))
    t = np.array([a for a, _ in arr])
    rids = ER.repairs(seed, len(t), N, 40)
    pl = C.placement(H)
    sc = E.schedules(H, lost)
    plan = sc["C0"] if (lost is None or sched == "C0") else sc[sched]
    L = len(plan)
    cnt = np.zeros((L, H))
    for k, row in enumerate(plan):
        for h in row:
            cnt[k, h] += 1
    ev = np.zeros(H)
    for s_, a, b, u, v in pl:
        ev[v if u == lost else u] += 160 / N * Z_MB
    M = cnt[np.arange(len(t)) % L] * F[pol] + ev
    r = REPAIR[pol]
    for j, rs in enumerate(rids):
        row = plan[j % L]
        for x in rs:
            M[j, row[x]] += r
    return t, M, lam


def certificate(t, M, gbps=6.0, binw=0.5):
    import numpy as np
    nb = int(np.ceil(1800 / binw))
    bins = np.minimum((t / binw).astype(int), nb - 1)
    order = np.argsort(bins, kind="stable")
    bins_s, M_s = bins[order], M[order]
    start = np.searchsorted(bins_s, np.arange(nb + 1))
    pre = np.vstack([np.zeros(M.shape[1]), np.cumsum(M_s, 0)])
    B = gbps * 1000.0
    windows, best, sel = [], 0, None
    lb = {}
    for w in WIDTHS:
        for a in range(0, nb - w + 1):
            b = a + w
            i0, i1 = start[a], start[b]
            if i1 <= i0:
                continue
            W = pre[i1] - pre[i0]
            cap = B * (w * binw + 1.0)
            ex = W - cap - 1e-10 * np.maximum(1.0, W)
            hosts = np.flatnonzero(ex > 0)
            if not len(hosts):
                continue
            counts = []
            for h in hosts:
                v = np.sort(M_s[i0:i1, h])[::-1]
                c = np.cumsum(v)
                counts.append(int(np.searchsorted(c, ex[h]) + 1))
            k = max(counts)
            lb[(a, b)] = (k, int(hosts[int(np.argmax(counts))]), float(ex[hosts[int(np.argmax(counts))]]))
            windows.append((a, b, [k]))
    D = [0] * (nb + 1)
    choice = [None] * (nb + 1)
    end = [[] for _ in range(nb + 1)]
    for a, b, hc in windows:
        end[b].append((a, hc[0]))
    for b in range(1, nb + 1):
        D[b], choice[b] = D[b - 1], None
        for a, v in end[b]:
            if D[a] + v > D[b]:
                D[b], choice[b] = D[a] + v, a
    picked, b = [], nb
    while b > 0:
        if choice[b] is None:
            b -= 1
        else:
            a = choice[b]
            k, h, ex = lb[(a, b)]
            picked.append({"window_s": [a * binw, b * binw], "host": h, "excess_MB": ex, "late": k})
            b = a
    return D[nb], picked[::-1], len(windows)


def fifo(t, M, gbps=6.0):
    import numpy as np
    B = gbps * 1000.0
    free = np.zeros(M.shape[1])
    lat = np.empty(len(t))
    for j in np.argsort(t, kind="stable"):
        row = M[j]
        live = row > 0
        start = np.maximum(t[j], free[live])
        fin = start + row[live] / B
        free[live] = fin
        lat[j] = fin.max() - t[j]
    return lat


def run(out, rows="required", do_fifo=False):
    import numpy as np
    test()
    spec = [("50 Q+3", 50, "Q3"), ("58 Q+3", 58, "Q3"), ("75 Q", 75, "Q")]
    states = [("C0 healthy", "C0", None), ("C0 lost 0", "C0", 0), ("spread lost 0", "spread", 0)]
    if rows == "all":
        states += [("spread lost 10", "spread", 10), ("spread lost 23", "spread", 23)]
    res = {"evidence_kB_per_page": Z_MB * 1000, "gbps": 6.0, "hosts": 46, "cache": .40, "served_MB": F, "repair_MB": REPAIR, "rows": {}}
    for label, q, pol in spec:
        for sl, sched, lost in states:
            per = []
            for seed in (49101, 49102, 49103, 49104, 49105):
                t, M, lam = demand(q, pol, 46, .40, seed, sched, lost)
                n = len(t)
                Dv, picked, nwin = certificate(t, M)
                limit = n - ceil(.99 * n)
                rec = {"seed": seed, "parents": n, "lambda": lam, "late_lower_bound": Dv, "p99_limit": limit,
                       "rules_out_p99_le_1s": Dv > limit, "overloaded_windows": nwin, "selected": picked[:12],
                       "selected_count": len(picked), "mean_hottest_GB_s": float((M.sum(0) / 1800).max() / 1000)}
                if do_fifo and label == "75 Q" and sl == "spread lost 0":
                    lat = fifo(t, M)
                    s_ = np.sort(lat)
                    rec["fifo_p99_s"] = float(s_[ceil(.99 * n) - 1])
                    rec["fifo_late_fraction"] = float((lat > 1.0).mean())
                per.append(rec)
                print(label, sl, seed, Dv, limit, Dv > limit, flush=True)
            res["rows"][f"{label} | {sl}"] = {"seeds": per, "seeds_ruling_out": sum(r["rules_out_p99_le_1s"] for r in per),
                                              "seeds_positive_bound": sum(r["late_lower_bound"] > 0 for r in per)}
    r = res["rows"]
    res["forecasts"] = {"27C-F30": r["58 Q+3 | spread lost 0"]["seeds_positive_bound"], "27C-F31": r["75 Q | spread lost 0"]["seeds_ruling_out"],
                        "27C-F32": r["50 Q+3 | C0 healthy"]["seeds_ruling_out"]}
    if do_fifo:
        v = sorted(x["fifo_p99_s"] for x in r["75 Q | spread lost 0"]["seeds"])
        res["forecasts"]["27C-F33"] = v[2]
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res["forecasts"]))


if __name__ == "__main__":
    if sys.argv[1] == "test":
        test()
    else:
        run(sys.argv[2], "all" if "--rows" in sys.argv and sys.argv[sys.argv.index("--rows") + 1] == "all" else "required", "--fifo" in sys.argv)
