"""E49 (27B, REGISTRY-27B.md): hottest-owner disk demand of C0 and the 25C spread schedule on the actual placement.

  e49_capacity.py OUT.json [EVIDENCE_KB_PER_PAGE]

Owner model (directive 5.2): per parent, the first wave contacts every shard on the owner its schedule turn names
(parent j uses turn j mod L), keyed repairs land on uniformly drawn shards' owners, final evidence fetches 160 winner
pages from each shard's live evidence copy (uniform winner shards, and two 10%-of-shards-carry-50% skews). Demand in
decimal MB per parent; required GB/s = lambda x MB / 1000 with lambda = 2 x q x (1 - cache) misses/s. Evidence is
unmeasured unless EVIDENCE_KB_PER_PAGE is given: each row reports the largest evidence MB per fetched page the
hottest owner can still take at 6 GB/s at lambda and at the upper tick lambda + 1.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
N = 953
F = {"Q3": {"direct": 3.8315, "served": 3.89}, "Q": {"direct": 3.0148, "served": 3.06}}   # MB/request (E38, 26A)
REPAIR = {"Q3": 0.9843580491, "Q": 0.7028736}                                            # MB/contact (E44 keyed)


def owner_load(plan, placement, lost, f, repair_mb, evidence_mb_per_doc,
               repairs=40, depth=160, winner_probs=None):
    # placement rows = shard, lexical a, lexical b, evidence primary, evidence backup
    n = len(placement)
    if n == 0 or not plan or min(f, repair_mb, evidence_mb_per_doc) < 0:
        raise ValueError("inputs")
    if not 0 <= repairs <= n:
        raise ValueError("repair count")
    p = [1. / n] * n if winner_probs is None else winner_probs
    if len(p) != n or min(p) < 0 or abs(sum(p) - 1.) > 1e-8:
        raise ValueError("weights")
    first, evidence = Counter(), Counter()
    for i, (s, a, b, u, v) in enumerate(placement):
        if s != i or a == b or u == v:
            raise ValueError("geometry")
        h = v if u == lost else u
        if h == lost:
            raise ValueError("no evidence")
        evidence[h] += depth * p[i] * evidence_mb_per_doc
    for row in plan:
        if len(row) != n:
            raise ValueError("short turn")
        for s, h in enumerate(row):
            if h == lost or h not in placement[s][1:3]:
                raise ValueError("dead or foreign owner")
            first[h] += 1
    owners = set(first) | set(evidence)
    load = {h: (first[h] / len(plan)) * (f + repairs * repair_mb / n) + evidence[h] for h in owners}
    expected = n * f + repairs * repair_mb + depth * evidence_mb_per_doc
    if abs(sum(load.values()) - expected) > 1e-7 * max(1, expected):
        raise ValueError("lost work")
    return load


def test_owners():
    rows = [(0, 0, 2, 0, 3), (1, 1, 3, 1, 2), (2, 0, 3, 3, 1)]
    a = owner_load([[0, 1, 0], [2, 3, 3]], rows, None, 1., .5, .1, 2, 3)
    assert abs(sum(a.values()) - 4.3) < 1e-9
    b = owner_load([[2, 1, 3], [2, 3, 3]], rows, 0, 1., .5, .1, 2, 3)
    assert 0 not in b and abs(sum(b.values()) - 4.3) < 1e-9
    for plan in ([[0, 1, 0]], [[2, 1]], [[1, 1, 3]]):
        try:
            owner_load(plan, rows, 0, 1., .5, .1, 2, 3)
        except ValueError:
            continue
        raise AssertionError("bad plan accepted")


def placement(H):
    import e24_place as P24
    rows, free = P24.plan(H, 0, [P24.L0] * N, [P24.V0] * N)
    if rows is None:
        return None
    return [tuple(r) for r in rows]


def check_plan(plan, pl, lost, H):
    """Exactly one live lexical owner per shard per turn; every survivor gets 2 x 953 calls per full spread cycle."""
    for row in plan:
        for s, h in enumerate(row):
            if h == lost or h not in pl[s][1:3] or not 0 <= h < H:
                raise ValueError("owner")
    c = Counter(h for row in plan for h in row)
    return {"turns": len(plan), "calls_per_survivor": sorted(set(c.values())), "survivors": len(c)}


def skew(n, kind, busy=None, pl=None, lost=None):
    if kind == "uniform":
        return None
    hot = set(range(96)) if kind == "low96" else set(sorted(range(n), key=lambda s: (
        ((pl[s][4] if pl[s][3] == lost else pl[s][3]) != busy), s))[:96])
    hp, cp = .5 / len(hot), .5 / (n - len(hot))
    return [hp if s in hot else cp for s in range(n)]


def rows_for(q, pol, H, cache, schedules=("C0", "spread"), losses=None, f_kind="direct", repairs=40, gbps=6.0,
             reserve=0.0, z_mb=0.0, ev_kind="uniform"):
    import e34_replay as E
    pl = placement(H)
    if pl is None:
        return {"placement": "infeasible"}
    lam = 2 * q * (1 - cache)
    cap = gbps * (1 - reserve) * 1000
    f, r = F[pol][f_kind], REPAIR[pol]
    out = {}
    losses = [None] + list(range(H)) if losses is None else losses
    for sched in schedules:
        worst = None
        for lost in losses:
            sc = E.schedules(H, lost)
            plan = sc["C0"] if (lost is None or sched == "C0") else sc[sched]
            geo = check_plan(plan, pl, lost, H)
            base = owner_load(plan, pl, lost, f, r, 0.0, repairs)
            hot_first = max(base, key=lambda h: base[h])
            wp = skew(N, ev_kind, hot_first, pl, lost)
            ev = owner_load(plan, pl, lost, f, r, 1.0, repairs, 160, wp)   # evidence MB/doc = 1 -> per-owner pages
            pages = {h: ev[h] - base.get(h, 0.0) for h in ev}             # MB per parent per unit evidence MB/doc
            load = {h: base.get(h, 0.0) + pages.get(h, 0.0) * z_mb for h in set(base) | set(pages)}
            h = max(load, key=lambda x: load[x])
            zmax = min(((cap / lam - base.get(o, 0.0)) / pages[o]) for o in pages if pages[o] > 0)
            zmax_up = min(((cap / (lam + 1) - base.get(o, 0.0)) / pages[o]) for o in pages if pages[o] > 0)
            row = {"lost": lost, "hottest": h, "a_first": base.get(hot_first, 0.0) / (f + repairs * r / N),
                   "MB_per_parent": load[h], "need_GB_s": lam * load[h] / 1000, "need_GB_s_upper": (lam + 1) * load[h] / 1000,
                   "headroom_MB_upper": cap / (lam + 1) - load[h], "evidence_MB_per_page_tolerated": zmax,
                   "evidence_MB_per_page_tolerated_upper": zmax_up, "hottest_evidence_owner": max(pages, key=lambda x: pages[x]),
                   "hottest_first_owner": hot_first, "geometry": geo}
            if worst is None or row["MB_per_parent"] > worst["MB_per_parent"]:
                worst = row
            if lost in (None, 0, 23, 10, 30):
                out[f"{sched} | lost {lost}"] = row
        out[f"{sched} | worst"] = worst
    return out


def analytic(q, f, r, H, cache):
    lam = 2 * q * (1 - cache)
    a = N / (H - 1)
    D = a * (f + 40 * r / N)
    return {"lambda": lam, "a": a, "D_MB": D, "spread_center_GB_s": lam * D / 1000, "spread_upper_GB_s": (lam + 1) * D / 1000,
            "headroom_MB_upper": 6000 / (lam + 1) - D}


def main(out, z_kb=None):
    test_owners()
    z = 0.0 if z_kb is None else float(z_kb) / 1000.0
    res = {"evidence_MB_per_page": z, "evidence_source": "unmeasured (tolerated values reported)" if z_kb is None else "E51",
           "precheck": {k: analytic(*v) for k, v in {
               "50 Q+3 46 40%": (50, F["Q3"]["direct"], REPAIR["Q3"], 46, .40), "50 Q+3 46 30%": (50, F["Q3"]["direct"], REPAIR["Q3"], 46, .30),
               "75 Q 46 40%": (75, F["Q"]["direct"], REPAIR["Q"], 46, .40), "100 Q 60 40%": (100, F["Q"]["direct"], REPAIR["Q"], 60, .40),
               "100 Q 58 40%": (100, F["Q"]["direct"], REPAIR["Q"], 58, .40)}.items()}, "rows": {}}
    grid = [("75 Q 46 40%", 75, "Q", 46, .40), ("50 Q+3 46 40%", 50, "Q3", 46, .40), ("50 Q+3 46 30%", 50, "Q3", 46, .30),
            ("50 Q+3 48 30%", 50, "Q3", 48, .30), ("50 Q+3 50 30%", 50, "Q3", 50, .30), ("100 Q 60 40%", 100, "Q", 60, .40),
            ("100 Q 62 40%", 100, "Q", 62, .40)] + [(f"{q} Q+3 46 40%", q, "Q3", 46, .40) for q in (52, 54, 56, 58, 60)]
    for label, q, pol, H, cache in grid:
        for fk in ("direct", "served"):
            res["rows"][f"{label} | {fk}"] = rows_for(q, pol, H, cache, f_kind=fk, z_mb=z)
    # sensitivities on the primary row (75 Q 46, worst single loss, spread vs C0)
    sens = {}
    for name, kw in {"repairs0": {"repairs": 0}, "repairs80": {"repairs": 80}, "gbps3": {"gbps": 3.0}, "gbps4.5": {"gbps": 4.5},
                     "gbps7.5": {"gbps": 7.5}, "reserve10": {"reserve": .10}, "cache30": {"cache": .30},
                     "skew_low96": {"ev_kind": "low96"}, "skew_busy_owner": {"ev_kind": "busy"}}.items():
        args = dict(q=75, pol="Q", H=46, cache=.40, f_kind="served", z_mb=z) | kw
        r = rows_for(args.pop("q"), args.pop("pol"), args.pop("H"), args.pop("cache"), **args)
        sens[name] = {k: {x: v[x] for x in ("need_GB_s", "need_GB_s_upper", "headroom_MB_upper", "evidence_MB_per_page_tolerated",
                                                "hottest_evidence_owner", "hottest_first_owner")} for k, v in r.items() if k.endswith("worst")}
    res["sensitivity_75Q_46"] = sens
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    for k, v in res["rows"].items():
        c0, sp = v.get("C0 | worst"), v.get("spread | worst")
        if c0 and sp:
            print(f"{k:32s} C0 {c0['need_GB_s']:.3f} ({c0['need_GB_s_upper']:.3f}) spread {sp['need_GB_s']:.3f} ({sp['need_GB_s_upper']:.3f}) "
                  f"Z_tol C0 {c0['evidence_MB_per_page_tolerated']*1000:.1f} kB spread {sp['evidence_MB_per_page_tolerated']*1000:.1f} kB")


def windows(out, q=75, pol="Q", H=46, cache=.40, seed=49101, lost=0, z_kb=0.0):
    """Per-host first-wave + repair (+ evidence at Z kB/page, uniform winners) demand over the exact 25B arrival stream
    (queue25a CRN arrivals at lambda; parent j on turn j mod L; E31 repair draws): the full-interval mean and the
    largest 1 s and 10 s windows per host, GB/s, for C0 and spread."""
    import numpy as np
    import e31_replay as ER
    import e34_replay as E
    import queue25a as QA
    lam = 2 * q * (1 - cache)
    n_cohort = len(ER._traces(str(Path.home() / "se-runs/e49/traces.json"))["policy_ms"])
    arr = list(QA.at_rate(QA.master(seed), lam, n_cohort))
    t = np.array([a for a, _ in arr])
    rids = ER.repairs(seed, len(t), N, 40)
    pl = placement(H)
    res = {"q": q, "policy": pol, "hosts": H, "lost": lost, "seed": seed, "lambda": lam, "parents": len(t), "evidence_kB_per_page": z_kb}
    f, r = F[pol]["served"], REPAIR[pol]
    z = z_kb / 1000.0
    ev_host = np.zeros(H)
    for s_, a, b, u, v in pl:
        h = v if u == lost else u
        ev_host[h] += 160 / N * z
    for sched in ("C0", "spread"):
        sc = E.schedules(H, lost)
        plan = sc["C0"] if sched == "C0" else sc["spread"]
        L = len(plan)
        cnt = np.zeros((L, H))
        for k, row in enumerate(plan):
            for h in row:
                cnt[k, h] += 1
        out_s = {}
        for w in (1.0, 10.0):
            nb = int(1800 / w) + 1
            bins = np.minimum((t / w).astype(int), nb - 1)
            dem = np.zeros((nb, H))
            for k in range(L):
                sel = np.arange(len(t)) % L == k
                np.add.at(dem, bins[sel], cnt[k] * f)
            for j, rs in enumerate(rids):
                row = plan[j % L]
                for x in rs:
                    dem[bins[j], row[x]] += r
            np.add.at(dem, bins, ev_host)
            gbs = dem / w / 1000.0
            out_s[f"max_{int(w)}s_GB_s"] = float(gbs[:-1].max())
            out_s[f"p99_{int(w)}s_GB_s_hottest_host"] = float(np.quantile(gbs[:-1, int(np.argmax(gbs.sum(0)))], .99))
        mean = (cnt.mean(0) * (f + 40 * r / N) + ev_host) * lam / 1000.0
        out_s["mean_GB_s_hottest"] = float(mean.max())
        res[sched] = out_s
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "windows":
        windows(sys.argv[2], z_kb=float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
    else:
        main(*sys.argv[1:])
