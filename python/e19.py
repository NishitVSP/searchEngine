"""E19 (E19.md): reinvesting E17's first-stage CPU saving in routing budget, on the 8.8M v1 passage index.

  e19.py table  WORK     per (set, query, budget): B0 ms (this session's timing), judged quality, recall, oracle, hit
  e19.py ratios WORK     E17's r(b) = 0.522 x r_local(b) / r_local(4) from se e17-shard on train2k
  e19.py fit    WORK     policy E (E15's LightGBM family, extended budgets, cost ms x r(b)) and F, on train2k only
  e19.py eval   WORK     configurations A-F on devfull, dl19, dl20
WORK is ~/se-runs/e19 (scripts/e19-prep.sh); the judge file is judge-e19.tsv (E15's exact file plus the new pairs).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e15 as E  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (2, 4, 6, 8, 12, 16, 24)
E15_BUDGETS = (2, 4, 6, 8, 12)
SETS = ("train2k", "devfull", "dl19", "dl20")
JUDGE_FILE = "judge-e19.tsv"
R4_PARTITIONS = 0.522          # E17c: first-stage CPU ratio at budget 4, m = 16, 20 real partitions
WHOLE = {"devfull": 0.37365, "dl19": 0.74182, "dl20": 0.69627}   # E15: the same judge over the whole index
K = 160


def table(work):
    import ir_measures
    from ir_measures import RR, nDCG
    W = Path(work)
    M = Path.home() / "se-data/msmarco"
    logit = {}
    for l in open(W / JUDGE_FILE):
        q, d, z = l.split()
        logit[(q, d)] = float(z)
    out = {}
    for s in SETS:
        qrels = list(ir_measures.read_trec_qrels(str(M / E.QRELS[s])))
        rel = defaultdict(dict)
        for r in qrels:
            rel[r.query_id][r.doc_id] = r.relevance
        dl = s.startswith("dl")
        metric = nDCG @ 10 if dl else RR @ 10
        need = 2 if dl else 1
        queries = dict(l.rstrip("\n").split("\t", 1) for l in open(W / f"{s}.tsv", encoding="utf-8"))
        sc = {json.loads(l)["qid"]: json.loads(l)["scores"] for l in open(W / f"{s}.scores.jsonl")}
        ft, _ = E.R.load(W, s, E.NR)
        stems = {}
        for l in open(W / f"{s}.qt.jsonl", encoding="utf-8"):
            r = json.loads(l)
            stems[r["qid"]] = [x["df"] for x in r["stems"]]
        rows = {}
        for b in BUDGETS:
            reps = sorted(W.glob(f"{s}.b{b}.r*.times"))
            assert len(reps) == 3, (s, b, reps)
            per_rep = [dict((a, float(t)) for a, t in (l.split() for l in open(p))) for p in reps]
            ms = {q: float(np.median([r[q] for r in per_rep if q in r])) for q in per_rep[0]}
            cand = defaultdict(list)
            for l in open(W / f"{s}.b{b}.trec"):
                q, _, d, r, *_ = l.split()
                cand[q].append((int(r), d))
            judged, ideal = [], []
            for q in queries:
                ds = [d for _, d in sorted(cand.get(q, []))][:K]
                order = sorted(range(len(ds)), key=lambda i: (-logit[(q, ds[i])], i))
                judged += [ir_measures.ScoredDoc(q, ds[i], float(len(ds) - k)) for k, i in enumerate(order)]
                ideal += [ir_measures.ScoredDoc(q, d, float(rel[q].get(d, 0)) + 1e-6 * (len(ds) - i)) for i, d in enumerate(ds)]
                nrel = sum(v >= need for v in rel[q].values())
                inpool = sum(rel[q].get(d, 0) >= need for d in ds)
                rows.setdefault(q, {})[b] = {"ms": ms.get(q, 0.0), "hit": int(inpool > 0), "n": len(ds),
                                             "recall": inpool / nrel if nrel else 0.0}
            per = {m.query_id: m.value for m in ir_measures.iter_calc([metric], qrels, judged)}
            orc = {m.query_id: m.value for m in ir_measures.iter_calc([metric], qrels, ideal)}
            for q in queries:
                rows[q][b]["q"] = per.get(q, 0.0)
                rows[q][b]["oracle"] = orc.get(q, 0.0)
        jq = {r.query_id for r in qrels}
        feats = {q: E.features_of(sc[q], *ft[q], queries[q], stems.get(q, [])) for q in queries if q in sc and q in ft}
        out[s] = {"metric": str(metric), "queries": sorted((set(queries) & jq) & set(feats)), "rows": rows, "features": feats}
        qs = out[s]["queries"]
        print(s, len(qs), "queries;", " ".join(f"b{b}: q {np.mean([rows[q][b]['q'] for q in qs]):.4f} "
              f"ms {np.mean([rows[q][b]['ms'] for q in qs]):.3f}" for b in BUDGETS), flush=True)
    (W / "table-e19.json").write_text(json.dumps(out))


def ratios(work):
    W = Path(work)
    loc = {}
    for b in BUDGETS:
        rows = [json.loads(l) for l in open(W / f"e17-b{b}.jsonl")]
        b0 = sum(sum(r["b0_us"]) for r in rows)
        sh = sum(sum(r["sh_us"]) for r in rows)
        ev = sum(r["sh_evaluated"] for r in rows) / max(1, sum(r["b0_evaluated"] for r in rows))
        loc[b] = {"r_local": sh / b0, "b0_ms_per_query": b0 / 1e3 / len(rows) / len(rows[0]["b0_us"]), "evaluated_ratio": ev}
    out = {"r_local": {str(b): v for b, v in loc.items()},
           "r": {str(b): R4_PARTITIONS * loc[b]["r_local"] / loc[4]["r_local"] for b in BUDGETS},
           "note": "r(b) = 0.522 x r_local(b) / r_local(4); r_local from se e17-shard (m = 16, 3 interleaved repetitions) on train2k, "
                   "one 8.8M shard; repairs not included"}
    (W / "ratios.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def load_table(W, s, budgets=BUDGETS):
    T = json.loads((W / "table-e19.json").read_text())[s]
    rows = {q: {int(b): v for b, v in d.items() if int(b) in budgets} for q, d in T["rows"].items()}
    return rows, T["features"], T["queries"]


def fit(work):
    import lightgbm as lgb
    W = Path(work)
    r = {int(b): v for b, v in json.loads((W / "ratios.json").read_text())["r"].items()}
    rows, feats, qs = load_table(W, "train2k")
    rng = np.random.default_rng(1515)                       # E15's split
    perm = list(rng.permutation(qs))
    val = set(perm[: len(qs) // 5])
    tr = [q for q in qs if q not in val]
    va = [q for q in qs if q in val]
    mean = lambda g, f: float(np.mean([f(q) for q in g]))
    base = {n: {"quality": mean(g, lambda q: rows[q][4]["q"]), "ms": mean(g, lambda q: rows[q][4]["ms"])}
            for n, g in (("all", qs), ("train", tr), ("val", va))}
    res = {"budgets": list(BUDGETS), "r": {str(b): r[b] for b in BUDGETS}, "fixed4_b0": base,
           "fixed": {str(b): {"quality": mean(qs, lambda q: rows[q][b]["q"]), "b0_ms": mean(qs, lambda q: rows[q][b]["ms"]),
                              "e17_ms": mean(qs, lambda q: rows[q][b]["ms"] * r[b])} for b in BUDGETS}}
    # F: the largest fixed budget whose train2k cost with E17 meets the allowance (fixed 4's B0 cost)
    ok = [b for b in BUDGETS if res["fixed"][str(b)]["e17_ms"] <= base["all"]["ms"]]
    res["F"] = {"budget": max(ok)}
    # E: E15's LightGBM family over the extended budgets
    X = np.array([E.xrow(feats[q], b) for q in tr for b in BUDGETS], dtype=np.float64)
    yq = np.array([rows[q][b]["q"] for q in tr for b in BUDGETS])
    yc = np.array([rows[q][b]["ms"] for q in tr for b in BUDGETS])
    prm = {"objective": "l2", "learning_rate": 0.05, "num_leaves": 15, "min_data_in_leaf": 40, "verbose": -1, "seed": 15}
    mq = lgb.train(prm, lgb.Dataset(X, yq), 300)
    mc = lgb.train(prm, lgb.Dataset(X, yc), 300)
    mq.save_model(str(W / "policy-e19-quality.lgb"))
    mc.save_model(str(W / "policy-e19-cpu.lgb"))
    rv = np.array([r[b] for b in BUDGETS])
    P = {q: (mq.predict(np.array([E.xrow(feats[q], b) for b in BUDGETS])), mc.predict(np.array([E.xrow(feats[q], b) for b in BUDGETS])))
         for q in va}
    choose = lambda lam: {q: BUDGETS[int(np.argmax(P[q][0] - lam * P[q][1] * rv))] for q in P}
    cost = lambda c: float(np.mean([rows[q][c[q]]["ms"] * r[c[q]] for q in va]))
    cap = base["val"]["ms"]
    lo, hi = 0.0, 1.0
    while cost(choose(hi)) > cap and hi < 1e6:
        hi *= 2
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cost(choose(mid)) > cap else (lo, mid)
    c = choose(hi)
    res["E"] = {"lambda": hi, "params": prm, "trees": 300, "features": list(E.FEATS), "cap_val_ms": cap,
                "val": {"quality": mean(va, lambda q: rows[q][c[q]]["q"]), "e17_ms": cost(c)},
                "val_budgets": {str(b): sum(v == b for v in c.values()) for b in BUDGETS}}
    # train2k oracle under the same allowance (diagnostic only)
    pick = lambda lam: {q: max(BUDGETS, key=lambda b: (rows[q][b]["q"] - lam * rows[q][b]["ms"] * r[b], -b)) for q in qs}
    ocost = lambda c: float(np.mean([rows[q][c[q]]["ms"] * r[c[q]] for q in qs]))
    lo, hi = 0.0, 1.0
    while ocost(pick(hi)) > base["all"]["ms"]:
        hi *= 2
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ocost(pick(mid)) > base["all"]["ms"] else (lo, mid)
    oc = pick(hi)
    res["oracle_train2k"] = {"quality": mean(qs, lambda q: rows[q][oc[q]]["q"]), "e17_ms": ocost(oc)}
    (W / "policies-e19.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def boot_ci(d, seed=7):
    g = np.random.default_rng(seed)
    bs = [d[g.integers(0, len(d), len(d))].mean() for _ in range(10000)]
    return [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]


def evaluate(work):
    import lightgbm as lgb
    W = Path(work)
    P = json.loads((W / "policies-e19.json").read_text())
    r = {int(b): v for b, v in P["r"].items()}
    P15 = json.loads((ROOT / "runs/phase15-e15/policies.json").read_text())
    c_lam = P15["lgb_policies"]["quality"]["lambda"]
    cq = lgb.Booster(model_file=str(ROOT / "runs/phase15-e15/policy-quality.lgb"))
    cc = lgb.Booster(model_file=str(ROOT / "runs/phase15-e15/policy-cpu.lgb"))
    eq = lgb.Booster(model_file=str(W / "policy-e19-quality.lgb"))
    ec = lgb.Booster(model_file=str(W / "policy-e19-cpu.lgb"))
    rv = np.array([r[b] for b in BUDGETS])
    pol_c = lambda f: E15_BUDGETS[int(np.argmax(cq.predict(np.array([E.xrow(f, b) for b in E15_BUDGETS]))
                                                 - c_lam * cc.predict(np.array([E.xrow(f, b) for b in E15_BUDGETS]))))]
    X = lambda f: np.array([E.xrow(f, b) for b in BUDGETS])
    pol_e = lambda f: BUDGETS[int(np.argmax(eq.predict(X(f)) - P["E"]["lambda"] * ec.predict(X(f)) * rv))]
    fb = P["F"]["budget"]
    out = {}
    for s in ("devfull", "dl19", "dl20"):
        rows, feats, qs = load_table(W, s)
        choice = {"A": {q: 4 for q in qs}, "B": {q: 4 for q in qs}, "C": {q: pol_c(feats[q]) for q in qs}}
        choice["D"] = choice["C"]
        choice["E"] = {q: pol_e(feats[q]) for q in qs}
        choice["F"] = {q: fb for q in qs}
        e17 = {"A": False, "B": True, "C": False, "D": True, "E": True, "F": True}
        a_ms = float(np.mean([rows[q][4]["ms"] for q in qs]))
        qa = np.array([rows[q][4]["q"] for q in qs])
        qc = np.array([rows[q][choice["C"][q]]["q"] for q in qs])
        rec = {}
        for n, c in choice.items():
            qq = np.array([rows[q][c[q]]["q"] for q in qs])
            b0 = np.array([rows[q][c[q]]["ms"] for q in qs])
            ms = b0 * np.array([r[c[q]] for q in qs]) if e17[n] else b0
            rec[n] = {"quality": float(qq.mean()), "minus_A": float((qq - qa).mean()), "minus_A_ci95": boot_ci(qq - qa),
                      "minus_C": float((qq - qc).mean()), "minus_C_ci95": boot_ci(qq - qc),
                      "recall160": float(np.mean([rows[q][c[q]]["recall"] for q in qs])),
                      "hit160": float(np.mean([rows[q][c[q]]["hit"] for q in qs])),
                      "oracle": float(np.mean([rows[q][c[q]]["oracle"] for q in qs])),
                      "b0_ms": float(b0.mean()), "first_stage_ms": float(ms.mean()), "cpu_vs_A": float(ms.mean() / a_ms),
                      "p99_ms": float(np.percentile(ms, 99)), "judge_pairs": float(np.mean([rows[q][c[q]]["n"] for q in qs])),
                      "gap_whole_index": WHOLE[s] - float(qq.mean()), "budget_mean": float(np.mean(list(c.values()))),
                      "budgets": {str(b): sum(v == b for v in c.values()) for b in BUDGETS}}
        out[s] = rec
        print(s, len(qs), json.dumps({n: (round(v["quality"], 4), round(v["minus_C"], 4), round(v["cpu_vs_A"], 3),
                                          round(v["budget_mean"], 1)) for n, v in rec.items()}), flush=True)
    pooled = {}
    for n in "ABCDEF":
        num = sum(out[s][n]["first_stage_ms"] * len(load_table(W, s)[2]) for s in out)
        den = sum(out[s]["A"]["first_stage_ms"] * len(load_table(W, s)[2]) for s in out)
        pooled[n] = num / den
    out["pooled_cpu_vs_A"] = pooled
    (ROOT / "runs/phase19-e19").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/phase19-e19/eval.json").write_text(json.dumps(out, indent=1))
    print("pooled CPU vs A", json.dumps({k: round(v, 3) for k, v in pooled.items()}))


if __name__ == "__main__":
    {"table": table, "ratios": ratios, "fit": fit, "eval": evaluate}[sys.argv[1]](*sys.argv[2:])
