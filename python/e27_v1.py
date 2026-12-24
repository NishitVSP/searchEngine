"""E27 v1 test evaluation (24F §11.5, 25A §2; registered in round 25A.4 before it runs).

The frozen selector is evaluated once on the 14-shard v1 test cohorts: dev (6,980, MRR@10), DL19 (43) and DL20 (54)
passages (nDCG@10, the 24E evaluator e26_matrix.evaluate_prefix applied to the admitted rows in P order).
  e27_v1.py tokens OUT SETS...          E13g judge inputs for every P row (the e19v2 assembly, tokenized in batches)
  e27_v1.py judge OUT CACHE_DIR SETS... logits: 24E v1 cache hits for identical (set, qid, doc) pairs (same judge,
                                        revision, fp32 CUDA, batch 128, same assembly and df), the rest scored here
  e27_v1.py eval ROOT OUT TRAIN TQ OUT.json SETS...
      refits the eight models on the 1,600 training queries (deterministic) and requires their SHA-256 to equal the Gate C
      models (runs/phase25a/e27/gate-c.json), then H160, P128, Lex, Pos, Teacher, Mix, Ranker (= C*), Credit and its
      ablations, NoReserve and Judge-all P on each cohort; paired bootstrap 20,000 draws, seed 271007
Decision (24F §11.5): a v2 phase needs dev >= -.002 vs H160, each v1 DL set >= -.005 vs H160, dev Credit - C* >= +.001
with its one-sided 95% lower bound > 0, and Gate D.
"""
import hashlib
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e27_bc as B  # noqa: E402
from e26_matrix import evaluate_prefix  # noqa: E402
from e27_credit import make_targets  # noqa: E402
from e27_features import features, fit  # noqa: E402
from e27_pool import choose  # noqa: E402


def tokens(out, *sets):
    """Batched tokenization of the same calls e19v2.judge makes per pair (identical ids)."""
    from transformers import AutoTokenizer
    import e13
    from e10_models import JUDGE, JUDGE_REV
    out = Path(out)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    sep = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    D = json.loads((out / "df.json").read_text()); N, df = D["n_docs"], D["df"]
    todo = [l.rstrip("\n").split("\t") for l in open(out / "pairs.tsv")]
    need = {d for _, _, d in todo}
    text = {}
    for l in open(out / "texts.jsonl", encoding="utf-8"):
        o = json.loads(l)
        if str(o["id"]) in need:
            text[str(o["id"])] = o["text"][:12000]
    qtext = {}
    for s in {s for s, _, _ in todo}:
        for l in open(out / f"{s}.tsv", encoding="utf-8"):
            q, t = l.rstrip("\n").split("\t", 1)
            qtext[(s, q)] = t
    qi_of, qidf_of = {}, {}
    for (s, q), t in qtext.items():
        qi_of[(s, q)] = np.asarray(tok(t, add_special_tokens=False)["input_ids"][:29], dtype=np.uint16)
        sdf = df.get(f"{s}\t{q}", {})
        qidf_of[(s, q)] = {st: e13.bm25_idf(sdf.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
    docs = sorted(need)
    dtoks = {}
    for i in range(0, len(docs), 4096):
        chunk = docs[i:i + 4096]
        enc = tok([text[d] for d in chunk], add_special_tokens=False)["input_ids"]
        for d, x in zip(chunk, enc):
            dtoks[d] = np.asarray(x[:240], dtype=np.uint16)
    del text
    toks = {}
    for s, q, d in todo:
        x = dtoks[d]
        if len(x) > 192:
            xl = x.tolist()
            di = np.asarray(list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(xl), xl, qidf_of[(s, q)], sep)[0]), dtype=np.uint16)
        else:
            di = x
        toks[(s, q, d)] = (qi_of[(s, q)], di)
    with open(out / "tokens.pkl", "wb") as f:
        pickle.dump(toks, f)
    print(json.dumps({"pairs": len(toks), "docs": len(docs)}))


def judge(out, cache_dir, *sets):
    """Cache hits from the 24E v1 judge files; the remaining pairs scored with the same assembly (from tokens.pkl)."""
    import os
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    out = Path(out)
    todo = [tuple(l.rstrip("\n").split("\t")) for l in open(out / "pairs.tsv")]
    want = set(todo)
    cache = {}
    for f in sorted(Path(cache_dir).glob("judge-*.tsv")):
        for l in open(f):
            s, q, d, z = l.split()
            if (s, q, d) in want:
                cache[(s, q, d)] = z
    toks = pickle.load(open(out / "tokens.pkl", "rb"))
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to("cuda")
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    miss = [k for k in todo if k not in cache]
    new = {}
    with torch.inference_mode():
        for i in range(0, len(miss), 128):
            b = miss[i:i + 128]
            rows = [[CLS] + toks[k][0].tolist() + [SEP] + toks[k][1].tolist() + [SEP] for k in b]
            n = max(len(r) for r in rows)
            ids = np.zeros((len(b), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
            for j, (k, r) in enumerate(zip(b, rows)):
                ids[j, :len(r)] = r; m[j, :len(r)] = 1; ty[j, len(toks[k][0]) + 2:len(r)] = 1
            lg = model(input_ids=torch.from_numpy(ids).cuda(), attention_mask=torch.from_numpy(m).cuda(),
                       token_type_ids=torch.from_numpy(ty).cuda()).logits.float().squeeze(-1).tolist()
            for k, z in zip(b, lg):
                new[k] = f"{z:.6f}"
    with open(out / "judge.tsv", "w") as f:
        for k in todo:
            f.write("\t".join(k) + "\t" + (cache.get(k) or new[k]) + "\n")
    print(json.dumps({"pairs": len(todo), "cache_hits": len(cache), "scored_here": len(new)}))


def fit_models(root, train_out, train, tq):
    toks = pickle.load(open(Path(train_out) / "tokens.pkl", "rb"))
    R = B.query_rows(root, train_out, train, tq)
    G = {k: [] for k in ("credit", "credit_nodown", "credit_noteach", "pos", "teacher", "mix", "noreserve", "ranker")}
    for q, r in R.items():
        if len(r["pool"]) <= 128:
            continue
        F = B.opt_feats(r, toks, train, q)[48:]
        _, _, b = make_targets(r["pool"], r["logits"], r["rel"])
        _, _, b0 = make_targets(r["pool"], r["logits"], r["rel"], lam=0.0)
        _, _, bt = make_targets(r["pool"], r["logits"], r["rel"], beta=0.0)
        G["credit"].append((F, b)); G["credit_nodown"].append((F, b0)); G["credit_noteach"].append((F, bt))
        G["pos"].append((F, B.centered(r["rel"][48:])))
        T = B.teacher_target(r["logits"], 48)
        G["teacher"].append((F, B.centered(T)))
        G["mix"].append((F, B.centered([0.5 * a + 0.5 * t for a, t in zip(r["rel"][48:], T)])))
        G["ranker"].append((F, r["rel"][48:]))
        hp = {"pool": r["pool"][:160], "bm": r["bm"][:160]}
        if len(hp["pool"]) > 128:
            _, _, bh = make_targets(hp["pool"], r["logits"][:160], r["rel"][:160])
            G["noreserve"].append((B.opt_feats(hp, toks, train, q)[48:], bh))
    return {k: (fit(v) if k != "ranker" else B.fit_ranker(v)) for k, v in G.items()}


def metric(adm, r, rel_graded, dev):
    lst = [r["pool"][i] for i in sorted(adm)]
    logits = {r["pool"][i]: r["logits"][i] for i in adm}
    return evaluate_prefix(lst, len(lst), logits, rel_graded, dev)


def evaluate(root, out, train, tq, res_path, *sets):
    gate_c = json.loads((Path(__file__).resolve().parents[1] / "runs/phase25a/e27/gate-c.json").read_text())
    models = fit_models(root, Path(root) / "judge", train, tq)
    mh = {k: hashlib.sha256(m.model_to_string().encode()).hexdigest()[:16] for k, m in models.items()}
    if mh != gate_c["model_sha256_16"]:
        raise SystemExit(f"refit models differ from Gate C: {mh}")
    toks = pickle.load(open(Path(out) / "tokens.pkl", "rb"))
    res = {"models": mh, "sets": {}}
    for s in sets:
        dev = s == "dev"
        qrels = {"dev": "dev.qrels", "dl19": "dl19.qrels", "dl20": "dl20.qrels"}[s]
        graded = {}
        for l in open(Path.home() / f"se-data/msmarco/{qrels}"):
            q, _, d, g = l.split()[:4]
            graded.setdefault(q, {})[d] = int(g)
        rows = B.query_rows(root, out, s, Path.home() / f"se-data/msmarco/{qrels}")
        qids = [l.split("\t", 1)[0] for l in open(Path(root) / f"{s}.tsv", encoding="utf-8")]
        qids = [q for q in qids if q in graded]          # every assessed query; an empty pool scores 0
        arms = ("H160", "P128", "Lex", "Pos", "Teacher", "Mix", "Ranker", "Credit", "Credit_nodown", "Credit_noteach", "NoReserve", "JudgeAll_P")
        key = {"Pos": "pos", "Teacher": "teacher", "Mix": "mix", "Ranker": "ranker", "Credit": "credit", "Credit_nodown": "credit_nodown",
               "Credit_noteach": "credit_noteach"}
        sc = {a: [] for a in arms}
        for q in qids:
            r = rows.get(q)
            if r is None or not r["pool"]:
                for a in arms:
                    sc[a].append(0.0)
                continue
            m = len(r["pool"]); idx = list(range(m)); hp = idx[:160]
            sel = {"H160": hp, "P128": idx[:128], "JudgeAll_P": idx}
            if m > 128:
                Fl = B.opt_feats(r, toks, s, q)
                F = np.asarray(Fl[48:], dtype=np.float32)
                sel["Lex"] = choose(idx, B.lex_scores(Fl[48:]))
                for a, k in key.items():
                    sel[a] = choose(idx, list(map(float, models[k].predict(F))))
                if len(hp) > 128:
                    FH = np.asarray(B.opt_feats({"pool": r["pool"][:160], "bm": r["bm"][:160]}, toks, s, q)[48:], dtype=np.float32)
                    sel["NoReserve"] = choose(hp, list(map(float, models["noreserve"].predict(FH))))
                else:
                    sel["NoReserve"] = hp
            else:
                for a in ("Lex", "NoReserve") + tuple(key):
                    sel[a] = idx
            for a in arms:
                sc[a].append(metric(sel[a], r, graded.get(q, {}), dev))
        M = {a: np.array(v) for a, v in sc.items()}
        rng = np.random.default_rng(B.BSEED)
        ix = rng.integers(0, len(qids), size=(B.BOOT, len(qids)))
        def ci(a, b):
            d = M[a] - M[b]; bd = d[ix].mean(axis=1)
            return {"delta": float(d.mean()), "ci95": [float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))], "p5": float(np.percentile(bd, 5))}
        res["sets"][s] = {"queries": len(qids), "metric": "MRR@10" if dev else "nDCG@10", "means": {a: float(M[a].mean()) for a in arms},
                          "contrasts": {f"Credit-{b}": ci("Credit", b) for b in arms if b != "Credit"}}
        print(s, json.dumps({a: round(float(M[a].mean()), 4) for a in arms}), flush=True)
    d = res["sets"]
    g = {"dev_vs_H160_ge_-.002": d["dev"]["contrasts"]["Credit-H160"]["delta"] >= -0.002,
         "dl19_vs_H160_ge_-.005": d["dl19"]["contrasts"]["Credit-H160"]["delta"] >= -0.005,
         "dl20_vs_H160_ge_-.005": d["dl20"]["contrasts"]["Credit-H160"]["delta"] >= -0.005,
         "dev_vs_Cstar_ge_+.001_lb_gt_0": d["dev"]["contrasts"]["Credit-Ranker"]["delta"] >= 0.001 and d["dev"]["contrasts"]["Credit-Ranker"]["p5"] > 0}
    res["v2_eligibility_without_D"] = {"conditions": g, "passes": all(g.values())}
    Path(res_path).write_text(json.dumps(res, indent=1))
    print(json.dumps(res["v2_eligibility_without_D"], indent=1))


if __name__ == "__main__":
    {"tokens": tokens, "judge": judge, "eval": evaluate}[sys.argv[1]](*sys.argv[2:])
