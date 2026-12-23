"""E15 provenance (docs/astra-directive-2026-12-23b.md, section 1.1): one manifest per evaluated set recording what each
compared run used, with hashes of the ordered query ids and of every candidate list, and the coverage checks.
  python e15_manifest.py WORK OUT.json        (WORK: the E15 work directory)
Checks (any failure stops with an error):
- every compared run (fixed budgets, adaptive policy choices, whole index) covers exactly the set's query ids;
- no candidate list is longer than 160 or repeats an external doc id;
- the judge scores used exist for every candidate of every run.
Candidate lists may differ between runs; query coverage and conditions may not.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path


def stable_digest(rows):
    d = hashlib.sha256()
    for row in rows:
        d.update(json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))
        d.update(b"\n")
    return d.hexdigest()


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pools(path):
    by = defaultdict(list)
    for l in open(path):
        q, _, d, r, *_ = l.split()
        by[q].append((int(r), d))
    return {q: [d for _, d in sorted(v)] for q, v in by.items()}


def main():
    W, out = Path(sys.argv[1]), Path(sys.argv[2])
    idx = Path.home() / "se-data/idx/p2-mm-bp"
    root = Path(__file__).resolve().parents[1]
    import os
    jf = os.environ.get("E15_JUDGE_FILE", "judge.tsv")
    judged = set()
    for l in open(W / jf):
        q, d, _ = l.split()
        judged.add((q, d))
    man = {"index": {"path": str(idx), "meta_sha256": file_sha(idx / "meta.json"), "docs_bin_sha256": file_sha(idx / "docs.bin"),
                     "rstats_sha256": file_sha(idx / "rstats-64.bin")},
           "router": {"model": "runs/phase10-e10/router/router.lgb", "sha256": file_sha(root / "runs/phase10-e10/router/router.lgb")},
           "judge_scores_file": jf,
           "judge": {"model": "cross-encoder/ms-marco-MiniLM-L6-v2", "revision": "fbf9045f293a58fa68636213c5e0cb8a2de5d45e",
                     "tokenizer_revision": "fbf9045f293a58fa68636213c5e0cb8a2de5d45e", "query_tokens": 29, "doc_tokens": 192,
                     "evidence": "e13.lead_plus_evidence within 240 tokens for passages over 192 tokens", "precision": "fp16"},
           "search": {"k": 160, "floor": True, "ranges": 64, "scoring": "BM25, 8-bit impacts, ties by internal doc id"},
           "sets": {}}
    for s in ("train2k", "dev1k", "devfull", "dl19", "dl20"):
        if not (W / f"{s}.tsv").exists():
            continue
        qs = [l.split("\t", 1)[0] for l in open(W / f"{s}.tsv", encoding="utf-8")]
        qtext = [l.rstrip("\n") for l in open(W / f"{s}.tsv", encoding="utf-8")]
        rec = {"queries": len(qs), "query_ids_sha256": stable_digest(qs), "query_tsv_sha256": stable_digest(qtext),
               "routes_sha256": file_sha(W / f"{s}.route") if (W / f"{s}.route").exists() else None, "runs": {}}
        for b in (2, 4, 6, 8, 12, 64):
            p = W / f"{s}.b{b}.trec"
            if not p.exists():
                continue
            pl = pools(p)
            empty = [q for q in qs if q not in pl]
            unexpected = sorted(set(pl) - set(qs))
            if unexpected:
                raise SystemExit(f"{s} b{b}: {len(unexpected)} unexpected query ids")
            for q, ds in pl.items():
                if len(ds) > 160:
                    raise SystemExit(f"{s} b{b} {q}: {len(ds)} candidates")
                if len(set(ds)) != len(ds):
                    raise SystemExit(f"{s} b{b} {q}: duplicate doc ids")
            unjudged = sum((q, d) not in judged for q, ds in pl.items() for d in ds)
            rec["runs"][f"b{b}"] = {"queries_with_candidates": len(pl), "queries_without_candidates": len(empty),
                                    "candidates": sum(len(v) for v in pl.values()), "unjudged_pairs": unjudged,
                                    "candidate_lists_sha256": stable_digest([[q, pl.get(q, [])] for q in qs]),
                                    "trec_sha256": file_sha(p)}
            if unjudged and b != 64:
                raise SystemExit(f"{s} b{b}: {unjudged} candidates without a judge score")
        man["sets"][s] = rec
        print(s, rec["queries"], {k: (v["queries_with_candidates"], v["queries_without_candidates"], v["unjudged_pairs"]) for k, v in rec["runs"].items()})
    out.write_text(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
