"""28E burst budget (REGISTRY-28E.md): the E56 one-second exclusion test parameterized by host count, first-wave MB,
exact miss rate, schedule, loss and seed (the original e56_disk stays the oracle), the static affine limits, and the
largest first-wave MB the exclusion test still permits per state.

  e28e_burst.py OUT.json [F_MB]     (WSL, numpy; F_MB defaults to D's first job, 3.597444096)
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e56_disk as D  # noqa: E402

SEEDS = (49101, 49102, 49103, 49104, 49105)
FLEETS = {"58": (58, 46), "75": (75, 48), "100": (100, 50)}


def parts(lam, H, seed, sched, lost):
    """(times, first-wave contact counts per parent x host, fixed MB per parent x host): M(f) = cnt * f + fixed."""
    import numpy as np
    import e31_replay as ER
    import e34_replay as E
    import e49_capacity as C
    import queue25a as QA
    T = D.traces()
    arr = list(QA.at_rate(QA.master(seed), lam, len(T["policy_ms"])))
    t = np.array([a for a, _ in arr])
    rids = ER.repairs(seed, len(t), D.N, 40)
    pl = C.placement(H)
    sc = E.schedules(H, lost)
    plan = sc["C0"] if (lost is None or sched == "C0") else sc[sched]
    L = len(plan)
    cnt = np.zeros((L, H))
    for k, row in enumerate(plan):
        for h in row:
            cnt[k, h] += 1
    ev = np.zeros(H)
    for s_, a, b, u, v in pl:
        ev[v if u == lost else u] += 160 / D.N * D.Z_MB
    C1 = cnt[np.arange(len(t)) % L]
    fixed = np.zeros_like(C1) + ev
    for j, rs in enumerate(rids):
        row = plan[j % L]
        for x in rs:
            fixed[j, row[x]] += D.REPAIR["Q3"]
    return t, C1, fixed


def cert(t, C1, fixed, f):
    b, picked, nwin = D.certificate(t, C1 * f + fixed)
    N = len(t)
    return b, N - math.ceil(.99 * N), N


def state_rows(f, lam, H, states):
    out = {}
    for sched, lost in states:
        rows = []
        for sd in SEEDS:
            t, C1, fx = parts(lam, H, sd, sched, lost)
            b, lim, N = cert(t, C1, fx, f)
            rows.append({"seed": sd, "parents": N, "late_lower_bound": b, "p99_limit": lim, "excludes": b > lim})
        out[f"{sched} {'healthy' if lost is None else f'lost {lost}'}"] = {"seeds": rows, "excluding": sum(r["excludes"] for r in rows)}
    return out


def largest_f(lam, H, sched, lost, hi=5.0, grid=21, tol=.005):
    """Largest f with no excluding seed; monotonicity checked on the grid first (else the grid is reported)."""
    cache = {sd: parts(lam, H, sd, sched, lost) for sd in SEEDS}
    def excl(f):
        return any(cert(*cache[sd], f)[0] > cert(*cache[sd], f)[1] for sd in SEEDS)
    fs = [hi * i / (grid - 1) for i in range(grid)]
    ex = [excl(f) for f in fs]
    mono = all(not (a and not b) for a, b in zip(ex, ex[1:]))
    res = {"grid": [[f, e] for f, e in zip(fs, ex)], "monotone_on_grid": mono}
    if not mono:
        return res
    if not any(ex):
        res["largest_f_MB"] = None
        res["note"] = f"no exclusion up to {hi} MB"
        return res
    if ex[0]:
        res["largest_f_MB"] = 0.0
        return res
    k = ex.index(True)
    lo, up = fs[k - 1], fs[k]
    while up - lo > tol:
        mid = (lo + up) / 2
        if excl(mid):
            up = mid
        else:
            lo = mid
    res["largest_f_MB"] = lo
    res["bracket"] = [lo, up]
    return res


def main(out, f=3.597444096):
    res = {"f_MB": f, "repair_MB": D.REPAIR["Q3"], "evidence_MB_per_doc": D.Z_MB, "docs_per_miss": 160, "repairs": 40}
    # 1. reproduce A2 (D at 58) and the 27C control (3.89)
    a2 = json.loads((ROOT / "runs/phase28d/e66-e56-D58.json").read_text())
    rep = state_rows(3.597444096, 69.6, 46, [("C0", None), ("C0", 0), ("spread", 0), ("spread", 10), ("spread", 23)])
    same = all([r["late_lower_bound"] for r in rep[k]["seeds"]] == [r["late_lower_bound"] for r in a2["rows"][f"58 Q+3 | {k}"]["seeds"]] for k in rep)
    c27 = json.loads((ROOT / "runs/phase27c/e56-disk.json").read_text())["rows"]["58 Q+3 | C0 lost 0"]
    ctl = state_rows(3.89, 69.6, 46, [("C0", 0)])["C0 lost 0"]
    res["reproduction"] = {"A2_equal": same, "control_27C_equal": [r["late_lower_bound"] for r in ctl["seeds"]] == [s["late_lower_bound"] for s in c27["seeds"]],
                           "control_excluding": ctl["excluding"]}
    # 2. fleets at center and upper tick, C0 healthy and worst / named losses, at f
    stat = json.loads((ROOT / "runs/phase28d/e66.json").read_text())["rows"]
    worst = {"58": stat["bridge"]["inputs"]["E65-D"]["disk"]["worst_loss"], "75": stat["milestone"]["inputs"]["E65-D"]["disk"]["worst_loss"],
             "100": stat["primary"]["inputs"]["E65-D"]["disk"]["worst_loss"]}
    res["fleets"] = {}
    for k, (q, H) in FLEETS.items():
        lam = 2 * q * .6
        states = [("C0", None)] + [("C0", x) for x in sorted({0, 10, 23, worst[k]})]
        res["fleets"][k] = {"hosts": H, "worst_loss": worst[k],
                            "center": state_rows(f, round(lam, 4), H, states), "upper": state_rows(f, round(lam + 1, 4), H, states)}
        print(k, {t: {s: v["excluding"] for s, v in res["fleets"][k][t].items()} for t in ("center", "upper")}, flush=True)
    # 3. the largest f the test permits at the upper tick, healthy and worst loss
    res["largest_f"] = {}
    for k, (q, H) in FLEETS.items():
        lam = round(2 * q * .6 + 1, 4)
        res["largest_f"][k] = {"healthy": largest_f(lam, H, "C0", None), f"lost {worst[k]}": largest_f(lam, H, "C0", worst[k])}
        print(k, {s: v.get("largest_f_MB") for s, v in res["largest_f"][k].items()}, flush=True)
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res["reproduction"]))


if __name__ == "__main__":
    main(sys.argv[1], *(float(x) for x in sys.argv[2:]))
