#!/usr/bin/env python3
"""28C (REGISTRY-28C.md): public review of E63 without network or private data.

  python3 scripts/reproduce_28c.py              explain the private reproduction (inputs, commands, limitations)
  python3 scripts/reproduce_28c.py --check      offline, stdlib: verify.py --claims-only and python/test_e63.py (exact
                                                merge and DP against every mask of 500 seeded fixtures, adversarial
                                                cases, every published 28C predicate, aggregate and forecast
                                                recomputed from the anonymized per-query arrays, mutations refused)
  python3 scripts/reproduce_28c.py --bootstrap  numpy: the paired training bootstrap (xorshift32 seed 48051, 20,000
                                                draws, sorted query-ID order) from the anonymized arrays; must equal
                                                runs/phase28c/summary.json
"""
import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = """Private reproduction (laptop, WSL; inputs fingerprinted in docs/registry-28c.json):
  1. python3 python/e63_routes.py routes --work W                  B = 27C out-of-fold I0 at Q, A = the one swap
  2. bash scripts/e63-local.sh t2ktrain B W; bash scripts/e63-local.sh t2ktrain A W   exact e40v1 lists, compacted
  3. python3 python/e63_routes.py audit --work W --out runs/phase28c/e63a.json        controls, exact bound, Gate A
  4. python3 python/e63_fit.py score --arms B,A,R3,H --inc 1 --work W; ... targets; ... fit; ... score --arms L,M --inc 2;
     ... screen --out runs/phase28c/e63b.json                       score map, survival DP, L/M, Decision B
  5. python3 python/e63_review.py --work W                          registered-order bootstrap, summary, arrays
Needs the 14 v1 shards, ~/se-runs/e27 and e40 records, the 27C E53 scratch (stable.npz, oof-I-Q.npy), train2k.qrels,
MiniLM-L6 fbf9045 (offline) and the release binary named in the registry. Limitation: training-only screen on the
1,600 (cross-fitted second stage on a historical cross-fitted first stage); the 400 reused validation queries were not
opened; no production cost was measured."""


def bootstrap():
    import numpy as np
    sys.path.insert(0, str(ROOT / "python"))
    import e48_eval as E
    S = json.loads((ROOT / "runs/phase28c/summary.json").read_text())
    rows = json.load(gzip.open(ROOT / "runs/phase28c/e63-per-query-train.json.gz", "rt"))
    n = len(rows["mrr_B"])
    idx = E.xs_indices(48051, 20000, n).reshape(20000, n)
    bad = 0
    for k, v in S["diffs"].items():
        x, y = k.split("-")
        d = np.array(rows[f"mrr_{x}"]) - np.array(rows[f"mrr_{y}"])
        pct = E.pct(d[idx].mean(1))
        ok = all(abs(a - b) < 1e-9 for a, b in zip(pct, v["pct"]))
        bad += not ok
        print(k, "ok" if ok else f"mismatch {pct} vs {v['pct']}")
    return int(bad > 0)


def main():
    if "--check" in sys.argv:
        rc = subprocess.call([sys.executable, str(ROOT / "scripts/verify.py"), "--claims-only"])
        rc |= subprocess.call([sys.executable, "-B", "-O", str(ROOT / "python/test_e63.py")])
        return rc
    if "--bootstrap" in sys.argv:
        return bootstrap()
    print(PRIVATE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
