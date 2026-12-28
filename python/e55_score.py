"""E55 (27C, REGISTRY-27C.md): judge the arms' heads with the 26A v1 pipeline (MiniLM-L6 fbf9045, fp32, E13g assembly),
reusing the 26A cached logits after validation; score and compare.

  e55_score.py prep     --set SET --work WORK --arms A,B,...   missing pairs, texts (local stores only), df
  e55_score.py tokens   --set SET --work WORK
  e55_score.py score_new --set SET --work WORK                 batch 32 (16, 8 only on OOM, logged)
  e55_score.py validate --set SET --work WORK                  fresh inference on the first min(100, N) complete R3 lists
  e55_score.py score    --set SET --work WORK --arms ... --out OUT.json [--stat xorshift48051|pcg64]
Lists come from WORK/heads/SET-ARM.json.gz (e55_heads.py); the cache is ~/se-runs/e40/judge-SET (read only).
"""
import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import argparse  # noqa: E402
import gzip  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from math import ceil, log2  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
HOME = Path.home()
COUNTS = {"t2ktrain": 1600, "t2kval": 400, "dev": 6980, "dl19": 43, "dl20": 54}
SEEDS = {"t2kval": 55001, "dev": 55002, "dl19": 55003, "dl20": 55004}


def cache_dir(set_):
    return HOME / f"se-runs/e40/judge-{set_}"


def lists(work, set_, arms):
    out = {}
    for a in arms:
        L = json.load(gzip.open(Path(work) / "heads" / f"{set_}-{a}.json.gz", "rt"))
        if len(L) != COUNTS[set_]:
            raise ValueError(f"{a}: {len(L)} queries")
        out[a] = L
    return out


CACHE_TOL = 1e-4      # e40_judge.validate_heldout's limit for a fresh rescoring of a cached pair


def cached(set_, report=None):
    """E40 merge semantics (e40_judge.logits): judge-cached.tsv first, then judge.tsv, whose fresh rescoring of the
    validation lists wins on a shared pair. A shared pair differing by more than the validation limit refuses."""
    z = {}
    worst, shared = 0.0, 0
    C = cache_dir(set_)
    for name in ("judge-cached.tsv", "judge.tsv"):
        p = C / name
        if p.exists():
            for l in open(p):
                s, q, d, v = l.split()
                if s != set_:
                    raise ValueError("cross-set cache row")
                v = float(v)
                if (q, d) in z:
                    dv = abs(z[(q, d)] - v)
                    if dv > CACHE_TOL:
                        raise ValueError(f"inconsistent cached logit {q} {d} ({dv})")
                    worst, shared = max(worst, dv), shared + 1
                    if name == "judge.tsv":
                        z[(q, d)] = v
                else:
                    z[(q, d)] = v
    if report is not None:
        report.update({"shared_pairs": shared, "max_abs_delta": worst})
    return z


def prep(a):
    W = Path(a.work) / f"judge-{a.set}"
    W.mkdir(parents=True, exist_ok=True)
    L = lists(a.work, a.set, a.arms.split(","))
    z = cached(a.set)
    need = sorted({(q, d) for v in L.values() for q, ds in v.items() for d in ds if (q, d) not in z})
    with open(W / "pairs.tsv", "w") as f:
        for q, d in need:
            f.write(f"{a.set}\t{q}\t{d}\n")
    want = {d for _, d in need}
    have = set()
    with open(W / "texts.jsonl", "w", encoding="utf-8") as fo:
        for tf in (cache_dir(a.set) / "texts.jsonl", HOME / "se-runs/e40/judge-t2ktrain/texts.jsonl", HOME / "se-runs/e27/judge/texts.jsonl"):
            if not tf.exists() or not want - have:
                continue
            for l in open(tf, encoding="utf-8"):
                o = json.loads(l)
                if str(o["id"]) in want and str(o["id"]) not in have:
                    fo.write(l if l.endswith("\n") else l + "\n")
                    have.add(str(o["id"]))
        rest = want - have
        if rest:
            p = subprocess.Popen(["zstd", "-dc", str(HOME / "se-data/msmarco/passages.jsonl.zst")], stdout=subprocess.PIPE, text=True)
            for l in p.stdout:
                i = l.find('"id": ')
                pid = l[i + 6:l.find(",", i)].strip()
                if pid in rest:
                    fo.write(l)
                    have.add(pid)
                    rest.discard(pid)
                    if not rest:
                        break
            p.kill()
    if want - have:
        raise ValueError(f"{len(want - have)} passages missing")
    for name in ("df.json", f"{a.set}.tsv"):
        src = cache_dir(a.set) / name
        shutil.copy(src if src.exists() else HOME / f"se-runs/e27/{a.set}.tsv", W / name)
    print(json.dumps({"set": a.set, "pairs_total": sum(len(ds) for v in L.values() for ds in v.values()),
                      "distinct_needed": len({(q, d) for v in L.values() for q, ds in v.items() for d in ds}), "to_score": len(need)}))


def tokens(a):
    import e27_v1 as V
    W = Path(a.work) / f"judge-{a.set}"
    if (W / "pairs.tsv").stat().st_size:
        V.tokens(str(W), a.set)


def score_new(a):
    score_dir(Path(a.work) / f"judge-{a.set}")


def score_dir(W):
    import numpy as np
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    todo = [tuple(l.rstrip("\n").split("\t")) for l in open(W / "pairs.tsv")]
    if not todo:
        (W / "judge.tsv").write_text("")
        print(json.dumps({"scored": 0}))
        return
    toks = pickle.load(open(W / "tokens.pkl", "rb"))
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV, local_files_only=True).eval().to("cuda")
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    new, bs, oom, i = {}, 32, [], 0
    with torch.inference_mode():
        while i < len(todo):
            b = todo[i:i + bs]
            rows = [[CLS] + toks[k][0].tolist() + [SEP] + toks[k][1].tolist() + [SEP] for k in b]
            n = max(len(r) for r in rows)
            ids = np.zeros((len(b), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
            for j, (k, r) in enumerate(zip(b, rows)):
                ids[j, :len(r)] = r; m[j, :len(r)] = 1; ty[j, len(toks[k][0]) + 2:len(r)] = 1
            try:
                lg = model(input_ids=torch.from_numpy(ids).cuda(), attention_mask=torch.from_numpy(m).cuda(),
                           token_type_ids=torch.from_numpy(ty).cuda()).logits.float().squeeze(-1).tolist()
            except torch.cuda.OutOfMemoryError:
                torch.cuda.empty_cache()
                if bs == 8:
                    raise
                bs = {32: 16, 16: 8}[bs]
                oom.append(i)
                continue
            for k, zz in zip(b, lg):
                new[k] = f"{zz:.6f}"
            i += len(b)
    with open(W / "judge.tsv", "w") as f:
        for k in todo:
            f.write("\t".join(k) + "\t" + new[k] + "\n")
    print(json.dumps({"scored": len(new), "batch": bs, "oom_at": oom, "peak_gpu_mib": round(torch.cuda.max_memory_allocated() / 2 ** 20, 1)}))


def validate_heldout(a):
    """Held-out sets (no training tokens.pkl): fresh inference, with no cache, of every pair of the first min(100, N)
    R3 lists (sorted query IDs) through the same tokens/score path, against the merged cached logits (E40 semantics).
    Pass = >= min(300, pairs) pairs, max |delta| <= 1e-4 and identical top tens on every list."""
    import e27_v1 as V27
    V = Path(a.work) / f"judge-{a.set}" / "validate"
    if V.exists():
        shutil.rmtree(V)
    V.mkdir(parents=True)
    L = lists(a.work, a.set, ["R3"])["R3"]
    rep = {}
    z = cached(a.set, rep)
    qs = [q for q in sorted(L) if all((q, d) in z for d in L[q])][:100]
    with open(V / "pairs.tsv", "w") as f:
        for q in qs:
            for d in L[q]:
                f.write(f"{a.set}\t{q}\t{d}\n")
    want = {d for q in qs for d in L[q]}
    with open(V / "texts.jsonl", "w", encoding="utf-8") as fo:
        have = set()
        for l in open(cache_dir(a.set) / "texts.jsonl", encoding="utf-8"):
            o = json.loads(l)
            if str(o["id"]) in want and str(o["id"]) not in have:
                fo.write(l if l.endswith("\n") else l + "\n")
                have.add(str(o["id"]))
    if want - have:
        raise ValueError(f"{len(want - have)} validation passages missing from the cache texts")
    for name in ("df.json", f"{a.set}.tsv"):
        shutil.copy(cache_dir(a.set) / name, V / name)
    V27.tokens(str(V), a.set)
    score_dir(V)
    fresh = {(q, d): float(v) for _, q, d, v in (l.split() for l in open(V / "judge.tsv"))}
    worst, same, pairs = 0.0, 0, 0
    for q in qs:
        ids = [str(d) for d in L[q]]
        worst = max(worst, max(abs(fresh[(q, d)] - z[(q, d)]) for d in ids))
        top = lambda zz: [d for _, _, d in sorted((-zz[(q, d)], i, d) for i, d in enumerate(ids))[:10]]
        same += int(top(fresh) == top(z))
        pairs += len(ids)
    res = {"set": a.set, "lists": len(qs), "pairs": pairs, "max_abs_logit_delta": worst, "identical_top10_lists": same,
           "cache_merge": rep, "pass": len(qs) == min(100, COUNTS[a.set]) and worst <= CACHE_TOL and same == len(qs)}
    (V / "validate.json").write_text(json.dumps(res, indent=1))
    (V / "tokens.pkl").unlink()
    print(json.dumps(res))


def validate(a):
    """Fresh inference (no cache) of every pair of the first min(100, N) complete R3 lists, against the cached logits."""
    import e40_judge as J
    if a.set != "t2ktrain":
        return validate_heldout(a)
    V = Path(a.work) / f"judge-{a.set}" / "validate"
    V.mkdir(parents=True, exist_ok=True)
    C = cache_dir(a.set)
    # e40_judge.validate reads W/tokens.pkl and W/judge.tsv (the logits the score uses) and the 26A lists of SET
    for name in ("tokens.pkl", "judge.tsv"):
        if not (V / name).exists():
            os.symlink(C / name, V / name)
    J.validate(a.set, str(V))


def mrr10(order, pos):
    for i, d in enumerate(order[:10]):
        if d in pos:
            return 1.0 / (i + 1)
    return 0.0


def ndcg10(order, rel):
    dcg = sum((2 ** rel.get(d, 0) - 1) / log2(i + 2) for i, d in enumerate(order[:10]))
    ideal = sorted(rel.values(), reverse=True)[:10]
    idcg = sum((2 ** g - 1) / log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def score(a):
    from e40_eval import QRELS
    from e40_judge import graded, ndcg10 as nd
    arms = a.arms.split(",")
    L = lists(a.work, a.set, arms)
    z = cached(a.set)
    W = Path(a.work) / f"judge-{a.set}"
    if (W / "judge.tsv").exists():
        for l in open(W / "judge.tsv"):
            s, q, d, v = l.split()
            if s != a.set:
                raise ValueError("cross-set row")
            z.setdefault((q, d), float(v))
    rel = graded(QRELS[a.set][0])
    dl = a.set.startswith("dl")
    thr = 2 if dl else 1
    qs = sorted(q for q in L[arms[0]] if q in rel and (not dl or any(g > 0 for g in rel[q].values())))
    if len(qs) != COUNTS[a.set]:
        raise ValueError(f"{len(qs)} evaluated queries, expected {COUNTS[a.set]}")
    per = {x: [] for x in arms}
    hit = {x: [] for x in arms}
    rec = {x: [] for x in arms}
    jud = {x: [] for x in arms}
    for q in qs:
        R = rel[q]
        P = {d for d, g in R.items() if g >= thr}
        for x in arms:
            ids = L[x][q]
            missing = [d for d in ids if (q, str(d)) not in z]
            if missing:
                raise ValueError(f"{x}: {len(missing)} missing logits for {q}")
            order = [int(d) for _, _, d in sorted((-z[(q, str(d))], i, int(d)) for i, d in enumerate(ids))]
            per[x].append(nd(order, R) if dl else mrr10(order, P))
            s = {int(d) for d in ids}
            hit[x].append(float(bool(s & P)))
            rec[x].append(len(s & P) / len(P) if P else 0.0)
            jud[x].append(sum(1 for d in order[:10] if d in R) / 10)
    import numpy as np
    n = len(qs)
    if a.stat == "xorshift48051":
        import e48_eval as E
        idx = E.xs_indices(48051, 20000, n)
    else:
        g = np.random.Generator(np.random.PCG64(SEEDS[a.set]))
        idx = np.concatenate([g.integers(0, n, size=(64, n), dtype=np.int64) for _ in range(20000 // 64 + 1)])[:20000]
    arr = {x: np.array(v) for x, v in per.items()}

    def pct(v):
        v = np.sort(v)
        return [float(v[ceil(len(v) * p) - 1]) for p in (.025, .05, .95, .975)]
    diffs = {}
    for x in arms:
        for y in arms:
            if x != y:
                d = arr[x] - arr[y]
                diffs[f"{x}-{y}"] = {"mean": float(d.mean()), "pct": pct(d[idx].mean(1)), "wins": int((d > 0).sum()),
                                     "ties": int((d == 0).sum()), "losses": int((d < 0).sum())}
    res = {"set": a.set, "queries": n, "metric": "nDCG@10" if dl else "MRR@10", "bootstrap": a.stat,
           "index_stream_sha256": __import__("hashlib").sha256(np.ascontiguousarray(idx).tobytes()).hexdigest(),
           "mean": {x: float(arr[x].mean()) for x in arms}, "positive_bearing": {x: int(sum(hit[x])) for x in arms},
           "positive_hit_rate": {x: float(np.mean(hit[x])) for x in arms}, "macro_recall160": {x: float(np.mean(rec[x])) for x in arms},
           "judged_at_10": {x: float(np.mean(jud[x])) for x in arms}, "diffs": diffs,
           "per_query": {x: [round(v, 6) for v in per[x]] for x in arms}, "per_query_hit": {x: hit[x] for x in arms}}
    Path(a.out).write_text(json.dumps(res) + "\n")
    print(json.dumps({k: res[k] for k in ("set", "queries", "mean", "positive_bearing")}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "tokens", "score_new", "validate", "score"])
    ap.add_argument("--set", required=True, choices=list(COUNTS))
    ap.add_argument("--work", required=True)
    ap.add_argument("--arms", default="R3,C,H")
    ap.add_argument("--out")
    ap.add_argument("--stat", default="pcg64", choices=["pcg64", "xorshift48051"])
    a = ap.parse_args()
    {"prep": prep, "tokens": tokens, "score_new": score_new, "validate": validate, "score": score}[a.cmd](a)
