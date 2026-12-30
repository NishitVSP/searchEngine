"""28F: runs/phase28f/summary.json from the committed job-4 aggregates (recomputed locally), the E70 result and its
phase-1 log, and the registered forecast reader (REGISTRY-28F.md). Refuses absent, non-finite or substituted values;
records unmet preconditions as blocked or not_triggered with the reason; never fills a controlled endpoint from the
native fallback.

  e28f_summary.py            write runs/phase28f/summary.json
  e28f_summary.py --check    recompute and compare with the committed file
"""
import hashlib
import json
import math
import os
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28f"
sys.path.insert(0, str(ROOT / "python"))


class Refused(ValueError):
    pass


def j(rel):
    f = P / rel
    return json.loads(f.read_text()) if f.exists() else None


def digest(rel):
    return hashlib.sha256((P / rel).read_bytes()).hexdigest()


def finite(v, what):
    if v is None:
        raise Refused(f"absent: {what}")
    if isinstance(v, bool):
        return int(v)
    if not isinstance(v, (int, float)) or not math.isfinite(v):
        raise Refused(f"non-finite: {what} = {v!r}")
    return v


def e69_local():
    """Recompute the job-4 evaluation from the committed per-cell aggregates with the current accounting code."""
    if not (P / "e69/meta.json").exists():
        return None
    os.environ.setdefault("E69_REG", "docs/registry-28f.json")
    import e69_account as A
    R = P / "e69"
    meta, cal, br = A.read(R / "meta.json"), A.read(R / "calibration.json"), A.read(R / "branch.json")
    cells = {p.stem: A.read(p) for p in R.glob("*-*-*.json") if p.stem.split("-")[0] in ("measure", "load")}
    audits = {p.stem: A.read(p) for p in R.glob("audit-*.json")}
    return A.evaluate(meta, cells, audits, cal, br), cal, br


def endpoints():
    out, why = {}, {}
    ev = e69_local()
    if ev is None:
        for k in ("S%02d" % i for i in range(1, 18)):
            why[k] = ("pending", "job 4 not ingested")
    else:
        e, cal, br = ev
        b = e["branch"]
        acc = e["accounting"]["primary_valid"]
        co = e["cohorts"]
        out["S01"] = cal.get("max_direct_leaf_rel_error")
        out["S02"] = cal.get("max_mmap_leaf_guest_rel_error")
        out["S03"] = e["correctness"]["violations"] + len(e["invalid"])
        ref = "B1" if b == "controlled" else "DH"

        def med_ratio(k):
            v = []
            for c in ("measure", "load"):
                xs = [blk[ref][k] / blk[ref]["leaf"] for blk in co[c]["blocks"] if ref in blk and blk[ref]["leaf"] > 0]
                v.append(st.median(xs))
            return max(v)
        if not acc:
            for k in ("S04", "S05", "S06", "S08", "S11", "S12", "S13", "S14", "S15", "S16", "S17"):
                why[k] = ("blocked", "primary accounting not valid on job 4 (byte-dependent endpoint)")
        else:
            if cal.get("stacked"):
                out["S05"] = med_ratio("legacy"); why["S04"] = ("not_triggered", "stacked topology (S04 is plain-only)")
            else:
                out["S04"] = med_ratio("legacy"); why["S05"] = ("not_triggered", "plain topology (S05 is stacked-only)")
        if b == "controlled":
            pr = lambda name, k: max(co[c]["pairs"][name][k] for c in ("measure", "load"))
            ab = lambda arm: [co[c]["absolute"][arm]["leaf"] for c in ("measure", "load")]
            out["S07"] = pr("B1/A", "paid")
            out["S09"] = max(pr("D1/B1", "p99"), pr("F1/E", "p99"))
            out["S10"] = max(pr("D1/B1", "paid"), pr("F1/E", "paid"))
            if acc:
                out["S06"] = max(ab("B1"))
                out["S08"] = max(pr("D1/B1", "leaf"), pr("F1/E", "leaf"))
                out["S11"] = pr("C/B1", "leaf")
                out["S12"] = pr("E/B1", "leaf")
                out["S13"] = pr("F1/D1", "leaf")
                out["S14"] = max(ab("D1") + ab("F1"))
                import e66_capacity as C
                ratio = max(max(pr("D1/A", "process"), pr("F1/A", "process")), .8371938116641807)
                out["S16"] = int(C.disk(48, 75, out["S14"], C.REPAIR_Q3)["fits"] and max(C.cpu(48, 75, ratio).values()) < 1)
                out["S17"] = int(C.disk(50, 100, out["S14"], C.REPAIR_Q3)["fits"] and max(C.cpu(50, 100, ratio).values()) < 1)
            why["S15"] = ("not_triggered", "controlled branch ran (S15 is native-only)")
        else:
            for k in ("S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S16", "S17"):
                why.setdefault(k, ("not_triggered", f"branch {b}: no controlled readahead arms (native arms cannot fill controlled endpoints)"))
            if b == "native" and acc:
                out["S15"] = max(co[c]["pairs"]["DL/DH"]["leaf"] for c in ("measure", "load"))
            else:
                why.setdefault("S15", ("not_triggered", f"branch {b}"))
    e70, log = j("e70.json"), j("e70-phase1.json")
    if e70 is None or log is None:
        for k in ("Q%02d" % i for i in range(1, 8)):
            why[k] = ("pending", "E70 not evaluated")
    else:
        e67 = json.loads((ROOT / "runs/phase28d/e67-tall.json").read_text())
        out["Q01"] = sum(c["numerator_differences"] for c in log["exhaustive_checks"]) + int(abs(e70["mrr"]["J"] - e67["B_mrr"]) > 1e-12) \
            + int(not all(c["mass_identity"] for c in log["exhaustive_checks"]))
        out["Q02"] = log["features"]["share_displaced"]
        out["Q03"] = e70["changed_top10_global_local"]
        out["Q04"] = e70["diffs"]["Global-J"]["mean"]
        out["Q05"] = e70["diffs"]["Global-Local"]["mean"]
        out["Q06"] = e70["diffs"]["Global-Rank"]["mean"]
        out["Q07"] = e70["diffs"]["Global-J"]["wins"]
    return out, why, ev


def build():
    reg = json.loads((ROOT / "docs/registry-28f.json").read_text())
    vals, why, ev = endpoints()
    fc = {}
    for f in reg["forecasts"]:
        i = f["id"]
        if i in vals:
            v = finite(vals[i], f["path"])
            ok = f["lo"] <= v <= f["hi"]
            fc[i] = {"path": f["path"], "value": v, "lo": f["lo"], "hi": f["hi"], "status": "held" if ok else "missed"}
            if not ok:
                fc[i]["direction"] = "below" if v < f["lo"] else "above"
        elif i in why:
            fc[i] = {"path": f["path"], "status": why[i][0], "reason": why[i][1]}
        else:
            raise Refused(f"absent: {i} has neither a value nor a recorded reason")
    S = {"round": "28F/28G", "registration": "cb99cb9", "forecasts": fc,
         "forecast_tally": {s: sum(v["status"] == s for v in fc.values()) for s in ("held", "missed", "blocked", "not_triggered", "pending")},
         "sources_sha256": {r: digest(r) for r in ("e70.json", "e70-phase1.json") if (P / r).exists()}}
    if ev is not None:
        e, cal, br = ev
        S["e69"] = {"branch": e["branch"], "complete": e["complete"], "invalid": e["invalid"], "correctness": e["correctness"],
                    "accounting": e["accounting"], "gates": e["gates"], "calibration": cal}
    return S


def check():
    pub = json.loads((P / "summary.json").read_text())
    S = build()
    for k, v in pub["forecasts"].items():
        w = S["forecasts"].get(k)
        if w is None or w.get("status") != v.get("status") or w.get("value") != v.get("value"):
            raise Refused(f"substituted or changed: {k}")
    for r, h in pub["sources_sha256"].items():
        if digest(r) != h:
            raise Refused(f"source changed: {r}")
    return S


if __name__ == "__main__":
    if "--check" in sys.argv:
        print("ok", json.dumps(check()["forecast_tally"]))
    else:
        S = build()
        (P / "summary.json").write_text(json.dumps(S, indent=1) + "\n", newline="\n")
        print(json.dumps(S["forecast_tally"]))
        for k, v in S["forecasts"].items():
            print(k, v["status"], v.get("value"), v.get("reason", ""))
