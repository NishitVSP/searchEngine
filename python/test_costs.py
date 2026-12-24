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


class Profiles(unittest.TestCase):
    """E22: billing profiles. Legacy unchanged; the fixed-model profile removes exactly the 8 GPUs and the training line."""
    def test_zero_pass_and_invalid(self):
        import cost_model as cm
        from dataclasses import replace
        p = replace(cm.Inputs(), page_gpu_passes=())
        lines, _, _ = cm.bill(p)
        self.assertEqual([l for l in lines if l[0].startswith("Page encoder")][0][2], 0)
        with self.assertRaises(ValueError):
            cm.bill(replace(cm.Inputs(), page_gpu_passes=(0,)))
        legacy = cm.bill(cm.Inputs())[0]
        self.assertEqual([l for l in legacy if l[0].startswith("Page encoder")][0][2], 6)

    def test_headline_and_fixed_profile(self):
        import importlib, os
        os.environ.update({"FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131"})
        archs = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())
        totals = {}
        for prof in ("legacy", "fixed"):
            os.environ["FRONTIER_PROFILE"] = prof
            importlib.reload(cf)
            a = {"store": 258.344, "index": 345.12, "host_ms": cf.HOST_E16, **archs["E21-Q, E17 m=16, E20 measured queue"]}
            totals[prof] = cf.bill(a, "A", 50, {}, {})
        os.environ["FRONTIER_PROFILE"] = "legacy"
        importlib.reload(cf)
        self.assertAlmostEqual(totals["legacy"]["total_exact"], 29825.67, places=2)
        self.assertEqual((totals["legacy"]["servers"], totals["legacy"]["gpus"]), (46, 7))
        self.assertAlmostEqual(totals["legacy"]["total_exact"] - totals["fixed"]["total_exact"], 8 * 250.9 * 1.2 + 720, places=2)


class Repairs24E(unittest.TestCase):
    """24E §6.3: one explicit disk parameter reaches both views; totals stay unrounded; depth flows through both views."""
    def setUp(self):
        import importlib, os
        os.environ.update({"FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131",
                           "FRONTIER_PROFILE": "fixed"})
        importlib.reload(cf)
        archs = json.loads((ROOT / "runs/phase23c/frontier/archs.json").read_text())
        self.a = {"store": 258.344, "index": 345.12, "host_ms": cf.HOST_E16, "thr": 2552.6,
                  **archs["E21-Q, E17 m=4, C2 lookahead-heads, E20 measured queue"]}

    def tearDown(self):
        import importlib, os
        os.environ["FRONTIER_PROFILE"] = "legacy"
        importlib.reload(cf)

    def test_disk_reaches_both_views(self):
        for view in ("A", "B"):
            servers = [cf.bill(self.a, view, 50, {"disk": d}, {})["servers"] for d in (6.0, 4.0, 3.0, 2.0)]
            self.assertEqual(servers, sorted(servers), (view, servers))        # less disk never needs fewer servers
            self.assertGreater(servers[-1], servers[0], (view, servers))      # 2 GB/s binds in both views

    def test_unrounded(self):
        b = cf.bill(self.a, "B", 50, {}, {})
        self.assertIsInstance(b["total_exact"], float)
        self.assertAlmostEqual(round(b["total_exact"]), b["total"])

    def test_depth_both_views(self):
        d = dict(self.a, depth=320)
        for view in ("A", "B"):
            b160, b320 = cf.bill(self.a, view, 50, {}, {}), cf.bill(d, view, 50, {}, {})
            self.assertGreaterEqual(b320["gpus"], b160["gpus"], view)
            self.assertGreaterEqual(b320["total_exact"], b160["total_exact"], view)


class Audit24F(unittest.TestCase):
    """AUDIT-24F §4: retained, certified, gathered and judged rows are separate; repairs follow certified K; a strict arm
    fails closed on a missing transfer; the 24E path is unchanged."""
    SWEEP = ROOT / "runs/phase24e/depth/sweep/summary.json"

    def setUp(self):
        import importlib, os
        os.environ.update({"FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131",
                           "FRONTIER_PROFILE": "fixed"})
        importlib.reload(cf)
        import frontier_24f
        self.F = frontier_24f

    def tearDown(self):
        import importlib, os
        os.environ["FRONTIER_PROFILE"] = "legacy"
        importlib.reload(cf)

    def test_repair_bounds(self):
        # follow-up §2B: genuine prefix128, H160, packet reuse, exact-reserve comparison, exact-deep
        rows = [(128, 32), (160, 40), (160, 40), (320, 80), (320, 80)]
        self.assertEqual([self.F.repair_bound(k) for k, _ in rows], [b for _, b in rows])

    def _arms(self, tables=None):
        import frontier_24e as F24
        meas, unit = F24.measured(self.SWEEP)
        t = tables or {d: {"2552.6": {b: 20.0 * b for b in range(4, 25)}, "2143.0": {b: 15.0 * b for b in range(4, 25)}}
                       for d in (128, 160, 224, 320)}
        return self.F.arms(meas, unit, self.F.b0_at(self.SWEEP), t, {})[0], meas, unit

    def test_certified_not_judge(self):
        A, _, unit = self._arms()
        a = A["Q+3/224 (K320)"]
        self.assertEqual(a["fields"]["repair_bound_m4"], 80)                 # certified K 320, not judge 224 (56)
        self.assertAlmostEqual(a["fields"]["repair_term_24e_common_unit"], 56 / 953)
        self.assertAlmostEqual(a["fields"]["repair_term"], 80 / 953 * 10.62 / unit[0])
        self.assertEqual((a["gather"], a["depth"]), (224, 224))
        p = A["Q+1/prefix128"]
        self.assertEqual((p["fields"]["certified_K"], p["fields"]["repair_bound_m4"], p["depth"]), (128, 32, 128))

    def test_gather_drives_coordinator(self):
        A, _, _ = self._arms()
        a = dict(A["Q+1/prefix128"], exact_counts={})
        wide = dict(a, gather=320)                                            # decode 320, judge 128 (24F's shape)
        for view in ("A", "B"):
            self.assertGreaterEqual(cf.bill(wide, view, 50, {}, {})["total_exact"], cf.bill(a, view, 50, {}, {})["total_exact"])

    def test_fails_closed(self):
        A, _, _ = self._arms()
        a = dict(A["Q+3/160"])
        with self.assertRaises(KeyError):
            cf.bill(a, "A", 50, {"thr": 2347.8}, {})                          # half transfer: no table given

    def test_24e_path_unchanged(self):
        import frontier_24e as F24
        meas, unit = F24.measured(self.SWEEP)
        old = F24.archs(meas, unit, {})
        self.assertNotIn("gather", old["E21-Q3 K320 judge224"])
        cpu = meas[("E21-Q3", 320)][0]
        self.assertAlmostEqual(old["E21-Q3 K320 judge224"]["cpu_mult"], (cpu + F24.ROUTER_MS) / unit[0] + 56 / 953)


if __name__ == "__main__":
    unittest.main()
