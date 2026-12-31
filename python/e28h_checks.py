"""28H validators used by scripts/verify.py and python/test_e28h.py (stdlib only): price anchors, outage coverage,
the scored population, work totals, measurement units, band completeness and typed active-judge fields, response
denominators. Each returns (ok, reason)."""
from fractions import Fraction as Fr

N_SHARDS = 953
BILLS = {(46, 8): 2699811, (48, 10): 2833443, (50, 12): 2967075, (52, 10): 2980275, (60, 2): 3033075, (58, 4): 3019875}


def price(bill_cents):
    """bill_cents(H, G) must reproduce every 27A anchor to the cent."""
    bad = [(k, bill_cents(*k), v) for k, v in BILLS.items() if bill_cents(*k) != v]
    return (not bad), (f"anchor {bad[0]}" if bad else "ok")


def outages(H, n_states):
    """A static disk evaluation must cover healthy plus every single index-host loss (H + 1 states)."""
    return n_states == H + 1, ("ok" if n_states == H + 1 else f"{n_states} states, expected {H + 1}")


def population(n_stream, N_scored, allowed):
    """The p99 gate scores parents with index >= n // 10; allowed late = N - ceil(99 N / 100)."""
    N = n_stream - n_stream // 10
    a = N - (99 * N + 99) // 100
    ok = N_scored == N and allowed == a
    return ok, ("ok" if ok else f"scored {N_scored} vs {N}, allowed {allowed} vs {a}")


def work_totals(parents, first_mb, repair_mb, evidence_mb, f="2.937204736", r="0.9843580491", z="0.0033273695320745866", tol=1e-6):
    """Per stream: first wave N x 953 f, repairs N x 40 r, evidence N x 160 z (decimal MB)."""
    want = (parents * N_SHARDS * float(Fr(f)), parents * 40 * float(Fr(r)), parents * 160 * float(Fr(z)))
    got = (first_mb, repair_mb, evidence_mb)
    bad = [i for i, (a, b) in enumerate(zip(got, want)) if abs(a - b) > tol * max(1.0, b)]
    names = ("first", "repair", "evidence")
    return (not bad), ("ok" if not bad else f"{names[bad[0]]} {got[bad[0]]} vs {want[bad[0]]}")


def units(W_MB, q=100):
    """W at 100 q/s on the 32 KiB input is 2,839.063 decimal MB per miss (not MiB, not kB)."""
    ok = abs(W_MB - 2839.0628) < 1e-3
    return ok, ("ok" if ok else f"W {W_MB}")


def band(cells, expected, G, label_key="label"):
    """A band passes only when complete, unique per (state, active, seed, rate), every active typed and in {G, G-1}."""
    if len(cells) != expected:
        return False, f"{len(cells)} cells, expected {expected}"
    for c in cells:
        a = c.get("active")
        if type(a) is not int or a not in (G, G - 1):
            return False, f"active field {a!r}"
    keys = {(c[label_key], c["active"], c["seed"], c["rate"]) for c in cells}
    if len(keys) != len(cells):
        return False, "duplicate cell"
    if not all(c["passes"] for c in cells):
        return False, "failing cell"
    return True, "ok"


def responses(rec):
    """Timed responses: jobs 1-3 222,000 + job 4 108,000; rescored 30,000 + 18,000; the rest digest-compared."""
    t = rec["jobs13"] + rec["job4"]
    rs = rec["rescored13"] + rec["rescored4"]
    ok = (rec["jobs13"], rec["job4"], rec["rescored13"], rec["rescored4"]) == (222000, 108000, 30000, 18000) and rec["total"] == t \
        and rec["rescored"] == rs and rec["digest"] == t - rs
    return ok, ("ok" if ok else "denominator")
