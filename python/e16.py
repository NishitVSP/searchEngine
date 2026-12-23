"""E16 (E16.md): MiniLM judge workers, their correctness checks and their timing on the laptop GPU.

  e16.py verify REQS.jsonl OUT_DIR QRELS_DIR CONFIG...   logits of every pair under each config; agreement with "base" and with
                                                 the stored reference; input identity; metrics (DOC/PASS sets)
  e16.py bench  REQS.jsonl OUT.json FIRST COUNT REPS CONFIG...
                                                 interleaved timing: per repetition each config (rotated order) runs 20
                                                 warm-up requests, then requests FIRST..FIRST+COUNT back to back
  e16.py profile REQS.jsonl OUT.json FIRST COUNT CONFIG...   CUDA-event breakdown per request

Config grammar, joined by "+": base | vec | pad=224|len8|sort8|bucket | b=N | eager | graphs | compile[=mode] | overlap.
"base" is E13g's evaluation code (e13_eval.py's judge(), per request); every other config starts from "vec" (vectorized
assembly into pinned buffers, one synchronization per request) with pad=224 and b=32 unless given.
"""
import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e10_models import JUDGE, JUDGE_REV  # noqa: E402

BUCKETS = (64, 96, 128, 160, 192, 224)
CLS, SEP = 101, 102
WIDTH = 224          # E13g's fixed row width: 192 document tokens + the 32-token query slot


def gpu_state():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,clocks.sm,clocks.mem,power.draw,memory.used",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10).stdout.strip().split(", ")
        f = lambda x: float(x) if x not in ("[N/A]", "") else None
        return {"temp_c": f(r[0]), "sm_mhz": f(r[1]), "mem_mhz": f(r[2]), "power_w": f(r[3]), "mem_used_mib": f(r[4])}
    except Exception:
        return {}


class Req:
    """One request: query ids, the documents' ids as one flat array, lengths, and the full row lengths."""
    __slots__ = ("set", "qid", "q", "keys", "flat", "dlen", "starts", "rlen", "ref", "docs")

    def __init__(self, r):
        self.set, self.qid, self.keys = r["set"], r["qid"], r["keys"]
        self.q = np.asarray(r["q"], dtype=np.int64)
        self.docs = r["docs"]
        self.dlen = np.array([len(d) for d in r["docs"]], dtype=np.int64)
        self.flat = np.fromiter((t for d in r["docs"] for t in d), dtype=np.int64, count=int(self.dlen.sum()))
        self.starts = np.concatenate([[0], np.cumsum(self.dlen)[:-1]]).astype(np.int64)
        self.rlen = len(self.q) + 3 + self.dlen
        self.ref = r.get("ref")


def load_reqs(path):
    return [Req(json.loads(l)) for l in open(path)]


def load_model(eager=False):
    from transformers import AutoModelForSequenceClassification
    kw = {"attn_implementation": "eager"} if eager else {}
    m = AutoModelForSequenceClassification.from_pretrained(JUDGE, revision=JUDGE_REV, **kw)
    return m.to("cuda").half().eval()


def parse(cfg):
    c = {"base": False, "pad": "224", "b": 32, "eager": False, "graphs": False, "compile": None, "overlap": False}
    for part in cfg.split("+"):
        if part == "base":
            c["base"] = True
        elif part == "vec":
            pass
        elif part.startswith("pad="):
            c["pad"] = part[4:]
        elif part.startswith("b="):
            c["b"] = int(part[2:])
        elif part in ("eager", "graphs", "overlap"):
            c[part] = True
        elif part.startswith("compile"):
            c["compile"] = part.split("=", 1)[1] if "=" in part else "default"
        else:
            raise SystemExit(f"unknown config part {part}")
    return c


def plan(req, c):
    """Microbatches: (row indices in the batch, padded width)."""
    n, b = len(req.dlen), c["b"]
    r8 = lambda x: int(-(-x // 8) * 8)
    if c["pad"] == "224":
        return [(np.arange(i, min(i + b, n)), WIDTH) for i in range(0, n, b)]
    if c["pad"] == "len8":
        w = r8(req.rlen.max())
        return [(np.arange(i, min(i + b, n)), w) for i in range(0, n, b)]
    order = np.argsort(req.rlen, kind="stable")
    out = []
    for i in range(0, n, b):
        idx = order[i:i + b]
        m = int(req.rlen[idx].max())
        w = r8(m) if c["pad"] == "sort8" else next(x for x in BUCKETS if x >= m)
        out.append((idx, w))
    return out


def assemble(req, idx, w, ids, ty, mask):
    """Rows idx of a request into the top-left of preallocated (B, >=w) int64 arrays: [CLS] q [SEP] doc [SEP]."""
    k, ql = len(idx), len(req.q)
    ids[:k, :w] = 0; ty[:k, :w] = 0; mask[:k, :w] = 0
    ids[:k, 0] = CLS; ids[:k, 1:ql + 1] = req.q; ids[:k, ql + 1] = SEP
    dl = req.dlen[idx]
    rows = np.repeat(np.arange(k), dl)
    tot = int(dl.sum())
    first = np.repeat(req.starts[idx], dl)
    within = np.arange(tot) - np.repeat(np.cumsum(dl) - dl, dl)
    ids[rows, ql + 2 + within] = req.flat[first + within]
    rl = ql + 3 + dl
    ids[np.arange(k), rl - 1] = SEP
    cols = np.arange(w)
    mask[:k, :w] = cols[None, :] < rl[:, None]
    ty[:k, :w] = (cols[None, :] >= ql + 2) & (cols[None, :] < rl[:, None])


class Judge:
    def __init__(self, cfg, models):
        self.cfg, self.c = cfg, parse(cfg)
        self.model = models["eager" if self.c["eager"] else "sdpa"]
        self.fwd = self.model
        self.compile_s = 0.0
        if self.c["compile"]:
            from torch._dynamo import config as dynamo_config
            dynamo_config.cache_size_limit = 64            # one compiled graph per (batch, width) shape
            mode = None if self.c["compile"] == "default" else self.c["compile"]
            self.fwd = torch.compile(self.model, mode=mode, dynamic=False)
        # each microbatch of a request is assembled contiguously, (k, w) after the one before, in flat pinned buffers
        self.bufs = [tuple(torch.zeros(256 * WIDTH, dtype=torch.int64).pin_memory() for _ in range(3)) for _ in range(2)]
        self.graphs = {}
        self.stream = torch.cuda.Stream() if self.c["overlap"] else None

    # ---- base: e13_eval.py's judge(), applied to one request ----
    def score_base(self, req):
        out = []
        pairs = [(req.q.tolist(), d) for d in req.docs]
        with torch.inference_mode():
            for i in range(0, len(pairs), 32):
                batch = pairs[i:i + 32]
                n = 192 + 32
                ids = np.zeros((len(batch), n), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
                for j, (qi, di) in enumerate(batch):
                    row = [CLS] + qi + [SEP] + di + [SEP]
                    ids[j, :len(row)] = row; m[j, :len(row)] = 1; ty[j, len(qi) + 2:len(row)] = 1
                t = lambda a: torch.from_numpy(a).cuda()
                out += self.model(input_ids=t(ids), attention_mask=t(m), token_type_ids=t(ty)).logits.float().squeeze(-1).cpu().tolist()
        return np.asarray(out, dtype=np.float32)

    def precompile(self, rows_set=(160,), widths=range(8, WIDTH + 1, 8)):
        """Compile (or capture) every (rows, width) shape a request can produce, before serving; returns seconds."""
        if not (self.c["compile"] or self.c["graphs"]):
            return 0.0
        t0 = time.perf_counter()
        with torch.inference_mode():
            for k in rows_set:
                for w in widths:
                    a = torch.zeros((k, w), dtype=torch.int64, device="cuda"); a[:, 0] = CLS
                    m = torch.ones_like(a); t = torch.zeros_like(a)
                    self.run_graph(a, m, t) if self.c["graphs"] else self.fwd(input_ids=a, attention_mask=m, token_type_ids=t)
        torch.cuda.synchronize()
        return time.perf_counter() - t0

    def run_graph(self, ids, mask, ty):
        key = tuple(ids.shape)
        g = self.graphs.get(key)
        if g is None:
            si, sm, st = ids.clone(), mask.clone(), ty.clone()
            s = torch.cuda.Stream()
            s.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(s):
                for _ in range(3):
                    self.fwd(input_ids=si, attention_mask=sm, token_type_ids=st)
            torch.cuda.current_stream().wait_stream(s)
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                so = self.fwd(input_ids=si, attention_mask=sm, token_type_ids=st).logits
            g = self.graphs[key] = (graph, si, sm, st, so)
        graph, si, sm, st, so = g
        si.copy_(ids); sm.copy_(mask); st.copy_(ty)
        graph.replay()
        return so

    def prepare(self, req, slot=0):
        """Host side: assemble every microbatch of the request into pinned buffers (slot = which double buffer)."""
        mbs = plan(req, self.c)
        ids, ty, mask = self.bufs[slot]
        rows, parts, off = [], [], 0
        for idx, w in mbs:
            k = len(idx)
            v = lambda b: b[off:off + k * w].view(k, w).numpy()
            assemble(req, idx, w, v(ids), v(ty), v(mask))
            parts.append((off, k, w)); rows.append(idx); off += k * w
        return parts, rows

    def gpu(self, parts, slot=0, stream=None):
        ids, ty, mask = self.bufs[slot]
        n = sum(k * w for _, k, w in parts)
        if stream is not None:
            with torch.cuda.stream(stream):
                gi = ids[:n].to("cuda", non_blocking=True); gt = ty[:n].to("cuda", non_blocking=True); gm = mask[:n].to("cuda", non_blocking=True)
            ev = torch.cuda.Event(); ev.record(stream)
            torch.cuda.current_stream().wait_event(ev)
        else:
            gi = ids[:n].to("cuda", non_blocking=True); gt = ty[:n].to("cuda", non_blocking=True); gm = mask[:n].to("cuda", non_blocking=True)
        outs = []
        for off, k, w in parts:
            a, m, t = (x[off:off + k * w].view(k, w) for x in (gi, gm, gt))
            if self.c["graphs"]:
                outs.append(self.run_graph(a, m, t).clone())
            else:
                outs.append(self.fwd(input_ids=a, attention_mask=m, token_type_ids=t).logits)
        return torch.cat(outs).float().squeeze(-1)

    def score(self, req):
        if self.c["base"]:
            return self.score_base(req)
        with torch.inference_mode():
            parts, rows = self.prepare(req)
            z = self.gpu(parts).cpu().numpy()
        out = np.empty(len(req.dlen), dtype=np.float32)
        out[np.concatenate(rows)] = z
        return out

    def stream_all(self, reqs):
        """overlap: a host thread prepares request n+1 into the other pinned buffer while the GPU runs request n.
        Returns per-request latency (s) from the start of its preparation to its scores on the host, and the wall."""
        q = queue.Queue(maxsize=1)
        free = [threading.Event(), threading.Event()]
        for e in free:
            e.set()
        t_start = {}

        def producer():
            with torch.inference_mode():
                for i, r in enumerate(reqs):
                    slot = i % 2
                    free[slot].wait(); free[slot].clear()
                    t_start[i] = time.perf_counter()
                    q.put((i, slot, *self.prepare(r, slot)))
            q.put(None)

        th = threading.Thread(target=producer, daemon=True)
        lat, w0 = [], time.perf_counter()
        th.start()
        with torch.inference_mode():
            while (item := q.get()) is not None:
                i, slot, parts, rows = item
                z = self.gpu(parts, slot, self.stream)
                ev = torch.cuda.Event(); ev.record(self.stream)
                ev.synchronize()               # the copy out of this slot is done: the producer may reuse it
                free[slot].set()
                zz = z.cpu().numpy()
                out = np.empty(len(reqs[i].dlen), dtype=np.float32); out[np.concatenate(rows)] = zz
                np.argsort(-out, kind="stable")
                lat.append(time.perf_counter() - t_start[i])
        th.join()
        return lat, time.perf_counter() - w0


def ranking(scores):
    return np.argsort(-scores, kind="stable")      # ties: candidate (BM25) order, as e13_eval.py


def models_for(cfgs):
    need = {"eager" if parse(c)["eager"] else "sdpa" for c in cfgs}
    return {k: load_model(eager=(k == "eager")) for k in need}


# ------------------------------------------------------------------ verify
def metrics_of(reqs, scores, qrels):
    import ir_measures
    from ir_measures import nDCG, RR
    res = {}
    for s in sorted({r.set for r in reqs}):
        lines = []
        for r, z in zip(reqs, scores):
            if r.set == s:
                o = ranking(z)
                lines += [ir_measures.ScoredDoc(r.qid, str(r.keys[i]), float(len(o) - k)) for k, i in enumerate(o)]
        if s in qrels:
            m = RR @ 10 if s == "dev" else nDCG @ 10
            per = {x.query_id: x.value for x in ir_measures.iter_calc([m], qrels[s], lines)}
            res[s] = {"metric": str(m), "value": float(np.mean(list(per.values()))), "per_query": per}   # as e13_eval.py
    return res


def verify(reqs_path, out, qrels_dir, *cfgs):
    import ir_measures
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    reqs = load_reqs(reqs_path)
    qrels = {}
    for s in sorted({r.set for r in reqs}):
        p = Path(qrels_dir) / f"{s}.qrels"
        if p.exists():
            qrels[s] = list(ir_measures.read_trec_qrels(str(p)))
    models = models_for(cfgs)
    # input identity: the assembled rows of every config, before padding, against base's rows
    all_scores, summary = {}, {"requests": len(reqs), "pairs": int(sum(len(r.dlen) for r in reqs)), "configs": {}}
    for cfg in cfgs:
        j = Judge(cfg, models)
        t0 = time.perf_counter()
        sc = [j.score(r) for r in reqs]
        torch.cuda.synchronize()
        all_scores[cfg] = sc
        np.save(out / f"logits-{cfg.replace('=', '_')}.npy", np.concatenate(sc))
        ident = True
        if not j.c["base"]:
            for r in reqs[:50]:
                parts, rows = j.prepare(r)
                ids, ty, mask = j.bufs[0]
                for (off, k, w), idx in zip(parts, rows):
                    a, m, t = (x[off:off + k * w].view(k, w).numpy() for x in (ids, mask, ty))
                    for row, i in enumerate(idx):
                        L = int(m[row].sum())
                        want = [CLS] + r.q.tolist() + [SEP] + list(r.docs[i]) + [SEP]
                        if a[row, :L].tolist() != want or L != len(want) or int(t[row].sum()) != len(r.docs[i]) + 1 \
                                or a[row, L:].any() or m[row, L:].any():
                            ident = False
        summary["configs"][cfg] = {"seconds": time.perf_counter() - t0, "inputs_identical_first_50_requests": ident,
                                   "compile_s": j.compile_s}
        print(cfg, "done", round(time.perf_counter() - t0, 1), "s", flush=True)
    base = all_scores[cfgs[0]]
    bm = metrics_of(reqs, base, qrels)
    for cfg in cfgs:
        sc = all_scores[cfg]
        d = np.concatenate(sc) - np.concatenate(base)
        top1 = np.mean([ranking(a)[0] == ranking(b)[0] for a, b in zip(sc, base)])
        top10 = np.mean([len(set(ranking(a)[:10]) & set(ranking(b)[:10])) / 10 for a, b in zip(sc, base)])
        disp = max(int(np.abs(np.argsort(ranking(a)) - np.argsort(ranking(b))).max()) for a, b in zip(sc, base))
        m = metrics_of(reqs, sc, qrels)
        rec = summary["configs"][cfg]
        rec.update({"max_abs_diff": float(np.abs(d).max()), "mean_abs_diff": float(np.abs(d).mean()), "rmse": float(np.sqrt((d ** 2).mean())),
                    "identical": bool((d == 0).all()), "top1_agreement": float(top1), "top10_overlap": float(top10), "max_rank_displacement": disp,
                    "metrics": {s: v["value"] for s, v in m.items()}, "metric_change_vs_first": {s: m[s]["value"] - bm[s]["value"] for s in m}})
        if reqs[0].ref is not None:
            rz = [(z, r.ref) for r, z in zip(reqs, sc)]
            pr = [(float(a), b) for z, ref in rz for a, b in zip(z, ref) if b is not None]
            if pr:
                diffs = np.array([abs(round(a, 6) - b) for a, b in pr])
                rec["vs_stored_reference"] = {"pairs": len(pr), "identical_at_6_decimals": int((diffs < 5e-7).sum()), "max_abs_diff": float(diffs.max())}
        print(cfg, json.dumps({k: v for k, v in rec.items() if k != "metrics"}), flush=True)
    (out / "verify.json").write_text(json.dumps(summary, indent=1))


# ------------------------------------------------------------------ bench
def bench(reqs_path, out, first, count, reps, *cfgs):
    reqs = load_reqs(reqs_path)
    first, count, reps = int(first), int(count), int(reps)
    seq, warm = reqs[first:first + count], reqs[max(0, first - 20):first] or reqs[-20:]
    models = models_for(cfgs)
    judges = {}
    rows_set = sorted({len(x) for r in reqs for x, _ in [(r.dlen, 0)] if len(x)} | {min(len(r.dlen), 160) for r in reqs})
    for c in cfgs:
        t0 = time.perf_counter()
        j = Judge(c, models)
        pre = j.precompile(rows_set=[k for k in rows_set if k >= 1][:4] if len(rows_set) <= 4 else (160,))
        for r in warm[:3] + seq[:3]:          # first calls: any shape left, timed apart
            j.score(r)
        torch.cuda.synchronize()
        j.compile_s = time.perf_counter() - t0
        j.precompile_s = pre
        judges[c] = j
    res = {"gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "requests": count, "first": first,
           "pairs_per_rep": int(sum(len(r.dlen) for r in seq)), "setup_s": {c: j.compile_s for c, j in judges.items()},
           "precompile_s": {c: j.precompile_s for c, j in judges.items()}, "rows_per_request": rows_set, "runs": []}
    rl = np.concatenate([r.rlen for r in seq])
    res["row_lengths"] = {"mean": float(rl.mean()), "p50": float(np.median(rl)), "max": int(rl.max()), "share_at_most_128": float((rl <= 128).mean())}
    for c, j in judges.items():
        pads = [w * len(idx) for r in seq for idx, w in plan(r, j.c)] if not j.c["base"] else [WIDTH * len(r.dlen) for r in seq]
        res.setdefault("padding", {})[c] = {"padded_tokens": int(sum(pads)), "real_tokens": int(rl.sum()), "waste": 1 - float(rl.sum()) / sum(pads)}
    for rep in range(reps):
        order = cfgs[rep % len(cfgs):] + cfgs[:rep % len(cfgs)]
        for c in order:
            j = judges[c]
            torch.cuda.reset_peak_memory_stats()
            for r in warm:
                j.score(r)
            torch.cuda.synchronize()
            before = gpu_state()
            if j.c["overlap"]:
                lat, wall = j.stream_all(seq)
                svc = list(np.diff([0.0] + list(np.cumsum(lat))))   # not used for throughput
            else:
                lat, w0 = [], time.perf_counter()
                for r in seq:
                    a = time.perf_counter()
                    ranking(j.score(r))
                    lat.append(time.perf_counter() - a)
                wall = time.perf_counter() - w0
            after = gpu_state()
            ms = np.array(lat) * 1e3
            run = {"rep": rep, "config": c, "pairs_per_s": res["pairs_per_rep"] / wall, "requests_per_s": count / wall,
                   "ms_mean": float(ms.mean()), "ms_p50": float(np.median(ms)), "ms_p95": float(np.percentile(ms, 95)), "ms_p99": float(np.percentile(ms, 99)),
                   "peak_mem_mib": torch.cuda.max_memory_allocated() / 2 ** 20, "gpu_before": before, "gpu_after": after}
            res["runs"].append(run)
            if rep == 0:
                res.setdefault("service_ms", {})[c] = ms.tolist()
            print(rep, c, round(run["pairs_per_s"]), "pairs/s", f"p50 {run['ms_p50']:.1f} p99 {run['ms_p99']:.1f} ms", flush=True)
    summ = {}
    for c in cfgs:
        v = [r for r in res["runs"] if r["config"] == c]
        summ[c] = {"pairs_per_s_median": float(np.median([r["pairs_per_s"] for r in v])), "pairs_per_s_min": float(min(r["pairs_per_s"] for r in v)),
                   "pairs_per_s_max": float(max(r["pairs_per_s"] for r in v)), "ms_p50_median": float(np.median([r["ms_p50"] for r in v])),
                   "ms_p99_median": float(np.median([r["ms_p99"] for r in v])), "peak_mem_mib": float(max(r["peak_mem_mib"] for r in v))}
    b0 = summ[cfgs[0]]["pairs_per_s_median"]
    for c in cfgs:
        summ[c]["speedup_vs_first"] = summ[c]["pairs_per_s_median"] / b0
    res["summary"] = summ
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(summ, indent=1))


# ------------------------------------------------------------------ profile
def profile(reqs_path, out, first, count, *cfgs):
    reqs = load_reqs(reqs_path)[int(first):int(first) + int(count)]
    models = models_for(cfgs)
    res = {}
    for c in cfgs:
        j = Judge(c, models)
        for r in reqs[:10]:
            j.score(r)
        parts_ms = {"assembly": [], "h2d": [], "model": [], "d2h": [], "sort": [], "total": []}
        ev = lambda: torch.cuda.Event(enable_timing=True)
        with torch.inference_mode():
            for r in reqs:
                torch.cuda.synchronize()
                t0 = time.perf_counter()
                if j.c["base"]:
                    # base interleaves assembly, copies and compute per batch: assembly is timed on the host apart
                    pairs = [(r.q.tolist(), d) for d in r.docs]
                    asm = h2d = mdl = d2h = 0.0
                    out_l = []
                    for i in range(0, len(pairs), 32):
                        a0 = time.perf_counter()
                        batch = pairs[i:i + 32]
                        ids = np.zeros((len(batch), WIDTH), dtype=np.int64); ty = np.zeros_like(ids); m = np.zeros_like(ids)
                        for k, (qi, di) in enumerate(batch):
                            row = [CLS] + qi + [SEP] + di + [SEP]
                            ids[k, :len(row)] = row; m[k, :len(row)] = 1; ty[k, len(qi) + 2:len(row)] = 1
                        asm += time.perf_counter() - a0
                        e0, e1, e2, e3 = ev(), ev(), ev(), ev()
                        e0.record()
                        g = [torch.from_numpy(x).cuda() for x in (ids, m, ty)]
                        e1.record()
                        lg = j.model(input_ids=g[0], attention_mask=g[1], token_type_ids=g[2]).logits
                        e2.record()
                        out_l += lg.float().squeeze(-1).cpu().tolist()
                        e3.record(); torch.cuda.synchronize()
                        h2d += e0.elapsed_time(e1); mdl += e1.elapsed_time(e2); d2h += e2.elapsed_time(e3)
                    s0 = time.perf_counter(); ranking(np.asarray(out_l)); srt = time.perf_counter() - s0
                    rec = (asm * 1e3, h2d, mdl, d2h, srt * 1e3)
                else:
                    a0 = time.perf_counter()
                    p, rows = j.prepare(r)
                    asm = time.perf_counter() - a0
                    ids, ty, mask = j.bufs[0]
                    n = sum(k * w for _, k, w in p)
                    e0, e1, e2, e3 = ev(), ev(), ev(), ev()
                    e0.record()
                    gi = ids[:n].to("cuda", non_blocking=True); gt = ty[:n].to("cuda", non_blocking=True); gm = mask[:n].to("cuda", non_blocking=True)
                    e1.record()
                    outs = []
                    for off, k, w in p:
                        a, m, t = (x[off:off + k * w].view(k, w) for x in (gi, gm, gt))
                        outs.append(j.run_graph(a, m, t).clone() if j.c["graphs"] else j.fwd(input_ids=a, attention_mask=m, token_type_ids=t).logits)
                    e2.record()
                    z = torch.cat(outs).float().squeeze(-1).cpu().numpy()
                    e3.record(); torch.cuda.synchronize()
                    s0 = time.perf_counter()
                    o = np.empty(len(r.dlen), dtype=np.float32); o[np.concatenate(rows)] = z; ranking(o)
                    srt = time.perf_counter() - s0
                    rec = (asm * 1e3, e0.elapsed_time(e1), e1.elapsed_time(e2), e2.elapsed_time(e3), srt * 1e3)
                for k, v in zip(("assembly", "h2d", "model", "d2h", "sort"), rec):
                    parts_ms[k].append(v)
                parts_ms["total"].append((time.perf_counter() - t0) * 1e3)
        res[c] = {k: {"mean": float(np.mean(v)), "p50": float(np.median(v)), "p99": float(np.percentile(v, 99))} for k, v in parts_ms.items()}
        print(c, json.dumps({k: round(v["mean"], 3) for k, v in res[c].items()}), flush=True)
    # query tokenization (CPU, per query)
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
    t0 = time.perf_counter()        # approximate: the decoded query text, tokenized again
    for r in reqs:
        tok(tok.decode(r.q.tolist()), add_special_tokens=False)
    res["query_tokenization_ms_mean"] = (time.perf_counter() - t0) * 1e3 / len(reqs)
    Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"verify": verify, "bench": bench, "profile": profile}[sys.argv[1]](*sys.argv[2:])
