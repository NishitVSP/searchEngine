"""28J hand fixtures (REGISTRY-28J.md §11): exact event-by-event cases run through both kernels (E73, E76 native).

One host, one shard, disk 1 MB/s, first wave 1 MB, one keyed repair of 1 MB, no CPU, no evidence; six arrivals at t = 0.
  F (immediate): first waves end at 1..6; parent 0's repair is released at 1 but waits behind the later first waves
  already queued (an older request re-entering the disk after later first waves began): repairs end at 7..12.
  S (spacing 2 s): releases 0, 2, ..., 10; each first wave and repair runs alone: index done at 2, 4, ..., 12.
  Downstream: coordinator 0 s, one-way 0 s, one GPU slot of 1 s: F finals 8..13, S finals 3, 5, ..., 13.
Pacing helps here (mean latency 10.5 s -> 8 s, equal maximum). With an infinitely fast disk the same spacing only
adds delay (F 1 s each, S 1, 3, ..., 11 s) because there is no later queue to shorten.
"""
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))


def case(at, bw):
    n = len(at)
    return dict(at=at, first_ms=[0.0] * n, rep_ms=[0.0] * n, f_mb=[1.0] * n, plan=[[0]], rids=[[0] for _ in range(n)], ev_mb=[0.0],
                ev_owner=[0], mode=0, ne=0, key=1, smt=1.0, bw=bw, r_mb=1.0, z_mb=0.0, dt=0.0)


def native(bin76, c, coord, oneway, parts, workers, actives):
    import numpy as np
    import e73_replay as X
    d = tempfile.mkdtemp(prefix="e28jfx-")
    p73, p76, o76 = os.path.join(d, "a.in"), os.path.join(d, "b.in"), os.path.join(d, "b.out")
    X.write_in(p73, c["at"], c["first_ms"], c["rep_ms"], c["f_mb"], c["plan"], c["rids"], c["ev_mb"], c["ev_owner"], c["mode"], c["ne"],
               c["key"], c["smt"], c["bw"], c["r_mb"], c["z_mb"], c["dt"])
    n = len(c["at"])
    offs = np.cumsum([0] + [len(p) for p in parts]).astype("<u4")
    join = b"".join([np.asarray(coord, "<f8").tobytes(), np.asarray(oneway, "<f8").tobytes(), offs.tobytes(),
                     np.array([x for p in parts for x in p], "<f8").tobytes(), struct.pack("<II", workers, len(actives)), np.asarray(actives, "<u4").tobytes()])
    Path(p76).write_bytes(b"E76K" + Path(p73).read_bytes()[4:] + join)
    meta = json.loads(subprocess.run([bin76, p76, o76], check=True, capture_output=True, text=True).stdout)
    raw = np.fromfile(o76, "<f8")
    for q in (p73, p76, o76):
        os.remove(q)
    os.rmdir(d)
    return {"done": raw[:n].tolist(), "final": raw[4 * n:5 * n].tolist(), "meta": meta}


def run(bin73, bin76):
    import e29_fleet as F
    import e73_replay as X
    out = {}
    one = ([0.0] * 6, [0.0] * 6, [[1.0]] * 6)
    for name, at, bw, want_done, want_final in (
            ("F_contended", [0.0] * 6, 1.0, [7, 8, 9, 10, 11, 12], [8, 9, 10, 11, 12, 13]),
            ("S_contended", [0.0, 2.0, 4.0, 6.0, 8.0, 10.0], 1.0, [2, 4, 6, 8, 10, 12], [3, 5, 7, 9, 11, 13]),
            ("F_free_disk", [0.0] * 6, float("inf"), [0] * 6, [1, 2, 3, 4, 5, 6]),
            ("S_free_disk", [0.0, 2.0, 4.0, 6.0, 8.0, 10.0], float("inf"), [0, 2, 4, 6, 8, 10], [1, 3, 5, 7, 9, 11])):
        c = case(at, bw)
        k73 = X.kernel_on(bin73, c)
        nv = native(bin76, c, *one, 1, [1])
        ref_final = list(F.e2e_join(list(k73["done"]), *one, 1, 1))
        lat_offered = [f - 0.0 for f in want_final]                     # every parent was offered at t = 0
        out[name] = {"e73_done": list(k73["done"]), "native_done": nv["done"], "final": nv["final"], "python_final": ref_final,
                     "ok": list(k73["done"]) == want_done and nv["done"] == want_done and nv["final"] == want_final and ref_final == want_final,
                     "mean_latency_s": sum(lat_offered) / 6, "max_latency_s": max(lat_offered)}
    out["pacing_helps"] = out["S_contended"]["mean_latency_s"] < out["F_contended"]["mean_latency_s"]
    out["pacing_only_delays"] = out["S_free_disk"]["mean_latency_s"] > out["F_free_disk"]["mean_latency_s"]
    # the latency origin matters: measured from the grant, S would look like 1 s per parent
    out["grant_origin_p99_s"] = max(f - a for f, a in zip(out["S_contended"]["final"], [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]))
    out["offered_origin_p99_s"] = max(out["S_contended"]["final"])
    out["pass"] = all(v["ok"] for k, v in out.items() if isinstance(v, dict)) and out["pacing_helps"] and out["pacing_only_delays"] \
        and out["grant_origin_p99_s"] != out["offered_origin_p99_s"]
    return out


if __name__ == "__main__":
    r = run(sys.argv[1], sys.argv[2])
    print(json.dumps({k: (v["ok"] if isinstance(v, dict) else v) for k, v in r.items()}))
    sys.exit(0 if r["pass"] else 1)
