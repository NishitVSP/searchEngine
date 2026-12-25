"""E34 (25C, cover §3 of docs/astra-directive-2026-12-25b.md): two-replica first-wave schedules for larger fleets and a
failed host, from the actual E24 placement. Reference block from the directive, unchanged: ring, survivor_plan,
check_small. Everything else here audits real layouts.

  e34_plan.py checks                      check_small (1,700 map/state cases + six toy layouts)
  e34_plan.py geometry OUT.json           every H in the cover's list, healthy and each one-host loss, both packers:
                                          feasibility, cut witnesses, contacts, peak per-turn load, table size, times,
                                          exact (turn, shard) coverage, owners, dead hosts, equal counts, and identical
                                          (shard, host) occurrence counts between packers; E29 rotation reproduced where
                                          legal; the E24 placement's lexical pairs compared with ring()
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python")); sys.path.insert(0, str(ROOT))

# ----------------------------------------------------------------------------- directive reference code (unchanged)
from collections import Counter, defaultdict, deque
from itertools import product

def ring(n,h):
    if not (n>0 and h>=2):
        raise ValueError("geometry")
    return [(s%h, h+(s%h+s//h)%h) for s in range(n)]

def survivor_plan(pairs,h,lost=None,packed=True):
    """Return (base two turns, scheduled turns, diagnostics).
    The caller supplies actual distinct-host replica pairs, in shard order.
    """
    n=len(pairs)
    if not n or h<2 or (lost is not None and lost not in range(2*h)):
        raise ValueError("bad dimensions")
    if any(not (0<=a<h<=b<2*h) for a,b in pairs):
        raise ValueError("expected two banks")
    alive=tuple(i for i in range(2*h) if i!=lost)
    P=len(alive)                  # number of turns per bank
    orig=[tuple(p[1-b] if p[b]==lost else p[b] for p in pairs)
          for b in (0,1)]
    totals=Counter(orig[0]+orig[1])
    ex={u:totals[u]*P - 2*n for u in alive}
    assert sum(ex.values())==0
    edges=defaultdict(list)
    for s,(a,b) in enumerate(pairs):
        if lost not in (a,b):
            edges[a,b].append(s)
            edges[b,a].append(s)
    rem={e:len(ids)*P for e,ids in edges.items()}
    nbr={u:sorted(v for x,v in edges if x==u) for u in alive}
    # A residual u->v is one currently u-owned occurrence we can
    # reassign to v. A reverse augmentation cancels a previous move.
    while max(ex.values())>0:
        src=sorted((u for u in alive if ex[u]>0),key=lambda u:(-ex[u],u))
        seen={u:None for u in src}
        fifo=deque(src)
        end=None
        while fifo:
            u=fifo.popleft()
            if ex[u]<0:
                end=u
                break
            for v in nbr[u]:
                if v not in seen and rem[u,v]>0:
                    seen[v]=u
                    fifo.append(v)
        if end is None:
            cut=sorted(seen)
            raise ValueError(("infeasible",cut,sum(ex[u] for u in cut)))
        f=-ex[end]
        u=end
        path=[]
        while seen[u] is not None:
            v=seen[u]
            path.append((v,u))
            f=min(f,rem[v,u])
            u=v
        f=min(f,ex[u])
        assert f>0
        for a,b in path:
            rem[a,b]-=f
            rem[b,a]+=f
        ex[u]-=f
        ex[end]+=f
    assert all(e==0 for e in ex.values())
    # Cancel opposite moves. Only changes from the original two turns remain.
    moves=[]
    for (u,v),ids in edges.items():
        k=P*len(ids)-rem[u,v]
        if k>0:
            moves.append((v,u,k))
    rows=[list(orig[j%2]) for j in range(2*P)]
    cnt=[Counter(r) for r in rows]
    fan=[len(c) for c in cnt]
    # Old per-host first-wave peak over either bank, used as a soft cap.
    cap=max(max(c.values()) for c in cnt)
    changed=0
    for v,u,k in sorted(moves):
        ids=edges[u,v]
        for j in range(k):
            # Striping among parallel edges keeps each shard's turns distinct.
            s=ids[j%len(ids)]
            choices=[t for t in range(int(u>=h),2*P,2) if rows[t][s]==u]
            if not choices:
                raise AssertionError("packing")
            if packed:
                def key(t):
                    c=cnt[t]
                    return (max(0,c[v]+1-cap), int(c[v]==0),
                            fan[t], -c[u], c[v], t)
                t=min(choices,key=key)
            else:
                # Spread the SAME net moves evenly per edge, no RPC packing.
                rank=j//len(ids)
                how_many=1+(k-1-j%len(ids))//len(ids)
                turn=((s*37+17*u+v)+(rank*P)//how_many)%P
                t=2*turn+int(u>=h)
                assert t in choices
            rows[t][s]=v
            fan[t]+=int(cnt[t][v]==0)-int(cnt[t][u]==1)
            cnt[t][u]-=1
            cnt[t][v]+=1
            changed+=1
    tall=Counter()
    for t,row in enumerate(rows):
        assert len(row)==n and lost not in row
        assert all(x in pairs[i] for i,x in enumerate(row))
        assert fan[t]==len(set(row))
        tall.update(row)
    assert tall==Counter({u:2*n for u in alive})
    info={"changed":changed,"period":len(rows),
          "fan_mean":sum(fan)/len(fan),"fan_max":max(fan),
          "max_turn_load":max(max(c.values()) for c in cnt),
          "base_turn_cap":cap}
    return orig,[tuple(r) for r in rows],info

def check_small():
    # A brute-force feasibility test independent of the residual algorithm.
    h=2
    for n in range(1,5):
        for pairs in product([(0,2),(0,3),(1,2),(1,3)],repeat=n):
            for lost in (None,0,1,2,3):
                P=4-int(lost is not None)
                # Count a shard's 2P uses assigned to its first replica.
                opts=[([0] if a==lost else [2*P] if b==lost else range(2*P+1))
                      for a,b in pairs]
                def ok(xs):
                    c=[0]*4
                    for x,(a,b) in zip(xs,pairs):
                        c[a]+=x
                        c[b]+=2*P-x
                    return all(c[i]==(0 if i==lost else 2*n) for i in range(4))
                feasible=any(ok(xs) for xs in product(*opts))
                for pack in (False,True):
                    try:
                        survivor_plan(pairs,h,lost,pack)
                    except ValueError as e:
                        assert e.args[0][0]=="infeasible" and not feasible
                    else:
                        assert feasible
    for h,n in ((3,11),(4,15),(5,19),(6,31),(7,51),(8,57)):
        for lost in [None]+list(range(2*h)):
            a=survivor_plan(ring(n,h),h,lost,True)
            b=survivor_plan(ring(n,h),h,lost,False)
            assert a[2]["changed"]==b[2]["changed"]
            for s in range(n):
                assert Counter(r[s] for r in a[1])==Counter(r[s] for r in b[1])
    print("small feasibility and packing tests passed")


# ----------------------------------------------------------------------------- the production audit
HS = (46, 52, 54, 60, 62, 70, 72, 76, 80, 84, 88, 92, 96, 100)
N = 953


def e24_pairs(H):
    """The actual E24 placement's lexical pairs (planning sizes, coordinators offload 0, real reserve), or None."""
    import e24_place as P24
    rows, free = P24.plan(H, 0, [P24.L0] * N, [P24.V0] * N)
    if rows is None:
        return None, free
    return [(r[1], r[2]) for r in rows], free


def contacts(rows):
    fan = [len(set(r)) for r in rows]
    s = sorted(fan)
    return {"mean": sum(fan) / len(fan), "p99": s[max(0, -(-len(s) * 99 // 100) - 1)], "max": s[-1], "min": s[0]}


def audit(pairs, h, lost, packed):
    t = time.perf_counter()
    try:
        orig, rows, info = survivor_plan(pairs, h, lost, packed)
    except ValueError as e:
        tag, cut, mass = e.args[0]
        forced = sum(1 for a, b in pairs if all(x in cut or x == lost for x in (a, b)) and (a in cut or b in cut))
        P = 2 * h - (lost is not None)
        return {"feasible": False, "cut": cut, "excess": mass, "forced_shards": forced,
                "witness_holds": forced * (2 * P) > len(cut) * (2 * N), "seconds": time.perf_counter() - t}
    secs = time.perf_counter() - t
    alive = [u for u in range(2 * h) if u != lost]
    occ = Counter((s, x) for r in rows for s, x in enumerate(r))
    ok = all(len(r) == N for r in rows) and all(r[s] in pairs[s] for r in rows for s in range(N)) and \
        all(lost not in r for r in rows) and Counter(x for r in rows for x in r) == Counter({u: 2 * N for u in alive})
    return {"feasible": True, "valid": ok, "changed": info["changed"], "period": info["period"], "contacts": contacts(rows),
            "max_turn_load": info["max_turn_load"], "base_turn_cap": info["base_turn_cap"],
            "table_bytes_u8": len(rows) * N, "seconds": secs, "_occ": occ, "_rows": rows,
            "base_contacts": contacts([orig[j % 2] for j in range(len(rows))])}


def geometry(out, hs=None):
    import e29_fleet as F
    res = {"H": {}}
    for H in ([int(x) for x in hs.split(",")] if hs else HS):
        h = H // 2
        p24, free = e24_pairs(H)
        rg = ring(N, h)
        rec = {"e24_feasible": p24 is not None, "e24_equals_ring": p24 == rg if p24 else None,
               "min_free_TB": (min(free) / 1e12) if free else None, "e29_rotation_legal": N >= h * h}
        pairs = p24 if p24 else rg
        own = Counter(x for a in pairs for x in a)
        mx = max(own.values())
        rec["primary_loss"] = min(u for u in range(H) if own[u] == mx)                     # lowest ID at max ownership
        opp = [u for u in range(H) if (u >= h) != (rec["primary_loss"] >= h)]
        rec["sensitivity_loss"] = min(opp, key=lambda u: (-own[u], u))
        cases = {}
        for lost in [None] + list(range(H)):
            a = audit(pairs, h, lost, True)
            b = audit(pairs, h, lost, False)
            same = a.get("feasible") and b.get("feasible") and a["_occ"] == b["_occ"]
            key = "healthy" if lost is None else str(lost)
            for x in (a, b):
                x.pop("_occ", None)
            ra, rb = a.pop("_rows", None), b.pop("_rows", None)
            cases[key] = {"packed": a, "spread": b, "same_shard_host_counts": bool(same)}
            if lost is None and rec["e29_rotation_legal"] and ra is not None:
                _, plan = F.make_plan(N, h, rotate=True)
                rec["e29_rotation_contacts"] = contacts(plan)
        rec["cases"] = cases
        rec["all_feasible"] = all(c["packed"]["feasible"] and c["spread"]["feasible"] for c in cases.values())
        rec["all_valid"] = all(c["packed"].get("valid") and c["spread"].get("valid") and c["same_shard_host_counts"] for c in cases.values())
        res["H"][str(H)] = rec
        hc = cases["healthy"]
        print(H, "e24=ring", rec["e24_equals_ring"], "feasible", rec["all_feasible"], "valid", rec["all_valid"],
              "contacts packed/spread", round(hc["packed"]["contacts"]["mean"], 3), round(hc["spread"]["contacts"]["mean"], 3),
              "primary loss", rec["primary_loss"], flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"checks": check_small, "geometry": geometry}[sys.argv[1]](*sys.argv[2:])
