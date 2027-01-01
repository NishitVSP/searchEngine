"""28K checks with negative mutations (stdlib; committed aggregates): each validator accepts the committed record and
refuses an in-memory mutation: an unreserved input, 9 GB/s, all judges where one is down, a removed failed cell, a
duplicated seed, latency measured from the grant, the last drained parent omitted, a zeroed repair charge, a shifted C0
turn, the issuer delay dropped, the control's clock, a partial band turned green, a changed G or delta, a simulation
labelled measured, a wrong bill, and a 75 q/s milestone claimed on the wrong hardware. The summary is recomputed."""
import copy
import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e28j_checks as K  # noqa: E402

P = ROOT / "runs/phase28j"


def main():
    fails, n_mut = [], 0

    def expect(name, good, bad):
        nonlocal n_mut
        n_mut += 1
        if not good[0]:
            fails.append(f"{name}: committed value refused ({good[1]})")
        if bad[0]:
            fails.append(f"{name}: mutation accepted")

    # bands (every committed band record and its cells)
    bands = sorted(P.glob("e76-band-*.json"))
    bands = [b for b in bands if not b.name.endswith("order.json")]
    if bands:
        b = json.loads(bands[0].read_text())
        b["_cells"] = json.loads(gzip.open(bands[0].with_suffix(".cells.json.gz"), "rt").read())
        for p in bands[1:]:
            x = json.loads(p.read_text())
            x["_cells"] = json.loads(gzip.open(p.with_suffix(".cells.json.gz"), "rt").read())
            if not K.band(x)[0]:
                fails.append(f"{p.name}: {K.band(x)[1]}")
        m = copy.deepcopy(b)
        m["static"]["f_MB"] = 2.731
        expect("unreserved input", K.band(b), K.band(m))
        m = copy.deepcopy(b)
        m["bw_MBps"] = 9000.0
        expect("9 GB/s", K.band(b), K.band(m))
        m = copy.deepcopy(b)
        G = b["static"]["G"]
        for c in m["_cells"]:
            if c["active"] == G - 1:
                c["active"] = G
        expect("all judges instead of one down", K.band(b), K.band(m))
        m = copy.deepcopy(b)
        m["_cells"] = m["_cells"][:-1]
        expect("removed cell", K.band(b), K.band(m))
        m = copy.deepcopy(b)
        m["_cells"][1] = dict(m["_cells"][0])
        expect("duplicated seed", K.band(b), K.band(m))
        m = copy.deepcopy(b)
        m["complete"], m["pass_all"] = True, True
        m["_cells"] = m["_cells"][: len(m["_cells"]) // 2]
        expect("partial band green", K.band(b), K.band(m))
        m = copy.deepcopy(b)
        m["static"]["bill_cents"] += 100
        expect("wrong bill", K.band(b), K.band(m))
    else:
        fails.append("no committed band")
    # the paired panel
    pan = json.loads((P / "e76-panel.json").read_text())
    x = pan["summary"]["M0"]
    arms = x["arms"]
    m = copy.deepcopy(x)
    m["S"]["admit_p99_ms"] = [0.0] * 5
    expect("latency from the grant", K.panel_row(x, arms), K.panel_row(m, arms))
    m = copy.deepcopy(x)
    m["S"]["p99_s"] = list(m["F"]["p99_s"])
    expect("control's clock", K.panel_row(x, arms), K.panel_row(m, arms))
    cells = [c for c in pan["cells"] if c["row"] == "M0"]
    m = copy.deepcopy(cells)
    s = next(c for c in m if c["arm"] == "S")
    s["work"]["io_busy"] = s["work"]["io_busy"][1:] + s["work"]["io_busy"][:1]       # a shifted C0 turn moves work between owners
    expect("shifted C0 turn", K.work_equal(cells), K.work_equal(m))
    f = next(c for c in cells if c["arm"] == "F")
    n = f["parents"]
    expect("zeroed repair charge", K.work_formula(f, n, K.SCN["A1"]), K.work_formula(f, n, K.SCN["A1"], r=0.0))
    expect("last drained parent omitted", K.parents(f, n), K.parents(dict(f, parents=n - 1), n))
    reg = json.loads((ROOT / "docs/registry-28j.json").read_text())
    consts = {"issuer_ns": 50_000, "hop_ns": 500_000, "bw_MBps": 6000.0}
    expect("issuer delay dropped", K.constants(consts), K.constants(consts | {"hop_ns": 0}))
    plans = json.loads((P / "e75-plans.json").read_text())
    p = plans["46 A1"]
    expect("changed G or delta", K.plan(p, p["pair_ns"], p["adjacent_ns"]), K.plan(p | {"pair_ns": p["pair_ns"] - 1}, p["pair_ns"], p["adjacent_ns"]))
    kinds = {"e76_panel": "simulated", "e76_bands": "simulated", "e77_live": "measured"}
    expect("simulation labelled measured", K.kinds(kinds), K.kinds(kinds | {"e76_bands": "measured"}))
    expect("75 milestone on the wrong hardware", K.milestone75({"H": 48, "G": 10, "claims_milestone": True}),
           K.milestone75({"H": 52, "G": 10, "claims_milestone": True}))
    # the two anchor prices and the $/million identity
    if K.bill_cents(46, 8) != 2699811 or K.bill_cents(46, 9) != 2729919:
        fails.append("anchor bills")
    if abs(K.cost_per_million(26998.11, 50) - 208.318750) > 1e-6:
        fails.append("cost per million")
    if not K.stability(61, p["pair_ns"], p["adjacent_ns"], "S") or K.stability(97, plans["50 D32"]["pair_ns"], plans["50 D32"]["adjacent_ns"], "S"):
        fails.append("stability gate")
    if reg["forecasts"][0]["id"] != "J01" or len(reg["forecasts"]) != 30:
        fails.append("registry forecasts")
    rc = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28j_summary.py"), "--check"], capture_output=True, text=True)
    if "summary check ok" not in rc.stdout:
        fails.append("summary: " + (rc.stdout + rc.stderr).strip()[-200:])
    if fails:
        print("FAIL 28J", fails)
        sys.exit(1)
    print(f"ok 28J: {n_mut} mutations refused, committed records accepted, summary recomputed")


if __name__ == "__main__":
    main()
