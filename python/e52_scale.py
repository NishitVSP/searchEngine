"""E52 (27B, REGISTRY-27B.md): routed coverage of a fixed global top 160 as the 14 v1 shards are regrouped into windows
of 1, 2, 7 and 14 consecutive logical shards (14 cyclic starts; one set for 14), from the archived local whole-domain
heads and each arm's per-shard domains (R archived, I out of fold). Training 1,600 only. Run in WSL.

  e52_scale.py OUT.json [ARMS]      ARMS default R,I (I needs ~/se-runs/e48/sel-I.npy)
"""
import json
import sys
from heapq import merge
from itertools import islice
from math import ceil, log10
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

HOME = Path.home()
SIZES = (1, 2, 7, 14)
DRAWS, SEED = 10000, 52001


def windows(n, m):
    if not 1 <= m <= n:
        raise ValueError("size")
    for first in range(1 if m == n else n):
        yield tuple((first + j) % n for j in range(m))


def coverage_one(heads, domains, length, members, k=160):
    # heads[s] has canonical (-scaled_score, ORIGINAL shard, internal_doc) keys
    if len(set(members)) != len(members) or k < 1:
        raise ValueError("members")
    head = tuple(islice(merge(*(heads[s] for s in members)), k))
    return sum(d // length[s] in domains[s] for _, s, d in head), len(head)


def slope(xs, ys):
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("points")
    a = [log10(x) for x in xs]
    x0 = sum(a) / len(a)
    y0 = sum(ys) / len(ys)
    return sum((x - x0) * (y - y0) for x, y in zip(a, ys)) / sum((x - x0) ** 2 for x in a)


def test_windows():
    for m in (1, 2, 7, 14):
        w = list(windows(14, m))
        assert len(w) == (1 if m == 14 else 14)
        assert len({sum(i in row for row in w) for i in range(14)}) == 1
    heads = [[(-9, 0, 1), (-7, 0, 0)], [(-9, 1, 0), (-6, 1, 2)]]
    assert coverage_one(heads, [{1}, set()], [1, 1], (1, 0), 1) == (1, 1)
    assert coverage_one(heads, [{1}, set()], [1, 1], (1, 0), 2) == (1, 2)
    assert abs(slope([1, 10, 100], [.5, .6, .7]) - .1) < 1e-9


def xs_indices(seed, draws, n):
    import numpy as np
    mask = (1 << 32) - 1
    out = np.empty(draws * n, np.uint16)
    for i in range(draws * n):
        seed ^= (seed << 13) & mask
        seed ^= seed >> 17
        seed ^= (seed << 5) & mask
        out[i] = (seed * n) >> 32
    return out.reshape(draws, n)


def main(out, arms="R,I"):
    import numpy as np
    import e43_waterfall as W
    test_windows()
    arms = arms.split(",")
    units, ndocs, _ = W.meta()
    rl = [-(-n // 64) for n in ndocs]
    sel = {a: np.load(HOME / f"se-runs/e48/sel-{a}.npy") for a in arms}
    wins = {m: list(windows(W.NSH, m)) for m in SIZES}
    pages = {m: float(np.mean([sum(ndocs[s] for s in w) for w in wins[m]])) for m in SIZES}
    nq = 1600
    ov = {a: np.zeros((nq, len(SIZES))) for a in arms}
    hs = np.zeros((nq, len(SIZES)))
    for qi, (q, recs) in enumerate(W.records()):
        heads = [sorted((-sc * units[s], s, d) for sc, d, e in r["h"]) for s, r in enumerate(recs)]
        doms = {a: [set(np.flatnonzero(sel[a][qi, s]).tolist()) for s in range(W.NSH)] for a in arms}
        if "R" in doms and any(doms["R"][s] != set(r["domain"]) for s, r in enumerate(recs)):
            raise ValueError("R domain")
        for j, m in enumerate(SIZES):
            for w in wins[m]:
                for a in arms:
                    c, n = coverage_one(heads, doms[a], rl, w)
                    ov[a][qi, j] += c
                hs[qi, j] += n
    if nq != qi + 1:
        raise ValueError("queries")
    cov = {a: (ov[a].sum(0) / hs.sum(0)).tolist() for a in arms}
    xs = [pages[m] for m in SIZES]
    res = {"sizes": SIZES, "windows": {str(m): len(wins[m]) for m in SIZES}, "mean_window_pages": pages,
           "coverage": cov, "head_total": hs.sum(0).tolist(),
           "slope_per_decade": {a: slope(xs, cov[a]) for a in arms}}
    if "I" in arms and "R" in arms:
        miss = hs - ov["R"]
        res["G_m"] = ((ov["I"] - ov["R"]).sum(0) / miss.sum(0)).tolist()
        d = [cov["I"][j] - cov["R"][j] for j in range(len(SIZES))]
        res["delta_I_R"] = d
        res["slope_delta_per_decade"] = slope(xs, d)
        idx = xs_indices(SEED, DRAWS, nq)
        H = hs[idx].sum(1)
        cR, cI = ov["R"][idx].sum(1) / H, ov["I"][idx].sum(1) / H
        a = np.log10(np.array(xs))
        a = a - a.mean()
        dz = cI - cR
        sl = ((dz - dz.mean(1, keepdims=True)) * a).sum(1) / (a ** 2).sum()
        z = np.sort(sl)
        res["bootstrap"] = {"draws": DRAWS, "seed": SEED,
                            "slope_delta_pct": [float(z[ceil(DRAWS * p) - 1]) for p in (.025, .05, .95, .975)],
                            "gain14_pct": [float(np.sort(dz[:, -1])[ceil(DRAWS * p) - 1]) for p in (.025, .05, .95, .975)]}
        stable = d[-1] > 0 and res["slope_delta_per_decade"] >= -.005
        res["stability_screen"] = ("uncertain" if stable and res["bootstrap"]["slope_delta_pct"][1] < -.005
                                   else ("holds" if stable else "fails"))
        res["forecasts"] = {"27B-F26": cov["R"][0], "27B-F27": res["slope_delta_per_decade"]}
        res["bias_note"] = ("the models were trained on the full 14-shard target and stay frozen; a positive slope can "
                            "reflect matching the training task")
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
