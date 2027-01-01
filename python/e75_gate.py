"""28J E75 (REGISTRY-28J.md): the two-gap first-wave regulator, its plan, an independent oracle and the test suite.

  e75_gate.py plans OUT.json                    G and delta for every registered (H, scenario), exact rationals
  e75_gate.py test RUST_RELEASE RUST_DEBUG OUT  reference vs all-interval oracle vs brute force vs Rust, mutants

The plan is a constant per fleet and scenario computed from the C0 placement only (no trace, no future request).
"""
import json
import math
import random
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

N = 953
F_MB = {"A1": "3.597444096", "D128": "3.834343424", "D32": "2.937204736", "J3": "7.219605504"}
R_MB, Z_MB = Fraction("0.9843580491"), Fraction("0.0033273695320745866")
BW, MARGIN, NS = 6000, Fraction(102, 100), 10**9
ISSUER_NS, HOP_NS = 50_000, 500_000


# ----------------------------------------------------------------------------- plan
def owner_work(H, lost, f):
    """{h: (w_h0, w_h1)} exact MB per parent on the two C0 turns for the live owners of state `lost`."""
    import e34_replay as E
    import e49_capacity as C
    import e73_replay as X
    rows = E.schedules(H, lost)["C0"]
    pl = C.placement(H)
    if len(rows) != 2 or any(len(r) != N for r in rows):
        raise ValueError("C0 shape")
    for r in rows:
        for s, h in enumerate(r):
            if h == lost or h not in pl[s][1:3] or not 0 <= h < H:
                raise ValueError("illegal owner")
    _, owner = X.evidence_maps(H, lost)
    ev = Counter(owner)
    if lost in ev:
        raise ValueError("evidence on a lost owner")
    per = f + 40 * R_MB / N
    c = [Counter(rows[0]), Counter(rows[1])]
    if sum(c[0].values()) != N or sum(c[1].values()) != N:
        raise ValueError("turn counts")
    live = [h for h in range(H) if h != lost]
    w = {h: tuple(c[t].get(h, 0) * per + Fraction(160 * ev.get(h, 0), N) * Z_MB for t in (0, 1)) for h in live}
    tot = sum(w[h][0] for h in live)
    if tot != N * f + 40 * R_MB + 160 * Z_MB or sum(w[h][1] for h in live) != tot:
        raise ValueError("work total")
    return w


def xns(w):
    return math.ceil(NS * MARGIN * w / BW)


def plan(H, scn):
    f = Fraction(F_MB[scn])
    best_g, best_d, states = None, None, 0
    for lost in [None] + list(range(H)):
        states += 1
        for h, (w0, w1) in owner_work(H, lost, f).items():
            x0, x1 = xns(w0), xns(w1)
            if best_g is None or x0 + x1 > best_g[0]:
                best_g = (x0 + x1, lost, h, x0, x1)
            if best_d is None or min(x0, x1) > best_d[0]:
                best_d = (min(x0, x1), lost, h, x0, x1)
    G, d = best_g[0], best_d[0]
    if not 0 <= 2 * d <= G:
        raise ValueError("gap order")
    return {"H": H, "scenario": scn, "f_MB": F_MB[scn], "pair_ns": G, "adjacent_ns": d, "uniform_ns": -(-G // 2), "states": states,
            "pair_argmax": {"lost": best_g[1], "owner": best_g[2], "x0_ns": best_g[3], "x1_ns": best_g[4]},
            "adjacent_argmax": {"lost": best_d[1], "owner": best_d[2], "x0_ns": best_d[3], "x1_ns": best_d[4]},
            "checks": "C0 owners live and legal; turn counts 953; sum w = 953f + 40r + 160z exactly; 0 <= 2 delta <= G"}


def x_table(H, scn):
    """All (state, owner) reserved pairs, for the oracle on real plans."""
    f = Fraction(F_MB[scn])
    return [(xns(w0), xns(w1)) for lost in [None] + list(range(H)) for (w0, w1) in owner_work(H, lost, f).values()]


def stable(policy, rate, G, d):
    """Registered stability gate on exact rationals: rate * spacing < 1e9 ns/s."""
    q = Fraction(str(rate))
    if policy in ("F", "O"):
        return True
    if policy == "S":
        return q * (-(-G // 2)) < NS
    return q * max(Fraction(G, 2), Fraction(d)) < NS


# ----------------------------------------------------------------------------- reference recurrence (pure ints)
def to_ns(a):
    p, q = float(a).as_integer_ratio()
    return -((-p * NS) // q)


def issuer(a_ns, svc=ISSUER_NS, hop=HOP_NS):
    out, p = [], None
    for a in a_ns:
        p = (a if p is None else max(a, p)) + svc
        out.append(p + hop)
    return out


def release(policy, G, d, e):
    if policy not in ("F", "O", "S", "K", "T"):
        raise ValueError(policy)
    u = []
    for j, ej in enumerate(e):
        v = ej
        if policy == "S":
            if j >= 1:
                v = max(v, u[j - 1] + -(-G // 2))
        elif policy == "K":
            if j >= 1:
                v = max(v, u[j - 1])
            if j >= 2:
                v = max(v, u[j - 2] + G)
        elif policy == "T":
            if j >= 1:
                v = max(v, u[j - 1] + d)
            if j >= 2:
                v = max(v, u[j - 2] + G)
        u.append(v)
    return u


# ----------------------------------------------------------------------------- independent oracle and brute force
def span(m, x0, x1, p):
    """Nominal work of a block of m consecutive releases on one owner starting at turn p, minus its allowance."""
    hi, lo = (x0, x1) if p == 0 else (x1, x0)
    return (m + 1) // 2 * hi + m // 2 * lo - max(x0, x1)


def oracle(e, xs):
    """Earliest ordered schedule with every block i..j within b_h + u_j - u_i, every owner, both phases (O(n^2 owners))."""
    v = []
    for j, ej in enumerate(e):
        best = ej
        for i in range(j):
            m = j - i + 1
            for x0, x1 in xs:
                for p in (0, 1):
                    best = max(best, v[i] + span(m, x0, x1, p))
        if j:
            best = max(best, v[j - 1])
        v.append(best)
    return v


def feasible(u, e, xs):
    if any(a < b for a, b in zip(u, e)) or any(u[j] < u[j - 1] for j in range(1, len(u))):
        return False
    return all(u[j] - u[i] >= span(j - i + 1, x0, x1, p) for j in range(len(u)) for i in range(j) for x0, x1 in xs for p in (0, 1))


def brute(e, xs, horizon):
    """Every ordered integer vector in [e_j, horizon] meeting the envelope; returns (count, componentwise minimum)."""
    n, found, mins = len(e), [0], [None]

    def rec(j, pre):
        if j == n:
            found[0] += 1
            mins[0] = list(pre) if mins[0] is None else [min(a, b) for a, b in zip(mins[0], pre)]
            return
        lo = max(e[j], pre[-1] if pre else 0)
        for v in range(lo, horizon + 1):
            if all(v - pre[i] >= span(j - i + 1, x0, x1, p) for i in range(j) for x0, x1 in xs for p in (0, 1)):
                rec(j + 1, pre + [v])

    rec(0, [])
    return found[0], mins[0]


def gaps(xs):
    return max(a + b for a, b in xs), max(min(a, b) for a, b in xs)


MUTANTS = {
    "no_delta": lambda xs, e, cut: release("K", gaps(xs)[0], 0, e),
    "no_G": lambda xs, e, cut: _no_g(xs, e),
    "mean_across_states": lambda xs, e, cut: release("T", *_mean_gaps(xs), e),
    "delta_min_of_max": lambda xs, e, cut: release("T", gaps(xs)[0], min(max(a for a, _ in xs), max(b for _, b in xs)), e),
    "single_phase": lambda xs, e, cut: release("T", gaps(xs)[0], max(b for _, b in xs), e),
    "reset_at_trim": lambda xs, e, cut: release("T", *gaps(xs), e[:cut]) + release("T", *gaps(xs), e[cut:]),
    "delta_max_of_max": lambda xs, e, cut: _slow(xs, e),
}


def _no_g(xs, e):
    d = gaps(xs)[1]
    u = []
    for j, ej in enumerate(e):
        u.append(max(ej, u[-1] + d) if u else ej)
    return u


def _mean_gaps(xs):
    k = len(xs)
    m0, m1 = sum(a for a, _ in xs) // k, sum(b for _, b in xs) // k
    return m0 + m1, min(m0, m1)


def _slow(xs, e):
    G = gaps(xs)[0]
    u = []
    for j, ej in enumerate(e):
        v = ej
        if j >= 1:
            v = max(v, u[j - 1] + max(max(a, b) for a, b in xs))
        if j >= 2:
            v = max(v, u[j - 2] + G)
        u.append(v)
    return u


# ----------------------------------------------------------------------------- Rust
def rust_sched(binp, cases):
    """cases: [(policy, G, d, e)] -> list of grant lists via `e75_gate cases` (stdin text)."""
    txt = "".join(f"{p} {G} {d} {len(e)} {' '.join(map(str, e))}\n" for p, G, d, e in cases)
    out = subprocess.run([binp, "cases"], input=txt, capture_output=True, text=True, check=True).stdout.splitlines()
    return [[int(x) for x in ln.split()] if ln.strip() else [] for ln in out]


def synth(rng, n_owners, n):
    xs = []
    for _ in range(n_owners):
        k = rng.random()
        if k < .15:
            x = (rng.randrange(0, 12), 0)
        elif k < .3:
            v = rng.randrange(0, 10)
            x = (v, v)
        else:
            x = (rng.randrange(0, 15), rng.randrange(0, 15))
        xs.append(x if rng.random() < .5 else x[::-1])
    mode = rng.randrange(5)
    e, t = [], 0
    for j in range(n):
        if mode == 0:
            t += 0
        elif mode == 1:
            t += rng.choice((0, 0, 1, 2, 30))
        elif mode == 2:
            t += rng.choice((0, 100, 1000)) if j % 7 == 0 else 0
        elif mode == 3:
            t += rng.randrange(0, 25)
        else:
            t += rng.choice((0, 1)) * rng.randrange(1, 4)
        e.append(t)
    return xs, e


def test(rel, dbg, out):
    rng = random.Random(75011)
    dis, caus, cases, fixt = 0, 0, [], []
    for c in range(2000):
        xs, e = synth(rng, rng.randrange(1, 8), rng.randrange(1, 36))
        G, d = gaps(xs)
        if G == 0:
            xs[0] = (xs[0][0] + 1, xs[0][1])
            G, d = gaps(xs)
        fixt.append((xs, e, G, d))
    rows = []
    for xs, e, G, d in fixt:
        u = release("T", G, d, e)
        o = oracle(e, xs)
        dis += u != o
        k = len(e) // 2
        e2 = e[:k] + sorted(x + rng.randrange(0, 50) for x in e[k:])
        caus += release("T", G, d, e2)[:k] != u[:k] or release("S", G, d, e2)[:k] != release("S", G, d, e)[:k] \
            or release("K", G, d, e2)[:k] != release("K", G, d, e)[:k]
        rows.append((xs, e, G, d, u, o))
        for p in ("F", "S", "K", "T"):
            cases.append((p, G, d, e))
    # Rust, release and debug builds, bitwise against the Python reference
    ref = [release(p, G, d, e) for p, G, d, e in cases]
    rust = {b: sum(x != y for x, y in zip(rust_sched(binp, cases), ref)) for b, binp in (("release", rel), ("debug", dbg))}
    # brute force on tiny cases
    rng2 = random.Random(75012)
    bf_cases, bf_bad, bf_feasible = 0, 0, 0
    while bf_cases < 120:
        xs, e = synth(rng2, rng2.randrange(1, 4), rng2.randrange(1, 6))
        xs = [(a % 5, b % 5) for a, b in xs]
        G, d = gaps(xs)
        if G == 0:
            continue
        u = release("T", G, d, e)
        cnt, mn = brute(e, xs, u[-1] + 3)
        bf_cases += 1
        bf_feasible += cnt
        bf_bad += not (feasible(u, e, xs) and mn == u)
    # mutants: caught when a schedule differs from T on some case; classified unsafe (violates) or slow (later)
    mut = {}
    for name, fn in MUTANTS.items():
        diff = unsafe = slow = 0
        for xs, e, G, d, u, o in rows:
            m = fn(xs, e, max(1, len(e) // 10))
            if m != u:
                diff += 1
                if not feasible(m, e, xs):
                    unsafe += 1
                elif any(a > b for a, b in zip(m, u)):
                    slow += 1
        mut[name] = {"differs": diff, "unsafe": unsafe, "too_slow": slow, "caught": diff > 0}
    # worked fixture and hand cases
    xs = [(9, 1), (4, 4)]
    G, d = gaps(xs)
    z = [0] * 6
    worked = {"G": G, "delta": d, "T": release("T", G, d, z), "S": release("S", G, d, z), "K": release("K", G, d, z),
              "K_feasible": feasible(release("K", G, d, z), z, xs), "T_feasible": feasible(release("T", G, d, z), z, xs),
              "oracle": oracle(z, xs)}
    worked["ok"] = worked["T"] == [0, 4, 10, 14, 20, 24] and worked["S"] == [0, 5, 10, 15, 20, 25] and worked["K"] == [0, 0, 10, 10, 20, 20] \
        and not worked["K_feasible"] and worked["T_feasible"] and worked["oracle"] == worked["T"] and (G, d) == (10, 4)
    d0 = [(5, 0), (3, 0)]
    hand = {"delta_zero_K_equals_T": release("K", *gaps(d0), [0] * 9) == release("T", *gaps(d0), [0] * 9),
            "long_idle": release("T", 10, 4, [0, 0, 10**12, 10**12]) == [0, 4, 10**12, 10**12 + 4],
            "exact_boundary": release("T", 10, 4, [0, 4, 10]) == [0, 4, 10] and release("T", 10, 4, [0, 3, 9]) == [0, 4, 10],
            "issuer": issuer([0, 0, 100], 50, 7) == [57, 107, 157],
            "to_ns_ceil": to_ns(0.1) == 100000001 and to_ns(1.5) == 1500000000 and to_ns(0.0) == 0}
    res = {"synthetic": len(rows), "seed": 75011, "owners": "1-7", "n": "1-35", "oracle_disagreements": dis, "prefix_causality_errors": caus,
           "rust_mismatches": rust, "rust_cases": len(cases), "brute_force": {"cases": bf_cases, "feasible_vectors": bf_feasible, "violations": bf_bad},
           "mutants": mut, "worked": worked, "hand": hand}
    res["pass"] = dis == 0 and caus == 0 and all(v == 0 for v in rust.values()) and bf_bad == 0 and all(m["caught"] for m in mut.values()) \
        and worked["ok"] and all(hand.values())
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: v for k, v in res.items() if k != "worked"}))
    return res["pass"]


def plans(out):
    rows = {}
    for H in (46, 48, 50, 52, 54):
        for scn in ("A1", "D128", "D32"):
            p = plan(H, scn)
            rows[f"{H} {scn}"] = p
            print(H, scn, p["pair_ns"] / 1e6, p["adjacent_ns"] / 1e6, p["pair_argmax"], p["adjacent_argmax"], flush=True)
    Path(out).write_text(json.dumps(rows, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    if sys.argv[1] == "plans":
        plans(sys.argv[2])
    elif sys.argv[1] == "test":
        sys.exit(0 if test(sys.argv[2], sys.argv[3], sys.argv[4]) else 1)
    else:
        raise SystemExit(__doc__)
