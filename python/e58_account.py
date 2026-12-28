"""Aggregate the post-warm E38 counters and audit E58 pairs. No private payloads in this output."""
import hashlib
import json
import math
import statistics as st
import sys
from pathlib import Path

from e54_account import MAXMEM, SIZE, common_ms, io, pct, tsv

MODEL = "7f75aef7eec26979"
SHA = "b041816971bcb607579b687b261f9fb37cc9eab05763d6071ff900b313ca3bf5"
ORDERS = {"measure": ["RI", "IR", "RI", "IR", "RI"], "load": ["RI", "IR"]}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def prep(root):
    d = read(root / "e54/meta.json")
    require(d["model_sha256"] == SHA and d["model_fnv64"] == MODEL and d["docs"] == 104938071, "generation")
    d["common"] = {}
    for co, n in SIZE.items():
        p = read(root / f"policy-{co}.json")
        require(p["queries"] == n and p["route_or_budget_mismatches"] == 0, "common inputs")
        d["common"][co] = common_ms(root, co)
    dump(root / "e58/meta.json", d)


def cell(root, private, tag):
    co, j, arm = tag.split("-")
    n = SIZE[co]
    s = read(private / (tag + ".json"))
    b, a = s["before"], s["after"]
    cg = a["cgroup"]
    rows = tsv(private / (tag + ".tsv"))
    good_rows = [int(r["ord"]) for r in rows if r["ok"] == "1" and r["digest"]]
    require(good_rows == list(range(n)), "missing ordinal or digest")
    events = dict(x.split() for x in cg["memory.events"].splitlines())
    client = [(int(r["recv_ns"]) - int(r["send_ns"])) / 1e6 for r in rows]
    require(pct(client, .99) == s["client_latency_ms"]["p99"] and min(client) > 0, "p99")
    out = {k: s[k] for k in ("requests", "finished", "rc", "marks", "unproven", "bypass", "fallback", "retried",
                              "errors", "missing", "req_per_s", "generation", "ready", "wire_sha256")}
    out.update(cpu_ns=a["process_cpu_ns"] - b["process_cpu_ns"],
               read_bytes=io(cg) - io(b["cgroup"]), cap=int(cg["memory.max"]), swap=int(cg["memory.swap.max"]),
               peak=int(cg["memory.peak"]), oom=int(events["oom"]) + int(events["oom_kill"]),
               p99_ms=s["client_latency_ms"]["p99"], server_p99_ms=s["server_latency_ms"]["p99"],
               p50_ms=s["client_latency_ms"]["p50"], arm=arm, pair=int(j), cohort=co)
    require(out["wire_sha256"] == hashlib.sha256((private / (tag + ".wire")).read_bytes()).hexdigest(), "capture")
    dump(root / "e58" / (tag + ".json"), out)
    print(tag, out["cpu_ns"]/n/1e6, out["read_bytes"]/n/1e6, out["p99_ms"], flush=True)


def evaluate(meta, cells, audits):
    require(meta["model_sha256"] == SHA and meta["model_fnv64"] == MODEL and meta["docs"] == 104938071, "model or generation")
    require(len(cells) == 14 and len(audits) == 4, "cell count")
    result = {"correctness": {"mismatches": 0, "distinct": 0, "responses": 0}, "invalid": [], "failed": []}
    for co, order in ORDERS.items():
        n = SIZE[co]
        com = meta["common"][co]
        common = com["common_ms"]
        require(common > 0 and math.isclose(common, com["policy_thread_ms"] + com["stem_ms"]), "common")
        pairs = []
        for i, turn in enumerate(order, 1):
            pair = {"pair": i, "order": turn}
            for arm in ("R3", "I0"):
                tag = f"{co}-{i}-{arm}"
                d = cells[tag]
                ref = cells[f"{co}-1-{arm}"]
                au = audits[f"audit-{co}-{arm}"]
                ready = d["ready"]
                ok = (d["cohort"] == co and d["arm"] == arm and d["pair"] == i and d["requests"] == n
                      and d["finished"] is True and d["marks"] == 1 and d["cap"] == MAXMEM
                      and all(d[k] == 0 for k in ("rc", "unproven", "bypass", "errors", "missing", "oom", "swap"))
                      and ready["reuse"] and ready["engine"] == "u" and ready["ready"]
                      and ready["route_model"] == (MODEL if arm == "I0" else None)
                      and d["generation"] == ready["generation"] == ref["generation"]
                      and 0 <= d["fallback"] <= (.01*n if arm == "I0" else 0)
                      and all(math.isfinite(d[k]) and d[k] > 0 for k in ("read_bytes", "cpu_ns", "p99_ms", "req_per_s")))
                if not ok:
                    result["invalid"].append(tag)
                c = result["correctness"]
                c["responses"] += n
                if i == 1:
                    require(au["requests"] == n and au["hits"] >= au["prefix"] > 0 and au["hits"] <= 160*n, "audit count")
                    c["distinct"] += n
                    c["mismatches"] += au["mismatches"]
                c["mismatches"] += int(d["wire_sha256"] != ref["wire_sha256"] or len(d["wire_sha256"]) != 64
                                       or au["fallback"] != d["fallback"] or au["retries"] != d["retried"])
                cpu = d["cpu_ns"]/n/1e6
                pair[arm] = {"process": cpu, "paid": cpu + common, "read": d["read_bytes"]/n/1e6,
                             "p99": d["p99_ms"], "server_p99": d["server_p99_ms"], "rate": d["req_per_s"]}
            pair["ratios"] = {k: pair["I0"][k]/pair["R3"][k] for k in pair["I0"]}
            pairs.append(pair)
        g = {k: st.median(r["ratios"][k] for r in pairs) for k in pairs[0]["ratios"]}
        g.update(pairs=pairs, common_ms=common)
        for arm in ("R3", "I0"):
            g[arm + "_MB"] = st.median(r[arm]["read"] for r in pairs)
            for field in ("retries", "fallback"):
                g[arm + "_" + field] = audits[f"audit-{co}-{arm}"][field]
        for k, lim in (("paid", .90), ("read", .90), ("p99", 1.10)):
            if g[k] > lim:
                result["failed"].append(f"{co} {k} {g[k]:.9f} > {lim:.2f}")
        result[co] = g
    result["correctness"]["pass"] = result["correctness"]["mismatches"] == 0
    result["pass"] = result["correctness"]["pass"] and not result["invalid"] and not result["failed"]
    return result


def collect(out):
    cells = {p.stem: read(p) for co in SIZE for p in out.glob(f"{co}-*.json")}
    audits = {p.stem: read(p) for p in out.glob("audit-*.json")}
    return evaluate(read(out / "meta.json"), cells, audits)


if __name__ == "__main__":
    cmd, root = sys.argv[1], Path(sys.argv[2])
    if cmd == "prep":
        prep(root)
    elif cmd == "cell":
        cell(root, Path(sys.argv[3]), sys.argv[4])
    elif cmd == "summarize":
        result = collect(root / "e58")
        dump(root / "e58/e58.json", result)
        print("E58", result["pass"], result["failed"], result["invalid"], result["correctness"])
    else:
        raise ValueError(cmd)
