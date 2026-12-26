"""E41 (27A, REGISTRY-27A.md): what the E40 proof covers, re-derived from the archived v1 oracle outputs.

A new audit path; the 26A merge (e40_eval.py) and its JSON stay as published. Per set:
- strict join: zip_longest against the set's ordered query file, all 14 shards, explicit errors (never assert);
- validation: finite positive units, unique in-range domains, unique keys per arm, one external ID per (shard, doc),
  proposals outside the routed domain with lo <= exact <= hi;
- fallback coverage: a fallback shard with a nonempty omitted domain is unknown coverage -> global certified prefix 0;
- C and N recomputed with their own leftovers (T0 = the 160th accepted shallow key, else open);
- every certified prefix compared with H's ordered keys position by position;
- the subtle proof: an H key outside R that a completed proposal represents must be in the merged lexical top 160.

  e41_audit.py SET [SET ...] OUT.json      (run in WSL; reads ~/se-runs/e40)
"""
import gzip
import json
import math
import sys
from itertools import zip_longest
from pathlib import Path

HOME = Path.home()
SRC = HOME / "se-runs/e40"
NSH, K, PROBES = 14, 160, 64
QFILES = {"t2ktrain": HOME / "se-runs/e27/t2ktrain.tsv", "t2kval": HOME / "se-runs/e27/t2kval.tsv",
          "dev": HOME / "se-runs/e26/v1/dev.tsv", "dl19": HOME / "se-runs/e26/v1/dl19.tsv", "dl20": HOME / "se-runs/e26/v1/dl20.tsv"}


class AuditError(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise AuditError(msg)


def strict_rows(set_):
    expected = [l.split("\t", 1)[0] for l in open(QFILES[set_], encoding="utf-8")]
    need(len(set(expected)) == len(expected), "duplicate qid in the query manifest")
    files = [gzip.open(SRC / f"{set_}-{s}.jsonl.gz", "rt") for s in range(NSH)]
    absent = object()
    for rows in zip_longest(expected, *files, fillvalue=absent):
        need(not any(x is absent for x in rows), "truncated stream or manifest")
        q, recs = rows[0], [json.loads(l) for l in rows[1:]]
        need(all(r["qid"] == q for r in recs), f"wrong order at {q}")
        yield q, recs


def audit(set_):
    meta = [json.loads((SRC / f"{set_}-{s}.json").read_text()) for s in range(NSH)]
    units = [m["score_unit"] for m in meta]
    ndocs = [m["docs"] for m in meta]
    need(all(math.isfinite(u) and u > 0 for u in units), "score unit")
    rl = [-(-n // 64) for n in ndocs]
    nr = [-(-n // r) for n, r in zip(ndocs, rl)]
    lists = json.load(gzip.open(SRC / f"out/{set_}-lists.json.gz", "rt"))
    old = json.loads((SRC / f"out/{set_}-merge.json").read_text())
    A = {"queries": 0, "fallback_shard_queries": 0, "fallback_parents": 0, "unknown_coverage_parents": 0,
         "old_cert_full_N": 0, "corrected_cert_full_N": 0, "lost_full_cert_N": 0, "corrected_cert_N_sum": 0, "old_cert_N_sum": 0,
         "cert_full_C": 0, "cert_C_sum": 0, "prefix_mismatch_N": 0, "prefix_mismatch_C": 0, "subtle_violation_N": 0,
         "subtle_violation_C": 0, "list_mismatch": {"R": 0, "H": 0, "N": 0, "C": 0}, "lt160_shallow_parents": 0,
         "invalid_interval": 0, "proposal_in_domain": 0, "ext_conflict": 0, "duplicate_keys": 0}
    for q, recs in strict_rows(set_):
        key = lambda sc, s, d: (-sc * units[s], s, d)
        R, H, Sh, props, unseen, ext = [], [], [], [], [], {}
        unknown = False
        for s, r in enumerate(recs):
            dom = r["domain"]
            need(len(set(dom)) == len(dom) and all(0 <= x < nr[s] for x in dom), f"domain {q} shard {s}")
            for name, arr in (("b0", R), ("h", H), ("shallow", Sh)):
                seen = set()
                for sc, d, e in r[name]:
                    need(isinstance(sc, int) and sc >= 0 and 0 <= d < ndocs[s], f"bad hit {q}")
                    if d in seen:
                        A["duplicate_keys"] += 1
                    seen.add(d)
                    if ext.setdefault((s, d), e) != e:
                        A["ext_conflict"] += 1
                    arr.append(key(sc, s, d))
            c = r["champ"]
            if c["fallback"]:
                A["fallback_shard_queries"] += 1
                if len(dom) < nr[s]:
                    unknown = True
            dset = set(dom)
            for p in c["proposals"]:
                if not (0 <= p["lo"] <= p["exact"] <= p["hi"]):
                    A["invalid_interval"] += 1
                if p["doc"] // rl[s] in dset:
                    A["proposal_in_domain"] += 1
                if ext.setdefault((s, p["doc"]), p["ext"]) != p["ext"]:
                    A["ext_conflict"] += 1
                props.append((s, p["doc"], units[s], p["lo"], p["hi"], p["caps"], p["exact"]))
            if c["unseen_best"]:
                b, d = c["unseen_best"]
                unseen.append(key(b, s, d))
        A["queries"] += 1
        A["fallback_parents"] += int(any(r["champ"]["fallback"] for r in recs))
        A["unknown_coverage_parents"] += int(unknown)
        R, H = sorted(R)[:K], sorted(H)[:K]
        Sh.sort()
        A["lt160_shallow_parents"] += int(len(Sh) < K)
        T0 = Sh[K - 1] if len(Sh) >= K else None
        left, surv = list(unseen), []
        for s, d, u, lo, hi, caps, ex in props:
            if T0 is not None and (-hi * u, s, d) >= T0:
                left.append((-hi * u, s, d))
                continue
            nd, part = 0, lo
            # an open threshold needs nothing to cross: need 0 (the 26A convention, now explicit)
            for v in caps if T0 is not None else ():
                if (-part * u, s, d) < T0:
                    break
                nd += 1
                part += v
            surv.append((nd, s, d, u, lo, hi, ex))
        orders = {"N": sorted(surv, key=lambda z: (z[0], -z[4] * z[3], -z[5] * z[3], z[1], z[2])),
                  "C": sorted(surv, key=lambda z: (-z[4] * z[3], -z[5] * z[3], z[1], z[2]))}
        Hs, Rs = set(H), set(R)
        for arm, order in orders.items():
            done = order[:PROBES]
            head = sorted(R + [(-z[6] * z[3], z[1], z[2]) for z in done])[:K]
            edge = min(left + [(-z[5] * z[3], z[1], z[2]) for z in order[PROBES:]], default=None)
            cert = 0 if unknown else sum(edge is None or x < edge for x in head)
            if head[:cert] != H[:cert]:
                A[f"prefix_mismatch_{arm}"] += 1
            completed = {(z[1], z[2]) for z in done}
            hset = set(head)
            for x in H:
                if x not in Rs and (x[1], x[2]) in completed and x not in hset:
                    A[f"subtle_violation_{arm}"] += 1
            if arm == "N":
                old_edge = min(left + [(-z[5] * z[3], z[1], z[2]) for z in order[PROBES:]], default=(0, 0, 0))
                old_cert = sum(x < old_edge for x in head)       # the 26A rule (no unknown-coverage term)
                A["old_cert_N_sum"] += old_cert
                A["corrected_cert_N_sum"] += cert
                A["old_cert_full_N"] += int(old_cert >= K)
                A["corrected_cert_full_N"] += int(cert >= K)
                A["lost_full_cert_N"] += int(old_cert >= K and cert < K)
            else:
                A["cert_C_sum"] += cert
                A["cert_full_C"] += int(cert >= K)
            E = [ext[(x[1], x[2])] for x in head]
            if E != lists[q][arm]:
                A["list_mismatch"][arm] += 1
        for arm, L in (("R", R), ("H", H)):
            if [ext[(x[1], x[2])] for x in L] != lists[q][arm]:
                A["list_mismatch"][arm] += 1
    A["old_published"] = {k: old.get(k) for k in ("cert_full_N", "mean_cert_N", "fallback_shard_queries", "overlap_violation_N")}
    A["reproduces_published_old_cert_full_N"] = A["old_cert_full_N"] == old.get("cert_full_N")
    A["mean_cert_N_corrected"] = A["corrected_cert_N_sum"] / A["queries"]
    A["mean_cert_C"] = A["cert_C_sum"] / A["queries"]
    A["clean"] = all(A[k] == 0 for k in ("prefix_mismatch_N", "prefix_mismatch_C", "subtle_violation_N", "subtle_violation_C",
                                          "invalid_interval", "proposal_in_domain", "ext_conflict", "duplicate_keys")) \
        and not any(A["list_mismatch"].values())
    return A


def main(*args):
    *sets, out = args
    res = {}
    for s in sets:
        try:
            res[s] = audit(s)
        except AuditError as e:
            res[s] = {"error": str(e)}
        print(s, json.dumps({k: v for k, v in res[s].items() if k != "old_published"}), flush=True)
    Path(out).write_text(json.dumps(res, indent=1), newline="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
