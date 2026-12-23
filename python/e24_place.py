"""E24 (E24.md, directive 24 Dec §7): place the second evidence copy independently; keep two complete lexical copies.

  e24_place.py solve [SIZES.json]   for S in {46, 44, 42, 40}, coordinator free space {0, 0.5, 1.0, 2.0, 2.4} TB and shard
                                    size inflation {0, 1, 3, 5}%: placement (directive's construction), per-host usage, every
                                    single-host failure, the evidence load on the surviving copies -> runs/phase24-dec/placement
SIZES.json (optional): measured per-shard lexical and evidence bytes; otherwise the planning sizes below.
"""
import json
import sys
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
N, P = 953, 104_938_071
L0 = ceil(P * 377.12)          # lexical copy: 345.12 index + 22 navigation + 10 head allowance, bytes per page
V0 = ceil(P * 258.344)         # evidence copy, one context model
HOST = 2_880_000_000_000       # 3.84 TB x 75% fill
RESERVE = 10_000_000_000       # scheduling reserve per index host


def plan(S, co_limit, L, V, reserve=RESERVE):
    """The directive's starting construction, with per-shard sizes L[i], V[i]. Returns rows and free bytes, or None."""
    if S % 2 or S < 4:
        raise ValueError("even fleet required")
    half = S // 2
    free = [HOST - reserve] * S + [co_limit] * 3
    rows = []
    for i in range(N):
        a = i % half
        b = half + (a + i // half) % half
        primary = a if (i // half) % 2 == 0 else b
        free[a] -= L[i]
        free[b] -= L[i]
        free[primary] -= V[i]
        rows.append([i, a, b, primary])
    if min(free) < 0:
        return None, free
    pair = {}                        # (primary host, secondary host) -> shards: spread each host's failovers
    for row in rows:
        eligible = [h for h in range(S + 3) if h not in (row[1], row[2]) and free[h] >= V[row[0]]]
        if not eligible:
            eligible = [h for h in range(S + 3) if h != row[3] and free[h] >= V[row[0]]]
        if not eligible:
            return None, free
        h = min(eligible, key=lambda j: (j >= S, pair.get((row[3], j), 0), -free[j], j))
        row.append(h)
        pair[(row[3], h)] = pair.get((row[3], h), 0) + 1
        free[h] -= V[row[0]]
    return rows, free


def failures(S, rows):
    """Every single-host loss: both lexical copies of a shard on one host, or both evidence copies, is fatal. Reports
    the largest number of evidence shards a surviving host must newly serve (its primary-read load multiplier)."""
    worst = 0
    for lost in range(S + 3):
        moved = {}
        for i, a, b, pri, sec in rows:
            if lost in (a, b) and a == b:
                return {"ok": False, "reason": f"both lexical copies of shard {i} on host {lost}"}
            if pri == sec:
                return {"ok": False, "reason": f"both evidence copies of shard {i} on host {pri}"}
            if pri == lost:
                moved[sec] = moved.get(sec, 0) + 1
        worst = max(worst, max(moved.values(), default=0))
    prim = {}
    for _, _, _, pri, _ in rows:
        prim[pri] = prim.get(pri, 0) + 1
    return {"ok": True, "max_extra_primaries_on_one_host": worst, "max_primaries": max(prim.values()),
            "mean_primaries": N / S}


def solve(sizes=None):
    out = []
    if sizes:
        sz = json.loads(Path(sizes).read_text())
        Lm, Vm = sz["lexical"], sz["evidence"]
    for S in (46, 44, 42, 40):
        for co_tb in (0.0, 0.5, 1.0, 2.0, 2.4):
            for infl in (0.0, 0.01, 0.03, 0.05):
                L = [ceil((Lm[i] if sizes else L0) * (1 + infl)) for i in range(N)]
                V = [ceil((Vm[i] if sizes else V0) * (1 + infl)) for i in range(N)]
                rows, free = plan(S, int(co_tb * 1e12), L, V)
                rec = {"S": S, "coordinator_free_TB": co_tb, "inflation": infl, "feasible": rows is not None}
                if rows:
                    co_used = [int(co_tb * 1e12) - f for f in free[S:]]
                    rec.update({"coordinator_used_TB": [round(x / 1e12, 3) for x in co_used],
                                "backups_on_coordinators": sum(1 for r in rows if r[4] >= S),
                                "min_index_host_free_GB": round(min(free[:S]) / 1e9, 1), **failures(S, rows)})
                    rec["feasible"] = rec["ok"]
                out.append(rec)
    o = ROOT / "runs/phase24-dec/placement"
    o.mkdir(parents=True, exist_ok=True)
    (o / "placement.json").write_text(json.dumps({"L_bytes": L0, "V_bytes": V0, "host_bytes": HOST, "reserve": RESERVE,
                                                  "results": out}, indent=1))
    # the smallest coordinator free space that admits each S at each inflation
    print("S  infl  smallest coordinator free TB that works (and TB used per coordinator)")
    for S in (46, 44, 42, 40):
        for infl in (0.0, 0.01, 0.03, 0.05):
            ok = [r for r in out if r["S"] == S and r["inflation"] == infl and r["feasible"]]
            best = min(ok, key=lambda r: r["coordinator_free_TB"]) if ok else None
            print(S, f"{infl:.0%}", "infeasible" if not best else
                  f"{best['coordinator_free_TB']} TB free -> used {best['coordinator_used_TB']}, backups {best['backups_on_coordinators']}, "
                  f"extra primaries on one host after a loss {best['max_extra_primaries_on_one_host']}")


if __name__ == "__main__":
    {"solve": solve}[sys.argv[1]](*sys.argv[2:])
