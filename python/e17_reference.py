"""E17 reference (E17.md; docs/astra-directive-2026-12-23b.md, sections 6-8): certified shallow distributed retrieval
over simulated shards, against exhaustive selection. A correctness reference, not a latency benchmark.

Each shard is a list of ranges; each range a list of blocks with an admissible score upper bound. A shard search keeps a
shallow heap of m (its minimum is the pruning threshold) and a retained heap of K (every fully scored document); a block
is skipped when its bound is strictly below the shallow threshold, and the range records the largest skipped bound.
The coordinator takes the provisional global K-th key T from the retained heaps; every range whose recorded bound can
reach T (or whose certificate is unknown) is replayed exhaustively; the final answer is the top K of all candidates.
Keys are (score, -docid): larger ranks higher, ties broken by the smaller doc id, as a total order.
  python e17_reference.py [CASES]        randomized cases (default 10,000) plus the adversarial families
"""
import sys
from dataclasses import dataclass
from heapq import heappush, heapreplace
from math import ceil
from random import Random


@dataclass(frozen=True)
class Doc:
    score: int
    docid: int

    @property
    def key(self):
        return (self.score, -self.docid)


@dataclass(frozen=True)
class Block:
    docs: tuple
    upper: int


UNKNOWN = "unknown"   # a certificate that cannot be trusted: the range must be replayed


def offer(heap, key, capacity):
    if capacity <= 0:
        raise ValueError("capacity must be positive")
    if len(heap) < capacity:
        heappush(heap, key)
    elif key > heap[0]:
        heapreplace(heap, key)


def topk(keys, k):
    by_id = {}
    for key in keys:
        score, neg = key
        if -neg in by_id and by_id[-neg] != key:
            raise ValueError(f"inconsistent score for doc {-neg}")
        by_id[-neg] = key
    return sorted(by_id.values(), reverse=True)[:k]


def exact_reference(shards, k):
    return topk((d.key for sh in shards for rg in sh for bl in rg for d in bl.docs), k)


def shallow_shard(regions, k, m, check_bounds=True, lose_certificate=None):
    """lose_certificate: a range id whose skip record is withheld and marked UNKNOWN (the missing-certificate case)."""
    if not 1 <= m <= k:
        raise ValueError("require 1 <= m <= k")
    shallow, retained, certs = [], [], {}
    scored = skipped = 0
    for rid, region in enumerate(regions):
        upper = None
        for block in region:
            if check_bounds and any(d.score > block.upper for d in block.docs):
                raise ValueError("invalid block upper bound")
            if len(shallow) == m and block.upper < shallow[0][0]:     # strict: a tie at the threshold is scored
                bound = (block.upper, 0)                               # (score, -0): above every real key of that score
                upper = bound if upper is None or bound > upper else upper
                skipped += len(block.docs)
                continue
            for d in block.docs:
                offer(shallow, d.key, m)
                offer(retained, d.key, k)
                scored += 1
        if upper is not None:
            certs[rid] = UNKNOWN if rid == lose_certificate else upper
    return {"retained": retained, "certificates": certs, "scored": scored, "skipped": skipped}


def certified_search(shards, k=160, m=None, **kw):
    if not shards:
        return [], {"shards": 0}
    if m is None:
        m = min(k, max(4, ceil(2 * k / len(shards))))
    partial = [shallow_shard(sh, k, m, **kw) for sh in shards]
    initial = topk((key for r in partial for key in r["retained"]), k)
    threshold = initial[-1] if len(initial) == k else None
    cand = list(initial)
    repaired_shards, repaired_regions, replayed, unknown = set(), 0, 0, 0
    for sid, r in enumerate(partial):
        for rid, upper in r["certificates"].items():
            if upper is UNKNOWN:
                unknown += 1
            elif threshold is not None and upper < threshold:
                continue                                               # certified: nothing skipped can reach T
            repaired_shards.add(sid); repaired_regions += 1
            for bl in shards[sid][rid]:
                for d in bl.docs:
                    cand.append(d.key); replayed += 1
    answer = topk(cand, k)
    return answer, {"shards": len(shards), "m": m, "scored": sum(r["scored"] for r in partial),
                    "skipped": sum(r["skipped"] for r in partial), "repaired_shards": len(repaired_shards),
                    "repaired_regions": repaired_regions, "replayed_docs": replayed, "unknown": unknown,
                    "initial": len(initial)}


# ------------------------------------------------------------------ cases
def make_random_case(rng, max_shards=32, max_k=40, scores=15, slack=4):
    count, k = rng.randint(1, max_shards), rng.randint(1, max_k)
    m, docid, shards = rng.randint(1, k), 0, []
    for _ in range(count):
        regions = []
        for _ in range(rng.randint(0, 6)):
            blocks = []
            for _ in range(rng.randint(0, 6)):
                docs = []
                for _ in range(rng.randint(0, 10)):
                    docs.append(Doc(rng.randint(0, scores), docid)); docid += 1
                blocks.append(Block(tuple(docs), max((d.score for d in docs), default=0) + rng.randint(0, slack)))
            regions.append(blocks)
        shards.append(regions)
    return shards, k, m


def build(shard_scores, slack=0, ids=None):
    """shard_scores: [shard][range][block] -> list of scores; doc ids assigned in order (or from `ids`)."""
    it = iter(ids) if ids is not None else None
    n = 0
    out = []
    for sh in shard_scores:
        regions = []
        for rg in sh:
            blocks = []
            for bl in rg:
                docs = []
                for s in bl:
                    docs.append(Doc(s, next(it) if it else n)); n += 1
                blocks.append(Block(tuple(docs), max(bl, default=0) + slack))
            regions.append(blocks)
        out.append(regions)
    return out


def adversarial(rng):
    """(name, shards, k, m, kwargs) for each family the directive lists."""
    cases = []
    cases.append(("empty shards", [[], [], []], 10, 2, {}))
    cases.append(("empty ranges", build([[[], [[1, 2]], []], [[]]]), 5, 1, {}))
    cases.append(("one document", build([[[[7]]]]), 160, 4, {}))
    cases.append(("fewer than K global documents", build([[[[3, 1], [2]]], [[[5]]]]), 160, 4, {}))
    cases.append(("every score identical", build([[[[5] * 8 for _ in range(4)] for _ in range(3)] for _ in range(6)]), 20, 3, {}))
    win = [[[[100] * 10]] if i == 0 else [[[1] * 10 for _ in range(3)]] for i in range(8)]
    cases.append(("all global winners on one shard", build(win), 10, 2, {}))
    sc = list(range(1000)); rng.shuffle(sc)
    cases.append(("every document a different score", build([[[sc[i * 50 + j * 10:i * 50 + j * 10 + 10] for j in range(5)]] for i in range(20)]), 37, 4, {}))
    big = [[[[rng.randint(0, 50) for _ in range(30)] for _ in range(20)]]] + [[[[rng.randint(0, 50)]]] for _ in range(30)]
    cases.append(("extremely imbalanced shard sizes", build(big), 40, 2, {}))
    cases.append(("very loose upper bounds", build([[[[rng.randint(0, 20) for _ in range(5)] for _ in range(4)] for _ in range(3)] for _ in range(10)], slack=1000), 15, 3, {}))
    cases.append(("nearly exact upper bounds", build([[[[rng.randint(0, 20) for _ in range(5)] for _ in range(4)] for _ in range(3)] for _ in range(10)], slack=0), 15, 3, {}))
    ids = list(range(2000)); rng.shuffle(ids)
    cases.append(("shuffled document identifiers", build([[[[rng.randint(0, 9) for _ in range(6)] for _ in range(4)] for _ in range(4)] for _ in range(8)], ids=ids), 25, 2, {}))
    cases.append(("reverse score order", build([[[[s for s in range(100 - 10 * b, 90 - 10 * b, -1)] for b in range(10)]] for _ in range(4)]), 30, 4, {}))
    cases.append(("ascending score order", build([[[[s for s in range(10 * b, 10 * b + 10)] for b in range(10)]] for _ in range(4)]), 30, 4, {}))
    cases.append(("quantized score ties", build([[[[rng.choice((0, 64, 128, 192, 255)) for _ in range(8)] for _ in range(5)] for _ in range(3)] for _ in range(12)]), 50, 4, {}))
    cases.append(("missing certificate (unknown -> replay)", build([[[[rng.randint(0, 9) for _ in range(6)] for _ in range(4)] for _ in range(4)] for _ in range(6)]), 12, 1,
                  {"lose_certificate": 0}))
    return cases


def corrupted_bound_detected(rng):
    """A block whose stated bound is below one of its scores must be rejected, not silently trusted."""
    sh = build([[[[5, 9]]]])
    bad = [[[Block(sh[0][0][0].docs, 6)]]]
    try:
        certified_search(bad, k=1, m=1)
    except ValueError:
        return True
    return False


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
    rng = Random(170003)
    repairs = bound_checked = 0
    worst = 0.0
    for i in range(n):
        shards, k, m = make_random_case(rng)
        exp = exact_reference(shards, k)
        got, st = certified_search(shards, k=k, m=m)
        if got != exp:
            raise AssertionError(f"ranking mismatch in random case {i}")
        if st["repaired_shards"] > k // m:          # strict pruning and unique ids: at most floor(K/m) shards repaired
            raise AssertionError(f"repair bound violated in random case {i}: {st['repaired_shards']} > {k // m}")
        repairs += st["repaired_shards"]; bound_checked += 1
        if st["shards"]:
            worst = max(worst, st["repaired_shards"] / st["shards"])
    fam = []
    for name, shards, k, m, kw in adversarial(rng):
        exp = exact_reference(shards, k)
        got, st = certified_search(shards, k=k, m=m, **kw)
        ok = got == exp
        bound_ok = st.get("repaired_shards", 0) <= k // m or kw.get("lose_certificate") is not None
        fam.append({"case": name, "exact": ok, "repaired_shards": st.get("repaired_shards", 0), "bound_k_over_m": k // m,
                    "bound_applies": kw.get("lose_certificate") is None, "bound_holds": bound_ok})
        if not ok:
            raise AssertionError(f"ranking mismatch in adversarial case: {name}")
    corrupt = corrupted_bound_detected(rng)
    if not corrupt:
        raise AssertionError("a corrupted block bound was not detected")
    out = {"random_cases": n, "mismatches": 0, "repair_bound_checked": bound_checked, "total_repaired_shards": repairs,
           "max_repaired_share": worst, "adversarial": fam, "corrupted_bound_rejected": corrupt}
    import json
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
