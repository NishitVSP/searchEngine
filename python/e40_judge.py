"""E40 / E39 (26A): judge the changed rows with the 24E v1 judge path (MiniLM-L6 fbf9045, fp32, the e19v2 assembly via
e27_v1.tokens / e27_v1.judge), reusing cached logits only after a direct-rescore validation, then score the arms.

  e40_judge.py prep SET WORK         pairs for R, N, C, P, B, H of SET-lists.json.gz; texts from the cached v1 texts and,
                                     for the rest, the local v1 passage store (zstd -dc, read-only; nothing downloaded)
  e40_judge.py validate SET WORK     >= 300 cached pairs in 100 full R lists rescored directly: max |dlogit| and top ten
  e40_judge.py score SET WORK OUT    MRR@10 per arm per query (logit order, ties by list position), paired bootstrap
Offline only: HF_HUB_OFFLINE=1 and TRANSFORMERS_OFFLINE=1 are forced before any model import.
"""
import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import gzip  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402
from random import Random  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
HOME = Path.home()
E27 = HOME / "se-runs/e27"
ARMS = ("R", "N", "C", "P", "B", "H")


def lists_of(set_):
    return json.load(gzip.open(HOME / f"se-runs/e40/out/{set_}-lists.json.gz", "rt"))


E26 = HOME / "se-runs/e26/v1"


def src_of(set_):
    """(query tsv, df.json, text files, cache judge files) for a set."""
    if set_.startswith("t2k"):
        return E27 / f"{set_}.tsv", E27 / "judge/df.json", [E27 / "judge/texts.jsonl"], [E27 / "judge/judge.tsv"]
    return (E26 / f"{set_}.tsv", E26 / "judge/df.json", [E26 / "judge/texts.jsonl", E27 / "judge/texts.jsonl"],
            sorted((E26 / "judge").glob("judge-*.tsv")) + [E27 / "judge/judge.tsv"])


def prep_missing(set_, work):
    """Held-out sets: cached logits copied out; only the missing pairs (plus the 100 validation lists) tokenized."""
    W = Path(work); W.mkdir(parents=True, exist_ok=True); (W / "cache").mkdir(exist_ok=True)
    tsv, dfj, texts, caches = src_of(set_)
    L = lists_of(set_)
    need = {(q, str(d)) for q, v in L.items() for a in ARMS for d in v[a]}
    val = {(q, str(d)) for q in sorted(L)[:100] for d in L[q]["R"]}
    hit = {}
    for f in caches:
        for l in open(f):
            s, q, d, z = l.split()
            if s == set_ and (q, d) in need:
                hit[(q, d)] = z
    with open(W / "judge-cached.tsv", "w") as f:
        for (q, d), z in hit.items():
            f.write(f"{set_}\t{q}\t{d}\t{z}\n")
    todo = sorted((need - set(hit)) | val)
    with open(W / "pairs.tsv", "w") as f:
        for q, d in todo:
            f.write(f"{set_}\t{q}\t{d}\n")
    want = {d for _, d in todo}
    have = set()
    with open(W / "texts.jsonl", "w", encoding="utf-8") as fo:
        for tf in texts:
            for l in open(tf, encoding="utf-8"):
                o = json.loads(l)
                if str(o["id"]) in want and str(o["id"]) not in have:
                    fo.write(l if l.endswith("\n") else l + "\n"); have.add(str(o["id"]))
        rest = want - have
        if rest:
            p = subprocess.Popen(["zstd", "-dc", str(HOME / "se-data/msmarco/passages.jsonl.zst")], stdout=subprocess.PIPE, text=True)
            for l in p.stdout:
                i = l.find('"id": ')
                pid = l[i + 6:l.find(",", i)].strip()
                if pid in rest:
                    fo.write(l); have.add(pid); rest.discard(pid)
                    if not rest:
                        break
            p.kill()
    assert not (want - have), f"{len(want - have)} passages missing"
    shutil.copy(dfj, W / "df.json")
    shutil.copy(tsv, W / f"{set_}.tsv")
    print(json.dumps({"needed": len(need), "cached": len(hit), "to_score": len(todo), "validation_pairs": len(val)}))


def prep(set_, work):
    W = Path(work); W.mkdir(parents=True, exist_ok=True); (W / "cache").mkdir(exist_ok=True)
    L = lists_of(set_)
    pairs = sorted({(set_, q, str(d)) for q, v in L.items() for a in ARMS for d in v[a]})
    with open(W / "pairs.tsv", "w") as f:
        for p in pairs:
            f.write("\t".join(p) + "\n")
    need = {d for _, _, d in pairs}
    have = set()
    with open(W / "texts.jsonl", "w", encoding="utf-8") as fo:
        for l in open(E27 / "judge/texts.jsonl", encoding="utf-8"):
            o = json.loads(l)
            if str(o["id"]) in need and str(o["id"]) not in have:
                fo.write(l if l.endswith("\n") else l + "\n"); have.add(str(o["id"]))
        rest = need - have
        if rest:
            p = subprocess.Popen(["zstd", "-dc", str(HOME / "se-data/msmarco/passages.jsonl.zst")], stdout=subprocess.PIPE, text=True)
            for l in p.stdout:
                i = l.find('"id": ')
                j = l.find(",", i)
                pid = l[i + 6:j].strip()
                if pid in rest:
                    fo.write(l); have.add(pid); rest.discard(pid)
                    if not rest:
                        break
            p.kill()
    assert not (need - have), f"{len(need - have)} passages missing from the local stores"
    shutil.copy(E27 / "judge/df.json", W / "df.json")
    shutil.copy(E27 / f"{set_}.tsv", W / f"{set_}.tsv")
    c = W / "cache/judge-e27.tsv"
    if not c.exists():
        os.symlink(E27 / "judge/judge.tsv", c)
    print(json.dumps({"pairs": len(pairs), "passages": len(need)}))


def logits(W):
    """Cached logits first, then the pairs scored here (identical by the validation)."""
    z = {}
    for name in ("judge-cached.tsv", "judge.tsv"):
        p = Path(W) / name
        if p.exists():
            for l in open(p):
                s, q, d, v = l.split()
                if name == "judge.tsv" or (q, d) not in z:
                    z[(q, d)] = float(v)
    return z


def validate_heldout(set_, work):
    """Fresh logits of the 100 validation lists (scored here with no cache) against the cached logits."""
    W = Path(work)
    L = lists_of(set_)
    fresh, cached = {}, {}
    for name, dst in (("judge.tsv", fresh), ("judge-cached.tsv", cached)):
        for l in open(W / name):
            s, q, d, v = l.split()
            dst[(q, d)] = float(v)
    worst, lists, pairs, same = 0.0, 0, 0, 0
    for q in sorted(L)[:100]:
        ids = [str(d) for d in L[q]["R"]]
        both = [d for d in ids if (q, d) in cached]
        if len(both) != len(ids):
            continue
        worst = max(worst, max(abs(fresh[(q, d)] - cached[(q, d)]) for d in ids))
        top = lambda zz: [d for _, _, d in sorted((-zz[(q, d)], i, d) for i, d in enumerate(ids))[:10]]
        same += int(top(fresh) == top(cached)); lists += 1; pairs += len(ids)
    res = {"lists": lists, "pairs": pairs, "max_abs_logit_delta": worst, "identical_top10_lists": same,
           "pass": pairs >= 300 and lists >= 100 and worst <= 1e-4 and same == lists}
    (W / "validate.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def validate(set_, work):
    """Direct rescoring (no cache) of every pair in 100 full R lists, against the cached logits used by the score."""
    import pickle
    import numpy as np
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    W = Path(work)
    L = lists_of(set_)
    qs = sorted(L)[:100]
    toks = pickle.load(open(W / "tokens.pkl", "rb"))
    # the logits the score uses (cache hits plus pairs scored here), rescored directly for 100 full R lists
    cache = {}
    qset = set(qs)
    for l in open(W / "judge.tsv"):
        s, q, d, v = l.split()
        if s == set_ and q in qset:
            cache[(q, d)] = float(v)
    reused = set()
    for l in open(E27 / "judge/judge.tsv"):
        s, q, d, _ = l.split()
        if s == set_ and q in qset:
            reused.add((q, d))
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to("cuda")
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    worst, pairs, same_top, lists_full = 0.0, 0, 0, 0
    for q in qs:
        ids = [str(d) for d in L[q]["R"]]
        if not all((q, d) in cache for d in ids):
            continue
        rows = [[CLS] + toks[(set_, q, d)][0].tolist() + [SEP] + toks[(set_, q, d)][1].tolist() + [SEP] for d in ids]
        out = []
        with torch.inference_mode():
            for i in range(0, len(rows), 128):
                b = rows[i:i + 128]
                n = max(len(r) for r in b)
                x = np.zeros((len(b), n), dtype=np.int64); m = np.zeros_like(x); t = np.zeros_like(x)
                for j, (d, r) in enumerate(zip(ids[i:i + 128], b)):
                    x[j, :len(r)] = r; m[j, :len(r)] = 1; t[j, len(toks[(set_, q, d)][0]) + 2:len(r)] = 1
                out += model(input_ids=torch.from_numpy(x).cuda(), attention_mask=torch.from_numpy(m).cuda(),
                             token_type_ids=torch.from_numpy(t).cuda()).logits.float().squeeze(-1).tolist()
        worst = max(worst, max(abs(a - cache[(q, d)]) for a, d in zip(out, ids)))
        pairs += len(ids); lists_full += 1
        top = lambda sc: [d for _, _, d in sorted(zip([-v for v in sc], range(len(ids)), ids))[:10]]
        same_top += int(top(out) == top([cache[(q, d)] for d in ids]))
    res = {"lists": lists_full, "pairs": pairs, "reused_cache_pairs_checked": sum((q, str(d)) in reused for q in qs for d in L[q]["R"]),
           "max_abs_logit_delta": worst, "identical_top10_lists": same_top,
           "pass": pairs >= 300 and lists_full >= 100 and worst <= 1e-4 and same_top == lists_full}
    (W / "validate.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def mrr10(order, pos):
    for i, d in enumerate(order[:10]):
        if d in pos:
            return 1.0 / (i + 1)
    return 0.0


def graded(qrels):
    rel = {}
    for l in open(qrels):
        q, _, d, g = l.split()[:4]
        rel.setdefault(q, {})[int(d)] = int(g)
    return rel


def ndcg10(order, rel):
    """24E's evaluate_prefix: trec (linear) gains, the whole query's ideal."""
    from math import log2
    dcg = lambda xs: sum(x / log2(j + 2) for j, x in enumerate(xs[:10]))
    ideal = dcg(sorted(rel.values(), reverse=True))
    return dcg([rel.get(d, 0) for d in order[:10]]) / ideal if ideal else 0.0


def score(set_, work, out):
    from e40_eval import QRELS
    W = Path(work)
    z = logits(W)
    L = lists_of(set_)
    rel = graded(QRELS[set_][0])
    dl = set_.startswith("dl")
    per = {a: {} for a in ARMS}
    for q, v in L.items():
        if q not in rel or (dl and not any(g > 0 for g in rel[q].values())):
            continue
        Rq = rel[q]
        for a in ARMS:
            ids = v[a]
            order = [d for _, _, d in sorted((-z[(q, str(d))], i, d) for i, d in enumerate(ids))]
            per[a][q] = ndcg10(order, Rq) if dl else mrr10(order, {d for d, g in Rq.items() if g >= 1})
    qs = sorted(per["R"])
    mean = {a: sum(per[a][q] for q in qs) / len(qs) for a in ARMS}
    rng = Random(40051)
    def boot(a, b, draws=20000):
        d = [per[a][q] - per[b][q] for q in qs]
        v = sorted(sum(d[rng.randrange(len(d))] for _ in range(len(d))) / len(d) for _ in range(draws))
        return {"mean": sum(d) / len(d), "lo95_two": v[int(.025 * draws)], "hi95_two": v[int(.975 * draws) - 1], "lo95_one": v[int(.05 * draws)]}
    res = {"queries": len(qs), "mrr10": mean, "N-R": boot("N", "R"), "N-C": boot("N", "C"), "N-P": boot("N", "P"),
           "B-R": boot("B", "R"), "H-R": boot("H", "R"), "per_query": {a: [per[a][q] for q in qs] for a in ARMS}}
    Path(out).write_text(json.dumps(res))
    print(json.dumps({k: v for k, v in res.items() if k != "per_query"}, indent=1))


if __name__ == "__main__":
    {"prep": prep, "prep_missing": prep_missing, "validate": validate, "validate_heldout": validate_heldout,
     "score": score}[sys.argv[1]](*sys.argv[2:])
