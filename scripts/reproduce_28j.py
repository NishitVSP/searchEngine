"""28K reproduction (REGISTRY-28J.md). No internet, credentials, real queries or writes to tracked files.

  python3 scripts/reproduce_28j.py --check                  registry inputs, summary recomputed, validators and 16
                                                            mutations, the gate's worked fixture and hand queue fixtures
  python3 scripts/reproduce_28j.py --cell KEY --scratch D   one paced replay cell, e.g. "M0 S 49101" (needs numpy, rustc)
  python3 scripts/reproduce_28j.py --panel M0 --scratch D   one M row, all arms, five seeds
  python3 scripts/reproduce_28j.py --band ID --scratch D    a sealed band (e.g. d32_50); long, never run by default
  python3 scripts/reproduce_28j.py --band-cell ID:K --scratch D   recompute saved cell K of a committed band and compare
Long modes compile the kernels into the scratch directory and read the committed trace archive.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def build(scratch):
    bins = {}
    for name, src in (("e73", "scripts/e73_kernel.rs"), ("e76", "scripts/e76_kernel.rs"), ("gate", "scripts/e75_gate.rs"), ("issuer", "scripts/e77_dispatch.rs")):
        out = Path(scratch) / name
        if not out.exists():
            subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / src), "-o", str(out)], check=True)
        bins[name] = str(out)
    return bins


def check():
    reg = json.loads((ROOT / "docs/registry-28j.json").read_text())
    frozen = ["runs/phase25b/replay/traces.json.gz", "scripts/e73_kernel.rs", "python/e73_replay.py", "python/queue25a.py", "python/e34_replay.py",
              "python/e49_capacity.py", "python/e29_fleet.py", "crates/se/src/admission.rs"]
    bad = [f for f in frozen if sha(f) != reg["inputs_sha256"][f]]
    ok = not bad
    print("registry inputs unchanged" if ok else f"changed since registration: {bad}")
    for cmd in (["python/e28j_summary.py", "--check"], ["python/test_e28j.py"]):
        r = subprocess.run([sys.executable, "-B", str(ROOT / cmd[0])] + cmd[1:], capture_output=True, text=True, cwd=ROOT)
        print((r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else f"{cmd[0]} no output")
        ok &= r.returncode == 0
    if shutil.which("rustc"):
        d = tempfile.mkdtemp(prefix="r28j-")
        try:
            b = build(d)
            r = subprocess.run([b["gate"], "cases"], input="T 10 4 6 0 0 0 0 0 0\nS 10 4 6 0 0 0 0 0 0\nK 10 4 6 0 0 0 0 0 0\n", capture_output=True, text=True)
            wf = r.stdout.split("\n")[:3] == ["0 4 10 14 20 24", "0 5 10 15 20 25", "0 0 10 10 20 20"]
            print("worked fixture through the Rust core:", wf)
            ok &= wf
            try:
                import numpy  # noqa: F401
                r = subprocess.run([sys.executable, "-B", str(ROOT / "python/e28j_fixtures.py"), b["e73"], b["e76"]], capture_output=True, text=True, cwd=ROOT)
                print("hand queue fixtures:", r.stdout.strip()[-200:])
                ok &= r.returncode == 0
            except ImportError:
                print("hand queue fixtures skipped (numpy)")
        finally:
            shutil.rmtree(d, ignore_errors=True)
    else:
        print("Rust fixtures skipped (no rustc)")
    print("reproduce 28J check", "ok" if ok else "FAILED")
    return ok


def long_mode(a):
    import e76_replay as R
    import e73_replay as X
    if not a.scratch:
        raise SystemExit("--scratch DIR is required for long modes")
    Path(a.scratch).mkdir(parents=True, exist_ok=True)
    os.environ["E73_SCRATCH"] = a.scratch
    b = build(a.scratch)
    if a.cell:
        row, arm, seed = a.cell.split()
        tr = X.traces_path(a.scratch)
        spec, (q, H, G, scn) = R.row_spec(tr, row, int(seed))
        Gp, d = R.plan_for(H, scn)
        t0 = time.time()
        m = R.arm_cell(b["e73"], b["gate"], spec, arm, Gp, d, a.scratch, G - 1, with_diag=False)
        ref = json.loads((ROOT / "runs/phase28j/e76-panel.json").read_text())["cells"]
        old = next(c for c in ref if c["row"] == row and c["arm"] == arm and c["seed"] == int(seed))
        print(json.dumps({"p99_ms": m["p99"], "committed_p99_ms": old["p99"], "judge_p99_ms": m["judge_p99"], "equal": m["p99"] == old["p99"] and m["judge_p99"] == old["judge_p99"],
                          "seconds": round(time.time() - t0, 1)}))
    elif a.panel:
        print("run: python3 -B python/e76_replay.py panel", b["e73"], b["gate"], str(Path(a.scratch) / "panel.json"), "(all five rows)")
    elif a.band_cell:
        import gzip
        bid, k = a.band_cell.split(":")
        order = json.loads((ROOT / "runs/phase28j/e76-band-order.json").read_text())
        rec = json.loads((ROOT / f"runs/phase28j/e76-band-{order[bid]}.json").read_text())
        cells = json.loads(gzip.open(ROOT / f"runs/phase28j/e76-band-{order[bid]}.cells.json.gz", "rt").read())
        c = cells[int(k)]
        st = rec["static"]
        tr = X.traces_path(a.scratch)
        spec = X.base_spec(tr, st["q"], st["H"], st["G"], c["view"], R.SC[st["scn"]]) | {"seed": c["seed"], "rate": c["rate"], "scenario": R.SC[st["scn"]]}
        if c["lost"] is not None:
            spec["lost"] = c["lost"]
        m = R.arm_cell(b["e73"], b["gate"], spec, c["arm"], st["gate"]["pair_ns"], st["gate"]["adjacent_ns"], a.scratch, c["active"], with_diag=False)
        same = all(m[x] == c[x] for x in ("p99", "judge_p99", "passes_e76", "parents"))
        print(json.dumps({"band": bid, "cell": int(k), "key": {x: c[x] for x in ("view", "lost", "tick", "seed", "active", "arm")}, "p99_ms": m["p99"],
                          "committed_p99_ms": c["p99"], "passes_e76": m["passes_e76"], "equal": same}))
    elif a.band:
        order = json.loads((ROOT / "runs/phase28j/e76-band-order.json").read_text())
        rec = json.loads((ROOT / f"runs/phase28j/e76-band-{order[a.band]}.json").read_text())
        print("run: python3 -B python/e76_grid.py band", b["e73"], b["gate"], f"'{rec['row']}'", rec["arm"], str(Path(a.scratch) / "band.json"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cell")
    ap.add_argument("--panel")
    ap.add_argument("--band")
    ap.add_argument("--band-cell")
    ap.add_argument("--scratch")
    a = ap.parse_args()
    if a.check:
        sys.exit(0 if check() else 1)
    if a.cell or a.panel or a.band or a.band_cell:
        long_mode(a)
    else:
        raise SystemExit(__doc__)
