"""25A §2 independent control (P1-P4): genuine prefix128 against the same route's 160, from the exact 24E same-route
top lists and cached per-pair logits (the lexical list truncated at 128 before judge sorting), plus own-ranker Full
(H) at 128. Registered before it runs; it runs only after the E27 validation choices or the E27 stop are sealed.

  p_prefix128.py v1 V1ROOT JUDGEDIR QRELSDIR OUT.json     14-shard v1: dev (MRR@10), DL19 and DL20 (nDCG@10)
  p_prefix128.py v2 MERGED_DIR JUDGE_ALL.tsv.gz OUT.json   138M v2: DL21 and DL22 (nDCG@10), if the merged pools exist
  p_prefix128.py direct V1ROOT JUDGEDIR TEXTS OUT.json     24F §9 recheck: 100 complete dev prefix128 lists (and >= 300
                                                           pairs) rescored as direct batches against the cached logits
Every assessed query counts (empty pools score 0). Paired bootstrap, 20,000 draws, seed 251005.
"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e26_matrix import evaluate_prefix  # noqa: E402

ARMS = ("Q", "Q1", "Q3", "H")
CONTRASTS = (("Q3", 128, "Q3", 160, "P1/P2/P3"), ("Q", 128, "Q", 160, "P4"), ("Q1", 128, "Q1", 160, ""), ("H", 128, "H", 160, "own-ranker Full"))


def boot(d, seed=251005, draws=20000):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(draws, len(d)))
    m = d[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def score_set(pools, logits, rel, qids, dev):
    res = {"queries": len(qids), "means": {}, "contrasts": {}}
    M = {}
    for a in ARMS:
        if a not in pools:
            continue
        for dep in (128, 160):
            M[(a, dep)] = np.array([evaluate_prefix(pools[a].get(q, []), dep, {d: logits[(q, d)] for d in pools[a].get(q, [])[:dep]}, rel[q], dev)
                                    for q in qids])
            res["means"][f"{a}/{dep}"] = float(M[(a, dep)].mean())
    for a, da, b, db, tag in CONTRASTS:
        if (a, da) in M and (b, db) in M:
            d = M[(a, da)] - M[(b, db)]
            res["contrasts"][f"{a}/{da}-{b}/{db}"] = {"delta": float(d.mean()), "ci95": boot(d), "forecast": tag}
    return res


def qrels(path):
    rel = defaultdict(dict)
    for l in open(path):
        q, _, d, g = l.split()
        rel[q][d] = int(g)
    return rel


def v1(root, judge, qdir, out):
    root, judge = Path(root), Path(judge)
    res = {"layout": "14-shard v1 (24E v1 pools and logits)"}
    for s in ("dev", "dl19", "dl20"):
        rel = qrels(Path(qdir) / f"{s}.qrels")
        logits = {}
        for f in sorted(judge.glob("judge-*.tsv")):
            for l in open(f):
                ss, q, d, z = l.split()
                if ss == s:
                    logits[(q, d)] = float(z)
        P = json.loads((root / s / "pools.json").read_text())["pools"]
        qids = [l.split("\t", 1)[0] for l in open(root / f"{s}.tsv", encoding="utf-8")]
        qids = [q for q in qids if q in rel]
        res[s] = score_set(P, logits, rel, qids, s == "dev")
        print(s, json.dumps(res[s]["contrasts"]), flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


def v2(merged, judge_all, out):
    merged = Path(merged)
    logits = {}
    with gzip.open(judge_all, "rt") as f:
        for l in f:
            s, q, d, z = l.split()
            logits[(s, q, d)] = float(z)
    res = {"layout": "138M v2, 14 shards (24E e26v2 merged pools and judge-all)"}
    for s in ("dl21", "dl22"):
        pf = merged / s / "pools.json"
        qf = merged / f"{s}.qrels"
        if not pf.exists() or not qf.exists():
            res[s] = {"unavailable": f"missing {pf.name if not pf.exists() else qf.name}"}
            continue
        rel = qrels(qf)
        P = json.loads(pf.read_text())["pools"]
        qids = sorted(q for q in rel)
        lg = {(q, d): v for (ss, q, d), v in logits.items() if ss == s}
        res[s] = score_set(P, lg, rel, qids, False)
        print(s, json.dumps(res[s]["contrasts"]), flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


def direct(root, judge, texts, out, n="100"):
    """Rescore 100 dev prefix128 lists (Q3) as single direct batches with the e19v2 assembly; compare to the cache."""
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    import e13
    from e10_models import JUDGE, JUDGE_REV
    root, judge = Path(root), Path(judge)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to("cuda")
    sep = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    D = json.loads((judge / "df.json").read_text()); N, df = D["n_docs"], D["df"]
    P = json.loads((root / "dev" / "pools.json").read_text())["pools"]["Q3"]
    qt = dict(l.rstrip("\n").split("\t", 1) for l in open(root / "dev.tsv", encoding="utf-8"))
    qids = sorted(P)[: int(n)]
    need = {d for q in qids for d in P[q][:128]}
    text = {}
    for l in open(texts, encoding="utf-8"):
        o = json.loads(l)
        if str(o["id"]) in need:
            text[str(o["id"])] = o["text"]
    cached = {}
    for f in sorted(judge.glob("judge-*.tsv")):
        for l in open(f):
            ss, q, d, z = l.split()
            if ss == "dev" and q in set(qids):
                cached[(q, d)] = float(z)
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    worst, flips, pairs = 0.0, 0, 0
    with torch.inference_mode():
        for q in qids:
            t = qt[q]; sdf = df.get(f"dev\t{q}", {})
            qidf = {st: e13.bm25_idf(sdf.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
            qi = tok(t, add_special_tokens=False)["input_ids"][:29]
            rows = []
            for d in P[q][:128]:
                x = tok(text[d][:12000], add_special_tokens=False)["input_ids"][:240]
                di = list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, sep)[0]) if len(x) > 192 else x
                rows.append([CLS] + qi + [SEP] + di + [SEP])
            n_ = max(len(r) for r in rows)
            ids = np.zeros((len(rows), n_), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
            for j, r in enumerate(rows):
                ids[j, :len(r)] = r; m[j, :len(r)] = 1; ty[j, len(qi) + 2:len(r)] = 1
            lg = model(input_ids=torch.from_numpy(ids).cuda(), attention_mask=torch.from_numpy(m).cuda(),
                       token_type_ids=torch.from_numpy(ty).cuda()).logits.float().squeeze(-1).tolist()
            c = [cached[(q, d)] for d in P[q][:128]]
            worst = max(worst, max(abs(a - b) for a, b in zip(lg, c)))
            o1 = sorted(range(len(c)), key=lambda i: (-lg[i], i))[:10]; o2 = sorted(range(len(c)), key=lambda i: (-c[i], i))[:10]
            flips += o1 != o2; pairs += len(c)
    res = {"lists": len(qids), "pairs": pairs, "max_abs_logit_delta": worst, "top10_order_changes": flips,
           "passes": worst <= 1e-4 and flips == 0}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    {"v1": v1, "v2": v2, "direct": direct}[sys.argv[1]](*sys.argv[2:])
