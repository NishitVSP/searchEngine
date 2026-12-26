"""26A: collect the laptop measurements (E40 v1 screen, E39 reach / pilot / build proxy, E38 replay panel) and the
runner accounts into runs/phase26a/ (aggregates, ordinal-indexed metric vectors and digests only: no query text, qrels,
page text or token streams). Run in WSL.

  e26a_summary.py laptop OUTDIR
  e26a_summary.py final OUTDIR [E38_RESULTS_DIR] [E40PROD_RESULTS_DIR]
"""
import gzip
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HOME = Path.home()
E40, E39P, E38R = HOME / "se-runs/e40", HOME / "se-runs/e39p", HOME / "e38r"
sys.path.insert(0, str(Path(__file__).resolve().parent))
SETS = ("t2ktrain", "t2kval", "dev", "dl19", "dl20")


def qrels(set_):
    from e40_eval import QRELS
    g = {}
    for l in open(QRELS[set_][0]):
        q, _, d, r = l.split()
        g.setdefault(q, {})[d] = int(r)
    return g


def e40(set_, O):
    m = json.load(open(E40 / f"out/{set_}-merge.json"))
    s = json.load(open(E40 / f"out/{set_}-score.json"))
    L = json.load(gzip.open(E40 / f"out/{set_}-lists.json.gz", "rt"))
    G = qrels(set_)
    dl = set_.startswith("dl")
    rec = {}
    for name, thr in (("known_positive", 1), ("grade_ge_2", 2)) if dl else (("known_positive", 1),):
        for a in ("R", "N", "C", "P", "B", "H"):
            hit = tot = 0
            for q, v in L.items():
                P = {d for d, g in G.get(q, {}).items() if g >= thr}
                if not P:
                    continue
                pool = {str(d) for d in v[a][:160]}
                hit += len(P & pool); tot += len(P)
            rec.setdefault(name, {})[a] = hit / tot if tot else None
    pq = s["per_query"]
    wtl = {f"N-{b}": [sum(x > y for x, y in zip(pq["N"], pq[b])), sum(x == y for x, y in zip(pq["N"], pq[b])),
                      sum(x < y for x, y in zip(pq["N"], pq[b]))] for b in ("R", "C", "P")}
    gap = (s["mrr10"]["N"] - s["mrr10"]["R"]) / (s["mrr10"]["H"] - s["mrr10"]["R"])
    val = E40 / f"judge-{set_}/validate.json"
    out = {"set": set_, "metric": "nDCG@10 (trec linear gains)" if dl else "MRR@10 (grade >= 1)", "queries": s["queries"],
           "means": s["mrr10"], **{k: s[k] for k in ("N-R", "N-C", "N-P", "B-R", "H-R")}, "win_tie_loss": wtl,
           "gap_closed_N": gap, "recall_at_160": rec, "merge": m,
           "judge_validation": json.load(open(val)) if val.exists() else None}
    (O / f"e40-{set_}.json").write_text(json.dumps(out, indent=1))
    (O / f"e40-{set_}-per-query.json").write_text(json.dumps({"order": "qid string order (ordinal)", "per_query": pq}))
    return {k: v for k, v in out.items() if k != "merge"} | {"merge_key": {k: m[k] for k in m if not isinstance(m[k], (list, dict))}}


def replay(O):
    res = {}
    for name in ("panel", "gpu", "guard-46+7", "guard-46+8-lost0"):
        cells = json.load(open(E38R / f"{name}.json"))["cells"]
        (O / f"e38-replay-{name}.json").write_text(json.dumps(cells))
        g = defaultdict(list)
        for c in cells:
            g[c["label"]].append(c)
        res[name] = {lab: {"pass": sum(c["passes"] for c in v), "cells": len(v), "worst_p99_ms": max(c["p99"] for c in v),
                           "worst_judge_p99_ms": max(c["judge_p99"] for c in v), "max_host_util": max(c["max_host_util"] for c in v),
                           "rho_gpu": max(c["rho_gpu"] for c in v)} for lab, v in g.items()}
    gp = defaultdict(list)
    for c in json.load(open(E38R / "gpu.json"))["cells"]:
        gp[(c["label"].split()[0], c["transfer"], c["gpu_factor"], c["billed"])].append(c["passes"])
    res["gpu_min_billed"] = {f"{l} {t}": {str(f): min([b for (ll, tt, ff, b), v in gp.items() if ll == l and tt == t and ff == f and all(v)], default=None)
                                         for f in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2)} for l in ("50", "75", "100") for t in ("full", "none")}
    return res


def e39(O):
    r = json.load(open(E40 / "out/e39-reach.json"))
    p = json.load(open(E39P / "score.json"))
    b = json.load(open(E39P / "build.json"))
    rows = [json.loads(l) for l in open(E39P / "build-rows.jsonl")]
    med_len = st.median(x["len"] for x in rows)
    def dist(v):
        v = sorted(v); return {"p50": v[len(v) // 2], "p95": v[int(.95 * len(v))], "mean": sum(v) / len(v)}
    phases = ("extract_ns", "select_ns", "query_ns", "map_ns", "write_ns")
    bd = {"all": {ph: dist([x[ph] for x in rows]) for ph in phases},
          "short": {ph: dist([x[ph] for x in rows if x["len"] <= med_len]) for ph in phases},
          "long": {ph: dist([x[ph] for x in rows if x["len"] > med_len]) for ph in phases},
          "edges_mean": sum(x["edges"] for x in rows) / len(rows), "median_chars": med_len}
    t1 = b["cpu_1"] / b["pages"] * 1e3
    build = b | {"proxy_shard_pages": 631559, "seed": 39080, "distribution_ns": bd, "cpu_ms_per_page_1": t1,
                 "cpu_ms_per_page_4": b["cpu_4"] / b["pages_4"] * 1e3,
                 "host_months_100B_a1_16core": 27777.78 * t1 / (720 * 16),
                 "note": "631k-page v1 shard proxy; posting lists on a 105M-page shard are ~166x longer, so query time is not transferable"}
    for n, v in (("e39-reach.json", r), ("e39-pilot.json", p), ("e39-build.json", build)):
        (O / n).write_text(json.dumps(v, indent=1))
    return {"reach": {k: r[k] for k in r if k not in ("salted953_b80", "salted953_b8")} | {
        "salted953_b80_median": r["salted953_b80"].get("median") if isinstance(r["salted953_b80"], dict) else None},
        "pilot": p, "build": {k: build[k] for k in ("pages", "pages_per_s_1", "pages_per_s_4", "cpu_ms_per_page_1", "cpu_ms_per_page_4",
                                                     "host_months_100B_a1_16core", "note")}}


def laptop(outdir):
    O = Path(outdir); O.mkdir(parents=True, exist_ok=True)
    S = {"e40_v1": {s: e40(s, O) for s in SETS}, "e39": e39(O), "e38_replay": replay(O)}
    (O / "laptop.json").write_text(json.dumps(S, indent=1))
    print(json.dumps({s: {"means": v["means"], "N-R": v["N-R"]["mean"], "gap": v["gap_closed_N"]} for s, v in S["e40_v1"].items()}, indent=1))


if __name__ == "__main__":
    {"laptop": laptop}[sys.argv[1]](*sys.argv[2:])
