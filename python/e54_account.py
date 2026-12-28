"""E54 (27C, REGISTRY-27C.md) accounting: validate each production cell, then pair ratios and the registered price gate.

  e54_account.py validate-cell --root R --name NAME --cohort measure|load --kind R3|R0|I --budget Q3|Q --model-fnv HEX
  e54_account.py summarize --root R --arm I3|I0 --out OUT.json
Standard library only. A cell is valid only with its fresh JSON, TSV, time and cgroup files, the registered request count,
complete ordinals 0..n-1, positive CPU and read counters, no OOM, no bypass, no unproved reply, the right budget file
and model (the loaded digest) and router counters consistent with the arm.
"""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
SIZE = {"measure": 1000, "load": 2000}
MAXMEM = 2906 * 1048576


def io(cg, key="rbytes"):
    return sum(int(f.split("=")[1]) for l in cg.get("io.stat", "").splitlines() for f in l.split()[1:] if f.startswith(key + "="))


def tsv(p):
    lines = Path(p).read_text().splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in lines[1:]]


def pct(v, q):
    s = sorted(v)
    return s[max(0, math.ceil(len(s) * q) - 1)]


def cell(root, name):
    C = Path(root) / "cells"
    j = json.loads((C / f"{name}.json").read_text())
    rows = tsv(C / f"{name}.tsv")
    after = j.get("settled") or j["after"]
    n = j["requests"]
    lat = [(int(r["finish_ns"]) - int(r["start_ns"])) / 1e6 for r in rows]
    ev = after["cgroup"].get("memory.events", "")
    oom = sum(int(l.split()[1]) for l in ev.splitlines() if l.split() and l.split()[0] in ("oom", "oom_kill"))
    return {"requests": n, "rust_ms": j["process_cpu_ns"] / n / 1e6, "read_mb": (io(after["cgroup"]) - io(j["before"]["cgroup"])) / n / 1e6,
            "p99_ms": pct(lat, .99), "p50_ms": pct(lat, .5), "req_per_s": n / (j["wall_ns"] / 1e9), "oom": oom,
            "peak_mib": int(after["cgroup"].get("memory.peak", "0").strip() or 0) / 2 ** 20, "bypass": j["bypass"],
            "unproven_final": j["unproven_final"], "retried": j["retried"], "ords": [int(r["ord"]) for r in rows],
            "ndomain": [int(r["ndomain"]) for r in rows], "digests": [r["digest"] for r in rows], "json": j}


def validate(a):
    C = Path(a.root) / "cells"
    errs = []
    failed = Path(a.root) / "failed-cells.txt"
    if failed.exists() and a.name in failed.read_text().split():
        errs.append("listed in failed-cells.txt")
    for ext in ("json", "tsv", "time", "cg", "sh"):
        if not (C / f"{a.name}.{ext}").exists():
            errs.append(f"missing .{ext}")
    if errs:
        return finish(a, errs)
    c = cell(a.root, a.name)
    j = c["json"]
    n = SIZE[a.cohort]
    if c["requests"] != n or c["ords"] != list(range(n)):
        errs.append("request count or ordinals")
    if not (c["rust_ms"] > 0 and c["read_mb"] > 0 and math.isfinite(c["p99_ms"])):
        errs.append("nonpositive or missing counters")
    if c["oom"] or c["bypass"] or c["unproven_final"]:
        errs.append("oom, bypass or unproved reply")
    cg = (C / f"{a.name}.cg").read_text().split()
    if cg[:2] != ["max", str(MAXMEM)] or "swapmax" not in cg or cg[cg.index("swapmax") + 1] != "0":
        errs.append("cgroup limits")
    sh = (C / f"{a.name}.sh").read_text()
    want_b = "budgets-E21-Q3.tsv" if a.budget == "Q3" else "budgets-E21-Q.tsv"
    if f"/{want_b}" not in sh or f"/{a.cohort}.tsv" not in sh:
        errs.append("budget or cohort file")
    is_i = a.kind == "I"
    if is_i != ("--route-model" in sh) or is_i != bool(j.get("route_model")):
        errs.append("route model flag")
    if is_i:
        if j.get("route_model_fnv64") != a.model_fnv or j.get("route_impl") != "fast":
            errs.append("loaded model digest or implementation")
        calls = j.get("router_calls", 0)
        if calls != j["requests"] + j.get("warm_requests", 0):
            errs.append(f"router calls {calls} != requests + warm")
        if j.get("champion_advice_ok") is not True:
            errs.append("random advice")
        fb = j.get("router_fallback_lists", 0) + j.get("router_fallback_triples", 0)
        if fb > 0.01 * calls:
            errs.append("fallback above 1%")
    elif j.get("router_calls", 0):
        errs.append("router invoked on an R cell")
    # repeatability of digests within the same arm and cohort
    prev = sorted(p for p in C.glob(f"*-{a.kind}.valid.json") if json.loads(p.read_text()).get("cohort") == a.cohort
                  and json.loads(p.read_text()).get("budget") == a.budget and json.loads(p.read_text()).get("ok"))
    if prev:
        ref = json.loads(prev[0].read_text())["digest_sha"]
        if ref != digest_sha(c["digests"]):
            errs.append("digests differ from an earlier cell of the same arm and cohort")
    return finish(a, errs, c)


def digest_sha(d):
    import hashlib
    return hashlib.sha256("\n".join(d).encode()).hexdigest()


def finish(a, errs, c=None):
    out = {"name": a.name, "cohort": a.cohort, "kind": a.kind, "budget": a.budget, "ok": not errs, "errors": errs}
    if c:
        out |= {k: c[k] for k in ("rust_ms", "read_mb", "p99_ms", "p50_ms", "req_per_s", "peak_mib", "retried")}
        out["digest_sha"] = digest_sha(c["digests"])
        out["ndomain_sha"] = digest_sha([str(x) for x in c["ndomain"]])
    (Path(a.root) / "cells" / f"{a.name}.valid.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    if errs:
        sys.exit(5)


def common_ms(root, cohort):
    R = Path(root)
    rows = tsv(R / f"policy-{cohort if cohort == 'measure' else 'load'}.tsv")
    pol = statistics.fmean(int(r["thread_ns"]) for r in rows) / 1e6
    pol_proc = statistics.fmean(int(r["process_ns"]) for r in rows) / 1e6
    diffs = []
    for k in (1, 2, 3):
        f = [float(x) for x in (R / f"e54/stem-{cohort}-full-{k}.txt").read_text().split()]
        e = [float(x) for x in (R / f"e54/stem-{cohort}-empty-{k}.txt").read_text().split()]
        diffs.append((f[1] + f[2]) - (e[1] + e[2]))
    stem = max(0.0, statistics.median(diffs)) * 1000 / len(rows)
    return {"policy_thread_ms": pol, "policy_process_ms": pol_proc, "stem_ms": stem, "common_ms": pol + stem, "stem_diffs_s": diffs}


def cost27c(arm, cohorts):
    from math import isfinite
    from statistics import median
    if arm not in ("I3", "I0") or set(cohorts) != {"measure", "load"}:
        raise ValueError("arm or cohort")
    cpu, iol, stable = (1.020, 1.020, 1.05) if arm == "I3" else (.90, .95, .95)
    for name, n in (("measure", 5), ("load", 2)):
        rows = cohorts[name]
        if len(rows) != n or sorted(r["id"] for r in rows) != list(range(1, n + 1)):
            return False
        if any(r["valid"] is not True for r in rows):
            return False
        for key, lim in (("paid", cpu), ("rust", cpu), ("io", iol), ("p99", 1.10)):
            v = [r[key] for r in rows]
            if not all(isfinite(x) and x > 0 for x in v) or median(v) > lim:
                return False
        if n == 5 and sum(max(r["paid"], r["rust"]) <= stable for r in rows) < 4:
            return False
    return True


def pairs(root, arm, group, ref, n, cohort, com):
    out = []
    C = Path(root) / "cells"
    for i in range(1, n + 1):
        a, b = f"{arm}-{group}-p{i}-{ref}", f"{arm}-{group}-p{i}-I"
        va, vb = C / f"{a}.valid.json", C / f"{b}.valid.json"
        if not (va.exists() and vb.exists()):
            continue
        x, y = json.loads(va.read_text()), json.loads(vb.read_text())
        valid = x["ok"] and y["ok"]
        row = {"id": i, "valid": valid}
        if valid:
            row |= {"rust": y["rust_ms"] / x["rust_ms"], "paid": (y["rust_ms"] + com) / (x["rust_ms"] + com), "io": y["read_mb"] / x["read_mb"],
                    "p99": y["p99_ms"] / x["p99_ms"], "throughput": y["req_per_s"] / x["req_per_s"], "ref": x, "I": y}
        out.append(row)
    return out


def summarize(a):
    R = Path(a.root)
    com = {c: common_ms(R, c) for c in ("measure", "load")}
    res = {"arm": a.arm, "common": com}
    groups = {"measure": pairs(R, a.arm, "primary", "R3", 5, "measure", com["measure"]["common_ms"]),
              "load": pairs(R, a.arm, "load", "R3", 2, "load", com["load"]["common_ms"])}
    res["groups"] = groups
    agg = {}
    for g, rows in groups.items():
        ok = [r for r in rows if r["valid"]]
        f = statistics.median if g == "measure" else statistics.fmean
        agg[g] = {k: f([r[k] for r in ok]) for k in ("paid", "rust", "io", "p99", "throughput")} if ok else None
        if ok:
            agg[g]["pairs"] = len(ok)
            agg[g]["all_ratios"] = {k: [r[k] for r in ok] for k in ("paid", "rust", "io", "p99")}
            if g == "measure" and len(ok) == 5:
                agg[g]["leave_one_out_paid"] = [statistics.median([r["paid"] for j, r in enumerate(ok) if j != i]) for i in range(5)]
    res["aggregate"] = agg
    res["price_gate"] = cost27c(a.arm, groups)
    if a.arm == "I0":
        res["native_diag"] = {"measure": pairs(R, a.arm, "qdiag", "R0", 2, "measure", com["measure"]["common_ms"]),
                              "load": pairs(R, a.arm, "qload", "R0", 2, "load", com["load"]["common_ms"])}
        d = [r["paid"] for r in res["native_diag"]["measure"] if r["valid"]]
        res["native_I0_over_R0_paid_mean_measure"] = statistics.fmean(d) if len(d) == 2 else None
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({"arm": a.arm, "price_gate": res["price_gate"], "aggregate": {k: (v and {x: v[x] for x in ("paid", "rust", "io", "p99")}) for k, v in agg.items()}}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["validate-cell", "summarize"])
    ap.add_argument("--root", required=True)
    ap.add_argument("--name")
    ap.add_argument("--cohort", choices=["measure", "load"])
    ap.add_argument("--kind", choices=["R3", "R0", "I"])
    ap.add_argument("--budget", choices=["Q3", "Q"])
    ap.add_argument("--model-fnv")
    ap.add_argument("--arm", choices=["I3", "I0"])
    ap.add_argument("--out")
    a = ap.parse_args()
    validate(a) if a.cmd == "validate-cell" else summarize(a)
