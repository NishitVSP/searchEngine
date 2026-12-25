"""25B: one summary file (runs/phase25b/summary.json) from the committed outputs, for the report, the plots and the
claims verifier.  python -B python/e31_summary.py"""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "runs/phase25b"
H, G = 367.08, 301.08


def load(p):
    p = Path(p)
    return json.load(gzip.open(p)) if p.suffix == ".gz" else json.loads(p.read_text())


def band(name):
    p = P / "replay" / f"{name}.json.gz"
    if not p.exists():
        return None
    C = load(p)["cells"]
    fails = sorted((c["rate"], c["seed"]) for c in C if not c["passes"])
    return {"cells": len(C), "pass": sum(c["passes"] for c in C), "worst_p99_ms": max(c["p99"] for c in C),
            "worst_judge_p99_ms": max(c["judge_p99"] for c in C), "max_host_util": max(c["max_host_util"] for c in C),
            "first_fail": fails[0] if fails else None}


def screen():
    C = load(P / "replay/screen.json.gz")["cells"]
    out = {}
    for sc in ("C", "A", "B"):
        for a in ("R", "S", "U"):
            row = {}
            for h in range(46, 61, 2):
                cs = [c for c in C if c["scenario"] == sc and c["arm"] == a and c["hosts"] == h]
                row[str(h)] = {"all_pass": all(c["passes"] for c in cs), "worst_p99_ms": max(c["p99"] for c in cs)}
            out[f"{sc}|{a}"] = row
            out[f"{sc}|{a}|smallest_passing"] = next((int(h) for h, v in row.items() if v["all_pass"]), None)
    return out


def gfine(name):
    C = load(P / "replay" / f"{name}.json.gz")["cells"]
    gs = sorted({c["g"] for c in C})
    ok = {g: all(c["passes"] for c in C if c["g"] == g) for g in gs}
    return {"highest_pass": max(g for g in gs if ok[g]), "lowest_fail": min(g for g in gs if not ok[g])}


def main():
    pa, ra = load(P / "primary/analysis.json"), load(P / "replication/analysis.json")
    e32 = load(P / "e32/e32-U-A-46.json")
    nat = [load(P / f"e33/native-{r}.json")["wall_ms"]["p50"] for r in range(1, 6)]
    single = [load(P / f"e33/clock-ranker-1-{r}.json")["wall_ms"]["p50"] for r in (1, 2, 3, 4, 7)]
    dflt = load(P / "e33/clock-ranker-default-0.json")
    s = {
        "e31": {"primary": {k: pa["values"][k] for k in pa["values"]}, "replication": {k: ra["values"][k] for k in ra["values"]},
                "intervals_primary": pa["intervals"], "intervals_replication": ra["intervals"],
                "exactness_mismatches": sum(v["summary"].get(k, 0) for a in (pa, ra) for v in a["exactness"].values()
                                            for k in ("domain_mismatch", "first_mismatch", "accepted_mismatch", "feature_mismatch",
                                                      "bounds_mismatch", "single_shard_mismatch", "unproven_after_retry", "u_bypass")),
                "promotion": {"U": True, "S": True, "selected": "U"}, "joined_mean_primary": pa["joined_mean"]},
        "screen": screen(),
        "bands": {n: band(f"band-{n}") for n in ("U-46-C", "U-48-A", "U-46-A", "S-46-C", "S-56-A", "S-54-A", "R-50-C", "R-48-C")}
                 | {n: band(f"bandq-{n}") for n in ("UQ-46-90-C", "UQ-46-90-A", "UQ-46-120-C", "UQ-56-120-A", "UQ-58-120-A",
                                                     "UQ-60-120-C", "UQ-60-120-A")},
        "g": {"U-46": gfine("gfine-U-46"), "U-54": gfine("gfine-U-54")},
        "e32": {"B17": e32["B17_share_Q_mean"], "B18": e32["B18_ratio"], "age_judge_p99_max": max(c["judge_p99"] for c in e32["cells"] if c["label"] == "age"),
                "age_passes": sum(c["passes"] for c in e32["cells"] if c["label"] == "age"), "retained": False},
        "e33": {"B19": dflt["process_ms"]["p50"] / dflt["wall_ms"]["p50"], "B20": sorted(single)[2], "B21": sorted(nat)[2],
                "native_exact": load(P / "e33/native-check.json")},
        "bills": {"50|U|46+7": 26697.0, "50|U-A|48+7": 26697 + 2 * H, "50|R|50+7": 26697 + 4 * H, "50|hist|54+7": 26697 + 8 * H,
                  "75|UQ|46+9": 29502 - 6 * H, "100|UQ|60+12": 37012 - 10 * H, "100|hist|70+12": 37012.0},
    }
    (P / "summary.json").write_text(json.dumps(s, indent=1))
    print(json.dumps({"bands": s["bands"], "g": s["g"], "e33": {k: v for k, v in s["e33"].items() if k != "native_exact"}}, indent=1))


if __name__ == "__main__":
    main()
