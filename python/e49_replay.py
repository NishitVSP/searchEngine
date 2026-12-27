"""E49 (27B, REGISTRY-27B.md): C0 vs the 25C spread schedule during a known single index-host loss, on the frozen
25B traces (e34_replay.cell: E31 waves, E29 join, E20/E26 judge). Run in WSL; E31_POOL workers (390 MB each).

  e49_replay.py TRACES OUTDIR STAGE
    repro     toy kernels, 12 archived 25C primary cells and the five 27A 75 Q 46+9 historical cells, bit-identical
    judge     standalone judge guard at 70 misses/s, depth 160, no transfer, 30% cache, billed 9..12 (F17)
    screen75  75 Q/160 46+9: C0 healthy; lost 0, 23, 10 and the static worst owner under C0 and spread; historical,
              matched (0.722 / 0.611, SMT 1) and conservative (matched, policy + analysis unscaled) (F13, F14)
    stress    50 Q+3/160 combined stress (30% cache, SMT 1.15, no transfer): 46+9 then 46/48/50 x 10/11/12 by price
    q3grid    Q+3/160 at 52-60 q/s on 46 hosts, 8 / 9 / 10 billed, 40% cache; least costly passing judge count per load
    f18       46+9 healthy historical center grid, Q+3 at 50-60 q/s (F18)
    q100      100 Q/160 on 60+12 (and 62+12), C0 healthy, named losses C0 / spread
    choose    freeze the screen choices (sha256 printed) before any confirmation
    confirm   205-cell guards (seeds 49201-49205, 41 ticks of 1/20 about the center) for the frozen choices
Every stage writes OUTDIR/e49-STAGE.json (cells) and a summary; prices are comparison anchors (other lines held).
"""
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

SCREEN = (49101, 49102, 49103, 49104, 49105)
CONFIRM = (49201, 49202, 49203, 49204, 49205)
MF = {"Q3": 0.6864301388087396, "Q": 0.7224529097724414, "rep": 0.6108895337181456}
H_PRICE, G_PRICE = 367.08, 301.08
ANCHOR = {"50 Q+3 46+8": 26998.11, "75 Q 46+9": 27299.19, "100 Q 60+12": 33341.55}


def bill(q, hosts, billed):
    """Comparison anchor: the 27A quote of the same policy family, servers and judges at marginal prices; the q/s-
    dependent router line is unchanged between 50 and 100 q/s (3 hosts). Other lines held."""
    if q <= 60:
        return round(ANCHOR["50 Q+3 46+8"] + (hosts - 46) * H_PRICE + (billed - 8) * G_PRICE, 2)
    if q <= 75:
        return round(ANCHOR["75 Q 46+9"] + (hosts - 46) * H_PRICE + (billed - 9) * G_PRICE, 2)
    return round(ANCHOR["100 Q 60+12"] + (hosts - 60) * H_PRICE + (billed - 12) * G_PRICE, 2)


def base(traces, pol, q, cache, billed, conv="historical", smt_hist=1.31):
    import queue25a as QA
    rate = round(2 * q * (1 - cache), 4)
    b = {"traces": traces, "arm": "U" if pol == "Q3" else "UQ", "rep": pol, "rate": rate, "billed": billed, "cache": cache,
         "smt": smt_hist, "schedule": "C0", "transfer": "full", "scenario": "C", "workers_fixed": QA.workers_at(rate, cache)}
    if conv in ("matched", "conservative"):
        b |= {"smt": 1.0, "mult_first": MF[pol], "mult_rep": MF["rep"]}
        if conv == "conservative":
            b["mf_arm_only"] = True
    return b


def run_cells(cells):
    from multiprocessing import Pool
    import e34_replay as E
    with Pool(int(os.environ.get("E31_POOL", "4"))) as pool:
        return pool.map(E.cell, cells, chunksize=1)


def summarize(res):
    g = defaultdict(list)
    for c in res:
        g[c["label"]].append(c)
    mean = lambda v: sum(v) / len(v)
    return {lab: {"pass": sum(c["passes"] for c in v), "cells": len(v), "mean_p99": mean([c["p99"] for c in v]),
                  "worst_p99": max(c["p99"] for c in v), "worst_judge_p99": max(c["judge_p99"] for c in v),
                  "max_util": max(c["max_host_util"] for c in v), "mean_first_contacts": mean([c["first_contacts_mean"] for c in v]),
                  "any_growing": any(c["growing"] for c in v)} for lab, v in g.items()}


def save(outdir, stage, res, extra=None):
    s = summarize(res)
    doc = {"stage": stage, "summary": s, "cells": res} | (extra or {})
    Path(outdir, f"e49-{stage}.json").write_text(json.dumps(doc, indent=1) + "\n", newline="\n")
    for lab, v in s.items():
        print(f"{lab:58s} pass {v['pass']}/{v['cells']} mean p99 {v['mean_p99']:7.1f} worst {v['worst_p99']:7.1f} "
              f"judge {v['worst_judge_p99']:6.1f} util {v['max_util']:.3f} contacts {v['mean_first_contacts']:.2f}", flush=True)
    return s


def static_worst(H):
    import json as _j
    d = _j.loads((ROOT / "runs/phase27b/e49-capacity.json").read_text())
    for k, v in d["rows"].items():
        if k.startswith(f"75 Q {H} ") and k.endswith("direct"):
            return v["C0 | worst"]["lost"], v["spread | worst"]["lost"]
    return None, None


def repro(traces, outdir):
    import gzip
    import e31_replay as ER
    import e34_replay as E
    ER.checks_stdlib()
    old = json.loads(gzip.open(ROOT / "runs/phase25c/replay-primary.json.gz").read())["cells"][:12]
    keys = ("hosts", "seed", "rate", "schedule", "lost", "mult", "smt", "outside_ms", "billed", "scenario", "arm", "transfer", "cache")
    specs = [{k: c[k] for k in keys if c.get(k) is not None} | {"traces": traces} for c in old]
    new = run_cells(specs)
    d25 = max(abs(a["p99"] - b["p99"]) + abs(a["mean_busy_s"] - b["mean_busy_s"]) for a, b in zip(new, old))
    same25 = all(a["passes"] == b["passes"] for a, b in zip(new, old))
    o27 = [c for c in json.loads((ROOT / "runs/phase27a/e45-screen-historical.json").read_text()) if c["label"] == "historical 75 Q 46+9"]
    s27 = [base(traces, "Q", 75, .40, 9) | {"hosts": 46, "seed": c["seed"], "label": "x"} for c in o27]
    n27 = run_cells(s27)
    d27 = max(abs(a["p99"] - b["p99"]) for a, b in zip(n27, o27))
    res = {"toy_kernels": True, "e34_cells": len(new), "e34_max_abs_diff": d25, "e34_decisions_identical": same25,
           "e45_cells": len(n27), "e45_max_abs_p99_diff_ms": d27,
           "reproduces": same25 and d25 <= 1e-8 and d27 <= 1e-8}
    Path(outdir, "e49-repro.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res))


def judge(traces, outdir):
    import queue25a as QA
    from multiprocessing import Pool
    out = []
    with Pool(int(os.environ.get("E31_POOL", "4"))) as pool:
        memo = QA.Memo(pool)
        for billed in (9, 10, 11, 12):
            ok, fail, cells = QA.guard(memo, 160, "none", 70.0, billed, 0.30)
            out.append({"billed": billed, "passes": ok, "first_fail": fail, "cells": len(cells)})
            print("judge", billed, ok, fail, len(cells), flush=True)
    first = next((x["billed"] for x in out if x["passes"]), 13)
    res = {"guard": "standalone, depth 160, no transfer, center 70 misses/s, 30% cache (queue25a.guard)", "tried": out,
           "first_passing_billed": first, "forecast_27B-F17": first}
    Path(outdir, "e49-judge.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")


def screen75(traces, outdir):
    import e31_replay as ER
    c0w, spw = static_worst(46)
    losses = sorted({0, 23, 10} | {x for x in (c0w, spw) if x is not None})
    cells = []
    for conv in ("historical", "matched", "conservative"):
        b = base(traces, "Q", 75, .40, 9, conv) | {"hosts": 46}
        for sd in SCREEN:
            cells.append(b | {"seed": sd, "label": f"{conv} 75Q 46+9 healthy C0"})
            for lost in losses:
                for sch in ("C0", "spread"):
                    cells.append(b | {"seed": sd, "lost": lost, "schedule": sch, "label": f"{conv} 75Q 46+9 lost {lost} {sch}"})
    res = run_cells(cells)
    s = save(outdir, "screen75", res, {"losses": losses, "static_worst": {"C0": c0w, "spread": spw},
                                         "named_losses_46": ER.named_losses(46)})
    h = lambda lab: s[f"historical 75Q 46+9 {lab}"]
    f13 = h("lost 0 spread")["mean_p99"] / h("lost 0 C0")["mean_p99"]
    reg = {f"lost {l}": {conv: s[f"{conv} 75Q 46+9 lost {l} spread"]["mean_p99"] / s[f"{conv} 75Q 46+9 lost {l} C0"]["mean_p99"] - 1
                         for conv in ("historical", "matched", "conservative")} for l in losses}
    contacts = {f"lost {l}": s[f"matched 75Q 46+9 lost {l} spread"]["mean_first_contacts"] / s[f"matched 75Q 46+9 lost {l} C0"]["mean_first_contacts"] - 1
                for l in losses}
    extra = {"forecast_27B-F13": f13, "forecast_27B-F14": h("lost 0 spread")["pass"], "p99_regression_spread_vs_C0": reg,
             "extra_first_contacts_spread_vs_C0": contacts}
    doc = json.loads(Path(outdir, "e49-screen75.json").read_text()) | extra
    Path(outdir, "e49-screen75.json").write_text(json.dumps(doc, indent=1) + "\n", newline="\n")
    print(json.dumps(extra, indent=1))


def stress(traces, outdir):
    import e31_replay as ER
    rows = sorted(((h, b) for h in (46, 48, 50) for b in (10, 11, 12)), key=lambda x: (bill(50, *x), x))
    cells = []
    nl = {h: ER.named_losses(h) for h in (46, 48, 50)}
    b9 = base(traces, "Q3", 50, .30, 9, smt_hist=1.15) | {"hosts": 46, "transfer": "none"}
    for sd in SCREEN:
        cells.append(b9 | {"seed": sd, "lost": 0, "label": "stress 46+9 lost 0 C0"})
        cells.append(b9 | {"seed": sd, "lost": 0, "schedule": "spread", "label": "stress 46+9 lost 0 spread"})
    for h, bl in rows:
        b = base(traces, "Q3", 50, .30, bl, smt_hist=1.15) | {"hosts": h, "transfer": "none"}
        for sd in SCREEN:
            cells.append(b | {"seed": sd, "lost": 0, "schedule": "spread", "label": f"stress {h}+{bl} lost 0 spread"})
            cells.append(b | {"seed": sd, "lost": 0, "label": f"stress {h}+{bl} lost 0 C0"})
            cells.append(b | {"seed": sd, "label": f"stress {h}+{bl} healthy C0"})
            for lost in sorted({nl[h]["hot_bank0"], nl[h]["hot_bank1"], nl[h]["light"]} - {0}):
                cells.append(b | {"seed": sd, "lost": lost, "schedule": "spread", "label": f"stress {h}+{bl} lost {lost} spread"})
    res = run_cells(cells)
    s = save(outdir, "stress", res, {"order": [f"{h}+{b}" for h, b in rows], "named_losses": nl,
                                     "bills": {f"{h}+{b}": bill(50, h, b) for h, b in rows}})
    cheapest = None
    for h, bl in rows:
        labs = [k for k in s if k.startswith(f"stress {h}+{bl} ") and (k.endswith("spread") or k.endswith("healthy C0"))]
        if labs and all(s[k]["pass"] == s[k]["cells"] for k in labs):
            cheapest = f"{h}+{bl}"
            break
    f16 = s.get("stress 46+10 lost 0 spread", {}).get("pass")
    extra = {"cheapest_passing_spread_incident": cheapest, "cheapest_bill": bill(50, *map(int, cheapest.split("+"))) if cheapest else None,
             "forecast_27B-F16": f16}
    doc = json.loads(Path(outdir, "e49-stress.json").read_text()) | extra
    Path(outdir, "e49-stress.json").write_text(json.dumps(doc, indent=1) + "\n", newline="\n")
    print(json.dumps(extra))


def q3grid(traces, outdir):
    import e31_replay as ER
    nl = ER.named_losses(46)
    losses = sorted({nl["hot_bank0"], nl["hot_bank1"], nl["light"], 0, 23, 10})
    cells = []
    for q in (52, 54, 56, 58, 60):
        for bl in (8, 9, 10):
            b = base(traces, "Q3", q, .40, bl) | {"hosts": 46}
            for sd in SCREEN:
                cells.append(b | {"seed": sd, "label": f"Q3 {q} 46+{bl} healthy C0"})
                for lost in losses:
                    cells.append(b | {"seed": sd, "lost": lost, "schedule": "spread", "label": f"Q3 {q} 46+{bl} lost {lost} spread"})
    res = run_cells(cells)
    s = save(outdir, "q3grid", res, {"losses": losses})
    best = {}
    for q in (52, 54, 56, 58, 60):
        for bl in (8, 9, 10):
            labs = [k for k in s if k.startswith(f"Q3 {q} 46+{bl} ")]
            if all(s[k]["pass"] == s[k]["cells"] for k in labs):
                best[str(q)] = {"billed": bl, "bill": bill(q, 46, bl), "per_million": round(bill(q, 46, bl) / (2.592 * q), 2)}
                break
    doc = json.loads(Path(outdir, "e49-q3grid.json").read_text()) | {"least_costly_passing": best,
                                                                       "highest_screened_q3": max(map(int, best), default=None)}
    Path(outdir, "e49-q3grid.json").write_text(json.dumps(doc, indent=1) + "\n", newline="\n")
    print(json.dumps(doc["least_costly_passing"]))


def f18(traces, outdir):
    cells = []
    for q in (50, 52, 54, 56, 58, 60):
        b = base(traces, "Q3", q, .40, 9) | {"hosts": 46}
        for sd in SCREEN:
            cells.append(b | {"seed": sd, "label": f"F18 Q3 {q} 46+9 healthy"})
    res = run_cells(cells)
    s = save(outdir, "f18", res)
    ok = [q for q in (50, 52, 54, 56, 58, 60) if s[f"F18 Q3 {q} 46+9 healthy"]["pass"] == 5]
    high = max(ok) if ok else None
    doc = json.loads(Path(outdir, "e49-f18.json").read_text()) | {"highest_passing": high, "forecast_27B-F18": high,
                                                                   "note": "CPU / queue diagnostic only (no disk), not a supported capacity"}
    Path(outdir, "e49-f18.json").write_text(json.dumps(doc, indent=1) + "\n", newline="\n")


def named(H):
    """e31_replay.named_losses' rule on the E24 pairs (its E29 rotation plan is illegal above 60 hosts)."""
    import e34_plan as P
    from collections import Counter
    pairs, _ = P.e24_pairs(H)
    own = Counter(h for pr in pairs for h in pr)
    half = H // 2
    return {"hot_bank0": min(range(half), key=lambda h: (-own[h], h)), "hot_bank1": min(range(half, H), key=lambda h: (-own[h], h)),
            "light": min(range(H), key=lambda h: (own[h], h))}


def q100(traces, outdir):
    cells = []
    for h in (60, 62):
        nl = named(h)
        losses = sorted({nl["hot_bank0"], nl["hot_bank1"], nl["light"], 0})
        b = base(traces, "Q", 100, .40, 12) | {"hosts": h}
        for sd in SCREEN:
            cells.append(b | {"seed": sd, "label": f"100Q {h}+12 healthy C0"})
            for lost in losses:
                for sch in ("C0", "spread"):
                    cells.append(b | {"seed": sd, "lost": lost, "schedule": sch, "label": f"100Q {h}+12 lost {lost} {sch}"})
    res = run_cells(cells)
    save(outdir, "q100", res, {"bills": {"60+12": bill(100, 60, 12), "62+12": bill(100, 62, 12)}})


def choose(traces, outdir):
    """Freeze the confirmation choices from the screens only (no confirmation output read); print the sha256."""
    s75 = json.loads(Path(outdir, "e49-screen75.json").read_text())
    st = json.loads(Path(outdir, "e49-stress.json").read_text())
    qg = json.loads(Path(outdir, "e49-q3grid.json").read_text())
    losses75 = s75["losses"]
    ch = {"75Q_46+9_spread_incident": {"pol": "Q", "q": 75, "cache": .40, "hosts": 46, "billed": 9,
                                       "states": [None] + losses75 if all(s75["summary"][f"historical 75Q 46+9 lost {l} spread"]["pass"] == 5 for l in losses75) else None},
          "stress_50Q3": st.get("cheapest_passing_spread_incident"),
          "highest_screened_Q3": qg.get("highest_screened_q3"), "q3_best": qg.get("least_costly_passing")}
    blob = json.dumps(ch, sort_keys=True).encode()
    ch["sha256"] = hashlib.sha256(blob).hexdigest()
    Path(outdir, "e49-choices.json").write_text(json.dumps(ch, indent=1) + "\n", newline="\n")
    print(json.dumps(ch))


def guard_cells(b, label, center):
    return [b | {"seed": sd, "rate": round(center + i / 20, 4), "label": label} for i in range(-20, 21) for sd in CONFIRM]


def confirm(traces, outdir, which="all"):
    import e31_replay as ER
    ch = json.loads(Path(outdir, "e49-choices.json").read_text())
    blob = json.dumps({k: v for k, v in ch.items() if k != "sha256"}, sort_keys=True).encode()
    assert hashlib.sha256(blob).hexdigest() == ch["sha256"], "choices changed after freezing"
    cells = []
    c = ch["75Q_46+9_spread_incident"]
    if which in ("all", "75") and c["states"]:
        b = base(traces, "Q", 75, .40, 9) | {"hosts": 46}
        for lost in c["states"]:
            bb = b | ({"lost": lost, "schedule": "spread"} if lost is not None else {})
            cells += guard_cells(bb, f"confirm 75Q 46+9 {'healthy C0' if lost is None else f'lost {lost} spread'}", b["rate"])
    if which in ("all", "stress") and ch["stress_50Q3"]:
        h, bl = map(int, ch["stress_50Q3"].split("+"))
        nl = ER.named_losses(h)
        b = base(traces, "Q3", 50, .30, bl, smt_hist=1.15) | {"hosts": h, "transfer": "none"}
        for lost in [None] + sorted({0, nl["hot_bank0"], nl["hot_bank1"], nl["light"]}):
            bb = b | ({"lost": lost, "schedule": "spread"} if lost is not None else {})
            cells += guard_cells(bb, f"confirm stress {h}+{bl} {'healthy C0' if lost is None else f'lost {lost} spread'}", b["rate"])
    if which == "q3amend":      # amendment (attempts.json, before any confirmation output): disk-passing highest
        q, bl = 58, 8
        b = base(traces, "Q3", q, .40, bl) | {"hosts": 46}
        for lost in [None] + sorted({0, 23, 10}):
            bb = b | ({"lost": lost, "schedule": "spread"} if lost is not None else {})
            cells += guard_cells(bb, f"confirm Q3 {q} 46+{bl} {'healthy C0' if lost is None else f'lost {lost} spread'}", b["rate"])
    if which in ("all", "q3") and ch["highest_screened_Q3"]:
        q = ch["highest_screened_Q3"]
        bl = ch["q3_best"][str(q)]["billed"]
        nl = ER.named_losses(46)
        b = base(traces, "Q3", q, .40, bl) | {"hosts": 46}
        for lost in [None] + sorted({0, 23, 10}):
            bb = b | ({"lost": lost, "schedule": "spread"} if lost is not None else {})
            cells += guard_cells(bb, f"confirm Q3 {q} 46+{bl} {'healthy C0' if lost is None else f'lost {lost} spread'}", b["rate"])
    res = run_cells(cells)
    save(outdir, f"confirm-{which}", res, {"choices_sha256": ch["sha256"]})


if __name__ == "__main__":
    traces, outdir, stage = sys.argv[1:4]
    Path(outdir).mkdir(parents=True, exist_ok=True)
    f = {"repro": repro, "judge": judge, "screen75": screen75, "stress": stress, "q3grid": q3grid, "f18": f18, "q100": q100,
         "choose": choose, "confirm": confirm}[stage]
    f(traces, outdir, *sys.argv[4:])
