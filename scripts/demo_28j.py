"""28J reviewer demo (REGISTRY-28J.md §7.3): one command, offline, deterministic inputs, under two minutes after the first
build. It builds the Rust issuer (the same gate core the replay uses) into a scratch directory, builds the generated
two-shard fixture with an existing `se` binary if it is not there, then sends the same 100 synthetic parents through
immediate dispatch (F) and the two-gap issuer (T), and prints totals, normalized reply equality and the admission cost.
It ends with the archived coupled-replay result, labelled as a simulation. This 100-parent run is a demonstration, not
one of the registered timings.

  SE_BIN=/path/to/se python3 scripts/demo_28j.py [SCRATCH]
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def main():
    se = os.environ.get("SE_BIN")
    if not se or not Path(se).exists():
        raise SystemExit("set SE_BIN to a built se binary (cargo build --release -p se)")
    scratch = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.gettempdir()) / "demo28j"
    scratch.mkdir(parents=True, exist_ok=True)
    iss = scratch / "e77_dispatch"
    if not iss.exists():
        subprocess.run(["rustc", "--edition", "2021", "-O", str(ROOT / "scripts/e77_dispatch.rs"), "-o", str(iss)], check=True)
    import e77_live as L
    if not (scratch / "fixture.json").exists():
        L.fixture(se, scratch)
    t0 = time.time()
    r = L.demo(se, str(scratch), str(iss))
    print(f"{'arm':4} {'completed':>9} {'p50 ms':>8} {'p99 ms':>8} {'admission p99 ms':>17}")
    for a in ("F", "T"):
        x = r[a]
        print(f"{a:4} {x['completed']:>9} {x['p50_ms']:>8.2f} {x['p99_ms']:>8.2f} {x['admit_p99_ms']:>17.2f}")
    print("normalized replies identical across F and T:", r["equal_replies"], f"({time.time() - t0:.0f} s)")
    s = json.loads((ROOT / "runs/phase28j/summary.json").read_text())["values"]
    print("\nSimulated (E76 coupled CPU, disk and judge replay, 6 GB/s per host assumed; not measured):")
    for m, label in (("m0", "50 q/s 46+8 A1"), ("m1", "50 q/s 46+8 D32"), ("m4", "75 q/s 48+10 D32")):
        print(f"  {label:18} median p99  F {s[m]['f_total_s']:.3f} s   S {s[m]['s_total_s']:.3f} s   S/F {s[m]['s_over_f']:.3f}")


if __name__ == "__main__":
    main()
