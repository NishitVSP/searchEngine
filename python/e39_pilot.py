"""E39 (26A §2.2): the reduced two-wave lexical neighbour pilot on the first 400 training queries (t2ktrain order).

Wave one judges R[:80]; the best eight by logit (ties to the earlier position) are the seeds. Each seed's five terms
come from its own text and its own shard (se e39-pilot local). L: its 8 local neighbours (self excluded). G: the same
terms on all 14 shards, 9 each, merged by the scaled key, self excluded, top 8. Frontier: seed-score order, then
neighbour rank, then canonical id; duplicates of R[:80] and earlier picks skipped; at most 64; the 160 completed with
the rest of R in order. Controls on the same qids: R (split into two waves of 80, pointwise judge, so identical to
single-pass R), R80 (judged prefix 80, then R[80:] in original order) and H.

  e39_pilot.py seeds OUT                 seeds.tsv (ext<TAB>text) and seeds.json (qid -> eight seeds)
  e39_pilot.py select OUT                sel.tsv from OUT/local-*.jsonl
  e39_pilot.py lists OUT                 the L and G lists, pairs to judge and their texts (WORK = OUT/judge)
  e39_pilot.py score OUT                 MRR@10, pools, bootstrap (seed 40051, 20,000 draws), edges, timings
Offline only; reads the cached t2ktrain logits validated in E40.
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

HOME = Path.home()
E27, E40 = HOME / "se-runs/e27", HOME / "se-runs/e40"
NSH = 14
sys.path.insert(0, str(Path(__file__).resolve().parent))
import e40_judge as J  # noqa: E402


def base():
    qids = [l.split("\t")[0] for l in open(E27 / "t2ktrain.tsv", encoding="utf-8")][:400]
    L = json.load(gzip.open(E40 / "out/t2ktrain-lists.json.gz", "rt"))
    z = J.logits(E40 / "judge-t2ktrain")
    pos = {}
    for l in open(HOME / "se-data/msmarco/train2k.qrels"):
        q, _, d, g = l.split()
        if int(g) >= 1:
            pos.setdefault(q, set()).add(d)
    return qids, L, z, pos


def seeds(out):
    O = Path(out); O.mkdir(parents=True, exist_ok=True)
    qids, L, z, _ = base()
    S = {}
    for q in qids:
        r80 = [str(d) for d in L[q]["R"][:80]]
        order = sorted(range(len(r80)), key=lambda i: (-z[(q, r80[i])], i))
        S[q] = [r80[i] for i in order[:8]]
    need = {d for v in S.values() for d in v}
    txt = {}
    for l in open(E40 / "judge-t2ktrain/texts.jsonl", encoding="utf-8"):
        o = json.loads(l)
        if str(o["id"]) in need:
            txt[str(o["id"])] = o["text"]
    assert need <= set(txt), len(need - set(txt))
    with open(O / "seeds.tsv", "w", encoding="utf-8") as f:
        for d in sorted(need, key=int):
            f.write(d + "\t" + " ".join(txt[d].split()) + "\n")
    json.dump(S, open(O / "seeds.json", "w"))
    print(json.dumps({"queries": len(S), "unique_seeds": len(need)}))


def select(out):
    O = Path(out)
    sel, found = {}, 0
    for s in range(NSH):
        for l in open(O / f"local-{s}.jsonl"):
            o = json.loads(l)
            sel[str(o["seed"])] = (s, o)
            found += 1
    with open(O / "sel.tsv", "w") as f:
        for d, (s, o) in sorted(sel.items(), key=lambda x: int(x[0])):
            f.write(d + "\t" + " ".join(o["terms"]) + "\n")
    print(json.dumps({"seeds_located": found, "no_terms": sum(1 for _, o in sel.values() if not o["terms"])}))


def units():
    return [json.loads((E40 / f"t2ktrain-{s}.json").read_text())["score_unit"] for s in range(NSH)]


def frontier(q, seeds_, nb, r):
    first, rest = r[:80], r[80:160]
    seen, pick = set(first), []
    for sd in seeds_:
        for e in nb.get(sd, []):
            if len(pick) == 64:
                break
            if e not in seen:
                seen.add(e); pick.append(e)
    out = first + pick + [d for d in rest if d not in seen]
    return out[:160], pick


def neighbour_maps(O):
    U = units()
    loc, glob, sel = {}, {}, {}
    for s in range(NSH):
        for l in open(O / f"local-{s}.jsonl"):
            o = json.loads(l)
            d = str(o["seed"])
            sel[d] = (s, o)
            loc[d] = [str(h[0]) for h in o["hits"] if str(h[0]) != d][:8]
    acc = {}
    for s in range(NSH):
        for l in open(O / f"global-{s}.jsonl"):
            o = json.loads(l)
            acc.setdefault(str(o["seed"]), []).extend((-h[1] * U[s], s, h[2], str(h[0])) for h in o["hits"])
    for d, v in acc.items():
        v.sort()
        glob[d] = [x[3] for x in v if x[3] != d][:8]
    return loc, glob, sel, acc


def lists(out):
    O = Path(out)
    qids, L, z, _ = base()
    S = json.load(open(O / "seeds.json"))
    loc, glob, _, _ = neighbour_maps(O)
    A = {}
    for q in qids:
        r = [str(d) for d in L[q]["R"]]
        A[q] = {"R": r[:160], "H": [str(d) for d in L[q]["H"]][:160]}
        A[q]["L"], A[q]["Lpick"] = frontier(q, S[q], loc, r)
        A[q]["G"], A[q]["Gpick"] = frontier(q, S[q], glob, r)
    json.dump(A, gzip.open(O / "lists.json.gz", "wt"))
    W = O / "judge"; W.mkdir(exist_ok=True); (W / "cache").mkdir(exist_ok=True)
    need = {(q, d) for q in qids for a in ("R", "H", "L", "G") for d in A[q][a]}
    hit = {k: v for k, v in z.items() if k in need}
    with open(W / "judge-cached.tsv", "w") as f:
        for (q, d), v in hit.items():
            f.write(f"t2ktrain\t{q}\t{d}\t{v}\n")
    todo = sorted(need - set(hit))
    with open(W / "pairs.tsv", "w") as f:
        for q, d in todo:
            f.write(f"t2ktrain\t{q}\t{d}\n")
    want, have = {d for _, d in todo}, set()
    with open(W / "texts.jsonl", "w", encoding="utf-8") as fo:
        for l in open(E40 / "judge-t2ktrain/texts.jsonl", encoding="utf-8"):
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
    shutil.copy(E40 / "judge-t2ktrain/df.json", W / "df.json")
    shutil.copy(E27 / "t2ktrain.tsv", W / "t2ktrain.tsv")
    print(json.dumps({"pairs_needed": len(need), "cached": len(hit), "to_score": len(todo),
                      "mean_L_picks": sum(len(A[q]["Lpick"]) for q in qids) / len(qids),
                      "mean_G_picks": sum(len(A[q]["Gpick"]) for q in qids) / len(qids)}))


def score(out):
    O = Path(out)
    qids, L, _, pos = base()
    A = json.load(gzip.open(O / "lists.json.gz", "rt"))
    z = J.logits(E40 / "judge-t2ktrain")
    z.update(J.logits(O / "judge"))
    rank = lambda q, lst: [d for _, _, d in sorted((-z[(q, d)], i, d) for i, d in enumerate(lst))]
    per = {a: [] for a in ("R", "R80", "L", "G", "H")}
    pools = {a: 0 for a in per}
    newpos = {"L": [0, 0], "G": [0, 0]}
    for q in qids:
        P = pos.get(q, set())
        lists_ = {"R": rank(q, A[q]["R"]), "R80": rank(q, A[q]["R"][:80]) + A[q]["R"][80:160],
                  "L": rank(q, A[q]["L"]), "G": rank(q, A[q]["G"]), "H": rank(q, A[q]["H"])}
        for a, lst in lists_.items():
            per[a].append(J.mrr10(lst, P))
            pools[a] += bool(P & set(A[q]["R" if a == "R80" else a]))
        for a in ("L", "G"):
            for d in set(A[q][a]) - set(A[q]["R"]):
                if d in P:
                    newpos[a][0 if d in set(A[q]["H"]) else 1] += 1
    n = len(qids)
    mean = {a: sum(v) / n for a, v in per.items()}
    rng = Random(40051)
    def boot(a, b):
        d = [x - y for x, y in zip(per[a], per[b])]
        bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(20000))
        return {"mean": sum(d) / n, "lo95_two": bs[499], "hi95_two": bs[19499], "lo95_one": bs[999]}
    loc, glob, sel, acc = neighbour_maps(O)
    S = json.load(open(O / "seeds.json"))
    dup = {"L": 0, "G": 0}; tot = {"L": 0, "G": 0}; offshard = 0; inR = {"L": 0, "G": 0}
    for q in qids:
        first = set(A[q]["R"][:80])
        for a, nb in (("L", loc), ("G", glob)):
            for sd in S[q]:
                for e in nb.get(sd, []):
                    tot[a] += 1; dup[a] += e in first; inR[a] += e in set(A[q]["R"][:160])
    seed_shard = {d: s for d, (s, _) in sel.items()}
    for d, v in acc.items():
        offshard += sum(1 for x in v[:9] if x[1] != seed_shard.get(d))
    tl = [o for _, o in sel.values()]
    tg = [json.loads(l)["query_ns"] for s in range(NSH) for l in open(O / f"global-{s}.jsonl")]
    med = lambda v: sorted(v)[len(v) // 2] if v else None
    res = {"queries": n, "mrr10": mean, "pools": pools, "new_positives_inside_H_beyond_H": newpos,
           "L-R": boot("L", "R"), "G-R": boot("G", "R"), "L-R80": boot("L", "R80"), "H-R": boot("H", "R"),
           "edges": {"total": tot, "duplicate_of_first80": dup, "already_in_R160": inR, "global_top9_off_seed_shard": offshard},
           "pairs_scored_second_wave": sum(1 for _ in open(O / "judge/pairs.tsv")),
           "timing_ns_median": {"local_extract": med([o["extract_ns"] for o in tl]), "local_select": med([o["select_ns"] for o in tl]),
                                "local_query": med([o["query_ns"] for o in tl]), "global_query_per_shard": med(tg)},
           "viability": {}}
    res["viability"] = {"net_pools_L_ge_2": pools["L"] - pools["R"] >= 2, "mrr_L_minus_split_ge_005": mean["L"] - mean["R"] >= 0.005}
    Path(O / "score.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    {"seeds": seeds, "select": select, "lists": lists, "score": score}[sys.argv[1]](*sys.argv[2:])
