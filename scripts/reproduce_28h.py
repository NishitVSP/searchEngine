#!/usr/bin/env python3
"""28H/28I (REGISTRY-28H.md): public review without network or private data.

  python3 scripts/reproduce_28h.py           print the laptop commands
  python3 scripts/reproduce_28h.py --check   the 28H validators and mutations, the summary recomputed from the
                                             committed outputs, the E71 analytic bounds recomputed, the reviewer example
"""
import json
import subprocess
import sys
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = """Laptop (WSL, two threads, MemoryMax=5G, rustc -O standalone kernels in a scratch directory):
  rustc -O scripts/e72_bound.rs -o BIN/e72_bound_release ; rustc -O scripts/e73_kernel.rs -o BIN/e73_kernel
  E72_WRITE=1 python3 python/test_e72.py BIN            E72 toy suite (1,000 fixtures, seed 72031), mutants, real reconstruction
  python3 python/e72_bound.py panel runs/phase28h/e72-panel.json BIN/e72_bound_release        60 registered states
  python3 python/e71_grid.py analytic|static ... ; python3 python/e71_grid.py screen STATIC OUT BIN/e72_bound_release
  python3 python/e71_grid.py confirm 80 50 10 DIR        the complete 28E band for the frozen pair
  python3 python/e73_replay.py test|regress BIN/e73_kernel OUT ; python3 python/e73_replay.py run BIN/e73_kernel primary|screens|band:NAME OUT
  python3 python/e28h_summary.py [--check] ; python3 python/e28h_figures.py data|plot
Limitations: every fleet number is a model (6 GB/s per host assumed, one-VM 32 KiB input, fluid disk, fluid or uniform
evidence); the bound is a necessary condition, not a schedule; nothing was measured on the priced host class."""


def main():
    if "--check" not in sys.argv:
        print(TEXT)
        return 0
    rc = 0
    for cmd in (["python/test_e28h.py"], ["python/e28h_summary.py", "--check"], ["docs/reviewer/e72_example.py"]):
        r = subprocess.run([sys.executable, "-B", str(ROOT / cmd[0]), *cmd[1:]], capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:])
        rc |= r.returncode
    sys.path.insert(0, str(ROOT / "python"))
    import e71_grid as G
    a = json.loads((ROOT / "runs/phase28h/e71-analytic.json").read_text())["q100"]
    f = Fr(G.F_D32)
    ok = (abs(float(G.W(f)) - a["W_MB"]) < 1e-9 and G.h_min(100, f) == a["H_min_one_loss"] == 59
          and G.h_min(100, f, first_only=True) == a["H_min_first_only"] == 58 and G.bill_cents(58, 9) / 100 == a["relaxed_cheapest"]["bill"])
    print("E71 analytic bounds recomputed" if ok else "E71 analytic: FAIL")
    rc |= 0 if ok else 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
