"""Overlap of top-10 lists with a reference run: the share of the reference's top 10 each run
recovers (per query, averaged), and the share of queries with identical top 10.

usage: overlap.py REFERENCE.trec RUN.trec...   prints JSON {run_name: {...}}
"""
import json, sys
from collections import defaultdict
from pathlib import Path


def top10(path):
    r = defaultdict(list)
    for line in open(path):
        q, _, d, rank, *_ = line.split()
        if int(rank) <= 10:
            r[q].append(d)
    return r


def main(ref_path, runs):
    ref = top10(ref_path)
    out = {}
    for p in runs:
        run = top10(p)
        rec, same = [], 0
        for q, docs in ref.items():
            got = set(run.get(q, []))
            rec.append(len(got & set(docs)) / len(docs))
            same += got == set(docs)
        out[Path(p).stem] = {"queries": len(ref), "recall_of_top10": sum(rec) / max(1, len(rec)),
                             "identical_top10": same / max(1, len(ref))}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
