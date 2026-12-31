"""28H section 1.2 audit (stdlib): recount the committed 50, 58, 60, 65 and 75 band cells, recover each cell's active
judge count from its label and check it against the GPU utilization ratio of the paired one-down cell, check the bill
quotes, the coordinator workers (bought at the centre rate) and the router count. Writes runs/phase28h/audit-bands.json.

  e28h_audit.py [--check]
"""
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
BANDS = {"50 on 46+8": ("runs/phase28f/band50.json", "runs/phase28f/band50-cells.json.gz"),
         "58 on 46+8": ("runs/phase28e/coverage58.json", "runs/phase28e/coverage58-cells.json.gz"),
         "60 on 48+10": ("runs/phase28e/ladder60.json", "runs/phase28e/ladder60-cells.json.gz"),
         "65 on 50+12": ("runs/phase28e/ladder65.json", "runs/phase28e/ladder65-cells.json.gz"),
         "75 on 48+10 (32 KiB)": ("runs/phase28f/band75-d32.json", "runs/phase28f/band75-d32-cells.json.gz")}


def audit():
    import e49_replay as R
    import e71_grid as G
    out = {}
    for name, (meta, cells) in BANDS.items():
        m = json.loads((ROOT / meta).read_text())
        c = json.loads(gzip.open(ROOT / cells).read())
        c = c["cells"] if isinstance(c, dict) else c
        q, H, Gb = m["q"], m["hosts"], m["billed"]
        act = [int(re.search(r"active (\d+)", x["label"]).group(1)) for x in c]
        states = defaultdict(list)
        for x, a in zip(c, act):
            states[(x["label"], a)].append(x)
        pair = defaultdict(dict)
        for x, a in zip(c, act):
            pair[(re.sub(r"active \d+ ", "", x["label"]), x["seed"], x["rate"])][a] = x["rho_gpu"]
        ratio_ok = all(abs(v[Gb - 1] / v[Gb] - Gb / (Gb - 1)) < 1e-9 for v in pair.values() if Gb in v and Gb - 1 in v)
        centre = round(2 * q * .6, 4)
        import queue25a as QA
        w = QA.workers_at(centre, .40)
        out[name] = {"q": q, "hosts": H, "billed": Gb, "cells": len(c), "pass": sum(x["passes"] for x in c), "states": len(states),
                     "cells_per_state": sorted({len(v) for v in states.values()}), "active_values": sorted(set(act)),
                     "active_from_label_matches_gpu_ratio": ratio_ok,
                     "unique_keys": len({(x["label"], x["seed"], x["rate"]) for x in c}) == len(c),
                     "workers_fixed_all_centre": all(x["workers_fixed"] == w for x in c), "workers_centre": w,
                     "bill": R.bill(q, H, Gb), "bill_formula": G.bill_cents(H, Gb) / 100,
                     "recorded_pass_all": m.get("pass_all"), "recorded_cells": m.get("cells_total")}
        o = out[name]
        o["ok"] = (o["pass"] == o["cells"] == o["recorded_cells"] and o["recorded_pass_all"] and o["cells_per_state"] == [205]
                   and o["active_values"] == [Gb - 1, Gb] and ratio_ok and o["unique_keys"] and o["workers_fixed_all_centre"]
                   and abs(o["bill"] - o["bill_formula"]) < .005)
    import e10_cost
    out["routers"] = {q: e10_cost.quote(q, 0.911, cache=.4)["routers"] for q in (50, 58, 60, 65, 75, 80, 85, 90, 95, 100)}
    out["all_ok"] = all(v["ok"] for k, v in out.items() if k not in ("routers", "all_ok")) and set(out["routers"].values()) == {3}
    return out


def main(check=False):
    out = audit()
    p = ROOT / "runs/phase28h/audit-bands.json"
    if check:
        ok = json.loads(p.read_text()) == json.loads(json.dumps(out)) and out["all_ok"]
        print("audit check", "ok" if ok else "DIFFERS")
        return ok
    p.write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    print(json.dumps({k: (v["cells"], v["pass"], v["states"], v["ok"]) for k, v in out.items() if k not in ("routers", "all_ok")} | {"all_ok": out["all_ok"]}))
    return out["all_ok"]


if __name__ == "__main__":
    sys.exit(0 if main("--check" in sys.argv) else 1)
