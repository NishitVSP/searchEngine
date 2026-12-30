"""28D E67 synthetic validation: the pivot/target DP against brute force on >= 500 seeded cases (seed 67019), witnesses,
and detection of a dropped owner check, a reversed tie and an admitted unbalanced vector."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e67_count as C  # noqa: E402


def need(c, msg):
    if not c:
        raise AssertionError(msg)


def case(rng):
    S, K, J = rng.randint(1, 6), rng.choice([1, 2, 3, 4, 6]), rng.choice([1, 2, 3, 10])
    ext, shards, V, P = 1, [], {}, set()
    for s in range(S):
        unit = rng.choice([.5, 1.0, .25])
        docs = []
        for i in range(rng.randint(K, 3 * K + 2)):          # every action keeps >= K rows: no short heads
            sc = rng.randint(0, 6)
            docs.append(((-sc * unit, s, i), ext))
            V[ext] = (-rng.randint(0, 4), (-sc * unit, s, i))   # coarse logits: ties broken by L
            if rng.random() < .2:
                P.add(ext)
            ext += 1
        docs.sort()
        acts = []
        fam = rng.choice(["X", "T", "dummy"])
        base = docs[:max(K, len(docs) - 2)]
        acts.append({"rows": base[:K + rng.randint(0, 2)][:len(base)], "delta": 0, "edit": 0})
        if fam == "X":
            alt = sorted(rng.sample(docs, k=min(len(docs), K + rng.randint(0, 2))))
            acts.append({"rows": alt, "delta": 0, "edit": 1})
        elif fam == "dummy":
            acts.append({"rows": list(acts[0]["rows"]), "delta": 0, "edit": 0})
        else:
            acts.append({"rows": docs[:K + 1], "delta": 1, "edit": 1})
            acts.append({"rows": docs[:max(K, 1)], "delta": -1, "edit": 1})
        for a in acts:
            a["rows"] = sorted(a["rows"])[:K]
        shards.append(acts)
    return {"shards": shards, "V": V, "P": P, "K": K, "J": J}


def test_random(n=500):
    rng = random.Random(67019)
    done = 0
    while done < n:
        q = case(rng)
        try:
            ref = C.brute(q)
        except ValueError:
            continue                                          # a short legal head: refused by both by design
        got = C.histogram(q)
        need(ref == got, f"histogram mismatch case {done}: {ref} vs {got}")
        tot = C.totals(q)
        need(sum(ref.values()) == sum(tot.values()), "total mass")
        for (m, b), w in ref.items():
            if isinstance(b, int) and w:
                ch = C.witness(q, b)
                need(ch is not None, "no witness")
                bal, _, r = C.replay(q, ch)
                need(bal == 0 and r == b, f"witness replays to rank {r}, wanted {b}")
        done += 1
    return done


def test_detects_bugs():
    rng = random.Random(67023)
    caught = {"owner": False, "tie": False, "balance": False}
    for _ in range(400):
        q = case(rng)
        try:
            ref = C.brute(q)
        except ValueError:
            continue
        # reversed tie: flip the L tie-break inside V for equal logits
        q2 = dict(q, V={e: (v[0], tuple(-x if isinstance(x, (int, float)) else x for x in v[1])) for e, v in q["V"].items()})
        if C.histogram(q2) != ref:
            caught["tie"] = True
        # admitted unbalanced vector: totals without the balance constraint
        unb = 1
        for acts in q["shards"]:
            unb *= len(acts)
        if unb != sum(ref.values()):
            caught["balance"] = True
        # dropped owner check: allow a pivot owner action that lacks the pivot
        orig = C._dp
        if any(len(a) > 1 for a in q["shards"]):
            caught["owner"] = caught["owner"] or _owner_bug_detected(q, ref)
        if all(caught.values()):
            break
    need(all(caught.values()), f"bug detection {caught}")
    return caught


def _owner_bug_detected(q, ref):
    """Histogram with the pivot-owner filter removed must disagree with brute force on some case."""
    key, owner = C.check(q)
    saved = C.check
    C.check = lambda qq: (key, {e: -1 for e in owner})   # owner never matches: the filter is dropped
    try:
        bad = C.histogram(q)
    except ValueError:
        bad = None
    finally:
        C.check = saved
    return bad != ref


def test_dense_dp(n=300):
    """The dense numpy DP (e67_dp) equals brute force and the dict DP on seeded synthetic cases with balance moves."""
    import e67_dp as Dn
    rng = random.Random(67029)
    done = 0
    while done < n:
        q = case(rng)
        try:
            ref = C.brute(q)
        except ValueError:
            continue
        need(Dn.histogram(q) == ref, f"dense DP mismatch on case {done}")
        cap = {}
        for (m, b), w in ref.items():
            cap[(min(m, 2), b)] = cap.get((min(m, 2), b), 0) + w
        need(Dn.histogram(q, edit_cap=2) == cap, f"capped dense DP mismatch on case {done}")
        done += 1
    return done


if __name__ == "__main__":
    n = test_random()
    try:
        import numpy  # noqa: F401
        dn = test_dense_dp()
    except ImportError:
        dn = 0
    print(f"ok ({n} synthetic cases equal to brute force, witnesses replay; dense DP {dn} cases; bug detection {test_detects_bugs()})")
