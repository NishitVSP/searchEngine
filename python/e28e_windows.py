"""28E diagnostic for the 75 and 100 q/s misses: at the conservative D inputs, the fraction of 0.5-30 s trace windows in
which some index host's demanded bytes exceed what 6 GB/s can serve (a necessary failure), the binding host, and the
certificate's late-parent lower bound, at the upper tick in the worst static loss, seeds 49101-05. Uses the
parameterized E56 extension (python/e28e_burst.py), whose reproduction of the original E56 is recorded in burst.json.

  e28e_windows.py OUT.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e28e_burst as B  # noqa: E402
import e56_disk as D  # noqa: E402

CASES = {"75": (48, 0, 91.0), "100": (50, 26, 121.0), "58": (46, 13, 70.6)}


def main(out):
    f = json.loads((ROOT / "runs/phase28e/a1-replication.json").read_text())["frontier_inputs"]["first_wave_MB"]
    res = {"f_MB": f, "rows": {}}
    nb = int(math.ceil(1800 / 0.5))
    total = sum(nb - w + 1 for w in D.WIDTHS)
    for k, (H, lost, lam) in CASES.items():
        rows = []
        for sd in B.SEEDS:
            t, C1, fx = B.parts(lam, H, sd, "C0", lost)
            M = C1 * f + fx
            lb, picked, nwin = D.certificate(t, M)
            hosts = {}
            for p in picked:
                hosts[p["host"]] = hosts.get(p["host"], 0) + 1
            rows.append({"seed": sd, "overloaded_windows": nwin, "windows": total, "fraction": nwin / total, "late_lower_bound": lb,
                         "p99_limit": len(t) - math.ceil(.99 * len(t)), "picked": len(picked), "picked_hosts": hosts,
                         "mean_demand_GB_s_hottest": float(M.sum(0).max() / 1800 / 1000)})
        res["rows"][k] = {"hosts": H, "lost": lost, "upper_tick": lam, "seeds": rows,
                          "fraction_range": [min(r["fraction"] for r in rows), max(r["fraction"] for r in rows)]}
        print(k, res["rows"][k]["fraction_range"], [r["late_lower_bound"] for r in rows], [r["picked_hosts"] for r in rows][:2], flush=True)
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
