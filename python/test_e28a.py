"""No corpus or numpy required. Reject incomplete panels and changes to the decision inputs."""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT))

from e28a_summary import P, build
from e58_account import read, require, evaluate, SHA
from e60_account import repairs, disk_rows
from e60_replay import ACTIVE, STATES, VIEWS, FIELDS, aggregate, passes


def refused(fn):
    try:
        fn()
    except (ValueError, KeyError, IndexError, AssertionError):
        return
    raise ValueError("accepted corrupted evidence")


def negative():
    r = P / "served"
    meta = read(r / "meta.json")
    cells = {p.stem:read(p) for co in ("measure","load") for p in r.glob(co+"-*.json")}
    audit = {p.stem:read(p) for p in r.glob("audit-*.json")}
    ref = cells["measure-1-I0"]
    key = "measure-1-I0"
    refused(lambda: evaluate(meta | {"model_sha256":"wrong"}, cells, audit))
    refused(lambda: evaluate(meta, {k:v for k,v in cells.items() if k!=key}, audit))
    for field, bad in (("cap",0), ("read_bytes",0), ("unproven",1), ("bypass",1), ("fallback",11),
                       ("swap",1), ("oom",1), ("requests",999), ("wire_sha256","f"*64),
                       ("ready",ref["ready"] | {"route_model":None}), ("generation","foreign")):
        result = evaluate(meta, cells | {key:ref | {field:bad}}, audit)
        require(not result["pass"] and (result["invalid"] or not result["correctness"]["pass"]), field)
    invalid = audit | {"audit-load-I0":audit["audit-load-I0"] | {"mismatches":1}}
    require(not evaluate(meta, cells, invalid)["correctness"]["pass"], "mismatch")
    # Neither cohort can be dropped. An arbitrarily fast measure cannot hide a load regression.
    for field, name in (("cpu_ns","paid"), ("read_bytes","read"), ("p99_ms","p99")):
        bad = {k:(v | {field:v[field]*4} if k.startswith("load-") and k.endswith("I0") else v) for k,v in cells.items()}
        x = evaluate(meta, bad, audit)
        require(not x["pass"] and any(line.startswith("load "+name+" ") for line in x["failed"]), field)
    rows = json.loads(gzip.decompress((P/"cells.json.gz").read_bytes()))
    refused(lambda: aggregate(rows[:-1]))
    refused(lambda: aggregate(rows[:-1]+rows[:1]))
    for k, v in (("passes", not rows[0]["passes"]), ("active",0), ("rate",0.)):
        refused(lambda: aggregate([rows[0] | {k:v}] + rows[1:]))
    ok = dict(p99=1000, judge_p99=249.999, max_host_util=.9, rho_coord=.9, rho_gpu=.99, growing=False)
    require(passes(ok) and not passes(ok | {"judge_p99":250}) and not passes(ok | {"p99":1000.01})
            and not passes(ok | {"rho_gpu":1}) and not passes(ok | {"growing":True}), "queue boundary")
    return True


def equal(a,b):
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(equal(v,b[k]) for k,v in a.items())
    if isinstance(a,list):
        return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if isinstance(a,float):
        return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)
    return type(a) is type(b) and a==b


def evidence():
    import e57_frontier as F
    d = read(P/"summary.json")
    require(d == build(), "committed aggregates, forecasts, or source digests")
    require(hashlib.sha256((ROOT/"runs/phase27c/models/I-full.txt").read_bytes()).hexdigest() == SHA, "model swap")
    require(d["e58"]["correctness"]["distinct"] == 6000 and d["e58"]["correctness"]["responses"] == 18000,
            "wire coverage")
    run = (P/"served/run.txt").read_text(encoding="utf8").splitlines()[0].split()
    require(run == ["3b91c8faebb0f3edb46431f3474d4085c88bb58e","52351306096","1"], "wrong workflow attempt")
    base = read(P/"served/measure-1-R3.json")["generation"]
    for co in ("measure","load"):
        for arm in ("R3","I0"):
            expected = base + ("-i0-7f75aef7eec26979" if arm=="I0" else "")
            require(read(P/f"served/{co}-1-{arm}.json")["generation"]==expected, "generation binding")
    rep = repairs(P/"served")
    require(equal(d["e59"],rep), "probe plans or byte model")
    require(equal(d["e60"]["disk"],disk_rows(d["e58"],rep)), "placement and disk replay")
    require(equal(d["e60"]["prices"],F.prices()) and F.prices()["reproduce"] and d["e60"]["bill"]==26998.11,
            "price anchors")
    cfg = read(P/"config.json")
    require(cfg["rows"]==6560 and cfg["active"]==ACTIVE and cfg["views"]==list(VIEWS)
            and cfg["process_ratio"] == d["e58"]["measure"]["process"], "band input")
    require(cfg["traces_sha256"] == hashlib.sha256(gzip.decompress((ROOT/"runs/phase25b/replay/traces.json.gz").read_bytes())).hexdigest(),
            "trace version")
    checks = read(P/"reference.json")
    expected = {(s,q,v) for s in STATES for q in (50,58) for v in VIEWS}
    require(len(checks)==16 and {(r["state"],r["q"],r["view"]) for r in checks}==expected
            and {r["mode"] for r in checks}==set(ACTIVE)
            and all(r["seed"]==49201 and r["tick"]==0 and set(r["error"])==set(FIELDS)
                    and all(0 <= delta < 1e-8 for delta in r["error"].values()) for r in checks),
            "kernel/reference comparisons")
    require(d["e61"]["status"].startswith("blocked") and d["e61"]["sealed"] and not d["e61"]["evaluated"],
            "transfer status")
    require(not d["promotion"] and d["deployed"] == "R3" and d["e60"]["monthly_savings"]==0, "default")
    return True


if __name__ == "__main__":
    evidence()
    negative()
    print("28A evidence and mutation checks passed")
