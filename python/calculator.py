"""Writes docs/calculator.html from cost_model.py (defaults and prices baked in) and checks that
docs/cost_model.js gives the same total as the Python model, at the base case and at 200 random
variations of the inputs (needs node).

usage: python python/calculator.py
"""

import json
import random
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import cost_model as cm  # noqa: E402

KONST = {"PRICE": cm.PRICE, "INDEX_HW": cm.INDEX_HW, "SX135_TB": cm.SX135_TB, "B2_PER_TB": cm.B2_PER_TB}
SLIDERS = [  # input, label, min, max, step
    ("qps", "Queries per second", 10, 1000, 1),
    ("pages", "Pages", 1e9, 2e11, 1e9),
    ("cache_hit", "Share of queries answered by the result cache", 0, 0.8, 0.01),
    ("probe_frac", "Query time vs an exhaustive search", 0.05, 1, 0.005),
    ("ns_per_doc", "Time per page of an exhaustive search (ns)", 0.05, 1, 0.001),
    ("smt_gain", "Hyperthreading gain per core", 1, 2, 0.01),
    ("cpu_util", "CPU utilization target", 0.3, 0.9, 0.05),
    ("index_bytes", "Index bytes per page", 200, 600, 1),
    ("text_bytes", "Page text bytes per page", 500, 3000, 5),
    ("anchor_bytes", "Link text bytes per page", 0, 1500, 5),
    ("fetch_bytes", "Bytes per fetch", 20000, 100000, 100),
    ("refresh_days", "Days to re-crawl every page", 30, 365, 1),
    ("price_mult", "Hardware price multiplier", 0.5, 2, 0.01),
]


def check():
    rng = random.Random(1)
    base = cm.Inputs()
    cases = [base] + [replace(base, **{f: rng.uniform(lo, hi) for f, _, lo, hi, _ in SLIDERS}) for _ in range(200)]
    js = ("const {bill} = require(process.argv[1]); let s = ''; process.stdin.on('data', d => s += d);"
          "process.stdin.on('end', () => { const {K, P} = JSON.parse(s); console.log(JSON.stringify(P.map(p => bill(p, K).total))); });")
    data = json.dumps({"K": KONST, "P": [asdict(c) for c in cases]})
    out = subprocess.run(["node", "-e", js, str(ROOT / "docs" / "cost_model.js")], input=data,
                         capture_output=True, text=True, check=True).stdout
    got = json.loads(out)
    worst = max(abs(g - cm.total(c)) for g, c in zip(got, cases))
    print(f"{len(cases)} cases, largest difference ${worst:.6f}")
    assert worst < 0.01


def write():
    page = (ROOT / "docs" / "calculator.template.html").read_text(encoding="utf-8")
    page = page.replace("/*DEFAULTS*/", json.dumps(asdict(cm.Inputs()))).replace("/*KONST*/", json.dumps(KONST))
    page = page.replace("/*SLIDERS*/", json.dumps(SLIDERS)).replace("/*BUDGET*/", str(cm.BUDGET))
    page = page.replace("/*MODEL*/", (ROOT / "docs" / "cost_model.js").read_text(encoding="utf-8"))
    (ROOT / "docs" / "calculator.html").write_text(page, encoding="utf-8", newline="\n")
    print("wrote docs/calculator.html")


if __name__ == "__main__":
    check()
    write()
