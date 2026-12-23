"""E15 (E15.md): adaptive routing budgets on the 8.8M v1 passage index.

  e15.py oof   WORK                 5-fold out-of-fold router scores for train2k (router.py's protocol per fold);
                                    frozen-router scores for dev1k, dl19, dl20. Writes WORK/<set>.scores.jsonl, <set>.route
  e15.py judge WORK CONFIG          MiniLM scores (E16 judge CONFIG) for every (query, passage) in any budget's top 160,
                                    E13g inputs; writes WORK/judge.tsv (qid docid logit)
  e15.py table WORK                 per (set, query, budget): CPU ms, hit@160, MRR@10 / nDCG@10 after judging; features
  e15.py fit   WORK                 oracle, transparent policy, LightGBM policy (if needed), efficiency frontier, on train2k
  e15.py eval  WORK                 the frozen policies on dev1k, dl19, dl20
"""
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import router as R  # noqa: E402

NR, BUDGETS, K = 64, (2, 4, 6, 8, 12), 160
JUDGE_BUDGETS = tuple(int(x) for x in os.environ.get("E15_JUDGE_BUDGETS", "2,4,6,8,12").split(","))
SETS = tuple(os.environ.get("E15_SETS", "train2k,dev1k,dl19,dl20").split(","))
JUDGE_FILE = os.environ.get("E15_JUDGE_FILE", "judge.tsv")        # judge.tsv: compile config; judge-exact.tsv: graphs (= base)
SUFFIX = os.environ.get("E15_SUFFIX", "")                          # table / eval outputs for another judge file
FOLDS = 5


def oof(work):
    import lightgbm as lgb
    W = Path(work)
    f, lab = R.load(W, "train2k", NR)
    qids = sorted(q for q in f if q in lab and lab[q].sum() > 0)
    rng = np.random.default_rng(15)
    fold = {q: i % FOLDS for i, q in enumerate(rng.permutation(qids))}
    params = {"objective": "lambdarank", "metric": "ndcg", "ndcg_eval_at": [4, 8, 16], "learning_rate": 0.05,
              "num_leaves": 63, "min_data_in_leaf": 50, "label_gain": list(range(11)), "verbose": -1}
    scores = {}
    for k in range(FOLDS):
        tr = [q for q in qids if fold[q] != k]
        cut = int(len(tr) * 0.9)
        X = np.vstack([R.features(*f[q]).astype(np.float32) for q in tr])
        y = np.concatenate([lab[q] for q in tr])
        ds = lgb.Dataset(X[:cut * NR], y[:cut * NR], group=[NR] * cut)
        vs = lgb.Dataset(X[cut * NR:], y[cut * NR:], group=[NR] * (len(tr) - cut))
        m = lgb.train(params, ds, 400, valid_sets=[vs], callbacks=[lgb.early_stopping(30, verbose=False)])
        for q in f:
            if fold.get(q, -1) == k or (q not in fold and k == 0):
                scores[q] = m.predict(R.features(*f[q]), num_iteration=m.best_iteration or None)
        print("fold", k, "trees", m.best_iteration, flush=True)
    write_scores(W, "train2k", scores)
    frozen = lgb.Booster(model_file=str(W / "router.lgb"))
    for s in SETS[1:]:
        fs, _ = R.load(W, s, NR)
        write_scores(W, s, {q: frozen.predict(R.features(*v)) for q, v in fs.items()})


def frozen(work, s):
    """Frozen-router scores and routes for one more set (its features must exist)."""
    import lightgbm as lgb
    W = Path(work)
    m = lgb.Booster(model_file=str(W / "router.lgb"))
    fs, _ = R.load(W, s, NR)
    write_scores(W, s, {q: m.predict(R.features(*v)) for q, v in fs.items()})


def write_scores(W, s, scores):
    with open(W / f"{s}.scores.jsonl", "w") as fo, open(W / f"{s}.route", "w") as fr:
        for q, sc in scores.items():
            fo.write(json.dumps({"qid": q, "scores": [float(x) for x in sc]}) + "\n")
            fr.write(f"{q}\t{','.join(map(str, np.argsort(-np.asarray(sc), kind='stable')))}\n")


def judge(work, config):
    """Judges every not-yet-judged (query, passage) of the sets' runs, streaming blocks of queries (bounded memory)."""
    import ir_datasets
    import e13
    import e16
    from e10_models import JUDGE, JUDGE_REV
    from transformers import AutoTokenizer
    W = Path(work)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    sep = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    N = 8_841_823
    df = {}
    for s in SETS:
        for l in open(W / f"{s}.qt.jsonl", encoding="utf-8"):
            for st in json.loads(l)["stems"]:
                df[st["stem"]] = st["df"]
    store = ir_datasets.load("msmarco-passage").docs_store()
    out = W / JUDGE_FILE
    done = set()
    if out.exists():
        done = {tuple(l.split()[:2]) for l in open(out)}
    j = e16.Judge(config, e16.models_for([config]))
    for s in SETS:
        queries = dict(l.rstrip("\n").split("\t", 1) for l in open(W / f"{s}.tsv", encoding="utf-8"))
        cand = defaultdict(list)
        for b in JUDGE_BUDGETS:
            if not (W / f"{s}.b{b}.trec").exists():
                continue
            for l in open(W / f"{s}.b{b}.trec"):
                q, _, d, *_ = l.split()
                if (q, d) not in done and d not in cand[q]:
                    cand[q].append(d)
        qs = [q for q, ds in cand.items() if ds]
        n = 0
        with open(out, "a") as f:
            for i in range(0, len(qs), 200):
                block = qs[i:i + 200]
                for q in block:
                    ds, t = cand[q], queries[q]
                    qidf = {st: e13.bm25_idf(df.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
                    enc = tok([store.get(d).text[:12000] for d in ds], add_special_tokens=False)["input_ids"]
                    docs = []
                    for x in enc:
                        x = x[:240]
                        docs.append(list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, sep)[0]) if len(x) > 192 else x)
                    qi = tok(t, add_special_tokens=False)["input_ids"][:29]
                    for k in range(0, len(ds), 160):
                        r = e16.Req({"set": s, "qid": q, "q": qi, "keys": ds[k:k + 160], "docs": docs[k:k + 160]})
                        for d, z in zip(r.keys, j.score(r)):
                            f.write(f"{q} {d} {float(z):.6f}\n")
                            done.add((q, d))
                n += len(block)
                print(s, "judged queries", n, "of", len(qs), flush=True)
                if n >= int(os.environ.get("E15_MAX_QUERIES") or 10 ** 9):   # unset: no limit (the old default "0" stopped after every block)
                    print("stopping after", n, "queries (E15_MAX_QUERIES); run again to continue", flush=True)
                    return


QRELS = {"train2k": "train2k.qrels", "dev1k": "dev.qrels", "devfull": "dev.qrels", "dl19": "dl19.qrels", "dl20": "dl20.qrels"}


def softmax(x):
    e = np.exp(np.asarray(x) - np.max(x))
    return e / e.sum()


def features_of(scores, ub, mass, qtext, stems, n_docs=8_841_823):
    p = np.sort(softmax(scores))[::-1]
    sc = np.sort(np.asarray(scores))[::-1]
    ent = float(-(p * np.log(p + 1e-12)).sum() / math.log(len(p)))
    order_r = np.argsort(-np.asarray(scores), kind="stable")[:4]
    order_b = np.argsort(-np.asarray(ub), kind="stable")[:4]
    mt = np.asarray(mass)
    idf = [math.log(1 + (n_docs - d + 0.5) / (d + 0.5)) for d in stems] or [0.0]
    return {"c1": float(p[0]), "c2": float(p[:2].sum()), "c4": float(p[:4].sum()), "c8": float(p[:8].sum()),
            "gap12": float(sc[0] - sc[1]), "gap45": float(sc[3] - sc[4]), "max": float(sc[0]), "entropy": ent,
            "qlen": len(qtext.split()), "idf_sum": float(sum(idf)), "idf_max": float(max(idf)),
            "rare_terms": int(sum(d < 1000 for d in stems)), "mass_top4": float(np.sort(mt)[::-1][:4].sum() / max(mt.sum(), 1e-9)),
            "route_bound_overlap4": len(set(order_r) & set(order_b)) / 4}


def table(work):
    """Per (set, query, budget): CPU ms, hit@160 and the judged metric; per query: pre-search features."""
    import ir_measures
    from ir_measures import nDCG, RR
    W = Path(work)
    M = Path.home() / "se-data/msmarco"
    logit = {}
    for l in open(W / JUDGE_FILE):
        q, d, z = l.split()
        logit[(q, d)] = float(z)
    out = {}
    for s in SETS:
        qrels = list(ir_measures.read_trec_qrels(str(M / QRELS[s])))
        rel = defaultdict(dict)
        for r in qrels:
            rel[r.query_id][r.doc_id] = r.relevance
        metric = nDCG @ 10 if s.startswith("dl") else RR @ 10
        hit_rel = 2 if s.startswith("dl") else 1
        queries = dict(l.rstrip("\n").split("\t", 1) for l in open(W / f"{s}.tsv", encoding="utf-8"))
        sc = {json.loads(l)["qid"]: json.loads(l)["scores"] for l in open(W / f"{s}.scores.jsonl")}
        ft, _ = R.load(W, s, NR)
        stems = {}
        for l in open(W / f"{s}.qt.jsonl", encoding="utf-8"):
            r = json.loads(l)
            stems[r["qid"]] = [x["df"] for x in r["stems"]]
        rows = {}
        for b in BUDGETS:
            reps = sorted(W.glob(f"{s}.b{b}.r*.times")) or [W / f"{s}.b{b}.times"]   # interleaved repetitions: per-query median
            per_rep = [dict((a, float(t)) for a, t in (l.split() for l in open(p))) for p in reps]
            ms = {q: float(np.median([r[q] for r in per_rep if q in r])) for q in per_rep[0]}
            cand = defaultdict(list)
            for l in open(W / f"{s}.b{b}.trec"):
                q, _, d, r, *_ = l.split()
                cand[q].append((int(r), d))
            lines = []
            for q in queries:
                ds = [d for _, d in sorted(cand.get(q, []))][:K]
                order = sorted(range(len(ds)), key=lambda i: (-logit[(q, ds[i])], i))
                lines += [ir_measures.ScoredDoc(q, ds[i], float(len(ds) - k)) for k, i in enumerate(order)]
                rows.setdefault(q, {})[b] = {"ms": ms.get(q, 0.0), "hit": int(any(rel[q].get(d, 0) >= hit_rel for d in ds)), "n": len(ds)}
            per = {m.query_id: m.value for m in ir_measures.iter_calc([metric], qrels, lines)}
            for q in queries:
                rows[q][b]["q"] = per.get(q, 0.0)
        judged = {q for q in queries if q in {r.query_id for r in qrels}}
        feats = {q: features_of(sc[q], *ft[q], queries[q], stems.get(q, [])) for q in queries if q in sc and q in ft}
        out[s] = {"metric": str(metric), "queries": sorted(judged & set(feats)), "rows": rows, "features": feats}
        print(s, len(out[s]["queries"]), "queries;", " ".join(f"b{b}: q {np.mean([rows[q][b]['q'] for q in out[s]['queries']]):.4f} "
              f"ms {np.mean([rows[q][b]['ms'] for q in out[s]['queries']]):.2f}" for b in BUDGETS), flush=True)
    (W / f"table{SUFFIX}.json").write_text(json.dumps(out))


def apply(policy, feats, rows, qs):
    b = {q: policy(feats[q]) for q in qs}
    return b, float(np.mean([rows[q][b[q]]["q"] for q in qs])), float(np.mean([rows[q][b[q]]["ms"] for q in qs]))


def threshold_policy(t):
    lo, hi, vlo = t
    return lambda f: 2 if f["c4"] >= hi else (4 if f["c4"] >= lo else (8 if f["c4"] >= vlo else 12))


def fit_thresholds(feats, rows, qs, cpu_cap):
    """Grid over quantiles of c4: the (vlo <= lo <= hi) thresholds with the best mean quality under the CPU cap."""
    c4 = np.array([feats[q]["c4"] for q in qs])
    grid = sorted(set(np.quantile(c4, np.linspace(0, 1, 21)).tolist() + [-1.0, 2.0]))
    best = None
    for hi in grid:
        for lo in [g for g in grid if g <= hi]:
            for vlo in [g for g in grid if g <= lo]:
                _, qv, cv = apply(threshold_policy((lo, hi, vlo)), feats, rows, qs)
                if cv <= cpu_cap and (best is None or qv > best[1] + 1e-12):
                    best = ((lo, hi, vlo), qv, cv)
    return best


def oracle(rows, qs, cpu_cap):
    """Lagrangian solution of the multiple-choice knapsack: per query argmax q - lam * ms, smallest lam meeting the cap."""
    lo, hi = 0.0, 1.0
    pick = lambda lam: {q: max(BUDGETS, key=lambda b: (rows[q][b]["q"] - lam * rows[q][b]["ms"], -b)) for q in qs}
    cost = lambda c: float(np.mean([rows[q][c[q]]["ms"] for q in qs]))
    while cost(pick(hi)) > cpu_cap:
        hi *= 2
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cost(pick(mid)) > cpu_cap else (lo, mid)
    c = pick(hi)
    return {"quality": float(np.mean([rows[q][c[q]]["q"] for q in qs])), "ms": cost(c), "lambda": hi,
            "budgets": {str(b): sum(v == b for v in c.values()) for b in BUDGETS}}


FEATS = ("c1", "c2", "c4", "c8", "gap12", "gap45", "max", "entropy", "qlen", "idf_sum", "idf_max", "rare_terms", "mass_top4",
         "route_bound_overlap4")


def xrow(f, b):
    return [f[k] for k in FEATS] + [b]


def fit_lgb(W, feats, rows, tr, va, base):
    """LightGBM policy (E15.md step 3): models of quality(q, b) and CPU(q, b) on the train split; per query the b with the
    largest predicted quality - lam x predicted CPU; lam set on the validation split for each CPU target."""
    import lightgbm as lgb
    X = np.array([xrow(feats[q], b) for q in tr for b in BUDGETS], dtype=np.float64)
    yq = np.array([rows[q][b]["q"] for q in tr for b in BUDGETS]); yc = np.array([rows[q][b]["ms"] for q in tr for b in BUDGETS])
    prm = {"objective": "l2", "learning_rate": 0.05, "num_leaves": 15, "min_data_in_leaf": 40, "verbose": -1, "seed": 15}
    mq = lgb.train(prm, lgb.Dataset(X, yq), 300)
    mc = lgb.train(prm, lgb.Dataset(X, yc), 300)
    mq.save_model(str(W / "policy-quality.lgb")); mc.save_model(str(W / "policy-cpu.lgb"))
    out = {"features": list(FEATS), "params": prm, "trees": 300}
    pred = lambda qs: {q: (mq.predict(np.array([xrow(feats[q], b) for b in BUDGETS])), mc.predict(np.array([xrow(feats[q], b) for b in BUDGETS]))) for q in qs}
    pv = pred(va)
    choose = lambda P, lam: {q: BUDGETS[int(np.argmax(P[q][0] - lam * P[q][1]))] for q in P}
    for name, frac in (("quality", 1.0), ("eff100", 1.0), ("eff90", 0.90), ("eff80", 0.80)):
        cap = base["val"]["ms"] * frac
        lo, hi = 0.0, 1.0
        cost = lambda c: float(np.mean([rows[q][c[q]]["ms"] for q in va]))
        while cost(choose(pv, hi)) > cap and hi < 1e6:
            hi *= 2
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if cost(choose(pv, mid)) > cap else (lo, mid)
        c = choose(pv, hi)
        out[name] = {"lambda": hi, "cpu_target_frac": frac, "val": {"quality": float(np.mean([rows[q][c[q]]["q"] for q in va])), "ms": cost(c)},
                     "val_budgets": {str(b): sum(v == b for v in c.values()) for b in BUDGETS}}
    return out


def fit(work):
    W = Path(work)
    T = json.loads((W / "table.json").read_text())["train2k"]
    rows, feats = {q: {int(b): v for b, v in d.items()} for q, d in T["rows"].items()}, T["features"]
    qs = T["queries"]
    rng = np.random.default_rng(1515)
    perm = list(rng.permutation(qs))
    val = set(perm[: len(qs) // 5]); tr = [q for q in qs if q not in val]; va = [q for q in qs if q in val]
    base = {s: {"quality": float(np.mean([rows[q][4]["q"] for q in g])), "ms": float(np.mean([rows[q][4]["ms"] for q in g]))}
            for s, g in (("all", qs), ("train", tr), ("val", va))}
    res = {"fixed4": base, "fixed": {str(b): {"quality": float(np.mean([rows[q][b]["q"] for q in qs])), "ms": float(np.mean([rows[q][b]["ms"] for q in qs]))} for b in BUDGETS},
           "oracle": oracle(rows, qs, base["all"]["ms"])}
    pol = {}
    for name, frac in (("quality", 1.0), ("eff100", 1.0), ("eff90", 0.90), ("eff80", 0.80)):
        cap = base["train"]["ms"] * frac
        t, qv, cv = fit_thresholds(feats, rows, tr, cap)
        _, qva, cva = apply(threshold_policy(t), feats, rows, va)
        pol[name] = {"thresholds_c4": list(t), "cpu_target_frac": frac, "train": {"quality": qv, "ms": cv}, "val": {"quality": qva, "ms": cva}}
    res["threshold_policies"] = pol
    gain_or = res["oracle"]["quality"] - base["all"]["quality"]
    gain_th = pol["quality"]["val"]["quality"] - base["val"]["quality"]
    res["oracle_gain"], res["threshold_gain_val"] = gain_or, gain_th
    res["learned_policy_needed"] = bool(gain_or >= 0.005 and gain_th < gain_or / 2)
    if res["learned_policy_needed"]:
        res["lgb_policies"] = fit_lgb(W, feats, rows, tr, va, base)
    (W / "policies.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def full_index(work):
    """The same judge over the whole index (all 64 ranges): the own-ranker reference for the remaining gap."""
    import ir_measures
    from ir_measures import nDCG, RR
    W = Path(work); M = Path.home() / "se-data/msmarco"
    logit = {}
    for l in open(W / JUDGE_FILE):
        q, d, z = l.split(); logit[(q, d)] = float(z)
    out = {}
    for s in [x for x in SETS if x != "train2k"]:
        qrels = list(ir_measures.read_trec_qrels(str(M / QRELS[s])))
        metric = nDCG @ 10 if s.startswith("dl") else RR @ 10
        by = defaultdict(list)
        for l in open(W / f"{s}.b64.trec"):
            q, _, d, r, *_ = l.split(); by[q].append((int(r), d))
        lines = []
        for q, v in by.items():
            ds = [d for _, d in sorted(v)][:K]
            o = sorted(range(len(ds)), key=lambda i: (-logit[(q, ds[i])], i))
            lines += [ir_measures.ScoredDoc(q, ds[i], float(len(ds) - k)) for k, i in enumerate(o)]
        qrels = [r for r in qrels if r.query_id in by]      # dev.qrels covers all dev queries: keep dev1k's
        out[s] = ir_measures.calc_aggregate([metric], qrels, lines)[metric]
    (W / f"full{SUFFIX}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


def evaluate(work):
    W = Path(work)
    T = json.loads((W / f"table{SUFFIX}.json").read_text())
    P = json.loads((W / "policies.json").read_text())
    out = {}
    for s in [x for x in SETS if x != "train2k"]:
        rows, feats, qs = {q: {int(b): v for b, v in d.items()} for q, d in T[s]["rows"].items()}, T[s]["features"], T[s]["queries"]
        q4 = np.array([rows[q][4]["q"] for q in qs]); c4 = np.array([rows[q][4]["ms"] for q in qs])
        rec = {"fixed4": {"quality": float(q4.mean()), "ms": float(c4.mean()), "p99_ms": float(np.percentile(c4, 99))}}
        for b in BUDGETS:
            rec[f"fixed{b}"] = {"quality": float(np.mean([rows[q][b]["q"] for q in qs])), "ms": float(np.mean([rows[q][b]["ms"] for q in qs]))}
        pols = [(f"threshold-{n}", threshold_policy(p["thresholds_c4"])) for n, p in P["threshold_policies"].items()]
        if "lgb_policies" in P:
            import lightgbm as lgb
            mq = lgb.Booster(model_file=str(W / "policy-quality.lgb")); mc = lgb.Booster(model_file=str(W / "policy-cpu.lgb"))
            for n in ("quality", "eff90", "eff80"):
                lam = P["lgb_policies"][n]["lambda"]
                def pol(f, lam=lam):
                    X = np.array([xrow(f, b) for b in BUDGETS])
                    return BUDGETS[int(np.argmax(mq.predict(X) - lam * mc.predict(X)))]
                pols.append((f"lgb-{n}", pol))
        for name, policy in pols:
            b, qv, cv = apply(policy, feats, rows, qs)
            qq = np.array([rows[q][b[q]]["q"] for q in qs]); cc = np.array([rows[q][b[q]]["ms"] for q in qs])
            d = qq - q4
            boot = np.random.default_rng(7)
            bs = [d[boot.integers(0, len(d), len(d))].mean() for _ in range(10000)]
            hits = sum(rows[q][b[q]]["hit"] for q in qs); hits4 = sum(rows[q][4]["hit"] for q in qs)
            rec[name] = {"quality": qv, "delta": float(d.mean()), "ci95": [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
                         "ms": cv, "cpu_ratio": cv / float(c4.mean()), "p99_ms": float(np.percentile(cc, 99)),
                         "budget_mean": float(np.mean(list(b.values()))), "budget_median": float(np.median(list(b.values()))),
                         "budget_p95": float(np.percentile(list(b.values()), 95)),
                         "budgets": {str(x): sum(v == x for v in b.values()) for x in BUDGETS},
                         "hit_queries": hits, "hit_queries_fixed4": hits4,
                         "recovered": sum(rows[q][b[q]]["hit"] > rows[q][4]["hit"] for q in qs),
                         "lost": sum(rows[q][b[q]]["hit"] < rows[q][4]["hit"] for q in qs)}
        out[s] = rec
        print(s, json.dumps({k: (round(v["quality"], 4), round(v.get("delta", 0), 4), round(v["ms"], 3)) for k, v in rec.items()}), flush=True)
    (W / f"eval{SUFFIX}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"oof": oof, "frozen": frozen, "judge": judge, "table": table, "fit": fit, "eval": evaluate, "full": full_index}[sys.argv[1]](*sys.argv[2:])
