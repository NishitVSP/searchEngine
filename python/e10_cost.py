"""E10 scenario arithmetic. Uses the project's prices and rounding. No benchmark I/O."""
import argparse
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import cost_model as cm  # noqa: E402

REG = json.loads((ROOT / "docs/e10.json").read_text(encoding="utf-8"))
CFG = REG["projection"]


def quote(qps, ratio, *, extra=CFG["extra_bytes"], builder=CFG["builder_docs_s"],
          throughput=CFG["judge_pairs_s"], router_ms=CFG["extra_router_core_ms_per_miss"],
          cache=0.40, ns=0.322, smt=1.31, depth=REG["query"]["k"], profile=None, offload_tb=0.0):
    if min(ratio, builder, throughput, qps, ns, smt, depth) <= 0 or not 0 <= cache < 1:
        raise ValueError("positive rates and 0 <= cache < 1 required")
    base = cm.Inputs()
    p = replace(base, qps=qps, probe_frac=base.probe_frac * ratio,
                index_bytes=base.index_bytes + extra, builder_docs_s=builder,
                cache_hit=cache, ns_per_doc=ns, smt_gain=smt, offload_tb=offload_tb)
    if profile is not None:
        p = profile.apply(p)
    lines, bill, info = cm.bill(p)
    misses = qps * (1 - cache)
    judges = math.ceil(misses * depth / (p.cpu_util * throughput)) + CFG["judge_spares"]
    standard_routers = next(row[2] for row in lines if row[0] == "Query routers + reranker")
    routers = math.ceil((20 * qps + router_ms * misses) / (1000 * 16 * p.cpu_util)) + 2
    extra_cost = (judges * cm.PRICE["GEX45"] +
                  max(0, routers - standard_routers) * cm.PRICE["AX102"])
    return dict(qps=qps, ratio=ratio, probe=p.probe_frac, index_tb=info["index_tb"],
                index_hw=lines[0][1], servers=lines[0][2], cores=info["cores_needed"],
                judge_gpus=judges, routers=routers,
                total=bill + extra_cost * p.price_mult * (1 + p.contingency))


def limit(qps, **kwargs):
    lo, hi = 0.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if quote(qps, mid, **kwargs)["total"] < cm.BUDGET:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ratio", type=float, default=CFG["ratio_to_base"])
    for name, default in (("extra", CFG["extra_bytes"]), ("builder", CFG["builder_docs_s"]),
                          ("throughput", CFG["judge_pairs_s"]),
                          ("router_ms", CFG["extra_router_core_ms_per_miss"]),
                          ("cache", 0.4), ("ns", 0.322), ("smt", 1.31)):
        ap.add_argument("--" + name, type=float, default=default)
    args = vars(ap.parse_args())
    r = args.pop("ratio")
    for q in (50, 100):
        print(json.dumps(quote(q, r, **args), sort_keys=True))
        print(f"largest ratio within budget at {q} qps = {limit(q, **args):.8f} (0 = infeasible)")


if __name__ == "__main__":
    main()
