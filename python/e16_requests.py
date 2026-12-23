"""E16 workloads (E16.md, section 2): one JSONL line per request {"set", "qid", "q", "keys", "docs"} holding the exact
judge inputs E13g gives: query tokens (first 29), and per candidate, in candidate (BM25 rank) order, the selected
document tokens (at most 192). Reference logits, where stored, go beside it as "ref" (6 decimals).

  e16_requests.py doc  EXPORT_DIR RUST_DIR E13G_LOGITS OUT.jsonl
      DL19 + DL20 documents: candidates from the e13-doc-export, tokens from the Rust selection output (rust.txt,
      pages numbered as e13_rust_check.py numbers them), reference = the stored E13g evaluation logits
  e16_requests.py pass W192V1_DIR MSMARCO_DIR PASS_QTERMS OUT.jsonl [DEV_QUERIES]
      v1 passages: W's routed top 160 for DL19, DL20 and the first DEV_QUERIES (300) dev queries; E13g inputs (first
      192 tokens, or lead + evidence within 240 for passages over 192 tokens); reference = W192 logits for the pairs
      whose input is W192's
  e16_requests.py web  E13H_RESULTS OUT.jsonl
      FineWeb at 105M: E13h's selected-dev.txt.gz with dev.tsv and requests.tsv (candidate order)
  e16_requests.py chunk IN.jsonl OUT.jsonl SIZE
      every request split into microbatches of SIZE candidates (architecture 2)
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402

tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
qtok = lambda t: tok(t, add_special_tokens=False)["input_ids"][:29]


def runs_of(path):
    by = {}
    for l in open(path):
        q, _, d, r, *_ = l.split()
        by.setdefault(q, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


def doc(export, rust, logits, out):
    X, R = Path(export), Path(rust)
    sets = ("dl19", "dl20")
    runs = {s: runs_of(X / f"{s}.bm25.trec") for s in sets}
    queries = {}
    for s in sets:
        for l in open(X / "q" / f"{s}.tsv", encoding="utf-8"):
            q, t = l.rstrip("\n").split("\t", 1)
            queries[q] = t
    docs = sorted({int(d) for s in sets for v in runs[s].values() for d in v})   # e13_rust_check.py's page numbers
    page = {d: i for i, d in enumerate(docs)}
    sel = {}
    for l in open(R / "rust.txt"):
        q, p, _, *ids = l.split()
        sel[(q, int(p))] = [int(x) for x in ids]
    ref = {}
    for l in open(logits):
        s, q, d, z = l.split()
        ref[(s, q, d)] = float(z)
    n = 0
    with open(out, "w") as f:
        for s in sets:
            for q, ds in runs[s].items():
                f.write(json.dumps({"set": s, "qid": q, "q": qtok(queries[q]), "keys": ds,
                                    "docs": [sel[(q, page[int(d)])] for d in ds], "ref": [ref[(s, q, d)] for d in ds]}) + "\n")
                n += 1
    print(json.dumps({"requests": n, "pairs": sum(len(v) for r in runs.values() for v in r.values())}))


def passages(w192v1, msmarco, qterms, out, dev_queries="300"):
    import ir_datasets
    import e13
    W, M = Path(w192v1), Path(msmarco)
    N = 8_841_823
    store = ir_datasets.load("msmarco-passage").docs_store()
    sep = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    df = {}
    for l in open(qterms, encoding="utf-8"):
        for st in json.loads(l)["stems"]:
            df[st["stem"]] = st["df"]
    w192 = {}
    for l in open(W / "judge192.txt"):
        q, d, z = l.split()
        w192[(q, d)] = float(z)
    n = changed = 0
    with open(out, "w") as f:
        for s in ("dl19", "dl20", "dev"):
            queries = dict(l.rstrip("\n").split("\t", 1) for l in open(M / f"{s}.tsv", encoding="utf-8"))
            runs = runs_of(W / f"{s}-routed-pre.trec")
            qs = list(runs)[:int(dev_queries)] if s == "dev" else list(runs)
            for q in qs:
                t = queries[q]
                qidf = {st: e13.bm25_idf(df.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
                ds = runs[q][:160]
                enc = tok([store.get(d).text[:12000] for d in ds], add_special_tokens=False)["input_ids"]
                docs, ref = [], []
                for d, x in zip(ds, enc):
                    x = x[:240]
                    if len(x) > 192:
                        r, c = e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, sep)
                    else:
                        r, c = x, False
                    docs.append(list(r)); changed += c
                    ref.append(None if c else w192.get((q, d)))
                f.write(json.dumps({"set": s, "qid": q, "q": qtok(t), "keys": ds, "docs": docs, "ref": ref}) + "\n")
                n += 1
    print(json.dumps({"requests": n, "changed_pairs": changed}))


def web(res, out):
    R = Path(res)
    queries = dict(l.rstrip("\n").split("\t", 1) for l in open(R / "dev.tsv", encoding="utf-8"))
    order = {}
    for l in open(R / "requests.tsv"):
        q, ps = l.rstrip("\n").split("\t")
        order[q] = ps.split()
    sel = {}
    with gzip.open(R / "selected-dev.txt.gz", "rt") as g:
        for l in g:
            q, p, _, *ids = l.split()
            sel[(q, p)] = [int(x) for x in ids]
    n = 0
    with open(out, "w") as f:
        for q, ps in order.items():
            f.write(json.dumps({"set": "web", "qid": q, "q": qtok(queries[q]), "keys": ps, "docs": [sel[(q, p)] for p in ps]}) + "\n")
            n += 1
    print(json.dumps({"requests": n, "pairs": sum(len(v) for v in order.values())}))


def syn(out, n="200"):
    """judge_bench.py's synthetic rows as requests: 29 query and 192 document ids drawn at random, every row full."""
    import numpy as np
    rng = np.random.default_rng(10101)
    with open(out, "w") as f:
        for i in range(int(n)):
            q = rng.integers(1000, 29000, 29).tolist()
            docs = [rng.integers(1000, 29000, 192).tolist() for _ in range(160)]
            f.write(json.dumps({"set": "syn", "qid": f"s{i}", "q": q, "keys": list(range(160)), "docs": docs}) + "\n")
    print(json.dumps({"requests": int(n)}))


def chunk(src, out, size):
    """Architecture 2's microbatches: each request split into consecutive pieces of SIZE candidates."""
    size, n = int(size), 0
    with open(out, "w") as f:
        for l in open(src):
            r = json.loads(l)
            for i in range(0, len(r["docs"]), size):
                f.write(json.dumps({"set": r["set"], "qid": f"{r['qid']}#{i // size}", "q": r["q"], "keys": r["keys"][i:i + size],
                                    "docs": r["docs"][i:i + size]}) + "\n")
                n += 1
    print(json.dumps({"microbatches": n}))


if __name__ == "__main__":
    {"doc": doc, "pass": passages, "web": web, "chunk": chunk, "syn": syn}[sys.argv[1]](*sys.argv[2:])
