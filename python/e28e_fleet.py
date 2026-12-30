"""28E fleet table (analytical static stage + the burst-budget result), on the conservative replicated D inputs.

Rows 50 and 58 q/s on 46+8, 75 on 48+10, 100 on 50+12: bill, $ per million searches (30 days), peak misses/s (upper
tick), hottest-owner disk at the upper tick over healthy and every single index-host loss, break-even first-wave MB
(affine solve, rechecked), static first-wave CPU, the E56 largest permitted MB (runs/phase28e/burst.json) and the
engineering target min(static, E56). Stress rows (static only): 30% cache, 4.5 GB/s per host, doubled repair bytes,
and all three jointly. Then the registered ladder screen (60..95 q/s on 48+10 and 50+12; static disk and CPU are
necessary conditions only).

  e28e_fleet.py OUT.json [MB ratio]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e49_replay as R  # noqa: E402
import e66_capacity as C  # noqa: E402

ROWS = [("reference", 50, 46, 8), ("bridge", 58, 46, 8), ("milestone", 75, 48, 10), ("primary", 100, 50, 12)]
STRESS = {"nominal": {}, "cache_30": {"cache": .30}, "disk_4.5": {"gbps": 4.5}, "repair_x2": {"rmul": 2.0},
          "joint": {"cache": .30, "gbps": 4.5, "rmul": 2.0}}


def static(H, q, mb, ratio, cache=C.CACHE, gbps=C.LIMIT, rmul=1.0):
    r = C.REPAIR_Q3 * rmul
    d = C.disk(H, q, mb, r, gbps=gbps, cache=cache)
    be = C.break_even(H, q, r, gbps=gbps, cache=cache)
    cp = C.cpu(H, q, ratio, cache=cache)
    return {"worst_GB_s": d["worst_GB_s"], "healthy_GB_s": d["healthy_GB_s"], "worst_loss": d["worst_loss"], "worst_owner": d["worst_owner"],
            "disk_fits": d["fits"], "break_even_MB": be.get("break_even_MB"), "binding": be.get("binding"), "cpu_max": max(cp.values()),
            "cpu_fits": max(cp.values()) < 1, "upper_rate": d["upper_rate"]}


def main(out, mb=None, ratio=None):
    a1 = json.loads((ROOT / "runs/phase28e/a1-replication.json").read_text())["frontier_inputs"]
    mb = float(mb) if mb else a1["first_wave_MB"]
    ratio = float(ratio) if ratio else a1["process_ratio"]
    burst = json.loads((ROOT / "runs/phase28e/burst.json").read_text())
    key = {"bridge": "58", "milestone": "75", "primary": "100"}
    res = {"inputs": {"first_wave_MB": mb, "process_ratio": ratio, "source": "runs/phase28e/a1-replication.json"}, "rows": {}, "ladder": {}}
    for name, q, H, G in ROWS:
        bill = R.bill(q, H, G)
        row = {"q": q, "fleet": f"{H}+{G}", "bill": bill, "per_million": bill / (2.592 * q), "qps_per_1000": q / (bill / 1000),
               "peak_misses_s": round(2 * q * (1 - C.CACHE) + 1, 4), "stress": {k: static(H, q, mb, ratio, **v) for k, v in STRESS.items()}}
        nom = row["stress"]["nominal"]
        if name in key:
            lf = burst["largest_f"][key[name]]
            e56 = min(v["largest_f_MB"] for v in lf.values())
            row["e56_largest_MB"] = {k: v["largest_f_MB"] for k, v in lf.items()}
            row["e56_at_inputs_excluding_seeds"] = {t: {s: v["excluding"] for s, v in burst["fleets"][key[name]][t].items()} for t in ("center", "upper")}
            row["target_MB"] = min(nom["break_even_MB"], e56)
            row["target_binding"] = "static" if nom["break_even_MB"] <= e56 else "E56"
            row["reduction_needed"] = max(0.0, 1 - row["target_MB"] / mb)
        row["static_pass"] = nom["disk_fits"] and nom["cpu_fits"]
        res["rows"][name] = row
    for fleet, H, G in (("48+10", 48, 10), ("50+12", 50, 12)):
        res["ladder"][fleet] = {}
        for q in (60, 65, 70, 75, 80, 85, 90, 95):
            s = static(H, q, mb, ratio)
            bill = R.bill(q, H, G)
            res["ladder"][fleet][str(q)] = {"bill": bill, "per_million": bill / (2.592 * q), "worst_GB_s": s["worst_GB_s"],
                                            "break_even_MB": s["break_even_MB"], "cpu_max": s["cpu_max"],
                                            "static_pass": s["disk_fits"] and s["cpu_fits"]}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    for n, r in res["rows"].items():
        st = r["stress"]
        print(f"{r['q']:>3} {r['fleet']:6} ${r['bill']:>9,.2f} ${r['per_million']:.2f}/M  disk {st['nominal']['worst_GB_s']:.3f} GB/s "
              f"be {st['nominal']['break_even_MB']:.4f} cpu {st['nominal']['cpu_max']:.3f} static {r['static_pass']} "
              f"target {r.get('target_MB')} ({r.get('target_binding')}) cut {r.get('reduction_needed')}")
        print("     stress", {k: (round(v["worst_GB_s"], 2), round(v["break_even_MB"] or 0, 3), v["disk_fits"] and v["cpu_fits"]) for k, v in st.items()})
    for f, L in res["ladder"].items():
        print(f, {q: (round(v["worst_GB_s"], 2), v["static_pass"]) for q, v in L.items()})


if __name__ == "__main__":
    main(*sys.argv[1:])
