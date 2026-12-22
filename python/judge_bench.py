"""Judge throughput, reconciled (fourth review, section 12): MiniLM-L6 pairs/s at several prefix lengths, interleaved
repetitions, GPU temperature and clock around each, and a per-request breakdown for one length.

usage: judge_bench.py OUT.json [REPS] [LENGTHS...]

Protocol per (repetition, length), as e10_models.py bench (E10-ADDENDUM section 4): fp16 CUDA, batches of 32 pairs,
5 batches per request (160 pairs), padded to length + 32 (the query slot), 20 warm-up requests, then 100 timed
requests, synchronized. Lengths rotate each repetition so drift hits every length alike.
Breakdown (one length): host assembly of 160 rows from stored ids, host-to-device copy, model compute, logits copy back,
timed with CUDA events and synchronization, 200 requests.
"""
import json
import subprocess
import sys
import time

import numpy as np
import torch

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV, load  # noqa: E402


def gpu_state():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,clocks.sm,clocks.mem,power.draw", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10).stdout.strip().split(", ")
        return {"temp_c": float(r[0]), "sm_mhz": float(r[1]), "mem_mhz": float(r[2]), "power_w": float(r[3]) if r[3] not in ("[N/A]", "") else None}
    except Exception:
        return {}


def main():
    out = sys.argv[1]
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    lengths = [int(x) for x in sys.argv[3:]] or [192, 208, 216, 224, 240, 256, 480]
    tok, model = load(JUDGE, JUDGE_REV, "AutoModelForSequenceClassification")
    model = model.to("cuda").half().eval()
    g = torch.Generator().manual_seed(10101)
    res = {"gpu": torch.cuda.get_device_name(0), "batch": 32, "per_request": 5, "torch": torch.__version__, "runs": []}
    with torch.inference_mode():
        for rep in range(reps):
            order = lengths[rep % len(lengths):] + lengths[:rep % len(lengths)]
            for L in order:
                n = L + 32
                ids = torch.randint(1000, 29000, (32, n), generator=g).cuda()
                ids[:, 0], ids[:, 30], ids[:, n - 1] = tok.cls_token_id, tok.sep_token_id, tok.sep_token_id
                types = torch.zeros_like(ids); types[:, 31:] = 1
                mask = torch.ones_like(ids)
                req = lambda: [model(input_ids=ids, attention_mask=mask, token_type_ids=types).logits.float().cpu() for _ in range(5)]
                for _ in range(20):
                    req()
                torch.cuda.synchronize()
                before = gpu_state()
                t = time.perf_counter()
                for _ in range(100):
                    req()
                torch.cuda.synchronize()
                pairs_s = 100 * 160 / (time.perf_counter() - t)
                res["runs"].append({"rep": rep, "length": L, "padded_to": n, "pairs_per_s": pairs_s, "gpu_before": before, "gpu_after": gpu_state()})
                print(rep, L, round(pairs_s), flush=True)
        # breakdown at 192
        L, n = 192, 224
        rng = np.random.default_rng(1)
        stored = [rng.integers(1000, 29000, size=rng.integers(120, L + 1)).astype(np.uint16) for _ in range(160)]
        qi = tok("how long does it take to cook a turkey in a convection oven", add_special_tokens=False)["input_ids"][:29]
        ev = lambda: torch.cuda.Event(enable_timing=True)
        parts = {"host_ms": [], "h2d_ms": [], "compute_ms": [], "d2h_ms": [], "total_ms": []}
        for it in range(220):
            t0 = time.perf_counter()
            a = np.zeros((160, n), dtype=np.int64); ty = np.zeros_like(a); m = np.zeros_like(a)
            for i, p in enumerate(stored):
                row = [101] + qi + [102] + p.tolist() + [102]
                a[i, :len(row)] = row; m[i, :len(row)] = 1; ty[i, len(qi) + 2:len(row)] = 1
            t1 = time.perf_counter()
            e0, e1, e2, e3 = ev(), ev(), ev(), ev()
            e0.record()
            A, T, M = (torch.from_numpy(x).pin_memory().cuda(non_blocking=True) for x in (a, ty, m))
            e1.record()
            logits = [model(input_ids=A[b:b + 32], attention_mask=M[b:b + 32], token_type_ids=T[b:b + 32]).logits for b in range(0, 160, 32)]
            e2.record()
            cpu = torch.cat(logits).float().cpu()
            e3.record()
            torch.cuda.synchronize()
            t2 = time.perf_counter()
            if it >= 20:
                parts["host_ms"].append((t1 - t0) * 1e3); parts["h2d_ms"].append(e0.elapsed_time(e1)); parts["compute_ms"].append(e1.elapsed_time(e2))
                parts["d2h_ms"].append(e2.elapsed_time(e3)); parts["total_ms"].append((t2 - t0) * 1e3)
        res["breakdown_192"] = {k: {"mean": float(np.mean(v)), "median": float(np.median(v)), "p99": float(np.percentile(v, 99))} for k, v in parts.items()}
    summ = {}
    for L in lengths:
        v = [r["pairs_per_s"] for r in res["runs"] if r["length"] == L]
        summ[L] = {"median": float(np.median(v)), "mean": float(np.mean(v)), "min": float(min(v)), "max": float(max(v)), "reps": len(v),
                   "gex45_projected_from_median": 4000 * float(np.median(v)) / 2987}
    res["summary"] = summ
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({"summary": summ, "breakdown_192": res["breakdown_192"]}, indent=1))


if __name__ == "__main__":
    main()
