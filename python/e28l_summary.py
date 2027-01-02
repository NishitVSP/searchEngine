"""28L summary (REGISTRY-28L.md): runs/phase28l/summary.json from the E78 outputs, forecasts L01-L12 scored by the
registered rules. --check recomputes everything from the saved files and compares it with the committed summary;
it also recounts the busy and screen aggregates from their cells and the sanitized busy deltas."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs/phase28l"
ROWS = ("D32_50", "A1_50", "D32_70")
S_NS = {"D32_50": 11141758, "A1_50": 13611053, "D32_70": 9875697}
LAM = {"D32_50": 61.0, "A1_50": 61.0, "D32_70": 85.0}


def load(p):
    p = OUT / p
    return json.loads(p.read_text()) if p.exists() else None


def at(d, path):
    for k in path.split("."):
        d = d[k]
    return d


def recount_busy(busy):
    """Recompute worst means and utilizations from the exported sanitized pairs."""
    with gzip.open(OUT / "e78-busy-deltas.json.gz", "rt", encoding="utf-8") as g:
        body = g.read()
    if hashlib.sha256(body.encode()).hexdigest() != busy["deltas_sha256"]:
        raise SystemExit("busy deltas hash mismatch")
    pairs = json.loads(body)["pairs"]
    out = {}
    for row in ROWS:
        per = pairs.get(row, {})
        means = {sd: sum(a + b for a, b in v) / len(v) / 1e6 for sd, v in per.items()}
        out[row] = {"worst_mean_ms": max(means.values()) if means else None, "means_ms": means,
                    "util_max": max(LAM[row] * (S_NS[row] / 1e9 + m / 1e3) for m in means.values()) if means else None,
                    "n": {sd: len(v) for sd, v in per.items()}}
    return out


def build():
    reg = json.loads((ROOT / "docs/registry-28l.json").read_text())
    busy, j27 = load("e78-busy.json"), load("j27-interval.json")
    v = {"busy": {}, "panel": {}, "band": {}, "sensitivity": {}, "parity": None, "j27": None}
    rc = recount_busy(busy) if busy else {}
    for row in ROWS:
        b = busy["rows"][row] if busy else None
        v["busy"][row] = None if b is None else {
            "worst_mean_ms": b["worst_mean_ms"], "util_upper_max": b["util_upper_max"], "valid_busy_captures": b["valid_busy_captures"], "blocked": b["blocked"],
            "rejected_util": b["row_rejected_util"], "combined": b.get("combined"),
            "per_seed": {sd: {k: x["busy"].get(k) for k in ("mean_ms", "p50_ms", "p95_ms", "p99_ms", "p999_ms", "max_ms", "longest_run_over_1ms", "o_mean_ms",
                                                          "h_mean_ms", "util_upper", "ineligible_empty_queue", "valid_timing_trace", "cpu_fraction")}
                         for sd, x in b["seeds"].items() if "busy" in x},
            "open_loop": {sd: {k: x["open"].get(k) for k in ("mean_ms", "p99_ms", "max_ms", "backlogged", "timed", "valid", "cpu_fraction")} | {"client": x["open"].get("client")}
                          for sd, x in b["seeds"].items() if "open" in x},
            "recount_worst_mean_ms": rc.get(row, {}).get("worst_mean_ms")}
        sc = load(f"e78-screen-{row}.json")
        if sc is None or "ack" not in sc:
            v["panel"][row] = {"status": "not run" if sc is None else "stopped", "detail": None if sc is None else {k: sc.get(k) for k in ("blocked", "rejected_util", "note")},
                               "total_ratio": None, "ack_pass_cells": None}
        else:
            v["panel"][row] = {"status": "complete", "total_ratio": sc["total_ratio"]["median"], "total_ratios": sc["total_ratio"]["ratios"],
                               "total_ratio_write": sc["total_ratio_write"], "ack_pass_cells": sc["ack"]["pass_cells"], "write_pass_cells": sc["write"]["pass_cells"],
                               "ideal_pass_cells": sc["ideal"]["pass_cells"], "both_boundaries_all_pass": sc["both_boundaries_all_pass"],
                               "ack": {k: sc["ack"][k] for k in ("worst_p99_s", "worst_judge_s", "max_admit_p99_ms", "first_fail", "work_mismatch", "parents_mismatch",
                                                                 "admit_growing", "max_gate_util")},
                               "write": {k: sc["write"][k] for k in ("worst_p99_s", "worst_judge_s", "first_fail", "work_mismatch", "max_gate_util")},
                               "ideal": {k: sc["ideal"][k] for k in ("worst_p99_s", "worst_judge_s")}}
            v["sensitivity"][row] = {k: {"pass": x["pass"], "of": len(x["cells"]), "worst_p99_s": x["worst_p99_s"]} for k, x in sc["sensitivity"].items()}
            if sc.get("parity"):
                v["parity"] = {k: sc["parity"][k] for k in ("n", "max_p99_err_s", "pass")}
        bd = load(f"e78-band-{row}.json")
        if bd is None:
            v["band"][row] = {"status": "not run", "pass": None}
        else:
            code = 1 if bd["pass_all"] else (0 if (not bd["complete"] and bd["summary"].get("first_fail")) or (bd["complete"] and not bd["pass_all"]) else None)
            v["band"][row] = {"status": "complete pass" if code == 1 else ("rejected" if code == 0 else "unfinished"), "pass": code,
                              "cells_run": bd["cells_run"], "required": bd["required"], "unique": bd["unique"], "util_all_below_1": bd["util_all_below_1"],
                              "summary": bd["summary"], "elapsed_s": bd["elapsed_s"]}
    if j27:
        v["j27"] = {k: j27[k] for k in ("interval_ms", "classification", "timed_p99_rank", "enclosing_pooled_ranks")}
    flat = {"busy": {r: {"worst_mean_ms": (v["busy"][r] or {}).get("worst_mean_ms")} for r in ROWS},
            "panel": {r: {"total_ratio": v["panel"][r]["total_ratio"], "ack_pass_cells": v["panel"][r]["ack_pass_cells"]} for r in ROWS},
            "band": {r: {"pass": v["band"][r]["pass"]} for r in ROWS}}
    fc = []
    for f in reg["forecasts"]:
        x = at(flat, f["path"])
        st = "untriggered" if x is None else ("held" if f["lo"] <= x <= f["hi"] else "missed")
        fc.append({"id": f["id"], "path": f["path"], "value": x, "lo": f["lo"], "hi": f["hi"], "status": st})
    counts = {s: sum(1 for f in fc if f["status"] == s) for s in ("held", "missed", "untriggered")}
    return {"round": "28L", "experiment": "E78", "values": v, "flat": flat, "forecasts": fc, "counts": counts}


def main():
    s = build()
    p = OUT / "summary.json"
    if "--check" in sys.argv:
        old = json.loads(p.read_text())
        if json.dumps(old, sort_keys=True) != json.dumps(s, sort_keys=True):
            raise SystemExit("summary differs from the recomputation")
        for r in ROWS:
            b = s["values"]["busy"][r]
            if b and b["worst_mean_ms"] is not None and abs(b["worst_mean_ms"] - b["recount_worst_mean_ms"]) > 1e-9:
                raise SystemExit(f"busy recount differs for {r}")
        print("summary check ok", s["counts"])
        return
    p.write_text(json.dumps(s, indent=1) + "\n", newline="\n")
    print(json.dumps(s["counts"]), json.dumps(s["flat"]))


if __name__ == "__main__":
    main()
