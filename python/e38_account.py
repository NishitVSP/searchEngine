"""E38 (26A §1, REGISTRY-26A.md): the live handler (se e38-serve, engine u) against the direct bench on the merged
104.9M-page shard. Closed-loop pairs, open loop at .85 / .60 (A01, A02 and the pass rule), physical reads (A04), the
SMT cells (A03) and exactness. Standard library only.

  e38_account.py summarize RESULTS_DIR OUT.json
"""
import gzip
import json
import statistics as st
import sys
from pathlib import Path


def io(cg, key="rbytes"):
    return sum(int(f.split("=")[1]) for l in cg.get("io.stat", "").splitlines() for f in l.split()[1:] if f.startswith(key + "="))


def tsv(p):
    p = Path(p)
    op = gzip.open if p.suffix == ".gz" else open
    if not p.exists() and Path(str(p) + ".gz").exists():
        p, op = Path(str(p) + ".gz"), gzip.open
    with op(p, "rt") as f:
        h = f.readline().rstrip("\n").split("\t")
        return [dict(zip(h, l.rstrip("\n").split("\t"))) for l in f]


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, max(0, int(-(-q * len(v) // 1)) - 1))]


def bench(R, name):
    j = json.load(open(R / "cells" / f"{name}.json"))
    rows = tsv(R / "cells" / f"{name}.tsv")
    after = j.get("settled") or j["after"]
    n = j["requests"]
    out = {"requests": n, "req_per_s": n / (j["wall_ns"] / 1e9), "cpu_ms_per_req": j["process_cpu_ns"] / n / 1e6,
           "mb_per_req": (io(after["cgroup"]) - io(j["before"]["cgroup"])) / n / 1e6, "retried": j["retried"],
           "unproven_final": j["unproven_final"], "bypass": j["bypass"], "digests": {r["ord"]: r["digest"] for r in rows}}
    if j.get("open_loop"):
        lat = [(int(r["finish_ns"]) - int(r["sched_ns"])) / 1e6 for r in rows]
        out["p99_ms"], out["p50_ms"] = pct(lat, .99), pct(lat, .5)
    return out


def jload(p):
    p = Path(p)
    return json.load(gzip.open(str(p) + ".gz", "rt")) if not p.exists() and Path(str(p) + ".gz").exists() else json.load(open(p))


def serve(R, name):
    j = json.load(open(R / "serve" / f"{name}.json"))
    s = jload(R / "serve" / f"{name}.srv.json")
    rows = tsv(R / "serve" / f"{name}.tsv")
    n = j["requests"]
    a = s["after"]
    b = s["marks"][-1]["counters"] if s.get("marks") else s["before"]
    return {"requests": n, "errors": j["errors"], "missing": j["missing"], "finished": j["finished"], "req_per_s": j["req_per_s"],
            "cpu_ms_per_req": j["process_cpu_ms_per_req"], "p99_ms": j["server_latency_ms"]["p99"], "p50_ms": j["server_latency_ms"]["p50"],
            "client_p99_ms": j["client_latency_ms"]["p99"], "mb_per_req": (io(a["cgroup"]) - io(b["cgroup"])) / n / 1e6,
            "retried": j["retried"], "generation": j["generation"], "digests": {r["ord"]: r["digest"] for r in rows if r["ok"] == "1"},
            "ok": sum(r["ok"] == "1" for r in rows)}


def summarize(res, out):
    R = Path(res)
    have = lambda d, n: (R / d / f"{n}.json").exists()
    S = {"pairs": {}, "open": {}, "smt": {}, "checks": {}}
    for b in ("U3", "UQ"):
        reps = []
        for i in (1, 2, 3):
            if have("cells", f"B-{b}-{i}") and have("serve", f"S-{b}-{i}"):
                x, y = bench(R, f"B-{b}-{i}"), serve(R, f"S-{b}-{i}")
                mism = sum(1 for o, d in y["digests"].items() if x["digests"].get(o) != d)
                reps.append({"rep": i, "throughput_ratio": y["req_per_s"] / x["req_per_s"], "cpu_ratio": y["cpu_ms_per_req"] / x["cpu_ms_per_req"],
                             "mb_ratio": y["mb_per_req"] / x["mb_per_req"], "bench": {k: v for k, v in x.items() if k != "digests"},
                             "serve": {k: v for k, v in y.items() if k != "digests"}, "digest_mismatch": mism,
                             "served_ok": y["ok"], "errors": y["errors"], "missing": y["missing"]})
        if reps:
            S["pairs"][b] = {"reps": reps, "median_throughput_ratio": st.median(r["throughput_ratio"] for r in reps),
                             "median_cpu_ratio": st.median(r["cpu_ratio"] for r in reps),
                             "bench_mb_per_req_mean": st.mean(r["bench"]["mb_per_req"] for r in reps),
                             "serve_mb_per_req_mean": st.mean(r["serve"]["mb_per_req"] for r in reps)}
    for frac in ("0.85", "0.60"):
        reps = []
        for sd in (38111, 38112, 38113):
            nm = f"open-{frac}-{sd}"
            if have("cells", "B-" + nm) and have("serve", "S-" + nm):
                x, y = bench(R, "B-" + nm), serve(R, "S-" + nm)
                mism = sum(1 for o, d in y["digests"].items() if x["digests"].get(o) != d)
                reps.append({"seed": sd, "p99_ratio": y["p99_ms"] / x["p99_ms"], "cpu_ratio": y["cpu_ms_per_req"] / x["cpu_ms_per_req"],
                             "throughput_ratio": y["req_per_s"] / x["req_per_s"], "bench_p99_ms": x["p99_ms"], "serve_p99_ms": y["p99_ms"],
                             "serve_client_p99_ms": y["client_p99_ms"], "digest_mismatch": mism, "errors": y["errors"], "missing": y["missing"],
                             "served_ok": y["ok"], "requests": y["requests"]})
        if reps:
            S["open"][frac] = {"reps": reps, "median_p99_ratio": st.median(r["p99_ratio"] for r in reps),
                               "median_cpu_ratio": st.median(r["cpu_ratio"] for r in reps),
                               "median_throughput_ratio": st.median(r["throughput_ratio"] for r in reps), "valid": len(reps) == 3}
    for nm in ("one", "sib", "spread", "four"):
        for kind in ("cap", "hot"):
            v = [bench(R, f"SMT-{kind}-{nm}-{i}") for i in (1, 2, 3) if have("cells", f"SMT-{kind}-{nm}-{i}")]
            if v:
                S["smt"][f"{kind}-{nm}"] = {"req_per_s": [x["req_per_s"] for x in v], "median_req_per_s": st.median(x["req_per_s"] for x in v),
                                            "cpu_ms_per_req": st.median(x["cpu_ms_per_req"] for x in v)}
    if "hot-sib" in S["smt"] and "hot-one" in S["smt"]:
        S["smt"]["A03_sib_over_one"] = S["smt"]["hot-sib"]["median_req_per_s"] / S["smt"]["hot-one"]["median_req_per_s"]
    topo = R / "smt-config.txt"
    S["smt"]["config"] = topo.read_text().strip() if topo.exists() else None
    for f in sorted(R.glob("check-*.json")):
        S["checks"][f.stem] = json.load(open(f))["summary"]
    o85 = S["open"].get("0.85")
    S["forecasts"] = {
        "A01_p99_ratio_085": o85 and o85["median_p99_ratio"], "A02_cpu_ratio_085": o85 and o85["median_cpu_ratio"],
        "A03_sib_over_one_hot": S["smt"].get("A03_sib_over_one"),
        "A04_bench_mb_per_req_U3": S["pairs"].get("U3", {}).get("bench_mb_per_req_mean")}
    errs = sum(r["errors"] + r["missing"] for g in list(S["pairs"].values()) + list(S["open"].values()) for r in g["reps"])
    mism = sum(r["digest_mismatch"] for g in list(S["pairs"].values()) + list(S["open"].values()) for r in g["reps"])
    exact = all(v.get("first_mismatch", 0) == 0 and v.get("accepted_mismatch", 0) == 0 and v.get("unproven_after_retry", 0) == 0
                and v.get("u_bypass", 0) == 0 for v in S["checks"].values())
    S["pass_rule"] = {"errors_or_missing": errs, "digest_mismatches": mism, "exactness_checks_clean": exact,
                      "open_085_valid": bool(o85 and o85["valid"]),
                      "p99_ratio_le_1_25": bool(o85 and o85["median_p99_ratio"] <= 1.25),
                      "throughput_ge_0_95": bool(o85 and o85["median_throughput_ratio"] >= .95),
                      "cpu_le_1_10": bool(o85 and o85["median_cpu_ratio"] <= 1.10)}
    pr = S["pass_rule"]
    pr["pass"] = pr["errors_or_missing"] == 0 and pr["digest_mismatches"] == 0 and all(
        pr[k] is True for k in ("exactness_checks_clean", "open_085_valid", "p99_ratio_le_1_25", "throughput_ge_0_95", "cpu_le_1_10"))
    Path(out).write_text(json.dumps(S, indent=1), newline="\n")
    print(json.dumps({"forecasts": S["forecasts"], "pass_rule": S["pass_rule"],
                      "pairs": {k: {kk: vv for kk, vv in v.items() if kk != "reps"} for k, v in S["pairs"].items()}}, indent=1))


if __name__ == "__main__":
    {"summarize": summarize}[sys.argv[1]](*sys.argv[2:])
