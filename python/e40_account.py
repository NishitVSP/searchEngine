"""E40 production companion (26A §3.5, REGISTRY-26A.md rule 5): the RC40 sidecar on the merged 104.9M-page shard.
Build cost and bytes, production nomination against the oracle, and paired first-wave cost of U against U + nomination
(arm E): mean paid CPU, physical read bytes and p99 service time per request, three rounds at 2,906 MiB (Q+3 and Q),
a 2,615 MiB pair and the held-out confirmation cohort. Standard library only.

  e40_account.py summarize RESULTS_DIR OUT.json
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e38_account import io, pct, tsv  # noqa: E402


def cell(R, name):
    j = json.load(open(R / "cells" / f"{name}.json"))
    rows = tsv(R / "cells" / f"{name}.tsv")
    after = j.get("settled") or j["after"]
    n = j["requests"]
    lat = [(int(r["finish_ns"]) - int(r["start_ns"])) / 1e6 for r in rows]
    ev = after["cgroup"].get("memory.events", "")
    oom = sum(int(l.split()[1]) for l in ev.splitlines() if l.split()[0] in ("oom", "oom_kill"))
    out = {"requests": n, "cpu_ms": j["process_cpu_ns"] / n / 1e6, "mb": (io(after["cgroup"]) - io(j["before"]["cgroup"])) / n / 1e6,
           "p99_ms": pct(lat, .99), "p50_ms": pct(lat, .5), "req_per_s": n / (j["wall_ns"] / 1e9), "oom": oom,
           "peak_mib": int(after["cgroup"].get("memory.peak", "0").strip() or 0) / 2 ** 20, "bypass": j["bypass"],
           "unproven_final": j["unproven_final"]}
    if "nominate_ns" in rows[0]:
        out["nominate_ms"] = sum(int(r["nominate_ns"]) for r in rows) / n / 1e6
    if "nominated" in rows[0]:
        out["nominated_per_req"] = sum(int(r["nominated"]) for r in rows) / n
        out["nom_bytes_per_req"] = sum(int(r["nom_bytes"]) for r in rows) / n
        out["digests"] = [r["digest"] for r in rows]
    else:
        out["digests"] = [r["digest"] for r in rows]
    return out


def summarize(res, out):
    R = Path(res)
    S = {}
    sc = json.loads(open(R / "sidecar.json").readline())
    tm = (R / "time-sidecar.txt").read_text().split()
    S["sidecar"] = sc | {"time_wall_s": float(tm[0]), "time_user_s": float(tm[1]), "time_sys_s": float(tm[2]), "max_rss_kb": int(tm[3])}
    S["check"] = {b: json.load(open(R / f"e40-check-{b}.json")) for b in ("Q3", "Q") if (R / f"e40-check-{b}.json").exists()}
    pairs = {"Q3-2906": [("U3-1", "E3-1"), ("U3-2", "E3-2"), ("U3-3", "E3-3")], "Q-2906": [("UQ-1", "EQ-1"), ("UQ-2", "EQ-2"), ("UQ-3", "EQ-3")],
             "Q3-2615": [("U3-2615", "E3-2615")], "Q3-confirm": [("U3-conf", "E3-conf")]}
    S["pairs"] = {}
    for k, v in pairs.items():
        reps = []
        for u, e in v:
            if not ((R / "cells" / f"{u}.json").exists() and (R / "cells" / f"{e}.json").exists()):
                continue
            a, b = cell(R, u), cell(R, e)
            reps.append({"u": u, "e": e, "cpu_ratio": b["cpu_ms"] / a["cpu_ms"], "mb_ratio": b["mb"] / a["mb"], "p99_ratio": b["p99_ms"] / a["p99_ms"],
                         "same_first_wave": a["digests"] == b["digests"], "U": {x: y for x, y in a.items() if x != "digests"},
                         "E": {x: y for x, y in b.items() if x != "digests"}})
        if reps:
            S["pairs"][k] = {"reps": reps, "median_cpu_ratio": st.median(r["cpu_ratio"] for r in reps),
                             "median_mb_ratio": st.median(r["mb_ratio"] for r in reps), "median_p99_ratio": st.median(r["p99_ratio"] for r in reps)}
    m = S["pairs"].get("Q3-2906", {})
    bpp = sc["bytes"] / 104938071
    oom = sum(r[x]["oom"] for g in S["pairs"].values() for r in g["reps"] for x in ("U", "E"))
    S["A14"] = m.get("median_cpu_ratio")
    S["rule5"] = {"cpu_le_1_05": all(g["median_cpu_ratio"] <= 1.05 for g in S["pairs"].values()),
                  "reads_le_1_05": all(g["median_mb_ratio"] <= 1.05 for g in S["pairs"].values()),
                  "p99_le_1_10": all(g["median_p99_ratio"] <= 1.10 for g in S["pairs"].values()),
                  "no_memory_failure": oom == 0, "persistent_b_per_page": bpp, "b_per_page_le_1": bpp <= 1.0,
                  "nomination_identical_to_oracle": all(c["different"] == 0 for c in S["check"].values())}
    S["rule5"]["pass"] = all(v is True for k, v in S["rule5"].items() if k != "persistent_b_per_page")
    Path(out).write_text(json.dumps(S, indent=1), newline="\n")
    print(json.dumps({"sidecar": S["sidecar"], "check": S["check"], "A14": S["A14"], "rule5": S["rule5"],
                      "pairs": {k: {kk: vv for kk, vv in v.items() if kk != "reps"} for k, v in S["pairs"].items()}}, indent=1))


if __name__ == "__main__":
    {"summarize": summarize}[sys.argv[1]](*sys.argv[2:])
