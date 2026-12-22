"""E11.4 B: the cross-shard lexical feedback selector (E10-REVIEW.md section 6), before any neural judging.

usage: e11_select.py RESULTS TEXTS OUT [--size full] [--files-per-shard 5]

RESULTS  e10-wr-v2 results: runs/pool320{mode}-{size}-{set}.trec, runs/{mode}160-{size}-{set}.trec, {set}.tsv, {set}.qrels
TEXTS    JSONL {"id": N, "text": ...} covering every pooled passage (the workflow's all-texts.jsonl)
OUT      writes e11-{mode}-{size}-{set}.trec, abl-{mode}-{size}-{set}.trec (160 per query), summary.md, summary.json

Interpretation, fixed before the selector was run (E10-RESULTS.md, "E11.4 B"):
- prefix: the first 96 MiniLM WordPieces of the passage (what W judges), whole words rebuilt by joining "##" pieces;
- lexical tokens: the engine analyzer's tokens (python port of crates/se/src/analysis.rs) before stopword removal;
  the +-5 window counts these positions; terms are stopped and Porter2-stemmed as in the engine;
- query terms: the query's distinct analyzed terms; fewer than two -> W unchanged;
- contextual terms z: not a query term, not a stopword, not all digits, raw token of 3+ characters;
- normalized prefix: the prefix's token sequence; feedback (ranks 1-32) and background (65-96) keep the
  highest-ranked copy of each, and copies of the candidate's own normalized prefix never count for it;
- h_s(z), b_s(z): feedback / background documents outside shard s with z within 5 tokens of a query term;
- support: two feedback documents on distinct shards, both outside s, one with z near query term a, the other near b != a;
- ablation: the same counts over all shards and no support condition (same query-level fallback);
- shard of a passage: its corpus file (id >> 40) // files per shard.
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import snowballstemmer
from transformers import AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402

PREFIX, LOCAL, POOL, PROTECT, FEED, BG, WIN, REPL, DEPTH = 96, 160, 320, 128, (0, 32), (64, 96), 5, 32, 160
STOP = {"a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "if", "in", "into", "is", "it", "no", "not", "of",
        "on", "or", "such", "that", "the", "their", "then", "there", "these", "they", "this", "to", "was", "will", "with"}
WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*")
STEM = snowballstemmer.stemmer("english")
SETS = ("dl21", "dl22")


def tokens(text):
    """The engine's tokens: alphanumeric runs, lowercased; inner apostrophes dropped, a final possessive 's removed."""
    out = []
    for m in WORD.finditer(text):
        parts = re.split(r"['\u2019]", m.group(0))
        if len(parts) > 1 and parts[-1].lower() == "s":
            parts = parts[:-1]
        t = "".join(parts).lower()
        if len(t.encode()) <= 64:
            out.append(t)
    return out


def analyze(text):
    """(raw tokens, terms) with terms[i] None for a stopword."""
    raw = tokens(text)
    return raw, [None if t in STOP else STEM.stemWord(t) for t in raw]


def eligible(raw, term, q):
    return term is not None and term not in q and not raw.isdigit() and len(raw) >= 3


def near(raw, terms, q):
    """z -> set of query terms that z occurs within WIN tokens of, in one prefix."""
    pos = [i for i, t in enumerate(terms) if t in q]
    out = {}
    if not pos:
        return out
    for j, (r, z) in enumerate(zip(raw, terms)):
        if not eligible(r, z, q):
            continue
        for i in pos:
            if abs(i - j) <= WIN:
                out.setdefault(z, set()).add(terms[i])
    return out


def read_run(path):
    by = {}
    for line in open(path):
        qid, _, d, r, *_ = line.split()
        by.setdefault(qid, []).append((int(r), int(d)))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


def read_qrels(path):
    g = {}
    for line in open(path):
        qid, _, d, rel = line.split()
        g.setdefault(qid, {})[int(d) if d.isdigit() else d] = int(rel)
    return g


def recall(pool, grade, qids, rel=2):
    vals = {}
    for q in qids:
        r = {d for d, v in grade.get(q, {}).items() if v >= rel}
        if r:
            vals[q] = len(r & set(pool.get(q, []))) / len(r)
    return vals


def oracle(pool, grade, qids):
    dcg = lambda xs: sum((2 ** x - 1) / math.log2(i + 2) for i, x in enumerate(xs))
    vals = {}
    for q in qids:
        g = grade.get(q, {})
        if not any(v > 0 for v in g.values()):
            continue
        ideal = dcg(sorted(g.values(), reverse=True)[:10])
        vals[q] = dcg(sorted((g.get(d, 0) for d in pool.get(q, [])), reverse=True)[:10]) / ideal if ideal else 0.0
    return vals


def select(pool, info, shard, q, ablate):
    """The 160 documents E11 (or its ablation) sends to the judge, and its replacement count."""
    if len(q) < 2:
        return pool[:DEPTH], 0
    def dedup(lo, hi):
        seen, out = set(), []
        for d in pool[lo:hi]:
            if info[d][0] not in seen:
                seen.add(info[d][0])
                out.append(d)
        return out
    feed, bg = dedup(*FEED), dedup(*BG)
    keyed = []
    for r, d in enumerate(pool[PROTECT:], PROTECT + 1):
        norm, nd = info[d]
        s = shard(d)
        fs = [f for f in feed if info[f][0] != norm and (ablate or shard(f) != s)]
        gs = [g for g in bg if info[g][0] != norm and (ablate or shard(g) != s)]
        c = 0.0
        for z in nd:
            h = sum(1 for f in fs if z in info[f][1])
            if not h:
                continue
            if not ablate:
                sup = [(shard(f), a) for f in fs if z in info[f][1] for a in info[f][1][z]]
                if not any(s1 != s2 and a1 != a2 for s1, a1 in sup for s2, a2 in sup):
                    continue
            b = sum(1 for g in gs if z in info[g][1])
            c = max(c, min(2.0, max(0.0, math.log2((1 + h) / (1 + b)))))
        keyed.append((r / 2 ** (c / 2), r, d))
    keyed.sort()
    out = pool[:PROTECT] + [d for _, _, d in keyed[:DEPTH - PROTECT]]
    return out, len(set(out) - set(pool[:DEPTH]))


def boot(diff, seed):
    rng = np.random.default_rng(seed)
    d = np.array(diff)
    b = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)])
    return float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("texts")
    ap.add_argument("out")
    ap.add_argument("--size", default="full")
    ap.add_argument("--files-per-shard", type=int, default=5)
    a = ap.parse_args()
    res, out = Path(a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    shard = lambda d: (d >> 40) // a.files_per_shard
    pools = {(m, s): read_run(res / "runs" / f"pool320{m}-{a.size}-{s}.trec") for m in ("full", "routed") for s in SETS}
    w160 = {(m, s): read_run(res / "runs" / f"{m}160-{a.size}-{s}.trec") for m in ("full", "routed") for s in SETS}
    want = {d for p in pools.values() for v in p.values() for d in v}
    text = {}
    with open(a.texts, encoding="utf-8") as f:
        for line in f:
            x = int(line[7:line.index(",")])
            if x in want:
                text[x] = json.loads(line)["text"]
    missing = want - set(text)
    print(f"{len(want):,} pooled passages, {len(missing)} without text", flush=True)
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    prefix = {}
    ids = sorted(text)
    for i in range(0, len(ids), 2048):
        chunk = ids[i:i + 2048]
        enc = tok([text[d][:12000] for d in chunk], add_special_tokens=False)["input_ids"]
        for d, e in zip(chunk, enc):
            words = []
            for t in tok.convert_ids_to_tokens(e[:PREFIX]):
                if t.startswith("##") and words:
                    words[-1] += t[2:]
                else:
                    words.append(t)
            prefix[d] = " ".join(words)
    print("prefixes rebuilt", flush=True)
    queries = {s: dict(l.rstrip("\n").split("\t", 1) for l in open(res / f"{s}.tsv", encoding="utf-8")) for s in SETS}
    grade = {s: read_qrels(res / f"{s}.qrels") for s in SETS}
    rep, rows = {}, []
    for (m, s), pool in pools.items():
        sel = {"W": {}, "E11": {}, "abl": {}}
        repl = {"E11": [], "abl": []}
        mism = 0
        qids = [q for q in pool if q in grade[s]]
        for q in qids:
            p = pool[q]
            if p[:DEPTH] != w160[(m, s)].get(q, [])[:DEPTH]:
                mism += 1
            _, qt = analyze(queries[s][q])
            qset = {t for t in qt if t is not None}
            info = {}
            for d in p:
                raw, terms = analyze(prefix.get(d, ""))
                info[d] = (" ".join(raw), near(raw, terms, qset))
            sel["W"][q] = p[:DEPTH]
            for k, abl in (("E11", False), ("abl", True)):
                sel[k][q], n = select(p, info, shard, qset, abl)
                repl[k].append(n)
        for k in ("E11", "abl"):
            with open(out / f"{'e11' if k == 'E11' else 'abl'}-{m}-{a.size}-{s}.trec", "w") as f:
                for q, docs in sel[k].items():
                    for i, d in enumerate(docs):
                        f.write(f"{q} Q0 {d} {i + 1} {DEPTH - i} {k}\n")
        r = {k: recall(v, grade[s], qids) for k, v in sel.items()}
        o = {k: oracle(v, grade[s], qids) for k, v in sel.items()}
        rq = sorted(r["W"])
        e = {
            "queries": len(qids), "w160_mismatch": mism,
            "R160": {k: float(np.mean(list(v.values()))) for k, v in r.items()},
            "oracle": {k: float(np.mean(list(v.values()))) for k, v in o.items()},
            "replaced_queries": {k: float(np.mean([n > 0 for n in v])) for k, v in repl.items()},
            "replacements": {k: float(np.mean(v)) for k, v in repl.items()},
            "replacements_raw": repl,
            "dR_ci": boot([r["E11"][x] - r["W"][x] for x in rq], 11 + len(rows)),
        }
        rep[f"{m}-{s}"] = e
        rows.append((m, s, e))
        print(m, s, json.dumps({k: e[k] for k in ("R160", "oracle", "replaced_queries", "replacements", "w160_mismatch")}), flush=True)
    full = {s: rep[f"full-{s}"] for s in SETS}
    g1 = all(full[s]["R160"]["E11"] - full[s]["R160"]["W"] >= 0.005 for s in SETS)
    g2 = all(full[s]["oracle"]["E11"] - full[s]["oracle"]["W"] >= -1e-12 for s in SETS)
    vs_abl = float(np.mean([full[s]["R160"]["E11"] - full[s]["R160"]["abl"] for s in SETS]))
    g3 = vs_abl >= 0.002
    rep["gates"] = {"recall": g1, "oracle": g2, "vs_ablation": vs_abl, "ablation": g3, "pass": g1 and g2 and g3}
    allrep = [n for s in SETS for n in full[s]["replacements_raw"]["E11"]]
    rep["predictions"] = {
        "replaced_queries": (float(np.mean([n > 0 for n in allrep])), 0.35, 0.75),
        "replacements": (float(np.mean(allrep)), 3, 14),
        "dR_dl21": (full["dl21"]["R160"]["E11"] - full["dl21"]["R160"]["W"], 0.003, 0.015),
        "dR_dl22": (full["dl22"]["R160"]["E11"] - full["dl22"]["R160"]["W"], 0.002, 0.012),
        "dR_routed_dl21": (rep["routed-dl21"]["R160"]["E11"] - rep["routed-dl21"]["R160"]["W"], 0.002, 0.015),
        "dR_routed_dl22": (rep["routed-dl22"]["R160"]["E11"] - rep["routed-dl22"]["R160"]["W"], 0.002, 0.015),
    }
    for e in rep.values():
        if isinstance(e, dict):
            e.pop("replacements_raw", None)
    (out / "summary.json").write_text(json.dumps(rep, indent=1))
    md = [f"E11.4 B at {a.size}: Recall@160 (grade >= 2) and oracle nDCG@10 of three equal-budget pools of 160; judged queries only.\n",
          "| Mode | Set | R@160 W | R@160 E11 | R@160 ablation | ΔR E11−W (95% CI) | oracle W | oracle E11 | oracle ablation | queries changed E11 / abl | replacements/query E11 / abl |",
          "|---|---|---:|---:|---:|---|---:|---:|---:|---|---|"]
    for m, s, e in rows:
        R, O, lo_hi = e["R160"], e["oracle"], e["dR_ci"]
        md.append(f"| {m} | {s} | {R['W']:.4f} | {R['E11']:.4f} | {R['abl']:.4f} | {R['E11'] - R['W']:+.4f} ({lo_hi[0]:+.4f}, {lo_hi[1]:+.4f}) | "
                  f"{O['W']:.4f} | {O['E11']:.4f} | {O['abl']:.4f} | {e['replaced_queries']['E11']:.0%} / {e['replaced_queries']['abl']:.0%} | "
                  f"{e['replacements']['E11']:.1f} / {e['replacements']['abl']:.1f} |")
    gt = rep["gates"]
    md += ["", f"First 160 of each working pool reproduce W: {sum(e['w160_mismatch'] for _, _, e in rows)} mismatching queries.", "",
           "Gates (full mode):",
           f"1. ΔR@160 ≥ +.005 on both sets: **{'pass' if gt['recall'] else 'FAIL'}**",
           f"2. no reduction in oracle nDCG@10 on either set: **{'pass' if gt['oracle'] else 'FAIL'}**",
           f"3. mean R@160 gain over the ablation ≥ +.002: {gt['vs_ablation']:+.4f} **{'pass' if gt['ablation'] else 'FAIL'}**",
           f"\n**E11.4 B: {'PASS, go to the judge test (C)' if gt['pass'] else 'FAIL, retire E11'}**", "",
           "| Prediction (E10-REVIEW E11.3) | Measured | Predicted | Held? |", "|---|---:|---|---|"]
    for k, (v, lo, hi) in rep["predictions"].items():
        md.append(f"| {k} | {v:+.4f} | {lo:+.3f} to {hi:+.3f} | {'yes' if lo <= v <= hi else '**no**'} |")
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
