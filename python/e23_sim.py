"""E23a 953-shard stress simulation (directive §5.2): a stress scenario, never 953 independently measured shards.

Inputs: the e23-repair round-one directories r1/m{4,16}-{floor,nofloor}/<partition>/ (meta.json, e17.jsonl.gz) of the 20
real Stage 5 partitions (5.28M pages each). Per query, whole shard-query tuples are sampled conditional on the query:
  S in {5, 10, 20}: distinct real partitions (C(20, S) subsets, 20 random draws per S, and all 20 for S = 20);
  S = 953: 953 tuples drawn with replacement from that query's 20 (artificial ties: copies get distinct synthetic
           shard ordinals, which the full key then orders);
  concentrated: one copy of the query's strongest partition (most hits at or above the 20-partition cutoff) plus 952
           copies of its weakest.
Planner: hybrid corrected (a locally unproven floor row is replaced by its no-floor row), as adopted. CPU is charged at
the real replays' measured mean cost per repaired range and per shallow shard-query (final-m*-hybrid.json), with a 2x
cold sensitivity on repairs.
  e23_sim.py run R1_DIR FINAL_DIR OUT.json
"""
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e23_repair import K, NRANGES, proven_local  # noqa: E402


def load(d):
    d = Path(d)
    meta = json.loads((d / "meta.json").read_text())
    rows = {}
    with gzip.open(d / "e17.jsonl.gz", "rt") as f:
        for l in f:
            r = json.loads(l)
            rows[r["qid"]] = {"retained": [(h[1], h[2]) for h in r["retained"]], "certs": r["certs"]}
    return meta["score_unit"], int(meta["docs"]), rows


def hybrid_rows(r1, m):
    parts = sorted((p.name for p in (Path(r1) / f"m{m}-floor").iterdir()), key=lambda x: int(x))
    out = []
    for p in parts:
        u, docs, fl = load(Path(r1) / f"m{m}-floor" / p)
        _, _, nf = load(Path(r1) / f"m{m}-nofloor" / p)
        rows = {q: (row if proven_local({"retained": [[0, s, d] for s, d in row["retained"]], "certs": row["certs"]}, m) else nf[q])
                for q, row in fl.items()}
        out.append((u, docs, rows))
    return out


def plan_query(tuples, m):
    """tuples: [(unit, docs, row)] with synthetic ordinals = list index. Returns (repaired shards, repaired ranges, bound ok)."""
    keys = []
    for i, (u, _, row) in enumerate(tuples):
        keys += [(-(s * u), i, d) for s, d in row["retained"]]
    keys.sort()
    Tkey = keys[K - 1] if len(keys) >= K else None
    shards = ranges = 0
    for i, (u, docs, row) in enumerate(tuples):
        rl = math.ceil(docs / NRANGES)
        need = 0
        for r, c in row["certs"]:
            if c is None:
                continue
            if Tkey is None or (-(c * u), i, r * rl) <= Tkey:
                need += 1
        if need:
            shards += 1
            ranges += need
    return shards, ranges, Tkey is None or shards <= math.ceil(K / m)


def run(r1, final_dir, out):
    rng = np.random.default_rng(2404)
    res = {}
    for m in (4, 16):
        P = hybrid_rows(r1, m)
        fin = json.loads((Path(final_dir) / f"final-m{m}-hybrid.json").read_text())
        per_range = fin["repair_cpu_ms"] / max(1, fin["repairs"])
        per_shallow = fin["shallow_cpu_ms"] / (fin["queries"] * fin["shards"])
        qs = sorted(P[0][2])
        rec = {"cost_ms_per_repaired_range": per_range, "cost_ms_per_shallow_shard_query": per_shallow}
        for S in (5, 10, 20, 953, "concentrated"):
            sh, rg, viol, n = 0, 0, 0, 0
            for q in qs:
                draws = 1 if S in (20, "concentrated") else (20 if S != 953 else 3)
                for _ in range(draws):
                    if S == 953:
                        idx = rng.integers(0, 20, 953)
                    elif S == "concentrated":
                        hits = [sum(1 for s, _ in P[i][2][q]["retained"]) for i in range(20)]
                        idx = [int(np.argmax(hits))] + [int(np.argmin(hits))] * 952
                    elif S == 20:
                        idx = range(20)
                    else:
                        idx = rng.choice(20, S, replace=False)
                    tuples = [(P[i][0], P[i][1], P[i][2][q]) for i in idx]
                    a, b, ok = plan_query(tuples, m)
                    sh += a; rg += b; viol += not ok; n += 1
            nS = 953 if S in (953, "concentrated") else S
            rec[str(S)] = {"samples": n, "repaired_shard_share": sh / (n * nS), "repaired_shards_per_query": sh / n,
                           "repaired_ranges_per_query": rg / n, "bound": math.ceil(K / m), "bound_violations": viol,
                           "repair_over_shallow_warm": (rg / n) * per_range / (nS * per_shallow),
                           "repair_over_shallow_cold2x": 2 * (rg / n) * per_range / (nS * per_shallow)}
            print(m, S, json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in rec[str(S)].items()}), flush=True)
        res[f"m{m}"] = rec
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"run": run}[sys.argv[1]](*sys.argv[2:])
