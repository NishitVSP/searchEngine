"""Regression checks on the cost arithmetic (third review, section 13): the router's range table (0.2 B/page) is in
cost_model's index_bytes once, and designs that add bytes (prefixes, sketches) add only their own bytes.
  python -B python/test_cost.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import cost_model as cm  # noqa: E402
import e10_cost  # noqa: E402

b = cm.Inputs()
# 367 measured unpruned + 0.2 rstats (Stage 5): counted here and nowhere else
assert abs(b.index_bytes - 367.2) < 1e-9, b.index_bytes
for extra in (0.0, 194.0, 237.7, 386.0):
    q = e10_cost.quote(50, 1.0, extra=extra, throughput=2254, router_ms=2.0)
    want = b.replicas * (b.pages * (b.index_bytes + extra + b.nav_bytes) + b.head_pages * b.head_extra_bytes) / 1e12
    assert abs(q["index_tb"] - want) < 1e-6, (extra, q["index_tb"], want)
# the published re-pricings still reproduce
assert round(cm.total(b)) == 37629, cm.total(b)
assert round(e10_cost.quote(50, 0.911, extra=237.7, throughput=2254, router_ms=2.0)["total"]) == 29525
print("cost checks passed")
