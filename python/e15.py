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
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import router as R  # noqa: E402

NR, BUDGETS, K = 64, (2, 4, 6, 8, 12), 160
SETS = ("train2k", "dev1k", "dl19", "dl20")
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


def write_scores(W, s, scores):
    with open(W / f"{s}.scores.jsonl", "w") as fo, open(W / f"{s}.route", "w") as fr:
        for q, sc in scores.items():
            fo.write(json.dumps({"qid": q, "scores": [float(x) for x in sc]}) + "\n")
            fr.write(f"{q}\t{','.join(map(str, np.argsort(-np.asarray(sc), kind='stable')))}\n")


def judge(work, config):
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
    done = set()
    if (W / "judge.tsv").exists():
        done = {tuple(l.split()[:2]) for l in open(W / "judge.tsv")}
    reqs = []
    for s in SETS:
        queries = dict(l.rstrip("\n").split("\t", 1) for l in open(W / f"{s}.tsv", encoding="utf-8"))
        cand = defaultdict(list)
        for b in BUDGETS:
            for l in open(W / f"{s}.b{b}.trec"):
                q, _, d, *_ = l.split()
                if d not in cand[q] and (q, d) not in done:
                    cand[q].append(d)
        for q, ds in cand.items():
            t = queries[q]
            qidf = {st: e13.bm25_idf(df.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
            enc = tok([store.get(d).text[:12000] for d in ds], add_special_tokens=False)["input_ids"]
            docs = []
            for x in enc:
                x = x[:240]
                docs.append(list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, sep)[0]) if len(x) > 192 else x)
            qi = tok(t, add_special_tokens=False)["input_ids"][:29]
            for i in range(0, len(ds), 160):
                reqs.append(e16.Req({"set": s, "qid": q, "q": qi, "keys": ds[i:i + 160], "docs": docs[i:i + 160]}))
        print(s, "requests so far", len(reqs), flush=True)
    j = e16.Judge(config, e16.models_for([config]))
    with open(W / "judge.tsv", "a") as f:
        for n, r in enumerate(reqs):
            for d, z in zip(r.keys, j.score(r)):
                f.write(f"{r.qid} {d} {float(z):.6f}\n")
            if n % 500 == 0:
                print("judged", n, "of", len(reqs), flush=True)


def qrels_of(path):
    q = defaultdict(dict)
    for l in open(path):
        a, _, d, r = l.split()
        q[a][d] = int(r)
    return q


def mrr10(order, rel):
    for i, d in enumerate(order[:10]):
        if rel.get(d, 0) >= 1:
            return 1.0 / (i + 1)
    return 0.0


def ndcg10(order, rel):
    dcg = sum((2 ** rel.get(d, 0) - 1) / math.log2(i + 2) for i, d in enumerate(order[:10]))
    ideal = sorted(rel.values(), reverse=True)[:10]
    idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


if __name__ == "__main__":
    {"oof": oof, "judge": judge}[sys.argv[1]](*sys.argv[2:])
