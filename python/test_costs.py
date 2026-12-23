"""Cost-model regression tests (directive 23c section 13, item 13). Historical results must reproduce; the
corrected calculations (AUDIT-23C.md) must behave as documented.
  python -m unittest python/test_costs.py
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "python"))
import capacity_frontier as cf  # noqa: E402
import v7_cost  # noqa: E402

E13G = "E13g: W + lead/evidence in 240 tokens, 255-context code (257.94 B)"


class Historical(unittest.TestCase):
    def test_v7_view_b_reproduces(self):
        ref = json.loads((ROOT / "runs/phase13-e13/v7-cost.json").read_text())
        for name in v7_cost.DESIGNS:
            if name not in ref:
                continue
            for q, key in ((50, "q50"), (100, "q100")):
                got, want = v7_cost.price(name, q), ref[name][key]
                self.assertEqual((got["total"], got["servers"], got["judge_gpus"]), (want["total"], want["servers"], want["judge_gpus"]), name)

    def test_placement(self):
        self.assertEqual(cf.placement_min(345.12 + 22 + 10 + 258.344), 46)     # measured index at 105M
        self.assertEqual(cf.placement_min(367.2 + 22 + 10 + 258.344), 48)      # the cost model's index estimate
        self.assertGreater(cf.placement_min((345.12 + 22 + 10 + 258.344) * 1.05), 46)


class Corrected(unittest.TestCase):
    def test_full_ram_equals_historical(self):
        for q in (30, 50, 80):
            a, b = v7_cost.price(E13G, q), v7_cost.price(E13G, q, ram_use=1.0)
            self.assertEqual((a["total"], a["servers"]), (b["total"], b["servers"]))

    def test_effective_ram_at_ninety_percent(self):
        r = v7_cost.price(E13G, 50, ram_use=0.90)
        # 46 servers give 26.496 B/page effective, 0.014% below V6's lowest exact cap (26.4996): 48 needed
        self.assertEqual(r["servers"], 48)
        self.assertAlmostEqual(r["ram_bpp"], 48 * 128e9 / 2e11 * 0.90, places=6)
        # a measured floor below it (e.g. V8 at 26.00 with W 3% slower) admits 46
        r = v7_cost.price(E13G, 50, ram_use=0.90, floor_bpp=26.00, floor_model=1.03, floor_reads=1.10)
        self.assertEqual(r["servers"], 46)

    def test_reads_scale_disk_not_cpu(self):
        a = v7_cost.price(E13G, 50, ram_use=1.0)
        b = v7_cost.price(E13G, 50, ram_use=1.0, read_mult=2.0)
        self.assertAlmostEqual(b["disk_peak_gbs"], 2 * a["disk_peak_gbs"], places=6)
        self.assertEqual(a["model_ms"], b["model_ms"])
        c = v7_cost.price(E13G, 50, ram_use=1.0, measured_read_mb=9.0)
        self.assertGreater(c["servers"], 46)          # 9 MB per shard-query exceeds 6 GB/s per server at 46

    def test_v6_ratio(self):
        self.assertEqual(v7_cost.v6_ratio(v7_cost.V6_MODEL, 30.0), 1.0)
        self.assertAlmostEqual(v7_cost.v6_ratio(v7_cost.V6_MODEL, 26.4996), 12.78 / 12.47, places=6)
        self.assertIsNone(v7_cost.v6_ratio(v7_cost.V6_MODEL, 26.0))


if __name__ == "__main__":
    unittest.main()
