"""28E coverage extension (REGISTRY-28E.md): the guard band for E65 arm D with the conservative replicated inputs, in
every combination of judges active (all billed, one down), CPU view (historical, matched) and placement (C0 healthy,
lost 0/10/23 and the static worst loss recomputed for the fleet). 205 cells per state (centre +- 1 miss/s in .05 steps
x seeds 49201-49205). Python e34_replay.cell path. Simulated.

  e28e_coverage.py A1_JSON OUTDIR [q hosts billed]     (WSL; E31_POOL workers)
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import e49_replay as R  # noqa: E402
import e66_capacity as C  # noqa: E402


def cells_for(ratio, mb, q, H, billed, traces):
    worst = C.disk(H, q, mb, C.REPAIR_Q3)["worst_loss"]
    losses = [0, 10, 23] + ([worst] if worst not in (0, 10, 23) else [])
    out = []
    for active in (billed, billed - 1):
        for conv in ("historical", "matched"):
            b = R.base(traces, "Q3", q, .40, billed, conv) | {"hosts": H, "arm_ratio": ratio, "active": active}
            for lost in [None] + losses:
                bb = b | ({"lost": lost, "schedule": "C0"} if lost is not None else {})
                lab = f"cov D {conv} {q} {H}+{billed} active {active} {'healthy C0' if lost is None else f'lost {lost} C0'}"
                out += R.guard_cells(bb, lab, b["rate"])
    return out, losses, worst


def main(a1, outdir, q=58, H=46, billed=8):
    q, H, billed = int(q), int(H), int(billed)
    inp = json.loads(Path(a1).read_text())["frontier_inputs"]
    ratio, mb = inp["process_ratio"], inp["first_wave_MB"]
    Path(outdir).mkdir(parents=True, exist_ok=True)
    tr = Path(outdir) / "traces.json"
    if not tr.exists():
        tr.write_bytes(gzip.open(ROOT / "runs/phase25b/replay/traces.json.gz").read())
    cells, losses, worst = cells_for(ratio, mb, q, H, billed, str(tr))
    states = 2 * 2 * (1 + len(losses))
    assert len(cells) == 205 * states, (len(cells), states)
    for c in cells:   # every active count is explicit, never the billed - 1 default
        assert "active" in c and c["active"] in (billed, billed - 1)
    cfg = hashlib.sha256(json.dumps([{k: v for k, v in c.items() if k != "traces"} for c in cells], sort_keys=True).encode()).hexdigest()
    print("cells", len(cells), "states", states, "worst loss", worst, "config", cfg, flush=True)
    res = R.run_cells(cells)
    s = R.save(outdir, f"cov{q}", res, {"arm": "D", "inputs": inp, "q": q, "hosts": H, "billed": billed, "losses": losses,
                                         "static_worst_loss": worst, "config_sha256": cfg,
                                         "traces_sha256": hashlib.sha256(tr.read_bytes()).hexdigest()})
    ok = all(v["pass"] == v["cells"] for v in s.values())
    worst_total = max(v["worst_p99"] for v in s.values()) / 1e3
    worst_judge = max(v["worst_judge_p99"] for v in s.values()) / 1e3
    print(json.dumps({"pass_all": ok, "states": len(s), "cells": len(res), "worst_total_s": worst_total, "worst_judge_s": worst_judge}))


if __name__ == "__main__":
    main(*sys.argv[1:])
