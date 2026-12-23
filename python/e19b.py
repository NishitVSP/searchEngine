"""E19b (E19B.md): the frozen routing policies' real workload on the merged 104.9M-page web shard under the production cap.

  e19b.py policies W     frozen-router scores and routes (q.scores.jsonl, q.route), then per query the budgets of the
                         frozen E15 policy (D) and the frozen E19 policy (E), with the shard's own document count;
                         writes W/budgets-D.tsv, W/budgets-E.tsv and W/policies.json (distribution, inference time)
  e19b.py report R       per configuration: CPU, wall, blocks, read I/Os, faults, memory pressure, per-query
                         latency percentiles and evaluated documents -> R/summary.json
W holds q.tsv, q.feat.jsonl (se route-features), q.qt.jsonl (se e10-analyze), router.lgb and meta.json.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e15 as E15  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
E15_BUDGETS = (2, 4, 6, 8, 12)


def load_e19_policy(d):
    import lightgbm as lgb
    spec = json.loads((d / "policies-e19.json").read_text())
    budgets = np.asarray(spec["budgets"], dtype=np.int32)
    return {"budgets": budgets, "ratios": np.asarray([spec["r"][str(int(b))] for b in budgets], dtype=np.float64),
            "lambda": float(spec["E"]["lambda"]), "features": spec["E"]["features"],
            "quality": lgb.Booster(model_file=str(d / "policy-e19-quality.lgb")),
            "cpu": lgb.Booster(model_file=str(d / "policy-e19-cpu.lgb"))}


def load_e15_policy(d):
    import lightgbm as lgb
    spec = json.loads((d / "policies.json").read_text())
    return {"budgets": np.asarray(E15_BUDGETS, dtype=np.int32), "ratios": np.ones(len(E15_BUDGETS)),
            "lambda": float(spec["lgb_policies"]["quality"]["lambda"]), "features": list(E15.FEATS),
            "quality": lgb.Booster(model_file=str(d / "policy-quality.lgb")),
            "cpu": lgb.Booster(model_file=str(d / "policy-cpu.lgb"))}


def choose(policy, f):
    if list(E15.FEATS) != policy["features"]:
        raise ValueError("frozen feature schema changed")
    X = np.asarray([E15.xrow(f, int(b)) for b in policy["budgets"]], dtype=np.float64)
    u = policy["quality"].predict(X) - policy["lambda"] * policy["cpu"].predict(X) * policy["ratios"]
    return int(policy["budgets"][int(np.argmax(u))])


def policies(work):
    W = Path(work)
    n_docs = int(json.loads((W / "meta.json").read_text())["docs"])
    E15.frozen(W, "q")                               # frozen router: q.scores.jsonl and q.route
    sc = {json.loads(l)["qid"]: json.loads(l)["scores"] for l in open(W / "q.scores.jsonl")}
    ft, _ = E15.R.load(W, "q", E15.NR)
    queries = dict(l.rstrip("\n").split("\t", 1) for l in open(W / "q.tsv", encoding="utf-8"))
    stems = {}
    for l in open(W / "q.qt.jsonl", encoding="utf-8"):
        r = json.loads(l)
        stems[r["qid"]] = [x["df"] for x in r["stems"]]
    pols = {"D": load_e15_policy(ROOT / "runs/phase15-e15"), "E": load_e19_policy(ROOT / "runs/phase19-e19")}
    out = {"n_docs": n_docs, "queries": len(queries), "with_features": 0}
    for name, pol in pols.items():
        chosen, us = {}, []
        for q, text in queries.items():
            if q not in sc or q not in ft:
                continue
            t = time.perf_counter()
            f = E15.features_of(sc[q], *ft[q], text, stems.get(q, []), n_docs=n_docs)
            chosen[q] = choose(pol, f)
            us.append((time.perf_counter() - t) * 1e6)
        with open(W / f"budgets-{name}.tsv", "w") as fo:
            for q, b in chosen.items():
                fo.write(f"{q}\t{b}\n")
        v = list(chosen.values())
        out[name] = {"queries": len(v), "budget_mean": float(np.mean(v)), "budget_median": float(np.median(v)),
                     "budgets": {str(int(b)): int(sum(x == b for x in v)) for b in pol["budgets"]},
                     "inference_us_mean": float(np.mean(us)), "inference_us_p99": float(np.percentile(us, 99))}
        out["with_features"] = len(v)
    spec21 = ROOT / "runs/phase21-e21/policies-e21.json"
    if spec21.exists():                     # E21's frozen policies, when they exist (E21.md production check)
        import e21
        spec = json.loads(spec21.read_text())
        feats = {q: E15.features_of(sc[q], *ft[q], t, stems.get(q, []), n_docs=n_docs) for q, t in queries.items() if q in sc and q in ft}
        for sc_ in [x for x in __import__("os").environ.get("E21_SCALES", "").split(",") if x]:   # E23 control E21-lambda
            sp = dict(spec["E21-Q"])
            sp["lambda_cpu"] *= float(sc_); sp["lambda_disk"] *= float(sc_)
            spec[f"E21-Qs{sc_}"] = sp
        names = ("E21-Q", "E21-Q30", "E21-T") + tuple(k for k in spec if k.startswith("E21-Qs"))
        for n in names:
            if spec.get(n):
                ch = e21.policy_choices(spec, n, feats, list(feats))
                with open(W / f"budgets-{n}.tsv", "w") as fo:
                    for q, b in ch.items():
                        fo.write(f"{q}\t{b}\n")
                v = list(ch.values())
                out[n] = {"queries": len(v), "budget_mean": float(np.mean(v)),
                          "budgets": {str(b): int(sum(x == b for x in v)) for b in e21.BUDGETS}}
    (W / "policies.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def tfile(p):
    f = open(p).read().split()
    return {"major": int(f[0]), "blocks": int(f[1]), "rss_kb": int(f[2]), "cpu_s": float(f[3]) + float(f[4]),
            "user_s": float(f[3]), "sys_s": float(f[4]), "wall_s": float(f[5])}


def iostat(p):
    """Read bytes / read I/Os in a cgroup io.stat dump. Where a device-mapper volume (major 252/253) is stacked on
    the disk, only the mapper lines count (summing both would count every read twice); otherwise all devices."""
    lines = []
    if p.exists():
        for l in open(p):
            f = l.split()
            if not f:
                continue
            kv = dict(x.partition("=")[::2] for x in f[1:])
            lines.append((int(f[0].split(":")[0]), int(kv.get("rbytes", 0)), int(kv.get("rios", 0))))
    top = [x for x in lines if x[0] in (252, 253)] or lines
    return sum(x[1] for x in top), sum(x[2] for x in top)


def pressure(p):
    """The cumulative 'some' stall time (us) in a memory.pressure dump."""
    if not p.exists():
        return None
    for l in open(p):
        if l.startswith("some") and "total=" in l:
            return int(l.split("total=")[1])
    return None


def report(rdir):
    R = Path(rdir)
    cfgs = sorted({p.name[len("time-"):-len(".txt")] for p in R.glob("time-*.txt")
                   if not p.name.endswith("-setup.txt") and (R / f"time-{p.name[5:-4]}-setup.txt").exists()})
    out = {"configs": {}}
    if (R / "time-router.txt").exists():      # the router's live features, single thread, 1,000 queries (no setup twin)
        x = tfile(R / "time-router.txt")
        out["router_features"] = {"cpu_ms_per_query": x["cpu_s"], "read_MB_per_query": x["blocks"] * 512 / 1e6 / 1000}
    for c in cfgs:
        x, s = tfile(R / f"time-{c}.txt"), tfile(R / f"time-{c}-setup.txt")
        net = {k: x[k] - s[k] for k in ("major", "blocks", "cpu_s", "user_s", "sys_s", "wall_s")}
        rb0, ri0 = iostat(R / f"io-{c}-before.txt")
        rb1, ri1 = iostat(R / f"io-{c}-after.txt")
        op = R / f"out-{c}.jsonl"
        rows = [json.loads(l) for l in (open(op) if op.exists() else __import__("gzip").open(f"{op}.gz", "rt"))]
        key = "b0_us" if any(r["b0_us"] for r in rows) else "sh_us"
        ev = "b0_evaluated" if key == "b0_us" else "sh_evaluated"
        us = np.array([r[key][0] for r in rows])
        n = len(rows)
        out["configs"][c] = {
            "queries": n, "cpu_ms_per_query": net["cpu_s"] * 1e3 / n, "user_ms": net["user_s"] * 1e3 / n,
            "sys_ms": net["sys_s"] * 1e3 / n, "read_MB_per_query": net["blocks"] * 512 / 1e6 / n,
            "major_faults_per_query": net["major"] / n,
            "cgroup_read_MB_per_query": (rb1 - rb0) / 1e6 / n if rb1 else None,
            "cgroup_read_ios_per_query": (ri1 - ri0) / n if ri1 else None,
            "rss_MB": x["rss_kb"] / 1024, "wall_ms_per_query": net["wall_s"] * 1e3 / n,
            "lat_ms": {"p50": float(np.percentile(us, 50) / 1e3), "p95": float(np.percentile(us, 95) / 1e3),
                       "p99": float(np.percentile(us, 99) / 1e3), "mean": float(us.mean() / 1e3)},
            "evaluated_per_query": sum(r[ev] for r in rows) / n,
            "memory_pressure_stall_ms_per_query": ((pressure(R / f"mem-{c}-after.txt") or 0) - (pressure(R / f"mem-{c}-before.txt") or 0)) / 1e3 / n,
        }
    base = out["configs"].get("fixed4-b0")
    if base:
        for c, v in out["configs"].items():
            v["cpu_vs_fixed4_b0"] = v["cpu_ms_per_query"] / base["cpu_ms_per_query"]
            v["read_vs_fixed4_b0"] = v["read_MB_per_query"] / base["read_MB_per_query"]
    for a, b in (("fixed24-m16", "fixed24-b0"), ("fixed16-m16", "fixed16-b0"), ("E-m16", "E-b0"), ("fixed4-m16", "fixed4-b0")):
        if a in out["configs"] and b in out["configs"]:
            out[f"{a} / {b}"] = {"cpu": out["configs"][a]["cpu_ms_per_query"] / out["configs"][b]["cpu_ms_per_query"],
                                 "read": out["configs"][a]["read_MB_per_query"] / out["configs"][b]["read_MB_per_query"]}
    # the fleet's disk ceiling per 105M-shard query (Astra 23c section 11): 46 servers x 6 GB/s / (953 shards x peak)
    out["disk_ceiling_MB_per_shard_query"] = {"cache 40% (60 q/s uncached peak)": 46 * 6e3 / (953 * 60),
                                              "cache 30% (70 q/s)": 46 * 6e3 / (953 * 70)}
    pf = R / "policies.json"
    if pf.exists():
        out["policies"] = json.loads(pf.read_text())
    (R / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "configs"}, indent=1))
    for c, v in out["configs"].items():
        print(f"{c:14s} cpu {v['cpu_ms_per_query']:7.2f} ms  read {v['read_MB_per_query']:6.2f} MB  "
              f"p50 {v['lat_ms']['p50']:6.2f} p99 {v['lat_ms']['p99']:7.2f}  x4b0 cpu {v.get('cpu_vs_fixed4_b0', 0):.3f} "
              f"read {v.get('read_vs_fixed4_b0', 0):.3f}")


if __name__ == "__main__":
    {"policies": policies, "report": report}[sys.argv[1]](*sys.argv[2:])
