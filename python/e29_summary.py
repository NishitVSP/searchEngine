"""Round 29 summary (REGISTRY-29.md): runs/phase29/summary.json from the committed round-29 aggregates; forecasts
P01-P38 scored by the registered rules; the labelled evidence table used by the demo, the page and the reports.
--check recomputes everything and compares it with the committed summary.
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "runs/phase29"


def load(name):
    p = D / name
    return json.loads(p.read_text()) if p.exists() else None


def at(d, path):
    for k in path.split("."):
        if d is None or k not in d:
            return None
        d = d[k]
    return d


def wire(tr, row, plan, state, pol, S, field):
    vals = []
    for k, x in (tr or {}).get("captures", {}).items():
        t = k.split()
        if len(t) == 7 and t[0] == row and t[1] == plan and t[2] == state and t[3] == pol and t[5] == "busy" and int(t[6]) == S and x.get("valid"):
            vals.append(x[field])
    return max(vals) if vals else None


def band_code(name):
    b = load(f"e83-band-{name}.json")
    return None if b is None else b["code"]


def build():
    reg = json.loads((ROOT / "docs/registry-29.json").read_text())
    t79, pil, liv, flt, geo = load("e79-tests.json"), load("e79-pilot.json"), load("e80-live.json"), load("e80-faults.json"), load("e81-geometry.json")
    tr, d75, bands = load("e82-transport.json"), load("e83-d75-panel.json"), load("bands.json")
    scr = {n: load(f"e83-screen-{n}.json") for n in ("D50-C0-V", "A50-C0-V", "D70-C0-V", "A50-C0-A", "D70-C0-A", "D50-C0-A-Vpairs")}
    e84 = {n: load(f"e84-{n}.json") for n in ("D50", "A50", "D75b")}
    Sq = (geo or {}).get("gaps", {}).get("52 D32", {}).get("quota", {}).get("S_ns")
    v = {
        "gate": {"reference_errors": at(t79, "reference_errors"), "bracket_errors": at(t79, "bracket_errors")},
        "pilot": {r: {"v_pass": at(pil, f"rows.{r}.V.pass"), "v_over_a": at(pil, f"rows.{r}.V_over_A.median"), "v_over_c": at(pil, f"rows.{r}.V_over_C.median"),
                      "v_over_w": at(pil, f"rows.{r}.V_over_W.median")} | ({"v_specific": at(pil, "v_specific_pilot")} if r == "A50" else {}) for r in ("D50", "A50", "D70")},
        "live": {"real_reply_errors": at(liv, "real_reply_errors"), "silent_faults": at(flt, "silent_faults"),
                 "D50": {"v_mean_b_ms": at(liv, "rows.D50.v_mean_b_ms_max")}, "D70": {"v_overshoot_p99_ms": at(liv, "rows.D70.v_o_p99_pooled_ms")}},
        "geometry": {"valid_states": at(geo, "summary.valid_states"), "max_window_excess_calls": at(geo, "summary.max_window_excess_calls"),
                     "H52": {"gap_ms": at(geo, "summary.H52_gap_ms"), "healthy_contact_ratio": at(geo, "summary.H52_healthy_contact_ratio")},
                     "H46": {"gap_ms": at(geo, "summary.H46_gap_ms")}},
        "wire": {"D50": {"c0": {"mean_b_ms": wire(tr, "D50", "C0", "h", "V", 11141758, "mean_b_ms")}},
                 "D75": {"quota": {"mean_b_ms": wire(tr, "D75", "quota", "h", "V", Sq, "mean_b_ms") if Sq else None,
                                   "mean_bytes": wire(tr, "D75", "quota", "h", "V", Sq, "mean_bytes") if Sq else None,
                                   "max_mean_excess_ms": max([x for x in (wire(tr, "D75", "quota", st, "V", Sq, "mean_excess_ms") for st in ("h", "26", "4")) if x is not None], default=None) if Sq else None}},
                 "logical_errors": at(tr, "logical_errors")},
        "order": {"D75": {"quota_over_spread": at(d75, "order.quota_over_spread.median"), "quota_over_shuffle": at(d75, "order.quota_over_shuffle.median"),
                          "specific_pilot": at(d75, "ordering_gate")}},
        "screen": {"D50": {"c0_successes": at(scr["D50-C0-V"], "grids.anchor80.pass")}, "A50": {"c0_successes": at(scr["A50-C0-V"], "grids.anchor80.pass")},
                   "D70": {"c0_successes": at(scr["D70-C0-V"], "grids.anchor80.pass")}, "D75": {"quota_upper_p99_s": at(d75, "quota_upper_p99_median_s")}},
        "band": {r: {"primary_pass": first_band(bands, r)} for r in ("D50", "A50", "D70", "D75")},
        "stress": {"D50": {"disk45_successes": at(e84["D50"], "fixed.disk_4500.pass"), "cache30_successes": at(e84["D50"], "fixed.cache_30.pass"),
                           "ack3_successes": at(e84["D50"], "fixed.timing_plus_3ms.pass")}},
    }
    fc = []
    for f in reg["forecasts"]:
        x = at(v, f["path"])
        st = "untriggered" if x is None else ("held" if f["lo"] <= x <= f["hi"] else "missed")
        fc.append({"id": f["id"], "path": f["path"], "kind": f["kind"], "value": x, "lo": f["lo"], "hi": f["hi"], "status": st})
    counts = {s: sum(1 for f in fc if f["status"] == s) for s in ("held", "missed", "untriggered")}
    extra = {"cost": load("e82-cost.json"), "replica": load("e80-replica.json"), "q100": {k: x for k, x in (load("e84-q100.json") or {}).items() if k != "rows"},
             "transport_faults": load("e82-faults.json"), "affinity": load("e82-affinity.json"), "live_faults_ok": at(flt, "all_ok"),
             "e84": {n: ({"fixed": {k: {kk: x.get(kk) for kk in ("pass", "of", "median_p99_s", "excluded", "kind")} for k, x in d["fixed"].items()},
                          "recalibration": d["recalibration"], "bandwidth": d.get("bandwidth")} if d else None) for n, d in e84.items()},
             "geometry_panel": {k: at(d75, f"own.{k}.summary.pass") for k in ("C0_own", "quota_oldS", "quota_own", "spread_own", "shuffle_own")} if d75 else None}
    extra["v_saturated_check"] = v_saturated()
    return {"round": "29", "values": v, "extra": extra, "forecasts": fc, "counts": counts, "evidence_table": evidence(pil, scr, bands, d75), "bands": bands}


def v_saturated():
    """Optional 8.3(2): on the old E78 ACK arrays, V's predicted saturated interval S + mean((b - B)+) against a
    saturated virtual replay over three repetitions, and a 6-row worked trace."""
    import e79_gate as G
    with gzip.open(ROOT / "runs/phase28l/e78-busy-deltas.json.gz", "rt", encoding="utf-8") as g:
        pairs = json.loads(g.read())["pairs"]
    S = {"D32_50": 11141758, "A1_50": 13611053, "D32_70": 9875697}
    out = {}
    for row, d in pairs.items():
        pr = [tuple(x) for sd in sorted(d) for x in d[sd]]
        B = S[row] // 3
        pred = G.saturated_interval("V", S[row], pr)
        obs, rows = G.busy_virtual(S[row], B, pr, 3 * len(pr))
        out[row] = {"predicted_ns": pred, "observed_ns": obs, "rel_diff": abs(obs - pred) / pred,
                    "trace6": [{"j": j, "e": x[1], "earliest": x[2], "write": x[3], "ack": x[4], "v": x[5]} for j, x in enumerate(rows[:6])]}
    return out


def first_band(bands, row):
    """The first sealed main band attempt for the row (its registered primary), by attempt order."""
    if not bands:
        return None
    for a in bands["attempts"]:
        if a.get("row") == row and a.get("role", "primary") == "primary":
            return a.get("code")
    return None


def evidence(pil, scr, bands, d75):
    rows = []
    usd = {"D50": 26998.11, "A50": 26998.11, "D70": 29501.67, "D75": 29501.67}
    q = {"D50": 50, "A50": 50, "D70": 70, "D75": 75}
    fleet = {"D50": "46+8", "A50": "46+8", "D70": "52+9", "D75": "52+9"}
    old = {"D50": ("4,100/4,100", .399), "A50": ("4,100/4,100", .868), "D70": ("4,100/4,100", .704)}
    l28 = {"D50": ("4,100/4,100", .454, "band passed"), "A50": ("48/80", 1.291, "screen failed: p99 > 1 s"), "D70": ("56/80", 1.212, "screen failed: p99 > 1 s")}
    for r in ("D50", "A50", "D70"):
        rows.append({"row": r, "fleet": fleet[r], "usd": usd[r], "q": q[r], "timing": "ideal S (28J)", "cells": old[r][0], "worst_p99_s": old[r][1], "status": "band passed", "evidence": "simulated"})
        rows.append({"row": r, "fleet": fleet[r], "usd": usd[r], "q": q[r], "timing": "28L real ACK, strict A", "cells": l28[r][0], "worst_p99_s": l28[r][1], "status": l28[r][2], "evidence": "simulated + measured laptop"})
        if pil:
            x = pil["rows"][r]["V"]
            rows.append({"row": r, "fleet": fleet[r], "usd": usd[r], "q": q[r], "timing": "V, frozen 28L pairs (pilot)", "cells": f"{x['pass']}/{x['of']}", "worst_p99_s": round(x["worst_p99_s"], 3),
                         "status": "screen passed" if x["pass"] == x["of"] else "screen failed", "evidence": "simulated + measured laptop"})
        s = scr.get(f"{r}-C0-V")
        if s and "anchor80" in s["grids"]:
            g = s["grids"]["anchor80"]
            rows.append({"row": r, "fleet": fleet[r], "usd": usd[r], "q": q[r], "timing": "V, owner transport (E82)", "cells": f"{g['pass']}/{g['cells']}", "worst_p99_s": round(g["worst_p99_s"], 3),
                         "status": "screen passed" if g["pass"] == g["cells"] == g["required"] else ("screen failed: " + reason(g["first_fail"])), "evidence": "simulated + measured laptop"})
    for a in (bands or {}).get("attempts", []):
        b = load(f"e83-band-{a['name']}.json")
        if not b:
            continue
        r = b["branch"]["row"]
        rows.append({"row": r, "fleet": f"{row_H(r)}+{b['branch']['G']}", "usd": usd_of(r, b["branch"]["G"]), "q": row_q(r), "timing": f"{b['branch']['policy']}, {b['branch']['plan']}, {b['branch']['source']}",
                     "cells": f"{b['cells_run']}/{b['required']}", "worst_p99_s": round(b["summary"]["worst_p99_s"], 3),
                     "status": "band passed" if b["code"] == 1 else ("band rejected: " + reason(b["summary"].get("first_fail")) if b["code"] == 0 else "band unfinished"),
                     "evidence": "simulated + measured laptop"})
    return rows


def reason(ff):
    if not ff:
        return "incomplete"
    why = []
    if ff.get("p99") and ff["p99"] > 1000:
        why.append("p99 > 1 s")
    if ff.get("judge_p99") and ff["judge_p99"] >= 250:
        why.append("judge p99 >= .25 s")
    if ff.get("gate_util") and ff["gate_util"] >= 1:
        why.append("gate load >= 1")
    if ff.get("growing") or ff.get("admit_growing"):
        why.append("growth")
    return ", ".join(why) or "E73 gate"


def row_H(r):
    reg = json.loads((ROOT / "docs/registry-29.json").read_text())["rows"]
    return reg[r]["H"] if r in reg else {"D65": 52, "D60": 52, "A50_48": 48, "D50_467": 46, "D77": 52, "D80": 52}[r]


def row_q(r):
    reg = json.loads((ROOT / "docs/registry-29.json").read_text())["rows"]
    return reg[r]["q"] if r in reg else {"D65": 65, "D60": 60, "A50_48": 50, "D50_467": 50, "D77": 77.5, "D80": 80}[r]


def usd_of(r, G):
    return (770379 + 36708 * row_H(r) + 30108 * G) / 100


def main():
    s = build()
    p = D / "summary.json"
    if "--check" in sys.argv:
        old = json.loads(p.read_text())
        if json.dumps(old, sort_keys=True) != json.dumps(s, sort_keys=True):
            raise SystemExit("summary differs from the recomputation")
        print("summary check ok", s["counts"])
        return
    p.write_text(json.dumps(s, indent=1) + "\n", newline="\n")
    print(json.dumps(s["counts"]))
    for f in s["forecasts"]:
        print(f["id"], f["status"], f["value"])


if __name__ == "__main__":
    main()
