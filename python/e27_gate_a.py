"""E27 Gate A (24F §3A): availability and opportunity of accepted shallow packets on the 1,600 training queries.

Per query, across the 14 v1 shards (one logical host per shard; emulated aggregation):
  X  = exact global top 320 on the frozen Q+1 domain (each shard's B0 top 320, merged with the 24E key
       (-integer score x score unit, shard ordinal, internal id))
  H  = X[:160], the head the E17 certificate provably equals (24E: K160 verification, ordered equality)
  packets = each shard's shallow retained rows (m=4, C2, K=160, --floor): the accepted round-one payload
  P  = make_pool(H, packets): distinct union, top 320; P[:160] == H is checked (make_pool raises otherwise)
Logged per query: N extras = |P| - |H|; tail ID recovery terms |(P\\H) & (X\\H)| and |X\\H|; the same restricted to
positive train qrels; positives outside X. Gate A: >= 75% of queries with >= 64 extras, tail ID recovery >= .40,
>= 20 queries with a positive in X\\H (else insufficient evidence), relevant tail recovery >= .35.
  e27_gate_a.py SET_DIR QRELS OUT.json
"""
import json
import sys
from math import isfinite
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e27_pool import make_pool  # noqa: E402

SHARDS = 14


def main(root, qrels, out):
    root = Path(root)
    rel = {}
    for l in open(qrels):
        q, _, d, g = l.split()[:4]
        if int(g) > 0:
            rel.setdefault(q, set()).add(d)
    units, sh, b0 = {}, {}, {}
    for s in range(SHARDS):
        units[s] = json.loads((root / f"x/{s}/meta.json").read_text())["score_unit"]
        if not isfinite(units[s]) or units[s] <= 0:
            raise ValueError("invalid score unit")
        sh[s] = [json.loads(l) for l in open(root / f"x/{s}/shallow.jsonl")]
        b0[s] = [json.loads(l) for l in open(root / f"x/{s}/b0-320.jsonl")]
    qids = [r["qid"] for r in b0[0]]
    for s in range(SHARDS):
        if [r["qid"] for r in sh[s]] != qids or [r["qid"] for r in b0[s]] != qids:
            raise ValueError(f"shard {s}: qid order or count differs (missing packets are failures)")
        if any(a["domain"] != b["domain"] for a, b in zip(sh[s], b0[s])):
            raise ValueError(f"shard {s}: shallow and exact domains differ")
    key = lambda s, row: (-(row[1] * units[s]), s, row[2])          # row = (external id, integer score, internal id)
    per, ext = [], {}
    for i, q in enumerate(qids):
        xs, packets = [], []
        for s in range(SHARDS):
            for row in b0[s][i]["b0"]:
                k = key(s, row); xs.append(k); ext[k] = str(row[0])
            pk = []
            for row in sh[s][i]["retained"]:
                k = key(s, row); pk.append(k); ext[k] = str(row[0])
            if len(pk) > 160:
                raise ValueError("packet above its 160-row limit")
            packets.append(pk)
        xs.sort()
        X = xs[:320]
        H = X[:160]
        P = make_pool(H, packets)
        hs, ps, xset = set(H), set(P), set(X)
        tail_p, tail_x = ps - hs, xset - hs
        pos = rel.get(q, set())
        id_of = lambda ks: {ext[k] for k in ks}
        rx = id_of(tail_x) & pos
        per.append({"qid": q, "n_head": len(H), "n_pool": len(P), "extras": len(P) - len(H),
                    "tail_inter": len(tail_p & tail_x), "tail_x": len(tail_x),
                    "rel_tail_inter": len(id_of(tail_p & tail_x) & pos), "rel_tail_x": len(rx),
                    "rel_outside_x_in_p": len((id_of(ps) - id_of(xset)) & pos),
                    "packet_rows": sum(len(p) for p in packets)})
    n = len(per)
    share64 = sum(p["extras"] >= 64 for p in per) / n
    rec = sum(p["tail_inter"] for p in per) / max(1, sum(p["tail_x"] for p in per))
    eligible = sum(p["rel_tail_x"] > 0 for p in per)
    rel_rec = sum(p["rel_tail_inter"] for p in per) / max(1, sum(p["rel_tail_x"] for p in per))
    gate = {"share_ge64_extras": share64, "tail_id_recovery": rec, "queries_with_positive_in_X_minus_H": eligible,
            "relevant_tail_recovery": rel_rec if eligible else None}
    if eligible < 20:
        gate["verdict"] = "insufficient evidence (fewer than 20 queries with a positive in X\\H)"
        gate["passes"] = False
    else:
        gate["passes"] = share64 >= 0.75 and rec >= 0.40 and rel_rec >= 0.35
        gate["verdict"] = "pass" if gate["passes"] else "fail"
    gate["failed_conditions"] = [k for k, ok in (("share_ge64_extras", share64 >= 0.75), ("tail_id_recovery", rec >= 0.40),
                                 ("eligible_ge20", eligible >= 20), ("relevant_tail_recovery", eligible and rel_rec >= 0.35)) if not ok]
    res = {"queries": n, "shards": SHARDS, "layout": "14 v1 shards, one logical host each (emulated aggregation)",
           "gate_a": gate, "extras_quantiles": sorted(p["extras"] for p in per)[::max(1, n // 20)],
           "mean_packet_rows": sum(p["packet_rows"] for p in per) / n, "packet_bytes_at_16B_row": 16 * sum(p["packet_rows"] for p in per) / n,
           "positives_in_P_outside_X": sum(p["rel_outside_x_in_p"] for p in per), "per_query": per}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "per_query"}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
