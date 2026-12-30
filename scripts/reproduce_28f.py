#!/usr/bin/env python3
"""28F/28G (REGISTRY-28F.md): public review without network or private data.

  python3 scripts/reproduce_28f.py           print the runner and laptop commands
  python3 scripts/reproduce_28f.py --check   verify.py --claims-only, the E69/28F fixtures, the summary recomputed from the
                                             committed job-4 cells, and the fleet rows recomputed from frozen sources
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = """Runner (free standard ubuntu-latest; rebuilds the 104.9M-page generation from the release artifacts):
  gh workflow run e69-storage.yml --ref main -f registry=docs/registry-28f.json     job 4: topology, calibration,
      readahead preflight (one device, restored after every cell and in an always() step), 72 cells, audits
Laptop (WSL, two threads, MemoryMax=5G):
  python3 python/e28f_summary.py [--check]                  summary.json from runs/phase28f/e69/*.json and E70
  python3 python/e28f_fleet.py runs/phase28f/fleet.json runs/phase28f/e69/e69.json   static rows per scenario
  python3 python/e28e_ladder.py screen-point Q H G OUT [INPUTS]; python3 python/e28e_ladder.py band Q H G DIR [INPUTS]
  python3 python/e70_admit.py test                           exact counts vs exhaustive enumeration (seed 70029)
  python3 python/e70_admit.py phase1 ... (labels blocked, sealed) ; phase2 ... (labels, evaluated once)
Limitations: one VM for job 4 (plain stack); job 3's doubled bytes remain unattributed; readahead 32 KiB is unreplicated
and was not measured on target hardware; the 100B fleet, its network and the CPU transfer to AX102 are not measured."""


def main():
    if "--check" in sys.argv:
        rc = subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
        for t in ("python/test_e69.py", "python/test_e28f.py"):
            rc |= subprocess.call([sys.executable, "-B", "-O", str(ROOT / t)])
        rc |= subprocess.call([sys.executable, "-B", str(ROOT / "python/e28f_summary.py"), "--check"])
        sys.path.insert(0, str(ROOT / "python"))
        import e66_capacity as C
        fl = json.loads((ROOT / "runs/phase28f/fleet.json").read_text())
        for name, sc in fl["scenarios"].items():
            for key, row in fl["rows"][name].items():
                q, fleet = key.split()
                H = int(fleet.split("+")[0])
                d = C.disk(H, int(q), sc["MB"], C.REPAIR_Q3)["worst_GB_s"]
                ok = abs(d - row["stress"]["nominal"]["worst_GB_s"]) < 1e-9
                rc |= 0 if ok else 1
                if not ok:
                    print("FAIL fleet", name, key)
        print("fleet rows recomputed" if not rc else "fleet rows: FAIL")
        return rc
    print(TEXT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
