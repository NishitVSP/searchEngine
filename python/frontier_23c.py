"""Directive 23c's pricing (section 13, items 15-18): D, E and F with their first-stage CPU and disk reads measured on
the merged 104.9M-page shard under the production cap (E19b), each served by E16's frozen queue reading and by E20's
measured two-stage queue, in both cost views with the audit-23c corrections (FRONTIER_CORRECTED=1).

  python frontier_23c.py E19B_SUMMARY.json E20_QUEUE.json OUT_DIR   (then capacity_frontier.py runs on the arch file)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FULL, HALF, NONE = 2552.6, 2347.8, 2143.0      # GEX45 pairs/s with full / half / no E16 transfer (E16 queue spec)


def main():
    e19b = json.loads(Path(sys.argv[1]).read_text())["configs"]
    q20 = json.loads(Path(sys.argv[2]).read_text())["tables"] if sys.argv[2] != "-" else None
    out = Path(sys.argv[3]).resolve(); out.mkdir(parents=True, exist_ok=True)
    tables = {str(FULL): q20["GEX45, full transfer"], str(HALF): q20["GEX45, half transfer"], str(NONE): q20["GEX45, none transfer"]} if q20 else None
    archs = {}
    for label, cfg in (("D (E15 policy, E17 m=16)", "D-m16"), ("E (E19 policy, E17 m=16)", "E-m16"), ("F (fixed 16, E17 m=16)", "fixed16-m16"),
                       ("fixed 4, E17 m=16", "fixed4-m16"), ("E21-Q, E17 m=16", "E21-Q-m16"), ("E21-Q30, E17 m=16", "E21-Q30-m16"),
                       ("E21-Q, E17 m=4", "E21-Q-m4"), ("E21-Q, E17 m=4, C2 lookahead-heads", "E21-Q-m4@lookahead-heads")):
        if cfg not in e19b:
            continue
        c = e19b[cfg]
        # physical reads: the memory group's bytes (with readahead), the disks' real load; the process count as fallback
        rd = c.get("cgroup_read_MB_per_query") or c["read_MB_per_query"]
        base = {"cpu_mult": c["cpu_vs_fixed4_b0"], "read_mb": rd, "thr": FULL}
        archs[f"{label}, E16 frozen queue"] = dict(base)
        if tables:
            archs[f"{label}, E20 measured queue"] = {**base, "queue_tables": tables}
    (out / "archs.json").write_text(json.dumps(archs, indent=1))
    env = {**os.environ, "FRONTIER_CORRECTED": "1", "FLOOR_BPP": "24.9908", "FLOOR_MODEL": "1.030", "FLOOR_READS": "1.131", "FRONTIER_ARCHS": str(out / "archs.json"), "FRONTIER_OUT": str(out.relative_to(ROOT))}
    r = subprocess.run([sys.executable, "-B", str(ROOT / "python/capacity_frontier.py"), "1.191", "1.0", "1.0"], env=env,
                       capture_output=True, text=True)
    (out / "frontier.md").write_text(r.stdout + r.stderr)
    print(r.stdout[-6000:], r.stderr[-2000:])


if __name__ == "__main__":
    main()
