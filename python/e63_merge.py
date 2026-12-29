"""28C E63 (REGISTRY-28C.md): exact distributed-merge arithmetic for one range swap per shard.

Each shard s has two exact local lists, local[s][0] (B, no exchange) and local[s][1] (A, the swap), each its exact local
top-K rows (score, internal_doc, external_id) under that action, sorted by the global total order
    key(row, s) = (-score * unit_s, s, internal_doc)                       (no epsilon; binary64 product)
A document below rank K on its own shard already has K better documents on that shard, so it cannot enter any global
top K containing that action: merging the K-heads of the chosen actions is exact.

Functions: key, decorate, mixed_head (heapq merge), Local (bisect counts of strictly better rows), best_rank (exact
opportunity bound for one document), marginal (integer-count DP for the uniform-average marginal survival of a target),
membership (local-only label). Pure Python + optional numpy; asserts stay active under -O (explicit raises).
"""
import bisect
import heapq
import itertools

K = 160


def need(cond, msg):
    if not cond:
        raise ValueError(msg)


def key(row, shard, unit):
    score, doc, ext = row
    return (-int(score) * float(unit), int(shard), int(doc))


def decorate(rows, shard, unit):
    for r in rows:
        yield (key(r, shard, unit), int(r[2]))


def mixed_head(local, units, bits, k=K):
    """local[s][b] sorted rows; bits[s] in {0, 1}: the exact global top k as [(key, external_id)]."""
    streams = [decorate(local[s][bits[s]], s, units[s]) for s in range(len(local))]
    return list(itertools.islice(heapq.merge(*streams), k))


class Local:
    """Bisect-ready view of one shard's list: keys sorted ascending (validated)."""

    def __init__(self, rows, shard, unit, k=K):
        need(len(rows) <= k, "local list longer than K")
        self.shard, self.unit = int(shard), float(unit)
        self.keys = [key(r, shard, unit) for r in rows]
        need(all(a < b for a, b in zip(self.keys, self.keys[1:])), f"local list not strictly ordered on shard {shard}")
        self.v = [x[0] for x in self.keys]
        self.ext = {int(r[2]): i for i, r in enumerate(rows)}
        need(len(self.ext) == len(rows), f"duplicate external id on shard {shard}")
        self.doc = {int(r[2]): int(r[1]) for r in rows}

    def before(self, k):
        """Rows strictly before the global key k = (v, owner, doc)."""
        v, o, d = k
        if o == self.shard:
            return bisect.bisect_left(self.keys, k)
        # equal v: this shard's rows precede k only when this shard ID is smaller
        return bisect.bisect_right(self.v, v) if self.shard < o else bisect.bisect_left(self.v, v)

    def has(self, ext):
        return int(ext) in self.ext


def counts(L, k):
    """c[s][a] = rows strictly before k in L[s][a] (L[s][a] are Local)."""
    return [[L[s][a].before(k) for a in (0, 1)] for s in range(len(L))]


def owner_of(L, ext):
    """(owner shard, key) of an external id present in some local list; contradictions refuse."""
    found = {}
    for s in range(len(L)):
        for a in (0, 1):
            if L[s][a].has(ext):
                kk = L[s][a].keys[L[s][a].ext[int(ext)]]
                found.setdefault(s, set()).add(kk)
    need(len(found) <= 1, f"external id {ext} on more than one shard")
    if not found:
        return None, None
    s, ks = next(iter(found.items()))
    need(len(ks) == 1, f"external id {ext} has two keys on shard {s}")
    return s, next(iter(ks))


def best_rank(L, ext):
    """Exact best global rank of one document over all 2^S masks and a witnessing mask (None if absent everywhere)."""
    o, k = owner_of(L, ext)
    if o is None:
        return None, None
    c = counts(L, k)
    acts = [a for a in (0, 1) if L[o][a].has(ext)]
    a_o = min(acts, key=lambda a: (c[o][a], a))
    bits = [min((0, 1), key=lambda a: (c[s][a], a)) for s in range(len(L))]
    bits[o] = a_o
    return 1 + c[o][a_o] + sum(c[s][bits[s]] for s in range(len(L)) if s != o), bits


def survival_counts(L, ext, k_cap=K):
    """Per-shard integer counts for the DP: owner gets K where the action lacks the document; others capped at K."""
    o, kk = owner_of(L, ext)
    if o is None:
        return None
    c = counts(L, kk)
    out = []
    for s in range(len(L)):
        if s == o:
            out.append([c[s][a] if L[s][a].has(ext) else k_cap for a in (0, 1)])
        else:
            out.append([min(c[s][a], k_cap) for a in (0, 1)])
    return out


def marginal(c, k=K):
    """c: S x 2 integer counts in [0, k]. Returns (ways_B, ways_A) per shard: the number of assignments of the other
    S-1 shards (each B or A) under which the document survives (total < k) with shard i fixed at B or A."""
    S = len(c)
    before = [[0] * k for _ in range(S + 1)]
    after = [[0] * k for _ in range(S + 1)]
    before[0][0] = 1
    after[S] = [1] * k
    for i in range(S):
        for h in c[i]:
            if h < k:
                for j in range(h, k):
                    before[i + 1][j] += before[i][j - h]
    for i in reversed(range(S)):
        for h in c[i]:
            if h < k:
                for j in range(h, k):
                    after[i][j] += after[i + 1][j - h]
    out = []
    for i in range(S):
        def ways(h):
            if h >= k:
                return 0
            return sum(before[i][j] * after[i + 1][k - h - 1 - j] for j in range(k - h))
        out.append((ways(c[i][0]), ways(c[i][1])))
    return out


def survives(c, bits, k=K):
    return sum(c[s][bits[s]] for s in range(len(c))) < k


def head_ext(L, bits, k=K):
    """Global top-k external ids of a mask, from the Local views (same order as mixed_head)."""
    streams = []
    for s in range(len(L)):
        x = L[s][bits[s]]
        streams.append([(x.keys[i], e) for e, i in sorted(x.ext.items(), key=lambda t: t[1])])
    return [e for _, e in itertools.islice(heapq.merge(*streams), k)]
