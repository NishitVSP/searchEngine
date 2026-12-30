"""28D E67 Tall: the pivot/target counter of e67_count with each layer as a dense numpy array over
(balance, edits, lexical count, better-than-target count), so the 616,227-vector conserved-budget family runs on the full
training panel. Exact int64 arithmetic (a query's vector count is at most 3^14 < 2^63). Same contract as
e67_count.histogram: query = {"shards": [[{"rows": [(L, ext)], "delta", "edit"}, ...]], "V", "P", "K", "J"}.
"""
from bisect import bisect_right
from collections import defaultdict

import numpy as np

NONE, BELOW = "none", "below"


def need(c, msg):
    if not c:
        raise ValueError(msg)


class Prepared:
    """Per action: sorted keys, V ranks and positive flags of its rows; owners and keys of every document."""

    def __init__(self, q, edit_cap=None):
        self.q = q
        self.K, self.J = q["K"], q["J"]
        key, owner = {}, {}
        for s, acts in enumerate(q["shards"]):
            for a in acts:
                rows = a["rows"]
                need(all(x[0] < y[0] for x, y in zip(rows, rows[1:])), "rows not strictly ordered")
                for L, e in rows:
                    need(key.setdefault(e, L) == L, "key conflict")
                    need(owner.setdefault(e, s) == s, "owner conflict")
        self.key, self.owner = key, owner
        order = sorted(key, key=lambda e: q["V"][e])
        self.vrank = {e: i for i, e in enumerate(order)}
        self.acts = []
        for s, acts in enumerate(q["shards"]):
            out = []
            for a in acts:
                ks = [L for L, _ in a["rows"]]
                vr = np.array([self.vrank[e] for _, e in a["rows"]], np.int64)
                pos = np.array([e in q["P"] for _, e in a["rows"]], bool)
                out.append({"keys": ks, "vr": vr, "pos": pos, "ext": {e for _, e in a["rows"]}, "d": a["delta"], "e": a["edit"]})
            self.acts.append(out)
        self.S = len(self.acts)
        self.D = max(1, sum(max((abs(a["d"]) for a in acts), default=0) for acts in self.acts))
        self.E = sum(max((a["e"] for a in acts), default=0) for acts in self.acts)
        if edit_cap is not None:
            self.E = min(self.E, edit_cap)          # the last edit bin then means ">= edit_cap"

    def options(self, Lp, op, p, t=None):
        """Per shard: list of (n, h, d, e) for the actions allowed under pivot p (and target t, if given)."""
        out = []
        rt = None if t is None else self.vrank[t]
        ot = None if t is None else self.owner[t]
        for s, acts in enumerate(self.acts):
            opts = []
            for a in acts:
                if s == op and p not in a["ext"]:
                    continue
                n = bisect_right(a["keys"], Lp)
                if t is None:
                    if a["pos"][:n].any():
                        continue
                    opts.append((n, 0, a["d"], a["e"]))
                    continue
                if s == ot and not (t in a["ext"] and self.key[t] <= Lp):
                    continue
                better = a["vr"][:n] < rt
                if (a["pos"][:n] & better).any():
                    continue
                opts.append((n, int(better.sum()), a["d"], a["e"]))
            if not opts:
                return None
            out.append(opts)
        return out

    def run(self, opts):
        """Dense DP; returns array [edits, J+1] of vectors with balance 0 and exactly K rows (h capped at J)."""
        K, J, D, E = self.K, self.J, self.D, self.E
        dp = np.zeros((2 * D + 1, E + 1, K + 1, J + 1), np.int64)
        dp[D, 0, 0, 0] = 1
        for sh in opts:
            nxt = np.zeros_like(dp)
            for n, h, d, e in sh:
                if n > K:
                    continue
                src = dp[:, :, :K + 1 - n, :]
                b0, b1 = (d, 2 * D + 1) if d >= 0 else (0, 2 * D + 1 + d)
                s0, s1 = (0, 2 * D + 1 - d) if d >= 0 else (-d, 2 * D + 1)
                for ms, mt in ([(slice(0, E + 1), slice(0, E + 1))] if e == 0 else
                               [(slice(0, E), slice(1, E + 1)), (slice(E, E + 1), slice(E, E + 1))]):
                    part = src[s0:s1, ms]
                    tgt = nxt[b0:b1, mt, n:, :]
                    if h == 0:
                        tgt += part
                    elif h >= J:
                        tgt[..., J] += part.sum(-1)
                    else:
                        tgt[..., h:J] += part[..., :J - h]
                        tgt[..., J] += part[..., J - h:].sum(-1)
            dp = nxt
        return dp[D, :, K, :]

    def totals(self):
        dp = defaultdict(int)
        dp[(0, 0)] = 1
        for acts in self.acts:
            nxt = defaultdict(int)
            for (b, m), w in dp.items():
                for a in acts:
                    nxt[(b + a["d"], min(self.E, m + a["e"]))] += w
            dp = nxt
        return {m: w for (b, m), w in dp.items() if b == 0}

    def bounds(self):
        """Union sorted by L; the earliest position where the max legal count reaches K and the earliest where the min
        does (balance-constrained DP over shards, binary search on the position)."""
        union = sorted(self.key, key=lambda e: self.key[e])

        def ext(i, fn):
            Lp = self.key[union[i]]
            best = {0: 0}
            for acts in self.acts:
                nxt = {}
                for b, c in best.items():
                    for a in acts:
                        v = c + bisect_right(a["keys"], Lp)
                        nb = b + a["d"]
                        nxt[nb] = v if nb not in nxt else fn(nxt[nb], v)
                best = nxt
            return best.get(0)

        def first(fn):
            lo, hi = 0, len(union)
            while lo < hi:
                mid = (lo + hi) // 2
                v = ext(mid, fn)
                if v is not None and v >= self.K:
                    hi = mid
                else:
                    lo = mid + 1
            return lo
        return union, first(max), first(min)


def histogram(q, edit_cap=None):
    """Exact (edits, bin) counts (edits capped: the last bin is ">= cap"); refuses short legal heads."""
    pr = Prepared(q, edit_cap)
    K, J = pr.K, pr.J
    union, lo, hi = pr.bounds()
    hist = defaultdict(int)
    nopos = defaultdict(int)
    pos = [e for e in union if e in q["P"]]
    for i in range(lo, min(hi + 1, len(union))):
        p = union[i]
        Lp, op = pr.key[p], pr.owner[p]
        o = pr.options(Lp, op, p)
        if o is not None:
            f = pr.run(o)
            for m in range(f.shape[0]):
                if f[m, 0]:
                    nopos[m] += int(f[m, 0])
        for t in pos:
            if pr.key[t] > Lp:
                break
            o = pr.options(Lp, op, p, t)
            if o is None:
                continue
            f = pr.run(o)
            for m in range(f.shape[0]):
                for h in range(J + 1):
                    if f[m, h]:
                        hist[(m, h + 1 if h < J else BELOW)] += int(f[m, h])
    for m, w in pr.totals().items():
        rest = w - sum(v for (mm, _), v in hist.items() if mm == m)
        need(rest >= 0, "negative no-positive count")
        need(rest == nopos.get(m, 0), f"no-positive cross-check {rest} vs {nopos.get(m, 0)}")
        if rest:
            hist[(m, NONE)] += rest
    return dict(hist)
