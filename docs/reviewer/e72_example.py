"""E72 in 60 lines, standard library only: the all-interval late-parent bound on a hand-checkable example.

Five parents arrive on two hosts. Host capacity is 10 bytes per time unit and every parent must finish within 1 unit
of its arrival. Parent 4 overloads both hosts at once; delaying it relieves both, so the bound takes the maximum over
hosts, never the sum. Run: python3 docs/reviewer/e72_example.py
"""
from itertools import combinations

begin = [0, 0, 5, 10, 10]                      # floor(B t): capacity coordinates of the releases
finish = [10, 10, 15, 20, 20]                  # ceil(B (t + 1)): the deadlines
w = [[8, 2], [6, 2], [1, 9], [9, 6], [3, 6]]   # bytes per (parent, host)


def removals(ws, cap):                          # fewest largest parents whose removal leaves sum <= cap
    need, paid = sum(ws) - cap, 0
    for i, x in enumerate(sorted(ws, reverse=True), 1):
        if need <= 0:
            return 0
        paid += x
        if paid >= need:
            return i
    return 0


def bound(combine=max):
    """Strongest sum over disjoint parent-index intervals of combine_h(removals) (combine=max is E72)."""
    n, H = len(w), len(w[0])
    D = [0] * (n + 1)
    for j in range(1, n + 1):
        D[j] = D[j - 1]
        for i in range(1, j + 1):
            cap = finish[j - 1] - begin[i - 1]
            L = combine(removals([w[k][h] for k in range(i - 1, j)], cap) for h in range(H))
            D[j] = max(D[j], D[i - 1] + L)
    return D[n]


def fewest_late():
    """Exhaustive: smallest set of late parents such that each host alone can serve the rest on time (FIFO)."""
    n, H = len(w), len(w[0])
    for k in range(n + 1):
        for late in combinations(range(n), k):
            keep = [i for i in range(n) if i not in late]
            if all(_feasible(keep, h) for h in range(H)):
                return k, late


def _feasible(keep, h):
    t = None
    for i in keep:
        t = max(begin[i], t if t is not None else begin[i]) + w[i][h]
        if t > finish[i]:
            return False
    return True


if __name__ == "__main__":
    k, late = fewest_late()
    print("E72 bound (max over hosts):", bound(max))
    print("exhaustive minimum late parents:", k, "for example parents", [i + 1 for i in late])
    print("mutation, summing hosts instead:", bound(sum), "-> exceeds the true minimum, so it is not a valid bound")
    assert bound(max) <= k < bound(sum)
