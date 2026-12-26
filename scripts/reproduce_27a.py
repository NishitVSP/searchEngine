#!/usr/bin/env python3
"""27A: one exact reproduction command per measured stage, and the offline reviewer check.

  python3 scripts/reproduce_27a.py            print the commands and which local inputs are present (nothing runs)
  python3 scripts/reproduce_27a.py --check    run the offline claims check (no corpus, GPU, credentials or downloads)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
STAGES = [
    ("E41 audit (laptop, archived v1 oracle outputs)", [HOME / "se-runs/e40"],
     "python3 python/e41_audit.py t2ktrain t2kval dl19 dl20 dev runs/phase27a/e41-audit.json"),
    ("E42 runner A (free runner, 104.9M shard from run 51557419962)", [],
     "gh workflow run e42-prod   # then: python3 python/e42_account.py summarize RESULTS runs/phase27a/e42-summary.json"),
    ("E44 + T2 runner B", [], "gh workflow run e44-read   # then: python3 python/e44_reads.py summarize RESULTS runs/phase27a/e44-summary.json"),
    ("E44 capacity on the real placement", [], "python3 python/e44_capacity.py runs/phase27a/e44-summary.json runs/phase27a/e44-capacity.json"),
    ("E43 waterfall and branch (laptop, training 1,600)", [HOME / "se-runs/e23b-v1", HOME / "se-runs/e40"],
     "python3 python/e43_waterfall.py prep OUT; se e43-run --sel w4 --targets ... per shard; python3 python/e43_waterfall.py classify OUT; "
     "se e43-run --sel w4 --send 16 per shard; python3 python/e43_waterfall.py screen OUT send16; python3 python/e43_t7.py OUT"),
    ("E45 replay (laptop, frozen 25B traces runs/phase25b/replay/traces.json.gz)", [ROOT / "runs/phase25b/replay/traces.json.gz"],
     "python3 python/e45_replay.py repro|screen|guard|sens|gsweep TRACES OUT historical|matched:0.6864:0.6109"),
    ("E45 prices", [], "python3 python/test_e45.py"),
    ("E46 cached depth (laptop)", [HOME / "se-runs/e40"], "python3 python/e46_depth.py runs/phase27a/e46.json"),
]


def main():
    if "--check" in sys.argv:
        return subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
    for name, needs, cmd in STAGES:
        tag = "runner or committed inputs" if not needs else ("inputs present" if all(p.exists() for p in needs) else "inputs missing")
        print(f"[{tag}] {name}\n    {cmd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
