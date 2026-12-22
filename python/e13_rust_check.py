"""Checks the Rust E13g selection (se e13-select) against python/e13.lead_plus_evidence on the frozen DL19/DL20
document candidates, and writes the Rust inputs.

usage: e13_rust_check.py EXPORT_DIR OUT_DIR    (writes pages.setk, vocab.txt, qterms.jsonl, requests.tsv, reference.txt)
       e13_rust_check.py --compare OUT_DIR RUST_OUTPUT
"""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if sys.argv[1] == "--compare":
    out = Path(sys.argv[2])
    ref = {tuple(l.split()[:2]): l.split()[2:] for l in open(out / "reference.txt")}
    got = {tuple(l.split()[:2]): l.split()[2:] for l in open(sys.argv[3])}
    assert set(ref) == set(got), "different pairs"
    diff = [k for k in ref if ref[k] != got[k]]
    chg = sum(v[0] == "1" for v in ref.values())
    print(json.dumps({"pairs": len(ref), "changed_python": chg, "changed_rust": sum(v[0] == "1" for v in got.values()),
                      "identical": len(ref) - len(diff), "different": len(diff), "first_differences": diff[:5]}))
    sys.exit(0)

from e10_models import JUDGE, JUDGE_REV  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402
import e13  # noqa: E402

X, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
SETS = ("dl19", "dl20")
N = json.loads((X / "index.json").read_text())["docs"]
tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
SEP = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
# the same frozen inputs and query terms as e13_eval.py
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
qidf = {}
for q, t in queries.items():
    stems = {s for w in e13.lex_tokens(t) if w not in e13.STOP for s in [e13.STEM.stemWord(w)] if not e13.PUNCT.match(s)}
    qidf[q] = {s: e13.bm25_idf(df.get(s, 1), N) for s in stems}
want = {d for s in SETS for v in runs[s].values() for d in v}
body = {}
for l in open(X / "texts.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r["id"] in want:
        t = r["text"]
        body[r["id"]] = t.split("\n", 1)[1] if "\n" in t else ""
docs = sorted(want)
page = {d: i for i, d in enumerate(docs)}
ids = {}
for i in range(0, len(docs), 512):
    chunk = docs[i:i + 512]
    for d, e in zip(chunk, tok([body[d][:12000] for d in chunk], add_special_tokens=False)["input_ids"]):
        ids[d] = e[:240]
with open(OUT / "pages.setk", "wb") as f:
    f.write(b"SETK" + struct.pack("<I", len(docs)))
    for d in docs:
        f.write(bytes([len(ids[d])]) + struct.pack(f"<{len(ids[d])}H", *ids[d]))
vocab = tok.convert_ids_to_tokens(list(range(tok.vocab_size)))
(OUT / "vocab.txt").write_text("\n".join(vocab) + "\n", encoding="utf-8")
with open(OUT / "qterms.jsonl", "w", encoding="utf-8") as f:
    for q in queries:
        f.write(json.dumps({"qid": q, "terms": [[t, w] for t, w in qidf[q].items()]}) + "\n")
with open(OUT / "requests.tsv", "w") as f, open(OUT / "reference.txt", "w") as g:
    for s in SETS:
        for q, ds in runs[s].items():
            f.write(q + "\t" + " ".join(str(page[d]) for d in ds) + "\n")
            for d in ds:
                p = tok.convert_ids_to_tokens(ids[d])
                r, c = e13.lead_plus_evidence(p, ids[d], qidf[q], SEP)
                g.write(f"{q} {page[d]} {int(c)} " + " ".join(map(str, r)) + "\n")
print(json.dumps({"pages": len(docs), "queries": len(queries), "requests": sum(len(v) for v in runs.values())}))
