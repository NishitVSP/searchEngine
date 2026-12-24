"""E19 v2 transfer (E19V2.md): the frozen E15 (D) and E19 (E) policies on MS MARCO v2 at 138M passages, 14 shards.

  e19v2.py budgets RT SHARD_DOCS SETS...     per shard: frozen-router scores/routes and both policies' budgets per query
                                            (features with this shard's own document count) -> RT/budgets-{D,E}-{set}.tsv
  e19v2.py compose RUNS RT SETS...           per shard: the per-config top-160 runs (A = 4, F = 16, G = 24, D and E = each
                                            query's chosen budget, H = whole shard) from the per-budget runs
  e19v2.py gather SHARDS OUT SETS...         merges each config across shards (top 160 by score), sums the shards' document
                                            frequencies for E13g's evidence selection, lists the (query, passage) pairs
  e19v2.py judge OUT TEXTS PART PARTS        MiniLM on E13g's inputs (240 stored tokens; lead 64 + "." + best 127-token span
                                            above 192), CPU, every PARTS-th pair from PART
  e19v2.py report OUT JUDGE                  quality, intervals, recall, oracle, budgets, gaps; historic BM25/FINAL controls
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (2, 4, 6, 8, 12, 16, 24)
CONFIGS = tuple(__import__("os").environ.get("E19V2_CONFIGS", "A,D,E,F,G,H,Q,Q30").split(","))   # Q, Q30: E21-Q, E21-Q30 (E21.md); Q3 (E23): Q + 3, searched per budget value
FIXED = {"A": 4, "F": 16, "G": 24}
K = 160


def read_run(p):
    by = defaultdict(list)
    for l in open(p):
        q, _, d, r, s, *_ = l.split()
        by[q].append((int(r), d, float(s)))
    return {q: sorted(v) for q, v in by.items()}


def budgets(rt, shard_docs, *sets):
    import e15 as E15
    import e19b
    rt = Path(rt)
    n_docs = int(shard_docs)
    pols = {"D": e19b.load_e15_policy(ROOT / "runs/phase15-e15"), "E": e19b.load_e19_policy(ROOT / "runs/phase19-e19")}
    out = {"n_docs": n_docs}
    for s in sets:
        E15.frozen(rt, s)                                    # rt/{s}.scores.jsonl and rt/{s}.route
        sc = {json.loads(l)["qid"]: json.loads(l)["scores"] for l in open(rt / f"{s}.scores.jsonl")}
        ft, _ = E15.R.load(rt, s, E15.NR)
        queries = dict(l.rstrip("\n").split("\t", 1) for l in open(rt / f"{s}.tsv", encoding="utf-8"))
        stems = {}
        for l in open(rt / f"{s}.qt.jsonl", encoding="utf-8"):
            r = json.loads(l)
            stems[r["qid"]] = [x["df"] for x in r["stems"]]
        for name, pol in pols.items():
            ch = {q: e19b.choose(pol, E15.features_of(sc[q], *ft[q], queries[q], stems.get(q, []), n_docs=n_docs))
                  for q in queries if q in sc and q in ft}
            with open(rt / f"budgets-{name}-{s}.tsv", "w") as f:
                for q, b in ch.items():
                    f.write(f"{q}\t{b}\n")
            out[f"{name}-{s}"] = {"queries": len(ch), "mean": float(np.mean(list(ch.values()))) if ch else None}
        spec21 = ROOT / "runs/phase21-e21/policies-e21.json"
        if spec21.exists():
            import e21
            spec = json.loads(spec21.read_text())
            feats = {q: E15.features_of(sc[q], *ft[q], queries[q], stems.get(q, []), n_docs=n_docs) for q in queries if q in sc and q in ft}
            for name, key in (("Q", "E21-Q"), ("Q30", "E21-Q30")):
                ch = e21.policy_choices(spec, key, feats, list(feats))
                with open(rt / f"budgets-{name}-{s}.tsv", "w") as f:
                    for q, b in ch.items():
                        f.write(f"{q}\t{b}\n")
                out[f"{name}-{s}"] = {"queries": len(ch), "mean": float(np.mean(list(ch.values()))) if ch else None}
    (rt / "budgets.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


def compose(runs, rt, *sets):
    runs, rt = Path(runs), Path(rt)
    for s in sets:
        per_b = {b: read_run(runs / f"b{b}-{s}.trec") for b in BUDGETS}
        choice = {}
        for name in ("D", "E", "Q", "Q30"):
            choice[name] = dict(l.split() for l in open(rt / f"budgets-{name}-{s}.tsv"))
        for c in CONFIGS:
            if c == "H" or (c not in FIXED and c not in choice):
                continue
            with open(runs / f"{c}-{s}.trec", "w") as f:
                qs = set(per_b[4])
                for q in sorted(qs):
                    b = FIXED.get(c) or int(choice[c].get(q, 4))
                    for r, d, sc in per_b[b].get(q, []):
                        f.write(f"{q} Q0 {d} {r} {sc:.6f} {c}\n")


def gather(shards, out, *sets):
    shards, out = Path(shards), Path(out)
    (out / "runs").mkdir(parents=True, exist_ok=True)
    dirs = sorted(p for p in shards.iterdir() if p.is_dir())
    n_total = 0
    df = defaultdict(lambda: defaultdict(int))              # (set, qid) -> stem -> summed df
    for d in dirs:
        n_total += json.loads((d / "budgets.json").read_text())["n_docs"]
        for s in sets:
            for l in open(d / f"{s}.qt.jsonl", encoding="utf-8"):
                r = json.loads(l)
                for x in r["stems"]:
                    df[f"{s}\t{r['qid']}"][x["stem"]] += x["df"]
    (out / "df.json").write_text(json.dumps({"n_docs": n_total, "df": {k: dict(v) for k, v in df.items()}}))
    pairs = set()
    for s in sets:
        judged = {l.split()[0] for l in open(out / f"{s}.qrels")}
        for c in CONFIGS:
            best = defaultdict(list)
            for d in dirs:
                for q, rows in read_run(d / "runs" / f"{c}-{s}.trec").items():
                    if q in judged:
                        best[q] += [(sc, int(x)) for _, x, sc in rows]
            with open(out / "runs" / f"{c}-{s}.trec", "w") as f:
                for q, rows in best.items():
                    for r, (sc, x) in enumerate(sorted(rows, key=lambda t: (-t[0], t[1]))[:K]):
                        f.write(f"{q} Q0 {x} {r + 1} {sc:.6f} {c}\n")
                        pairs.add((s, q, str(x)))
    with open(out / "pairs.tsv", "w") as f:
        for p in sorted(pairs):
            f.write("\t".join(p) + "\n")
    print(json.dumps({"shards": len(dirs), "n_docs": n_total, "pairs": len(pairs)}))


def judge(out, texts, part, parts):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    import e13
    from e10_models import JUDGE, JUDGE_REV
    out = Path(out)
    part, parts = int(part), int(parts)
    torch.set_num_threads(int(__import__('os').environ.get('JUDGE_THREADS', '4')))
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    dev_ = __import__('os').environ.get('JUDGE_DEVICE', 'cpu')            # E26: one backend per compared set
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to(dev_)
    bs_ = int(__import__('os').environ.get('JUDGE_BATCH', '32'))
    sep = tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    D = json.loads((out / "df.json").read_text())
    N, df = D["n_docs"], D["df"]
    todo = [l.rstrip("\n").split("\t") for l in open(out / "pairs.tsv")][part::parts]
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
    rows = []
    for s, q, d in todo:
        t = qtext[(s, q)]
        sdf = df.get(f"{s}\t{q}", {})
        qidf = {st: e13.bm25_idf(sdf.get(st, 1), N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
        x = tok(text[d][:12000], add_special_tokens=False)["input_ids"][:240]
        di = list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, sep)[0]) if len(x) > 192 else x
        qi = tok(t, add_special_tokens=False)["input_ids"][:29]
        rows.append((s, q, d, [CLS] + qi + [SEP] + di + [SEP], len(qi)))
    with open(out / f"judge-{part}.tsv", "w") as f, torch.inference_mode():
        for i in range(0, len(rows), bs_):
            b = rows[i:i + bs_]
            n = max(len(r[3]) for r in b)
            ids = np.zeros((len(b), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
            for j, (_, _, _, row, lq) in enumerate(b):
                ids[j, :len(row)] = row; m[j, :len(row)] = 1; ty[j, lq + 2:len(row)] = 1
            lg = model(input_ids=torch.from_numpy(ids).to(dev_), attention_mask=torch.from_numpy(m).to(dev_),
                       token_type_ids=torch.from_numpy(ty).to(dev_)).logits.float().squeeze(-1).tolist()
            for (s, q, d, _, _), z in zip(b, lg):
                f.write(f"{s}\t{q}\t{d}\t{z:.6f}\n")
    print(f"judged {len(rows):,} pairs (part {part} of {parts})", flush=True)


def boot(d, seed=7):
    g = np.random.default_rng(seed)
    bs = [d[g.integers(0, len(d), len(d))].mean() for _ in range(10000)]
    return [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]


def report(out, judge_file, *sets):
    """sets may start with "label=N" (a ladder size, e.g. label=n3000000) to compare with that size's historic controls."""
    import ir_measures
    from ir_measures import nDCG
    out = Path(out)
    logit = {}
    for l in open(judge_file):
        s, q, d, z = l.split()
        logit[(s, q, d)] = float(z)
    label = "full"
    if sets and sets[0].startswith("label="):
        label, sets = sets[0].split("=", 1)[1], sets[1:]
    hp = ROOT / ("runs/phase10-e10/wr-v2/summary.json" if label == "full" else "runs/phase10-e10/wr-v2-ladder/summary.json")
    hist = {k.replace(f"{label}-", "full-"): v for k, v in json.loads(hp.read_text())["quality"].items() if k.startswith(f"{label}-")}
    res = {"label": label, "historic_W96_judge": hist}
    for i, s in enumerate(sets or ("dl21", "dl22")):
        qrels = list(ir_measures.read_trec_qrels(str(out / f"{s}.qrels")))
        rel = defaultdict(dict)
        for r in qrels:
            rel[r.query_id][r.doc_id] = r.relevance
        per, rec = {}, {}
        for c in CONFIGS:
            run = read_run(out / "runs" / f"{c}-{s}.trec")
            judged = []
            ideal = []
            bm25 = []
            for q, rows in run.items():
                ds = [d for _, d, _ in rows][:K]
                o = sorted(range(len(ds)), key=lambda j: (-logit[(s, q, ds[j])], j))
                judged += [ir_measures.ScoredDoc(q, ds[j], float(len(ds) - k)) for k, j in enumerate(o)]
                ideal += [ir_measures.ScoredDoc(q, d, float(rel[q].get(d, 0)) + 1e-6 * (len(ds) - j)) for j, d in enumerate(ds)]
                bm25 += [ir_measures.ScoredDoc(q, d, float(len(ds) - j)) for j, d in enumerate(ds)]
            qs = sorted({r.query_id for r in qrels} & set(run))
            pj = {m.query_id: m.value for m in ir_measures.iter_calc([nDCG @ 10], qrels, judged)}
            po = {m.query_id: m.value for m in ir_measures.iter_calc([nDCG @ 10], qrels, ideal)}
            pb = {m.query_id: m.value for m in ir_measures.iter_calc([nDCG @ 10], qrels, bm25)}
            per[c] = np.array([pj.get(q, 0.0) for q in qs])
            nrel = {q: sum(v >= 2 for v in rel[q].values()) for q in qs}
            rec[c] = {"quality": float(per[c].mean()), "oracle": float(np.mean([po.get(q, 0.0) for q in qs])),
                      "bm25_order": float(np.mean([pb.get(q, 0.0) for q in qs])),
                      "recall160": float(np.mean([sum(rel[q].get(d, 0) >= 2 for _, d, _ in run[q][:K]) / nrel[q] for q in qs if nrel[q]])),
                      "queries": len(qs)}
        if "Q3" in per:
            d = per["Q3"] - per["Q"]
            rec["Q3"]["minus_Q"] = float(d.mean())
            rec["Q3"]["minus_Q_ci95"] = boot(d)
        for x in ("E", "Q", "Q30"):
            for a in ("A", "D", "H"):
                d = per[x] - per[a]
                rec[x][f"minus_{a}"] = float(d.mean())
                rec[x][f"minus_{a}_ci95"] = boot(d)
        if s in ("dl21", "dl22"):
            rec["E"]["minus_FINAL_routed_historic"] = rec["E"]["quality"] - hist["full-Frouted"][("dl21", "dl22").index(s)]
        rec["E"]["minus_BM25_exhaustive"] = rec["E"]["quality"] - rec["H"]["bm25_order"]
        rec["E"]["gap_whole_index"] = rec["H"]["quality"] - rec["E"]["quality"]
        res[s] = rec
        print(s, json.dumps({c: round(v["quality"], 4) for c, v in rec.items()}), flush=True)
    (out / "e19v2.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"budgets": budgets, "compose": compose, "gather": gather, "judge": judge, "report": report}[sys.argv[1]](*sys.argv[2:])
