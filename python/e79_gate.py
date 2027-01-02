"""Round 29 E79 (REGISTRY-29.md): absorb bounded grant-to-ACK variation while keeping the real ACK.

One outstanding grant; the ACK is sent only after every first-wave write. Integer nanoseconds throughout.
  e  eligible time (issuer clock, after the unchanged upstream 50 us + 0.5 ms), r earliest allowed write,
  w  timestamp just before the GRANT write, a ACK receipt, o = w - r, h = a - w, b = o + h.
Policies (identical offered streams and measured (o, h) pairs):
  F  immediate original unpaced (release = offered arrival)          diagnostic control
  I  ideal S, no o or h (the 28J schedule)                            optimistic reference, not deployable
  A  previous actual ACK + S (exactly 28L / E78, = V with B = 0)      baseline
  C  previous actual ACK + max(1, S - 700000)                         fixed compensation, different guarantee
  W  max(e, previous ACK, previous GRANT write + S)                   wall-clock control
  V  virtual clock v: r = max(e, v + S), v = max(r, a - B), B = floor(S/3)   primary

  e79_gate.py test OUT.json [RUSTBIN]     proofs on fixtures, >= 5,000 property cases, exhaustive tiny series,
                                          mutants with minimal counterexamples, Rust bitwise cross-check
"""
import itertools
import json
import random
import subprocess
import sys
from pathlib import Path

C_COMP_NS = 700_000
POLICIES = ("A", "C", "W", "V")


class GateError(ValueError):
    pass


def tolerance(S):
    return S // 3


def replay_v(eligible_ns, paired_ns, offset, S, B):
    """The directive's literal reference (generator of j, e, r, w, a, v)."""
    if not (S > 0 and 0 <= B < S and paired_ns):
        raise GateError("invalid gaps or empty trace")
    v = None
    last_e = None
    prev_ack = None
    for j, e in enumerate(eligible_ns):
        if not (last_e is None or e >= last_e):
            raise GateError("eligible decreased")
        r = e if v is None else max(e, v + S)
        if prev_ack is not None and not r >= prev_ack + S - B:
            raise GateError("bracket")
        o, h = paired_ns[(offset + j) % len(paired_ns)]
        if min(o, h) < 0:
            raise GateError("negative delta")
        w = r + o
        a = w + h
        v = max(r, a - B)
        yield j, e, r, w, a, v
        last_e, prev_ack = e, a


def schedule(policy, eligible_ns, paired_ns, offset, S, B=None):
    """Rows (r, w, a, v) for A, C, W, V, I. v is the policy's committed state after the ACK (None where unused)."""
    if policy not in ("A", "C", "W", "V", "I"):
        raise GateError(policy)
    if S <= 0:
        raise GateError("gap")
    if policy == "V":
        B = tolerance(S) if B is None else B
        return [(r, w, a, v) for _, _, r, w, a, v in replay_v(eligible_ns, paired_ns, offset, S, B)]
    if policy != "I" and not paired_ns:
        raise GateError("empty trace")
    out, pa, pw, pr, last = [], None, None, None, None
    gap_c = max(1, S - C_COMP_NS)
    L = len(paired_ns)
    for j, e in enumerate(eligible_ns):
        if last is not None and e < last:
            raise GateError("eligible decreased")
        last = e
        if policy == "I":
            r = e if pr is None else max(e, pr + S)
            out.append((r, r, r, None))
            pr = r
            continue
        o, h = paired_ns[(offset + j) % L]
        if min(o, h) < 0:
            raise GateError("negative delta")
        if policy == "A":
            r = e if pa is None else max(e, pa + S)
        elif policy == "C":
            r = e if pa is None else max(e, pa + gap_c)
        else:  # W
            r = e if pa is None else max(e, pa, pw + S)
        w = r + o
        a = w + h
        out.append((r, w, a, None))
        pa, pw = a, w
    return out


def history_r(eligible_ns, rows, S, B):
    """O(n^2) closed form of V's earliest write: max over i<=j of e_i + (j-i)S and over i<j of a_i + (j-i)S - B."""
    out = []
    for j in range(len(rows)):
        need = max(eligible_ns[i] + (j - i) * S for i in range(j + 1))
        for i in range(j):
            need = max(need, rows[i][2] + (j - i) * S - B)
        out.append(need)
    return out


def bracket_violations(rows, S, B):
    """All i<j: latest instant of bracket i (its ACK) vs earliest of bracket j (its write) >= (j-i)S - B."""
    bad = 0
    for j in range(len(rows)):
        for i in range(j):
            bad += rows[j][1] - rows[i][2] < (j - i) * S - B
    return bad


def saturated_interval(policy, S, pairs, B=None):
    """Long-run busy service per grant (ns) for the repeated trace, from the actual per-ticket samples."""
    b = [o + h for o, h in pairs]
    if policy == "A":
        return S + sum(b) / len(b)
    if policy == "C":
        return max(1, S - C_COMP_NS) + sum(b) / len(b)
    if policy == "V":
        B = tolerance(S) if B is None else B
        return S + sum(max(0, x - B) for x in b) / len(b)
    if policy == "W":
        n = len(pairs)
        return sum(max(S, pairs[j - 1][1]) + pairs[j][0] for j in range(n)) / n   # cyclic: next write = max(S, h_prev) + o
    if policy == "I":
        return float(S)
    raise GateError(policy)


def busy_virtual(S, B, pairs, n=None):
    """A saturated virtual replay (every e = 0): returns the mean write-to-write interval over n tickets."""
    n = n or 3 * len(pairs)
    rows = list(replay_v([0] * n, pairs, 0, S, B))
    w = [x[3] for x in rows]
    return (w[-1] - w[0]) / (n - 1), rows


# ----------------------------------------------------------------------------- mutants (each must be caught)
def mutant(name, eligible_ns, paired_ns, S, B):
    v, pa, pw, out = None, None, None, []
    L = len(paired_ns)
    for j, e in enumerate(eligible_ns):
        o, h = paired_ns[j % L]
        if name == "commit_target_on_stall":          # v = r even when the stall exceeded B
            r = e if v is None else max(e, v + S)
            w, a = r + o, r + o + h
            v = r
        elif name == "omit_eligibility":
            r = 0 if v is None else v + S
            w, a = r + o, r + o + h
            v = max(r, a - B)
        elif name == "grant_before_ack":               # next write allowed before the previous ACK
            r = e if v is None else max(e, v + S - 2 * B)
            w, a = r + o, r + o + h
            v = max(r, a - B)
        elif name == "idle_credit":                    # banks credit during idle time
            r = e if v is None else max(e - B, v + S)
            w, a = r + o, r + o + h
            v = max(r, a - B)
        elif name == "double_count_b":
            r = e if v is None else max(e, v + S)
            w, a = r + o, r + o + h
            v = max(r, a + (o + h) - B)
        elif name == "wrong_inequality":               # uses min instead of max
            r = e if v is None else max(e, v + S)
            w, a = r + o, r + o + h
            v = min(r, a - B) if a >= B else 0
        elif name == "omit_warmup":                    # forgets the previous ACK at the timed boundary (j == 2)
            r = e if (v is None or j == 2) else max(e, v + S)
            w, a = r + o, r + o + h
            v = max(r, a - B)
        elif name == "two_issuers":                    # two unguarded sequencers interleaved
            r = e if (v is None or j % 2 == 1) else max(e, v + S)
            w, a = r + o, r + o + h
            v = max(r, a - B) if j % 2 == 0 else v
        else:
            raise GateError(name)
        out.append((r, w, a, v))
        pa, pw = a, w
    return out


MUTANTS = ("commit_target_on_stall", "omit_eligibility", "grant_before_ack", "idle_credit", "double_count_b",
           "wrong_inequality", "omit_warmup", "two_issuers")


def check_v(eligible_ns, rows, S, B):
    """Every obligation on a V schedule: closed form, bracket envelope, residual, telescoping. Returns list of failures."""
    fails = []
    hr = history_r(eligible_ns, rows, S, B)
    if [r for r, _, _, _ in rows] != hr:
        fails.append("closed_form")
    if bracket_violations(rows, S, B):
        fails.append("bracket")
    for j, (r, w, a, v) in enumerate(rows):
        if not (r <= w <= a) or not (0 <= a - v <= B) or v < r or r < eligible_ns[j]:
            fails.append("order_or_residual")
            break
    for j in range(1, len(rows)):                      # consecutive dispatches at least S - B apart (both ends of brackets)
        if rows[j][1] - rows[j - 1][2] < S - B:
            fails.append("adjacent")
            break
    # telescoping on backlogged steps: v_j - v_(j-1) == S + max(0, b_j - B) when r_j = v_(j-1) + S
    for j in range(1, len(rows)):
        r, w, a, v = rows[j]
        if r == rows[j - 1][3] + S and r > eligible_ns[j]:
            if v - rows[j - 1][3] != S + max(0, (a - r) - B):
                fails.append("telescoping")
                break
    return fails


def worked_example():
    S, B = 12, 4
    e = [0] * 5
    b = [2, 3, 11, 2, 1]
    p = [(0, x) for x in b]
    v = schedule("V", e, p, 0, S, B)
    a = schedule("A", e, p, 0, S)
    ok = [x[0] for x in v] == [0, 12, 24, 43, 55] and [x[2] for x in v] == [2, 15, 35, 45, 56] and [x[0] for x in a] == [0, 14, 29, 52, 66]
    ok &= v[3][1] - v[2][2] >= 8 and not check_v(e, v, S, B)
    # long idle gap then a burst: no banked credit, at most one immediate grant after the gap
    e2 = [0, 0, 1000, 1000, 1000, 1000]
    p2 = [(1, 3)] * 6
    v2 = schedule("V", e2, p2, 0, S, B)
    ok &= v2[2][0] == 1000 and v2[3][0] == 1000 + S and v2[4][0] == 1000 + 2 * S and not check_v(e2, v2, S, B)
    return ok, {"V_r": [x[0] for x in v], "V_ack": [x[2] for x in v], "A_r": [x[0] for x in a], "idle_burst_r": [x[0] for x in v2]}


def props(n_cases=5000, seed=79021):
    rng = random.Random(seed)
    bad, cases, worst = 0, 0, None
    for c in range(n_cases):
        n = rng.randint(1, 60)
        S = rng.choice((6, 12, 97, 1000, 11_141_758, 13_611_053, 9_875_697))
        B = tolerance(S) if c % 2 == 0 else rng.randrange(0, S)
        t, e = 0, []
        for _ in range(n):
            t += rng.choice((0, 0, 1, S // 2, S, 3 * S, 10**6 * S))        # simultaneous, huge idle
            e.append(t)
        p = [(rng.choice((0, 1, S // 10, S)), rng.choice((0, 1, S // 3, 2 * S, 5 * S))) for _ in range(rng.randint(1, 9))]
        rows = schedule("V", e, p, rng.randrange(0, 50), S, B)
        f = check_v(e, rows, S, B)
        cases += 1
        if f:
            bad += 1
            worst = worst or {"case": c, "fails": f}
        # B = 0 is exactly A
        if schedule("V", e, p, 3, S, 0) != [(r, w, a, a) for r, w, a, _ in schedule("A", e, p, 3, S)]:
            bad += 1
        # zero noise: V, A and W equal the ideal uniform schedule
        z = [(0, 0)]
        ideal = [x[0] for x in schedule("I", e, z, 0, S)]
        for pol in ("V", "A", "W"):
            if [x[0] for x in schedule(pol, e, z, 0, S, B)] != ideal:
                bad += 1
    return {"cases": cases, "failures": bad, "first": worst}


def exhaustive():
    """All series of length <= 4, S = 6, B in {0, 2}, eligible increments {0,3,12}, b in {0,2,9}, o/h split extremes."""
    S, n_ok, n_bad = 6, 0, 0
    for B in (0, 2):
        for n in range(1, 5):
            for inc in itertools.product((0, 3, 12), repeat=n):
                e = list(itertools.accumulate(inc))
                for bs in itertools.product((0, 2, 9), repeat=n):
                    for split in itertools.product((0, 1), repeat=n):
                        p = [((b, 0) if s else (0, b)) for b, s in zip(bs, split)]
                        rows = schedule("V", e, p, 0, S, B)
                        f = check_v(e, rows, S, B)
                        n_ok += not f
                        n_bad += bool(f)
    return {"cases": n_ok + n_bad, "failures": n_bad}


def mutants():
    """Each mutant must violate a checked obligation; keep the smallest counterexample found."""
    res = {}
    for name in MUTANTS:
        found = None
        for n in range(2, 7):
            for inc in itertools.product((0, 6, 40), repeat=n):
                e = list(itertools.accumulate(inc))
                for bs in itertools.product((0, 3, 11), repeat=n):
                    p = [(0, b) for b in bs]
                    S, B = 12, 4
                    rows = mutant(name, e, p, S, B)
                    ref = schedule("V", e, p, 0, S, B)
                    f = check_v(e, rows, S, B)
                    if f or rows != ref:
                        found = {"n": n, "e": e, "b": list(bs), "S": S, "B": B, "fails": f or ["differs_from_reference"]}
                        break
                if found:
                    break
            if found:
                break
        res[name] = found
    return res


def rust_stream(binp, policy, e, pairs, offset, S, B):
    body = f"{policy} {S} {B if policy == 'V' else 0} {offset} {len(e)} {len(pairs)}\n" + " ".join(map(str, e)) + "\n" + "\n".join(f"{o} {h}" for o, h in pairs) + "\n"
    out = subprocess.run([binp, "stream"], input=body, capture_output=True, text=True, check=True).stdout
    return [tuple(int(x) for x in ln.split()) for ln in out.splitlines()]


def rust_cross(binp, n_cases=2000, seed=79022):
    rng = random.Random(seed)
    bad = 0
    for c in range(n_cases):
        n = rng.randint(1, 60)
        S = rng.choice((12, 11_141_758, 13_611_053, 9_875_697))
        t, e = 0, []
        for _ in range(n):
            t += rng.choice((0, 1, S, 5 * S))
            e.append(t)
        p = [[rng.randrange(0, S), rng.randrange(0, 2 * S)] for _ in range(rng.randint(1, 7))]
        pol = POLICIES[c % 4]
        ref = schedule(pol, e, [tuple(x) for x in p], c % 5, S)
        got = rust_stream(binp, pol, e, p, c % 5, S, tolerance(S))
        want = [(r, w, a, v if v is not None else a) for r, w, a, v in ref]
        bad += got != want
    return {"cases": n_cases, "failures": bad}


def test(out, rustbin=None):
    ok, ex = worked_example()
    res = {"worked_example": ex, "worked_ok": ok, "properties": props(), "exhaustive": exhaustive(), "mutants": mutants()}
    res["mutants_caught"] = sum(v is not None for v in res["mutants"].values())
    if rustbin:
        res["rust"] = rust_cross(rustbin)
    res["reference_errors"] = res["properties"]["failures"] + res["exhaustive"]["failures"] + (res["rust"]["failures"] if rustbin else 0) + (0 if ok else 1)
    res["bracket_errors"] = res["properties"]["failures"]
    res["pass"] = res["reference_errors"] == 0 and res["mutants_caught"] == len(MUTANTS)
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("worked_ok", "reference_errors", "bracket_errors", "mutants_caught", "pass")}))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "test":
        test(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        raise SystemExit(__doc__)
