"""28L post-screen validation (not a registered endpoint): per-host first-wave, repair and evidence work under the ACK
boundary equals ideal S to relative 1e-8, on the five paired ratio cells of each row (upper tick, historical, worst
loss); counts of parents and the executed disk MB too. Run after the screens, with the E73 kernel binary.

  e28l_perhost.py BIN OUT.json
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e73_replay as X  # noqa: E402
import e76_replay as R  # noqa: E402
import e78_ack as E  # noqa: E402


def one(args):
    binp, row, sd, scratch, wl = args
    q, H, G, scn, lam = E.ROWS[row]
    tr = X.traces_path(scratch)
    b = X.base_spec(tr, q, H, G, "historical", R.SC[scn]) | {"seed": sd, "rate": round(2 * q * .6 + 1, 4), "scenario": R.SC[scn], "tick": 1, "lost": wl}
    times = X.inputs(b)[1]
    pairs = E.load_pairs(row)
    out = {}
    for bd in ("ideal", "ack"):
        rel = E.release_for(times, row, bd, pairs, E.offset_for(sd, len(pairs)))
        T, t2, ids, r = R.index_with(binp, b, scratch, rel)
        out[bd] = R.work(r, b) | {"parents": len(t2)}
    w0, w1 = out["ideal"], out["ack"]
    rel = lambda x, y: abs(x - y) / max(1e-300, abs(y))  # noqa: E731
    return {"row": row, "seed": sd, "hosts": len(w0["io_busy"]), "parents_equal": w0["parents"] == w1["parents"],
            "max_rel_io": max(rel(x, y) for x, y in zip(w1["io_busy"], w0["io_busy"]) if y),
            "max_rel_cpu": max(rel(x, y) for x, y in zip(w1["cpu_busy"], w0["cpu_busy"]) if y),
            "zero_hosts_equal": all((x == 0) == (y == 0) for x, y in zip(w1["io_busy"], w0["io_busy"])),
            "rel_disk_MB": rel(w1["disk_MB_executed"], w0["disk_MB_executed"]), "rel_f_mb": rel(w1["f_mb_sum"], w0["f_mb_sum"])}


def main(binp, out):
    scratch = os.environ["E73_SCRATCH"]
    X.traces_path(scratch)
    grid = json.loads((ROOT / "runs/phase28j/e76-grid.json").read_text())["static"]
    jobs = [(binp, row, sd, scratch, grid[E.ROWKEY[row]]["worst_loss"]) for row in E.ORDER for sd in X.SEEDS]
    with Pool(int(os.environ.get("E31_POOL", "2"))) as pool:
        rows = pool.map(one, jobs, chunksize=1)
    worst = max(max(r["max_rel_io"], r["max_rel_cpu"], r["rel_disk_MB"], r["rel_f_mb"]) for r in rows)
    res = {"cells": rows, "n": len(rows), "worst_rel": worst,
           "pass": all(r["parents_equal"] and r["zero_hosts_equal"] for r in rows) and worst <= 1e-8}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps({k: res[k] for k in ("n", "worst_rel", "pass")}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
