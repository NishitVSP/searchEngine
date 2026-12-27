"""E51 (27B) evidence-only accounting from runner B's cells: physical decimal kB per fetched page (leaf-device rbytes
after settlement minus after warm-up, summed over devices), rios, logical bytes, read amplification, CPU and latency
per shape; medians over the three rotations; the conservative high case = the largest valid nonnegative value.
  e51_account.py RESULTS_DIR
"""
import json
import statistics
import sys
from pathlib import Path


def io(p):
    rb = ri = 0
    for l in Path(p).read_text().split("\n"):
        f = dict(x.split("=") for x in l.split()[1:] if "=" in x)
        rb += int(f.get("rbytes", 0))
        ri += int(f.get("rios", 0))
    return rb, ri


def diskstats(p):
    """Whole-device sectors read (sd*, vd*, nvme*n*; partitions excluded) x 512 bytes, and reads completed."""
    import re
    b = n = 0
    for l in Path(p).read_text().split("\n"):
        f = l.split()
        if len(f) > 6 and re.fullmatch(r"(sd[a-z]+|vd[a-z]+|nvme\d+n\d+|xvd[a-z]+)", f[2]):
            n += int(f[3])
            b += int(f[5]) * 512
    return b, n


def main(r):
    R = Path(r)
    cells = {}
    for j in sorted((R / "cells").glob("B*-r?.json")):
        name = j.stem
        d = json.loads(j.read_text())
        try:
            (b0, i0), (b1, i1) = io(R / "cells" / f"{name}.io0"), io(R / "cells" / f"{name}.io1")
        except FileNotFoundError:
            continue
        t = (R / "cells" / f"{name}.time").read_text().split()
        ev = (R / "cells" / f"{name}.memevents").read_text()
        oom = int(dict(l.split() for l in ev.strip().split("\n")).get("oom_kill", 0))
        pages = d["pages"]
        try:
            (db0, dn0), (db1, dn1) = diskstats(R / "cells" / f"{name}.ds0"), diskstats(R / "cells" / f"{name}.ds1")
        except FileNotFoundError:
            db0 = db1 = dn0 = dn1 = 0
        if b1 - b0 == 0 and db1 - db0 > 0:      # io.stat not populated for the scope: whole-device counters
            b0, b1, i0, i1 = db0, db1, dn0, dn1
        cells[name] = {"shape": name.split("-")[0], "pages": pages, "requests": d["requests"], "rbytes": b1 - b0,
                       "rios": i1 - i0, "kB_per_page": (b1 - b0) / 1000 / pages, "diskstats_bytes": db1 - db0, "logical_bytes": d["bytes"],
                       "read_amplification": (b1 - b0) / max(1, d["bytes"]), "cpu_s": float(t[1]) + float(t[2]),
                       "wall_s": float(t[0]), "lat_ms": d["lat_ms"], "oom_kill": oom, "mismatches": d["mismatches"]}
    by = {}
    for c in cells.values():
        by.setdefault(c["shape"], []).append(c)
    shapes = {s: {"cells": len(v), "median_kB_per_page": statistics.median(x["kB_per_page"] for x in v),
                  "kB_per_page": [round(x["kB_per_page"], 3) for x in v],
                  "median_MB_per_parent": statistics.median(x["rbytes"] / 1e6 / 800 for x in v),
                  "median_read_amplification": statistics.median(x["read_amplification"] for x in v),
                  "median_cpu_ms_per_page": statistics.median(1000 * x["cpu_s"] / x["pages"] for x in v),
                  "median_p50_ms": statistics.median(x["lat_ms"]["p50"] for x in v),
                  "median_p99_ms": statistics.median(x["lat_ms"]["p99"] for x in v),
                  "oom": sum(x["oom_kill"] for x in v)} for s, v in by.items()}
    valid = [x["kB_per_page"] for s, v in by.items() if s in ("B1", "B8") for x in v if x["kB_per_page"] >= 0 and not x["oom_kill"]]
    out = {"cells": cells, "shapes": shapes, "conservative_high_kB_per_page": max(valid) if valid else None,
           "forecast_27B-F25": shapes.get("B1", {}).get("median_kB_per_page"),
           "label": "evidence-only proxy (stores alone, no co-resident index); not the all-in disk requirement"}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
