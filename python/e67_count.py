"""28D E67 (REGISTRY-28D-E67.md): exact histograms of the first judged positive's reranked rank over all legal action
vectors (one action per shard, conserved budget), by pivot (last lexical document of the head) and target (first
positive under the fixed reranker), with an integer DP over shards. Pure Python, exact integers.

A query: `shards` = list of per-shard action lists; an action = {"rows": [(L, ext), ...] sorted by L, "delta": int,
"edit": 0/1}; `V` = ext -> reranking key (lower wins, L as tie-break inside); `P` = set of positive ext; K, J.
"""
import itertools
from collections import defaultdict

BELOW, NONE = "below", "none"


def need(c, msg):
    if not c:
        raise ValueError(msg)


def check(q):
    """Same document, same L in every action; strictly ordered rows; unique owner."""
    key, owner = {}, {}
    for s, acts in enumerate(q["shards"]):
        for a in acts:
            rows = a["rows"]
            need(all(x[0] < y[0] for x, y in zip(rows, rows[1:])), "rows not strictly ordered")
            for L, e in rows:
                need(key.setdefault(e, L) == L, f"key conflict for {e}")
                need(owner.setdefault(e, s) == s, f"owner conflict for {e}")
    return key, owner


def brute(q):
    """Reference: enumerate every vector."""
    K, J, P, V = q["K"], q["J"], q["P"], q["V"]
    hist = defaultdict(int)
    for ch in itertools.product(*[range(len(a)) for a in q["shards"]]):
        acts = [q["shards"][s][i] for s, i in enumerate(ch)]
        if sum(a["delta"] for a in acts) != 0:
            continue
        m = sum(a["edit"] for a in acts)
        head = sorted(x for a in acts for x in a["rows"])[:K]
        need(len(head) == K, "short legal head")
        order = sorted((e for _, e in head), key=lambda e: V[e])
        r = next((i + 1 for i, e in enumerate(order) if e in P), None)
        hist[(m, NONE if r is None else (r if r <= J else BELOW))] += 1
    return dict(hist)


def totals(q):
    """Legal vector counts by edits (balance 0), no document conditions."""
    dp = {(0, 0): 1}
    for acts in q["shards"]:
        nxt = defaultdict(int)
        for (b, m), w in dp.items():
            for a in acts:
                nxt[(b + a["delta"], m + a["edit"])] += w
        dp = nxt
    return {m: w for (b, m), w in dp.items() if b == 0}


def _dp(q, allowed, keep=False):
    """allowed[s] = list of (action index, n, h, delta, edit). Returns final {(m, h): ways} with b = 0 and c = K."""
    K, J = q["K"], q["J"]
    layers = [{(0, 0, 0, 0): 1}]
    for s, opts in enumerate(allowed):
        nxt = defaultdict(int)
        for (b, m, c, h), w in layers[-1].items():
            for _, n, hh, d, e in opts:
                if c + n > K:
                    continue
                nxt[(b + d, m + e, c + n, min(J, h + hh))] += w
        if not keep:
            layers = [nxt]
        else:
            layers.append(nxt)
        if not nxt:
            break
    out = defaultdict(int)
    for (b, m, c, h), w in layers[-1].items():
        if b == 0 and c == K:
            out[(m, h)] += w
    return out, layers


def histogram(q):
    """Exact (m, bin) counts: first positive rank 1..J, below J, none; plus the no-positive cross-check."""
    key, owner = check(q)
    K, J, P, V = q["K"], q["J"], q["P"], q["V"]
    union = sorted(key, key=lambda e: key[e])
    pos = [e for e in union if e in P]
    hist = defaultdict(int)
    nopos = defaultdict(int)
    for p in union:
        Lp, op = key[p], owner[p]
        base = []
        for s, acts in enumerate(q["shards"]):
            opts = []
            for i, a in enumerate(acts):
                W = [e for L, e in a["rows"] if L <= Lp]
                if s == op and p not in W:
                    continue
                opts.append((i, W, a))
            base.append(opts)
        lo = sum(min((len(W) for _, W, _ in o), default=0) for o in base)
        hi = sum(max((len(W) for _, W, _ in o), default=0) for o in base)
        if any(not o for o in base) or lo > K or hi < K:
            continue
        # no positive anywhere in the head (cross-check pass)
        al = [[(i, len(W), 0, a["delta"], a["edit"]) for i, W, a in o if not any(e in P for e in W)] for o in base]
        f, _ = _dp(q, al)
        for (m, _), w in f.items():
            nopos[m] += w
        for t in pos:
            if key[t] > Lp:
                break
            ot, Vt = owner[t], V[t]
            al = []
            for s, o in enumerate(base):
                opts = []
                for i, W, a in o:
                    if s == ot and t not in W:
                        continue
                    if any(e in P and V[e] < Vt for e in W):
                        continue
                    opts.append((i, len(W), sum(1 for e in W if V[e] < Vt), a["delta"], a["edit"]))
                al.append(opts)
            f, _ = _dp(q, al)
            for (m, h), w in f.items():
                hist[(m, h + 1 if h < J else BELOW)] += w
    tot = totals(q)
    for m, w in tot.items():
        rest = w - sum(v for (mm, _), v in hist.items() if mm == m)
        need(rest >= 0, "negative no-positive count")
        need(rest == nopos.get(m, 0), f"no-positive cross-check {rest} vs {nopos.get(m, 0)} (short heads or a bug)")
        if rest:
            hist[(m, NONE)] += rest
    return dict(hist)


def summary(hist, max_edits=None):
    """Best RR@10, uniform RR@10 (exact numerator 2520 / r), vector count; optional edit cap (X1, T1)."""
    hs = {k: v for k, v in hist.items() if max_edits is None or k[0] <= max_edits}
    n = sum(hs.values())
    rr = {b: (2520 // b if isinstance(b, int) else 0) for _, b in hs}
    num = sum(v * rr[b] for (_, b), v in hs.items())
    best = max((rr[b] for (_, b), v in hs.items() if v), default=0)
    return {"vectors": n, "uniform_rr": num / (2520 * n) if n else 0.0, "best_rr": best / 2520, "uniform_num": num, "best_num": best}


def witness(q, want_rank):
    """A legal vector whose first positive sits at reranked rank `want_rank` (1..J), via predecessor replay of the
    contributing pivot and target; None if no vector attains it."""
    key, owner = check(q)
    K, J, P, V = q["K"], q["J"], q["P"], q["V"]
    union = sorted(key, key=lambda e: key[e])
    for p in union:
        Lp, op = key[p], owner[p]
        for t in [e for e in union if e in P and key[e] <= Lp]:
            ot, Vt = owner[t], V[t]
            al = []
            for s, acts in enumerate(q["shards"]):
                opts = []
                for i, a in enumerate(acts):
                    W = [e for L, e in a["rows"] if L <= Lp]
                    if (s == op and p not in W) or (s == ot and t not in W) or any(e in P and V[e] < Vt for e in W):
                        continue
                    opts.append((i, len(W), sum(1 for e in W if V[e] < Vt), a["delta"], a["edit"]))
                al.append(opts)
            f, layers = _dp(q, al, keep=True)
            if len(layers) != len(al) + 1:
                continue
            goal = next(((b, m, c, h) for (b, m, c, h), w in layers[-1].items() if w and b == 0 and c == K and h == want_rank - 1), None)
            if goal is None:
                continue
            choice = []
            st = goal
            for s in range(len(al) - 1, -1, -1):
                b, m, c, h = st
                for i, n, hh, d, e in al[s]:
                    for (pb, pm, pc, ph), w in layers[s].items():
                        if w and pb + d == b and pm + e == m and pc + n == c and (min(J, ph + hh) == h):
                            choice.append(i)
                            st = (pb, pm, pc, ph)
                            break
                    else:
                        continue
                    break
            return list(reversed(choice))
    return None


def replay(q, choice):
    """Direct merge and rerank of one vector: (balance, edits, first positive rank or None)."""
    acts = [q["shards"][s][i] for s, i in enumerate(choice)]
    head = sorted(x for a in acts for x in a["rows"])[:q["K"]]
    order = sorted((e for _, e in head), key=lambda e: q["V"][e])
    r = next((i + 1 for i, e in enumerate(order) if e in q["P"]), None)
    return sum(a["delta"] for a in acts), sum(a["edit"] for a in acts), r
