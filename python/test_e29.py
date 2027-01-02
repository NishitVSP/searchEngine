"""Round 29 tests (REGISTRY-29.md), numpy + the E73/E72 binaries:
  kernel   >= 300 toy cases (seed 83001): the E73 kernel vs the independent slow FIFO simulator with plan periods
           1,2,3,4,46,51,92,102,104, ties, empty stages, lost-host redirects, evidence modes, delayed grants,
           warm-up boundary mid-period, last parent finishing beyond the window
  bound    >= 500 tiny cases (seed 83002): E72 prefix recurrence = quadratic oracle, Rust = Python, and the
           certified late count <= the slow simulator's observed late count on the identical disk-only workload
  discriminator  a toy fleet where C0 and Quota send different first-event counts; the payload table must equal the
           intended plan byte for byte and a C0-substituted table must be rejected
  usage: test_e29.py E73BIN E72BIN
"""
import json
import math
import os
import random
import sys
import tempfile
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402

PERIODS = (1, 2, 3, 4, 46, 51, 92, 102, 104)


def case(rng, k):
    L = PERIODS[k % len(PERIODS)]
    H = rng.randrange(2, 7)
    S = rng.randrange(2, 13)
    n = rng.randrange(1, 60)
    lost = H - 1 if k % 5 == 3 else None
    hosts = [h for h in range(H) if h != lost]
    plan = [[rng.choice(hosts) for _ in range(S)] for _ in range(L)]
    at, t = [], 0.0
    for j in range(n):
        t += 0.0 if rng.random() < .3 else rng.choice((.001, .05, .25, 1.5))
        at.append(t)
    rel = [a + rng.choice((0.0, 0.0, .004, .02)) for a in at]      # delayed grants, kept nondecreasing
    for j in range(1, n):
        rel[j] = max(rel[j], rel[j - 1])
    rr = 0 if k % 7 == 0 else rng.randrange(0, min(S, 5) + 1)
    ev_owner = [rng.choice(hosts) for _ in range(S)]
    ev = [0.0] * H
    for o in ev_owner:
        ev[o] += .05
    mode = rng.randrange(3)
    return dict(at=rel, first_ms=[rng.choice((0.0, 2.0, 40.0, 160.0)) for _ in range(n)], rep_ms=[rng.choice((0.0, 1.0, 80.0)) for _ in range(n)],
                f_mb=[rng.choice((0.0, .1, 2.0)) for _ in range(n)], plan=plan, rids=[rng.sample(range(S), rr) for _ in range(n)] if rr else [[] for _ in range(n)],
                ev_mb=ev if mode == 1 else [0.0] * H, ev_owner=ev_owner, mode=mode, ne=rng.randrange(0, 6) if mode == 2 else 0, key=rng.getrandbits(64),
                smt=rng.choice((1.0, 1.31)), bw=rng.choice((.5, 2.0, 20.0)), r_mb=rng.choice((0.0, .2, 1.0)), z_mb=.03, dt=rng.choice((0.0, .01))), lost


def kernel(binp, n_cases=300, seed=83001):
    rng = random.Random(seed)
    bad, lost_work = 0, 0
    for k in range(n_cases):
        c, lost = case(rng, k)
        ref = X.slow(**c)
        r = X.kernel_on(binp, c)
        ok = X.close(list(r["done"]), ref[0], 1e-9) and X.close(list(r["first_end"]), ref[1], 1e-9) and X.close(list(r["rep_end"]), ref[2], 1e-9) \
            and X.close(r["cpu_busy"], ref[3]) and X.close(r["io_busy"], ref[4])
        if lost is not None:
            lost_work += r["cpu_busy"][lost] != 0 or r["io_busy"][lost] != 0
        bad += not ok
    return {"cases": n_cases, "seed": seed, "periods": list(PERIODS), "mismatches": bad, "lost_host_work": lost_work}


def bound(e72bin, n_cases=500, seed=83002):
    import numpy as np
    import e72_bound as B
    rng = random.Random(seed)
    bad_oracle = bad_rust = bad_dom = 0
    scratch = tempfile.mkdtemp(prefix="t29b-")
    for k in range(n_cases):
        H = rng.randrange(1, 4)
        n = rng.randrange(1, 14)
        L = rng.choice((1, 2, 3, 5, 46))
        t, ts = Fr(0), []
        for _ in range(n):
            t += Fr(rng.choice((0, 0, 1, 5, 20)), 40)
            ts.append(t)
        cnt = [[rng.randrange(0, 3) for _ in range(H)] for _ in range(L)]
        f_mb = rng.choice((0, 500, 2000, 4000))
        begin = [math.floor(x * B.B_BYTES) for x in ts]
        finish = [math.ceil((x + 1) * B.B_BYTES) for x in ts]
        w = [[cnt[j % L][h] * f_mb * 10**6 for h in range(H)] for j in range(n)]
        d, chain, _ = B.fast(begin, finish, w)
        bad_oracle += d != B.oracle(begin, finish, w)
        # Rust on the same instance (turn = j mod L; lut[h][t][0] = work)
        lut = np.zeros((H, L, 1), np.int64)
        for h in range(H):
            for tr in range(L):
                lut[h, tr, 0] = cnt[tr][h] * f_mb * 10**6
        p = Path(scratch) / f"b{k}.bin"
        B.write_bin(p, np.array(begin, np.int64), np.array(finish, np.int64), np.arange(n) % L, np.zeros((n, H), np.int64), lut)
        rr = B.run_rust(e72bin, str(p))
        p.unlink()
        bad_rust += rr["D"] != d
        # the identical disk-only workload in the slow FIFO simulator (6,000 MB/s, no CPU, no repairs, no evidence)
        plan = [[h for h in range(H) for _ in range(cnt[tr][h])] or [0] for tr in range(L)]
        if any(not any(cnt[tr]) for tr in range(L)):
            plan = [[h for h in range(H) for _ in range(cnt[tr][h])] for tr in range(L)]
            if any(len(r) == 0 for r in plan):
                continue
        S = max(len(r) for r in plan)
        if any(len(r) != S for r in plan):
            continue
        sim = X.slow([float(x) for x in ts], [0.0] * n, [0.0] * n, [float(f_mb)] * n, plan, [[] for _ in range(n)], [0.0] * H, [0] * S, 0, 0, 1, 1.0, 6000.0, 0.0, 0.0, 0.0)
        late = sum(1 for j in range(n) if sim[0][j] - float(ts[j]) > 1.0 + 1e-12)
        bad_dom += d > late
    return {"cases": n_cases, "seed": seed, "oracle_disagreements": bad_oracle, "rust_disagreements": bad_rust, "bound_above_observed_late": bad_dom}


def discriminator(binp):
    """Real path, 52 hosts with host 26 lost, C0 vs Quota: different first-event host counts, a repair that changes
    owner, per-host disk totals reconstructed outside the kernel from turns and keyed repair ids, and a plan whose
    rows were swapped back to C0 behind the Quota digest must be rejected by the payload check."""
    import numpy as np
    import e83_replay as E
    spec = E.spec_for("D75", "historical", 26, 1, 49101)
    out = {}
    plans = {k: E.make_plan(k, 52, 26) for k in ("C0", "quota")}
    first = {k: np.bincount(np.asarray(p.rows[0]), minlength=52) for k, p in plans.items()}
    out["first_event_differs"] = bool((first["C0"] != first["quota"]).any())
    import e31_replay as ER
    rid = ER.repairs(49101, 50, 953, 40)
    out["repair_owner_differs"] = any(plans["C0"].rows[j % plans["C0"].L][s_] != plans["quota"].rows[j % plans["quota"].L][s_] for j in range(50) for s_ in rid[j])
    for k, p in plans.items():
        T, times, ids, r = E.index_plan(binp, spec, os.environ["E73_SCRATCH"], None, p)
        fh, rh = E.per_host_work(r, p, spec, r["_rids"])
        ev, _ = X.evidence_maps(52, 26)
        n = len(times)
        f = spec["disk"]["f"]
        want = (fh * f + rh * X.R_MB + np.asarray(ev) * n) / spec["disk"]["bw"]
        got = np.asarray(r["io_busy"])
        out[f"{k}_per_host_rel"] = float(np.max(np.abs(got - want) / np.maximum(want, 1e-12)))
    bad = E.Plan("quota", 52, 26, plans["C0"].rows, plans["quota"].digest)
    try:
        E.index_plan(binp, spec, os.environ["E73_SCRATCH"], None, bad)
        out["c0_substitution_rejected"] = False
    except ValueError:
        out["c0_substitution_rejected"] = True
    out["per_host_ok"] = out["C0_per_host_rel"] <= 1e-8 and out["quota_per_host_rel"] <= 1e-8
    return out


def main(e73bin, e72bin, out=None):
    res = {"kernel": kernel(e73bin), "bound": bound(e72bin), "discriminator": discriminator(e73bin)}
    k, b, d = res["kernel"], res["bound"], res["discriminator"]
    res["pass"] = k["mismatches"] == 0 and k["lost_host_work"] == 0 and b["oracle_disagreements"] == 0 and b["rust_disagreements"] == 0 \
        and b["bound_above_observed_late"] == 0 and d["first_event_differs"] and d["repair_owner_differs"] and d["per_host_ok"] and d["c0_substitution_rejected"]
    if out:
        Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))
    if res["pass"]:
        print("ok 29 kernel periods, plan-aware bound, discriminator")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:4])
