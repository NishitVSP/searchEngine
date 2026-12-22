"""E13g on passages: re-judge only the candidate pairs whose passage is longer than 192 tokens (the only ones whose
judge input can differ from W192's), using E13g's selection (lead + evidence within 240 tokens), and re-score v1 and
v2 passage sets with W192's logits elsewhere. IDF: BM25 idf from the 8.8M v1 index (also used for v2 queries).
  python e13_passages.py WORK_DIR   (WORK_DIR has q.tsv and qterms.jsonl from se e10-analyze)"""
import glob
import json
import sys
from pathlib import Path

import ir_datasets
import ir_measures
import numpy as np
import torch
from ir_measures import nDCG, RR

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV, load  # noqa: E402
import e13  # noqa: E402

W = Path(sys.argv[1])
N = 8_841_823
tok, model = load(JUDGE, JUDGE_REV, "AutoModelForSequenceClassification")
model = model.to("cuda").half().eval()
SEP = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
queries = dict(l.rstrip("\n").split("\t", 1) for l in open(W / "q.tsv", encoding="utf-8"))
df = {}
for l in open(W / "qterms.jsonl", encoding="utf-8"):
    for st in json.loads(l)["stems"]:
        df[st["stem"]] = st["df"]
qidf = {q: {s: e13.bm25_idf(df.get(s, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for s in [e13.STEM.stemWord(w)]} for q, t in queries.items()}
qtok = {q: tok(t, add_special_tokens=False)["input_ids"][:29] for q, t in queries.items()}


def judge(pairs):
    out = []
    with torch.inference_mode():
        for i in range(0, len(pairs), 32):
            b = pairs[i:i + 32]
            ids = np.zeros((len(b), 224), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
            for j, (qi, di) in enumerate(b):
                row = [tok.cls_token_id] + qi + [tok.sep_token_id] + di + [tok.sep_token_id]
                ids[j, :len(row)] = row; m[j, :len(row)] = 1; ty[j, len(qi) + 2:len(row)] = 1
            t = lambda a: torch.from_numpy(a).cuda()
            out += model(input_ids=t(ids), attention_mask=t(m), token_type_ids=t(ty)).logits.float().squeeze(-1).cpu().tolist()
    return out


def run(path):
    by = {}
    for l in open(path):
        q, _, d, r, *_ = l.split()
        by.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


def evaluate(label, pools, w192, text_of, qrels, metric, rel):
    long_docs = {}
    for d in {d for p in pools.values() for v in p.values() for d in v}:
        x = tok(text_of(d)[:12000], add_special_tokens=False)["input_ids"]
        if len(x) > 192:
            long_docs[d] = x[:240]
    pairs, keys = [], []
    for name, p in pools.items():
        for q, ds in p.items():
            for d in ds:
                if d in long_docs and (q, d) not in keys:
                    x = long_docs[d]
                    r, changed = e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf[q], SEP)
                    if changed:
                        pairs.append((qtok[q], r)); keys.append((q, d))
    new = dict(zip(keys, judge(pairs))) if pairs else {}
    res = {}
    for name, p in pools.items():
        for which, logit in (("W192", lambda q, d: w192[(q, d)]), ("E13g", lambda q, d: new.get((q, d), w192[(q, d)]))):
            lines = []
            for q, ds in p.items():
                order = sorted(range(len(ds)), key=lambda i: (-logit(q, ds[i]), i))
                lines += [ir_measures.ScoredDoc(q, ds[i], float(len(ds) - k)) for k, i in enumerate(order)]
            res[f"{name}-{which}"] = ir_measures.calc_aggregate([metric], qrels, lines)[metric]
    print(label, f"long passages {len(long_docs)}, changed pairs {len(pairs)}", json.dumps(res), flush=True)
    return {"long_passages": len(long_docs), "changed_pairs": len(pairs), "scores": res}


out = {}
# v1
ds = ir_datasets.load("msmarco-passage").docs_store()
V1 = Path.home() / "se-runs/e12/w192v1"
w1 = {}
for l in open(V1 / "judge192.txt"):
    q, d, s = l.split(); w1[(q, d)] = float(s)
cache = {}
def v1_text(d):
    if d not in cache:
        cache[d] = ds.get(d).text
    return cache[d]
for s, metric in (("dl19", nDCG @ 10), ("dl20", nDCG @ 10), ("dev", RR @ 10)):
    pools = {m: run(V1 / f"{s}-{m}-pre.trec") for m in ("full", "routed")}
    qrels = list(ir_measures.read_trec_qrels(str(Path.home() / f"se-data/msmarco/{s}.qrels")))
    out[f"v1-{s}"] = evaluate(f"v1 {s}", pools, w1, v1_text, qrels, metric, 2)
# v2 138M
L = Path("/mnt/c/Users/LENOVO/AppData/Local/Temp/claude/s/916444114156/scratchpad/wr-ladder")
w2 = {}
for l in open(Path.home() / "se-runs/e12/w192v2/judge192.txt"):
    q, d, s = l.split(); w2[(q, d)] = float(s)
pools2 = {s: {m: run(L / "runs" / f"{m}160-full-{s}.trec") for m in ("full", "routed")} for s in ("dl21", "dl22")}
want = {d for s in pools2 for p in pools2[s].values() for v in p.values() for d in v}
t2 = {}
for l in open("/mnt/c/Users/LENOVO/AppData/Local/Temp/claude/s/320241844416/scratchpad/ladparts/all-texts.jsonl", encoding="utf-8"):
    x = l[7:l.index(",")]
    if x in want:
        t2[x] = json.loads(l)["text"]
for s in ("dl21", "dl22"):
    qrels = list(ir_measures.read_trec_qrels(str(L / f"{s}.qrels")))
    out[f"v2-{s}"] = evaluate(f"v2 {s}", pools2[s], w2, lambda d: t2[d], qrels, nDCG @ 10, 2)
(W / "summary.json").write_text(json.dumps(out, indent=1))
