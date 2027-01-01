"""28K summary (REGISTRY-28J.md): runs/phase28j/summary.json from the committed 28J outputs; forecasts J01-J30 scored.

  e28j_summary.py            write the summary
  e28j_summary.py --check    recompute and compare with the committed summary (CI)
Every value is read from a result file and recomputed where the file carries the raw per-seed or per-cell numbers.
"""
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28j"


def j(name):
    p = P / name
    return json.loads(p.read_text()) if p.exists() else None


def put(d, path, v):
    ks = path.split(".")
    for k in ks[:-1]:
        d = d.setdefault(k, {})
    d[ks[-1]] = v


def get(d, path):
    for k in path.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def ratio(a, b):
    return median([x / y for x, y in zip(a, b)])


def build():
    s = {"round": "28K", "kind": "simulated unless a key says measured; 6,000 MB/s per host is an assumption", "values": {}}
    v = s["values"]
    f50 = j("e74-fifo50-d32.json")
    if f50:
        cells = f50["cells"]
        put(v, "fifo.d32_50.pass_cells", sum(c["passes"] for c in cells))
        put(v, "fifo.d32_50.cells", len(cells))
        put(v, "fifo.d32_50.worst_total_s", max(c["p99"] for c in cells) / 1e3)
        put(v, "fifo.d32_50.worst_judge_s", max(c["judge_p99"] for c in cells) / 1e3)
        put(v, "fifo.d32_50.first_fail_key", f50["first_fail_key"])
    ctl = j("e74-controls.json")
    if ctl:
        for k in ("a1_58", "a1_60"):
            put(v, f"fifo.{k}.upper_fail_count", sum(not c["passes"] for c in ctl[k]["cells"]))
    rep = j("e74-repro.json")
    if rep:
        put(v, "repro.cells", len(rep["rows"]))
        put(v, "repro.errors", sum(bool(r["errors"]) for r in rep["rows"]))
    plans = j("e75-plans.json")
    if plans:
        put(v, "gate.a1_46.pair_ms", plans["46 A1"]["pair_ns"] / 1e6)
        put(v, "gate.a1_46.adjacent_ms", plans["46 A1"]["adjacent_ns"] / 1e6)
        put(v, "gate.d32_46.pair_ms", plans["46 D32"]["pair_ns"] / 1e6)
        put(v, "gate.d32_46.adjacent_ms", plans["46 D32"]["adjacent_ns"] / 1e6)
    t75 = j("e75-tests.json")
    if t75:
        put(v, "gate.oracle_disagreements", t75["oracle_disagreements"])
        put(v, "gate.prefix_causality_errors", t75["prefix_causality_errors"])
        put(v, "gate.rust_mismatches", sum(t75["rust_mismatches"].values()))
        put(v, "gate.suite_pass", t75["pass"])
    par = j("e76-parity.json")
    if par:
        put(v, "replay.native_max_abs_s", par["max_abs_s"])
        put(v, "replay.native_pass", par["pass"])
    pan = j("e76-panel.json")
    if pan:
        S = pan["summary"]
        for m in ("M0", "M1", "M2", "M3", "M4"):
            x = S[m]
            for a in x["arms"]:
                if a != "F":
                    put(v, f"{m.lower()}.{a.lower()}_over_f", ratio(x[a]["p99_s"], x["F"]["p99_s"]))
            put(v, f"{m.lower()}.f_total_s", median(x["F"]["p99_s"]))
            put(v, f"{m.lower()}.t_total_s", median(x["T"]["p99_s"]))
            put(v, f"{m.lower()}.s_total_s", median(x["S"]["p99_s"]))
            put(v, f"{m.lower()}.t_judge_s", median(x["T"]["judge_s"]))
            put(v, f"{m.lower()}.work_mismatches", x["work_mismatches"])
        put(v, "m0.t_over_s", ratio(S["M0"]["T"]["p99_s"], S["M0"]["S"]["p99_s"]))
        put(v, "m0.t_over_k", ratio(S["M0"]["T"]["p99_s"], S["M0"]["K"]["p99_s"]))
    ch = j("e76-challenger.json")
    if ch:
        put(v, "m0.t_specific_pass", int(ch["t_specific_pass"]))
        put(v, "challenger", ch["challenger"])
    ov = j("e76-overtaken.json")
    if ov:
        put(v, "m0.f_overtaken_fraction", ov["M0"]["F_median_fraction"])
        put(v, "m0.s_overtaken_fraction", ov["M0"]["S_median_fraction"])
    g = j("e76-grid.json")
    if g:
        e = g["ext"]
        ok = [e.get(f"50 46+8 D32 {a}", {}).get("pass") for a in ("F", ch["challenger"] if ch else "S")]
        put(v, "screen.d32_50_46_8.any_pass", int(any(ok)) if any(x is not None for x in ok) else None)
        put(v, "anchors", g.get("anchors"))
        put(v, "throughput", g.get("throughput"))
    bands = {}
    for p in sorted(P.glob("e76-band-*.json")):
        if p.name == "e76-band-order.json":
            continue
        b = json.loads(p.read_text())
        bands[p.stem[len("e76-band-"):]] = {"row": b["row"], "arm": b["arm"], "complete": b["complete"], "pass_all": b["pass_all"], "cells_run": b["cells_run"],
                                            "required": b["required"], "worst_p99_s": b["summary"]["worst_p99_s"], "worst_judge_s": b["summary"]["worst_judge_s"],
                                            "first_fail": b["summary"]["first_fail"]}
    v["bands"] = bands
    order = j("e76-band-order.json") or {}
    for slot, path in (("d32_50", "confirm.d32_50.first_sealed_pass"), ("a1_50", "confirm.a1_50.first_sealed_pass"),
                       ("d32_above50", "confirm.d32_above50.first_sealed_pass")):
        k = order.get(slot)
        b = bands.get(k) if k else None
        put(v, path, None if not b or (not b["complete"] and b["first_fail"] is None) else int(b["pass_all"]))
    live = j("e77-live.json")
    if live:
        put(v, "live.reply_errors", live["reply_errors"])
        put(v, "live.dispatch_early_count", live["dispatch_early_count"])
        put(v, "live.t_overshoot_p99_ms", live["t_overshoot_ms"]["p99"])
        put(v, "live.timed_parents", live["timed_parents"])
    fl = j("e77-faults.json")
    if fl:
        put(v, "live.silent_fault_successes", fl["silent_fault_successes"])
    bench = j("e77-bench.json")
    if bench:
        put(v, "live.core_raw_ns", median(bench["raw_ns"]))
        put(v, "live.core_incremental_ns", max(0.0, median([a - b for a, b in zip(bench["raw_ns"], bench["empty_ns"])])))
    sens = j("e76-sens-M0.json")
    if sens and "scv7_over_scv4_S" in sens:
        put(v, "stress.m0_scv7_over4", sens["scv7_over_scv4_S"])
    reg = json.loads((ROOT / "docs/registry-28j.json").read_text())
    rows, tally = [], {"held": 0, "missed": 0, "unscored": 0}
    for f in reg["forecasts"]:
        x = get(v, f["path"])
        if x is None:
            st = "unscored"
        else:
            st = "held" if f["lo"] <= x <= f["hi"] else "missed"
        tally[st] += 1
        rows.append({"id": f["id"], "path": f["path"], "value": x, "lo": f["lo"], "hi": f["hi"], "kind": f["kind"], "status": st})
    s["forecasts"] = rows
    s["tally"] = tally
    s["tally_by_kind"] = {k: {st: sum(1 for r in rows if r["kind"] == k and r["status"] == st) for st in ("held", "missed", "unscored")}
                          for k in ("capacity/mechanism", "validation")}
    return s


if __name__ == "__main__":
    s = build()
    out = P / "summary.json"
    if "--check" in sys.argv:
        old = json.loads(out.read_text())
        same = json.dumps(old, sort_keys=True) == json.dumps(s, sort_keys=True)
        print("summary check ok" if same else "summary check MISMATCH")
        sys.exit(0 if same else 1)
    out.write_text(json.dumps(s, indent=1) + "\n", newline="\n")
    print(json.dumps(s["tally"]), json.dumps(s["tally_by_kind"]))
    for r in s["forecasts"]:
        print(r["id"], r["status"], r["value"])
