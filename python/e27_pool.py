"""E27 (24F §2.2): candidate recovery from accepted packets and the fixed 48 + 80 admission. Reference code from the
24F directive, unchanged."""


def make_pool(head_keys, packets):
    """Key = (-canonical_scaled_score, logical_shard, internal_doc).
    The caller verifies the manifest, generation, domains, completion and
    per-host packet limits. head_keys must be the already certified result.
    """
    from math import isfinite
    head = list(head_keys)
    if len(head) > 160 or sorted(head) != head:
        raise ValueError("bad head")
    seen = {}
    def put(x):
        neg, shard, doc = x
        if not isfinite(neg) or neg >= 0 or min(shard, doc) < 0:
            raise ValueError("bad hit")
        ident = (shard, doc)
        if seen.setdefault(ident, x) != x:
            raise ValueError("inconsistent duplicate")
    for x in head:
        put(x)
    if len(seen) != len(head):
        raise ValueError("duplicate in head")
    for packet in packets:
        for x in packet:
            put(x)
    out = sorted(seen.values())[:320]
    if out[:160] != head:
        raise ValueError("extra rows contradict the certificate")
    return out

def choose(pool, scores):
    """Scores for optional rows in pool order. Stable BM25 key breaks ties."""
    from math import isfinite
    h = min(48, len(pool))
    if len(scores) != len(pool)-h or not all(isfinite(x) for x in scores):
        raise ValueError("invalid predictions")
    ix = sorted(range(h, len(pool)), key=lambda i: (-scores[i-h], i))
    return pool[:h] + [pool[i] for i in sorted(ix[:128-h])]
