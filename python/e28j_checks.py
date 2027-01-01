"""28K validators (REGISTRY-28J.md §11): every status and price recomputed from the committed records, never read from
a summary boolean. Each function returns (ok, detail). python/test_e28j.py feeds them the committed records and 16
in-memory mutations that must each be refused."""
import math
from statistics import median

SCN = {"A1": 3.597444096, "D128": 3.834343424, "D32": 2.937204736}
BW = 6000.0
ISSUER_NS, HOP_NS = 50_000, 500_000


def bill_cents(H, G):
    return 770379 + 36708 * H + 30108 * G


def band(b):
    """A band record: completeness from unique keys against the registered denominator, pass recomputed from cells,
    the one-down judge count present, 6 GB/s and the registered input."""
    cs = b["_cells"]
    st = b["static"]
    H, G, scn = st["H"], st["G"], st["scn"]
    states = [None] + sorted({0, 10, 23, st["worst_loss"]})
    need = 2 * len(states) * 41 * 5 * 2
    keys = {(c["view"], c["lost"], round(c["tick"], 4), c["seed"], c["active"]) for c in cs}
    if len(keys) != len(cs):
        return False, "duplicate cell keys"
    if b["required"] != need:
        return False, f"required {b['required']} != {need}"
    if any(c["active"] not in (G, G - 1) or not isinstance(c["active"], int) for c in cs):
        return False, "active judge field"
    if {c["active"] for c in cs} != {G, G - 1} and len(cs) == need:
        return False, "judge states"
    if any(c["seed"] not in (49201, 49202, 49203, 49204, 49205) for c in cs):
        return False, "confirmation seeds"
    complete = len(cs) == need
    passed = complete and all(c["passes_e76"] for c in cs)
    if b["pass_all"] != passed or b["complete"] != complete:
        return False, "pass or completeness flag disagrees with the cells"
    if abs(st.get("f_MB", SCN[scn]) - SCN[scn]) > 0 or b.get("bw_MBps", BW) != BW:
        return False, "input or bandwidth"
    if st["bill_cents"] != bill_cents(H, G):
        return False, "bill"
    return True, "ok"


def panel_row(x, arms_expected):
    """Paired M row: per-seed ratios recomputed; paced arms must show admission wait; F none; work identical."""
    if sorted(x["arms"]) != sorted(arms_expected):
        return False, "arms"
    for a in x["arms"]:
        if len(x[a]["p99_s"]) != 5:
            return False, "seed count"
        if a in ("S", "K", "T", "O") and min(x[a]["admit_p99_ms"]) <= 0:
            return False, f"{a} has no admission wait (latency measured from the grant?)"
        if a == "F" and max(x[a]["admit_p99_ms"]) != 0:
            return False, "F waited"
        if a != "F":
            r = median([p / q for p, q in zip(x[a]["p99_s"], x["F"]["p99_s"])])
            if abs(r - x[a]["vs_F"]["median"]) > 1e-12:
                return False, f"{a}/F ratio not from the per-seed values"
    if x["work_mismatches"] != 0:
        return False, "work differs across arms"
    return True, "ok"


def work_equal(cells):
    """Executed disk and CPU per host identical across arms of the same seed (relative 1e-8)."""
    F = {c["seed"]: c["work"] for c in cells if c["arm"] == "F"}
    for c in cells:
        w, f = c["work"], F[c["seed"]]
        for k in ("io_busy", "cpu_busy"):
            if any(abs(a - b) > 1e-8 * max(1.0, abs(b)) for a, b in zip(w[k], f[k])):
                return False, f"{k} differs for {c['arm']} seed {c['seed']}"
    return True, "ok"


def work_formula(cell, n, f, r=0.9843580491, z=0.0033273695320745866):
    """Executed disk MB (busy x bandwidth) against 953 f + 40 r + 160 z per parent."""
    want = n * (953 * f + 40 * r + 160 * z)
    got = cell["work"]["disk_MB_executed"]
    return (abs(got - want) <= 1e-8 * want, f"{got} vs {want}")


def parents(cell, n_expected):
    return (cell["parents"] == n_expected, f"{cell['parents']} vs {n_expected}")


def constants(summary_consts):
    ok = summary_consts.get("issuer_ns") == ISSUER_NS and summary_consts.get("hop_ns") == HOP_NS and summary_consts.get("bw_MBps") == BW
    return ok, str(summary_consts)


def plan(p, pair_ns, adjacent_ns):
    return (p["pair_ns"] == pair_ns and p["adjacent_ns"] == adjacent_ns and 2 * p["adjacent_ns"] <= p["pair_ns"], f"{p['pair_ns']} {p['adjacent_ns']}")


def kinds(rec):
    """Every capacity record says simulated; only E77 records may say measured, and only for the local fixture."""
    for k, v in rec.items():
        if v == "measured" and not k.startswith("e77"):
            return False, f"{k} labeled measured"
    return True, "ok"


def milestone75(row):
    """A 75 q/s milestone claim needs the row's own bill < 2,850,000 cents."""
    return (bill_cents(row["H"], row["G"]) < 2_850_000 if row.get("claims_milestone") else True, str(row))


def stability(rate, pair_ns, adjacent_ns, arm):
    sp = -(-pair_ns // 2) if arm == "S" else max(-(-pair_ns // 2), adjacent_ns)
    return rate * sp < 1e9


def cost_per_million(usd, q):
    return usd * 1e6 / (30 * 86400 * q)


def scored_count(n):
    return n - n // 10, n - math.ceil(.99 * (n - n // 10))
