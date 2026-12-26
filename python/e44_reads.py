"""E44 + E45 T2 (27A, REGISTRY-27A.md), runner B accounting. Standard library only.

  e44_reads.py summarize RESULTS OUT.json

Follow-ups: per pair, incremental settled physical read MB (decimal) and process CPU ms per nonempty follow-up,
(B - A) / nonempty(B); median over the three dense pairs (F17 Q+3, F18 Q; F20 eight-nominee completions). Weak if fewer
than 100 nonempty or two of three signs disagree. SMT: h1 = X_sib / X_one, h2 = X_four / X_spread on hot compute,
identities 2 c1 / c2 within 5% and h1 vs h2 within 10%. W1: one-thread-per-core user and system ms per request.
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e38_account import io, pct, tsv  # noqa: E402


def cell(R, name):
    j = json.load(open(R / "cells" / f"{name}.json"))
    n = j["requests"]
    a = j.get("settled") or j["after"]
    b = j["before"]
    rows = tsv(R / "cells" / f"{name}.tsv")
    lat = [(int(r["finish_ns"]) - int(r["start_ns"])) / 1e6 for r in rows]
    return {"requests": n, "cpu_ms_total": j["process_cpu_ns"] / 1e6, "mb_total": (io(a["cgroup"]) - io(b["cgroup"])) / 1e6,
            "rios": io(a["cgroup"], "rios") - io(b["cgroup"], "rios"), "user_s": (a["user_us"] - b["user_us"]) / 1e6,
            "sys_s": (a["sys_us"] - b["sys_us"]) / 1e6, "wall_s": j["wall_ns"] / 1e9, "p99_ms": pct(lat, .99),
            "req_per_s": n / (j["wall_ns"] / 1e9), "followup": j.get("followup"), "workers": j["workers"],
            "unproven_final": j["unproven_final"]}


def have(R, n):
    return (R / "cells" / f"{n}.json").exists()


def pair(R, prefix):
    if not (have(R, prefix + "-A") and have(R, prefix + "-B")):
        return None
    a, b = cell(R, prefix + "-A"), cell(R, prefix + "-B")
    ne = (b["followup"] or {}).get("nonempty", 0)
    d_mb, d_cpu = b["mb_total"] - a["mb_total"], b["cpu_ms_total"] - a["cpu_ms_total"]
    return {"nonempty": ne, "followups": (b["followup"] or {}).get("followups"), "ranges": (b["followup"] or {}).get("ranges"),
            "targets": (b["followup"] or {}).get("targets"), "delta_mb": d_mb, "delta_cpu_ms": d_cpu,
            "mb_per_nonempty": d_mb / ne if ne else None, "cpu_ms_per_nonempty": d_cpu / ne if ne else None,
            "first_wave_p99_ratio": b["p99_ms"] / a["p99_ms"], "A": a, "B": b}


def group(R, prefix, n):
    ps = [pair(R, f"{prefix}-{i}") for i in range(1, n + 1)]
    ps = [p for p in ps if p]
    if not ps:
        return None
    vals = [p["mb_per_nonempty"] for p in ps if p["mb_per_nonempty"] is not None]
    signs = [v > 0 for v in vals]
    return {"pairs": len(ps), "mb_per_nonempty": vals, "median_mb_per_nonempty": st.median(vals) if vals else None,
            "median_cpu_ms_per_nonempty": st.median(p["cpu_ms_per_nonempty"] for p in ps if p["cpu_ms_per_nonempty"] is not None),
            "nonempty": [p["nonempty"] for p in ps],
            "weak": min(p["nonempty"] for p in ps) < 100 or (len(set(signs)) > 1),
            "rows": ps}


def smt(R):
    out = {}
    for kind in ("cap", "hot"):
        for nm in ("one", "sib", "spread", "four"):
            v = [cell(R, f"SMT-{kind}-{nm}-{i}") for i in (1, 2, 3) if have(R, f"SMT-{kind}-{nm}-{i}")]
            if v:
                out[f"{kind}-{nm}"] = {"req_per_s": [x["req_per_s"] for x in v], "median": st.median(x["req_per_s"] for x in v),
                                       "cpu_ms_per_req": st.median(x["cpu_ms_total"] / x["requests"] for x in v),
                                       "user_ms": st.median(x["user_s"] * 1e3 / x["requests"] for x in v),
                                       "sys_ms": st.median(x["sys_s"] * 1e3 / x["requests"] for x in v),
                                       "mb_per_req": st.median(x["mb_total"] / x["requests"] for x in v),
                                       "util": st.median(x["cpu_ms_total"] / 1e3 / (x["wall_s"] * x["workers"]) for x in v),
                                       "spread": max(x["req_per_s"] for x in v) / min(x["req_per_s"] for x in v) - 1}
    if all(k in out for k in ("hot-one", "hot-sib", "hot-spread", "hot-four")):
        h1 = out["hot-sib"]["median"] / out["hot-one"]["median"]
        h2 = out["hot-four"]["median"] / out["hot-spread"]["median"]
        id1 = 2 * out["hot-one"]["cpu_ms_per_req"] / out["hot-sib"]["cpu_ms_per_req"]
        out["h1"], out["h2"], out["identity_2c1_c2"] = h1, h2, id1
        out["identity_ok"] = abs(id1 / h1 - 1) <= 0.05
        out["h1_h2_ok"] = abs(h1 / h2 - 1) <= 0.10
        out["hot_reads_zero"] = all(out[f"hot-{n}"]["mb_per_req"] == 0 for n in ("one", "sib", "spread", "four"))
        out["hot_util_ok"] = all(out[f"hot-{n}"]["util"] >= 0.90 for n in ("one", "sib", "spread", "four"))
        out["common_h_valid"] = out["identity_ok"] and out["h1_h2_ok"] and out["hot_reads_zero"] and out["hot_util_ok"]
    return out


def w1(R, s):
    res = {}
    for name, pre in (("U-Q3 (smt cap-one)", "SMT-cap-one"), ("U-Q", "W1-UQ"), ("REPAIR proxy Q3", "W1-REP")):
        v = [cell(R, f"{pre}-{i}") for i in (1, 2, 3) if have(R, f"{pre}-{i}")]
        if v:
            u = st.median(x["user_s"] * 1e3 / x["requests"] for x in v)
            sy = st.median(x["sys_s"] * 1e3 / x["requests"] for x in v)
            res[name] = {"user_ms": u, "sys_ms": sy, "cpu_ms": st.median(x["cpu_ms_total"] / x["requests"] for x in v),
                         "matched_ms": (u / s["h2"] + sy) if "h2" in s else None, "reps": len(v)}
    return res


def summarize(res, out):
    R = Path(res)
    S = {"checks": {b: json.load(open(R / f"e44-check-{b}.json")) for b in ("Q3", "Q") if (R / f"e44-check-{b}.json").exists()}}
    for b in ("Q3", "Q"):
        S[f"probe_{b}"] = group(R, f"F-probe-{b}", 3)
        S[f"proxy_{b}"] = group(R, f"F-proxy-{b}", 1)
        S[f"local_{b}"] = group(R, f"F-local-{b}", 1)
    for k in ("complete8-Q3", "complete1-Q3", "sparse-Q3", "lag0-Q3", "lag64-Q3"):
        S[k.replace("-", "_")] = group(R, f"F-{k}", 3 if k.startswith(("complete", "sparse")) else 1)
    S["smt"] = smt(R)
    S["w1"] = w1(R, S["smt"])
    topo = R / "smt-config.txt"
    S["smt"]["config"] = topo.read_text().strip() if topo.exists() else None
    mach = R / "machine.txt"
    S["cpu_model"] = next((l.split(":", 1)[1].strip() for l in open(mach) if l.startswith("Model name")), None) if mach.exists() else None
    g = lambda k: (S.get(k) or {}).get("median_mb_per_nonempty")
    S["forecasts"] = {"F17": g("probe_Q3"), "F18": g("probe_Q"), "F19": S["smt"].get("h2"), "F20": g("complete8_Q3")}
    Path(out).write_text(json.dumps(S, indent=1), newline="\n")
    print(json.dumps({"forecasts": S["forecasts"], "cpu_model": S["cpu_model"], "smt": {k: S["smt"].get(k) for k in ("h1", "h2", "identity_2c1_c2", "common_h_valid")},
                      "w1": S["w1"], "groups": {k: (S[k] or {}).get("median_mb_per_nonempty") for k in S if k.startswith(("probe", "proxy", "local", "complete", "sparse", "lag"))}}, indent=1))


if __name__ == "__main__":
    {"summarize": summarize}[sys.argv[1]](*sys.argv[2:])
