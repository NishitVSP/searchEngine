"""28H E72 (REGISTRY-28H.md): an all-interval lower bound for late fan-out requests.

For every contiguous interval [i, j] of chronologically indexed parents and every host h, the on-time parents of the
interval must receive their work at h inside [begin_i, finish_j]; with clipping level a, each late parent removes at
most a of the clipped demand sum min(w, a). The bound sums, over disjoint parent-index intervals, the largest
max_h max_a ceil((clipped demand - capacity) / a); the prefix recurrence below computes it in O(N x sum of levels).
Only the bound is exact; nothing here schedules the hosts or solves minimum-late-jobs across them.

  e72_bound.py panel OUT.json [BIN]       the registered states (WSL, numpy; BIN = the release Rust kernel)
  e72_bound.py state ... (library use from e71_grid / e73)

Integer bytes; capacity coordinates begin = floor(B t), finish = ceil(B (t + 1)) at B = 6e9 bytes/s.
"""
import json
import math
import os
import struct
import subprocess
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
N_SHARDS = 953
B_BYTES = 6_000_000_000
R_BYTES = Fr("0.9843580491") * 10**6
Z_BYTES = Fr("0.0033273695320745866") * 10**6
SEEDS = (49101, 49102, 49103, 49104, 49105)
WIDTHS = (1, 2, 4, 10, 20, 40, 60)


# ----------------------------------------------------------------------------- core (pure Python, reference)
def levels_of(w, H):
    return [sorted({row[h] for row in w if row[h] > 0}) for h in range(H)]


def fast(begin, finish, w, mutant=None):
    """Prefix recurrence. w: N rows of H non-negative ints. Returns (D[N], chain, levels).
    mutant: None | 'current' | 'order' | 'toplevel' (only the largest level) | 'floor' | 'sum_hosts' (test use only)."""
    n = len(w)
    H = len(w[0]) if n else 0
    lv = levels_of(w, H)
    if mutant == "toplevel":
        lv = [l[-1:] for l in lv]
    pairs = [(h, a) for h in range(H) for a in lv[h]]
    P = [0] * len(pairs)
    S = [None] * len(pairs)
    arg = [0] * len(pairs)
    D = [0] * (n + 1)
    par = [None] * (n + 1)
    for j in range(1, n + 1):
        row = w[j - 1]
        best, chosen = D[j - 1], None
        tot = 0
        for p, (h, a) in enumerate(pairs):
            if mutant != "order":
                dd = best if mutant == "current" else D[j - 1]       # 'current': reuses the D[j] being built
                st = a * dd - P[p] + begin[j - 1]
                if S[p] is None or st > S[p]:
                    S[p], arg[p] = st, j
            P[p] += min(row[h], a)
            if mutant == "order":                                     # 'order': start updated after adding w_jh
                st = a * D[j - 1] - P[p] + begin[j - 1]
                if S[p] is None or st > S[p]:
                    S[p], arg[p] = st, j
            x = P[p] - finish[j - 1] + S[p]
            if x <= 0:
                continue
            k = x // a if mutant == "floor" else 1 + (x - 1) // a
            if mutant == "sum_hosts":
                tot += k - D[arg[p] - 1]
                continue
            if k > best:
                best, chosen = k, (arg[p], j, h, a)
        if mutant == "sum_hosts" and tot > 0:
            best = max(best, D[j - 1] + tot)
        D[j], par[j] = best, chosen
    chain, j = [], n
    while j > 0:
        if par[j] is None:
            j -= 1
        else:
            i, jj, h, a = par[j]
            chain.append([i, jj, h, a, D[jj] - D[i - 1]])
            j = i - 1
    return D[n], chain[::-1], lv


def removals(ws, cap):
    """Fewest largest jobs whose removal leaves sum <= cap (direct)."""
    need = sum(ws) - cap
    if need <= 0:
        return 0
    paid = 0
    for i, x in enumerate(sorted(ws, reverse=True), 1):
        paid += x
        if paid >= need:
            return i
    raise AssertionError("cap below zero")


def oracle(begin, finish, w):
    """Quadratic all-interval DP with direct removal counts (independent of clipping)."""
    n = len(w)
    H = len(w[0]) if n else 0
    D = [0] * (n + 1)
    for j in range(1, n + 1):
        best = D[j - 1]
        for i in range(1, j + 1):
            cap = finish[j - 1] - begin[i - 1]
            L = max((removals([w[k][h] for k in range(i - 1, j)], cap) for h in range(H)), default=0)
            best = max(best, D[i - 1] + L)
        D[j] = best
    return D[n]


def verify_chain(begin, finish, w, chain, total):
    """Independent witness check: each window's gain equals its direct removal count at its host, indices disjoint."""
    last = 0
    s = 0
    for i, j, h, a, g in chain:
        if not (last < i <= j <= len(w)):
            return False, "overlap or order"
        cap = finish[j - 1] - begin[i - 1]
        if removals([w[k][h] for k in range(i - 1, j)], cap) != g or g <= 0:
            return False, f"gain {i} {j} {h}"
        s += g
        last = j
    return (s == total), ("ok" if s == total else "total")


# ----------------------------------------------------------------------------- numpy recurrence (second implementation)
def fast_np(begin, finish, turn, K, lut):
    """Same recurrence vectorized over (host, level) pairs; w[j, h] = lut[h, turn[j], K[j, h]]. Returns D, chain, levels."""
    import numpy as np
    n, H = K.shape
    W = lut[np.arange(H)[None, :], turn[:, None], K]                  # N x H int64
    lv = [np.unique(W[:, h][W[:, h] > 0]) for h in range(H)]
    hs = np.concatenate([np.full(len(l), h) for h, l in enumerate(lv)]).astype(np.int64)
    A = np.concatenate(lv).astype(np.int64)
    P = np.zeros(len(A), np.int64)
    S = np.full(len(A), np.iinfo(np.int64).min // 4, np.int64)
    arg = np.zeros(len(A), np.int64)
    D = np.zeros(n + 1, np.int64)
    par = [None] * (n + 1)
    for j in range(1, n + 1):
        st = A * D[j - 1] - P + int(begin[j - 1])
        up = st > S
        S = np.where(up, st, S)
        arg = np.where(up, j, arg)
        P = P + np.minimum(W[j - 1, hs], A)
        x = P - int(finish[j - 1]) + S
        k = np.where(x > 0, 1 + (x - 1) // A, 0)
        m = int(k.max()) if len(k) else 0
        if m > D[j - 1]:
            p = int(np.flatnonzero(k == m)[0])                         # first (smallest host, then level)
            D[j], par[j] = m, (int(arg[p]), j, int(hs[p]), int(A[p]))
        else:
            D[j] = D[j - 1]
    chain, j = [], n
    while j > 0:
        if par[j] is None:
            j -= 1
        else:
            i, jj, h, a = par[j]
            chain.append([i, jj, h, a, int(D[jj] - D[i - 1])])
            j = i - 1
    return int(D[n]), chain[::-1], [len(l) for l in lv]


# ----------------------------------------------------------------------------- matched selected-width E56 (integer)
def e56_matched(t, W, binw2=1):
    """E56's half-second-bin windows (widths WIDTHS) on integer work W (N x H) and the same population; capacity
    B (w / 2 + 1). Returns (bound, windows_overloaded)."""
    import numpy as np
    nb = 3600
    bins = np.floor(np.asarray(t) * 2).astype(np.int64)
    bins = np.minimum(bins, nb - 1)
    if np.any(np.diff(bins) < 0):
        raise ValueError("times not sorted")
    start = np.searchsorted(bins, np.arange(nb + 1))
    pre = np.vstack([np.zeros(W.shape[1], np.int64), np.cumsum(W, 0, dtype=np.int64)])
    end = [[] for _ in range(nb + 1)]
    nwin = 0
    for w in WIDTHS:
        cap = B_BYTES * w // 2 + B_BYTES
        for a in range(0, nb - w + 1):
            b = a + w
            i0, i1 = start[a], start[b]
            if i1 <= i0:
                continue
            need = pre[i1] - pre[i0] - cap
            hosts = np.flatnonzero(need > 0)
            if not len(hosts):
                continue
            best = 0
            for h in hosts:
                v = np.sort(W[i0:i1, h])[::-1]
                c = np.cumsum(v)
                best = max(best, int(np.searchsorted(c, need[h]) + 1))
            end[b].append((a, best))
            nwin += 1
    D = [0] * (nb + 1)
    for b in range(1, nb + 1):
        D[b] = max([D[b - 1]] + [D[a] + v for a, v in end[b]])
    return D[nb], nwin


# ----------------------------------------------------------------------------- real states
def quantize(q_rate, H, lost, seed, f_mb, first_only=False):
    """Full stream at miss rate q_rate; returns dict with times, begin, finish, turn, K (repairs per host), lut, cut."""
    import numpy as np
    import e31_replay as ER
    import e34_replay as E
    import e49_capacity as C
    import e56_disk as D56
    import queue25a as QA
    T = D56.traces()
    arr = list(QA.at_rate(QA.master(seed), q_rate, len(T["policy_ms"])))
    t = np.array([a for a, _ in arr])
    n = len(t)
    plan = E.schedules(H, lost)["C0"]
    L = len(plan)
    pa = np.array(plan, dtype=np.int64)                               # L x 953 owners
    cnt = np.zeros((L, H), np.int64)
    for k in range(L):
        np.add.at(cnt[k], pa[k], 1)
    pl = C.placement(H)
    ev = [0] * H
    for s_, a, b, u, v in pl:
        ev[v if u == lost else u] += 1
    rids = np.array(ER.repairs(seed, n, N_SHARDS, 40), dtype=np.int64)
    turn = (np.arange(n) % L).astype(np.int64)
    own = pa[turn[:, None], rids]                                     # n x 40
    K = np.zeros((n, H), np.int64)
    np.add.at(K, (np.repeat(np.arange(n), 40), own.ravel()), 1)
    if lost is not None and (K[:, lost].any() or cnt[:, lost].any() or ev[lost]):
        raise ValueError("work on a lost owner")
    f_b = Fr(f_mb) * 10**6
    Kmax = int(K.max())
    lut = np.zeros((H, L, Kmax + 1), np.int64)
    for h in range(H):
        e_h = Fr(160, N_SHARDS) * Z_BYTES * ev[h]
        for tr in range(L):
            for kk in range(Kmax + 1):
                x = cnt[tr, h] * f_b + (0 if first_only else kk * R_BYTES + e_h)
                lut[h, tr, kk] = math.floor(x)
    if first_only:
        K = np.zeros_like(K)
    begin = np.array([math.floor(Fr(x) * B_BYTES) for x in t.tolist()], np.int64)
    finish = np.array([math.ceil((Fr(x) + 1) * B_BYTES) for x in t.tolist()], np.int64)
    return {"t": t, "begin": begin, "finish": finish, "turn": turn, "K": K, "lut": lut, "cut": n // 10, "n": n,
            "ev_counts": ev, "first_counts": cnt.tolist(), "rids_head": rids[:3].tolist()}


def fnv(b):
    """Position-weighted byte sum, as the Rust kernel computes it."""
    import numpy as np
    a = np.frombuffer(b, np.uint8).astype(np.int64)
    return int((a * (np.arange(len(a)) % 251 + 1)).sum()) % 2**64


def write_bin(path, begin, finish, turn, K, lut):
    import numpy as np
    n, H = K.shape
    Tn, Kn = lut.shape[1], lut.shape[2]
    if K.max(initial=0) > 255 or Tn > 65535:
        raise ValueError("format limits")
    hdr = b"E72B" + struct.pack("<IQIII", 1, n, H, Tn, Kn)
    body = (lut.astype("<u8").tobytes() + np.asarray(begin, "<i8").tobytes() + np.asarray(finish, "<i8").tobytes()
            + np.asarray(turn, "<u2").tobytes() + K.astype("u1").tobytes())
    Path(path).write_bytes(hdr + body)
    import hashlib
    return hashlib.sha256(hdr + body).hexdigest()


def run_rust(binpath, path):
    t0 = time.time()
    out = subprocess.run([binpath, path], check=True, capture_output=True, text=True).stdout
    r = json.loads(out)
    r["wall_s"] = time.time() - t0
    return r


def rows_of(begin, finish, turn, K, lut):
    import numpy as np
    H = K.shape[1]
    W = lut[np.arange(H)[None, :], turn[:, None], K]
    return W


def evaluate(qz, binpath, scratch, label, population="suffix", check_np=False, matched=True):
    """One state: E72 (Rust), witness check, matched integer E56 on the same work and population."""
    import numpy as np
    lo = qz["cut"] if population == "suffix" else 0
    sl = slice(lo, qz["n"])
    begin, finish, turn, K = qz["begin"][sl], qz["finish"][sl], qz["turn"][sl], qz["K"][sl]
    N = len(begin)
    allowed = N - (99 * N + 99) // 100                                 # N - ceil(99 N / 100)
    path = Path(scratch) / f"e72-{os.getpid()}.bin"
    sha = write_bin(path, begin, finish, turn, K, qz["lut"])
    t0 = time.time()
    r = run_rust(binpath, str(path))
    W = rows_of(begin, finish, turn, K, qz["lut"])
    ok, why = verify_chain_np(begin, finish, W, r["chain"], r["D"])
    res = {"label": label, "population": population, "N": N, "allowed": allowed, "e72": r["D"], "excludes": r["D"] > allowed,
           "witnesses": len(r["chain"]), "witness_ok": ok, "witness_note": why, "max_levels": r["max_levels"],
           "sum_levels": r["sum_levels"], "kernel_ms": r["kernel_ms"], "input_sha256": sha, "checksum_ok": r["fnv"] == fnv(path.read_bytes())}
    ts = qz["t"][sl]
    res["longest_s"] = max((float(ts[j - 1] - ts[i - 1]) for i, j, *_ in r["chain"]), default=0.0)
    res["longest_parents"] = max((j - i + 1 for i, j, *_ in r["chain"]), default=0)
    if check_np:
        d2, ch2, lv2 = fast_np(begin, finish, turn, K, qz["lut"])
        res["numpy_equal"] = (d2 == r["D"] and ch2 == r["chain"])
    if matched:
        t1 = time.time()
        res["e56_matched"], res["e56_windows"] = e56_matched(ts, W)
        res["e56_ms"] = (time.time() - t1) * 1e3
        res["dominates"] = r["D"] >= res["e56_matched"]
        res["gain"] = r["D"] - res["e56_matched"]
        res["new_exclusion"] = res["e56_matched"] <= allowed < r["D"]
    path.unlink()
    res["state_s"] = time.time() - t0
    return res


def verify_chain_np(begin, finish, W, chain, total):
    import numpy as np
    last, s = 0, 0
    for i, j, h, a, g in chain:
        if not (last < i <= j <= len(W)):
            return False, "overlap or order"
        need = int(W[i - 1:j, h].sum()) - (int(finish[j - 1]) - int(begin[i - 1]))
        v = np.sort(W[i - 1:j, h])[::-1]
        c = np.cumsum(v)
        ell = 0 if need <= 0 else int(np.searchsorted(c, need) + 1)
        if ell != g or g <= 0:
            return False, f"gain {i} {j} {h} {ell} {g}"
        s += g
        last = j
    return s == total, "ok" if s == total else "total"


def aggregate(qz, binpath, scratch, lost, population="suffix"):
    """Secondary: one virtual resource with the per-parent sum over live hosts at rate (live hosts) x B."""
    import numpy as np
    lo = qz["cut"] if population == "suffix" else 0
    sl = slice(lo, qz["n"])
    W = rows_of(qz["begin"][sl], qz["finish"][sl], qz["turn"][sl], qz["K"][sl], qz["lut"])
    live = W.shape[1] - (0 if lost is None else 1)
    tot = W.sum(1)
    vals, inv = np.unique(tot, return_inverse=True)
    t = qz["t"][sl]
    Bv = B_BYTES * live
    begin = np.array([math.floor(Fr(x) * Bv) for x in t.tolist()], np.int64)
    finish = np.array([math.ceil((Fr(x) + 1) * Bv) for x in t.tolist()], np.int64)
    lut = vals.reshape(1, len(vals), 1).astype(np.int64)
    path = Path(scratch) / f"e72a-{os.getpid()}.bin"
    write_bin(path, begin, finish, inv.astype(np.int64), np.zeros((len(t), 1), np.int64), lut)
    r = run_rust(binpath, str(path))
    path.unlink()
    N = len(t)
    return {"e72_aggregate": r["D"], "allowed": N - (99 * N + 99) // 100, "levels": int(len(vals))}


def state(q, H, lost, seed, f_mb, upper, binpath, scratch, label, variants=("suffix", "all"), first_only=True, agg=False, archived=True):
    lam = round(2 * q * .6 + (1 if upper else 0), 4)
    t0 = time.time()
    qz = quantize(lam, H, lost, seed, f_mb)
    out = {"q": q, "H": H, "lost": lost, "seed": seed, "lambda": lam, "f_MB": f_mb, "n": qz["n"], "cut": qz["cut"],
           "quantize_s": time.time() - t0}
    for pop in variants:
        out[pop] = evaluate(qz, binpath, scratch, label, pop, check_np=label.startswith("primary |") and pop == "suffix")
    if first_only:
        q1 = quantize(lam, H, lost, seed, f_mb, first_only=True)
        out["first_only_suffix"] = evaluate(q1, binpath, scratch, label, "suffix", matched=False)
    if agg:
        out["aggregate_suffix"] = aggregate(qz, binpath, scratch, lost)
    if archived:                                                      # the historical float E56 (all arrivals)
        import e28e_burst as BU
        t1 = time.time()
        tt, C1, fx = BU.parts(lam, H, seed, "C0", lost)
        b, lim, N = BU.cert(tt, C1, fx, float(f_mb))
        out["archived_e56"] = {"bound": b, "limit": lim, "N": N, "excludes": b > lim, "s": time.time() - t1}
    return out


def panel(out, binpath):
    import e66_capacity as C
    scratch = os.environ.get("E72_SCRATCH", "/tmp")
    D32, A1 = "2.937204736", "3.597444096"
    res = {"registry": "docs/registry-28h.json E72", "B_bytes_s": B_BYTES, "binary": binpath, "states": {}}
    plan = []
    for sd in SEEDS:
        plan.append(("primary", 75, 48, 0, sd, D32, True))
    for sd in SEEDS:
        for lost in (None, 0, 10, 23):
            plan.append(("primary_center", 75, 48, lost, sd, D32, False))
        for lost in (None, 10, 23):
            plan.append(("primary_upper_other", 75, 48, lost, sd, D32, True))
    for name, q, H, f in (("control50", 50, 46, A1), ("control65", 65, 50, A1), ("control80", 80, 50, D32), ("control100", 100, 50, D32)):
        worst = C.disk(H, q, float(f), C.REPAIR_Q3)["worst_loss"]
        for sd in SEEDS:
            plan.append((name, q, H, worst, sd, f, True))
    done = {}
    p = Path(out)
    if p.exists():
        res = json.loads(p.read_text())
        done = res["states"]
    for name, q, H, lost, sd, f, up in plan:
        key = f"{name} | {q} {H} lost {lost} seed {sd} {'upper' if up else 'center'}"
        if key in done:
            continue
        r = state(q, H, lost, sd, f, up, binpath, scratch, key, agg=(name == "primary"))
        res["states"][key] = r
        s = r["suffix"]
        print(key, "N", s["N"], "allowed", s["allowed"], "E72", s["e72"], "E56m", s["e56_matched"], "arch", r["archived_e56"]["bound"],
              "lv", s["max_levels"], "ms", round(s["kernel_ms"], 1), "ok", s["witness_ok"], s["dominates"], flush=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, indent=1) + "\n", newline="\n")
        tmp.replace(p)
    return res


if __name__ == "__main__":
    if sys.argv[1] == "panel":
        panel(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
