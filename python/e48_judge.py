"""E48 Gate 4 (27B): judge I's replayed training heads with the 26A v1 judge path (MiniLM-L6 fbf9045, fp32, e27_v1
assembly), reusing the 26A cached training logits after a direct-rescore validation; score R, C, H and I. Training only.

  e48_judge.py prep        I lists from the Gate 3 replay; R and C re-derived and checked against the 26A lists;
                           missing pairs, texts (local stores only), df -> ~/se-runs/e48/judge/
  e48_judge.py tokens      e27_v1.tokens on the missing pairs
  e48_judge.py score_new   the missing pairs, batch 32 (16 on OOM, logged)
  e48_judge.py validate    100 fixed full R lists rescored directly vs the cache (16,000 pairs)
  e48_judge.py score OUT   MRR@10 per arm, paired whole-query bootstrap (xorshift32 seed 48051, 20,000 draws)
"""
import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import gzip  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from math import ceil  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
HOME = Path.home()
E40J = HOME / "se-runs/e40/judge-t2ktrain"
W = HOME / "se-runs/e48/judge"
SET = "t2ktrain"


def heads():
    import e43_waterfall as Wf
    units, _, _ = Wf.meta()
    D = HOME / "se-runs/e48/g3/I"
    files = [gzip.open(D / f"{SET}-{s}.jsonl.gz", "rt") for s in range(Wf.NSH)]
    for q, recs in Wf.records():
        new = [json.loads(f.readline()) for f in files]
        if any(r["qid"] != q for r in new):
            raise ValueError("order")
        R, H, T0, C, rej, head = Wf.lexical(recs, units)
        X = Wf.lexical(new, units)[0]
        ext = {}
        for s, r in enumerate(recs):
            for key in ("b0", "h"):
                for sc, d, e in r[key]:
                    ext[(s, d)] = str(e)
            for p in r["champ"]["proposals"]:
                if "ext" in p:
                    ext[(s, p["doc"])] = str(p["ext"])
        for s, r in enumerate(new):
            for sc, d, e in r["b0"]:
                ext[(s, d)] = str(e)
        yield q, [ext[(x[1], x[2])] for x in R], [ext.get((x[1], x[2])) for x in head], [ext[(x[1], x[2])] for x in X]


def prep():
    import e40_judge as J
    W.mkdir(parents=True, exist_ok=True)
    L = J.lists_of(SET)
    cache = {}
    for l in open(E40J / "judge.tsv"):
        s, q, d, z = l.split()
        cache[(q, d)] = z
    lists, bad = {}, {"R": 0, "C": 0}
    for q, R, C, I in heads():
        if R != [str(x) for x in L[q]["R"]]:
            bad["R"] += 1
        Cl = [str(x) for x in L[q]["C"]]
        if None in C or C != Cl:
            bad["C"] += 1
        lists[q] = {"R": R, "C": Cl, "H": [str(x) for x in L[q]["H"]], "I": I}
    if any(bad.values()):
        raise ValueError(f"R/C do not reproduce: {bad}")
    old_missing = sum((q, d) not in cache for q, v in lists.items() for a in ("R", "C", "H") for d in v[a])
    if old_missing:
        raise ValueError(f"{old_missing} R/C/H pairs missing from the cache")
    need = sorted({(q, d) for q, v in lists.items() for d in v["I"] if (q, d) not in cache})
    with gzip.open(W / "lists.json.gz", "wt") as f:
        json.dump(lists, f)
    with open(W / "pairs.tsv", "w") as f:
        for q, d in need:
            f.write(f"{SET}\t{q}\t{d}\n")
    want = {d for _, d in need}
    have = set()
    with open(W / "texts.jsonl", "w", encoding="utf-8") as fo:
        for tf in (E40J / "texts.jsonl", HOME / "se-runs/e27/judge/texts.jsonl"):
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
    shutil.copy(E40J / "df.json", W / "df.json")
    shutil.copy(E40J / f"{SET}.tsv", W / f"{SET}.tsv")
    i_pairs = sum(len(v["I"]) for v in lists.values())
    print(json.dumps({"queries": len(lists), "I_pairs": i_pairs, "cache_hits": i_pairs - len(need), "to_score": len(need),
                      "R_C_reproduce": True}))


def tokens():
    import e27_v1 as V
    V.tokens(str(W), SET)


def score_new():
    import numpy as np
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from e10_models import JUDGE, JUDGE_REV
    todo = [tuple(l.rstrip("\n").split("\t")) for l in open(W / "pairs.tsv")]
    toks = pickle.load(open(W / "tokens.pkl", "rb"))
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to("cuda")
    CLS, SEP = tok.cls_token_id, tok.sep_token_id
    new, bs, oom = {}, 32, 0
    i = 0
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
                bs, oom = 16, oom + 1
                continue
            for k, z in zip(b, lg):
                new[k] = f"{z:.6f}"
            i += len(b)
    with open(W / "judge.tsv", "w") as f:
        for k in todo:
            f.write("\t".join(k) + "\t" + new[k] + "\n")
    print(json.dumps({"scored": len(new), "batch": bs, "oom_events": oom,
                      "peak_gpu_mib": round(torch.cuda.max_memory_allocated() / 2 ** 20, 1)}))


def validate():
    """e40_judge.validate on the 26A training tokens and cache (100 fixed full R lists), written to our directory."""
    import e40_judge as J
    V = W / "validate"
    V.mkdir(parents=True, exist_ok=True)
    for name in ("tokens.pkl", "judge.tsv"):
        if not (V / name).exists():
            os.symlink(E40J / name, V / name)
    J.validate(SET, str(V))


def xs(seed, draws, n):
    mask = (1 << 32) - 1
    out = []
    for _ in range(draws):
        row = []
        for _ in range(n):
            seed ^= (seed << 13) & mask
            seed ^= seed >> 17
            seed ^= (seed << 5) & mask
            row.append((seed * n) >> 32)
        out.append(row)
    return out


def score(out):
    from e40_eval import QRELS
    from e40_judge import graded, mrr10
    z = {}
    for p in (E40J / "judge.tsv", W / "judge.tsv"):
        for l in open(p):
            s, q, d, v = l.split()
            z.setdefault((q, d), float(v))
    lists = json.load(gzip.open(W / "lists.json.gz", "rt"))
    rel = graded(QRELS[SET][0])
    per = {a: {} for a in ("R", "C", "H", "I")}
    for q, v in lists.items():
        if q not in rel:
            continue
        P = {d for d, g in rel[q].items() if g >= 1}
        for a in per:
            ids = v[a]
            order = [int(d) for _, _, d in sorted((-z[(q, str(d))], i, int(d)) for i, d in enumerate(ids))]
            per[a][q] = mrr10(order, P)
    qs = sorted(per["R"])
    mean = {a: sum(per[a][q] for q in qs) / len(qs) for a in per}
    old = json.load(open(HOME / "se-runs/e40/out/t2ktrain-score.json"))["mrr10"]
    idx = xs(48051, 20000, len(qs))

    def boot(a, b):
        d = [per[a][q] - per[b][q] for q in qs]
        v = sorted(sum(d[i] for i in row) / len(d) for row in idx)
        return {"mean": sum(d) / len(d), "p2.5": v[ceil(.025 * len(v)) - 1], "p5": v[ceil(.05 * len(v)) - 1],
                "p95": v[ceil(.95 * len(v)) - 1], "p97.5": v[ceil(.975 * len(v)) - 1]}
    ir, ic = boot("I", "R"), boot("I", "C")
    g4 = {"I-R_ge_.006_and_lower_gt_0": ir["mean"] >= .006 and ir["p5"] > 0,
          "I-C_ge_.001_and_lower_ge_-.001": ic["mean"] >= .001 and ic["p5"] >= -.001}
    res = {"queries": len(qs), "mrr10": mean, "reproduces_26A": {a: abs(mean[a] - old[a]) <= 1e-12 for a in ("R", "C", "H")},
           "26A_mrr10": {a: old[a] for a in ("R", "C", "H")}, "I-R": ir, "I-C": ic, "H-R": boot("H", "R"),
           "gate4": {"checks": g4, "pass": all(g4.values())}, "forecast_27B-F09": ir["mean"]}
    Path(out).write_text(json.dumps(res, indent=1) + "\n", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    f = {"prep": prep, "tokens": tokens, "score_new": score_new, "validate": validate, "score": score}[sys.argv[1]]
    f(*sys.argv[2:])
