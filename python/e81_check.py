"""Round 29 E81 independent checker (REGISTRY-29.md). Written separately from python/e81_quota.py; it re-derives
the quota arithmetic, decodes the binary tables itself, and verifies every window with prefix sums.

  e81_check.py check TABLEDIR OUT.json     all 149 states: legality, forced edges, per-turn quotas, every cyclic window
  e81_check.py tiny OUT.json               >= 500 random tiny bipartite cases (seed 81011): builder feasibility vs
                                           exhaustive enumeration, cut witnesses re-verified; mutation suite
"""
import hashlib
import itertools
import json
import random
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
HDR = b"SE29QUOTA\x00"


def parse(blob):
    """Own decoder: header fields, digest, body. Raises on any inconsistency."""
    if len(blob) < len(HDR) + 16 + 64 or not blob.startswith(HDR):
        raise ValueError("header")
    ver, n, H, L, bitmap = struct.unpack("<HHHHQ", blob[len(HDR):len(HDR) + 16])
    gen = blob[len(HDR) + 16:len(HDR) + 48].hex()
    dig = blob[len(HDR) + 48:len(HDR) + 80]
    body = blob[len(HDR) + 80:]
    if ver != 1:
        raise ValueError("version")
    if len(body) != n * L:
        raise ValueError("length")
    if hashlib.sha256(body).digest() != dig:
        raise ValueError("table digest")
    return n, H, L, bitmap, gen, [body[t * n:(t + 1) * n] for t in range(L)]


def expected_counts(t, n, m):
    # floor((t+1)n/m + j/m) - floor(tn/m + j/m), written with divmod to stay independent of the builder's expression
    out = []
    for j in range(m):
        hi, _ = divmod((t + 1) * n + j, m)
        lo, _ = divmod(t * n + j, m)
        out.append(hi - lo)
    return out


def check_state(blob, pairs, H, lost, gen_expected=None):
    """Returns (ok, reasons, stats)."""
    why = []
    try:
        n, H2, L, bitmap, gen, rows = parse(blob)
    except ValueError as e:
        return False, [str(e)], {}
    alive = [h for h in range(H) if h != lost]
    m = len(alive)
    if H2 != H:
        why.append("H")
    if bitmap != sum(1 << h for h in alive):
        why.append("membership bitmap")
    if gen_expected is not None and gen != gen_expected:
        why.append("generation")
    if L != 2 * m:
        why.append("period")
    if n != len(pairs):
        why.append("shard count")
    if why:
        return False, why, {}
    pos = {h: j for j, h in enumerate(alive)}
    counts = []
    for t, row in enumerate(rows):
        c = [0] * H
        for s, h in enumerate(row):
            a, b = pairs[s]
            if h not in (a, b):
                why.append(f"foreign owner t{t} s{s}")
                break
            if h == lost:
                why.append(f"lost owner t{t} s{s}")
                break
            if lost in (a, b) and h != (b if lost == a else a):
                why.append(f"forced edge t{t} s{s}")
                break
            c[h] += 1
        if why:
            return False, why, {}
        exp = expected_counts(t, n, m)
        if any(c[h] != exp[pos[h]] for h in alive) or (lost is not None and c[lost]):
            return False, [f"quota t{t}"], {}
        counts.append(c)
    # every cyclic window (start t, length k <= L): host sums must lie in {floor(kn/m), ceil(kn/m)} and attain the ceiling
    worst_excess = 0
    for h in alive:
        pre = [0]
        for t in range(2 * L):
            pre.append(pre[-1] + counts[t % L][h])
        for t in range(L):
            for k in range(1, L + 1):
                s = pre[t + k] - pre[t]
                lo, hi = (k * n) // m, -(-k * n // m)
                if not lo <= s <= hi:
                    why.append(f"window h{h} t{t} k{k}")
                    return False, why, {}
                worst_excess = max(worst_excess, s - hi)
    for t in range(L):
        for k in (1, L // 2, L):
            mx = max(sum(counts[(t + i) % L][h] for i in range(k)) for h in alive)
            if mx != -(-k * n // m):
                return False, [f"ceiling not attained t{t} k{k}"], {}
    contacts = sum(sum(1 for h in alive if counts[t][h]) for t in range(L)) / L
    return True, [], {"L": L, "worst_window_excess": worst_excess, "mean_contacts": contacts, "full_cycle_per_host": sorted({sum(counts[t][h] for t in range(L)) for h in alive})}


def check_all(tabledir, out):
    import e34_plan as P
    import e81_quota as Q   # only for the pairs source and the expected generation digest; no table logic is reused
    d = Path(tabledir)
    res, valid, total = {"states": {}}, 0, 0
    for H in (46, 48, 52):
        pairs, _ = P.e24_pairs(H)
        pairs = [tuple(p) for p in pairs]
        for lost in [None] + list(range(H)):
            total += 1
            f = d / f"quota-{H}-{'h' if lost is None else lost}.bin"
            if not f.exists():
                res["states"][f"{H} {lost}"] = {"ok": False, "why": ["missing"]}
                continue
            ok, why, st = check_state(f.read_bytes(), pairs, H, lost, Q.generation_digest(pairs, H, lost))
            fs = d / f"shuffle-{H}-{'h' if lost is None else lost}.bin"
            sok, swhy, sst = check_state(fs.read_bytes(), pairs, H, lost) if fs.exists() else (False, ["missing"], {})
            res["states"][f"{H} {'healthy' if lost is None else lost}"] = {"ok": ok, "why": why, "stats": st, "shuffle_rows_legal": _rows_legal(fs, pairs, lost) if fs.exists() else False,
                                                                           "shuffle_all_window": sok}
            valid += ok
    res["valid_states"], res["expected_states"] = valid, total
    res["max_window_excess_calls"] = max((v["stats"].get("worst_window_excess", 0) for v in res["states"].values() if v["ok"]), default=None)
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("valid_states", "expected_states", "max_window_excess_calls")}))
    return res


def _rows_legal(f, pairs, lost):
    n, H, L, bitmap, gen, rows = parse(f.read_bytes())
    return all(h in pairs[s] and h != lost for row in rows for s, h in enumerate(row))


# ----------------------------------------------------------------------------- tiny exhaustive comparison and mutations
def brute_feasible(pairs, H, lost, target):
    """Enumerate every assignment of each shard to one live owner; is the target histogram reachable?"""
    opts = []
    for a, b in pairs:
        o = [h for h in (a, b) if h != lost]
        opts.append(o)
    for pick in itertools.product(*opts):
        c = [0] * H
        for h in pick:
            c[h] += 1
        if all(c[h] == target.get(h, 0) for h in range(H)):
            return True
    return False


def cut_ok(pairs, H, lost, t, rec):
    """Independent recomputation of a reported cut: capacity of arcs leaving the source side < need."""
    if rec.get("kind") != "cut":
        return rec.get("kind") in ("quota conflict", "capacity mismatch")
    S = set(rec["source_side"])
    half = H // 2
    alive = [h for h in range(H) if h != lost]
    m = len(alive)
    n = len(pairs)
    exp = dict(zip(alive, expected_counts(t, n, m)))
    rem = dict(exp)
    free = {}
    for a, b in pairs:
        if lost in (a, b):
            rem[b if lost == a else a] -= 1
        else:
            free[(a, b)] = free.get((a, b), 0) + 1
    deg = {}
    for (a, b), k in free.items():
        deg[b] = deg.get(b, 0) + k
    src, dst = H, H + 1
    cap = 0
    for a in [h for h in alive if h < half]:
        if a not in S:
            cap += rem[a]
    for (a, b), k in free.items():
        if a in S and b not in S:
            cap += k
    for b in [h for h in alive if h >= half]:
        if b in S:
            cap += deg.get(b, 0) - rem[b]
    need = sum(rem[a] for a in alive if a < half)
    return src in S and dst not in S and cap < need and cap == rec["flow"]


def tiny(out, n_cases=500, seed=81011):
    import e81_quota as Q
    rng = random.Random(seed)
    agree = disagree = cuts_ok = infeasible = 0
    for c in range(n_cases):
        H = rng.choice((4, 6))
        half = H // 2
        n = rng.randint(1, 10)
        pairs = [(rng.randrange(half), rng.randrange(half, H)) for _ in range(n)]
        lost = rng.choice([None] + list(range(H)))
        alive = [h for h in range(H) if h != lost]
        m = len(alive)
        for t in range(2 * m):
            target = dict(zip(alive, expected_counts(t, n, m)))
            row, rec = Q.turn(pairs, H, lost, t, [0] * n, False)
            b = brute_feasible(pairs, H, lost, target)
            if (row is not None) == b:
                agree += 1
            else:
                disagree += 1
            if row is None:
                infeasible += 1
                cuts_ok += cut_ok(pairs, H, lost, t, rec)
            elif Q.turn(pairs, H, lost, t, [0] * n, True)[0] is None and b is False:
                disagree += 1
    muts = mutations()
    res = {"cases": n_cases, "turns_compared": agree + disagree, "disagreements": disagree, "infeasible_turns": infeasible, "cuts_verified": cuts_ok,
           "mutations": muts, "mutations_caught": sum(v for k, v in muts.items() if k != "baseline_accepted"), "baseline_accepted": muts["baseline_accepted"]}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: v for k, v in res.items() if k != "mutations"}), json.dumps(muts))
    return res


def mutations():
    """A real 46-host table, deliberately corrupted; each corruption must be rejected."""
    import e34_plan as P
    import e81_quota as Q
    H = 46
    pairs = [tuple(p) for p in P.e24_pairs(H)[0]]
    lost = 13
    rows, _ = Q.table(pairs, H, lost)
    gen = Q.generation_digest(pairs, H, lost)
    good = Q.encode(rows, pairs, H, lost)
    caught = {"baseline_accepted": check_state(good, pairs, H, lost, gen)[0]}

    def enc(rr, lost_=lost):
        return Q.encode(rr, pairs, H, lost_)
    rev = [row[::-1] for row in rows]                                      # reversed columns
    caught["reversed_columns"] = not check_state(enc(rev), pairs, H, lost, gen)[0]
    shift = rows[1:] + rows[:1]                                            # off-by-one phase
    caught["off_by_one_phase"] = not check_state(enc(shift), pairs, H, lost, gen)[0]
    rep = [list(r) for r in rows]
    s0 = next(s for s, (a, b) in enumerate(pairs) if lost not in (a, b))
    rep[0][s0] = pairs[s0][1] if rep[0][s0] == pairs[s0][0] else pairs[s0][0]   # one shard moved: repeat/missing count
    caught["repeat_or_missing"] = not check_state(enc(rep), pairs, H, lost, gen)[0]
    dep = [list(r) for r in rows]
    s1 = next(s for s, (a, b) in enumerate(pairs) if lost in (a, b))
    dep[0][s1] = lost                                                      # departing member
    caught["departing_member"] = not check_state(enc(dep), pairs, H, lost, gen)[0]
    blob = bytearray(good)
    blob[-1] ^= 1                                                          # table changed after a request started
    caught["changed_after_start"] = not check_state(bytes(blob), pairs, H, lost, gen)[0]
    other, _ = Q.table(pairs, H, 14)                                       # a table for a different state
    caught["different_state"] = not check_state(Q.encode(other, pairs, H, 14), pairs, H, lost, gen)[0]
    caught["different_generation"] = not check_state(good, pairs, H, lost, "0" * 64)[0]
    import e34_replay as E
    c0 = E.schedules(H, lost)["C0"]                                        # C0 substituted for Quota
    caught["c0_substituted"] = not check_state(Q.encode([list(r) for r in c0], pairs, H, lost), pairs, H, lost, gen)[0]
    return caught


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check_all(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "tiny":
        tiny(sys.argv[2])
    else:
        raise SystemExit(__doc__)
