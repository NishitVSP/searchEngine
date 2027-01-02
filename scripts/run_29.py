"""Round 29 canonical driver (REGISTRY-29.md). Runs inside WSL; every heavy mode expects the round's guarded wrapper
(one 5 GiB scope, two compute threads, a fresh monitor heartbeat). Nothing starts on import.

  python3 scripts/run_29.py MODE [--branch NAME] --scratch DIR [--resume] [--dry-run]
  modes: status check gate live geometry transport pilots screen confirm stress package

Each mode validates the frozen registry (sha256 equal to the registration commit's copy) and the inputs it reads,
prints the exact command, and with --dry-run stops there. Results are written by the modules with atomic renames.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG_COMMIT = "ef52ddd"
OLD = os.environ.get("R29_OLD_SCRATCH", "")      # retained 28J/28L scratch holding the read-only se, e73 and e72 binaries


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def registry_ok():
    r = subprocess.run(["git", "show", f"{REG_COMMIT}:docs/registry-29.json"], cwd=ROOT, capture_output=True)
    return r.returncode == 0 and hashlib.sha256(r.stdout).hexdigest() == sha(ROOT / "docs/registry-29.json")


def commands(mode, a):
    P = a.scratch
    K = f"{OLD}/e72bin"
    py = [sys.executable, "-B"]
    if mode == "gate":
        return [py + ["python/e79_gate.py", "test", "runs/phase29/e79-tests.json", f"{P}/bin/e79_gate"]]
    if mode == "pilots":
        return [py + ["python/e83_grid.py", "pilot", f"{K}/e73_kernel", "runs/phase29/e79-pilot.json"]]
    if mode == "geometry":
        return [py + ["python/e81_geometry.py", f"{P}/tables", "runs/phase29/e81-geometry.json"]]
    if mode == "live":
        out = []
        for sd in (80101, 80102, 80103):
            for r in {80101: ("D50", "A50", "D70"), 80102: ("A50", "D70", "D50"), 80103: ("D70", "D50", "A50")}[sd]:
                if a.resume and (Path(P) / "priv80" / f"e80-cap-{r}-{sd}.json").exists():
                    continue
                out.append(py + ["python/e80_live.py", "capture", f"{OLD}/target/release/se", f"{OLD}/l28/fx", f"{P}/bin/e80_dispatch", r, str(sd), "V", f"{P}/priv80"])
        out.append(py + ["python/e80_live.py", "analyse", f"{P}/priv80", "runs/phase29/e80-live.json"])
        return out
    if mode == "transport":
        keys = [k for k in (Path(P) / "keys82.txt").read_text().splitlines() if k.strip()]
        return [py + ["python/e82_capture.py", "cap", f"{P}/bin/e82_fanout", f"{P}/bin/e80_dispatch", f"{P}/plans", f"{P}/priv82"] + keys,
                py + ["python/e82_capture.py", "analyse", f"{P}/priv82", "runs/phase29/e82-transport.json"]]
    if mode == "screen":
        return [py + ["python/e83_grid.py", "screen", f"{K}/e73_kernel", f"runs/phase29/branches/{a.branch}.json", f"runs/phase29/e83-screen-{a.branch}.json"]]
    if mode == "confirm":
        out = []
        if not (ROOT / f"runs/phase29/seal-{a.branch}.json").exists():
            out.append(py + ["python/e83_grid.py", "seal", a.branch, f"runs/phase29/branches/{a.branch}.json"])
        out.append(py + ["python/e83_grid.py", "band", f"{K}/e73_kernel", a.branch, f"runs/phase29/e83-band-{a.branch}.json"])
        return out
    if mode == "stress":
        return [py + ["python/e84_margin.py", "panel", f"{K}/e73_kernel", f"{P}/bin/e84_kernel", f"runs/phase29/branches/{a.branch}.json", f"runs/phase29/e84-{a.branch}.json"]]
    if mode == "check":
        return [py + ["python/test_e29.py", f"{K}/e73_kernel", f"{K}/e72_bound_release"], py + ["python/e81_check.py", "tiny", f"{P}/tmp/tiny-check.json"],
                py + ["python/e29_summary.py", "--check"]]
    if mode == "package":
        return [py + ["python/e29_summary.py"], py + ["scripts/demo_29.py"], py + ["scripts/reproduce_29.py", "--check"]]
    raise SystemExit(f"unknown mode {mode}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode")
    ap.add_argument("--branch")
    ap.add_argument("--scratch", default=os.environ.get("R29_SCRATCH"))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.mode == "status":
        st = json.loads((Path(a.scratch) / "status.json").read_text()) if a.scratch and (Path(a.scratch) / "status.json").exists() else {}
        bands = json.loads((ROOT / "runs/phase29/bands.json").read_text()) if (ROOT / "runs/phase29/bands.json").exists() else {"attempts": []}
        print(json.dumps({"registry_frozen": registry_ok(), "status": st, "bands_used": len(bands["attempts"]), "bands": bands["attempts"]}, indent=1))
        return
    if not a.scratch:
        raise SystemExit("--scratch is required")
    if not OLD and a.mode not in ("check", "package", "gate", "geometry"):
        raise SystemExit("set R29_OLD_SCRATCH to the folder holding target/release/se, e72bin/ and l28/fx")
    if not registry_ok():
        raise SystemExit("registry differs from the registration commit: refused")
    if a.mode in ("screen", "confirm", "stress") and not a.branch:
        raise SystemExit("--branch is required")
    for c in commands(a.mode, a):
        print("$", " ".join(c))
        if not a.dry_run:
            r = subprocess.run(c, cwd=ROOT)
            if r.returncode:
                raise SystemExit(r.returncode)


if __name__ == "__main__":
    main()
