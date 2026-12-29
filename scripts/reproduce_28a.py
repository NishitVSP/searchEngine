"""Offline reproduction and exact replay commands for 28A."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = "runs/phase28a"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="Run the evidence verifier, including 28A mutations")
    ap.add_argument("--replay", type=Path, metavar="SCRATCH", help="Recompute frontier and bands. Requires Linux, Rust and numpy")
    args = ap.parse_args()
    if args.check:
        subprocess.run([sys.executable, "-B", "scripts/verify.py", "--claims-only"], cwd=ROOT, check=True)
    elif args.replay:
        import gzip
        import json
        sys.path.insert(0, str(ROOT / "python"))
        from test_e28a import equal
        from e60_replay import aggregate
        work = args.replay.resolve()
        work.mkdir(parents=True, exist_ok=False)
        for script, dest, extra in [("e57_frontier", work / "frontier.json", []), ("e57_screen", work, ["--band"])]:
            subprocess.run([sys.executable, "-B", f"python/{script}.py", str(dest), *extra, "--e58", P+"/served"],
                           cwd=ROOT, check=True)
        for name in ("frontier.json", "band.json", "config.json"):
            if not equal(json.loads((work / name).read_text()), json.loads((ROOT / P / name).read_text())):
                raise SystemExit(f"replay differs: {name}")
        def cells(directory):
            rows = json.loads(gzip.decompress((directory / "cells.json.gz").read_bytes()))
            aggregate(rows)  # require a complete grid and recompute each gate
            return rows
        if not equal(cells(work), cells(ROOT / P)):
            raise SystemExit("replay differs: individual cells")
        print("28A frontier, config, aggregates and all 6,560 cells agree")
    else:
        print("E58 and E59 use .github/workflows/e58-served.yml and scripts/e58-runner.sh at 3b91c8f.")
        print("Evidence lives in runs/phase28a/served. Run --check for the CPU-only review.")
        print("For an offline E60 replay, use --replay NEW_SCRATCH with a fresh path outside the checkout.")
        print("E61 inventory is in runs/phase28a/e61.json. No corpus download or evaluation is attempted.")


if __name__ == "__main__":
    main()
