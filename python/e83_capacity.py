"""Round 29 E83 capacity (REGISTRY-29.md): plan-aware calibration, static screens and lower bounds.

Every function takes the plan explicitly (kind + state), never assumes C0 or a two-turn period.
  s_plan(kind, H, f)            S = ceil(1e9 x 1.02 x max over healthy and every single loss of w_h / 6000), exact
  static_disk / static_cpu      hottest owner at the upper tick for every state, from the plan's own table
  bound_state                   E72 (Rust) + matched integer E56 on the plan's own first-wave and repair matrix
"""
import json
import math
import os
import sys
from collections import Counter
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e83_replay as E  # noqa: E402

N = 953
R_MB = Fr("0.9843580491")
Z_MB = Fr("0.0033273695320745866")
F_MB = {"D32": Fr("2.937204736"), "A1": Fr("3.597444096")}


def evidence_counts(H, lost):
    import e49_capacity as C
    c = Counter()
    for s, a, b, u, v in C.placement(H):
        c[v if u == lost else u] += 1
    return c


def owner_w(rows, H, lost, f):
    """Exact w_h (MB per parent) for one state: mean first-wave calls per parent x (f + 40r/953) + evidence MB."""
    L = len(rows)
    cnt = Counter(h for r in rows for h in r)
    ev = evidence_counts(H, lost)
    per = f + 40 * R_MB / N
    return {h: Fr(cnt.get(h, 0), L) * per + Fr(160, N) * Z_MB * ev.get(h, 0) for h in range(H) if h != lost}


def s_plan(kind, H, f, tabledir=None):
    worst, arg = Fr(0), None
    for lost in [None] + list(range(H)):
        p = E.make_plan(kind, H, lost, tabledir)
        w = owner_w(p.rows, H, lost, f)
        h = max(w, key=lambda x: (w[x], -x))
        if w[h] > worst:
            worst, arg = w[h], (lost, h)
    S = math.ceil(Fr(10**9) * Fr(102, 100) * worst / 6000)
    return {"S_ns": S, "w_max_MB": float(worst), "binding": {"lost": arg[0], "host": arg[1]}}


def check_owner_load(kind, H, f, tabledir=None):
    """Independent comparison with e49_capacity.owner_load (floats) for every state: max relative difference."""
    import e49_capacity as C
    pl = C.placement(H)
    worst = 0.0
    for lost in [None] + list(range(H)):
        p = E.make_plan(kind, H, lost, tabledir)
        a = owner_w(p.rows, H, lost, f)
        b = C.owner_load([list(r) for r in p.rows], pl, lost, float(f), float(R_MB), float(Z_MB), 40, 160)
        for h in a:
            worst = max(worst, abs(float(a[h]) - b.get(h, 0.0)) / max(1e-12, float(a[h])))
    return worst


def static_disk(kind, H, q, f, gbps=6.0, tabledir=None):
    up = 2 * Fr(str(q)) * Fr(6, 10) + 1
    rows = []
    for lost in [None] + list(range(H)):
        p = E.make_plan(kind, H, lost, tabledir)
        w = owner_w(p.rows, H, lost, f)
        h = max(w, key=lambda x: (w[x], -x))
        rows.append({"lost": lost, "owner": h, "MB_per_parent": float(w[h]), "upper_GB_s": float(w[h] * up / 1000)})
    worst = max(rows[1:], key=lambda x: (x["upper_GB_s"], -(x["lost"] or 0)))
    return {"upper_rate": float(up), "healthy_GB_s": rows[0]["upper_GB_s"], "worst_GB_s": worst["upper_GB_s"], "worst_loss": worst["lost"],
            "fits": max(x["upper_GB_s"] for x in rows) <= gbps, "states": len(rows)}


def static_cpu(kind, H, q, ratio=0.8371938116641807, cache=.40, tabledir=None):
    """e66_capacity.cpu with a = max first-wave calls per parent over hosts, from the plan's own table, every state."""
    import e57_frontier as F
    lam = 2 * q * (1 - cache)
    worst = {"healthy": 0.0, "worst_loss": 0.0}
    for lost in [None] + list(range(H)):
        p = E.make_plan(kind, H, lost, tabledir)
        cnt = Counter(h for r in p.rows for h in r)
        a = max(cnt.values()) / p.L
        k = "healthy" if lost is None else "worst_loss"
        worst[k] = max(worst[k], a)
    out = {}
    for state, a in worst.items():
        for view, smt, mf in (("historical", 1.31, 1.0), ("matched", 1.0, 0.6864301388087396), ("conservative", 1.0, None)):
            arm = F.U3_ARM_MS * ratio * (mf if mf else 0.6864301388087396)
            rest = F.POL_AN_MS * (mf if mf else 1.0)
            for tick, l in (("center", lam), ("upper", lam + 1)):
                out[f"{state} {view} {tick}"] = l * a * (arm + rest) / (16 * 1000 * smt)
    return out


def quantize_plan(q_rate, plan, seed, f_mb, first_only=False):
    """e72_bound.quantize with the plan's own owner rows (period L, any length) instead of C0."""
    import numpy as np
    import e31_replay as ER
    import e56_disk as D56
    import queue25a as QA
    import e72_bound as X
    T = D56.traces()
    arr = list(QA.at_rate(QA.master(seed), q_rate, len(T["policy_ms"])))
    t = np.array([a for a, _ in arr])
    n = len(t)
    H, lost = plan.H, plan.lost
    pa = np.array(plan.rows, dtype=np.int64)
    L = len(pa)
    cnt = np.zeros((L, H), np.int64)
    for k in range(L):
        np.add.at(cnt[k], pa[k], 1)
    ev = evidence_counts(H, lost)
    rids = np.array(ER.repairs(seed, n, N, 40), dtype=np.int64)
    turn = (np.arange(n) % L).astype(np.int64)
    own = pa[turn[:, None], rids]
    K = np.zeros((n, H), np.int64)
    np.add.at(K, (np.repeat(np.arange(n), 40), own.ravel()), 1)
    if lost is not None and (K[:, lost].any() or cnt[:, lost].any() or ev.get(lost, 0)):
        raise ValueError("work on a lost owner")
    f_b = Fr(f_mb) * 10**6
    Kmax = int(K.max())
    lut = np.zeros((H, L, Kmax + 1), np.int64)
    for h in range(H):
        e_h = Fr(160, N) * X.Z_BYTES * ev.get(h, 0)
        for tr in range(L):
            for kk in range(Kmax + 1):
                x = cnt[tr, h] * f_b + (0 if first_only else kk * X.R_BYTES + e_h)
                lut[h, tr, kk] = math.floor(x)
    if first_only:
        K = np.zeros_like(K)
    begin = np.array([math.floor(Fr(x) * X.B_BYTES) for x in t.tolist()], np.int64)
    finish = np.array([math.ceil((Fr(x) + 1) * X.B_BYTES) for x in t.tolist()], np.int64)
    return {"t": t, "begin": begin, "finish": finish, "turn": turn, "K": K, "lut": lut, "cut": n // 10, "n": n}


def bound_state(q, plan, seed, f_mb, upper, binpath, scratch):
    import e72_bound as X
    lam = round(2 * q * .6 + (1 if upper else 0), 4)
    qz = quantize_plan(lam, plan, seed, f_mb)
    r = X.evaluate(qz, binpath, scratch, f"e83 {plan.kind} {q} {plan.H} {plan.lost}", "suffix")
    return {"lambda": lam, "seed": seed, "lost": plan.lost, "e72": r["e72"], "allowed": r["allowed"], "e72_excludes": r["excludes"], "e56_matched": r["e56_matched"],
            "excludes": bool(r["excludes"] or r["e56_matched"] > r["allowed"]), "witness_ok": r["witness_ok"], "checksum_ok": r["checksum_ok"]}


def bound_screen(q, kind, H, f_mb, worst, binpath, scratch, tabledir=None):
    """E71-style screen on the plan: centre and upper tick, healthy and {0, 10, 23} + the worst state(s), seeds 49101-49105."""
    ws = set(worst) if isinstance(worst, (list, tuple, set)) else {worst}
    states = [None] + sorted(({0, 10, 23} | ws) - {None})
    rows = []
    for up in (False, True):
        for lost in states:
            plan = E.make_plan(kind, H, lost, tabledir)
            for sd in (49101, 49102, 49103, 49104, 49105):
                rec = bound_state(q, plan, sd, f_mb, up, binpath, scratch)
                rows.append(rec)
                if rec["excludes"] or not rec["witness_ok"]:
                    return {"pass": False, "rows": rows, "first_fail": rec}
    return {"pass": True, "rows": rows}


def bill_cents(H, G):
    return 770379 + 36708 * H + 30108 * G
