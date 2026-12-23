"""E13h (E13-RESULTS.md, "E13h"): E13g end to end on the 105M-page Stage 5 shard indexes.

  fineweb_stream.py ... | e13c.py tokens DOCS_BIN OUT.setk     one shard's stored E13g tokens, in the index's doc order
  e13c.py inputs IDX RUN.trec QUERY_TERMS.jsonl QUERIES.tsv OUT_DIR   requests.tsv, qterms.jsonl, vocab.txt
  e13c.py report RESULTS_DIR                                       summary.json + summary.md

tokens: each page's stored tokens are exactly E13g's, tok(text[:12000], add_special_tokens=False)["input_ids"][:240].
To save time a page is first tokenized only up to the last whitespace before character 3,000: the tokenizer splits on
whitespace first, so those tokens are a prefix of the full ones, and when there are at least 240 of them the first 240
are identical. Shorter results are tokenized again from the full 12,000 characters. Every 50th page is also tokenized
in full and compared; any difference stops the run.

inputs: the query terms and IDF exactly as e13_rust_check.py builds them (python stems of the query; df from
se e10-analyze on the same index; N = the index's docs), and each query's W top 160 as global page ids.
"""
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
KEEP, CUT, FULL, CHECK_EVERY = 240, 3000, 12000, 50
WS = re.compile(r"\s")


def tokens(docs_bin, out):
    from transformers import AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    ext = np.fromfile(docs_bin, dtype="<u8")
    pos = {int(e): i for i, e in enumerate(ext)}
    seqs = [None] * len(ext)
    batch, ids = [], []
    st = {"streamed": 0, "short_first_pass": 0, "retokenized": 0, "checked": 0, "check_mismatch": 0}

    def short(t):
        if len(t) <= CUT:
            return t
        m = None
        for m in WS.finditer(t, 0, CUT):
            pass
        return t[:m.start()] if m else t

    def flush():
        texts = [t[:FULL] for t in batch]
        first = tok([short(t) for t in texts], add_special_tokens=False)["input_ids"]
        redo = [i for i, (t, e) in enumerate(zip(texts, first)) if len(e) < KEEP and len(short(t)) < len(t)]
        full = dict(zip(redo, tok([texts[i] for i in redo], add_special_tokens=False)["input_ids"])) if redo else {}
        chk = [i for i, d in enumerate(ids) if pos[d] % CHECK_EVERY == 0 and i not in full]
        ref = dict(zip(chk, tok([texts[i] for i in chk], add_special_tokens=False)["input_ids"])) if chk else {}
        st["retokenized"] += len(redo)
        st["checked"] += len(chk)
        for i, (d, e) in enumerate(zip(ids, first)):
            e = full.get(i, e)[:KEEP]
            if i in ref and ref[i][:KEEP] != e:
                st["check_mismatch"] += 1
            seqs[pos[d]] = np.asarray(e, dtype="<u2")
        batch.clear(); ids.clear()

    for line in sys.stdin.buffer:
        r = json.loads(line)
        st["streamed"] += 1
        if r["id"] in pos:
            ids.append(r["id"]); batch.append(r["text"])
            if len(batch) == 2048:
                flush()
    flush()
    import os
    st["missing"] = sum(s is None for s in seqs)
    if os.environ.get("ALLOW_MISSING") == "1":  # smoke runs stream a limited number of pages
        seqs = [s if s is not None else np.zeros(0, dtype="<u2") for s in seqs]
    else:
        assert st["missing"] == 0, f"{st['missing']} index pages have no text"
    assert st["check_mismatch"] == 0, f"{st['check_mismatch']} shortened tokenizations differ from the full ones"
    with open(out, "wb") as f:
        f.write(b"SETK" + struct.pack("<I", len(seqs)))
        for s in seqs:
            f.write(bytes([len(s)]) + s.tobytes())
    st.update(pages=len(seqs), tokens=int(sum(len(s) for s in seqs)))
    print(json.dumps(st))


def inputs(idx, run, qterms, queries, out):
    from transformers import AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    import e13
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    n = json.loads((Path(idx) / "meta.json").read_text())["docs"]
    ext = np.fromfile(Path(idx) / "docs.bin", dtype="<u8")
    order = np.argsort(ext, kind="stable"); srt = ext[order]
    df = {}
    for l in open(qterms, encoding="utf-8"):
        for s in json.loads(l)["stems"]:
            df[s["stem"]] = s["df"]
    qs = dict(l.rstrip("\n").split("\t", 1) for l in open(queries, encoding="utf-8"))
    by = {}
    for l in open(run):
        q, _, d, r, *_ = l.split()
        by.setdefault(q, []).append((int(r), int(d)))
    with open(out / "qterms.jsonl", "w", encoding="utf-8") as f:
        for q, t in qs.items():
            stems = {s for w in e13.lex_tokens(t) if w not in e13.STOP for s in [e13.STEM.stemWord(w)] if not e13.PUNCT.match(s)}
            f.write(json.dumps({"qid": q, "terms": [[s, e13.bm25_idf(df.get(s, 1), n)] for s in sorted(stems)]}) + "\n")
    lens = []
    with open(out / "requests.tsv", "w") as f:
        for q, v in by.items():
            e = np.array([d for _, d in sorted(v)][:160], dtype=np.uint64)
            p = np.searchsorted(srt, e)
            assert (srt[p] == e).all()
            f.write(q + "\t" + " ".join(str(int(x)) for x in order[p]) + "\n")
            lens.append(len(e))
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    (out / "vocab.txt").write_text("\n".join(tok.convert_ids_to_tokens(list(range(tok.vocab_size)))) + "\n", encoding="utf-8")
    print(json.dumps({"docs": n, "queries": len(qs), "requests": len(lens), "pairs": int(sum(lens)), "min_depth": min(lens)}))


def report(res):
    """Medians over repetitions of each (cap, mode) group's selection timings, and the search timings beside them."""
    res = Path(res)
    groups = {}
    for p in sorted(res.glob("S-*.json")):
        _, cap, mode, _ = p.stem.split("-")           # S-<cap>-<mode>-r<rep>
        groups.setdefault((cap, mode), []).append(json.loads(p.read_text()))
    med = lambda v: float(np.median(v))
    rows = []
    for (cap, mode), v in sorted(groups.items()):
        rows.append({"cap": cap, "mode": mode, "reps": len(v), "requests": v[0]["requests"], "pairs": v[0]["pairs"], "changed": v[0]["changed"],
                     "total_ms_mean": med([x["total_ms"]["mean"] for x in v]), "total_ms_p50": med([x["total_ms"]["p50"] for x in v]),
                     "total_ms_p99": med([x["total_ms"]["p99"] for x in v]),
                     "gather_decode_ms_mean": med([x["decode_ms_per_request"] for x in v]), "gather_decode_ms_p99": med([x["decode_ms"]["p99"] for x in v]),
                     "select_ms_mean": med([x["select_ms_per_request"] for x in v]), "select_ms_p99": med([x["select_ms"]["p99"] for x in v])})
    search = {}
    for p in sorted(res.glob("W-*.json")):
        _, cap, mode, _ = p.stem.split("-")
        search.setdefault(cap, []).append(json.loads(p.read_text()))
    out = {"select": rows, "search": search}
    (res / "summary.json").write_text(json.dumps(out, indent=1))
    lines = ["| RAM cap | Read mode | Reps | Requests | Gather + decode mean / p99 ms | Selection mean / p99 ms | Total p50 / p99 ms |",
             "|---|---|---:|---:|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['cap']} | {r['mode']} | {r['reps']} | {r['requests']} | {r['gather_decode_ms_mean']:.2f} / {r['gather_decode_ms_p99']:.2f} | "
                     f"{r['select_ms_mean']:.2f} / {r['select_ms_p99']:.2f} | {r['total_ms_p50']:.2f} / {r['total_ms_p99']:.2f} |")
    (res / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    {"tokens": tokens, "inputs": inputs, "report": report}[sys.argv[1]](*sys.argv[2:])
