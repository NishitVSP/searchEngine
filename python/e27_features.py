"""E27 (24F §6): the 22 cheap selector features and the frozen LightGBM fit. Reference code from the 24F directive,
unchanged."""
from collections import Counter, defaultdict
from math import log, log1p

def features(q, docs, bm):
    """q and docs are unpadded token lists, docs in pool order, bm positive."""
    if len(docs) != len(bm) or len(docs) > 320:
        raise ValueError("bad pool")
    if not docs:
        return []
    # BERT uncased special ids, remove only for matching. Keep evidence
    # positions intact. Retain repetitions when defining adjacent pairs.
    q = [x for x in q if x not in {0,100,101,102,103}]
    uq, pairs = set(q), set(zip(q, q[1:]))
    sizes = max(1, len(uq))
    n = len(docs)
    df = Counter(x for d in docs for x in set(d) & uq)
    w = {x: 1.0 + log((n + 1.0)/(1 + df[x])) for x in uq}
    total = sum(w[x] for x in sorted(uq)) or 1.0
    scale = max(bm[0], 1e-12)
    freq = Counter(bm)
    out = []
    for ix, (d, score) in enumerate(zip(docs, bm)):
        hit = [(pos,x) for pos,x in enumerate(d) if x in uq]
        c = Counter(x for _,x in hit)
        xs = sorted(c)
        first = hit[0][0] if hit else 193
        # Tightest window covering all distinct matched pieces.
        left = 0
        span = 193
        live = defaultdict(int)
        for pos,x in hit:
            live[x] += 1
            while len(live) == len(c):
                start,z = hit[left]
                span = min(span, pos-start+1)
                live[z] -= 1
                if live[z] == 0:
                    del live[z]
                left += 1
        adj = len({(x,y) for x,y in zip(d,d[1:]) if (x,y) in pairs})
        prev = bm[max(0, ix-1)]
        nxt = bm[min(n-1, ix+1)]
        out.append([
            (ix+1)/320, log1p(ix+1), n/320, len(q)/32, len(uq)/32,
            score/scale, (prev-score)/scale, (score-nxt)/scale,
            freq[score]/n, (score-bm[min(159,n-1)])/scale,
            len(d)/192, len(xs)/sizes, len(hit)/max(1,len(d)),
            sum(w[x] for x in xs)/total,
            sum(w[x]*min(3,c[x]) for x in xs)/(3*total),
            max((w[x] for x in xs), default=0.0)/total,
            len(set(d[:32]) & uq)/sizes, len(set(d[96:]) & uq)/sizes,
            first/193, span/193, len(xs)/span, adj/max(1,len(pairs)),
        ])
    return out

def fit(groups):
    import numpy as np
    import lightgbm as lgb
    # groups is a list of (optional_features, coefficients) in fixed qid order
    kept = [(x, y) for x, y in groups if len(y) > 80]
    if not kept:
        raise ValueError("no trainable queries")
    X = np.vstack([np.asarray(x, dtype=np.float32) for x,y in kept])
    y = np.concatenate([np.asarray(z, dtype=np.float64) for x,z in kept])
    wt = np.concatenate([np.full(len(z), 1/len(z)) for x,z in kept])
    assert X.shape == (len(y), 22) and np.isfinite(X).all()
    assert np.isfinite(y).all()
    params = dict(objective="regression_l2", learning_rate=0.06,
                  num_leaves=15, max_depth=5, min_data_in_leaf=192,
                  max_bin=127, lambda_l2=5.0, feature_fraction=1.0,
                  bagging_fraction=1.0, bagging_freq=0, seed=271006,
                  num_threads=4, deterministic=True, force_col_wise=True,
                  verbosity=-1)
    data = lgb.Dataset(X, label=100*y, weight=wt/wt.mean())
    return lgb.train(params, data, num_boost_round=96)
