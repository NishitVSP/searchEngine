"""AI-2 prototype: learn which doc-id ranges (topical clusters after graph bisection) hold a
query's results, and compare with statistical routing at equal budgets.

usage:
  router.py queries DATA OUT [--train N]   write OUT/{train,dev,dl19,dl20}.tsv (train: N sampled)
  router.py train OUT [--ranges 64]        fit the learned router; write OUT/<set>.<router>.route
Inputs from `se`:
  OUT/<set>.feat.jsonl         per query: ub (per-range score bound), mass (per-range score mass)
  OUT/<set>.feat.ranges.tsv    qid, rank, range of each doc in the exhaustive top 10
Routers:
  bound  ranges by score upper bound (what anytime ranking does by itself)
  mass   ranges by total score mass of the query's postings (ReDDE/CORI-style statistics)
  ltr    LightGBM LambdaMART over per-range features; label = top-10 docs in the range
"""
import argparse, json, random
from collections import defaultdict
from pathlib import Path

import numpy as np


def write_queries(data: Path, out: Path, n_train: int):
    import ir_datasets
    out.mkdir(parents=True, exist_ok=True)
    qs = [(q.query_id, q.text) for q in ir_datasets.load("msmarco-passage/train").queries_iter()]
    random.Random(7).shuffle(qs)
    with open(out / "train.tsv", "w", encoding="utf-8") as f:
        for qid, text in qs[:n_train]:
            f.write(f"{qid}\t{' '.join(text.split())}\n")
    for s in ("dev", "dl19", "dl20"):
        (out / f"{s}.tsv").write_text((data / "msmarco" / f"{s}.tsv").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"wrote {min(n_train, len(qs))} training queries")


def load(out: Path, s: str, nr: int):
    feats = {}
    for line in open(out / f"{s}.feat.jsonl"):
        r = json.loads(line)
        if r["ub"]:
            feats[r["qid"]] = (np.array(r["ub"], float), np.array(r["mass"], float))
    labels = defaultdict(lambda: np.zeros(nr))
    p = out / f"{s}.feat.ranges.tsv"
    if p.exists():
        for line in open(p):
            qid, rank, rng = line.split()
            if int(rank) <= 10:
                labels[qid][int(rng)] += 1
    return feats, labels


def features(ub, mass):
    """Per-range feature rows for one query (no query text: only index statistics)."""
    nr = len(ub)
    rank = lambda v: np.argsort(np.argsort(-v)) / nr
    ubn = ub / max(ub.max(), 1)
    mn = mass / max(mass.sum(), 1)
    return np.column_stack([
        ubn, rank(ub), mn, rank(mass), np.log1p(mass), np.log1p(ub),
        (ub == ub.max()).astype(float), np.full(nr, ub.max()), np.full(nr, np.log1p(mass.sum())),
        np.full(nr, (ubn > 0.9).sum()), mn * nr,
    ])


def train(out: Path, nr: int):
    import lightgbm as lgb
    tf, tl = load(out, "train", nr)
    qids = [q for q in tf if q in tl and tl[q].sum() > 0]
    X = np.vstack([features(*tf[q]).astype(np.float32) for q in qids])
    y = np.concatenate([tl[q] for q in qids])
    groups = [nr] * len(qids)
    cut = int(len(qids) * 0.9)  # last 10% of training queries for early stopping
    ds = lgb.Dataset(X[: cut * nr], y[: cut * nr], group=groups[:cut])
    vs = lgb.Dataset(X[cut * nr:], y[cut * nr:], group=groups[cut:])
    params = {"objective": "lambdarank", "metric": "ndcg", "ndcg_eval_at": [4, 8, 16], "learning_rate": 0.05,
              "num_leaves": 63, "min_data_in_leaf": 50, "label_gain": list(range(11)), "verbose": -1}
    model = lgb.train(params, ds, 400, valid_sets=[vs], callbacks=[lgb.early_stopping(30, verbose=False)])
    model.save_model(str(out / "router.lgb"))
    print(f"trained on {cut} queries, {model.best_iteration} trees")
    write_routes(out, nr, model)


def write_routes(out: Path, nr: int, model=None):
    """Routes for the test sets whose features exist, from the given model or OUT/router.lgb."""
    if model is None:
        import lightgbm as lgb
        model = lgb.Booster(model_file=str(out / "router.lgb"))
    sets = sorted({f.name[: -len(".feat.jsonl")] for f in out.glob("*.feat.jsonl")} - {"train"})
    for s in sets:
        f, _ = load(out, s, nr)
        routes = {"bound": {}, "mass": {}, "ltr": {}}
        for q, (ub, mass) in f.items():
            routes["bound"][q] = np.lexsort((np.arange(nr), -ub))
            routes["mass"][q] = np.lexsort((np.arange(nr), -mass))
            routes["ltr"][q] = np.argsort(-model.predict(features(ub, mass), num_iteration=model.best_iteration or None), kind="stable")
        for name, r in routes.items():
            with open(out / f"{s}.{name}.route", "w") as fo:
                for q, order in r.items():
                    fo.write(f"{q}\t{','.join(map(str, order))}\n")


FRACTIONS = (1 / 256, 1 / 128, 1 / 64, 1 / 32, 1 / 16, 1 / 8, 3 / 16, 1 / 4, 3 / 8, 1 / 2, 5 / 8, 3 / 4, 7 / 8)


def recall(out: Path, nr: int, budgets=None):
    """Share of the exhaustive top 10 inside the first b ranges of each route (no search needed).
    Default budgets: the fractions of all ranges in FRACTIONS that give at least one range."""
    budgets = budgets or sorted({round(f * nr) for f in FRACTIONS if f * nr >= 1})
    res = {}
    for s in ("dev", "dl19", "dl20"):
        if not (out / f"{s}.feat.ranges.tsv").exists():
            continue
        _, lab = load(out, s, nr)
        for name in ("bound", "mass", "ltr"):
            p = out / f"{s}.{name}.route"
            if not p.exists():
                continue
            rec = {b: [] for b in budgets}
            for line in open(p):
                q, rs = line.rstrip("\n").split("\t")
                if q not in lab or lab[q].sum() == 0:
                    continue
                order = [int(x) for x in rs.split(",")]
                for b in budgets:
                    rec[b].append(lab[q][order[:b]].sum() / lab[q].sum())
            res[f"{s}.{name}"] = {b: float(np.mean(v)) for b, v in rec.items() if v}
    (out / "route_recall.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, " ".join(f"b{b}={x:.3f}" for b, x in v.items()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["queries", "train", "predict", "recall"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--train", type=int, default=100_000)
    ap.add_argument("--ranges", type=int, default=64)
    a = ap.parse_args()
    if a.step == "queries":
        write_queries(Path(a.args[0]), Path(a.args[1]), a.train)
    elif a.step == "train":
        train(Path(a.args[0]), a.ranges)
        recall(Path(a.args[0]), a.ranges)
    elif a.step == "predict":  # routes from an existing OUT/router.lgb
        write_routes(Path(a.args[0]), a.ranges)
    else:
        recall(Path(a.args[0]), a.ranges)
