"""25A §5 live 160 path (L1-L2), registered before it runs. A Python coordinator over 14 Rust shard servers
(`se e17-serve`, one per v1 shard, C2 lookahead-heads, --floor) and the real MiniLM-L6 fbf9045 judge (fp32, CUDA).

Per request, in one process, timed by stage:
  retrieval  shallow E17 on all 14 shards in parallel (Q+1 domain from the precomputed E21-Q route and budget: the
             LightGBM router runs offline here, labelled), the E23 certificate rule (python/e23_repair.py `needed`,
             planner "keyed"), exact repairs on the shards whose ranges need them, merge to the certified top 160
  evidence   page text from a materialized subset (the texts of the 600 requests' candidates; a miss is an error,
             labelled "materialized candidate subset", not a full store)
  judge      the 24E v1 assembly (e19v2: lead + evidence <= 192, query <= 29 ids, idf from the summed df), one batch
  response   the judge order of the 160
Arrivals: open loop, exponential gaps (seed), 200 warm-up requests (training ids disjoint from the 400), then the 400.
Equivalence: the live certified head equals the offline exact top 160 of the same domain, and the live top ten equals
the offline judge order (cached Gate B/C logits) within 1e-4. Faults: a stalled shard (SIGSTOP) and a killed shard must
produce explicit errors (no partial ranking).
  live160.py run RATE SEED OUT.json      one run (warm-up, then the 400)
  live160.py faults OUT.json             the fault tests
"""
import json
import math
import os
import queue
import random
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e23_repair as ER  # noqa: E402

HOME = Path.home()
SHARDS = 14
E27 = HOME / "se-runs/e27"
SE = os.environ.get("SE_BIN", str(HOME / "se-target/release/se"))
TIMEOUT_S = 5.0


class Shard:
    def __init__(self, s):
        env = dict(os.environ, SE_POSTINGS_ADVICE="lookahead-heads", SE_LOOKAHEAD_KB="32")
        self.p = subprocess.Popen([SE, "e17-serve", "--index", str(HOME / f"se-runs/e23b-v1/p{s}/idx"), "--ranges", "64", "--floor"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env=env)
        self.lock = threading.Lock()
        self.unit = json.loads((HOME / f"se-runs/e23b-v1/p{s}/idx/meta.json").read_text())["score_unit"]
        self.docs = json.loads((HOME / f"se-runs/e23b-v1/p{s}/idx/meta.json").read_text())["docs"]
        self.q = queue.Queue()
        self.stale = 0
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        for line in self.p.stdout:
            self.q.put(line)
        self.q.put(None)

    def call(self, req):
        with self.lock:
            try:
                self.p.stdin.write(json.dumps(req) + "\n"); self.p.stdin.flush()
            except (BrokenPipeError, OSError) as e:
                raise RuntimeError(f"shard write failed: {e}")
            deadline = time.perf_counter() + TIMEOUT_S
            while True:
                try:
                    line = self.q.get(timeout=max(0.0, deadline - time.perf_counter()))
                except queue.Empty:
                    raise RuntimeError("shard timeout")
                if line is None:
                    raise RuntimeError("shard exited")
                r = json.loads(line)
                if r.get("id") == req["id"]:
                    return r
                self.stale += 1          # a late reply to an abandoned request is discarded


def load_inputs(sets):
    """Per (set, qid): query text and, per shard, the route and Q+1 budget; offline H160 and judge logits."""
    qtext, route, budget = {}, {}, {}
    for s in sets:
        for l in open(E27 / f"{s}.tsv", encoding="utf-8"):
            q, t = l.rstrip("\n").split("\t", 1)
            qtext[(s, q)] = t
        for sh in range(SHARDS):
            w = E27 / s / "w" / str(sh)
            for l in open(w / "q.route"):
                q, r = l.rstrip("\n").split("\t")
                route[(s, q, sh)] = [int(x) for x in r.split(",") if x]
            for l in open(w / "budgets-q1.tsv"):
                q, b = l.rstrip("\n").split("\t")
                budget[(s, q, sh)] = int(b)
    pools, heads = {}, {}
    for s in sets:
        P = json.loads((E27 / s / "pools.json").read_text())["pools"]
        pools[s], heads[s] = P["P"], P["X"]          # X[:160] is the offline exact certified head
    return qtext, route, budget, pools, heads


def retrieve(shards, s, q, t, route, budget, rid):
    """Certified top 160 over the 14 shards: shallow, the E23 rule, repairs, merge."""
    t0 = time.perf_counter()
    res = [None] * SHARDS
    errs = []
    def one(i):
        try:
            res[i] = shards[i].call({"id": rid, "op": "shallow", "q": t, "route": route[(s, q, i)], "budget": budget[(s, q, i)], "m": 4, "k": 160})
        except RuntimeError as e:
            errs.append(str(e))
    th = [threading.Thread(target=one, args=(i,)) for i in range(SHARDS)]
    for x in th: x.start()
    for x in th: x.join()
    if errs:
        raise RuntimeError(errs[0])
    t1 = time.perf_counter()
    init = ER.topk([ER.key(h, shards[i].unit, i) for i in range(SHARDS) for h in res[i]["retained"]], 160)
    Tkey = init[-1] if len(init) == 160 else None
    T = -Tkey[0] if Tkey else None
    reps = []
    for i in range(SHARDS):
        rl = math.ceil(shards[i].docs / ER.NRANGES)
        need = [r for r, c in res[i]["certs"] if ER.needed("keyed", c, shards[i].unit, i, r, rl, T, Tkey)]
        if need:
            fl = 0 if T is None else max(0, math.ceil(T / shards[i].unit - 1e-9) - 2)
            reps.append((i, need, fl))
    rep = {}
    def two(i, need, fl):
        try:
            rep[i] = shards[i].call({"id": rid, "op": "repair", "q": t, "ranges": need, "floor": fl, "k": 160})
        except RuntimeError as e:
            errs.append(str(e))
    th = [threading.Thread(target=two, args=x) for x in reps]
    for x in th: x.start()
    for x in th: x.join()
    if errs:
        raise RuntimeError(errs[0])
    keys = [ER.key(h, shards[i].unit, i) for i in range(SHARDS) for h in res[i]["retained"]]
    keys += [ER.key(h, shards[i].unit, i) for i, r in rep.items() for h in r["hits"]]
    ext = {}
    for i in range(SHARDS):
        for h in res[i]["retained"]:
            ext[(i, h[2])] = str(h[0])
        for h in rep.get(i, {}).get("hits", []):
            ext[(i, h[2])] = str(h[0])
    head = ER.topk(keys, 160)
    t2 = time.perf_counter()
    return [ext[(k[1], k[2])] for k in head], {"shallow_ms": (t1 - t0) * 1e3, "repair_ms": (t2 - t1) * 1e3, "repairs": len(reps),
                                                "shard_shallow_us_max": max(r["us"] for r in res)}


class Judge:
    def __init__(self, sets):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        import e13
        from e10_models import JUDGE, JUDGE_REV
        self.torch, self.e13 = torch, e13
        self.tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
        self.model = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV).eval().to("cuda")
        self.sep = self.tok.convert_tokens_to_ids(e13.SEP_TOKEN)
        D = json.loads((E27 / "judge/df.json").read_text())
        self.N, self.df = D["n_docs"], D["df"]
        self.text = {}
        self.mode = os.environ.get("LIVE_JUDGE", "fp32")
        if self.mode == "fp16opt":       # the costed serving judge: E16-opt, fp16, len8 padding, compiled, one batch of 160
            import e16
            self.e16 = e16
            self.j16 = e16.Judge("vec+pad=len8+b=160+compile", {"sdpa": e16.load_model()})
            self.precompile_s = self.j16.precompile(rows_set=(160,))

    def load_texts(self, need):
        """The materialized evidence: the first 240 token ids of each candidate's text (as the judge reads them)."""
        ids, txt = [], []
        for l in open(E27 / "judge/texts.jsonl", encoding="utf-8"):
            o = json.loads(l)
            if str(o["id"]) in need:
                ids.append(str(o["id"])); txt.append(o["text"][:12000])
                if len(txt) == 4096:
                    self._tok(ids, txt); ids, txt = [], []
        if txt:
            self._tok(ids, txt)

    def _tok(self, ids, txt):
        for d, x in zip(ids, self.tok(txt, add_special_tokens=False)["input_ids"]):
            self.text[d] = np.asarray(x[:240], dtype=np.uint16)

    def score(self, s, q, t, docs):
        e13, tok = self.e13, self.tok
        t0 = time.perf_counter()
        missing = [d for d in docs if d not in self.text]
        if missing:
            raise RuntimeError(f"evidence missing for {len(missing)} candidates")
        sdf = self.df.get(f"{s}\t{q}", {})
        qidf = {st: e13.bm25_idf(sdf.get(st, 1), self.N) for w in e13.lex_tokens(t) if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
        qi = tok(t, add_special_tokens=False)["input_ids"][:29]
        rows = []
        for d in docs:
            x = self.text[d].tolist()
            di = list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x), x, qidf, self.sep)[0]) if len(x) > 192 else x
            rows.append([tok.cls_token_id] + qi + [tok.sep_token_id] + di + [tok.sep_token_id])
        if self.mode == "fp16opt":
            t1 = time.perf_counter()
            dis = [r[len(qi) + 2:-1] for r in rows]
            req = self.e16.Req({"set": s, "qid": q, "keys": docs, "q": qi, "docs": dis})
            lg = self.j16.score(req).tolist()
            t2 = time.perf_counter()
            return lg, {"assemble_ms": (t1 - t0) * 1e3, "gpu_ms": (t2 - t1) * 1e3}
        n = max(len(r) for r in rows)
        ids = np.zeros((len(rows), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
        for j, r in enumerate(rows):
            ids[j, :len(r)] = r; m[j, :len(r)] = 1; ty[j, len(qi) + 2:len(r)] = 1
        t1 = time.perf_counter()
        torch = self.torch
        with torch.inference_mode():
            lg = self.model(input_ids=torch.from_numpy(ids).cuda(), attention_mask=torch.from_numpy(m).cuda(),
                            token_type_ids=torch.from_numpy(ty).cuda()).logits.float().squeeze(-1).tolist()
        torch.cuda.synchronize()
        t2 = time.perf_counter()
        return lg, {"assemble_ms": (t1 - t0) * 1e3, "gpu_ms": (t2 - t1) * 1e3}


def workload():
    """200 warm-up training ids (the last 200 of the frozen training order, disjoint from the 400) and the 400."""
    order = [l.strip() for l in open(E27 / "t2ktrain-perm.order")]
    warm = [("t2ktrain", q) for q in order[-200:]]
    val = [("t2kval", l.split("\t", 1)[0]) for l in open(E27 / "t2kval.tsv", encoding="utf-8")]
    return warm, val


def run(out_dir, *cells):
    """cells: RATE:SEED ... ; inputs and evidence load once, shard servers start fresh for each cell."""
    qtext, route, budget, pools, heads = load_inputs(["t2ktrain", "t2kval"])
    warm, val = workload()
    judge = Judge(["t2ktrain", "t2kval"])
    judge.load_texts({d for s, q in warm + val for d in pools[s][q][:160] + heads[s][q][:160]})
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    for c in cells:
        rate, seed = c.split(":")
        one_run(float(rate), int(seed), Path(out_dir) / f"live-{rate}-{seed}.json", qtext, route, budget, heads, judge, warm, val)


def one_run(rate, seed, out, qtext, route, budget, heads, judge, warm, val):
    shards = [Shard(i) for i in range(SHARDS)]
    offline = {}
    for l in open(E27 / "judge/judge.tsv"):
        s, q, d, z = l.split()
        if s == "t2kval":
            offline[(q, d)] = float(z)
    reqs = warm + val
    rng = random.Random(seed)
    sched, t = [], 0.0
    for _ in reqs:
        t += rng.expovariate(rate)
        sched.append(t)
    start = time.perf_counter() + 1.0
    rq = queue.Queue(); jq = queue.Queue(); done = {}
    def feeder():
        for i, (r, at) in enumerate(zip(reqs, sched)):
            d = start + at - time.perf_counter()
            if d > 0:
                time.sleep(d)
            rq.put((i, r, start + at))
        rq.put(None)
    def retriever():
        while True:
            x = rq.get()
            if x is None:
                jq.put(None); return
            i, (s, q), at = x
            t0 = time.perf_counter()
            try:
                head, st = retrieve(shards, s, q, qtext[(s, q)], route, budget, i)
                jq.put((i, s, q, at, t0, head, st))
            except RuntimeError as e:
                done[i] = {"error": str(e), "client_ms": (time.perf_counter() - at) * 1e3}
    def judger():
        while True:
            x = jq.get()
            if x is None:
                return
            i, s, q, at, t0, head, st = x
            tj = time.perf_counter()
            try:
                lg, js = judge.score(s, q, qtext[(s, q)], head)
                order = sorted(range(len(head)), key=lambda j: (-lg[j], j))
                end = time.perf_counter()
                done[i] = {"set": s, "qid": q, "head": head, "top10": [head[j] for j in order[:10]], "logits": lg,
                           "queue_ms": (t0 - at) * 1e3, "retrieval_ms": (tj - t0) * 1e3, "judge_wait_ms": 0.0, **st, **js,
                           "client_ms": (end - at) * 1e3}
            except RuntimeError as e:
                done[i] = {"error": str(e), "client_ms": (time.perf_counter() - at) * 1e3}
    th = [threading.Thread(target=f) for f in (feeder, retriever, judger)]
    for x in th: x.start()
    for x in th: x.join()
    for sh in shards:
        sh.p.stdin.close(); sh.p.wait(timeout=10)
    scored = [done.get(i, {"error": "missing"}) for i in range(len(warm), len(reqs))]
    ok = [r for r in scored if "error" not in r]
    head_mismatch = sum(r["head"] != heads["t2kval"][r["qid"]][:160] for r in ok)
    order_mismatch, worst = 0, 0.0
    for r in ok:
        z = [offline[(r["qid"], d)] for d in r["head"]]
        worst = max(worst, max(abs(a - b) for a, b in zip(r["logits"], z)))
        o = [r["head"][j] for j in sorted(range(len(z)), key=lambda j: (-z[j], j))[:10]]
        order_mismatch += o != r["top10"]
    cl = sorted(r["client_ms"] for r in scored)
    pct = lambda p: cl[max(0, math.ceil(len(cl) * p) - 1)]
    res = {"rate": rate, "seed": seed, "requests": len(scored), "errors": len(scored) - len(ok), "head_mismatch": head_mismatch,
           "top10_order_mismatch": order_mismatch, "max_logit_delta_vs_offline": worst,
           "client_ms": {"p50": pct(.5), "p95": pct(.95), "p99": pct(.99), "max": cl[-1]},
           "p99_over_median": pct(.99) / pct(.5), "within_1s": sum(c <= 1000 for c in cl) / len(cl),
           "stage_ms_mean": {k: float(np.mean([r[k] for r in ok])) for k in ("queue_ms", "shallow_ms", "repair_ms", "assemble_ms", "gpu_ms", "retrieval_ms")},
           "repairs_mean": float(np.mean([r["repairs"] for r in ok])),
           "offered_rps": len(reqs) / sched[-1], "stale_replies": sum(sh.stale for sh in shards),
           "labels": {"routing": "precomputed (E21-Q LightGBM, offline)", "evidence": "materialized candidate subset",
                      "judge": ("real MiniLM-L6 fbf9045 fp32 eager on the laptop RTX 3050" if judge.mode == "fp32" else
                                "real MiniLM-L6 fbf9045 fp16 E16-opt (len8, compiled) on the laptop RTX 3050; logit checks are against the fp32 offline cache"),
                      "network": "pipes on one machine", "evidence_store": "first 240 token ids per candidate, materialized subset",
                      "judge_mode": judge.mode}}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("rate", "seed", "errors", "head_mismatch", "top10_order_mismatch", "max_logit_delta_vs_offline",
                                          "client_ms", "within_1s")}), flush=True)


def smoke(n, out):
    """Training-query check before the registered runs: n warm-up requests through retrieval + judge, closed loop."""
    n = int(n)
    qtext, route, budget, pools, heads = load_inputs(["t2ktrain"])
    warm, _ = workload()
    warm = warm[:n]
    judge = Judge(["t2ktrain"])
    judge.load_texts({d for s, q in warm for d in heads[s][q][:160]})
    shards = [Shard(i) for i in range(SHARDS)]
    offline = {}
    want = {q for _, q in warm}
    for l in open(E27 / "judge/judge.tsv"):
        s, q, d, z = l.split()
        if s == "t2ktrain" and q in want:
            offline[(q, d)] = float(z)
    res = {"n": n, "head_mismatch": 0, "max_logit_delta": 0.0, "ms": []}
    for i, (s, q) in enumerate(warm):
        t0 = time.perf_counter()
        head, st = retrieve(shards, s, q, qtext[(s, q)], route, budget, i)
        lg, js = judge.score(s, q, qtext[(s, q)], head)
        res["ms"].append(round((time.perf_counter() - t0) * 1e3, 2))
        res.setdefault("stages", []).append({**st, **js})
        res["head_mismatch"] += head != heads[s][q][:160]
        z = [offline.get((q, d)) for d in head]
        if None not in z:
            res["max_logit_delta"] = max(res["max_logit_delta"], max(abs(a - b) for a, b in zip(lg, z)))
    for sh in shards:
        sh.p.stdin.close(); sh.p.wait(timeout=10)
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("n", "head_mismatch", "max_logit_delta")}), "ms p50", float(np.median(res["ms"])),
          {k: round(float(np.median([x[k] for x in res["stages"]])), 1) for k in res["stages"][0]})


def faults(out):
    """A stalled shard (SIGSTOP) and a killed shard: the request must fail explicitly, never return a partial ranking."""
    qtext, route, budget, pools, heads = load_inputs(["t2ktrain"])
    warm, _ = workload()
    shards = [Shard(i) for i in range(SHARDS)]
    s, q = warm[0]
    res = {}
    head, _ = retrieve(shards, s, q, qtext[(s, q)], route, budget, 1)
    res["healthy_equals_offline"] = head == heads[s][q][:160]
    os.kill(shards[3].p.pid, signal.SIGSTOP)
    try:
        retrieve(shards, s, q, qtext[(s, q)], route, budget, 2); res["stalled"] = "returned a ranking (FAIL)"
    except RuntimeError as e:
        res["stalled"] = f"explicit error: {e}"
    os.kill(shards[3].p.pid, signal.SIGCONT)
    shards[5].p.kill(); shards[5].p.wait()
    try:
        retrieve(shards, s, q, qtext[(s, q)], route, budget, 3); res["killed"] = "returned a ranking (FAIL)"
    except RuntimeError as e:
        res["killed"] = f"explicit error: {e}"
    res["passes"] = res["healthy_equals_offline"] and res["stalled"].startswith("explicit") and res["killed"].startswith("explicit")
    for sh in shards:
        try:
            sh.p.kill()
        except OSError:
            pass
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def quality(out):
    """Descriptive: the costed fp16 E16-opt judge against the fp32 reference cache on the 400 validation heads
    (MRR@10, binary train qrels, ties by head position), so the priced judge's quality is measured, not assumed."""
    os.environ["LIVE_JUDGE"] = "fp16opt"
    qtext, route, budget, pools, heads = load_inputs(["t2kval"])
    judge = Judge(["t2kval"])
    val = [q for _, q in workload()[1]]
    judge.load_texts({d for q in val for d in heads["t2kval"][q][:160]})
    z32 = {}
    for l in open(E27 / "judge/judge.tsv"):
        s, q, d, z = l.split()
        if s == "t2kval":
            z32[(q, d)] = float(z)
    pos = {}
    for l in open(HOME / "se-data/msmarco/train2k.qrels"):     # the qrels E28's locked 400 used (scripts/e28-extend.sh)
        q, _, d, g = l.split()[:4]
        if int(g) > 0:
            pos.setdefault(q, set()).add(d)
    def rr(head, lg, q):
        order = sorted(range(len(head)), key=lambda j: (-lg[j], j))[:10]
        return next((1.0 / (r + 1) for r, j in enumerate(order) if head[j] in pos.get(q, ())), 0.0)
    a, b, t10 = [], [], 0
    for q in val:
        head = heads["t2kval"][q][:160]
        lg16, _ = judge.score("t2kval", q, qtext[("t2kval", q)], head)
        lg32 = [z32[(q, d)] for d in head]
        a.append(rr(head, lg32, q)); b.append(rr(head, lg16, q))
        o16 = sorted(range(160), key=lambda j: (-lg16[j], j))[:10]; o32 = sorted(range(160), key=lambda j: (-lg32[j], j))[:10]
        t10 += set(o16) == set(o32)
    a, b = np.array(a), np.array(b)
    ix = np.random.default_rng(251007).integers(0, len(a), size=(20000, len(a)))
    dd = (b - a)[ix].mean(axis=1)
    res = {"queries": len(a), "mrr10_fp32": float(a.mean()), "mrr10_fp16opt": float(b.mean()), "delta": float((b - a).mean()),
           "ci95": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))], "same_top10_set": t10,
           "label": "descriptive; certified heads X[:160] of the locked 400; fp32 = the Gate C cache"}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res))

if __name__ == "__main__":
    {"run": run, "faults": faults, "smoke": smoke, "quality": quality}[sys.argv[1]](*sys.argv[2:])
