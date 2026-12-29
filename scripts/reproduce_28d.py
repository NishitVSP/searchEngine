#!/usr/bin/env python3
"""28D (REGISTRY-28D.md): public review without network or private data.

  python3 scripts/reproduce_28d.py           print the private and runner commands
  python3 scripts/reproduce_28d.py --check   verify.py --claims-only plus the E65 / E66 / E67 fixtures
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = """Runner (free standard ubuntu-latest, production generation of run 51557419962):
  gh workflow run e65-served.yml --ref main                                   E65 (100 cells, frozen Williams order)
  gh workflow run e65-served.yml --ref main -f registry=docs/registry-28d-a1.json   the registered D replication
Laptop (WSL): cargo test -p se --lib e65; se e65-lists --index IDX; se e31-check with SE_E65_MODE=C|R|D|F (smoke);
  python3 python/e66_capacity.py runs/phase28d/e66.json runs/phase28d/e65/e65.json
  python3 python/e67_x.py seal|score|hist --w28c <28C work dir> --work W      (E67 X family, training 1,600)
Limitations: one production job per arm design; the live 100B deployment, network, the CPU transfer to target servers
and burst safety are not measured; E66 queue bands have not been run for the new rows."""


def main():
    if "--check" in sys.argv:
        rc = subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
        for t in ("python/test_e65.py", "python/test_e66.py", "python/test_e67.py"):
            rc |= subprocess.call([sys.executable, "-B", "-O", str(ROOT / t)])
        return rc
    print(TEXT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
