"""E40 (26A): range champions. Reference blocks from the 26A handoff, unchanged: top_rows, test_shadow_oracle (§3.4),
owner, reach, test_reach (§2.1), co_located, disk_check, test_budget (§4). Standard library only.

  python -B python/e40_ref.py          run every fixture
"""
from hashlib import blake2b
from math import ceil, isfinite
from random import Random


# ----------------------------------------------------------------------------- §3.4 shadow oracle (unchanged)
# Pure-Python shadow oracle. Shard inputs are (unit, doc_count, domain,
# [(query_weight, {internal_doc: positive_integer_impact}), ...]).
# The full lists are used only by the oracle and by offline construction.
def top_rows(shards, k, width=4, groups=64, send=8, probes=64,
             mode="need", threshold=None, short_below=None):
    assert k>0 and width>0 and groups>0 and send>0 and probes>=0
    assert mode in ("need","lower")
    routed, ev, tiles = [], [], []
    truth = {}
    for s,(unit,n,domain,lists) in enumerate(shards):
        assert isfinite(unit) and unit>0 and n>0
        step=(n+groups-1)//groups
        nr=(n+step-1)//step
        assert len(set(domain))==len(domain) and all(0<=r<nr for r in domain)
        cut=short_below if short_below is not None else (4096*n+104938070)//104938071
        assert cut>=1
        bins=[[[] for _ in lists] for _ in range(nr)]
        for t,(w,post) in enumerate(lists):
            assert 0<w<=2**32-1
            for d,x in post.items():
                assert 0<=d<n and 0<x<=255
                bins[d//step][t].append((w*x,d))
                truth[s,d]=truth.get((s,d),0)+w*x
        local=[]
        for r,rows in enumerate(bins):
            if r in domain:
                for d in set(d for a in rows for _,d in a):
                    routed.append((-truth[s,d]*unit,s,d))
                continue
            cap=[]
            seen={}
            for t,a in enumerate(rows):
                a.sort(key=lambda z:(-z[0],z[1]))
                u=len(a) if len(lists[t][1])<cut else width
                cap.append(a[u][0] if u<len(a) else 0)
                for x,d in a[:u]:
                    seen.setdefault(d,{})[t]=x
            # Even if all documents were enumerated, leaving this
            # conservative ceiling in place is safe.
            if sum(cap):
                tiles.append((-sum(cap)*unit,s,r*step))
            for d,row in seen.items():
                lo=sum(row.values())
                rest=sorted((v for t,v in enumerate(cap) if t not in row and v),reverse=True)
                upper=lo+sum(rest)
                assert lo<=truth[s,d]<=upper
                local.append((s,d,unit,lo,upper,rest))
        local.sort(key=lambda z:(-z[3],-z[4],z[1]))
        ev.extend(local[:send])
        tiles.extend((-hi*u,s,d) for s,d,u,lo,hi,rest in local[send:])
    base=sorted(routed)[:k]
    # For the test oracle use the routed cut. Production supplies the
    # coordinator's actual shallow cut, possibly an explicitly open floor.
    cutoff=threshold if threshold is not None else (base[-1] if len(base)==k else (0,0,0))
    if len(base)==k:
        assert base[-1]<=cutoff
    else:
        assert cutoff==(0,0,0)
    todo=[]
    for s,d,u,lo,hi,rest in ev:
        if (-hi*u,s,d)>=cutoff:
            tiles.append((-hi*u,s,d))
            continue
        need=0
        part=lo
        for v in rest:
            if (-part*u,s,d)<cutoff:
                break
            need+=1
            part+=v
        assert (-part*u,s,d)<cutoff
        order=(need if mode=="need" else 0,-lo*u,-hi*u,s,d)
        todo.append((order,s,d,u,hi))
    todo.sort()
    tiles.extend((-hi*u,s,d) for _,s,d,u,hi in todo[probes:])
    add=[(-truth[s,d]*u,s,d) for _,s,d,u,_ in todo[:probes]]
    ans=sorted(base+add)[:k]
    # Routed docs outside base cannot displace a member of ans.
    best_unseen=min(tiles,default=(0,0,0))
    cert=sum(x<best_unseen for x in ans)
    full=sorted((-v*shards[s][0],s,d) for (s,d),v in truth.items())[:k]
    return base,ans,full,cert,len(add)

def test_shadow_oracle():
    rng=Random(264003)
    for _ in range(1500):
        g=rng.randint(1,8)
        k=rng.randint(1,15)
        shards=[]
        for s in range(rng.randint(1,4)):
            n=rng.randint(4,60)
            step=ceil(n/g)
            dom=[r for r in range(ceil(n/step)) if rng.randrange(2)]
            lists=[]
            for j in range(rng.randint(0,6)):
                post={d:rng.randint(1,5) for d in range(n) if rng.randrange(4)==0}
                lists.append((rng.randint(1,3),post))
            shards.append((rng.choice([.125,.25,.5,1.0]),n,dom,lists))
        w=rng.randint(1,4)
        for mode in ("need","lower"):
            cap=rng.randrange(12)
            base,ans,full,p,b=top_rows(shards,k,w,g,rng.randint(1,8),cap,
                                       mode,short_below=rng.randint(1,12))
            assert b<=cap and ans[:p]==full[:p]
            assert len(set(ans)&set(full))>=len(set(base)&set(full))
            _,all_seen,full2,_,_=top_rows(shards,k,100,g,100,500,mode,(0,0,0))
            assert full==full2==all_seen
    print("1500 randomized corpora, both orderings, passed")


# ----------------------------------------------------------------------------- §2.1 reach (unchanged)
def owner(doc, salt, n):
    assert n>0 and 0<=salt<2**64
    p=str(doc).encode("utf-8")
    return int.from_bytes(blake2b(p,digest_size=8,
                  person=salt.to_bytes(8,"little")).digest(),"little")%n

def reach(rows, shard_of, b=80):
    # Rows contain (R, H, rel), where rel is a set of eligible judged IDs.
    hits=total=0
    fractions=[]
    positive_queries=0
    for R,H,rel in rows:
        assert len(set(R))==len(R) and len(set(H))==len(H)
        M=(set(H)-set(R)) & set(rel)
        if not M:
            continue
        S={shard_of(d) for d in R[:b]}
        x=sum(shard_of(d) in S for d in M)
        hits+=x
        total+=len(M)
        fractions.append(x/len(M))
        positive_queries+=int(x>0)
    return dict(hits=hits, total=total, queries=len(fractions),
                accessible_queries=positive_queries,
                micro=hits/total if total else None,
                macro=sum(fractions)/len(fractions) if fractions else None)

def test_reach():
    rows=[([0,1],[0,3,4],{0,3,4}),([5],[5],{5})]
    a=reach(rows,lambda x:x%3)
    assert a["hits"]==2 and a["queries"]==1
    assert reach(rows,lambda x:x%3,1)["micro"]==.5
    assert reach([],str)["macro"] is None
    assert all(0<=owner(d,39001,953)<953 for d in range(100))
    print("reach fixtures passed")


# ----------------------------------------------------------------------------- §4 economics fixtures (unchanged)
def co_located(extra, n=104938071, shards=953):
    lexical=ceil(n*377.12)
    evidence=ceil(n*258.344)
    per=lexical+evidence+ceil(n*extra)
    per_host=(2880000000000-10000000000)//per
    if not per_host:
        raise ValueError("cannot fit one shard")
    return 2*ceil(shards/per_host), per_host, per

def disk_check(h, peak, f, r, z, n=953, repairs=40):
    if h<=0 or h%2 or min(f,r,z,peak)<0 or not 0<=repairs<=n:
        raise ValueError("invalid fleet")
    work=n*f+repairs*r
    return peak*(work+z)/h, peak*(ceil(2*n/h)*work/(2*n)+z/h)

def test_budget():
    b=(128+68904*64*17)/104938071
    assert co_located(0)[:2]==(46,43)
    assert co_located(b)[0]==46
    assert co_located(13.5)[0]==46
    for extra in (16,27,32,40):
        assert co_located(extra)[0]==48
    f=7640*46/(120*953)
    assert disk_check(60,121,f,0,0)[1]<6000
    assert disk_check(58,121,f,0,0)[1]>6000
    assert disk_check(60,121,f,0,100)[1]>6000
    print("placement and bandwidth checks passed")


if __name__ == "__main__":
    test_budget()
    test_reach()
    test_shadow_oracle()
