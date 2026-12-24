"""E25-DIAG (E25-DIAG.md, directive 24 Dec §9): why DL22 falls with corpus size.

Per query, size and policy (A, Q, E, H): J = the judged nDCG@10 (MiniLM order of the policy's merged top 160, as
e19v2.py), O = nDCG@10 of the pool's best ordering by known grade with the full query IDCG. Exact identity:
    1 - J_Q = (1 - O_H) + (O_H - O_Q) + (O_Q - J_Q)
(full-domain candidate shortfall, routing-induced opportunity change, ordering loss on Q's pool); also O_H - J_H.
Slopes are least squares over log10(size), with bootstrap intervals that resample query ids shared across sizes
(10,000 draws, seed 2401).

  e25_diag.py run ROOT_DIR      ROOT_DIR holds full/{results,merged,shards} and n3000000/, n10000000/ likewise
"""
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
SIZES = {"n3000000": 3000658, "n10000000": 9999204, "full": 138364198}
POL = ("A", "Q", "E", "H")


def read_run(p):
    by = defaultdict(list)
    for l in open(p):
        q, _, d, r, s, *_ = l.split()
        by[q].append((int(r), d, float(s)))
    return {q: sorted(v) for q, v in by.items()}


def qrels(p):
    rel = defaultdict(dict)
    for l in open(p):
        q, _, d, g = l.split()
        rel[q][d] = int(g)
    return rel


def ndcg10(ranked, rel_q):
    dcg = sum(rel_q.get(d, 0) / math.log2(i + 2) for i, d in enumerate(ranked[:10]))   # trec_eval linear gain, as e19v2
    ideal = sorted(rel_q.values(), reverse=True)[:10]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def oracle(pool, rel_q):
    return ndcg10(sorted(pool, key=lambda d: -rel_q.get(d, 0)), rel_q)


def slope(ys, xs):
    xs, ys = np.asarray(xs), np.asarray(ys)
    return float(((xs - xs.mean()) * (ys - ys.mean())).sum() / ((xs - xs.mean()) ** 2).sum())


def load_size(root, label, s):
    """Policies' merged pools (from the results) and judge logits; returns per-query J and O for each policy."""
    res = root / label / "results"
    rel = qrels(res / f"{s}.qrels")
    logit = {}
    for l in open(res / "judge.tsv"):
        ss, q, d, z = l.split()
        if ss == s:
            logit[(q, d)] = float(z)
    out = {}
    for p in POL:
        run = read_run(res / "runs" / f"{p}-{s}.trec")
        for q in rel:
            pool = [d for _, d, _ in run.get(q, [])][:160]
            order = [pool[i] for i in sorted(range(len(pool)), key=lambda j: (-logit.get((q, pool[j]), -1e9), j))]
            out.setdefault(q, {})[p] = {"J": ndcg10(order, rel[q]), "O": oracle(pool, rel[q]), "pool": pool,
                                         "R160": (sum(rel[q].get(d, 0) >= 2 for d in pool) / max(1, sum(g >= 2 for g in rel[q].values()))),
                                         "judged10": sum(d in rel[q] for d in order[:10]) / 10,
                                         "judged160": sum(d in rel[q] for d in pool) / max(1, len(pool))}
    return out, rel


def shingles(t, k=5):
    w = re.sub(r"\s+", " ", t.lower()).strip().split(" ")
    if len(w) < k:
        return {" ".join(w)}
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def dup_pairs(docs, text):
    sh = [shingles(text.get(d, "")) for d in docs]
    n = 0
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            a, b = sh[i], sh[j]
            if a and b and len(a & b) / len(a | b) >= 0.85:
                n += 1
    return n


def certified_pools(root, label, s, depths=(160, 320, 640), policy="H"):
    """Union of the 14 shards' local H160 lists; the global top-d is certified for a query when every full local list's
    160th score is strictly below the d-th merged score (no shard can hold an unreturned document above the cutoff)."""
    shards = sorted((root / label / "shards").glob("*/"))
    sub = "" if label == "full" else label
    local = []
    for sd in shards:
        p = sd / sub / "runs" / f"{policy}-{s}.trec" if sub else sd / "runs" / f"{policy}-{s}.trec"
        if p.exists():
            local.append(read_run(p))
    out = {}
    expected = int(__import__("os").environ.get("E25_SHARDS", "14"))
    if len(local) != expected:                   # 24E §5.6: an absent shard manifest makes every query uncertified
        raise SystemExit(f"certification refused: {len(local)} of {expected} shard runs present")
    for q in set().union(*[set(r) for r in local]):
        rows, lows = [], []
        missing = any(q not in r for r in local)   # a missing qid record (not an empty list) is not proof of exhaustion
        for r in local:
            v = r.get(q, [])
            rows += [(sc, d) for _, d, sc in v]
            if len(v) >= 160:
                lows.append(v[159][2])
        rows.sort(key=lambda x: (-x[0], x[1]))
        out[q] = {}
        for dep in depths:
            if missing:
                out[q][dep] = (False, [d for _, d in rows[:dep]])
                continue
            if len(rows) < dep:
                # shorter than the depth: complete only if every local list is proven exhausted (< 160 local hits)
                out[q][dep] = (all(len(r.get(q, [])) < 160 for r in local), [d for _, d in rows])
                continue
            cut = rows[dep - 1][0]
            ok = all(lo < cut for lo in lows)
            out[q][dep] = (ok, [d for _, d in rows[:dep]])
    return out, len(local)


def run(root):
    root = Path(root)
    rng = np.random.default_rng(2401)
    res = {}
    for s in ("dl21", "dl22"):
        per = {}
        rels = {}
        for label in SIZES:
            per[label], rels[label] = load_size(root, label, s)
        qids = sorted(set.intersection(*[set(v) for v in per.values()]))
        # replay check against e19v2's own report
        replay = {}
        for label in SIZES:
            ej = json.loads((root / label / "results" / "e19v2.json").read_text())[s]
            replay[label] = {p: round(float(np.mean([per[label][q][p]["J"] for q in qids])) - ej[p]["quality"], 4) for p in POL}
        terms = {}
        for label in SIZES:
            d = per[label]
            terms[label] = {
                "J_Q": np.array([d[q]["Q"]["J"] for q in qids]), "J_H": np.array([d[q]["H"]["J"] for q in qids]),
                "J_E": np.array([d[q]["E"]["J"] for q in qids]),
                "t1_candidate_shortfall": np.array([1 - d[q]["H"]["O"] for q in qids]),
                "t2_routing_opportunity": np.array([d[q]["H"]["O"] - d[q]["Q"]["O"] for q in qids]),
                "t3_ordering_Q": np.array([d[q]["Q"]["O"] - d[q]["Q"]["J"] for q in qids]),
                "ordering_H": np.array([d[q]["H"]["O"] - d[q]["H"]["J"] for q in qids]),
                "O_H": np.array([d[q]["H"]["O"] for q in qids]), "O_Q": np.array([d[q]["Q"]["O"] for q in qids]),
                "R160_H": np.array([d[q]["H"]["R160"] for q in qids]), "R160_Q": np.array([d[q]["Q"]["R160"] for q in qids]),
                "judged10_Q": np.array([d[q]["Q"]["judged10"] for q in qids]), "judged160_Q": np.array([d[q]["Q"]["judged160"] for q in qids])}
            # identity check per query
            ident = 1 - terms[label]["J_Q"] - (terms[label]["t1_candidate_shortfall"] + terms[label]["t2_routing_opportunity"] + terms[label]["t3_ordering_Q"])
            assert np.abs(ident).max() < 1e-12
        xs = [math.log10(SIZES[l]) for l in SIZES]
        rec = {"queries": len(qids), "replay_minus_e19v2": replay, "means": {}, "slopes": {}, "slope_ci95": {}}
        for k in terms["full"]:
            rec["means"][k] = {l: float(terms[l][k].mean()) for l in SIZES}
            rec["slopes"][k] = slope([terms[l][k].mean() for l in SIZES], xs)
        boots = defaultdict(list)
        n = len(qids)
        for _ in range(10000):
            idx = rng.integers(0, n, n)
            for k in ("J_Q", "J_H", "t1_candidate_shortfall", "t2_routing_opportunity", "t3_ordering_Q", "ordering_H", "O_H"):
                boots[k].append(slope([terms[l][k][idx].mean() for l in SIZES], xs))
        for k, v in boots.items():
            rec["slope_ci95"][k] = [float(np.quantile(v, .025)), float(np.quantile(v, .975))]
        # endpoint changes 3M -> 138M
        rec["change_3M_to_138M"] = {k: rec["means"][k]["full"] - rec["means"][k]["n3000000"] for k in rec["means"]}
        # duplicates (observable proxy: 5-word shingle Jaccard >= .85) among Q's judged top 10 and H's top 160
        texts = {}
        for label, f in (("full", root / "full" / "merged" / "all-texts.jsonl"), ("ladder", root / "ladder-merged" / "all-texts.jsonl")):
            if f.exists():
                for l in open(f, encoding="utf-8"):
                    o = json.loads(l)
                    texts[str(o["id"])] = o["text"]
        dup = {}
        for label in SIZES:
            d = per[label]
            dup[label] = {"Q_top10_dup_pairs_mean": float(np.mean([dup_pairs(d[q]["Q"]["pool"][:10], texts) for q in qids])),
                          "text_coverage_Q160": float(np.mean([np.mean([x in texts for x in d[q]["Q"]["pool"]]) if d[q]["Q"]["pool"] else 1 for q in qids]))}
        rec["duplicates_proxy"] = dup
        # depth: certified deeper H pools
        depth = {}
        for label in SIZES:
            pools, nshards = certified_pools(root, label, s)
            cert = {dep: [q for q in qids if q in pools and pools[q][dep][0]] for dep in (160, 320, 640)}
            o = {dep: float(np.mean([oracle(pools[q][dep][1], rels[label][q]) for q in cert[dep]])) if cert[dep] else None for dep in (160, 320, 640)}
            both = [q for q in qids if q in pools and pools[q][320][0]]
            gain = float(np.mean([oracle(pools[q][320][1], rels[label][q]) - oracle(pools[q][160][1], rels[label][q]) for q in both])) if both else None
            depth[label] = {"shards": nshards, "certified_share": {dep: len(cert[dep]) / len(qids) for dep in cert}, "O_mean_certified": o,
                            "O320_minus_O160_on_certified": gain}
        rec["depth"] = depth
        res[s] = rec
        print(s, json.dumps({"replay": replay, "slopes": {k: round(v, 4) for k, v in rec["slopes"].items()}}, indent=None))
    # evidence length (D3): Q160 candidates at 138M above 192 / 240 / 480 WordPieces
    try:
        sys.path.insert(0, str(REPO / "python"))
        from transformers import AutoTokenizer
        from e10_models import JUDGE, JUDGE_REV
        tok = AutoTokenizer.from_pretrained(JUDGE, revision=JUDGE_REV)
        texts = {}
        for l in open(root / "full" / "merged" / "all-texts.jsonl", encoding="utf-8"):
            o = json.loads(l)
            texts[str(o["id"])] = o["text"]
        lens = {}
        for s in ("dl21", "dl22"):
            run = read_run(root / "full" / "results" / "runs" / f"Q-{s}.trec")
            ids = sorted({d for v in run.values() for _, d, _ in v[:160] if d in texts})
            ln = [len(x) for x in tok([texts[d][:12000] for d in ids], add_special_tokens=False)["input_ids"]]
            lens[s] = {"candidates": len(ids), "gt192": float(np.mean([x > 192 for x in ln])), "gt240": float(np.mean([x > 240 for x in ln])),
                       "gt480": float(np.mean([x > 480 for x in ln]))}
        res["lengths_Q160_138M"] = lens
    except Exception as e:  # noqa: BLE001
        res["lengths_Q160_138M"] = {"error": str(e)}
    o = REPO / "runs/phase24-dec/dl22"
    o.mkdir(parents=True, exist_ok=True)
    (o / "e25.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res.get("lengths_Q160_138M")))


if __name__ == "__main__" and sys.argv[1] == "run":
    run(*sys.argv[2:])


def depth_prepare(root, out, policy="H"):
    """D6: pairs for H's certified 320-deep pools at 138M not already judged, plus 300 already-judged control pairs."""
    root, out = Path(root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = root / "full" / "results"
    for f in ("df.json", "dl21.tsv", "dl22.tsv"):
        (out / f).write_bytes((res / f).read_bytes())
    have = set()
    for l in open(res / "judge.tsv"):
        s, q, d, _ = l.split()
        have.add((s, q, d))
    new, pools = set(), {}
    for s in ("dl21", "dl22"):
        P, _ = certified_pools(root, "full", s, policy=policy)
        pools[s] = {q: {"certified": P[q][320][0], "pool": P[q][320][1]} for q in P}
        for q, v in pools[s].items():
            for d in v["pool"]:
                if (s, q, d) not in have:
                    new.add((s, q, d))
    rng = np.random.default_rng(2402)
    have_l = sorted(have)
    control = [have_l[i] for i in rng.choice(len(have_l), 300, replace=False)]
    with open(out / "pairs.tsv", "w") as f:
        for p in sorted(new) + control:
            f.write("\t".join(p) + "\n")
    need = {d for _, _, d in new} | {d for _, _, d in control}
    with open(out / "texts.jsonl", "w", encoding="utf-8") as g:
        seen = set()
        for p in [root / "full/merged/all-texts.jsonl"] + sorted((root / "full/shards").glob("*/texts.jsonl")):
            for l in open(p, encoding="utf-8"):
                o = json.loads(l)
                if str(o["id"]) in need and str(o["id"]) not in seen:
                    seen.add(str(o["id"]))
                    g.write(l if l.endswith("\n") else l + "\n")
    (out / "pools.json").write_text(json.dumps(pools))
    (out / "control.json").write_text(json.dumps(control))
    print(json.dumps({"new_pairs": len(new), "control": len(control), "texts": len(seen)}))


def depth_report(root, out, policy="H"):
    root, out = Path(root), Path(out)
    res = root / "full" / "results"
    logit = {}
    for l in open(res / "judge.tsv"):
        s, q, d, z = l.split()
        logit[(s, q, d)] = float(z)
    old = dict(logit)
    new = {}
    for l in open(out / "judge-0.tsv"):
        s, q, d, z = l.split()
        new[(s, q, d)] = float(z)
    control = [tuple(x) for x in json.loads((out / "control.json").read_text())]
    dev = max(abs(new[c] - old[c]) for c in control)
    logit.update({k: v for k, v in new.items() if k not in old})
    pools = json.loads((out / "pools.json").read_text())
    rng = np.random.default_rng(2403)
    rec = {"control_pairs": len(control), "control_max_abs_logit_diff": dev}
    for s in ("dl21", "dl22"):
        rel = qrels(res / f"{s}.qrels")
        qs = sorted(q for q in rel if q in pools[s] and pools[s][q]["certified"])
        j = {}
        for dep in (160, 320):
            vals = []
            for q in qs:
                pool = pools[s][q]["pool"][:dep]
                order = [pool[i] for i in sorted(range(len(pool)), key=lambda x: (-logit[(s, q, pool[x])], x))]
                vals.append(ndcg10(order, rel[q]))
            j[dep] = np.array(vals)
        d = j[320] - j[160]
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)]
        rec[s] = {"certified_queries": len(qs), "of": len(rel), "J_H160": float(j[160].mean()), "J_H320": float(j[320].mean()),
                  "gain": float(d.mean()), "gain_ci95": [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
                  "wins": int((d > 0).sum()), "losses": int((d < 0).sum())}
    o = REPO / "runs/phase24-dec/dl22"
    rec["policy"] = policy
    (o / ("e25-depth.json" if policy == "H" else f"e25-depth-{policy}.json")).write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec, indent=1))


if __name__ == "__main__" and sys.argv[1] in ("depth_prepare", "depth_report"):
    {"depth_prepare": depth_prepare, "depth_report": depth_report}[sys.argv[1]](*sys.argv[2:])
