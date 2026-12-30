"""28E: runs/phase28e/summary.json from the committed 28E results, and the registered forecast reader.

Each endpoint is read from one declared source file under runs/phase28e by one declared extractor. The reader refuses an
absent endpoint (missing key or file of a triggered experiment), a non-finite value, and a substituted value (the value
stored in summary.json differs from the value recomputed from its source, or the source digest changed). An undefined
ratio (zero denominator) is recorded as undefined and counted as a miss. Forecasts of experiments that did not run are
"not_triggered" with the registered reason, never hits.

  e28e_summary.py            write runs/phase28e/summary.json
  e28e_summary.py --check    recompute and compare with the committed summary.json (exit 1 on any difference)
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase28e"


class Refused(ValueError):
    pass


def j(rel):
    f = P / rel
    if not f.exists():
        return None
    return json.loads(f.read_text())


def digest(rel):
    return hashlib.sha256((P / rel).read_bytes()).hexdigest()


def finite(v, what):
    if v is None:
        raise Refused(f"absent: {what}")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise Refused(f"non-finite or non-numeric: {what} = {v!r}")
    return v


def screen_ratio(e, cohort, child, parent, metric):
    """Median of within-block child/parent ratios over the blocks that hold both (the job-3 rule)."""
    import statistics as st
    bl = [b for b in e["cohorts"][cohort]["blocks"] if child in b and parent in b]
    if not bl:
        raise Refused(f"absent: blocks with {child} and {parent} in {cohort}")
    return st.median(b[child][metric] / b[parent][metric] for b in bl)


# path -> (source file, extractor, trigger: None = always, else a function of the loaded sources that says why it is off)
def endpoints():
    pil = lambda s, k: s[k]
    return {
        "pilot.avoidable_fraction": ("pilot.json", lambda s: s["lazy"]["avoidable_fraction"]),
        "pilot.near_fraction": ("pilot.json", lambda s: s["refill_F"]["near_fraction"]),
        "pilot.requests_with_near": ("pilot.json", lambda s: s["refill_F"]["requests_with_near_fraction"]),
        "pilot.semantic_mismatches": ("pilot.json", lambda s: sum(s["semantic_mismatches"].values()) + s["unproven"]),
        "screen.lazy.measure.read_over_parent": ("job3/e65.json", lambda s: screen_ratio(s, "measure", "Ld", "D", "read")),
        "screen.lazy.load.p99_over_parent": ("job3/e65.json", lambda s: screen_ratio(s, "load", "Ld", "D", "p99")),
        "screen.lazy.load.paid_over_parent": ("job3/e65.json", lambda s: screen_ratio(s, "load", "Ld", "D", "paid")),
        "screen.max_reply_mismatches": ("job3/e65.json", lambda s: s["correctness"]["capture_mismatches"] + s["correctness"]["audit_mismatches"]
                                        + s["correctness"]["retry_mismatches"]),
        "confirmation.winner_worst_MB": ("job4/confirmation.json", lambda s: s["winner_worst_MB"]),
        "confirmation.winner_read_ratio_drift": ("job4/confirmation.json", lambda s: s["winner_read_ratio_drift"]),
        "confirmed_D.band58.worst_total_s": ("coverage58.json", lambda s: s["worst_total_s"]),
        "confirmed_D.band58.worst_judge_s": ("coverage58.json", lambda s: s["worst_judge_s"]),
        "tall.share_one": ("../phase28d/e67-t11.json", lambda s: s["share_one"]),
    }


OFF = {
    "screen.W.measure.read_over_B": "not triggered: early refill ineligible (pilot: no non-initial F refill, zero denominator); job 3 ran B, D, Ld",
    "screen.W.load.p99_over_F": "not triggered: early refill ineligible; W not in job 3",
    "screen.W.load.paid_over_B": "not triggered: early refill ineligible; W not in job 3",
}
UNDEFINED_OK = {"pilot.near_fraction"}       # registered without an 'unscored' clause: undefined counts as a miss
PENDING_NOTE = {"job4/confirmation.json": "job 4 runs only for a qualifying job-3 winner",
                "coverage58.json": "coverage extension not yet run", "job3/e65.json": "job 3 not yet ingested"}


def evaluate():
    reg = json.loads((ROOT / "docs/registry-28e.json").read_text())
    t11 = json.loads((ROOT / "docs/registry-28d-e67-a2.json").read_text())["T11"]
    fcs = reg["forecasts"] + [{"id": "T11", "path": t11["path"], "lo": t11["forecast"][0], "hi": t11["forecast"][1]}]
    ep = endpoints()
    out, sources = {}, {}
    for f in fcs:
        path = f["path"]
        if path in OFF:
            out[f["id"]] = {"path": path, "status": "not_triggered", "reason": OFF[path]}
            continue
        if path not in ep:
            raise Refused(f"absent: no declared source for {path}")
        src, fn = ep[path]
        s = j(src)
        dec = j("job4-decision.json")
        if s is None and src.startswith("job4/") and dec is not None and dec.get("conserved"):
            out[f["id"]] = {"path": path, "status": "not_triggered", "reason": "job 4 conserved: " + "; ".join(dec["reasons"])}
            sources["job4-decision.json"] = digest("job4-decision.json")
            continue
        if s is None:
            out[f["id"]] = {"path": path, "status": "pending", "reason": PENDING_NOTE.get(src, "source absent")}
            continue
        sources[src] = digest(src)
        try:
            v = fn(s)
        except (KeyError, TypeError) as e:
            raise Refused(f"absent: {path} in {src} ({e!r})")
        if v is None and path in UNDEFINED_OK:
            out[f["id"]] = {"path": path, "value": None, "status": "missed", "direction": "below", "note": "undefined (zero denominator)",
                            "source": src}
            continue
        v = finite(v, path)
        ok = f["lo"] <= v <= f["hi"]
        out[f["id"]] = {"path": path, "value": v, "lo": f["lo"], "hi": f["hi"], "status": "held" if ok else "missed", "source": src}
        if not ok:
            out[f["id"]]["direction"] = "below" if v < f["lo"] else "above"
    return out, sources


def build():
    fc, sources = evaluate()
    a1 = j("a1-replication.json")
    S = {"round": "28E", "registration": "baf95da", "a1": {"run": 52684038337, "replicated": a1["replicated"], "frontier_inputs": a1["frontier_inputs"]},
         "pilot": {k: j("pilot.json")[k] for k in ("requests", "branch", "semantic_mismatches", "unproven")},
         "forecasts": fc, "sources_sha256": sources}
    for k in ("job3/e65.json", "coverage58.json", "burst.json", "fleet.json", "job4-decision.json", "job4/confirmation.json"):
        if j(k) is not None:
            S[k.split("/")[0].replace(".json", "")] = {"source": k, "sha256": digest(k)}
    S["forecast_tally"] = {s: sum(v["status"] == s for v in fc.values()) for s in ("held", "missed", "not_triggered", "pending")}
    return S


def check():
    """Recompute and compare; refuse a substituted value or a changed source."""
    pub = json.loads((P / "summary.json").read_text())
    S = build()
    for k, v in pub["forecasts"].items():
        w = S["forecasts"].get(k)
        if w is None or w.get("status") != v.get("status") or w.get("value") != v.get("value"):
            raise Refused(f"substituted or changed: {k} {v.get('value')!r} vs recomputed {None if w is None else w.get('value')!r}")
    for src, h in pub["sources_sha256"].items():
        if digest(src) != h:
            raise Refused(f"source changed: {src}")
    return S


if __name__ == "__main__":
    if "--check" in sys.argv:
        S = check()
        print("ok", json.dumps(S["forecast_tally"]))
    else:
        S = build()
        (P / "summary.json").write_text(json.dumps(S, indent=1) + "\n", newline="\n")
        print(json.dumps(S["forecast_tally"]))
        for k, v in S["forecasts"].items():
            print(k, v["status"], v.get("value"), v.get("reason", ""))
