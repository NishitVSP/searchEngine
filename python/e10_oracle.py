"""Slow E10 reference for implementers. Run as a script for synthetic checks only.

A row contains already weighted integer contributions in order [anchors..., t, x].
The final x column is already converted to t's units. IDs are globally ordered
(shard, internal doc). The two heaps are global, including in sharded experiments.
"""
from collections import defaultdict
from dataclasses import dataclass
import itertools
import random


@dataclass(frozen=True)
class Summary:
    winner: int | None
    high: int
    second: int


def summary(column):
    top = max(column, default=0)
    if not top:
        return Summary(None, 0, 0)
    j = column.index(top)
    return Summary(j, top, max((x for i, x in enumerate(column) if i != j), default=0))


def upper(terms, forbidden=None):
    tail = 0
    bonus = defaultdict(int)
    for s in terms:
        tail += s.second
        if s.winner is not None and s.winner != forbidden:
            bonus[s.winner] += s.high - s.second
    return tail + max(bonus.values(), default=0)


def bounds(cols):
    """Upper bounds for the two heaps. For an unknown column use (None,U,U)."""
    *anchors, t, x = cols
    literal = upper([*anchors, t])
    alternative = upper([*anchors, x], t.winner)
    if not x.high or not any(c.high for c in anchors):
        alternative = 0
    elif x.second == 0 and x.winner is not None:
        j = x.winner
        r = sum(c.high if c.winner == j else c.second for c in anchors)
        alternative = x.high + r if j != t.winner and r else 0
    return literal, alternative


@dataclass(frozen=True)
class Entry:
    doc: tuple[int, int]
    score: int
    mask: int
    t: bool
    x: bool


def key(e):
    return -e.score, e.doc


def pools(rows, k, shard=0):
    literal, alternative = [], []
    for i, (*rest, t, x) in enumerate(rows):
        base = sum(rest)
        mask = sum(1 << j for j, v in enumerate(rest) if v)
        facts = (mask, bool(t), bool(x))
        if base + t:
            literal.append(Entry((shard, i), base + t, *facts))
        if base and x and not t:
            alternative.append(Entry((shard, i), base + x, *facts))
    return sorted(literal, key=key)[:k], sorted(alternative, key=key)[:k]


def exchange(literal, alternative, k, relaxed=False):
    """Return slots and (admitted,evicted) pairs in admission order."""
    slots = list(sorted(literal, key=key)[:k])
    seen = {e.doc for e in slots}
    eligible = [j for j in reversed(range((3 * k + 3) // 4, len(slots)))
                if slots[j].t and (relaxed or not slots[j].x) and slots[j].mask]
    swaps = []
    for a in sorted(alternative, key=key)[:k]:
        if a.doc in seen:
            continue
        for j in eligible:
            b = slots[j]
            if b.score >= a.score:
                break
            if a.mask == b.mask or (relaxed and a.mask & b.mask == b.mask):
                swaps.append((a.doc, b.doc))
                slots[j] = a
                seen.add(a.doc)
                eligible.remove(j)
                break
    return slots, swaps


def self_test():
    # Every combination of three documents, three columns and three impact levels.
    count = 0
    for z in itertools.product(range(3), repeat=9):
        rows = [z[i:i+3] for i in (0, 3, 6)]
        cols = [summary(c) for c in zip(*rows)]
        b, v = bounds(cols)
        assert max(r + t for r, t, x in rows) <= b
        assert max((r+x for r, t, x in rows if x and not t and r), default=0) <= v
        assert b <= cols[0].high + cols[1].high
        assert v <= cols[0].high + cols[2].high
        count += 1
    # Four literal slots. The best alternative shares the loser's two anchors.
    rows = [(7,5,8,0), (5,5,7,0), (3,6,6,0), (4,4,5,0), (5,5,0,6)]
    p, a = pools(rows, 4)
    assert exchange(p, a, 4)[1] == [((0,4), (0,3))]
    for row in [(5,5,0,3), (11,0,0,9), (5,5,1,7)]:
        assert not exchange(*pools(rows[:4] + [row], 4), 4)[1]
    rng = random.Random(10101)
    for _ in range(1000):
        k = rng.randrange(1, 20)
        merged = [[], []]
        all_hits = [[], []]
        for shard in range(3):
            rows = [[rng.choice([0,0,0,1,2,3,4]) for _ in range(6)] for _ in range(32)]
            summaries = [summary(c) for c in zip(*rows)]
            for i, s in enumerate(summaries):
                if rng.random() < 0.25:
                    summaries[i] = Summary(None, s.high, s.high)
            for j, (u, hits) in enumerate(zip(bounds(summaries), pools(rows, len(rows), shard))):
                assert not hits or u >= hits[0].score
                merged[j].extend(hits[:k])
                all_hits[j].extend(hits)
        for relaxed in [True, False]:
            slots, swaps = exchange(*merged, k, relaxed)
            assert (slots, swaps) == exchange(*all_hits, k, relaxed)
            assert len(set(e.doc for e in slots)) == len(slots)
            assert len(swaps) <= k // 4
            p = sorted(all_hits[0], key=key)[:k]
            m = (3*k+3)//4
            assert slots[:m] == p[:m]
    print(f"OK: {count} tiny cells, 4 exchange fixtures, 1000 sharded trials with both rules")


if __name__ == "__main__":
    self_test()
