"""E27 Gates B and C (24F §3B-C, §§4-7), registered in round 25A.1 before they run.

  e27_bc.py pools ROOT SET            P (make_pool of H and the shallow packets), X and H per query, BM25 keys, provenance
  e27_bc.py pairs ROOT OUT SET...     the judge's pairs (P and X rows), df.json and query files (e26_matrix.pairs)
  e27_bc.py judge OUT TEXTS           MiniLM-L6 fbf9045 fp32 on CUDA, the 24E v1 input assembly (e19v2.judge, copied
                                      row for row), logits and the exact input token ids per pair (kept local)
  e27_bc.py invariance OUT ROOT SET   24F §9.1: >= 300 pairs and 100 complete lists rescored as direct batches (H160 and
                                      the first 128): max |logit delta| <= 1e-4 and zero top-ten order changes
  e27_bc.py gate_b ROOT OUT SET QRELS Gate B on the 1,600 (oracles 1 and 2, B1)
  e27_bc.py gate_c ROOT OUT TRAIN VAL TRAIN_QRELS VAL_QRELS OUT.json
                                      fit Credit and the §7 controls on the 1,600, evaluate once on the 400 (B2, B3, C*)
Relevance: binary (grade > 0) MS MARCO train qrels. MRR@10: the judge order of the admitted rows, ties by P position.
Bootstrap: paired qid resampling, 20,000 draws, seed 271007.
"""
import json
import pickle
import sys
from collections import Counter
from math import log2
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e27_credit import admission_labels, make_targets  # noqa: E402
from e27_features import features, fit  # noqa: E402
from e27_pool import choose, make_pool  # noqa: E402

SHARDS = 14
BOOT, BSEED = 20000, 271007


# ----------------------------------------------------------------------------- pools
def build(root, s, with_x=True):
    """Streamed in lockstep over the 14 shards' files (one query in memory at a time)."""
    root = Path(root) / s
    units = {i: json.loads((root / f"x/{i}/meta.json").read_text())["score_unit"] for i in range(SHARDS)}
    fs = [(open(root / f"x/{i}/shallow.jsonl"), open(root / f"x/{i}/b0-320.jsonl")) for i in range(SHARDS)]
    try:
        while True:
            lines = [(a.readline(), b.readline()) for a, b in fs]
            if not lines[0][0]:
                assert all(not a and not b for a, b in lines), "shard files differ in length"
                return
            xs, packets, ext, q = [], [], {}, None
            for i, (la, lb) in enumerate(lines):
                sh, b0 = json.loads(la), json.loads(lb)
                q = q or sh["qid"]
                assert sh["qid"] == q and b0["qid"] == q
                for row in b0["b0"]:
                    k = (-(row[1] * units[i]), i, row[2]); xs.append(k); ext[k] = str(row[0])
                pk = []
                for row in sh["retained"]:
                    k = (-(row[1] * units[i]), i, row[2]); pk.append(k); ext[k] = str(row[0])
                packets.append(pk)
            xs.sort()
            X, H = xs[:320], xs[:160]
            P = make_pool(H, packets)
            rec = {"P": [ext[k] for k in P], "Pbm": [-k[0] for k in P], "H": [ext[k] for k in H]}
            if with_x:
                rec.update({"X": [ext[k] for k in X], "Xbm": [-k[0] for k in X]})
            yield q, rec
    finally:
        for a, b in fs:
            a.close(); b.close()


def pools(root, s, with_x="1"):
    wx = with_x == "1"
    res = dict(build(root, s, wx))
    pools_ = {"P": {q: v["P"] for q, v in res.items()}}
    if wx:
        pools_["X"] = {q: v["X"] for q, v in res.items()}
    (Path(root) / s / "pools.json").write_text(json.dumps({"meta": {"set": s, "queries": len(res), "shards": SHARDS}, "pools": pools_}))
    (Path(root) / s / "bm.json").write_text(json.dumps({q: ({"P": v["Pbm"], "X": v["Xbm"]} if wx else {"P": v["Pbm"]}) for q, v in res.items()}))
    print(json.dumps({"set": s, "queries": len(res), "mean_P": float(np.mean([len(v["P"]) for v in res.values()]))}))


def pairs(root, out, *sets):
    import e26_matrix
    e26_matrix.pairs(root, out, *sets)


# ----------------------------------------------------------------------------- judge (e19v2.judge's assembly)
def judge(out, texts):
    import os
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    import e13
    from e10_models import JUDGE, JUDGE_REV
    out = Path(out)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    dev_ = os.environ.get("JUDGE_DEVICE", "cuda")
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to(dev_)
    bs_ = int(os.environ.get("JUDGE_BATCH", "128"))
    sep = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    D = json.loads((out / "df.json").read_text())
    N, df = D["n_docs"], D["df"]
    todo = [l.rstrip("\n").split("\t") for l in open(out / "pairs.tsv")]
    need = {d for _, _, d in todo}
    text = {}
    for l in open(texts, encoding="utf-8"):
        o = json.loads(l)
        if str(o["id"]) in need:
            text[str(o["id"])] = o["text"]
    qtext = {}
    for s in {s for s, _, _ in todo}:
        for l in open(out / f"{s}.tsv", encoding="utf-8"):
            q, t = l.rstrip("\n").split("\t", 1)
            qtext[(s, q)] = t
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    # streamed in chunks (bounded memory): tokens kept as uint16 arrays with per-pair offsets
    qtok_ids, dtok = [], []
    keys, qoff, doff = [], [0], [0]
    judged = 0
    with open(out / "judge.tsv", "w") as fz, torch.inference_mode():
        for c0 in range(0, len(todo), 20000):
            rows = []
            for s, q, d in todo[c0:c0 + 20000]:
                t = qtext[(s, q)]
                sdf = df.get(f"{s}\t{q}", {})
                qidf = {st: e13.bm25_idf(sdf.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
                x = tok(text[d][:12000], add_special_tokens=False)["input_ids"][:240]
                di = list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, sep)[0]) if len(x) > 192 else x
                qi = tok(t, add_special_tokens=False)["input_ids"][:29]
                rows.append((s, q, d, [CLS] + qi + [SEP] + di + [SEP], len(qi)))
                keys.append((s, q, d)); qtok_ids.append(np.asarray(qi, dtype=np.uint16)); dtok.append(np.asarray(di, dtype=np.uint16))
            for i in range(0, len(rows), bs_):
                b = rows[i:i + bs_]
                n = max(len(r[3]) for r in b)
                ids = np.zeros((len(b), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
                for j, (_, _, _, row, lq) in enumerate(b):
                    ids[j, :len(row)] = row; m[j, :len(row)] = 1; ty[j, lq + 2:len(row)] = 1
                lg = model(input_ids=torch.from_numpy(ids).to(dev_), attention_mask=torch.from_numpy(m).to(dev_),
                           token_type_ids=torch.from_numpy(ty).to(dev_)).logits.float().squeeze(-1).tolist()
                for (s, q, d, _, _), z in zip(b, lg):
                    fz.write(f"{s}\t{q}\t{d}\t{z:.6f}\n")
            judged += len(rows)
            print(f"judged {judged:,} / {len(todo):,}", flush=True)
    toks = {k: (qtok_ids[i], dtok[i]) for i, k in enumerate(keys)}
    with open(out / "tokens.pkl", "wb") as f:
        pickle.dump(toks, f)
    rows = keys
    print(json.dumps({"judged": len(rows), "device": dev_, "batch": bs_, "backend": torch.cuda.get_device_name(0) if dev_ == "cuda" else "cpu"}))


def load_logits(out):
    z = {}
    for l in open(Path(out) / "judge.tsv"):
        s, q, d, v = l.rstrip("\n").split("\t")
        z[(s, q, d)] = float(v)
    return z


def invariance(out, root, s, n_lists="100"):
    """Direct batches of whole lists (the H160 list, then the first 128) against the cached pair logits."""
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    out = Path(out)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to("cuda")
    toks = pickle.load(open(out / "tokens.pkl", "rb"))
    cached = load_logits(out)
    P = json.loads((Path(root) / s / "pools.json").read_text())["pools"]["P"]
    qids = sorted(P)[: int(n_lists)]
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    worst, flips, pairs_n = 0.0, 0, 0
    with torch.inference_mode():
        for q in qids:
            for lst in (P[q][:160], P[q][:128]):
                rows = [(d, [CLS] + toks[(s, q, d)][0].tolist() + [SEP] + toks[(s, q, d)][1].tolist() + [SEP], len(toks[(s, q, d)][0]))
                        for d in lst]
                n = max(len(r[1]) for r in rows)
                ids = np.zeros((len(rows), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
                for j, (_, row, lq) in enumerate(rows):
                    ids[j, :len(row)] = row; m[j, :len(row)] = 1; ty[j, lq + 2:len(row)] = 1
                lg = model(input_ids=torch.from_numpy(ids).cuda(), attention_mask=torch.from_numpy(m).cuda(),
                           token_type_ids=torch.from_numpy(ty).cuda()).logits.float().squeeze(-1).tolist()
                c = [cached[(s, q, d)] for d, _, _ in rows]
                worst = max(worst, max(abs(a - b) for a, b in zip(lg, c)))
                o1 = sorted(range(len(lst)), key=lambda i: (-lg[i], i))[:10]
                o2 = sorted(range(len(lst)), key=lambda i: (-c[i], i))[:10]
                flips += o1 != o2
                pairs_n += len(lst)
    res = {"lists": 2 * len(qids), "pairs": pairs_n, "max_abs_logit_delta": worst, "top10_order_changes": flips,
           "passes": worst <= 1e-4 and flips == 0}
    (out / "invariance.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


# ----------------------------------------------------------------------------- metrics
def rr10(adm_idx, logits, rel):
    """adm_idx: admitted pool positions; judge order, ties by position; binary relevance."""
    order = sorted(adm_idx, key=lambda i: (-logits[i], i))[:10]
    return next((1.0 / r for r, i in enumerate(order, 1) if rel[i]), 0.0)


def query_rows(root, out, s, qrels):
    P = json.loads((Path(root) / s / "pools.json").read_text())["pools"]
    bm = json.loads((Path(root) / s / "bm.json").read_text())
    z = load_logits(out)
    pos = {}
    for l in open(qrels):
        q, _, d, g = l.split()[:4]
        if int(g) > 0:
            pos.setdefault(q, set()).add(d)
    rows = {}
    for q in sorted(P["P"]):
        pool = P["P"][q]
        X = P.get("X", {}).get(q, [])
        rows[q] = {"pool": pool, "bm": bm[q]["P"], "Xbm": bm[q].get("X", []), "logits": [z[(s, q, d)] for d in pool],
                   "rel": [int(d in pos.get(q, ())) for d in pool],
                   "X": X, "Xlogits": [z[(s, q, d)] for d in X], "Xrel": [int(d in pos.get(q, ())) for d in X],
                   "npos": len(pos.get(q, ()))}
    return rows


def oracle1(r, k=80):
    """24F §3B.1: best feasible RR with the first 48 pinned and exactly k optional rows."""
    m = len(r["pool"])
    h = min(48, m)
    k = min(128, m) - h
    order = sorted(range(m), key=lambda i: (-r["logits"][i], i))
    forced = [i < h for i in order]
    pos = [r["rel"][i] for i in order]
    n = m - h
    best = 0.0
    f = b = 0
    seen_opt = 0
    for j in range(m):
        o = 0 if forced[j] else 1
        if pos[j]:
            d = n - seen_opt - o          # optional rows after j
            a = max(0, k - o - d)
            if a <= b and 1 + f + a <= 10:
                best = max(best, 1.0 / (1 + f + a))
            if forced[j]:
                break
        f += forced[j]
        if not forced[j]:
            seen_opt += 1
            if not pos[j]:
                b += 1
    return best


def oracle2_select(r):
    """24F §3B.2: optional rows ranked by their true coefficients (tie by pool rank)."""
    ref, mean, b = make_targets(r["pool"], r["logits"], r["rel"])
    h = min(48, len(r["pool"]))
    return choose(list(range(len(r["pool"]))), b) if len(r["pool"]) > 128 else list(range(len(r["pool"]))), ref


def gate_b(root, out, s, qrels):
    rows = query_rows(root, out, s, qrels)
    H, Pall, F128, O1, O2, ent = [], [], [], [], [], 0
    per = {}
    for q, r in rows.items():
        m = len(r["pool"])
        hix = list(range(min(160, m)))
        rh = rr10(hix, r["logits"], r["rel"])
        rp = rr10(list(range(m)), r["logits"], r["rel"])
        r128 = rr10(list(range(min(128, m))), r["logits"], r["rel"])
        o1 = oracle1(r)
        sel, _ = oracle2_select(r)
        o2 = rr10(sel, r["logits"], r["rel"])
        top = sorted(sel, key=lambda i: (-r["logits"][i], i))[:10]
        entered = any(i >= 160 and r["rel"][i] for i in top)
        ent += entered
        H.append(rh); Pall.append(rp); F128.append(r128); O1.append(o1); O2.append(o2)
        per[q] = {"H": rh, "P": rp, "first128": r128, "oracle1": o1, "oracle2": o2, "outside_H_positive_in_top10": entered}
    H, O2 = np.array(H), np.array(O2)
    rng = np.random.default_rng(BSEED)
    idx = rng.integers(0, len(H), size=(BOOT, len(H)))
    d = (O2 - H)[idx].mean(axis=1)
    res = {"queries": len(H), "mrr": {"H160": float(H.mean()), "P_all": float(np.mean(Pall)), "first128": float(np.mean(F128)),
                                      "oracle1_best_feasible": float(np.mean(O1)), "oracle2_true_credit": float(O2.mean())},
           "B1_oracle2_minus_H": float(O2.mean() - H.mean()), "B1_ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
           "queries_outside_H_positive_into_top10": ent}
    res["gate_b"] = {"passes": res["B1_oracle2_minus_H"] >= 0.010 and ent >= 10,
                     "conditions": {"gain_ge_.010": res["B1_oracle2_minus_H"] >= 0.010, "entries_ge_10": ent >= 10}}
    (Path(out) / "gate-b.json").write_text(json.dumps({**res, "per_query": per}, indent=1))
    print(json.dumps(res, indent=1))


# ----------------------------------------------------------------------------- gate C
def opt_feats(r, toks, s, q, pool_key="pool", bm_key="bm"):
    pool = r[pool_key]
    docs = [toks[(s, q, d)][1].tolist() for d in pool]
    qi = toks[(s, q, pool[0])][0].tolist() if pool else []
    return features(qi, docs, r[bm_key])


def centered(v):
    v = np.asarray(v, dtype=float)
    return (v - v.mean()).tolist() if len(v) else []


def teacher_target(logits, h):
    m = len(logits)
    order = sorted(range(m), key=lambda i: (-logits[i], i))
    rank = {i: k + 1 for k, i in enumerate(order)}
    return [1.0 / log2(1 + rank[i]) if rank[i] <= 10 else 0.0 for i in range(h, m)]


def lex_scores(F):
    return [0.5 * f[13] + 0.25 * f[21] + 0.25 * (1 - f[19]) for f in F]


def fit_ranker(groups):
    import lightgbm as lgb
    kept = [(x, y) for x, y in groups if len(y) > 80]
    X = np.vstack([np.asarray(x, dtype=np.float32) for x, y in kept])
    y = np.concatenate([np.asarray(z, dtype=np.float64) for x, z in kept])
    params = dict(objective="lambdarank", metric="ndcg", eval_at=[10], lambdarank_truncation_level=13, label_gain=[0, 1],
                  learning_rate=0.06, num_leaves=15, max_depth=5, min_data_in_leaf=192, max_bin=127, lambda_l2=5.0,
                  feature_fraction=1.0, bagging_fraction=1.0, bagging_freq=0, seed=271006, num_threads=4,
                  deterministic=True, force_col_wise=True, verbosity=-1)
    data = lgb.Dataset(X, label=y, group=[len(z) for _, z in kept])
    return lgb.train(params, data, num_boost_round=96)


def gate_c(root, out, train, val, tq, vq, res_path):
    import hashlib
    toks = pickle.load(open(Path(out) / "tokens.pkl", "rb"))
    R = {"train": query_rows(root, out, train, tq), "val": query_rows(root, out, val, vq)}
    sets = {"train": train, "val": val}
    feats, featsH = {}, {}
    for part, rows in R.items():
        s = sets[part]
        for q, r in rows.items():
            feats[(part, q)] = opt_feats(r, toks, s, q)
            rH = {"pool": r["pool"][:160], "bm": r["bm"][:160]}
            featsH[(part, q)] = opt_feats(rH, toks, s, q)
    # training groups
    G = {k: [] for k in ("credit", "credit_nodown", "credit_noteach", "pos", "teacher", "mix", "noreserve", "ranker")}
    for q, r in R["train"].items():
        m = len(r["pool"])
        if m <= 128:
            continue
        F = feats[("train", q)][48:]
        _, _, b = make_targets(r["pool"], r["logits"], r["rel"])
        _, _, b0 = make_targets(r["pool"], r["logits"], r["rel"], lam=0.0)
        _, _, bt = make_targets(r["pool"], r["logits"], r["rel"], beta=0.0)
        G["credit"].append((F, b)); G["credit_nodown"].append((F, b0)); G["credit_noteach"].append((F, bt))
        G["pos"].append((F, centered(r["rel"][48:])))
        T = teacher_target(r["logits"], 48)
        G["teacher"].append((F, centered(T)))
        G["mix"].append((F, centered([0.5 * a + 0.5 * t for a, t in zip(r["rel"][48:], T)])))
        G["ranker"].append((F, r["rel"][48:]))
        hp = r["pool"][:160]
        if len(hp) > 128:
            _, _, bh = make_targets(hp, r["logits"][:160], r["rel"][:160])
            G["noreserve"].append((featsH[("train", q)][48:], bh))
    models = {k: (fit(v) if k != "ranker" else fit_ranker(v)) for k, v in G.items()}
    mh = {k: hashlib.sha256(m.model_to_string().encode()).hexdigest()[:16] for k, m in models.items()}
    # validation, evaluated once
    arms = ("H160", "P128", "Lex", "Pos", "Teacher", "Mix", "Ranker", "Credit", "Credit_nodown", "Credit_noteach", "NoReserve",
            "ExactReserve", "JudgeAll_P", "JudgeAll_X")
    key = {"Pos": "pos", "Teacher": "teacher", "Mix": "mix", "Ranker": "ranker", "Credit": "credit",
           "Credit_nodown": "credit_nodown", "Credit_noteach": "credit_noteach"}
    score = {a: {} for a in arms}
    adm_out = {}
    sel_pos = {a: 0 for a in arms}
    hpos = 0
    extra_top10 = 0
    for q, r in R["val"].items():
        m = len(r["pool"])
        idx = list(range(m))
        F = np.asarray(feats[("val", q)][48:], dtype=np.float32)
        hp = list(range(min(160, m)))
        hpos += sum(r["rel"][i] for i in hp)

        def pick(pred):
            return choose(idx, list(map(float, pred))) if m > 128 else idx
        sel = {"H160": hp, "P128": idx[:128], "JudgeAll_P": idx}
        sel["Lex"] = pick(lex_scores(feats[("val", q)][48:])) if m > 128 else idx
        for a, k in key.items():
            sel[a] = pick(models[k].predict(F)) if m > 128 else idx
        if len(hp) > 128:
            FH = np.asarray(featsH[("val", q)][48:], dtype=np.float32)
            sel["NoReserve"] = choose(hp, list(map(float, models["noreserve"].predict(FH))))
        else:
            sel["NoReserve"] = hp
        for a in arms:
            if a in ("ExactReserve", "JudgeAll_X"):
                continue
            score[a][q] = rr10(sel[a], r["logits"], r["rel"])
            sel_pos[a] += sum(r["rel"][i] for i in sel[a])
        # X diagnostics: the trained Credit model on X, and judge-all X
        xm = len(r["X"])
        if xm > 128:
            FX = np.asarray(features(toks[(val, q, r["X"][0])][0].tolist(), [toks[(val, q, d)][1].tolist() for d in r["X"]], r["Xbm"])[48:],
                            dtype=np.float32)
            xsel = choose(list(range(xm)), list(map(float, models["credit"].predict(FX))))
        else:
            xsel = list(range(xm))
        score["ExactReserve"][q] = rr10(xsel, r["Xlogits"], r["Xrel"])
        score["JudgeAll_X"][q] = rr10(list(range(xm)), r["Xlogits"], r["Xrel"])
        top = sorted(sel["Credit"], key=lambda i: (-r["logits"][i], i))[:10]
        extra_top10 += any(i >= 160 and r["rel"][i] for i in top)
        adm_out[q] = sum(i >= 160 for i in sel["Credit"])
    qs = sorted(R["val"])
    mean = {a: float(np.mean([score[a][q] for q in qs])) for a in arms}
    rng = np.random.default_rng(BSEED)
    ix = rng.integers(0, len(qs), size=(BOOT, len(qs)))
    def ci(a, b):
        d = np.array([score[a][q] - score[b][q] for q in qs])
        bd = d[ix].mean(axis=1)
        return {"delta": float(d.mean()), "ci95": [float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
                "p5": float(np.percentile(bd, 5))}
    cstar = max(("P128", "Lex", "Pos", "Teacher", "Mix", "Ranker", "NoReserve"), key=lambda a: (mean[a], -("P128", "Lex", "Pos", "Teacher", "Mix", "Ranker", "NoReserve").index(a)))
    strong = max(("Pos", "Teacher", "Mix", "Ranker", "NoReserve"), key=lambda a: (mean[a], -("Pos", "Teacher", "Mix", "Ranker", "NoReserve").index(a)))
    res = {"val_queries": len(qs), "mrr": mean, "model_sha256_16": mh, "C_star": cstar, "best_strong_learned": strong,
           "contrasts": {f"Credit-{b}": ci("Credit", b) for b in arms if b != "Credit"},
           "B2_credit_minus_P128": mean["Credit"] - mean["P128"],
           "B3_median_admitted_outside_H": float(np.median([adm_out[q] for q in qs])),
           "queries_extra_positive_in_final10": extra_top10,
           "known_positive_ratio_vs_H": sel_pos["Credit"] / max(1, hpos)}
    g = {"vs_H_ge_-.002": mean["Credit"] - mean["H160"] >= -0.002, "vs_P128_ge_+.001": mean["Credit"] - mean["P128"] >= 0.001,
         "vs_best_strong_ge_-.002": mean["Credit"] - mean[strong] >= -0.002, "extra_pos_top10_ge_2": extra_top10 >= 2,
         "known_pos_ratio_ge_.90": res["known_positive_ratio_vs_H"] >= 0.90}
    res["gate_c"] = {"conditions": g, "passes": all(g.values())}
    Path(res_path).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "contrasts"}, indent=1))


if __name__ == "__main__":
    {"pools": pools, "pairs": pairs, "judge": judge, "invariance": invariance, "gate_b": gate_b, "gate_c": gate_c}[sys.argv[1]](*sys.argv[2:])
