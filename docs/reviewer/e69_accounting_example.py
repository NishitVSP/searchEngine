"""Reviewer fixture (28F E69): why a sum over every cgroup io.stat device can double a read, and how layer
attribution resolves it. Two synthetic aggregates, no measurement: run `python3 docs/reviewer/e69_accounting_example.py`.

Case 1, stacked: a device-mapper root (253:0) over a partition of sda (gendisk 8:0). One 1 MiB file read is
reported by cgroup v2 io.stat at both the mapper and the disk, and the disk really transferred 1 MiB.
Case 2, plain: ext4 on sda1. The workload really read 2 MiB; only the disk reports it.
The old metric (sum over all devices) gives 2 MiB in both cases; the leaf layer and the guest disk counter
(diskstats sectors x 512) tell them apart. Code: python/e69_io.py (metrics); tests: python/test_e69.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
import e69_io as X  # noqa: E402

MiB = 1 << 20


def snap(io, sectors):
    return {"mono_ns": 0, "cgroup": {"io.stat": "\n".join(f"{mm} rbytes={b} rios={b // 131072}" for mm, b in io.items())},
            "diskstats": f"8 0 sda {sectors // 256} 0 {sectors} 0 0 0 0 0 0 0 0", "vmstat": {}}


stacked = {"layers": {"top": "253:0", "leaf": ["8:0"], "stacked": True, "status": "ok", "problems": []},
           "nodes": {"d0": {"mm": "253:0"}, "d1": {"mm": "8:1"}}, "alias": {"253:0": "d0", "8:1": "d1", "8:0": "d2"}}
plain = {"layers": {"top": "8:0", "leaf": ["8:0"], "stacked": False, "status": "ok", "problems": []},
         "nodes": {"d0": {"mm": "8:1"}}, "alias": {"8:1": "d0", "8:0": "d1"}}
cases = {"stacked, one real read": (stacked, snap({"253:0": 0, "8:0": 0}, 0), snap({"253:0": MiB, "8:0": MiB}, MiB // 512)),
         "plain, two real reads": (plain, snap({"8:0": 0}, 0), snap({"8:0": 2 * MiB}, 2 * MiB // 512))}
for name, (topo, before, after) in cases.items():
    m = X.metrics(before, after, topo, 1)
    print(f"{name:24s} legacy {m['legacy_bytes'] / MiB:.1f} MiB  top {m['top_bytes'] / MiB:.1f}  leaf {m['leaf_bytes'] / MiB:.1f}  "
          f"guest {m['guest_bytes'] / MiB:.1f}  legacy/leaf {m['amplification']:.2f}")
