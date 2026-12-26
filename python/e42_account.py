"""E42 (27A, REGISTRY-27A.md), runner A accounting. Standard library only.

  e42_account.py select RESULTS     the one registered treatment choice from the 300-request pilot (writes nothing else)
  e42_account.py summarize RESULTS OUT.json

Per cell (e40_account.cell): process CPU per request, settled physical read bytes per request (cgroup io.stat), and
nearest-rank service p99 (finish - start). Ratios are within adjacent pairs.
"""
import hashlib
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e40_account import cell  # noqa: E402

STREAMS = ("stream-normal", "stream-random", "stream-pread-random")
ARMS = ("U", "legacy", "defer") + STREAMS


def have(R, n):
    return (Path(R) / "cells" / f"{n}.json").exists()


def pilot_cells(R):
    out = {}
    for b in ("Q3", "Q"):
        for r in (1, 2):
            for a in ARMS:
                n = f"P-{b}-r{r}-{a}"
                if have(R, n):
                    out[(b, r, a)] = cell(Path(R), n)
    return out


def select(res):
    R = Path(res)
    P = pilot_cells(R)
    score, detail = {}, {}
    for a in STREAMS:
        per = {}
        valid = True
        for b in ("Q3", "Q"):
            rows = []
            for r in (1, 2):
                if (b, r, a) not in P or (b, r, "U") not in P:
                    valid = False
                    continue
                t, u = P[(b, r, a)], P[(b, r, "U")]
                if t["oom"] or u["oom"] or t["unproven_final"] or u["unproven_final"] or t["digests"] != u["digests"]:
                    valid = False
                rows.append((t["cpu_ms"] / u["cpu_ms"], t["mb"] / u["mb"], t["p99_ms"] / u["p99_ms"]))
            if len(rows) != 2:
                valid = False
                continue
            cpu, rd, p99 = (st.median(x[k] for x in rows) for k in range(3))
            per[b] = {"cpu": cpu, "reads": rd, "p99": p99, "score": max(cpu / 1.04, rd / 1.03, p99 / 1.10)}
        detail[a] = {"valid": valid, **per}
        if valid:
            score[a] = max(per[b]["score"] for b in ("Q3", "Q"))
    if not score:
        print(json.dumps({"chosen": None, "reason": "no valid stream arm", "detail": detail}))
        return
    best = min(score.values())
    chosen = next(a for a in STREAMS if a in score and score[a] <= best + 0.01)
    h = hashlib.sha256()
    for k in sorted(P):
        h.update(open(R / "cells" / f"P-{k[0]}-r{k[1]}-{k[2]}.json", "rb").read())
    print(json.dumps({"chosen": chosen, "score": score, "detail": detail, "rule": "min of max over routes of "
                      "(cpu/1.04, reads/1.03, p99/1.10); within .01 prefer normal, random, pread", "input_sha256": h.hexdigest()}, indent=1))


def pairs(R, prefix, n):
    out = []
    for i in range(1, n + 1):
        u, t = f"{prefix}-p{i}-U", f"{prefix}-p{i}-T"
        if have(R, u) and have(R, t):
            a, b = cell(Path(R), u), cell(Path(R), t)
            out.append({"pair": i, "cpu_ratio": b["cpu_ms"] / a["cpu_ms"], "read_ratio": b["mb"] / a["mb"],
                        "p99_ratio": b["p99_ms"] / a["p99_ms"], "same_first_wave": a["digests"] == b["digests"],
                        "U": {k: v for k, v in a.items() if k != "digests"}, "T": {k: v for k, v in b.items() if k != "digests"}})
    return out


def group(rows, n):
    if len(rows) != n:
        return {"valid": False, "pairs": len(rows), "rows": rows}
    agg = st.median if n >= 3 else st.mean
    g = {k: agg(r[k] for r in rows) for k in ("cpu_ratio", "read_ratio", "p99_ratio")}
    ok = all(r["same_first_wave"] and not r["U"]["oom"] and not r["T"]["oom"] and not r["U"]["unproven_final"]
             and not r["T"]["unproven_final"] and r["U"]["mb"] > 0 and r["T"]["mb"] > 0 for r in rows)   # zeros-only counters invalidate
    return {"valid": ok, "pairs": n, **g, "rule5": ok and g["cpu_ratio"] <= 1.05 and g["read_ratio"] <= 1.05 and g["p99_ratio"] <= 1.10,
            "pairs_meeting_cpu_and_reads": sum(r["cpu_ratio"] <= 1.05 and r["read_ratio"] <= 1.05 for r in rows), "rows": rows}


def summarize(res, out):
    R = Path(res)
    P = pilot_cells(R)
    att = {}
    for b in ("Q3", "Q"):
        d = {}
        for x, y in (("legacy", "defer"), ("defer", "stream-normal"), ("stream-random", "stream-normal"),
                     ("stream-pread-random", "stream-normal"), ("stream-normal", "defer")):
            v = [(P[(b, r, x)], P[(b, r, y)]) for r in (1, 2) if (b, r, x) in P and (b, r, y) in P]
            if v:
                d[f"{x}-{y}"] = {"read_mb_delta_mean": st.mean(p["mb"] - q["mb"] for p, q in v),
                                 "cpu_ratio_median": st.median(p["cpu_ms"] / q["cpu_ms"] for p, q in v),
                                 "read_ratio_median": st.median(p["mb"] / q["mb"] for p, q in v),
                                 "nominate_cpu_ms": [p.get("nominate_ms") for p, _ in v]}
        d["vs_U"] = {a: {"cpu": st.median(P[(b, r, a)]["cpu_ms"] / P[(b, r, "U")]["cpu_ms"] for r in (1, 2) if (b, r, a) in P),
                         "reads": st.median(P[(b, r, a)]["mb"] / P[(b, r, "U")]["mb"] for r in (1, 2) if (b, r, a) in P)}
                     for a in ARMS[1:] if all((b, r, a) in P and (b, r, "U") in P for r in (1, 2))}
        att[b] = d
    sel = json.loads((R / "selection.json").read_text()) if (R / "selection.json").exists() else None
    G = {"Q3-2906-700": group(pairs(R, "C-Q3", 5), 5), "Q-2906-700": group(pairs(R, "C-Q", 5), 5),
         "Q3-2615-700": group(pairs(R, "C2615", 2), 2), "Q3-2906-load2000": group(pairs(R, "CL", 2), 2)}
    checks = {b: json.loads((R / f"e42-check-{b}.json").read_text()) for b in ("Q3", "Q") if (R / f"e42-check-{b}.json").exists()}
    man = json.loads((R / "champion-manifest.json").read_text()) if (R / "champion-manifest.json").exists() else {}
    sc = json.loads(open(R / "sidecar.json").readline()) if (R / "sidecar.json").exists() else {}
    side_b = sc.get("bytes", 0) + (R / "champion-manifest.json").stat().st_size if man else None
    bpp = side_b / 104938071 if side_b else None
    exact = bool(checks) and all(not any(c["different"].values()) and not c["legacy_ext_or_caps_mismatch"] for c in checks.values())
    rule5 = all(g.get("rule5") for g in G.values()) and exact and bpp is not None and bpp <= 1.0
    five = [G["Q3-2906-700"], G["Q-2906-700"]]
    eng = all(g.get("valid") and g["read_ratio"] <= 1.02 and g["cpu_ratio"] <= 1.04 and g["pairs_meeting_cpu_and_reads"] >= 4 for g in five)
    S = {"selection": sel, "pilot_attribution": att, "groups": G, "oracle_checks": checks, "sidecar": sc,
         "persistent_b_per_page_incl_manifest": bpp, "rule5_all_groups": rule5, "engineering_target": eng,
         "forecasts": {"F03": att.get("Q3", {}).get("legacy-defer", {}).get("read_mb_delta_mean"),
                       "F04": att.get("Q", {}).get("stream-normal-defer", {}).get("cpu_ratio_median"),
                       "F05": att.get("Q3", {}).get("stream-random-stream-normal", {}).get("read_ratio_median"),
                       "F06": G["Q3-2906-700"].get("cpu_ratio"), "F07": G["Q3-2906-700"].get("read_ratio"),
                       "F08": G["Q3-2906-700"].get("p99_ratio"), "F09": G["Q-2906-700"].get("cpu_ratio"),
                       "F10": G["Q-2906-700"].get("read_ratio"), "F11": G["Q3-2906-load2000"].get("read_ratio")}}
    Path(out).write_text(json.dumps(S, indent=1), newline="\n")
    print(json.dumps({k: S[k] for k in ("forecasts", "rule5_all_groups", "engineering_target", "persistent_b_per_page_incl_manifest")}, indent=1))


if __name__ == "__main__":
    {"select": select, "summarize": summarize}[sys.argv[1]](*sys.argv[2:])
