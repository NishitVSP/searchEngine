"""Merge the Phase 3 shards into one 100M-page result.

usage: phase3_merge.py RESULTS_DIR QUERIES_DIR OUT_DIR
  RESULTS_DIR/shard-N/  outputs of scripts/phase3-shard.sh
  QUERIES_DIR/          outputs of python/phase3_setup.py (tranco.tsv)
Writes OUT_DIR/summary.json and OUT_DIR/summary.md:
  per shard   pages, bytes/page (built, final, hybrid), build and bisection time, peak memory,
              latency (p50, p99, ns/page), CPU model
  fan-out     each query's latency is its slowest shard's (shards run in parallel), p50/p95/p99
  merged top 10   the corpus-wide top 10 of each query is the best 10 of the shards' top 10s;
              final layout and work budgets compared with the built (exhaustive) index's: recall
              of the merged top 10, per shard alone, and within the shards' candidate lists (what
              a second-stage ranker can recover), plus the share of queries with a score tie
              between 10th and 11th place; dev variants (DEV_VARIANTS) the same way, final-dev-NAME
              against base-dev-NAME
  navigation  over the whole corpus, for two sets of Tranco domains whose homepage is in the
              corpus: "top", the 1,000 best ranked in the top 10,000, and "mid", up to 1,000
              of the sample ranked below 10,000; hit@1 = the first result is a homepage of
              that domain
"""
import hashlib, json, re, sys
from collections import defaultdict
from pathlib import Path

CONFIGS = ["base-dev", "final-dev", "any-b8", "any-b16"]


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * p / 100
    lo = int(i)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def read_json(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def time_log(p: Path):
    """Wall seconds and peak RSS (GB) from a `/usr/bin/time -v` log."""
    if not p.exists():
        return None, None
    t = p.read_text(errors="replace")
    wall = rss = None
    if m := re.search(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)", t):
        parts = [float(x) for x in m.group(1).split(":")]
        wall = sum(v * 60 ** i for i, v in enumerate(reversed(parts)))
    if m := re.search(r"Maximum resident set size \(kbytes\): (\d+)", t):
        rss = int(m.group(1)) / 1024 ** 2
    return wall, rss


def read_trec(p: Path):
    r = defaultdict(list)
    if p.exists():
        for line in open(p):
            q, _, d, _, s, *_ = line.split()
            r[q].append((float(s), int(d)))
    return r


def read_times(p: Path):
    out = {}
    if p.exists():
        for line in open(p):
            q, ms = line.split("\t")
            out[q] = float(ms)
    return out


def merge_top10(shards, name):
    """Corpus-wide top 10 per query: the best 10 of the shards' top 10s (score desc, id asc)."""
    pool = defaultdict(list)
    for sd in shards:
        for q, hits in read_trec(sd / f"{name}.trec").items():
            pool[q].extend(hits)
    out = {}
    for q, hits in pool.items():
        best = {}
        for s, d in hits:  # a page listed twice (a re-run shard) counts once
            best[d] = max(s, best.get(d, s))
        out[q] = [d for d, _ in sorted(best.items(), key=lambda x: (-x[1], x[0]))[:10]]
    return out


def overlap(ref, run):
    rec, same = [], 0
    for q, docs in ref.items():
        if not docs:
            continue
        got = set(run.get(q, []))
        rec.append(len(got & set(docs)) / len(docs))
        same += got == set(docs)
    return {"queries": len(rec), "recall_of_top10": sum(rec) / max(1, len(rec)),
            "identical_top10": same / max(1, len(rec))}


def main(results: Path, queries: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    shards = sorted((d for d in results.iterdir() if d.is_dir() and d.name.startswith("shard-")),
                    key=lambda d: int(d.name.split("-")[1]))
    dev_names = sorted({p.stem[len("base-dev-"):] for sd in shards for p in sd.glob("base-dev-*.json")}
                       - {"cold"})
    configs = CONFIGS + [f"{l}-dev-{n}" for n in dev_names for l in ("base", "final")]
    ref_of = {c: "base-dev" for c in CONFIGS[1:]} | {f"final-dev-{n}": f"base-dev-{n}" for n in dev_names}
    per_shard, complete = [], []
    for sd in shards:
        stream = read_json(sd / "stream.json") or {}
        bi, fi, hy = (read_json(sd / f"{n}-index.json") for n in ("base", "final", "hybrid"))
        b_wall, b_rss = time_log(sd / "base-index.log")
        f_wall, f_rss = time_log(sd / "final-index.log")
        lat = {c: read_json(sd / f"{c}.json") for c in configs}
        cpu = ""
        if (m := sd / "machine.txt").exists() and (g := re.search(r"Model name:\s*(.+)", m.read_text())):
            cpu = g.group(1).strip()
        row = {
            "shard": sd.name, "cpu": cpu, "pages": bi["docs"] if bi else stream.get("pages"),
            "bytes_per_page_built": bi and bi["bytes_per_doc"],
            "bytes_per_page_final": fi and fi["bytes_per_doc"],
            "bytes_per_page_hybrid": hy and hy["bytes_per_doc"],
            "build_s": b_wall, "build_pages_per_s": bi and b_wall and bi["docs"] / b_wall, "build_peak_gb": b_rss,
            "bisection_s": f_wall, "bisection_peak_gb": f_rss,
            "latency": {c: v and {k: v[k] for k in ("p50_ms", "p95_ms", "p99_ms", "mean_ms", "ns_per_doc",
                                                    "throughput_qps", "threads")} for c, v in lat.items()},
        }
        per_shard.append(row)
        if bi and fi and all(lat.values()):
            complete.append(sd)

    # Fan-out: shards answer in parallel, so a query takes as long as its slowest shard.
    fanout = {}
    for c in configs:
        times = [read_times(sd / f"{c}.times") for sd in complete]
        common = set.intersection(*(set(t) for t in times)) if times else set()
        worst = [max(t[q] for t in times) for q in common]
        one = [v for t in times for v in t.values()]
        fanout[c] = {"queries": len(worst), "shards": len(times),
                     "p50_ms": pct(worst, 50), "p95_ms": pct(worst, 95), "p99_ms": pct(worst, 99),
                     "mean_ms": sum(worst) / max(1, len(worst)),
                     "single_shard_p50_ms": pct(one, 50), "single_shard_p99_ms": pct(one, 99)}

    # Merged top 10 of each layout against the exhaustive top 10 of the built index.
    quality = {}
    for c, r in ref_of.items():
        ref = merge_top10(complete, r)
        q = overlap(ref, merge_top10(complete, c))
        per = [overlap(merge_top10([sd], r), merge_top10([sd], c))["recall_of_top10"] for sd in complete]
        q["per_shard_recall"] = sum(per) / max(1, len(per))
        cand = defaultdict(set)
        for sd in complete:
            for qid, hits in read_trec(sd / f"{c}.trec").items():
                cand[qid].update(d for _, d in hits)
        rec = [len(set(v) & cand[qid]) / len(v) for qid, v in ref.items() if v]
        q["candidate_recall"] = sum(rec) / max(1, len(rec))
        quality[c] = q
    ties = {}
    for c in configs:
        pool = defaultdict(dict)
        for sd in complete:
            for qid, hits in read_trec(sd / f"{c}.trec").items():
                for sc, d in hits:
                    pool[qid][d] = max(sc, pool[qid].get(d, sc))
        cut = [sorted(h.values(), reverse=True) for h in pool.values() if len(h) > 10]
        ties[c] = sum(v[9] == v[10] for v in cut) / max(1, len(cut))

    # Navigation over the whole corpus.
    homes = defaultdict(set)
    for sd in complete:
        p = sd / "homepages.tsv"
        if p.exists():
            for line in open(p, encoding="utf-8"):
                d, host = line.rstrip("\n").split("\t", 1)
                homes[host].add(int(d))
    rank = {}
    for line in open(queries / "tranco.tsv", encoding="utf-8"):
        dom, r = line.rstrip("\n").split("\t")
        rank[dom] = int(r)
    sets = {"top": sorted((d for d in rank if d in homes and rank[d] <= 10_000), key=rank.get)[:1000],
            "mid": sorted((d for d in rank if d in homes and rank[d] > 10_000),
                          key=lambda d: hashlib.md5(d.encode()).hexdigest())[:1000]}
    nav = {}
    nav_names = sorted({p.stem for sd in complete for p in sd.glob("*-nav*.trec")},
                       key=lambda n: (not n.startswith("base"), n))
    for (name, (set_name, targets)) in [(n, s) for n in nav_names for s in sets.items()]:
        top = merge_top10(complete, name)
        hit1 = sum(1 for d in targets if top.get(d) and top[d][0] in homes[d])
        rr = sum(next((1 / (i + 1) for i, x in enumerate(top.get(d, [])) if x in homes[d]), 0) for d in targets)
        # the same targets, each searched only in the shard(s) holding its homepage
        local = n_local = 0
        for sd in complete:
            t = merge_top10([sd], name)
            ids = {int(line.split("\t")[0]) for line in open(sd / "homepages.tsv", encoding="utf-8")}
            for d in targets:
                if homes[d] & ids:
                    n_local += 1
                    local += bool(t.get(d)) and t[d][0] in homes[d]
        nav[f"{name}-{set_name}"] = {"targets": len(targets), "hit@1": hit1 / max(1, len(targets)),
                                     "MRR@10": rr / max(1, len(targets)),
                                     "per_shard_hit@1": local / max(1, n_local), "per_shard_pairs": n_local}

    total = sum(r["pages"] or 0 for r in per_shard if r["shard"] in {s.name for s in complete})
    mean = lambda k: (sum(r[k] * r["pages"] for r in per_shard if r[k] and r["pages"])
                      / max(1, sum(r["pages"] for r in per_shard if r[k] and r["pages"])))
    summary = {"shards": len(shards), "complete_shards": len(complete), "pages": total,
               "bytes_per_page": {k: mean(f"bytes_per_page_{k}") for k in ("built", "final", "hybrid")},
               "fanout": fanout, "merged_top10_vs_exhaustive": quality, "tie_at_10th": ties, "navigation": nav,
               "per_shard": per_shard}
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    f = lambda x, n=2: "–" if x is None else f"{x:,.{n}f}"
    md = [f"## Phase 3: {total:,} pages in {len(complete)} of {len(shards)} shards", "",
          "| Bytes/page | built | final | hybrid |", "|---|---:|---:|---:|",
          "| weighted mean | " + " | ".join(f(summary['bytes_per_page'][k], 0) for k in ("built", "final", "hybrid")) + " |", "",
          "| Layout | single shard p50 / p99 ms | fan-out p50 / p95 / p99 ms | recall vs exhaustive: merged / per shard / candidates | ties at 10th |",
          "|---|---:|---:|---:|---:|"]
    for c in configs:
        fo, q = fanout[c], quality.get(c)
        md.append(f"| {c} | {f(fo['single_shard_p50_ms'])} / {f(fo['single_shard_p99_ms'])} | "
                  f"{f(fo['p50_ms'])} / {f(fo['p95_ms'])} / {f(fo['p99_ms'])} | "
                  + ("reference" if q is None else
                     f"{q['recall_of_top10']:.3f} / {q['per_shard_recall']:.3f} / {q['candidate_recall']:.3f}")
                  + f" | {ties[c]:.3f} |")
    md += ["", "| Navigation | domains | hit@1 | per shard hit@1 | MRR@10 |", "|---|---:|---:|---:|---:|"]
    md += [f"| {k} | {v['targets']} | {v['hit@1']:.3f} | {v['per_shard_hit@1']:.3f} | {v['MRR@10']:.3f} |" for k, v in nav.items()]
    md += ["",
           "| Shard | CPU | pages | B/page built → final | build s (pages/s) | bisection s | peak GB | final p50 / p99 ms |",
           "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in per_shard:
        fl = (r["latency"].get("final-dev") or {})
        md.append(f"| {r['shard']} | {r['cpu']} | {f(r['pages'], 0)} | {f(r['bytes_per_page_built'], 0)} → "
                  f"{f(r['bytes_per_page_final'], 0)} | {f(r['build_s'], 0)} ({f(r['build_pages_per_s'], 0)}) | "
                  f"{f(r['bisection_s'], 0)} | {f(max(r['build_peak_gb'] or 0, r['bisection_peak_gb'] or 0), 1)} | "
                  f"{f(fl.get('p50_ms'))} / {f(fl.get('p99_ms'))} |")
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
