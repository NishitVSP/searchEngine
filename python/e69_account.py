"""28F E69 (REGISTRY-28F.md): per-cell accounting, calibration, branch decision and the frozen paired comparison.
Aggregates only, no payloads. Arm IDs are registry labels; the code (B or D), readahead and memory cap come from the
registry's arm table. The historical consumers (e54/e65/e68 accounting) are not modified.

  e69_account.py prep RESULTS | sanitize-topology IN OUT | same-filesystem T1 T2 | calibration OUTDIR
  e69_account.py branch OUTDIR OK | cell RESULTS PRIVATE TAG ARM | summarize RESULTS
"""
import hashlib
import json
import math
import os
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e69_io as X  # noqa: E402
from e54_account import SIZE, io, pct, tsv  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
METRICS = ("leaf", "legacy", "legacy_server", "top", "guest", "paid", "process", "p99", "server_p99", "rate", "leaf_rios")
PROBE = 268435456


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dump(p, obj):
    Path(p).write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def registry():
    return read(ROOT / os.environ.get("E69_REG", "docs/registry-28f.json"))


def arm_spec(arm, reg=None):
    return (reg or registry())["E69"]["arms"][arm]


def prep(results):
    m = read(Path(results) / "e58/meta.json")
    require(m["docs"] == 104938071, "generation")
    r = registry()
    m["registry_sha256"] = hashlib.sha256((ROOT / os.environ.get("E69_REG", "docs/registry-28f.json")).read_bytes()).hexdigest()
    m["branches"] = {k: {kk: v[kk] for kk in ("arms", "design") if kk in v} for k, v in r["E69"]["branches"].items()}
    m["arms"] = r["E69"]["arms"]
    Path(results, "e69").mkdir(parents=True, exist_ok=True)
    dump(Path(results) / "e69/meta.json", m)


def sanitize_topology(src, out):
    t = read(src)
    pub = {k: t[k] for k in ("fstype", "options", "mount_is_root", "edges", "read_ahead_kb", "page_size")}
    rev = {v: k for k, v in t["alias"].items()}
    pub["nodes"] = {a: {"major": int(n["mm"].split(":")[0]), "kind": n["kind"], "gendisk": n["gendisk"], "slaves": n["slaves"]}
                    for a, n in t["nodes"].items()}
    lay = t["layers"]
    pub["layers"] = {"top": t["alias"][lay["top"]], "leaf": [t["alias"][x] for x in lay["leaf"]], "stacked": lay["stacked"],
                     "status": lay["status"], "problems": lay["problems"]}
    pub["readahead_gendisk"] = t["alias"][t["readahead_gendisk_mm"]]
    pub["majors"] = sorted({int(x.split(":")[0]) for x in rev.values()})
    dump(out, pub)


def same_filesystem(a, b):
    require(read(a)["mounted"] == read(b)["mounted"], "probe file is not on the index filesystem")


# ---------------------------------------------------------------- calibration and branch

def calibration(outdir):
    C = Path(outdir) / "calibration"
    topo = read(Path(outdir) / "topology.json")
    direct = [read(C / f"direct-{k}.json") for k in (1, 2, 3) if (C / f"direct-{k}.json").exists()]
    mm = read(C / "mmap-1.json") if (C / "mmap-1.json").exists() else None
    idle = [read(C / f"idle-{k}.json") for k in (1, 2) if (C / f"idle-{k}.json").exists()]
    res = {"topology_status": topo["layers"]["status"], "stacked": topo["layers"]["stacked"], "direct": [], "problems": []}
    for d in direct:
        res["direct"].append({"leaf_rel_error": abs(d["leaf_bytes"] - PROBE) / PROBE, "guest_rel_error": abs(d["guest_bytes"] - PROBE) / PROBE,
                              "legacy_over_leaf": d["legacy_bytes"] / d["leaf_bytes"] if d["leaf_bytes"] else None,
                              "top_over_leaf": d["top_bytes"] / d["leaf_bytes"] if d["leaf_bytes"] else None,
                              "settled": d["settled"], "dd_bytes": d["dd_bytes"], "leaf_rios": d["leaf_rios"]})
    if mm:
        res["mmap"] = {"leaf_guest_rel": abs(mm["guest_bytes"] - mm["leaf_bytes"]) / mm["leaf_bytes"] if mm["leaf_bytes"] else None,
                       "leaf_over_probe": mm["leaf_bytes"] / PROBE, "legacy_over_leaf": mm["legacy_bytes"] / mm["leaf_bytes"] if mm["leaf_bytes"] else None,
                       "settled": mm["settled"]}
    res["idle"] = [{"leaf_bytes": i["leaf_bytes"], "guest_bytes": i["guest_bytes"], "legacy_bytes": i["legacy_bytes"]} for i in idle]
    if len(direct) != 3:
        res["problems"].append("missing direct probes")
    if topo["layers"]["status"] != "ok":
        res["problems"].append("topology unresolved: " + ", ".join(topo["layers"]["problems"]))
    res["max_direct_leaf_rel_error"] = max((x["leaf_rel_error"] for x in res["direct"]), default=None)
    res["max_direct_guest_rel_error"] = max((x["guest_rel_error"] for x in res["direct"]), default=None)
    res["max_mmap_leaf_guest_rel_error"] = (res.get("mmap") or {}).get("leaf_guest_rel")
    ok = (not res["problems"] and res["max_direct_leaf_rel_error"] is not None and res["max_direct_leaf_rel_error"] <= .05
          and res["max_direct_guest_rel_error"] <= .10 and res["max_mmap_leaf_guest_rel_error"] is not None
          and res["max_mmap_leaf_guest_rel_error"] <= .10 and all(x["settled"] for x in res["direct"]))
    res["probe_valid"] = bool(ok)
    dump(Path(outdir) / "calibration.json", res)
    print(json.dumps({k: res[k] for k in ("probe_valid", "max_direct_leaf_rel_error", "max_direct_guest_rel_error",
                                          "max_mmap_leaf_guest_rel_error", "problems")}))


def branch(outdir, ra_ok):
    cal = read(Path(outdir) / "calibration.json")
    if not cal["probe_valid"]:
        b, why = "native_incomplete", "calibration failed: " + "; ".join(cal["problems"] or ["probe outside tolerance"])
    elif str(ra_ok) == "1":
        b, why = "controlled", "readahead init, set and restore verified for 64, 128 and 256 sectors on one gendisk"
    else:
        b, why = "native", "readahead control not established; the stack was left untouched (native values only)"
    dump(Path(outdir) / "branch.json", {"branch": b, "reason": why})


# ---------------------------------------------------------------- cells

def memstat(text):
    out = {}
    for line in (text or "").splitlines():
        f = line.split()
        if len(f) == 2 and f[1].isdigit():
            out[f[0]] = int(f[1])
    return out


def psi_total(text):
    for line in (text or "").splitlines():
        if line.startswith("some"):
            return int(dict(x.split("=") for x in line.split()[1:])["total"])
    return None


def cell(results, private, tag, arm):
    private = Path(private)
    co, j, a2 = tag.split("-")
    require(a2 == arm, "tag and arm")
    spec = arm_spec(arm)
    n = SIZE[co]
    s, srv = read(private / (tag + ".json")), read(private / (tag + ".srv"))
    topo = read(private.parent / "topology.json")
    diag = read(private / (tag + ".e69.json"))
    plan = srv.get("e65") or {}
    b, a = s["before"], s["after"]
    cg = a["cgroup"]
    rows = tsv(private / (tag + ".tsv"))
    require([int(r["ord"]) for r in rows if r["ok"] == "1" and r["digest"]] == list(range(n)), "missing ordinal or digest")
    events = dict(x.split() for x in cg["memory.events"].splitlines())
    out = {k: s[k] for k in ("requests", "finished", "rc", "marks", "unproven", "bypass", "fallback", "retried",
                              "errors", "missing", "req_per_s", "generation", "ready", "wire_sha256")}
    out.update(arm=arm, code=spec["code"], cohort=co, block=int(j), cap=int(cg["memory.max"]), cap_expected=spec["cap_bytes"],
               swap=int(cg["memory.swap.max"]), peak=int(cg["memory.peak"]), oom=int(events["oom"]) + int(events["oom_kill"]),
               cpu_ns=a["process_cpu_ns"] - b["process_cpu_ns"], legacy_server_bytes=io(cg) - io(b["cgroup"]),
               p99_ms=s["client_latency_ms"]["p99"], server_p99_ms=s["server_latency_ms"]["p99"], p50_ms=s["client_latency_ms"]["p50"])
    require(out["wire_sha256"] == __import__("hashlib").sha256((private / (tag + ".wire")).read_bytes()).hexdigest(), "capture")
    out["plan_ok"] = (plan.get("mode") == spec["code"] and plan.get("random_applied") is False and plan.get("window_bytes") == 32768
                      and plan.get("advice") == "lookahead-heads")
    # E69 windows: settled (primary) and immediate (comparison), both from the client's snapshots in the same cgroup
    out["settled"] = X.metrics(diag["pre_settled"], diag["post_settled"], topo, n)
    out["immediate"] = X.metrics(diag["pre_immediate"], diag["post_immediate"], topo, n)
    out["pre_ok"], out["post_ok"] = diag["pre_ok"], diag["post_ok"]
    out["pre_wait_s"], out["post_wait_s"] = diag["pre_wait_s"], diag["post_wait_s"]
    out["window_ok"] = (diag["pre_settled"]["mono_ns"] <= diag["mark_sent_ns"] < diag["first_send_ns"]
                        and diag["last_recv_ns"] <= diag["post_immediate"]["mono_ns"])
    m0, m1 = memstat(diag["pre_settled"]["cgroup"].get("memory.stat")), memstat(diag["post_settled"]["cgroup"].get("memory.stat"))
    out["memory"] = {k: m1.get(k) for k in ("file", "anon", "kernel", "slab", "file_mapped")}
    out["memory"].update({f"{k}_delta": (m1.get(k, 0) - m0.get(k, 0)) for k in ("workingset_refault_file", "pgmajfault")})
    v0, v1 = diag["pre_settled"]["vmstat"], diag["post_settled"]["vmstat"]
    out["vmstat_delta"] = {k: v1[k] - v0[k] for k in v1 if k in v0}
    for f in ("memory.pressure", "io.pressure"):
        p0, p1 = psi_total(diag["pre_settled"]["cgroup"].get(f)), psi_total(diag["post_settled"]["cgroup"].get(f))
        out[f.replace(".", "_") + "_some_us"] = (p1 - p0) if p0 is not None and p1 is not None else None
    rs, rr = read(private / (tag + ".ra-set.json")), read(private / (tag + ".ra-restore.json"))
    out["ra"] = {"set": rs, "restore": rr}
    if spec["ra_sectors"] != "native":
        out["ra_ok"] = rs == [spec["ra_sectors"], spec["ra_sectors"] // 2] and isinstance(rr, list) and "error" not in rr
    else:
        out["ra_ok"] = rs == {} and rr == {}
    dump(Path(results) / "e69" / (tag + ".json"), out)
    print(tag, spec["code"], round(out["cpu_ns"] / n / 1e6, 3), "leaf", round(out["settled"]["leaf_MB"], 4),
          "legacy", round(out["settled"]["legacy_MB"], 4), "p99", out["p99_ms"], flush=True)


def valid(d, co, arm, j, n, ref, spec):
    r = d["ready"]
    return (d["cohort"] == co and d["arm"] == arm and d["block"] == j and d["requests"] == n and d["finished"] is True
            and d["marks"] == 1 and d["cap"] == spec["cap_bytes"] == d["cap_expected"]
            and all(d[k] == 0 for k in ("rc", "unproven", "bypass", "errors", "missing", "oom", "swap", "fallback"))
            and r["reuse"] and r["engine"] == "u" and r["ready"] and r.get("route_model") is None
            and d["generation"] == r["generation"] == ref["generation"] and d["plan_ok"] is True and d["code"] == spec["code"]
            and d["ra_ok"] is True and d["window_ok"] is True
            and all(math.isfinite(x) and x > 0 for x in (d["cpu_ns"], d["p99_ms"], d["req_per_s"])))


# ---------------------------------------------------------------- comparison

def boot(blocks, child, parent, key, seed=69029, draws=20000):
    rng = random.Random(seed)
    k = len(blocks)
    vals = []
    for _ in range(draws):
        s = [blocks[rng.randrange(k)] for _ in range(k)]
        vals.append(st.median(b[child][key] / b[parent][key] for b in s))
    vals.sort()
    return [vals[max(0, math.ceil(draws * .025) - 1)], vals[max(0, math.ceil(draws * .975) - 1)]]


def pair(blocks, child, parent):
    out = {k: st.median(b[child][k] / b[parent][k] for b in blocks) for k in METRICS if all(b[parent][k] for b in blocks)}
    out["lower_leaf_blocks"] = sum(b[child]["leaf"] < b[parent]["leaf"] for b in blocks)
    out["blocks"] = len(blocks)
    out["block_ratios"] = [{k: b[child][k] / b[parent][k] for k in ("leaf", "paid", "p99", "rate") if b[parent][k]} for b in blocks]
    out["boot_leaf"] = boot(blocks, child, parent, "leaf")
    out["boot_p99"] = boot(blocks, child, parent, "p99")
    return out


def evaluate(meta, cells, audits, cal, br):
    reg = registry()
    E = reg["E69"]
    bname = br["branch"]
    des = E["branches"][bname]["design"]
    arms = E["branches"][bname]["arms"]
    expect = sum(len(des[c]) * len(des[c][0]) for c in ("measure", "load"))
    res = {"branch": bname, "planned_cells": expect, "present_cells": len(cells), "invalid": [], "cohorts": {},
           "correctness": {"capture_mismatches": 0, "audit_mismatches": 0, "retry_mismatches": 0, "responses": 0,
                           "rescored_responses": 0, "digest_checked_responses": 0}, "accounting": {}}
    res["complete"] = len(cells) == expect
    agree10, agree_max, unsettled = {}, 0.0, 0
    for co in ("measure", "load"):
        n = SIZE[co]
        common = meta["common"][co]["common_ms"]
        rows = des[co]
        first = f"{co}-1-{rows[0][0]}"
        if first not in cells:
            continue
        ref = cells[first]
        blocks = []
        for j, row in enumerate(rows, 1):
            blk = {"block": j, "order": row}
            for arm in row:
                d = cells.get(f"{co}-{j}-{arm}")
                if d is None:
                    res["invalid"].append(f"{co}-{j}-{arm} missing")
                    continue
                if not valid(d, co, arm, j, n, ref, E["arms"][arm]):
                    res["invalid"].append(f"{co}-{j}-{arm}")
                c = res["correctness"]
                c["responses"] += n
                c["capture_mismatches"] += int(d["wire_sha256"] != ref["wire_sha256"] or d["retried"] != ref["retried"])
                cpu = d["cpu_ns"] / n / 1e6
                S = d["settled"]
                blk[arm] = {"leaf": S["leaf_MB"], "legacy": S["legacy_MB"], "legacy_server": d["legacy_server_bytes"] / n / 1e6,
                            "top": S["top_MB"], "guest": S["guest_MB"], "process": cpu, "paid": cpu + common, "p99": d["p99_ms"],
                            "server_p99": d["server_p99_ms"], "rate": d["req_per_s"], "leaf_rios": S["leaf_rios"] / n,
                            "immediate_leaf": d["immediate"]["leaf_MB"]}
                x = abs(S["guest_MB"] - S["leaf_MB"]) / S["leaf_MB"] if S["leaf_MB"] > 0 else None   # recomputed, not trusted
                key = f"{co} {arm}"
                agree10.setdefault(key, []).append(x is not None and x <= .10)
                agree_max = max(agree_max, x if x is not None else math.inf)
                unsettled += int(not (d["pre_ok"] and d["post_ok"]))
            blocks.append(blk)
        g = {"blocks": blocks, "common_ms": common, "absolute": {}}
        full = [b for b in blocks if all(a in b for a in arms)]
        for arm in arms:
            vals = [b[arm] for b in blocks if arm in b]
            if vals:
                g["absolute"][arm] = {k: st.median(v[k] for v in vals) for k in METRICS}
            au = audits.get(f"audit-{co}-{arm}")
            if au is None:
                res["invalid"].append(f"audit-{co}-{arm} missing")
                continue
            require(au["requests"] == n and au["hits"] >= au["prefix"] > 0 and au["hits"] <= 160 * n, "audit count")
            res["correctness"]["audit_mismatches"] += au["mismatches"]
            res["correctness"]["retry_mismatches"] += int(au["retries"] != ref["retried"] or au["fallback"] != 0)
            res["correctness"]["rescored_responses"] += n
        g["pairs"] = {}
        names = {"controlled": [("D1", "B1"), ("F1", "E"), ("C", "B1"), ("E", "B1"), ("F1", "D1"), ("B1", "A"), ("F1", "A"), ("D1", "A")],
                 "native": [("DH", "BH"), ("DL", "BL"), ("DL", "DH"), ("BL", "BH")], "native_incomplete": [("DH", "BH")]}[bname]
        for c_, p_ in names:
            if full:
                g["pairs"][f"{c_}/{p_}"] = pair(full, c_, p_)
        res["cohorts"][co] = g
    c = res["correctness"]
    c["digest_checked_responses"] = c["responses"] - c["rescored_responses"]
    c["violations"] = c["capture_mismatches"] + c["audit_mismatches"] + c["retry_mismatches"]
    share = {k: sum(v) / len(v) for k, v in agree10.items()}
    acc_ok = (cal["probe_valid"] and res["complete"] and not unsettled and share and min(share.values()) >= .90 and agree_max <= .20)
    res["accounting"] = {"probe_valid": cal["probe_valid"], "cells_within_10pct_share": share, "max_cell_leaf_guest": agree_max,
                         "unsettled_cells": unsettled, "primary_valid": bool(acc_ok)}
    res["gates"] = gates(res, reg, cal)
    return res


def gates(res, reg, cal):
    G = reg["E69"]["gates"]
    out = {"integrity": res["correctness"]["violations"] == 0 and not res["invalid"] and res["complete"]}
    acc = res["accounting"]["primary_valid"]
    if res["branch"] == "controlled":
        P = G["primary"]
        ok = out["integrity"] and acc
        detail = {}
        for c_, p_ in P["pairs"]:
            for co in ("measure", "load"):
                r = res["cohorts"][co]["pairs"].get(f"{c_}/{p_}")
                if r is None:
                    ok = False
                    continue
                checks = {"leaf_read": r["leaf"] <= P["leaf_read_max"], "lower_blocks": r["lower_leaf_blocks"] >= P["lower_blocks_min"],
                          "paid": r["paid"] <= P["paid_max"], "p99": r["p99"] <= P["p99_max"], "rate": r["rate"] >= P["rate_min"]}
                detail[f"{c_}/{p_} {co}"] = checks
                ok = ok and all(checks.values())
        out["primary"] = {"pass": bool(ok), "checks": detail}
        mem = {}
        for c_, p_ in G["memory"]["pairs"]:
            rs = [res["cohorts"][co]["pairs"][f"{c_}/{p_}"] for co in ("measure", "load")]
            mem[f"{c_}/{p_}"] = {"material": all(r["leaf"] > 1.05 for r in rs) or all(r["p99"] > 1.10 for r in rs)}
        out["memory"] = mem
    # duplicated accounting (job-4 evidence only)
    lay_stacked = cal.get("stacked")
    dl = [x["legacy_over_leaf"] for x in cal.get("direct", []) if x["legacy_over_leaf"]]
    ref = "B1" if res["branch"] == "controlled" else "DH"
    def med_ratio(co, k):      # median over the reference arm's cells of the same cell's k / leaf (never a ratio of medians)
        v = [b[ref][k] / b[ref]["leaf"] for b in res["cohorts"].get(co, {}).get("blocks", []) if ref in b and b[ref]["leaf"] > 0]
        return st.median(v) if v else None
    cell_ratios = [x for x in (med_ratio(co, "legacy") for co in ("measure", "load")) if x is not None]
    top_ratios = [x for x in (med_ratio(co, "top") for co in ("measure", "load")) if x is not None]
    if acc and lay_stacked and dl and all(1.8 <= x <= 2.2 for x in dl) and len(cell_ratios) == 2 and all(1.8 <= x <= 2.2 for x in cell_ratios) \
            and all(.90 <= x <= 1.10 for x in top_ratios):
        dup = "duplicated accounting on this VM"
    elif acc and not lay_stacked and dl and all(.95 <= x <= 1.05 for x in dl) and len(cell_ratios) == 2 and all(.95 <= x <= 1.05 for x in cell_ratios):
        dup = "single-layer reporting on this VM"
    else:
        dup = "unresolved"
    out["accounting_layers"] = {"verdict": dup, "direct_legacy_over_leaf": dl, "cell_legacy_over_leaf": cell_ratios, "top_over_leaf": top_ratios}
    return out


def summarize(results):
    R = Path(results) / "e69"
    meta = read(R / "meta.json")
    cal = read(R / "calibration.json")
    br = read(R / "branch.json")
    cells = {p.stem: read(p) for p in R.glob("*-*-*.json") if p.stem.split("-")[0] in ("measure", "load")}
    audits = {p.stem: read(p) for p in R.glob("audit-*.json")}
    res = evaluate(meta, cells, audits, cal, br)
    dump(R / "e69.json", res)
    print(json.dumps({"branch": res["branch"], "complete": res["complete"], "invalid": res["invalid"][:5],
                      "correctness": res["correctness"], "accounting": res["accounting"]["primary_valid"],
                      "gates": {k: (v if not isinstance(v, dict) else v.get("pass", v.get("verdict"))) for k, v in res["gates"].items()}}))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"prep": lambda: prep(args[0]), "sanitize-topology": lambda: sanitize_topology(*args), "same-filesystem": lambda: same_filesystem(*args),
     "calibration": lambda: calibration(args[0]), "branch": lambda: branch(*args), "cell": lambda: cell(*args),
     "summarize": lambda: summarize(args[0])}[cmd]()
