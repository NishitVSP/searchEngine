#!/usr/bin/env python3
"""28E (REGISTRY-28E.md): public review without network or private data.

  python3 scripts/reproduce_28e.py           print the runner and laptop commands
  python3 scripts/reproduce_28e.py --check   verify.py --claims-only, the 28E fixtures, the summary/forecast reader and
                                             the fleet static rows recomputed from frozen sources
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = """Runner (free standard ubuntu-latest; the generation is rebuilt on the runner from the commit):
  gh workflow run e65-served.yml --ref main -f registry=docs/registry-28d-a1.json     A1: B, D (14 cells)
  gh workflow run e68-served.yml --ref main -f registry=docs/registry-28e-job3.json   job 3: B, D, Ld (36 cells)
  then: E65_REG=<registry> python3 python/e65_account.py summarize <root>  (or python/e68_account.py for job 3)
        python3 python/e28e_a1.py runs/phase28e/a1/e65.json OUT.json            the registered replication predicate
Laptop (WSL, two threads, MemoryMax=5G):
  se e68-pilot --index IDX --queries t2ktrain.tsv --route q.route --budgets budgets-q3.tsv --out X.tsv
      with SE_E65_MODE=D|F|Ld, SE_E65_TRACE=1 (pilot counters), SE_E68_MUTANT=skip|offbyone (Ld mutants)
  python3 python/e28e_burst.py runs/phase28e/burst.json        E56 reproduction, exclusion and largest permitted MB
  python3 python/e28e_fleet.py runs/phase28e/fleet.json        fleet table, stress rows, ladder screen
  E31_POOL=2 python3 python/e28e_coverage.py runs/phase28e/a1-replication.json OUT 58 46 8   4,100-cell band
  python3 python/e28e_ladder.py screen OUT.json; python3 python/e28e_ladder.py band Q H G OUT
  python3 python/e28e_windows.py runs/phase28e/windows.json   overloaded-window fractions for the 75/100 misses
  python3 python/e28e_summary.py [--check]                   summary.json and the forecast reader
Limitations: three standard runners of two vendors; absolute bytes per request differ 2x between storage stacks
(job 3); the 100B fleet, its network, its storage readahead and the CPU transfer to target servers are not measured."""


def main():
    if "--check" in sys.argv:
        rc = subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
        for t in ("python/test_e65.py", "python/test_e66.py", "python/test_e67.py", "python/test_e68.py", "python/test_e28e.py"):
            rc |= subprocess.call([sys.executable, "-B", "-O", str(ROOT / t)])
        rc |= subprocess.call([sys.executable, "-B", str(ROOT / "python/e28e_summary.py"), "--check"])
        sys.path.insert(0, str(ROOT / "python"))
        import e66_capacity as C
        fl = json.loads((ROOT / "runs/phase28e/fleet.json").read_text())
        for name, q, H in (("bridge", 58, 46), ("milestone", 75, 48), ("primary", 100, 50)):
            be = C.break_even(H, q, C.REPAIR_Q3)["break_even_MB"]
            d = C.disk(H, q, fl["inputs"]["first_wave_MB"], C.REPAIR_Q3)["worst_GB_s"]
            ok = abs(be - fl["rows"][name]["stress"]["nominal"]["break_even_MB"]) < 1e-9 and abs(d - fl["rows"][name]["stress"]["nominal"]["worst_GB_s"]) < 1e-9
            print(("PASS" if ok else "FAIL"), f"fleet {name}: break-even {be:.4f} MB, disk {d:.3f} GB/s recomputed")
            rc |= 0 if ok else 1
        return rc
    print(TEXT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
