"""28J E76 grid (REGISTRY-28J.md §E76): 50 q/s anchors on D32 and A1, the D32 throughput grid, sealed bands.

  e76_grid.py challenger                       frozen challenger from the M0 panel (registered rule)
  e76_grid.py anchors BIN GATE E72BIN          50 q/s anchors (D32, A1) + F cost control on the anchor list
  e76_grid.py throughput BIN GATE E72BIN       D32 q in {80, 75, 70, 65, 60, 58, 55}, highest q first, <= 6 extended
  e76_grid.py fresh BIN GATE ROWKEY ARM        fresh seeds 74101-74105 (reported, never used to select)
  e76_grid.py seal BRANCH                      write-once selection manifest for a branch
  e76_grid.py band BIN GATE ROWKEY ARM OUT     full band, 41 ticks x 49201-49205, stops at the first failing cell
Simulated; 6 GB/s per host is an assumption. Pass = passes_e76 (E73 gates + admission not growing + gate bound < 1).
"""
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from fractions import Fraction as Fr
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402
import e75_gate as EG  # noqa: E402
import e76_replay as R  # noqa: E402

OUT = ROOT / "runs/phase28j"
GRID = OUT / "e76-grid.json"
SCN_F = {"A1": "3.597444096", "D128": "3.834343424", "D32": "2.937204736"}
ANCHORS = [(46, 8), (46, 9), (48, 8), (48, 9), (48, 10), (50, 9), (50, 10), (52, 10)]
QS, HS, GS = (80, 75, 70, 65, 60, 58, 55), (46, 48, 50, 52, 54), (8, 9, 10, 11, 12)
FRESH = (74101, 74102, 74103, 74104, 74105)
MAX_EXT_HIGH = 6


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load():
    return json.loads(GRID.read_text()) if GRID.exists() else {"static": {}, "bounds": {}, "guard": {}, "pre": {}, "ext": {}, "fresh": {}, "log": []}


def save(st):
    tmp = GRID.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1) + "\n", newline="\n")
    tmp.replace(GRID)


def challenger():
    P = json.loads((OUT / "e76-panel.json").read_text())["summary"]["M0"]
    op = {}
    for a in ("S", "K", "T"):
        if a not in P["arms"]:
            op[a] = False
            continue
        v = P[a]["vs_F"]
        op[a] = (v["median"] <= .80 and v["wins"] >= 4 and sorted(v["p50_increase_ms"])[2] <= 75 and P["work_mismatches"] == 0
                 and P[a]["tail_gates_all"])
    tg = False
    if op.get("T") and "T_vs_S" in P and "T_vs_K" in P:
        tg = (P["T_vs_S"]["median"] <= .95 and P["T_vs_K"]["median"] <= .95 and P["T_vs_S"]["wins"] >= 4 and P["T_vs_K"]["wins"] >= 4
              and P["T"]["median_judge_s"] <= 1.02 * P["S"]["median_judge_s"] and P["T"]["median_judge_s"] <= 1.02 * P["K"]["median_judge_s"])
    ch = "T" if tg else ("S" if op["S"] else ("K" if op["K"] else "S"))
    res = {"operational": op, "t_specific_pass": tg, "challenger": ch, "diagnostic_only": not (tg or op["S"] or op["K"]),
           "t_over_s": P["T_vs_S"]["median"], "t_over_k": P["T_vs_K"]["median"], "s_over_f": P["S"]["vs_F"]["median"], "utc": now()}
    (OUT / "e76-challenger.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))
    return res


def ch():
    return json.loads((OUT / "e76-challenger.json").read_text())["challenger"]


# ----------------------------------------------------------------------------- analytic and static screens
def static(q, H, G, scn):
    import e66_capacity as C
    import e49_capacity as P
    import e71_grid as E71
    f = Fr(SCN_F[scn])
    gm = json.loads((ROOT / "runs/phase28h/e71-analytic.json").read_text())["gpu_mean_s"]
    gmin = E71.g_min(q, max(gm["trace"], gm["cohort"]))
    cents = E71.bill_cents(H, G)
    row = {"q": q, "H": H, "G": G, "scn": scn, "bill_cents": cents, "price_ok": cents < 3_000_000, "milestone75_ok": cents < 2_850_000 if q == 75 else None,
           "aggregate_GB_s": float(E71.lam(q) * E71.W(f) / (H - 1) / 1000), "g_min": gmin}
    row["aggregate_ok"] = E71.lam(q) * E71.W(f) / (H - 1) <= 6000
    row["gpu_ok"] = G >= gmin
    row["placement_ok"] = P.placement(H) is not None
    d = C.disk(H, q, float(f), C.REPAIR_Q3)
    row |= {"disk_worst_GB_s": d["worst_GB_s"], "worst_loss": d["worst_loss"], "disk_ok": d["fits"], "cpu_max": max(C.cpu(H, q, X.RATIO).values())}
    row["cpu_ok"] = row["cpu_max"] < 1
    Gp, dd = R.plan_for(H, scn)
    up = 2 * q * .6 + 1
    row["gate"] = {"pair_ns": Gp, "adjacent_ns": dd, "S_util_upper": float(Fr(str(round(up, 4))) * (-(-Gp // 2)) / EG.NS)}
    row["stable"] = {a: EG.stable(a, round(up, 4), Gp, dd) for a in ("F", "S", "K", "T")}
    row["eligible"] = all(row[k] for k in ("price_ok", "aggregate_ok", "gpu_ok", "placement_ok", "disk_ok", "cpu_ok"))
    return row


def key(q, H, G, scn):
    return f"{q} {H}+{G} {scn}"


def get_static(st, q, H, G, scn):
    k = key(q, H, G, scn)
    if k not in st["static"]:
        st["static"][k] = static(q, H, G, scn)
        save(st)
    return st["static"][k]


def get_bounds(st, q, H, scn, worst, e72bin):
    import e71_grid as E71
    k = f"{q} {H} {scn}"
    if k not in st["bounds"]:
        scratch = os.environ["E73_SCRATCH"]
        b = E71.bound_screen(H, q, float(SCN_F[scn]), e72bin, scratch, worst)
        st["bounds"][k] = {"pass": b["pass"], "first_fail": b.get("first_fail"), "states": len(b["rows"])}
        save(st)
    return st["bounds"][k]


def get_guard(st, q, G, pool):
    import queue25a as QA
    k = f"{q} {G}"
    if k not in st["guard"]:
        memo = QA.Memo(pool)
        ok, fail, cells = QA.guard(memo, 160, "full", round(2 * q * .6, 4), G, 0.40)
        st["guard"][k] = {"pass": ok, "first_fail": fail, "cells": len(cells), "max_p99_ms": max(c[2] for c in cells)}
        save(st)
    return st["guard"][k]


# ----------------------------------------------------------------------------- replay cells
def _unit(args):
    binp, gate, spec, arm, Gp, d, actives, scratch = args
    out = []
    rel = None if arm == "F" else R.grants(gate, X.inputs(spec)[1], arm, Gp, d, scratch)[0]
    T, times, ids, r = R.index_with(binp, spec, scratch, rel)
    for a in actives:
        m = R.metrics(spec, T, times, ids, r, rel, a, R.spacing(arm, Gp, d))
        m.pop("_lat", None)
        out.append({k: spec.get(k) for k in ("seed", "rate", "lost", "view", "tick")} | {"arm": arm, "active": a} |
                   {k: m[k] for k in ("p50", "p95", "p99", "p999", "max_ms", "judge_p99", "max_host_util", "max_disk_util", "rho_coord", "rho_gpu",
                                      "growing", "admit_p99_ms", "admit_growing", "gate_util", "gate_backlog_max", "passes", "passes_e76", "parents", "scored")})
    return out


def cells(binp, gate, row, arm, seeds, ticks, states, views, actives, pool, stop_first=False, chunk=40):
    q, H, G, scn = row["q"], row["H"], row["G"], row["scn"]
    Gp, d = row["gate"]["pair_ns"], row["gate"]["adjacent_ns"]
    scratch = os.environ["E73_SCRATCH"]
    tr = X.traces_path(scratch)
    jobs = []
    for view in views:
        for lost in states:
            for tk in ticks:
                for sd in seeds:
                    b = X.base_spec(tr, q, H, G, view, R.SC[scn]) | {"seed": sd, "rate": round(2 * q * .6 + tk, 4), "scenario": R.SC[scn], "tick": tk}
                    if lost is not None:
                        b["lost"] = lost
                    jobs.append((binp, gate, b, arm, Gp, d, actives, scratch))
    out = []
    for k in range(0, len(jobs), chunk):
        out += [c for r in pool.map(_unit, jobs[k:k + chunk], chunksize=1) for c in r]
        if stop_first and any(not c["passes_e76"] for c in out):
            break
    return out, len(jobs) * len(actives)


def summ(cs):
    return {"cells": len(cs), "pass": sum(c["passes_e76"] for c in cs), "worst_p99_s": max(c["p99"] for c in cs) / 1e3,
            "worst_judge_s": max(c["judge_p99"] for c in cs) / 1e3, "worst_p999_s": max(c["p999"] for c in cs) / 1e3,
            "worst_max_s": max(c["max_ms"] for c in cs) / 1e3, "max_disk_util": max(c["max_disk_util"] for c in cs),
            "max_cpu_util": max(c["max_host_util"] for c in cs), "max_admit_p99_ms": max(c["admit_p99_ms"] for c in cs),
            "first_fail": next(({k: c[k] for k in ("view", "lost", "tick", "rate", "seed", "active", "p99", "judge_p99", "admit_p99_ms")} for c in cs if not c["passes_e76"]), None)}


def prescreen(st, binp, gate, row, arm, pool):
    k = f"{key(row['q'], row['H'], row['G'], row['scn'])} {arm}"
    if k not in st["pre"]:
        cs, _ = cells(binp, gate, row, arm, X.SEEDS, (1,), (row["worst_loss"],), ("historical",), (row["G"] - 1,), pool)
        st["pre"][k] = summ(cs) | {"pass": all(c["passes_e76"] for c in cs), "utc": now()}
        save(st)
        print("pre", k, st["pre"][k]["pass"], round(st["pre"][k]["worst_p99_s"], 3), round(st["pre"][k]["worst_judge_s"], 3), flush=True)
    return st["pre"][k]


def extended(st, binp, gate, row, arm, pool):
    k = f"{key(row['q'], row['H'], row['G'], row['scn'])} {arm}"
    if k not in st["ext"]:
        wl = row["worst_loss"]
        states = [None] + sorted({0, 10, 23, wl})
        cs, need = cells(binp, gate, row, arm, X.SEEDS, (-1, 0, 1), states, ("historical", "matched"), (row["G"], row["G"] - 1), pool, stop_first=True)
        st["ext"][k] = summ(cs) | {"required": need, "complete": len(cs) == need, "pass": len(cs) == need and all(c["passes_e76"] for c in cs), "utc": now()}
        save(st)
        print("ext", k, st["ext"][k]["pass"], st["ext"][k]["cells"], "/", need, round(st["ext"][k]["worst_p99_s"], 3), round(st["ext"][k]["worst_judge_s"], 3), flush=True)
    return st["ext"][k]


def screen_row(st, binp, gate, e72bin, row, arms, pool):
    """Cheapest first: static (done), five-cell pre-screen per stable arm, then the judge guard and the E72/E56 bound
    only for a row with a survivor (both are necessary conditions for every arm). Returns {arm: survives}."""
    res = {}
    if not row["eligible"]:
        return {a: False for a in arms}
    for a in arms:
        res[a] = bool(row["stable"][a]) and prescreen(st, binp, gate, row, a, pool)["pass"]
    if any(res.values()):
        g = get_guard(st, row["q"], row["G"], pool)
        b = get_bounds(st, row["q"], row["H"], row["scn"], row["worst_loss"], e72bin) if g["pass"] else {"pass": False}
        if not (g["pass"] and b["pass"]):
            res = {a: False for a in arms}
    return res


def anchors(binp, gate, e72bin):
    st = load()
    C = ch()
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        st.setdefault("anchors", {})
        for scn in ("D32", "A1"):
            rec = st["anchors"].get(scn, {"order": [], "winner": None, "f_control": None})
            for H, G in ANCHORS:
                row = get_static(st, 50, H, G, scn)
                pre = screen_row(st, binp, gate, e72bin, row, ("F", C), pool)
                ent = {"row": key(50, H, G, scn), "bill": row["bill_cents"] / 100, "eligible": row["eligible"], "pre": pre}
                for a in ("F", C):
                    need = rec["f_control"] is None if a == "F" else rec["winner"] is None
                    if pre[a] and need:
                        e = extended(st, binp, gate, row, a, pool)
                        ent[f"ext_{a}"] = e["pass"]
                        if e["pass"] and rec["winner"] is None:
                            rec["winner"] = {"row": key(50, H, G, scn), "arm": a, "bill": row["bill_cents"] / 100}
                        if a == "F" and e["pass"] and rec["f_control"] is None:
                            rec["f_control"] = {"row": key(50, H, G, scn), "bill": row["bill_cents"] / 100}
                if ent not in rec["order"]:
                    rec["order"].append(ent)
                st["anchors"][scn] = rec
                save(st)
                if rec["winner"] is not None and rec["f_control"] is not None:
                    break
            print("anchor", scn, rec["winner"], "F control", rec["f_control"], flush=True)
    save(st)


def throughput(binp, gate, e72bin):
    """Highest q first; at each q rows in ascending bill (then H); each row's pre-screen survivors go to the extended
    screen in order F then the challenger; the first extended pass is the winner; at most six extended screens."""
    st = load()
    C = ch()
    used, win = 0, None
    st["throughput"] = {"order": [], "winner": None, "extended_used": 0, "unchecked": []}
    tp = st["throughput"]
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        for q in QS:
            rows = sorted((get_static(st, q, H, G, "D32") for H in HS for G in GS), key=lambda r: (r["bill_cents"], r["H"]))
            for r in [r for r in rows if r["price_ok"]]:
                k = key(q, r["H"], r["G"], "D32")
                if not r["eligible"]:
                    tp["order"].append({"row": k, "eligible": False, "why": [x for x in ("aggregate_ok", "gpu_ok", "placement_ok", "disk_ok", "cpu_ok") if not r[x]]})
                    continue
                pre = screen_row(st, binp, gate, e72bin, r, ("F", C), pool)
                ent = {"row": k, "bill": r["bill_cents"] / 100, "pre": pre, "stable": r["stable"]}
                for a in ("F", C):
                    if not pre[a]:
                        continue
                    if used >= MAX_EXT_HIGH:
                        tp["unchecked"].append(f"{k} {a}")
                        continue
                    e = extended(st, binp, gate, r, a, pool)
                    used += 1
                    ent[f"ext_{a}"] = e["pass"]
                    if e["pass"]:
                        win = {"row": k, "arm": a, "bill": r["bill_cents"] / 100, "q": q}
                        break
                tp["order"].append(ent)
                tp["extended_used"] = used
                save(st)
                if win:
                    break
            if win:
                break
    tp["winner"] = win
    save(st)
    print("throughput winner", win, "extended used", used, flush=True)


def fresh(binp, gate, rowkey, arm):
    st = load()
    row = st["static"][rowkey]
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        cs, need = cells(binp, gate, row, arm, FRESH, (0, 1), (None, row["worst_loss"]), ("historical", "matched"), (row["G"] - 1,), pool)
    st["fresh"][f"{rowkey} {arm}"] = summ(cs) | {"required": need, "pass": all(c["passes_e76"] for c in cs), "utc": now()}
    save(st)
    print("fresh", rowkey, arm, st["fresh"][f"{rowkey} {arm}"]["pass"], flush=True)


def seal(branch, rowkey, arm, backup=None):
    p = OUT / f"e76-selection-{branch}.json"
    if p.exists():
        raise SystemExit("selection manifest already written (write-once)")
    st = load()
    body = {"branch": branch, "chosen": {"row": rowkey, "arm": arm}, "backup": backup, "static": st["static"].get(rowkey),
            "prescreens": st["pre"], "extended": st["ext"], "fresh": st["fresh"], "anchors": st.get("anchors"), "throughput": st.get("throughput"),
            "ranking": "anchors: ascending bill, F before the challenger; throughput: highest q, then bill, F first", "sealed_utc": now()}
    raw = json.dumps(body, indent=1) + "\n"
    p.write_text(raw, newline="\n")
    (OUT / f"e76-selection-{branch}.sha256").write_text(hashlib.sha256(raw.encode()).hexdigest() + "  " + p.name + "\n", newline="\n")
    print("sealed", branch, rowkey, arm, hashlib.sha256(raw.encode()).hexdigest())


def band(binp, gate, rowkey, arm, out):
    st = load()
    row = st["static"][rowkey]
    wl = row["worst_loss"]
    states = [None] + sorted({0, 10, 23, wl})
    ticks = [i / 20 for i in range(-20, 21)]
    p = Path(out)
    t0 = time.time()
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        cs, need = cells(binp, gate, row, arm, X.CONFIRM, ticks, states, ("historical", "matched"), (row["G"], row["G"] - 1), pool, stop_first=True)
    keys = {(c["view"], c["lost"], c["tick"], c["seed"], c["active"]) for c in cs}
    res = {"row": rowkey, "arm": arm, "static": row, "states": states, "required": need, "cells_run": len(cs), "unique": len(keys) == len(cs),
           "complete": len(cs) == need, "pass_all": len(cs) == need and all(c["passes_e76"] for c in cs), "summary": summ(cs),
           "by_state": {f"{v} {'healthy' if l is None else f'lost {l}'} active {a}": summ([c for c in cs if c["view"] == v and c["lost"] == l and c["active"] == a])
                        for v in ("historical", "matched") for l in states for a in (row["G"], row["G"] - 1)
                        if any(c["view"] == v and c["lost"] == l and c["active"] == a for c in cs)},
           "elapsed_s": time.time() - t0, "utc": now()}
    import gzip
    gzip.open(p.with_suffix(".cells.json.gz"), "wt").write(json.dumps(cs))
    p.write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print("band", rowkey, arm, res["pass_all"], res["cells_run"], "/", need, json.dumps(res["summary"]), flush=True)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "challenger":
        challenger()
    elif c == "anchors":
        anchors(*sys.argv[2:5])
    elif c == "throughput":
        throughput(*sys.argv[2:5])
    elif c == "fresh":
        fresh(*sys.argv[2:6])
    elif c == "seal":
        seal(sys.argv[2], sys.argv[3], sys.argv[4], json.loads(sys.argv[5]) if len(sys.argv) > 5 else None)
    elif c == "band":
        band(*sys.argv[2:7])
    else:
        raise SystemExit(__doc__)
