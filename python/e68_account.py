"""28E E68 job 3/4 accounting (REGISTRY-28E.md): the E65 cell checks and within-block comparison for arms named in the
design registry (multi-character modes such as Ld), plus the registered lazy-opening gate (Ld vs D) and the strict
block rule ceil(2 * blocks / 3). Aggregates only.

  e68_account.py prep ROOT | cell ROOT PRIVATE TAG MODE | summarize ROOT
"""
import math
import statistics as st
import sys
from pathlib import Path

import e65_account as A

A.MODES = ["B", "C", "R", "D", "F", "W", "Ld"]


def lazy_gate(res, parent="D", child="Ld"):
    out = {}
    for co, g in res["cohorts"].items():
        bl = [b for b in g["blocks"] if parent in b and child in b]
        r = {k: st.median(b[child][k] / b[parent][k] for b in bl) for k in A.METRICS}
        out[co] = {"ratio": r, "blocks": len(bl), "ok": r["read"] <= .95 and r["paid"] <= 1.05 and r["p99"] <= 1.10}
    out["pass"] = all(v["ok"] for v in out.values() if isinstance(v, dict)) and res["correctness"]["violations"] == 0 and not res["invalid"]
    return out


def strict_blocks(res, arm):
    """Registered systems rule: reads strictly below B in >= ceil(2 * blocks / 3) blocks of each cohort."""
    out = {}
    for co, g in res["cohorts"].items():
        n = len(g["blocks"])
        k = sum(b["ratios"][arm]["read"] < 1 for b in g["blocks"])
        out[co] = {"blocks": n, "lower_reads": k, "needed": math.ceil(2 * n / 3)}
    out["pass"] = all(v["lower_reads"] >= v["needed"] for k, v in out.items() if k != "pass")
    return out


if __name__ == "__main__":
    cmd, root = sys.argv[1], Path(sys.argv[2])
    if cmd == "prep":
        A.prep(root)
    elif cmd == "cell":
        A.cell(root, Path(sys.argv[3]), sys.argv[4], sys.argv[5])
    elif cmd == "summarize":
        r = A.collect(root / "e65")
        arms = A.read(root / "e65/meta.json").get("arms", [])
        r["strict_blocks"] = {m: strict_blocks(r, m) for m in arms if m != "B"}
        if "Ld" in arms and "D" in arms:
            r["lazy_gate"] = lazy_gate(r)
        A.dump(root / "e65/e65.json", r)
        print("E68", r["gates"], r.get("lazy_gate", {}).get("pass"), r["invalid"], r["correctness"])
    else:
        raise ValueError(cmd)
