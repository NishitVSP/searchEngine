"""E17 under the production RAM cap (E17.md section 7): I1-I4 from the e17io workflow's results.
  python e17io.py RESULTS_DIR  -> runs/phase17-e17/e17io/summary.json
Each shard-N/ holds time-{setup,b0,shallow,repair}.txt ("%F %I %M %U %S %e": major faults, 512-byte blocks read, max RSS
KB, user s, sys s, wall s) and times.json (per-query in-process timings). The setup-only process (open, domains, no
query) is subtracted from B0 and from the shallow pass; the repair process is counted whole (against E17).
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
B0_UNCAPPED_MS = 49083.560810999945 / (2000 * 20)     # E17c: B0 CPU per shard-query, indexes in memory


def tfile(p):
    major, blocks, rss, user, sys_, wall = open(p).read().split()[:6]
    return {"major": int(major), "blocks": int(blocks), "rss_kb": int(rss), "cpu_s": float(user) + float(sys_), "wall_s": float(wall)}


def main():
    R = Path(sys.argv[1])
    shards = sorted(R.glob("shard-*"), key=lambda p: int(p.name.split("-")[1]))
    tot = {k: {"blocks": 0, "cpu_s": 0.0, "major": 0} for k in ("b0", "e17")}
    per_shard, b0q, shq, req = [], {}, {}, {}
    for d in shards:
        t = {k: tfile(d / f"time-{k}.txt") for k in ("setup", "b0", "shallow", "repair")}
        b0 = {x: t["b0"][x] - t["setup"][x] for x in ("blocks", "cpu_s", "major")}
        e17 = {x: t["shallow"][x] - t["setup"][x] + t["repair"][x] for x in ("blocks", "cpu_s", "major")}
        for x in b0:
            tot["b0"][x] += b0[x]
            tot["e17"][x] += e17[x]
        tm = json.loads((d / "times.json").read_text())
        for q, v in tm["b0_us"].items():
            b0q[q] = b0q.get(q, 0.0) + v
        for q, v in tm["sh_us"].items():
            shq[q] = shq.get(q, 0.0) + v
        for q, v in tm["rep_us"].items():
            req[q] = req.get(q, 0.0) + v
        per_shard.append({"shard": d.name, "cap": (d / "cap.txt").read_text().strip(), "b0": b0, "e17": e17,
                          "rss_kb": {k: t[k]["rss_kb"] for k in t}, "repaired_queries": len(tm["rep_us"]),
                          "b0_ms_per_query": float(np.mean(list(tm["b0_us"].values()))) / 1e3})
    qs = sorted(b0q)
    ratio_q = np.array([(shq[q] + req.get(q, 0.0)) / b0q[q] for q in qs])
    b0_capped = float(np.mean([s["b0_ms_per_query"] for s in per_shard]))
    out = {
        "shards": len(shards), "queries": len(qs),
        "I1_blocks_ratio": tot["e17"]["blocks"] / max(1, tot["b0"]["blocks"]),
        "I2_cpu_ratio": tot["e17"]["cpu_s"] / tot["b0"]["cpu_s"],
        "I3_median_query_wall_ratio": float(np.median(ratio_q)), "p95_query_wall_ratio": float(np.percentile(ratio_q, 95)),
        "total_in_process_ratio": (sum(shq.values()) + sum(req.values())) / sum(b0q.values()),
        "I4_b0_capped_vs_uncapped": b0_capped / B0_UNCAPPED_MS, "b0_capped_ms_per_shard_query": b0_capped,
        "b0_uncapped_ms_per_shard_query": B0_UNCAPPED_MS,
        "blocks_read_MB": {k: v["blocks"] * 512 / 2 ** 20 for k, v in tot.items()},
        "major_faults": {k: v["major"] for k, v in tot.items()}, "cpu_s": {k: v["cpu_s"] for k, v in tot.items()},
        "repaired_shard_share": sum(s["repaired_queries"] for s in per_shard) / (len(qs) * len(shards)),
        "per_shard": per_shard,
    }
    o = ROOT / "runs/phase17-e17/e17io"
    o.mkdir(parents=True, exist_ok=True)
    (o / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "per_shard"}, indent=1))


if __name__ == "__main__":
    main()
