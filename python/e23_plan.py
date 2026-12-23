"""E23b planner (directive §6.2 reference, frozen §6.1): threshold-guided range expansion, offline on se e23-trace output.

  e23_plan.py test                                     unit tests of the reference planner (asserts)
  e23_plan.py offline TRACE_DIR R1_DIR OUT.json        the 20 real partitions: global T from E23a's round one (Q budgets,
                                                       m4, hybrid rows), L per partition, candidate tail ranges (next 8
                                                       positive-bound ranges up to router position 24), caps 16/48/96
Costs are estimates in 4 KiB page units (1 + newly requested pages + ceil(generator postings / 1024)); "requested" starts
as this query's C2 heads plus its domain's posting pages on that shard. A term span ending on the file's last page is the
e23-trace end-of-list defect (the last block of a list reported to the end of postings.bin): that range's metadata is
treated as missing, which disables its optional expansion, with a counter.
"""
import gzip
import json
import math
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CAPS = (16, 48, 96)
K = 160


def cost_of(g, pages, postings, requested):
    union = set()
    for i in g:
        union.update(pages[i])
    return (1 + len(union - requested) + math.ceil(sum(postings[i] for i in g) / 1024)), union


def drivers(bounds, pages, postings, requested, L):
    ids = tuple(i for i, u in enumerate(bounds) if u > 0)
    total = sum(bounds[i] for i in ids)
    if total < L:
        return None

    def safe(g):
        return total - sum(bounds[i] for i in g) < L

    if len(ids) <= 8:
        plans = (g for n in range(1, len(ids) + 1) for g in combinations(ids, n) if safe(g))
        g = min(plans, key=lambda p: (cost_of(p, pages, postings, requested)[0], len(p), p))
    else:
        g = ()
        while not safe(g):
            old = cost_of(g, pages, postings, requested)[0]

            def key(i):
                new = cost_of(g + (i,), pages, postings, requested)[0]
                return (-Fraction(bounds[i], max(1, new - old)), i)
            i = min((i for i in ids if i not in g), key=key)
            g = tuple(sorted(g + (i,)))
    cost, union = cost_of(g, pages, postings, requested)
    return cost, g, union


def extend(candidates, already, L, cap):
    """candidates: (original_tail_position j, range_id, bounds, pages, postings). Returns [(r, g, cost, new_pages, touched)]."""
    chosen, requested, used = [], set(already), set()
    for _ in range(4):
        options = []
        for j, r, u, p, n in candidates:
            if r in used:
                continue
            plan = drivers(u, p, n, requested, L)
            if plan is None or plan[0] > cap:
                continue
            cost, g, touched = plan
            options.append(((4 + j) * cost, j, r, cost, g, touched))
        if not options:
            break
        _, _, r, cost, g, touched = min(options, key=lambda x: x[:3])
        chosen.append((r, g, cost, len(touched - requested), len(touched)))
        used.add(r)
        requested.update(touched)
        cap -= cost
    return chosen


def test():
    P = [{1}, {2}, {3}]
    n = [100, 100, 100]
    # total 30 < L: nothing
    assert drivers([10, 10, 10], P, n, set(), 31) is None
    # U = L exactly: a range whose bound equals L can still tie in, so it is a candidate; one term must stay essential
    c, g, _ = drivers([10, 10, 10], P, n, set(), 30)
    assert len(g) == 1, g                       # outside sum 20 < 30
    # residual = L is not safe: with L = 20, dropping two terms leaves 10 < 20, dropping one leaves 20 (not < 20)
    c, g, _ = drivers([10, 10, 10], P, n, set(), 20)
    assert len(g) == 2, g
    # already requested pages are free (but the posting charge is not)
    c1, _, _ = drivers([10, 10, 10], P, n, {1, 2, 3}, 30)
    assert c1 == 1 + 0 + 1
    # zero cap admits nothing
    assert extend([(0, 5, [10, 10], [{1}, {2}], [10, 10])], set(), 15, 0) == []
    # nine terms: greedy path, safe at the end
    b = [5] * 9
    c, g, _ = drivers(b, [{i} for i in range(9)], [10] * 9, set(), 45)
    assert sum(b) - sum(b[i] for i in g) < 45
    # at most four ranges, priority (4 + j) x cost, ties by j then r
    cands = [(j, 10 + j, [10], [{j}], [10]) for j in range(8)]
    ch = extend(cands, set(), 1, 96)
    assert [r for r, *_ in ch] == [10, 11, 12, 13], ch
    print("e23_plan tests passed")


def load_T(r1):
    """Global T per query from E23a's round one at m4 with Q budgets, hybrid rows (as e23_sim)."""
    from e23_sim import hybrid_rows
    P = hybrid_rows(r1, 4)
    T = {}
    for q in P[0][2]:
        keys = sorted((-(s * u), i, d) for i, (u, _, rows) in enumerate(P) for s, d in rows[q]["retained"])
        T[q] = -keys[K - 1][0] if len(keys) >= K else None
    return T, [u for u, _, _ in P]


def pages_of(iv):
    return set(range(iv[0], iv[1] + 1))


def offline(trace_dir, r1, out):
    T, units = load_T(r1)
    tr = Path(trace_dir)
    parts = sorted((p.name for p in (tr / "part").iterdir()), key=int)
    agg = {cap: {"shard_queries": 0, "with_cutoff": 0, "admitted": 0, "with_admit": 0, "cost": 0, "new_pages": 0,
                 "touched": 0, "domain_pages": 0, "queries_with_admit": set()} for cap in CAPS}
    defect = eligible = beyond = dom_defect = 0
    dump = gzip.open(Path(out).with_suffix('.plans.jsonl.gz'), 'wt')
    for pi, p in enumerate(parts):
        u = units[pi]
        files = (tr / "part" / p / "files.txt").read_text()
        size = int([l.split()[4] for l in files.splitlines() if l.endswith("postings.bin")][0])
        last_page = (size - 1) // 4096
        with gzip.open(tr / "part" / p / "trace.jsonl.gz", "rt") as f:
            for l in f:
                row = json.loads(l)
                q = row["qid"]
                if q not in T:
                    continue
                L = 1 if T[q] is None else max(1, math.ceil(T[q] / u - 1e-9))
                req = set()
                for _, a, b in row["c2_heads"]:
                    if b < last_page:
                        req |= set(range(a, b + 1))
                for _, _, _, (a, b) in row["domain_spans"]:
                    if b < last_page:                      # the end-of-list defect: unknown true end, left out
                        req |= set(range(a, b + 1))
                    else:
                        dom_defect += 1
                cands = []
                for j, t in enumerate(row["tail"][:8]):
                    eligible += 1
                    if any(x["pages"][1] >= last_page for x in t["terms"]):
                        defect += 1
                        continue
                    if t["ub"] >= L:
                        beyond += 1
                    bounds = [x["u"] for x in t["terms"]]
                    pages = [pages_of(x["pages"]) | pages_of(x["table"]) for x in t["terms"]]
                    posts = [x["postings"] for x in t["terms"]]
                    cands.append((j, t["r"], bounds, pages, posts))
                for cap in CAPS:
                    a = agg[cap]
                    a["shard_queries"] += 1
                    a["with_cutoff"] += T[q] is not None
                    a["domain_pages"] += len(req)
                    ch = extend(cands, req, L, cap)
                    if ch:
                        dump.write(json.dumps({"p": p, "q": q, "cap": cap, "L": L, "ranges": [r for r, *_ in ch],
                                               "cost": [c for _, _, c, _, _ in ch]}) + "\n")
                    a["admitted"] += len(ch)
                    a["with_admit"] += bool(ch)
                    if ch:
                        a["queries_with_admit"].add(q)
                    for _, _, c, newp, touched in ch:
                        a["cost"] += c; a["new_pages"] += newp; a["touched"] += touched
        print("partition", p, "done", flush=True)
    dump.close()
    res = {"partitions": len(parts), "queries": len(T), "eligible_tail_ranges": eligible, "defect_ranges": defect,
           "domain_spans_with_defect": dom_defect,
           "tail_ranges_with_ub_at_least_L": beyond, "caps": {}}
    for cap, a in agg.items():
        n = max(1, a["shard_queries"])
        res["caps"][cap] = {"admitted_per_shard_query": a["admitted"] / n, "share_with_admission": a["with_admit"] / n,
                            "queries_with_any_admission": len(a["queries_with_admit"]) / len(T),
                            "est_cost_units_per_shard_query": a["cost"] / n,
                            "new_pages_per_shard_query": a["new_pages"] / n,
                            "page_overlap_share": 1 - a["new_pages"] / max(1, a["touched"]),
                            "requested_page_ratio_est": (a["domain_pages"] + a["new_pages"]) / max(1, a["domain_pages"])}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"test": test, "offline": offline}[sys.argv[1]](*sys.argv[2:])
