"""28D E65 (REGISTRY-28D.md): per-cell accounting and the frozen Williams comparison. Aggregates only, no payloads.

  e65_account.py prep ROOT                 copies the E58 generation/common meta and the frozen design
  e65_account.py cell ROOT PRIVATE TAG MODE  one cell (TAG = cohort-block-mode), checks the server's resolved mode
  e65_account.py summarize ROOT            correctness, within-block ratios, gates -> ROOT/e65/e65.json
"""
import hashlib
import json
import math
import statistics as st
import sys
from pathlib import Path

from e54_account import MAXMEM, SIZE, io, pct, tsv

ROOT = Path(__file__).resolve().parents[1]
MODES = ["B", "C", "R", "D", "F"]
METRICS = ("paid", "process", "read", "p99", "server_p99", "rate")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def registry():
    import os
    return read(ROOT / os.environ.get("E65_REG", "docs/registry-28d.json"))


def design():
    return registry()["E65"]["design"]


def prep(root):
    m = read(root / "e58/meta.json")
    require(m["docs"] == 104938071, "generation")
    m["design"] = design()
    m["arms"] = registry()["E65"]["arms"]
    dump(root / "e65/meta.json", m)


def cell(root, private, tag, mode):
    co, j, arm = tag.split("-")
    require(arm == mode and mode in MODES, "tag and mode")   # MODES: every mode the binary knows
    n = SIZE[co]
    s = read(private / (tag + ".json"))
    srv = read(private / (tag + ".srv"))
    plan = srv.get("e65") or {}
    b, a = s["before"], s["after"]
    cg = a["cgroup"]
    rows = tsv(private / (tag + ".tsv"))
    good = [int(r["ord"]) for r in rows if r["ok"] == "1" and r["digest"]]
    require(good == list(range(n)), "missing ordinal or digest")
    events = dict(x.split() for x in cg["memory.events"].splitlines())
    client = [(int(r["recv_ns"]) - int(r["send_ns"])) / 1e6 for r in rows]
    require(pct(client, .99) == s["client_latency_ms"]["p99"] and min(client) > 0, "p99")
    out = {k: s[k] for k in ("requests", "finished", "rc", "marks", "unproven", "bypass", "fallback", "retried",
                              "errors", "missing", "req_per_s", "generation", "ready", "wire_sha256")}
    out.update(cpu_ns=a["process_cpu_ns"] - b["process_cpu_ns"], read_bytes=io(cg) - io(b["cgroup"]), cap=int(cg["memory.max"]),
               swap=int(cg["memory.swap.max"]), peak=int(cg["memory.peak"]), oom=int(events["oom"]) + int(events["oom_kill"]),
               p99_ms=s["client_latency_ms"]["p99"], server_p99_ms=s["server_latency_ms"]["p99"], p50_ms=s["client_latency_ms"]["p50"],
               arm=arm, block=int(j), cohort=co, plan=plan)
    require(out["wire_sha256"] == hashlib.sha256((private / (tag + ".wire")).read_bytes()).hexdigest(), "capture")
    # the server's resolved plan must be the requested one; a mismatch invalidates the cell (recorded, not fatal)
    out["plan_ok"] = (plan.get("mode") == mode and plan.get("random_applied") is (mode == "R")
                      and plan.get("window_bytes") == (8192 if mode in ("F", "W") else 32768) and plan.get("advice") == "lookahead-heads")
    dump(root / "e65" / (tag + ".json"), out)
    print(tag, out["cpu_ns"] / n / 1e6, out["read_bytes"] / n / 1e6, out["p99_ms"], flush=True)


def valid(d, co, mode, j, n, ref):
    r = d["ready"]
    return (d["cohort"] == co and d["arm"] == mode and d["block"] == j and d["requests"] == n and d["finished"] is True
            and d["marks"] == 1 and d["cap"] == MAXMEM and all(d[k] == 0 for k in ("rc", "unproven", "bypass", "errors", "missing", "oom", "swap"))
            and r["reuse"] and r["engine"] == "u" and r["ready"] and r.get("route_model") is None and d["generation"] == r["generation"] == ref["generation"]
            and d["fallback"] == 0 and d["plan_ok"] is True
            and all(math.isfinite(d[k]) and d[k] > 0 for k in ("read_bytes", "cpu_ns", "p99_ms", "req_per_s")))


def evaluate(meta, cells, audits):
    des = meta["design"]
    nmodes = len(des["measure"][0])
    expect = sum(len(des[c]) * nmodes for c in ("measure", "load"))
    require(len(cells) == expect, f"cell count {len(cells)} != {expect}")
    res = {"correctness": {"capture_mismatches": 0, "audit_mismatches": 0, "retry_mismatches": 0, "responses": 0}, "invalid": [], "cohorts": {}}
    for co in ("measure", "load"):
        n = SIZE[co]
        common = meta["common"][co]["common_ms"]
        require(common > 0, "common")
        ref = cells[f"{co}-1-B"]
        blocks = []
        for j, row in enumerate(des[co], 1):
            blk = {"block": j, "order": "".join(row)}
            for mode in row:
                d = cells[f"{co}-{j}-{mode}"]
                if not valid(d, co, mode, j, n, ref):
                    res["invalid"].append(f"{co}-{j}-{mode}")
                c = res["correctness"]
                c["responses"] += n
                c["capture_mismatches"] += int(d["wire_sha256"] != ref["wire_sha256"] or d["retried"] != ref["retried"])
                cpu = d["cpu_ns"] / n / 1e6
                blk[mode] = {"process": cpu, "paid": cpu + common, "read": d["read_bytes"] / n / 1e6, "p99": d["p99_ms"],
                             "server_p99": d["server_p99_ms"], "rate": d["req_per_s"]}
            blk["ratios"] = {m: {k: blk[m][k] / blk["B"][k] for k in METRICS} for m in row if m != "B"}
            blocks.append(blk)
        g = {"blocks": blocks, "common_ms": common}
        for m in meta.get("arms", MODES):
            g[m] = {"absolute": {k: st.median(b[m][k] for b in blocks) for k in METRICS}}
            if m != "B":
                g[m]["ratio"] = {k: st.median(b["ratios"][m][k] for b in blocks) for k in METRICS}
                g[m]["blocks_reducing_reads"] = sum(b["ratios"][m]["read"] < 1 for b in blocks)
            au = audits[f"audit-{co}-{m}"]
            require(au["requests"] == n and au["hits"] >= au["prefix"] > 0 and au["hits"] <= 160 * n, "audit count")
            res["correctness"]["audit_mismatches"] += au["mismatches"]
            res["correctness"]["retry_mismatches"] += int(au["retries"] != ref["retried"] or au["fallback"] != 0)
        res["cohorts"][co] = g
    c = res["correctness"]
    c["violations"] = c["capture_mismatches"] + c["audit_mismatches"] + c["retry_mismatches"]
    need_blocks = math.ceil(2 * len(des["measure"]) / 3)
    gates = {}
    for m in [x for x in meta.get("arms", MODES) if x != "B"]:
        sys_ok = cpu_ok = c["violations"] == 0 and not res["invalid"]
        for co in ("measure", "load"):
            r = res["cohorts"][co][m]
            sys_ok = sys_ok and r["ratio"]["read"] <= .90 and r["ratio"]["paid"] <= 1.03 and r["ratio"]["p99"] <= 1.10 and r["blocks_reducing_reads"] >= need_blocks
            cpu_ok = cpu_ok and r["ratio"]["paid"] <= .85 and r["ratio"]["read"] <= 1.00 and r["ratio"]["p99"] <= 1.10
        lower = {co: sum(b["ratios"][m]["paid"] < 1 for b in res["cohorts"][co]["blocks"]) for co in ("measure", "load")}
        gates[m] = {"systems_survivor": sys_ok, "cpu_survivor": cpu_ok, "blocks_lower_cpu": lower}
    res["gates"] = gates
    res["blocks_needed"] = need_blocks
    return res


def collect(out):
    meta = read(out / "meta.json")
    cells = {p.stem: read(p) for p in out.glob("*.json") if p.stem.split("-")[0] in SIZE and p.stem.count("-") == 2}
    audits = {p.stem: read(p) for p in out.glob("audit-*.json")}
    return evaluate(meta, cells, audits)


if __name__ == "__main__":
    cmd, root = sys.argv[1], Path(sys.argv[2])
    if cmd == "prep":
        prep(root)
    elif cmd == "cell":
        cell(root, Path(sys.argv[3]), sys.argv[4], sys.argv[5])
    elif cmd == "summarize":
        r = collect(root / "e65")
        dump(root / "e65/e65.json", r)
        print("E65", json.dumps(r["gates"]), r["invalid"], r["correctness"])
    else:
        raise ValueError(cmd)
