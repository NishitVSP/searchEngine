"""E13 evaluation (E13.md): every pre-registered representation of the frozen document candidates, judged by MiniLM in
one GPU session, scored by nDCG@10, with paired bootstraps against W480 and W192.

usage: e13_eval.py EXPORT_DIR OUT_DIR
EXPORT_DIR is the e13-doc-export artifact (texts.jsonl, dl19/dl20.bm25.trec, q/, query-terms.jsonl, words.jsonl, index.json).
"""
import json
import math
import sys
import time
from pathlib import Path

import ir_measures
import numpy as np
import torch
from ir_measures import nDCG

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV, load  # noqa: E402
import e13  # noqa: E402

X, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
SETS = ("dl19", "dl20")
N = json.loads((X / "index.json").read_text())["docs"]
tok, model = load(JUDGE, JUDGE_REV, "AutoModelForSequenceClassification")
model = model.to("cuda").half().eval()
SEP = tok.convert_tokens_to_ids(e13.SEP_TOKEN)

# frozen inputs
runs = {}
for s in SETS:
    for l in open(X / f"{s}.bm25.trec"):
        q, _, d, r, *_ = l.split()
        runs.setdefault(s, {}).setdefault(q, []).append((int(r), int(d)))
runs = {s: {q: [d for _, d in sorted(v)] for q, v in r.items()} for s, r in runs.items()}
queries = {}
for s in SETS:
    for l in open(X / "q" / f"{s}.tsv", encoding="utf-8"):
        q, t = l.rstrip("\n").split("\t", 1)
        queries[q] = t
df = {}
for l in open(X / "words.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r.get("stem"):
        df[r["stem"]] = max(df.get(r["stem"], 0), r["df"])
for l in open(X / "query-terms.jsonl", encoding="utf-8"):
    for st in json.loads(l)["stems"]:
        df[st["stem"]] = st["df"]
want = {d for s in SETS for v in runs[s].values() for d in v}
body = {}
for l in open(X / "texts.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["id"] in want:
        t = r["text"]
        body[r["id"]] = t.split("\n", 1)[1] if "\n" in t else ""
assert want <= set(body), f"{len(want - set(body))} candidates without text"
docs = sorted(want)
ids480, pieces480 = {}, {}
for i in range(0, len(docs), 512):
    chunk = docs[i:i + 512]
    enc = tok([body[d][:12000] for d in chunk], add_special_tokens=False)["input_ids"]
    for d, e in zip(chunk, enc):
        ids480[d] = e[:480]
        pieces480[d] = tok.convert_ids_to_tokens(ids480[d])
print(f"{len(docs)} documents tokenized", flush=True)

# per-query analyzed terms (Python port of the engine analyzer) and BM25 idf from the document index
qterms, qidf = {}, {}
for q, t in queries.items():
    stems = {s for w in e13.lex_tokens(t) if w not in e13.STOP for s in [e13.STEM.stemWord(w)] if not e13.PUNCT.match(s)}
    qterms[q] = stems
    qidf[q] = {s: e13.bm25_idf(df.get(s, 1), N) for s in stems}

# index-time evidence span (query-independent) for E13c, and the continuation ablation
span16, cont16 = {}, {}
for d in docs:
    p, x = pieces480[d], ids480[d]
    span16[d] = e13.index_span(p, x, df, N, 16)
    if len(x) > 192:
        a, b = e13.snap(p, 192, min(208, len(x)))
        cont16[d] = (a, b) if b > a else None
    else:
        cont16[d] = None

import os
CONFIGS = os.environ.get("E13_CONFIGS", "W192,W480,W208,W216,W224,W240,W256,E13b-window,E13b-lead+evidence,E13c-16,E13c-16-continuation").split(",")


def rep(cfg, q, d):
    x, p = ids480[d], pieces480[d]
    if cfg.startswith("W"):
        return x[:int(cfg[1:])], False
    if cfg == "E13b-window":
        return e13.matched_window(p, x, qidf[q])
    if cfg == "E13b-lead+evidence":
        return e13.lead_plus_evidence(p, x, qidf[q], SEP)
    if cfg == "E13f-lead+evidence-256":  # the same selection, within the first 256 body tokens only
        return e13.lead_plus_evidence(p[:256], x[:256], qidf[q], SEP)
    if cfg == "E13g-lead+evidence-240":
        return e13.lead_plus_evidence(p[:240], x[:240], qidf[q], SEP)
    ab = span16[d] if cfg == "E13c-16" else cont16[d]
    if ab is None:
        return x[:192], False
    a, b = ab
    return e13.substitute(p[:192], x[:192], p[a:b], x[a:b], qterms[q], SEP)


def judge(pairs, maxlen):
    out = []
    with torch.inference_mode():
        for i in range(0, len(pairs), 32):
            batch = pairs[i:i + 32]
            n = maxlen + 32
            ids = np.zeros((len(batch), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
            for j, (qi, di) in enumerate(batch):
                row = [tok.cls_token_id] + qi + [tok.sep_token_id] + di + [tok.sep_token_id]
                ids[j, :len(row)] = row; m[j, :len(row)] = 1; ty[j, len(qi) + 2:len(row)] = 1
            t = lambda a: torch.from_numpy(a).cuda()
            out += model(input_ids=t(ids), attention_mask=t(m), token_type_ids=t(ty)).logits.float().squeeze(-1).cpu().tolist()
    return out


qtok = {q: tok(t, add_special_tokens=False)["input_ids"][:29] for q, t in queries.items()}
qrels = {s: list(ir_measures.read_trec_qrels(str(X / "q" / f"{s}.qrels"))) for s in SETS}
res, perq, changed = {}, {}, {}
for cfg in CONFIGS:
    t0 = time.time()
    pairs, keys, nchg = [], [], 0
    for s in SETS:
        for q, ds in runs[s].items():
            for d in ds:
                r, c = rep(cfg, q, d)
                assert len(r) <= int(cfg[1:]) if cfg.startswith("W") else len(r) <= 192
                pairs.append((qtok[q], r)); keys.append((s, q, d)); nchg += c
    maxlen = int(cfg[1:]) if cfg.startswith("W") else 192
    logits = judge(pairs, maxlen)
    with open(OUT / f"logits-{cfg}.txt", "w") as f:
        for (s, q, d), z in zip(keys, logits):
            f.write(f"{s} {q} {d} {z:.6f}\n")
    score = {(s, q, d): z for (s, q, d), z in zip(keys, logits)}
    for s in SETS:
        run_lines = []
        for q, ds in runs[s].items():
            order = sorted(range(len(ds)), key=lambda i: (-score[(s, q, ds[i])], i))
            run_lines += [ir_measures.ScoredDoc(q, str(ds[i]), float(len(ds) - k)) for k, i in enumerate(order)]
        pq = {m.query_id: m.value for m in ir_measures.iter_calc([nDCG @ 10], qrels[s], run_lines)}
        perq[(cfg, s)] = pq
        res.setdefault(cfg, {})[s] = float(np.mean(list(pq.values())))
    changed[cfg] = nchg / len(keys) if not cfg.startswith("W") else 0.0
    print(cfg, {s: round(res[cfg][s], 6) for s in SETS}, f"changed {changed[cfg]:.1%}", f"{time.time() - t0:.0f}s", flush=True)


def boot(a, b, s, seed):
    qs = sorted(perq[(a, s)])
    d = np.array([perq[(a, s)][q] - perq[(b, s)].get(q, 0.0) for q in qs])
    rng = np.random.default_rng(seed)
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)])
    return float(d.mean()), [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]


summary = {"queries": {s: len(runs[s]) for s in SETS}, "pairs": sum(len(v) for s in SETS for v in runs[s].values()),
           "scores": res, "changed": changed, "vs_W480": {}, "vs_W192": {}, "gate": {}}
for cfg in CONFIGS:
    for s in SETS:
        summary["vs_W480"][f"{cfg}-{s}"] = boot(cfg, "W480", s, 1)
        summary["vs_W192"][f"{cfg}-{s}"] = boot(cfg, "W192", s, 2)
    summary["gate"][cfg] = all(res[cfg][s] >= res["W480"][s] - 0.010 for s in SETS)
(OUT / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps({"scores": res, "gate": summary["gate"]}, indent=1))
