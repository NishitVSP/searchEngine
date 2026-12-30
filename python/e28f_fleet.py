"""28F fleet rows on named first-wave input scenarios (REGISTRY-28F.md section "Fleet use"). Analytical static stage
only; queue bands are separate. Frozen dollar inputs, placements, repairs (40 keyed Q3 contacts), E51 evidence for 160
documents, upper tick 2q(1 - cache) + 1, every single index-host loss.

Scenarios (never averaged): historical (jobs 1-2, 3.597444096 MB, .8371938116641807), adverse (job 3's all-device
sum for D), and, from job 4, the calibrated reference (D at 128 KiB) and the 32 KiB treatment when triggered.

  e28f_fleet.py OUT.json [E69.json]
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e49_replay as R  # noqa: E402
import e66_capacity as C  # noqa: E402

ROWS = [(50, 46, 8), (58, 46, 8), (60, 48, 10), (75, 48, 10), (65, 50, 12), (100, 50, 12)]
STRESS = {"nominal": {}, "cache_30": {"cache": .30}, "disk_4.5": {"gbps": 4.5}, "repair_x2": {"rmul": 2.0},
          "joint": {"cache": .30, "gbps": 4.5, "rmul": 2.0}}


def scenarios(e69=None):
    a1 = json.loads((ROOT / "runs/phase28e/a1-replication.json").read_text())["frontier_inputs"]
    j3 = json.loads((ROOT / "runs/phase28e/job3/e65.json").read_text())
    out = {"historical_jobs12": {"MB": a1["first_wave_MB"], "ratio": a1["process_ratio"], "label": "sum of reported cgroup device reads, jobs 1-2"},
           "adverse_job3": {"MB": max(j3["cohorts"][c]["D"]["absolute"]["read"] for c in ("measure", "load")), "ratio": a1["process_ratio"],
                            "label": "sum of reported cgroup device reads, job 3 (layers unknown)"}}
    if e69:
        e = json.loads(Path(e69).read_text())
        if e.get("accounting", {}).get("primary_valid"):
            co = e["cohorts"]
            floor = a1["process_ratio"]
            if e["branch"] == "controlled":
                ab = lambda arm, k: [co[c]["absolute"][arm][k] for c in ("measure", "load")]
                pr = lambda num: max(co[c]["pairs"][f"{num}/A"]["process"] for c in ("measure", "load"))
                out["calibrated_d128"] = {"MB": max(ab("B1", "leaf") + ab("E", "leaf")), "ratio": max(pr("B1"), floor),
                                          "MB_2906_only": max(ab("B1", "leaf")), "label": "calibrated leaf reads, D at 128 KiB (job 4)"}
                if e["gates"].get("primary", {}).get("pass"):
                    out["treatment_d32"] = {"MB": max(ab("D1", "leaf") + ab("F1", "leaf")), "ratio": max(pr("D1"), pr("F1"), floor),
                                            "MB_2906_only": max(ab("D1", "leaf")), "label": "calibrated leaf reads, D at 32 KiB (job 4, unreplicated)"}
            else:
                ab = lambda arm: [co[c]["absolute"][arm]["leaf"] for c in ("measure", "load") if arm in co[c]["absolute"]]
                out["calibrated_native"] = {"MB": max(ab("DH") + ab("DL")), "ratio": floor, "label": "calibrated leaf reads, D at native readahead (job 4)"}
    return out


def static(H, q, mb, ratio, cache=C.CACHE, gbps=C.LIMIT, rmul=1.0):
    r = C.REPAIR_Q3 * rmul
    d = C.disk(H, q, mb, r, gbps=gbps, cache=cache)
    be = C.break_even(H, q, r, gbps=gbps, cache=cache)
    cp = max(C.cpu(H, q, ratio, cache=cache).values())
    return {"worst_GB_s": d["worst_GB_s"], "worst_loss": d["worst_loss"], "worst_owner": d["worst_owner"], "upper_rate": d["upper_rate"],
            "break_even_MB": be.get("break_even_MB"), "margin_GB_s": gbps - d["worst_GB_s"], "cpu_max": cp,
            "fits": d["fits"] and cp < 1}


def main(out, e69=None):
    # reproduce the frozen 28E break-even values first
    rep = {"75": C.break_even(48, 75, C.REPAIR_Q3)["break_even_MB"], "100": C.break_even(50, 100, C.REPAIR_Q3)["break_even_MB"]}
    assert abs(rep["75"] - 3.0978426) < 1e-5 and abs(rep["100"] - 2.3769787) < 1e-5, rep
    sc = scenarios(e69)
    rios = None
    if e69:
        e = json.loads(Path(e69).read_text())
        ref = "B1" if e["branch"] == "controlled" else "DH"
        co = e["cohorts"]
        b = [co[c]["absolute"][ref] for c in ("measure", "load") if ref in co[c]["absolute"]]
        if b:
            rios = max(x["leaf_rios"] for x in b)
            req_bytes = min(x["leaf"] * 1e6 / x["leaf_rios"] for x in b if x["leaf_rios"])
    res = {"reproduction": rep, "scenarios": sc, "rows": {}}
    for name, s in sc.items():
        res["rows"][name] = {}
        for q, H, G in ROWS:
            bill = R.bill(q, H, G)
            row = {"q": q, "fleet": f"{H}+{G}", "bill": bill, "per_million": bill / (2.592 * q), "average_misses_s": 2 * q * (1 - C.CACHE),
                   "peak_misses_s": 2 * (2 * q) * (1 - C.CACHE), "stress": {k: static(H, q, s["MB"], s["ratio"], **v) for k, v in STRESS.items()}}
            nom = row["stress"]["nominal"]
            row["fail_threshold_MB"] = nom["break_even_MB"]
            row["reduction_needed"] = max(0.0, 1 - nom["break_even_MB"] / s["MB"]) if nom["break_even_MB"] else None
            if rios:
                # binding host first-wave reads/s implied by its GB/s and the measured average request size (repairs and
                # evidence reads are charged in bytes; their IOPS are not measured and are listed as missing)
                row["binding_host_reads_s"] = nom["worst_GB_s"] * 1e9 / req_bytes
                row["iops_note"] = "first-wave request size from job 4; repair and evidence IOPS not measured"
            row["throughput_sensitivity"] = {f"{g} GB/s": static(H, q, s["MB"], s["ratio"], gbps=g)["fits"] for g in (3.0, 4.5, 6.0)}
            res["rows"][name][f"{q} {H}+{G}"] = row
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    for name, rows in res["rows"].items():
        print(name, round(sc[name]["MB"], 4), {k: (round(v["stress"]["nominal"]["worst_GB_s"], 2), v["stress"]["nominal"]["fits"]) for k, v in rows.items()})


if __name__ == "__main__":
    main(*sys.argv[1:])
