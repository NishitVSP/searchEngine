"""E10-ADDENDUM section 5: W's prefix length. `fineweb OUT`: top-10 overlap with 480 and pages with no query word in
the prefix (no judgments). `docs OUT`: nDCG@10 per prefix on TREC DL 2019/2020 documents and the 96-token gate.
"""

import json
import re
import sys
from pathlib import Path

mode, out = sys.argv[1], Path(sys.argv[2])
PREFIXES = (96, 192, 480)


def runs(path):
    by = {}
    for l in open(path):
        qid, _, d, r, *_ = l.split()
        by.setdefault(qid, []).append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


if mode == "fineweb":
    from transformers import AutoTokenizer
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import e10_models as em
    tok = AutoTokenizer.from_pretrained(em.JUDGE, revision=em.JUDGE_REV)
    r = {p: runs(out / f"W-{p}.trec") for p in PREFIXES}
    ov = {p: sum(len(set(r[p][q][:10]) & set(r[480][q][:10])) / 10 for q in r[480]) / len(r[480]) for p in PREFIXES}
    q = dict(l.rstrip("\n").split("\t", 1) for l in open(out / "q.tsv", encoding="utf-8"))
    text = {}
    for l in open(out / "texts.jsonl", encoding="utf-8"):
        o = json.loads(l)
        text[str(o["id"])] = o["text"]
    stop = {"what", "how", "the", "is", "of", "a", "an", "in", "to", "for", "and", "does", "do", "are", "was", "who",
            "when", "where", "which", "why", "can", "on", "with", "by", "from", "at", "as", "be", "it", "or", "that"}
    words = {qid: {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in stop} for qid, t in q.items()}
    miss = {}
    pages = runs(out / "W-480.trec")
    for p in PREFIXES:
        n = m = 0
        for qid, docs in pages.items():
            for d in docs:
                pre = tok.decode(tok(text[d][:12000], add_special_tokens=False)["input_ids"][:p]).lower()
                n += 1
                m += not (words[qid] & set(re.findall(r"[a-z0-9]+", pre)))
        miss[p] = m / n
    bench = {p: json.loads((out / f"bench-{p}.json").read_text())["pairs_per_s_median"] for p in PREFIXES if (out / f"bench-{p}.json").exists()}
    print("| Prefix | Top-10 overlap with 480 | Candidates with no query word in the prefix | Judge pairs/s (RTX 3050) |\n|---:|---:|---:|---:|")
    for p in PREFIXES:
        print(f"| {p} | {ov[p]:.1%} | {miss[p]:.1%} | {bench.get(p, float('nan')):,.0f} |")
    print(f"\nPrediction (addendum): 96 vs 480 top-10 overlap 60-95%: {'held' if 0.60 <= ov[96] <= 0.95 else '**missed**'}.")
    (out / "summary.json").write_text(json.dumps({"overlap": ov, "no_query_word": miss, "pairs_per_s": bench}, indent=1))
else:
    q = {(s, p): json.loads((out / f"{s}.W-{p}.quality.json").read_text())["nDCG@10"] for s in ("dl19", "dl20") for p in PREFIXES}
    b = {s: json.loads((out / f"{s}.bm25.quality.json").read_text())["nDCG@10"] for s in ("dl19", "dl20")}
    print("nDCG@10 on TREC DL document queries, all 3.2M MS MARCO documents, BM25 top 160 re-ranked by MiniLM.\n")
    print("| Set | BM25 | W, 96 | W, 192 | W, 480 | 96 vs 192 | 96 vs 480 |\n|---|---:|---:|---:|---:|---:|---:|")
    ok = True
    for s in ("dl19", "dl20"):
        d1, d2 = q[(s, 96)] - q[(s, 192)], q[(s, 96)] - q[(s, 480)]
        ok &= d1 >= -0.010 and d2 >= -0.010
        print(f"| {s} | {b[s]:.4f} | {q[(s, 96)]:.4f} | {q[(s, 192)]:.4f} | {q[(s, 480)]:.4f} | {d1:+.4f} | {d2:+.4f} |")
    pred = all(0 <= q[(s, 480)] - q[(s, 96)] <= 0.04 for s in ("dl19", "dl20"))
    print(f"\nPrediction (addendum): 96 loses 0-0.04 to 480 on each set: {'held' if pred else '**missed**'}.")
    print(f"Gate: 96 loses at most 0.010 to every longer prefix on both sets -> **{'ACCEPT 96' if ok else 'REJECT 96'}**.")
    (out / "summary.json").write_text(json.dumps({"ndcg": {f"{s}-{p}": v for (s, p), v in q.items()}, "bm25": b, "accept_96": ok}, indent=1))
