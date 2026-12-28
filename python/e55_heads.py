"""E55 (27C, REGISTRY-27C.md): global 160 heads of one arm from its per-shard e40v1 replay, checked against the arm's
expected domains and the whole-domain head H (overlap identity), projected to compact rows.

  e55_heads.py --set SET --arm ARM --replay DIR --work WORK [--expect SEL.npy | --expect-native Q3|Q]
      DIR holds SET-S.jsonl.gz for S = 0..13 (scripts/e55-local.sh); writes WORK/heads/SET-ARM.json.gz:
      {qid: [ext ids in head order]} plus WORK/heads/SET-ARM.stat.json (identity, H overlap, positives untouched)
  e55_heads.py --set SET --arm H|R3|C --archived --work WORK    the 26A archived heads of SET (e40 records)
No judgment or relevance file is read here.
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
HOME = Path.home()
NSH, K = 14, 160


def meta(set_):
    m = [json.loads((HOME / f"se-runs/e40/{set_}-{s}.json").read_text()) for s in range(NSH)]
    return [x["score_unit"] for x in m], [x["docs"] for x in m]


def qids_of(set_):
    return [l.rstrip("\n").split("\t", 1)[0] for l in open(HOME / f"se-runs/e27/{set_}.tsv", encoding="utf-8")]


def stream(files, qids):
    from itertools import zip_longest
    absent = object()
    fs = [gzip.open(f, "rt") for f in files]
    for row in zip_longest(qids, *fs, fillvalue=absent):
        if any(x is absent for x in row):
            raise ValueError("truncated or extra rows")
        recs = [json.loads(l) for l in row[1:]]
        if any(r["qid"] != row[0] for r in recs):
            raise ValueError("query order")
        yield row[0], recs
    for f in fs:
        f.close()


def merge(recs, units, key):
    out = []
    for s, r in enumerate(recs):
        out += [(-sc * units[s], s, d, str(e)) for sc, d, e in r[key]]
    out.sort()
    return out[:K]


def run(a):
    units, ndocs = meta(a.set)
    rl = [-(-n // 64) for n in ndocs]
    qids = qids_of(a.set)
    W = Path(a.work)
    (W / "heads").mkdir(parents=True, exist_ok=True)
    if a.archived:
        files = [HOME / f"se-runs/e40/{a.set}-{s}.jsonl.gz" for s in range(NSH)]
    else:
        files = [Path(a.replay) / f"{a.set}-{s}.jsonl.gz" for s in range(NSH)]
    expect = np.load(a.expect) if a.expect else None
    heads, st = {}, {"queries": 0, "identity_fail": 0, "domain_mismatch": 0, "short_heads": 0, "duplicate_ext": 0,
                     "overlap_H": 0, "H_slots": 0, "visits": 0, "retried": 0}
    arch = stream([HOME / f"se-runs/e40/{a.set}-{s}.jsonl.gz" for s in range(NSH)], qids) if not a.archived else None
    for qi, (q, recs) in enumerate(stream(files, qids)):
        _, ar = next(arch) if arch is not None else (q, recs)
        H = merge(ar, units, "h")
        if a.archived and a.arm == "H":
            head = H
        elif a.archived and a.arm == "C":
            import e43_waterfall as Wf
            R, Hh, T0, Cs, rej, chead = Wf.lexical(recs, units)
            ext = {}
            for s, r in enumerate(recs):
                for key in ("b0", "h"):
                    for sc, d, e in r[key]:
                        ext[(s, d)] = str(e)
            head = [(x[0], x[1], x[2], ext.get((x[1], x[2]))) for x in chead]
            if any(h[3] is None for h in head):
                raise ValueError("C head without an external ID")
        else:
            head = merge(recs, units, "b0")
        Hs = {(x[1], x[2]) for x in H}
        ov = sum((x[1], x[2]) in Hs for x in head)
        st["overlap_H"] += ov
        st["H_slots"] += len(H)
        if len(head) < K:
            st["short_heads"] += 1
        if len({x[3] for x in head}) != len(head):
            st["duplicate_ext"] += 1
        if not (a.archived and a.arm in ("H", "C")):
            dom = [set(r["domain"]) for r in recs]
            st["visits"] += sum(len(x) for x in dom)
            st["retried"] += sum(bool(r["retried"]) for r in recs)
            ident = sum(1 for x in H if x[2] // rl[x[1]] in dom[x[1]])
            st["identity_fail"] += ident != ov
            if expect is not None:
                for s in range(NSH):
                    if set(np.flatnonzero(expect[qi, s]).tolist()) != dom[s]:
                        st["domain_mismatch"] += 1
        heads[q] = [x[3] for x in head]
        st["queries"] += 1
    if st["queries"] != len(qids):
        raise ValueError("query count")
    st["H_coverage"] = st["overlap_H"] / max(1, st["H_slots"])
    with gzip.open(W / "heads" / f"{a.set}-{a.arm}.json.gz", "wt") as f:
        json.dump(heads, f)
    (W / "heads" / f"{a.set}-{a.arm}.stat.json").write_text(json.dumps(st, indent=1))
    print(json.dumps({"set": a.set, "arm": a.arm} | st))
    bad = st["identity_fail"] or st["domain_mismatch"] or st["duplicate_ext"]
    if bad:
        sys.exit(6)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=["t2ktrain", "t2kval", "dev", "dl19", "dl20"])
    ap.add_argument("--arm", required=True)
    ap.add_argument("--replay")
    ap.add_argument("--work", required=True)
    ap.add_argument("--expect")
    ap.add_argument("--archived", action="store_true")
    run(ap.parse_args())
