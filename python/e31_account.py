"""E31a (25B §1): the unit check, the old views, and the measured accounting of one cache miss.

Reference block from the directive, unchanged: old_units, charge, capacity, scale_to_mean, check_units.

  e31_account.py checks                 the directive's unit checks and the E29 reproduction (|dW| < 1e-5 core-s)
  e31_account.py ingest RESULTS OUT     per-cell CPU / wall / read accounting and per-qid traces from an e31-cpu
                                        artifact directory (cells/*.tsv.gz + *.json), written to OUT (JSON)
"""
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))

# ----------------------------------------------------------------------------- directive reference code (unchanged)
from math import isfinite, ceil
from statistics import fmean

S = 953
def old_units():
    sweep, fixed, router = 9.03, 9.555, .512
    a = .911 * .526 * .322 * 100 * ((sweep+router)/fixed + 40/S)
    b = .953 * ((9.219865246 + (12.081-7.966)*.272)
                * (sweep/fixed + 40/S) + router)
    return a, b

def charge(rows, r=40, repair_factor=1.0):
    # All input times in CPU-ms. One unique measured query per row.
    # first_ms includes any no-floor rerun and routing features.
    # model_ms is missing policy CPU ONLY, zero when truly inline.
    # repair_ms is the per-qid single-shard proxy measured separately.
    assert rows and 0 <= r <= S and repair_factor >= 0
    assert len({x["qid"] for x in rows}) == len(rows)
    out = {}
    for x in rows:
        a,b,c = (float(x[k]) for k in ("first_ms","model_ms","repair_ms"))
        assert all(isfinite(z) and z >= 0 for z in (a,b,c)) and a+b > 0
        out[x["qid"]] = (S*(a+b) + r*repair_factor*c) / 1000
    return out

def capacity(work_s, hosts=46, smt=1.31, misses=60):
    cap = hosts*16*smt
    return dict(rho=work_s*misses/cap, critical_s=cap/misses,
                even_cpu_hosts=2*ceil(work_s*misses/(32*smt)),
                peak_misses=cap/work_s, average_qps_at_40pct=cap/work_s/1.2)

def scale_to_mean(costs, target):
    m = fmean(costs.values())
    return {q:v*target/m for q,v in costs.items()}

def check_units():
    a,b = old_units()
    assert abs(a-16.05642648)<1e-7 and abs(b-10.21332232)<1e-7
    x = charge([dict(qid="q",first_ms=9.03,model_ms=.512,repair_ms=9.555)])
    assert abs(x["q"]-9.475726)<1e-8
    assert capacity(a)["even_cpu_hosts"] == 46
    assert abs(capacity(a)["rho"]-.9991968)<1e-6
    assert abs(fmean(scale_to_mean({"a":1,"b":3},a).values())-a)<1e-10
    assert capacity(a,misses=61)["rho"]>1
check_units()


# ----------------------------------------------------------------------------- the unit table and E29 reproduction
def unit_table():
    a, b = old_units()
    be = 46 * 16 * 1.31 / 60
    return {"A_core_s": a, "B_core_s": b, "old_raw_cpu_proxy_core_s": .953 * (9.030 + .512) + .040 * 9.555,
            "break_even_46_at_60": be, "spare_margin_ms_per_shard_A": (be - a) / .953,
            "same_util_as_A_on_54": a * 46 / 54, "equal_util_saving": 1 - 46 / 54,
            "first_wave_shard_searches_per_s": 60 * 953, "per_host_at_46": 60 * 953 / 46}


def e29_reproduction():
    """E29's own work_per_miss at the published inputs against the directive's A/B (|d| < 1e-5 core-s)."""
    import e29_fleet as F
    a, b = old_units()
    W = F.work_per_miss()
    return {"e29_A": W[("Q+3/160", "A")], "e29_B": W[("Q+3/160", "B")], "directive_A": a, "directive_B": b,
            "dA": abs(W[("Q+3/160", "A")] - a), "dB": abs(W[("Q+3/160", "B")] - b),
            "Q160_A": W[("Q/160", "A")], "ok": abs(W[("Q+3/160", "A")] - a) < 1e-5 and abs(W[("Q+3/160", "B")] - b) < 1e-5}


def checks():
    check_units()
    t = unit_table()
    assert abs(t["break_even_46_at_60"] - 16.06933) < 1e-5 and abs(t["spare_margin_ms_per_shard_A"] - 0.01354) < 1e-5
    assert abs(t["same_util_as_A_on_54"] - 13.67770) < 1e-5 and abs(t["old_raw_cpu_proxy_core_s"] - 9.47573) < 1e-5
    print(json.dumps(t, indent=1))
    try:
        r = e29_reproduction()
        print(json.dumps(r, indent=1))
        assert r["ok"], r
    except ImportError as e:
        print("E29 reproduction skipped:", e)
    print("e31_account checks passed")


# ----------------------------------------------------------------------------- ingest an e31-cpu artifact
def read_rows(p):
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt") as f:
        head = f.readline().rstrip("\n").split("\t")
        rows = [dict(zip(head, line.rstrip("\n").split("\t"))) for line in f]
    num = lambda k, v: v if k == "digest" else int(v)
    return [{k: num(k, v) for k, v in r.items()} for r in rows]


def pct(xs, p):
    s = sorted(xs)
    return s[max(0, math.ceil(len(s) * p) - 1)] if s else float("nan")


def cg_num(text, key):
    for line in text.splitlines():
        parts = line.split()
        if parts and parts[0] == key:
            return int(parts[1])
    return None


def io_bytes(text, key="rbytes"):
    tot = 0
    for line in text.splitlines():
        for tok in line.split()[1:]:
            if tok.startswith(key + "="):
                tot += int(tok.split("=")[1])
    return tot


def proc_io(text, key):
    for line in text.splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1])
    return None


def cell_summary(cdir, name):
    h = json.loads((cdir / f"{name}.json").read_text())
    p = cdir / f"{name}.tsv.gz"
    rows = read_rows(p if p.exists() else cdir / f"{name}.tsv")
    n = len(rows)
    b, a = h["before"], h["after"]
    proc = h["process_cpu_ns"]
    thr = h["sum_request_thread_ns"]
    cgu = (cg_num(a["cgroup"].get("cpu.stat", ""), "usage_usec") or 0) - (cg_num(b["cgroup"].get("cpu.stat", ""), "usage_usec") or 0)
    thr_us = (cg_num(a["cgroup"].get("cpu.stat", ""), "throttled_usec") or 0) - (cg_num(b["cgroup"].get("cpu.stat", ""), "throttled_usec") or 0)
    rb = (proc_io(a["proc_io"], "read_bytes") or 0) - (proc_io(b["proc_io"], "read_bytes") or 0)
    cg_rb = io_bytes(a["cgroup"].get("io.stat", "")) - io_bytes(b["cgroup"].get("io.stat", ""))
    ev = a["cgroup"].get("memory.events", "")
    svc = [(r["finish_ns"] - r["start_ns"]) / 1e6 for r in rows]
    ratio = proc / thr if thr else float("nan")
    out = {"name": name, "arm": h["arm"], "workers": h["workers"], "requests": n, "wall_s": h["wall_ns"] / 1e9,
           "cpu_ms_per_req": proc / n / 1e6, "thread_ms_per_req": thr / n / 1e6, "process_over_thread": ratio,
           "cgroup_cpu_ms_per_req": cgu / n / 1e3, "cgroup_over_process": (cgu * 1e3 / proc) if proc else float("nan"),
           "throttled_frac": thr_us * 1e3 / h["wall_ns"] if h["wall_ns"] else 0.0,
           "req_per_s": n / (h["wall_ns"] / 1e9), "read_MB_per_req": rb / n / 1e6, "cgroup_read_MB_per_req": cg_rb / n / 1e6,
           "majflt_per_req": (a["majflt"] - b["majflt"]) / n, "svc_ms": {"p50": pct(svc, .5), "p95": pct(svc, .95), "p99": pct(svc, .99), "max": max(svc)},
           "retried": h["retried"], "bypass": h["bypass"], "unproven_final": h["unproven_final"], "reuse_rejected": h["u_reuse_rejected"],
           "oom": cg_num(ev, "oom") or 0, "oom_kill": cg_num(ev, "oom_kill") or 0, "memory_max": a["cgroup"].get("memory.max", "").strip(),
           "phases_ms": {k: sum(r[f"{k}_ns"] for r in rows) / n / 1e6 for k in ("router", "domain", "score", "retry", "reply")},
           "valid_thread_vs_process": abs(ratio - 1) <= 0.05, "valid_cgroup_vs_process": abs((cgu * 1e3 / proc) - 1) <= 0.10 if proc else False}
    sched = [r for r in rows if r["sched_ns"] >= 0]
    if sched:
        lag = [(r["start_ns"] - r["sched_ns"]) / 1e6 for r in sched]
        resp = [(r["finish_ns"] - r["sched_ns"]) / 1e6 for r in sched]
        out["open_loop"] = {"lag_ms_p99": pct(lag, .99), "resp_ms": {"p50": pct(resp, .5), "p95": pct(resp, .95), "p99": pct(resp, .99), "max": max(resp)}}
    # per-qid CPU (ms): thread CPU scaled by the pass's process / summed-thread ratio
    out["_per_ord_ms"] = [r["thread_ns"] * ratio / 1e6 for r in rows]
    out["_svc_ms"] = svc
    out["_retried"] = [r["retried"] for r in rows]
    out["_digest"] = [r["digest"] for r in rows]
    return out


def ingest(results, out):
    R = Path(results)
    cdir = R / "cells"
    cells = {}
    for p in sorted(cdir.glob("*.json")):
        name = p.name[:-5]
        try:
            cells[name] = cell_summary(cdir, name)
        except Exception as e:  # keep going; a broken cell is reported, not hidden
            cells[name] = {"name": name, "error": repr(e)}
    Path(out).write_text(json.dumps(cells))
    for name, c in cells.items():
        if "error" in c:
            print(name, "ERROR", c["error"])
            continue
        print(f"{name:12s} {c['arm']:6s} w{c['workers']} cpu {c['cpu_ms_per_req']:7.3f} thr {c['thread_ms_per_req']:7.3f} "
              f"p/t {c['process_over_thread']:.3f} cg/p {c['cgroup_over_process']:.3f} rps {c['req_per_s']:7.1f} "
              f"read {c['read_MB_per_req']:6.3f} p99 {c['svc_ms']['p99']:7.2f} retr {c['retried']} byp {c['bypass']}")


if __name__ == "__main__":
    {"checks": checks, "ingest": ingest}[sys.argv[1]](*sys.argv[2:])
