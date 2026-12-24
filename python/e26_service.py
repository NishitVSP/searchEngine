"""E26c (directive 24E §6.1): judge service per child-chunk size on E13g WEB inputs, and the GEX45 projection.

  e26_service.py requests WEB320.jsonl OUT_DIR       from e16_requests.py web on the 320-row trace: per request with
                                                     320 rows, chunk files c160a (rows 0-159), c160b (160-319), c32
                                                     (160-191), c64 (160-223), c96 (160-255), index-aligned by qid
  e26_service.py project BENCH_DIR OUT.json          per size, the laptop E16-opt service list (e16.py bench output
                                                     bench-<chunk>.json) projected to GEX45 as E16 projected 160 rows:
                                                     GPU part scaled by the measured laptop size ratio, E16's transfer
                                                     speedups (none / half / full), assembly added (labelled projection)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = {"c160a": (0, 160), "c160b": (160, 320), "c32": (160, 192), "c64": (160, 224), "c96": (160, 256),
          "c128": (0, 128)}                         # AUDIT-24F §5: genuine prefix128 (rows 0-127 of the same requests)
SIZES = {"c160a": 160, "c160b": 160, "c32": 32, "c64": 64, "c96": 96, "c128": 128}


def requests(web, out, only=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(web)]
    full = [r for r in rows if len(r["docs"]) >= 320]
    for name, (a, b) in CHUNKS.items():
        if only and name not in only.split(","):
            continue
        with open(out / f"{name}.jsonl", "w") as f:
            for r in full:
                f.write(json.dumps({**r, "keys": r["keys"][a:b], "docs": r["docs"][a:b]}) + "\n")
    print(json.dumps({"requests": len(rows), "with_320": len(full)}))


def project(bench_dir, out):
    B = Path(bench_dir)
    spec = json.loads((ROOT / "runs/phase16-e16/queue-spec.json").read_text())
    s = spec["speedup_gpu_part"]
    asm = spec["laptop"]["opt_assembly_sort_ms"]
    svc = {}
    for name in CHUNKS:
        if not (B / f"bench-{name}.json").exists():       # c128 (AUDIT-24F) is optional: 24E's service.json had none
            continue
        b = json.loads((B / f"bench-{name}.json").read_text())
        svc[name] = np.array(b["service_ms"][list(b["summary"])[0]])
    ref = svc["c160a"] - asm                                          # the measured 160-row GPU part (laptop)
    hist = 160 / 2143.0 * 1e3                                          # E16's historical GEX45 160-row ms
    res = {"source": "laptop RTX 3050 E16-opt service per chunk, projected to GEX45 as E16 (labelled projection)",
           "laptop_mean_ms": {k: float(v.mean()) for k, v in svc.items()}, "keys": {}}
    sizes = SIZES
    for lab, f in (("none", 1.0), ("half", 1 + (s - 1) / 2), ("full", s)):
        key = f"GEX45, {lab} transfer"
        per = {}
        for name, v in svc.items():
            gpu = np.maximum(v - asm, 0.05) / ref.mean() * hist / f   # each request's own GPU part, relative to 160 rows
            per.setdefault(sizes[name], []).append((gpu + asm).tolist())
        # 160: first chunks for parent child 1; the second-chunk list for d - 160 = 160 (child 2), index-aligned
        res["keys"][key] = {"160": per[160][0], "160b": per[160][1], "32": per[32][0], "64": per[64][0], "96": per[96][0],
                            **({"128": per[128][0]} if 128 in per else {})}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: round(v, 2) for k, v in res["laptop_mean_ms"].items()}))


def validate(web, n="100"):
    """24E §6.1: E16's engine holds at most 256 rows per request (pinned buffers of 256 x 224), so a 320-row parent cannot
    be scored whole there; the check is partition invariance on the same backend: the production children (rows 0-159,
    160-319; b=160) against a different split (0-127, 128-255, 256-319; b=32). Logits within 1e-4, identical order."""
    import torch
    import e16
    reqs = [json.loads(l) for l in open(web)]
    reqs = [r for r in reqs if len(r["docs"]) >= 320][: int(n)]
    cfgs = ["vec+pad=len8+b=160+compile", "vec+pad=len8+b=32+compile"]
    models = e16.models_for(cfgs)
    J, J32 = e16.Judge(cfgs[0], models), e16.Judge(cfgs[1], models)
    sub = lambda r, a, b: e16.Req({**r, "keys": r["keys"][a:b], "docs": r["docs"][a:b]})
    worst, same = 0.0, 0
    for r in reqs:
        kids = np.concatenate([np.asarray(J.score(sub(r, 0, 160)), dtype=np.float64), np.asarray(J.score(sub(r, 160, 320)), dtype=np.float64)])
        alt = np.concatenate([np.asarray(J32.score(sub(r, a, b)), dtype=np.float64) for a, b in ((0, 128), (128, 256), (256, 320))])
        worst = max(worst, float(np.abs(kids - alt).max()))
        order = lambda x: list(np.lexsort((np.arange(len(x)), -x)))
        same += order(kids) == order(alt)
    torch.cuda.synchronize()
    res = {"requests": len(reqs), "max_abs_logit_diff": worst, "identical_order": same, "max_request_rows": 256,
           "backend": torch.cuda.get_device_name(0)}
    print(json.dumps(res))
    return res


if __name__ == "__main__":
    {"requests": requests, "project": project, "validate": validate}[sys.argv[1]](*sys.argv[2:])
