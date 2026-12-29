"""28D E66 band (amendment A2): the 27B/27C guard band at 58 q/s on 46+8 for E65 arm D, with only the declared
first-wave input changed (the U3 arm term x D's measured process ratio). Simulated; reuses e57_screen and e49_replay.

  e66_band.py OUTDIR       (WSL; E31_POOL workers)
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e49_replay as R  # noqa: E402
import e57_screen as S  # noqa: E402


def main(outdir):
    reg = json.loads((ROOT / "docs/registry-28d-a2.json").read_text())
    ratio = reg["inputs"]["process_ratio"]
    Path(outdir).mkdir(parents=True, exist_ok=True)
    tr = Path(outdir) / "traces.json"
    if not tr.exists():
        tr.write_bytes(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    cells = S.band_cells(ratio, ("historical", "matched"), str(tr), q=58, bl=8)
    cfg = hashlib.sha256(json.dumps([{k: v for k, v in c.items() if k != "traces"} for c in cells], sort_keys=True).encode()).hexdigest()
    print("cells", len(cells), "config", cfg, flush=True)
    res = R.run_cells(cells)
    s = R.save(outdir, "e66band", res, {"arm": "D", "arm_ratio": ratio, "config_sha256": cfg,
                                        "traces_sha256": hashlib.sha256(tr.read_bytes()).hexdigest()})
    print(json.dumps({"pass_all": all(v["pass"] == v["cells"] for v in s.values()), "states": len(s)}))


if __name__ == "__main__":
    main(sys.argv[1])
