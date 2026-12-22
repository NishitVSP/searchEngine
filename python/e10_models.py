"""E10 stage 0 (E10.md B2-B4, E10-ADDENDUM.md section 2): the frozen proposer, the matched exchange and the
MiniLM judge, on top of `se e10-analyze` / `se e10-pools`.

usage:
  e10_models.py vocab OUT_DIR                       vocabulary words of the proposer to analyze (vocab.txt)
  e10_models.py propose ANALYZED VOCAB_MAP N OUT    proposals JSONL (B2); ANALYZED from se e10-analyze --queries
  e10_models.py review PROPOSALS OUT.tsv            100 accepted proposals for the blind review (seed 10101)
  e10_models.py exchange POOLS OUT_DIR              L (literal pool) and E10 (after exchange) pre-judge runs
  e10_models.py judge QUERIES RUNS... --out SCORES  MiniLM logits for every unique (qid, page) of the runs
  e10_models.py rank SCORES RUN OUT                 a pre-judge run re-ordered by the judge (ties: earlier slot)
  e10_models.py bench OUT.json                      judge pairs/s on the GPU (addendum section 4 protocol)
  e10_models.py judge-texts --queries Q... --texts T.jsonl --out S [--depth 160 --part i --parts n] RUN...
                                                    judge without a docstore (v2 on runners), one slice of the pairs
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off the path
import e10_oracle as oracle  # noqa: E402

PROPOSER = "opensearch-project/opensearch-neural-sparse-encoding-doc-v2-mini"
PROPOSER_REV = "4345ba9c40d823d074ef5caa061241bcde745ec7"
JUDGE = "cross-encoder/ms-marco-MiniLM-L6-v2"
JUDGE_REV = "fbf9045f293a58fa68636213c5e0cb8a2de5d45e"
K = 160
WORD = re.compile(r"[a-z]{3,32}")


def load(name, rev, kind):
    import transformers
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name, revision=rev)
    cls = getattr(transformers, kind)
    return tok, cls.from_pretrained(name, revision=rev).eval()


# ---------------------------------------------------------------- proposer (B2)

def vocab(out_dir):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(PROPOSER, revision=PROPOSER_REV)
    words = [w for w, _ in sorted(tok.get_vocab().items(), key=lambda kv: kv[1])
             if not w.startswith("##") and WORD.fullmatch(w) and w not in tok.all_special_tokens]
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "vocab.txt").write_text("\n".join(words) + "\n")
    print(f"{len(words)} vocabulary words", flush=True)


def idf(n, df):
    return float(np.log((n + 1) / (df + 0.5)))


def propose(analyzed, vocab_map, n, out):
    import torch
    torch.set_num_threads(1)
    tok, model = load(PROPOSER, PROPOSER_REV, "AutoModelForMaskedLM")
    vid = tok.get_vocab()
    stems, stem_of, df_of = {}, {}, {}
    for line in open(vocab_map, encoding="utf-8"):
        r = json.loads(line)
        if r["stem"]:
            stem_of[vid[r["word"]]] = stems.setdefault(r["stem"], len(stems))
            df_of[r["stem"]] = r["df"]
    names = sorted(stems, key=stems.get)
    tok_ids = np.array(sorted(stem_of), dtype=np.int64)
    grp = np.array([stem_of[t] for t in tok_ids], dtype=np.int64)
    stats = {"queries": 0, "disabled": 0, "no_candidate": 0, "no_pair": 0, "accepted": 0}
    with open(out, "w", encoding="utf-8") as f:
        for line in open(analyzed, encoding="utf-8"):
            q = json.loads(line)
            stats["queries"] += 1
            ss = q["stems"]
            rec = {"qid": q["qid"], "text": q["text"], "stems": [s["stem"] for s in ss], "weights": [s["count"] for s in ss],
                   "t_index": None, "x": None, "drop": None, "strength": None,
                   "dfs": {s["stem"]: s["df"] for s in ss}, "model_sha": PROPOSER_REV, "reason": None}
            inv = [s for s in ss if s["df"] > 0]
            text = q["text"]
            n_wp = len(tok(text, add_special_tokens=False)["input_ids"])
            if len(inv) < 2 or len(ss) > 16 or sum(s["count"] for s in ss) > 64 or n_wp > 62:
                stats["disabled"] += 1
                rec["reason"] = "disabled"
                f.write(json.dumps(rec) + "\n")
                continue
            elig = [(i, s) for i, s in enumerate(ss) if s["df"] > 0 and sum(c.isalpha() for c in s["stem"]) >= 3
                    and not any(c.isdigit() for c in s["stem"])]
            elig = sorted(elig, key=lambda p: (-idf(n, p[1]["df"]), p[0]))[:4]
            b = text.encode("utf-8")
            variants = []
            for i, s in elig:
                v = bytearray(b)
                for st, en in s["spans"]:
                    v[st:en] = b" " * (en - st)
                variants.append(" ".join(v.decode("utf-8", "replace").split()))
            texts = [" ".join(text.split())] + variants
            enc = tok(texts, padding=True, return_tensors="pt")
            with torch.inference_mode():
                lg = model(**enc).logits
                lg = lg.masked_fill(enc["attention_mask"].unsqueeze(-1) == 0, 0)
                act = torch.log1p(torch.relu(lg.max(dim=1).values)).numpy()
            # max-pool by stem over the valid vocabulary tokens
            per = np.zeros((len(texts), len(names)), dtype=np.float32)
            for row in range(len(texts)):
                np.maximum.at(per[row], grp, act[row, tok_ids])
            orig = set(rec["stems"])
            keep = np.array([nm not in orig for nm in names])
            a0 = np.where(keep, per[0], 0.0)
            amax = float(a0.max()) if len(a0) else 0.0
            if amax <= 0:
                stats["no_candidate"] += 1
                rec["reason"] = "no_candidate"
                f.write(json.dumps(rec) + "\n")
                continue
            cand = np.flatnonzero(a0 >= 0.15 * amax)
            pairs = []
            for vi, (i, s) in enumerate(elig):
                r = (a0[cand] - per[vi + 1][cand]) / a0[cand]
                for c, rr in zip(cand, r):
                    if rr >= 0.5:
                        pairs.append((-(rr * a0[c] / amax), i, names[c].encode("utf-8"), i, names[c], float(rr), float(a0[c])))
            pairs.sort()
            chosen = None
            for _, vi, _, i, x, rr, ax in pairs[:16]:
                dfx, dft = df_of.get(x, 0), ss[i]["df"]
                if 16 <= dfx <= n // 100 and dft and 1 / 16 <= dfx / dft <= 16:
                    chosen = (i, x, rr, ax, dfx)
                    break
            if chosen is None:
                stats["no_pair"] += 1
                rec["reason"] = "no_pair" if pairs else "no_drop"
            else:
                i, x, rr, ax, dfx = chosen
                stats["accepted"] += 1
                rec.update(t_index=i, x=x, drop=rr, strength=rr * ax / amax, reason="accepted")
                rec["dfs"][x] = dfx
            f.write(json.dumps(rec) + "\n")
    print(json.dumps(stats), flush=True)
    Path(out).with_suffix(".stats.json").write_text(json.dumps(stats, indent=1))


def review(proposals, out):
    rows = [json.loads(l) for l in open(proposals, encoding="utf-8")]
    acc = sorted((r for r in rows if r["reason"] == "accepted"), key=lambda r: r["qid"].encode())
    rng = np.random.default_rng(10101)
    pick = rng.choice(len(acc), size=min(100, len(acc)), replace=False)
    texts = {}
    with open(out, "w", encoding="utf-8") as f:
        f.write("n\tqid\tquery\treplace\twith\tpreserves_intent\n")
        for j, p in enumerate(pick):
            r = acc[p]
            f.write(f"{j + 1}\t{r['qid']}\t{r.get('text', '')}\t{r['stems'][r['t_index']]}\t{r['x']}\t\n")


# ---------------------------------------------------------------- exchange (B3)

def exchange(pools, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fl, fe = open(out / "L.trec", "w"), open(out / "E10.trec", "w")
    swaps_log = open(out / "swaps.jsonl", "w")
    n_q = n_ex = n_slots = 0
    for line in open(pools, encoding="utf-8"):
        r = json.loads(line)
        ent = lambda row: oracle.Entry((0, row[1]), row[2], row[3], row[4], row[5])
        p = [ent(x) for x in r["p"]]
        a = [ent(x) for x in r["a"]]
        ext = {(0, x[1]): x[0] for x in r["p"] + r["a"]}
        slots, swaps = oracle.exchange(p, a, K)
        n_q += 1
        n_ex += bool(swaps)
        n_slots += len(swaps)
        for f, lst in ((fl, sorted(p, key=oracle.key)[:K]), (fe, slots)):
            for rank, e in enumerate(lst):
                f.write(f"{r['qid']} Q0 {ext[e.doc]} {rank + 1} {len(lst) - rank} pre\n")
        if swaps:
            swaps_log.write(json.dumps({"qid": r["qid"], "swaps": [[ext[x], ext[y]] for x, y in swaps]}) + "\n")
    stats = {"queries": n_q, "with_exchange": n_ex, "exchanged_slots": n_slots}
    (out / "exchange.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats), flush=True)


# ---------------------------------------------------------------- judge (B4)

def judge(queries, runs, out, batch=32, prefix=96):
    import ir_datasets
    import torch
    tok, model = load(JUDGE, JUDGE_REV, "AutoModelForSequenceClassification")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(dev)
    if dev == "cuda":
        model = model.half()
    qtext = {}
    for qf in queries:
        for l in open(qf, encoding="utf-8"):
            qid, t = l.rstrip("\n").split("\t", 1)
            qtext[qid] = t
    pairs = set()
    for run in runs:
        for l in open(run):
            qid, _, d, *_ = l.split()
            pairs.add((qid, d))
    done = {}
    if Path(out).exists():
        for l in open(out):
            qid, d, s = l.split()
            done[(qid, d)] = s
    todo = sorted(p for p in pairs if p not in done)
    store = ir_datasets.load("msmarco-passage").docs_store()
    cls, sep = tok.cls_token_id, tok.sep_token_id
    qcache = {}
    with open(out, "a") as f:
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            docs = {d: store.get(d).text for _, d in chunk}
            ids, types = [], []
            for qid, d in chunk:
                if qid not in qcache:
                    qcache[qid] = tok(qtext[qid], add_special_tokens=False)["input_ids"][:29]
                qi = qcache[qid]
                pi = tok(docs[d][:12000], add_special_tokens=False)["input_ids"][:prefix]
                x = [cls] + qi + [sep] + pi + [sep]
                ids.append(x + [0] * (prefix + 32 - len(x)))
                types.append([0] * (len(qi) + 2) + [1] * (len(pi) + 1) + [0] * (prefix + 32 - len(x)))
            t = torch.tensor(ids, device=dev)
            with torch.inference_mode():
                lg = model(input_ids=t, attention_mask=(t != 0).long(), token_type_ids=torch.tensor(types, device=dev)).logits[:, 0]
            for (qid, d), s in zip(chunk, lg.float().cpu().tolist()):
                f.write(f"{qid} {d} {s:.6f}\n")
            if i % (batch * 2000) == 0:
                print(f"{i + len(chunk):,}/{len(todo):,} pairs", flush=True)


def bench(out, requests=100, trials=5, per_request=5, batch=32, prefix=96):
    """Judge throughput per E10-ADDENDUM section 4: padded 128 tokens, fp16 CUDA, five batches of 32 per
    request (160 pairs), 20 warm-up requests, then `trials` timed runs of `requests` requests, synchronized."""
    import time
    import torch
    tok, model = load(JUDGE, JUDGE_REV, "AutoModelForSequenceClassification")
    model = model.to("cuda").half()
    g = torch.Generator().manual_seed(10101)
    L = prefix + 32
    ids = torch.randint(1000, 29000, (batch, L), generator=g).cuda()
    ids[:, 0], ids[:, 30], ids[:, L - 1] = tok.cls_token_id, tok.sep_token_id, tok.sep_token_id
    types = torch.zeros_like(ids)
    types[:, 31:] = 1
    mask = torch.ones_like(ids)

    def request():
        for _ in range(per_request):
            model(input_ids=ids, attention_mask=mask, token_type_ids=types).logits.float().cpu()

    with torch.inference_mode():
        for _ in range(20):
            request()
        torch.cuda.synchronize()
        rates = []
        for _ in range(trials):
            t = time.perf_counter()
            for _ in range(requests):
                request()
            torch.cuda.synchronize()
            rates.append(requests * per_request * batch / (time.perf_counter() - t))
    rep = {"pairs_per_s_trials": rates, "pairs_per_s_median": float(np.median(rates)),
           "gpu": torch.cuda.get_device_name(0), "batch": batch, "pairs_per_request": per_request * batch, "prefix": prefix,
           "ms_per_request_median": per_request * batch / float(np.median(rates)) * 1000}
    Path(out).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep), flush=True)


def judge_texts(queries, texts, runs, out, depth=160, batch=32, part=0, parts=1, prefix=96):
    """Like `judge`, for corpora without a local docstore (MS MARCO v2 on runners): page text from a JSONL of
    {"id", "text"}; only the first `depth` pages of each run; this worker takes every `parts`-th pair from `part`."""
    import torch
    tok, model = load(JUDGE, JUDGE_REV, "AutoModelForSequenceClassification")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(dev)
    if dev == "cuda":
        model = model.half()
    else:
        torch.set_num_threads(4)
    qtext = {}
    for qf in queries:
        for l in open(qf, encoding="utf-8"):
            qid, t = l.rstrip("\n").split("\t", 1)
            qtext[qid] = t
    pairs = set()
    for run in runs:
        for l in open(run):
            qid, _, d, r, *_ = l.split()
            if int(r) <= depth:
                pairs.add((qid, d))
    todo = sorted(pairs)[part::parts]
    need = {d for _, d in todo}
    text = {}
    for l in open(texts, encoding="utf-8"):
        o = json.loads(l)
        if str(o["id"]) in need:
            text[str(o["id"])] = o["text"]
    cls, sep = tok.cls_token_id, tok.sep_token_id
    with open(out, "w") as f:
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            ids, types = [], []
            for qid, d in chunk:
                qi = tok(qtext[qid], add_special_tokens=False)["input_ids"][:29]
                pi = tok(text[d][:12000], add_special_tokens=False)["input_ids"][:prefix]
                x = [cls] + qi + [sep] + pi + [sep]
                ids.append(x + [0] * (prefix + 32 - len(x)))
                types.append([0] * (len(qi) + 2) + [1] * (len(pi) + 1) + [0] * (prefix + 32 - len(x)))
            t = torch.tensor(ids, device=dev)
            with torch.inference_mode():
                lg = model(input_ids=t, attention_mask=(t != 0).long(), token_type_ids=torch.tensor(types, device=dev)).logits[:, 0]
            for (qid, d), v in zip(chunk, lg.float().cpu().tolist()):
                f.write(f"{qid} {d} {v:.6f}\n")
    print(f"judged {len(todo):,} pairs", flush=True)


def rank(scores, run, out, depth=None):
    s = {}
    for l in open(scores):
        qid, d, v = l.split()
        s[(qid, d)] = float(v)
    by = {}
    for l in open(run):
        qid, _, d, r, *_ = l.split()
        if depth is None or int(r) <= depth:
            by.setdefault(qid, []).append((int(r), d))
    with open(out, "w") as f:
        for qid, rows in by.items():
            rows.sort()
            order = sorted(range(len(rows)), key=lambda j: (-s[(qid, rows[j][1])], j))
            for rr, j in enumerate(order):
                f.write(f"{qid} Q0 {rows[j][1]} {rr + 1} {len(order) - rr} judge\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--queries", nargs="*", default=[])
    ap.add_argument("--texts")
    ap.add_argument("--depth", type=int)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--prefix", type=int, default=96, help="page prefix in WordPieces (input length prefix + 32)")
    a = ap.parse_intermixed_args()  # positionals may follow --queries / --out
    if a.cmd == "vocab":
        vocab(a.args[0])
    elif a.cmd == "propose":
        propose(a.args[0], a.args[1], int(a.args[2]), a.args[3])
    elif a.cmd == "review":
        review(a.args[0], a.args[1])
    elif a.cmd == "exchange":
        exchange(a.args[0], a.args[1])
    elif a.cmd == "judge":
        judge(a.queries, a.args, a.out, prefix=a.prefix)
    elif a.cmd == "bench":
        bench(a.args[0], prefix=a.prefix)
    elif a.cmd == "rank":
        rank(a.args[0], a.args[1], a.args[2], a.depth)
    elif a.cmd == "judge-texts":
        judge_texts(a.queries, a.texts, a.args, a.out, a.depth or 160, part=a.part, parts=a.parts, prefix=a.prefix)
    else:
        sys.exit(__doc__)
