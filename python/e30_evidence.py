"""E30 (docs/astra-directive-2026-12-25a-overnight.md): how much useful evidence fits in an agent's reading budget?

Reference blocks from the directive, unchanged: tokenize, starts, extract, check_extract, cases, baselines,
score_spans, evaluate_public, check_offsets, numerical_report. The registered run (REGISTRY-25A.md §E30):
  e30_evidence.py checks                      the directive's synthetic checks
  e30_evidence.py run DEV.json OUT.json [PROD_SPANS.jsonl]
      per question: every arm's (hit, words, best IoU), two-excerpt indicator, selection CPU time; per-article
      accumulation; micro and article-macro coverage; the long-input slice (> 512 whitespace words); article-cluster
      paired bootstrap (10,000 draws, seed 251004) for each registered difference; the production 280-byte snippet
      interval as a separate control when PROD_SPANS (from `se snippet-spans`, UTF-8 byte offsets) is given.
Only aggregates leave the runner; question ids and texts stay in RUNNER_TEMP.
"""
import hashlib
import json
import re
import sys
import time
from collections import Counter
from math import log
from pathlib import Path

# Whitespace-word budgets. Keep character and UTF-8 offsets to the unmodified page.
IGNORE = set("a an and are as at be by did do does for from had has have how in is it of on or the to was were what when where which who why with".split())

def tokenize(text):
    return [(m.group().casefold().strip(".,:;!?()[]{}<>-_/\"'"), m.start(), m.end())
            for m in re.finditer(r"\S+", text)]

def starts(n, k):
    if n <= k:
        return [0]
    z = list(range(0,n-k+1,8))
    if z[-1] != n-k:
        z.append(n-k)
    return z

def extract(page, query, budget=96, exhaustive=False):
    if budget < 16 or budget % 2:
        raise ValueError("invalid budget")
    q = [w for w,_,_ in tokenize(query) if w and w not in IGNORE]
    qset = set(q)
    ts = tokenize(page)
    n = len(ts)
    if not n:
        return []
    words = [w for w,_,_ in ts]
    freq = Counter(w for w in words if w in qset)
    # Counts within this page only. Query-specific, bounded, integer weights.
    unigram = {x: round(100*(1+min(4,log((n+1)/(1+freq[x]))))) for x in qset}
    pairs = set(zip(q,q[1:]))
    events = []
    for i,w in enumerate(words):
        if w in unigram:
            events.append((i, i+1, w))
        if i and (words[i-1],w) in pairs:
            events.append((i-1, i+1, (words[i-1],w)))
    def weight(term):
        if isinstance(term,tuple):
            return (unigram[term[0]]+unigram[term[1]])//4
        return unigram[term]
    def score(c):
        return sum(weight(t)*(4+int(v>=2)) for t,v in c.items() if v)
    def windows(k):
        for i in starts(n,k):
            j = min(n,i+k)
            c = Counter(t for a,b,t in events if i <= a and b <= j)
            yield score(c), i, j, c
    # On ties prefer one excerpt, then earlier start(s).
    best = min(windows(budget),key=lambda x:(-x[0],x[1]))
    key = (-best[0],1,best[1])
    picked = [(best[1],best[2])]
    if n > budget:
        small = sorted(windows(budget//2), key=lambda x:(-x[0],x[1]))
        for i,(s,a,b,c) in enumerate(small):
            if not exhaustive and 2*s-400 < -key[0]:
                break
            for j in range(i+1,len(small)):
                t,u,v,d = small[j]
                if not exhaustive and s+t-400 < -key[0]:
                    break
                if not (b <= u or v <= a):
                    continue
                spans = sorted([(a,b),(u,v)])
                trial = (400-score(c+d),2,spans[0][0],spans[1][0])
                if trial < key:
                    key, picked = trial, spans
    return [(ts[a][1],ts[b-1][2]) for a,b in picked]

def check_extract():
    from random import Random
    rng = Random(251003)
    for _ in range(500):
        page = " ".join(rng.choices(["water","α","π","café","café","x","b","z","🚀"], k=rng.randrange(300)))
        q = rng.choice(["x water", "café b", "the", "z b α π", "🚀", "what water z", "unknown"])
        ans = extract(page,q)
        assert ans == extract(page,q,exhaustive=True)
        assert sum(len(page[a:b].split()) for a,b in ans) <= 96
        assert all(x[1] <= y[0] for x,y in zip(ans,ans[1:]))
        for a,b in ans:
            i,j = len(page[:a].encode()),len(page[:b].encode())
            assert page.encode()[i:j].decode() == page[a:b]
    print("500 excerpt checks passed")

# Use with tokenize, starts and extract from the block above.

def cases(article):
    parts = [p["context"] for p in article["paragraphs"]]
    page = "\n\n".join(parts)
    offset = 0
    for p in article["paragraphs"]:
        context = p["context"]
        for qa in p["qas"]:
            if qa["is_impossible"]:
                continue
            gold = set()
            for answer in qa["answers"]:
                a = answer["answer_start"]
                b = a+len(answer["text"])
                if not (0 <= a < b <= len(context) and context[a:b] == answer["text"]):
                    raise ValueError("invalid official character offsets")
                gold.add((a+offset,b+offset))
            if not gold:
                raise ValueError("missing answer")
            yield qa["id"], page, qa["question"], sorted(gold)
        offset += len(context)+2

def baselines(page, query, budget=96):
    toks = tokenize(page)
    if not toks:
        return {k:[] for k in ("lead","density","bm25","split")}
    q = set(x for x,_,_ in tokenize(query) if x and x not in IGNORE)
    def block(i,k):
        return toks[i][1], toks[min(len(toks),i+k)-1][2]
    def scored(k):
        docs = []
        df = Counter()
        for i in starts(len(toks),k):
            tf = Counter(w for w,_,_ in toks[i:i+k] if w in q)
            df.update(tf.keys())
            docs.append((i,tf))
        N = len(docs)
        idf = {x: log(1+(N-d+.5)/(d+.5)) for x,d in df.items()}
        for i,tf in docs:
            z = sum(idf[x]*v*1.9/(v+0.9) for x,v in sorted(tf.items()))
            yield z,sum(tf.values()),i
    cont = list(scored(budget))
    b = max(cont, key=lambda x:(x[0],-x[2]))[2]
    d = max(cont, key=lambda x:(x[1],-x[2]))[2]
    spans = []
    for _,_,i in sorted(scored(budget//2),key=lambda x:(-x[0],x[2])):
        a,e = block(i,budget//2)
        if all(e<=u or a>=v for u,v in spans):
            spans.append((a,e))
        if len(spans)==2:
            break
    if len(spans)<2:
        spans = [block(b,budget)]
    return {"lead":[block(0,budget)],"density":[block(d,budget)],
            "bm25":[block(b,budget)],"split":sorted(spans)}

def score_spans(page, spans, gold):
    chars = sum(b-a for a,b in spans)
    size = sum(len(page[a:b].split()) for a,b in spans)
    if size>96 or any(not 0<=a<b<=len(page) for a,b in spans):
        raise ValueError("budget or source interval")
    if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("out of order or overlapping")
    hit = int(any(a<=s and t<=b for s,t in gold for a,b in spans))
    best = 0.0
    for s,t in gold:
        inter = sum(max(0,min(t,b)-max(s,a)) for a,b in spans)
        best = max(best,inter/(chars+t-s-inter))
    return hit, size, best

def evaluate_public(path):
    raw = Path(path).read_bytes()
    if len(raw)!=4370528 or hashlib.sha256(raw).hexdigest() != "80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8":
        raise ValueError("unexpected version")
    data = json.loads(raw)["data"]
    seen = set()
    for aid,article in enumerate(data):
        for qid,page,q,gold in cases(article):
            if qid in seen:
                raise ValueError("duplicate")
            seen.add(qid)
            methods = baselines(page,q)
            methods["choice"] = extract(page,q)
            yield aid, qid, {k:score_spans(page,v,gold) for k,v in methods.items()}

def check_offsets():
    sample = {"paragraphs":[{"context":"A café","qas":[]},
        {"context":"π is here.","qas":[{"question":"Where is π?","is_impossible":False,
        "id":"fixture","answers":[{"answer_start":0,"text":"π"}]}]}]}
    qid,page,q,gold = next(cases(sample))
    assert gold==[(8,9)] and page[8:9]=="π"
    assert score_spans(page,[(0,6)],gold)[0]==0
    assert score_spans(page,[(8,9)],gold)==(1,1,1.0)
    assert all(score_spans(page,v,gold)[0]==1 for v in baselines(page,q).values())
    # A copied answer string at the wrong occurrence must not pass.
    assert score_spans("yes yes",[(0,3)],[(4,7)])[0]==0
    print("source offset checks passed")

def numerical_report(path):
    n = 0
    sums = {}
    for aid,qid,arms in evaluate_public(path):
        n += 1
        for arm, values in arms.items():
            z = sums.setdefault(arm, [0,0,0.0])
            for j,v in enumerate(values):
                z[j] += v
    if n == 0:
        raise ValueError("empty release")
    return {"n": n, "means": {a:[x/n for x in v] for a,v in sums.items()}}


# ----------------------------------------------------------------------------- registered run
ARMS = ("lead", "density", "bm25", "split", "choice")
CONTRASTS = (("choice", "bm25"), ("choice", "split"), ("choice", "lead"), ("choice", "density"))
B, SEED = 10000, 251004


def checks():
    check_extract()
    check_offsets()


def byte_to_char(page, a, b):
    enc = page.encode()
    return len(enc[:a].decode()), len(enc[:b].decode())


def run(dev, out, prod=None):
    """Every answerable question; per-article sums; micro, macro, long slice, bootstrap; production control if given."""
    import numpy as np
    raw = Path(dev).read_bytes()
    if len(raw) != 4370528 or hashlib.sha256(raw).hexdigest() != "80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8":
        raise SystemExit("checksum failed: E30 blocked")
    data = json.loads(raw)["data"]
    prod_spans = {}
    if prod:
        for l in open(prod, encoding="utf-8"):
            r = json.loads(l)
            prod_spans[r["key"]] = (r["start"], r["end"])
    arms = list(ARMS) + (["prod280"] if prod_spans else [])
    per = []        # (article, long, {arm: (hit, words, iou, bytes)}, two_excerpts, cpu_ms)
    impossible = 0
    invalid = Counter()
    seen = set()
    for aid, article in enumerate(data):
        impossible += sum(qa["is_impossible"] for p in article["paragraphs"] for qa in p["qas"])
        for qid, page, q, gold in cases(article):
            if qid in seen:
                raise ValueError("duplicate")
            seen.add(qid)
            t0 = time.process_time()
            choice = extract(page, q)
            cpu = (time.process_time() - t0) * 1e3
            methods = baselines(page, q)
            methods["choice"] = choice
            if prod_spans:
                key = hashlib.sha256((str(aid) + "\x00" + q).encode()).hexdigest()
                a, b = byte_to_char(page, *prod_spans[key])
                methods["prod280"] = [(a, b)] if b > a else []
            row = {}
            for k, v in methods.items():
                if k == "prod280":   # a 280-byte budget, not 96 words: scored without the word cap
                    hit = int(any(a <= s and t <= b for s, t in gold for a, b in v))
                    words = sum(len(page[a:b].split()) for a, b in v)
                    chars = sum(b - a for a, b in v)
                    iou = max((sum(max(0, min(t, b) - max(s, a)) for a, b in v) /
                               (chars + t - s - sum(max(0, min(t, b) - max(s, a)) for a, b in v)) for s, t in gold), default=0.0)
                else:
                    try:
                        hit, words, iou = score_spans(page, v, gold)
                    except ValueError:
                        invalid[k] += 1
                        hit, words, iou = 0, 0, 0.0
                nbytes = sum(len(page[a:b].encode()) for a, b in v)
                row[k] = (hit, words, iou, nbytes)
            per.append((aid, len(page.split()) > 512, row, int(len(choice) == 2), cpu))
    n = len(per)
    arts = sorted({p[0] for p in per})
    hits = {k: np.array([p[2][k][0] for p in per], dtype=float) for k in arms}
    art_ix = np.array([arts.index(p[0]) for p in per])
    long_mask = np.array([p[1] for p in per])
    # article-cluster bootstrap: resample articles, include all their questions, micro = total hits / total questions
    rng = np.random.default_rng(SEED)
    A = len(arts)
    sums = {k: np.bincount(art_ix, weights=hits[k], minlength=A) for k in arms}
    cnt = np.bincount(art_ix, minlength=A).astype(float)
    draws = rng.integers(0, A, size=(B, A))
    w = np.zeros((B, A))
    for b_ in range(B):
        w[b_] = np.bincount(draws[b_], minlength=A)
    tot = w @ cnt
    boot = {k: (w @ sums[k]) / tot for k in arms}
    res = {"questions": n, "articles": A, "impossible_excluded": impossible, "invalid_offsets_or_budget": dict(invalid),
           "long_slice_questions": int(long_mask.sum()), "arms": {}, "contrasts": {}}
    for k in arms:
        micro = float(hits[k].mean())
        macro = float(np.mean([sums[k][i] / cnt[i] for i in range(A)]))
        res["arms"][k] = {"micro": micro, "macro": macro, "ci95": [float(np.percentile(boot[k], 2.5)), float(np.percentile(boot[k], 97.5))],
                          "long_slice": float(hits[k][long_mask].mean()) if long_mask.any() else None,
                          "mean_words": float(np.mean([p[2][k][1] for p in per])),
                          "mean_bytes": float(np.mean([p[2][k][3] for p in per])),
                          "p99_bytes": float(np.percentile([p[2][k][3] for p in per], 99)),
                          "mean_iou": float(np.mean([p[2][k][2] for p in per]))}
    for a, b in CONTRASTS + ((("choice", "prod280"),) if prod_spans else ()):
        d = boot[a] - boot[b]
        res["contrasts"][f"{a}-{b}"] = {"delta": float(hits[a].mean() - hits[b].mean()),
                                         "ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                                         "long_slice_delta": float(hits[a][long_mask].mean() - hits[b][long_mask].mean()) if long_mask.any() else None}
    cpu = np.array([p[4] for p in per])
    res["choice_two_excerpt_share"] = float(np.mean([p[3] for p in per]))
    res["choice_cpu_ms"] = {"p50": float(np.percentile(cpu, 50)), "p95": float(np.percentile(cpu, 95))}
    best_long = max(("bm25", "split", "lead", "density"), key=lambda k: res["arms"][k]["long_slice"] or 0)
    g = res["contrasts"]
    res["gate"] = {"vs_bm25": g["choice-bm25"]["delta"] >= 0.010 and g["choice-bm25"]["ci95"][0] > 0,
                   "vs_split": g["choice-split"]["delta"] >= 0.010 and g["choice-split"]["ci95"][0] > 0,
                   "long_slice_vs_best_control": (res["arms"]["choice"]["long_slice"] - res["arms"][best_long]["long_slice"]) >= -0.005,
                   "best_long_control": best_long, "zero_invalid": not invalid}
    res["gate"]["passes"] = all(res["gate"][k] for k in ("vs_bm25", "vs_split", "long_slice_vs_best_control", "zero_invalid"))
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("questions", "articles", "impossible_excluded", "gate", "choice_two_excerpt_share")}, indent=1))
    print({k: round(v["micro"], 4) for k, v in res["arms"].items()})


def prod_input(dev, out):
    """JSONL for `se snippet-spans`: per answerable question, a key (sha256 of article id and question), the joined
    page and the question. Stays in RUNNER_TEMP."""
    data = json.loads(Path(dev).read_bytes())["data"]
    with open(out, "w", encoding="utf-8") as f:
        for aid, article in enumerate(data):
            for qid, page, q, gold in cases(article):
                key = hashlib.sha256((str(aid) + "\x00" + q).encode()).hexdigest()
                f.write(json.dumps({"key": key, "text": page, "query": q}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    {"checks": checks, "run": run, "prod-input": prod_input}[sys.argv[1]](*sys.argv[2:])
