"""E28 (25A §7): two-way overtaking admission near the 160 cutoff. Reference code from the 25A directive, unchanged.
The pilot needs an opt-in Rust impact trace (not built at registration); see REGISTRY-25A.md §E28.
  python -B python/e28_overtake.py      runs the directive's synthetic checks"""
from fractions import Fraction as Fr

def overtake(h, d=None, upper_score=None, order=2):
    """Raw relative gains, all coordinates already scaled into common score units.
    Reference uses exact integers or Fraction inputs. Returns exact rational mass.
    h is one protected boundary hit. d is a candidate. With no d return a bound.
    """
    if order not in (1, 2) or min(h, default=0) < 0:
        raise ValueError("bad reference")
    if d is not None:
        if len(d) != len(h) or min(d, default=0) < 0:
            raise ValueError("bad row")
        v = [a-b for a,b in zip(h,d)]
        s = sum(d)
    else:
        v = list(h)
        s = upper_score
    if s is None or s < 0 or s > sum(h):
        raise ValueError("expected a tail score or upper bound below the head")
    # (x)_+ = max(0,x). Padding handles one-term queries.
    g = sorted(v + [0,0], reverse=True)[order-1]
    gap = sum(h)-s
    return max(Fr(0), Fr(1)-Fr(2*gap)/g) if g > 0 else Fr(0)

def reserve(rows, use_bound=True, order=2):
    """rows in canonical descending B order. Return zero-based IDs and examined depth.
    For a finite input this proves equality only against that input.
    """
    if len(rows) <= 160:
        return list(range(len(rows))), len(rows)
    anchor = rows[128:144]
    best = []
    for i in range(144, len(rows)):
        if use_bound and len(best) == 16:
            ub = sum(overtake(h, upper_score=sum(rows[i]), order=order)
                     for h in anchor)
            if ub <= best[-1][0]:  # even equality loses on original rank
                return list(range(144)) + sorted(j for _,j in best), i
        value = sum(overtake(h, rows[i], order=order) for h in anchor)
        best.append((value, i))
        best.sort(key=lambda x: (-x[0], x[1]))
        best = best[:16]
    return list(range(144)) + sorted(j for _,j in best), len(rows)

def verify_reserve():
    from random import Random
    rng = Random(250401)
    for i in range(10000):
        size = 1 + rng.randrange(10)
        h,d = sorted(([rng.randrange(25) for _ in range(size)] for _ in range(2)),
                     key=sum, reverse=True)
        p = overtake(h,d)
        assert 0 <= p <= overtake(h,upper_score=sum(d)) <= 1
        # Separately compute each coordinate's winning interval.
        vals = [max(Fr(0), 1-Fr(2*(sum(h)-sum(d)), x-y)) if x>y else Fr(0)
                for x,y in zip(h,d)]
        assert p == sorted(vals+[0,0], reverse=True)[1]
    for _ in range(100):
        size = rng.randrange(1,9)
        rows = sorted([[rng.randrange(11) for _ in range(size)]
                       for i in range(rng.randrange(145,286))],key=sum,reverse=True)
        assert reserve(rows,True)[0] == reserve(rows,False)[0]
    assert overtake([6,6,0],[2,2,7]) == Fr(1,2)
    assert overtake([6,6,0],[0,6,5]) == 0
    assert reserve([[1]]*500)[0] == list(range(160))
    print("10000 pair checks and 100 pool checks passed")

if __name__ == "__main__":
    verify_reserve()
