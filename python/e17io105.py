"""E17 at production shard size under the RAM cap (E17.md section 8): J1-J6 and the priced ratio from e17io105's results.
  python e17io105.py RESULTS_DIR  -> runs/phase17-e17/e17io105/summary.json
time-b{B}-{MODE}-{CAP}.txt and its -setup twin: "%F %I %M %U %S %e" (major faults, 512-byte blocks, max RSS KB, user s,
sys s, wall s); every measured value is net of the setup-only process (open, domains, no query) in the same memory group.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V7_W_CPU_MS = 8.8          # V7: W's CPU per query on the merged 105M shard at 29.44 B/page (4 threads)


def t(p):
    f = open(p).read().split()
    return {"major": int(f[0]), "blocks": int(f[1]), "rss_kb": int(f[2]), "cpu_s": float(f[3]) + float(f[4]), "wall_s": float(f[5])}


def main():
    R = Path(sys.argv[1])
    net = {}
    for b in (4, 16):
        for mode in ("b0", "m4", "m16"):
            for c in ("capped", "none"):
                x, s = t(R / f"time-b{b}-{mode}-{c}.txt"), t(R / f"time-b{b}-{mode}-{c}-setup.txt")
                net[(b, mode, c)] = {k: x[k] - s[k] for k in ("major", "blocks", "cpu_s", "wall_s")} | {"rss_kb": x["rss_kb"]}
    inproc = {json.loads(l)["file"]: json.loads(l) for l in open(R / "inproc.jsonl")}
    ratio = lambda b, m, c, k: net[(b, m, c)][k] / net[(b, "b0", c)][k]
    out = {"net": {f"b{b}-{m}-{c}": v for (b, m, c), v in net.items()}, "queries": 1000}
    for c in ("capped", "none"):
        for b in (4, 16):
            for m in ("m4", "m16"):
                out[f"cpu_ratio b{b} {m} {c}"] = ratio(b, m, c, "cpu_s")
                out[f"blocks_ratio b{b} {m} {c}"] = ratio(b, m, c, "blocks")
                out[f"in_process_ratio b{b} {m} {c}"] = (inproc[f"out-b{b}-{m}-{c}.jsonl"]["in_process_ms"]
                                                         / inproc[f"out-b{b}-b0-{c}.jsonl"]["in_process_ms"])
            out[f"b0_read_MB_per_query b{b} {c}"] = net[(b, "b0", c)]["blocks"] * 512 / 1e6 / 1000
            out[f"b0_cpu_ms_per_query b{b} {c}"] = net[(b, "b0", c)]["cpu_s"]
    r105 = out["cpu_ratio b4 m16 capped"]
    out["J"] = {
        "J1 m4 CPU b4": out["cpu_ratio b4 m4 capped"], "J2 m16 CPU b4": r105,
        "J3 blocks b4 m4": out["blocks_ratio b4 m4 capped"], "J3 blocks b4 m16": out["blocks_ratio b4 m16 capped"],
        "J4 B0 CPU ms b4 / V7 8.8": out["b0_cpu_ms_per_query b4 capped"] / V7_W_CPU_MS,
        "J5 m16 ratio b16 / b4": out["cpu_ratio b16 m16 capped"] / r105,
        "J6 B0 CPU b16 / b4": net[(16, "b0", "capped")]["cpu_s"] / net[(4, "b0", "capped")]["cpu_s"],
    }
    out["r105"] = r105
    out["r_priced"] = r105 + 0.024
    out["repair_sensitivity"] = {f"{a:.3f}": r105 + a for a in (0.0, 0.024, 0.042, 0.084, 0.126)}
    out["item6_passes"] = bool(out["blocks_ratio b4 m4 capped"] <= 1.0 and out["blocks_ratio b4 m16 capped"] <= 1.0)
    o = ROOT / "runs/phase17-e17/e17io105"
    o.mkdir(parents=True, exist_ok=True)
    (o / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "net"}, indent=1))


if __name__ == "__main__":
    main()
