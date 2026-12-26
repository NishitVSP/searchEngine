"""27A reference fixtures (standard library only), quoted verbatim from the 27A protocol (REGISTRY-27A.md):
strict_join / merge_c (E41 coverage), nominate (E42 streaming selection), fifth_slots (E43 coordinated fifth posting),
disk_row (E44 placement read screen), paired_delta (27A paired bootstrap, xorshift32).

  python3 python/e27a_ref.py
"""
from itertools import zip_longest
from collections import defaultdict
from itertools import combinations
from collections import Counter
from math import ceil


def strict_join(streams, expected, count=14):
    if len(streams) != count or len(set(expected)) != len(expected):
        raise ValueError("cohort")
    absent = object()
    for rows in zip_longest(expected, *streams, fillvalue=absent):
        if any(x is absent for x in rows):
            raise ValueError("truncated")
        if any(r["qid"] != rows[0] or r["shard"] != j
               for j, r in enumerate(rows[1:])):
            raise ValueError("wrong order")
        yield rows[1:]

def merge_c(R, shallow, proposals, hidden, unknown, k=160, quota=64):
    # R, shallow, hidden are lists of comparable keys. Unknown is global.
    # Each proposal is (logical_shard, doc, lower, upper, exact_oracle).
    if k <= 0 or quota < 0:
        raise ValueError("budget")
    for rows in (R, shallow):
        if len({x[1:] for x in rows}) != len(rows):
            raise ValueError("duplicate")
    rr = sorted(R)[:k]
    sh = sorted(shallow)
    threshold = sh[k-1] if len(sh) >= k else None
    left, kept = list(hidden), []
    ids = {x[1:] for x in R + shallow}
    for s, d, lo, hi, actual in proposals:
        if (s,d) in ids or not 0 <= lo <= actual <= hi:
            raise ValueError("invalid nominee")
        ids.add((s,d))
        if threshold is not None and (-hi,s,d) >= threshold:
            left.append((-hi,s,d))
        else:
            kept.append((-lo,-hi,s,d,actual))
    kept.sort()
    left.extend((neg_hi,s,d) for _,neg_hi,s,d,_ in kept[quota:])
    head = sorted(rr + [(-a,s,d) for _,_,s,d,a in kept[:quota]])[:k]
    edge = min(left, default=None)
    certified = 0 if unknown else sum(edge is None or x < edge for x in head)
    return head, certified

def test_coverage():
    r = [(-9,0,0),(-7,0,3)]
    p = [(0,2,7,7,7), (1,2,5,7,7)]
    assert merge_c(r,r,p,[],False,2,1) == ([r[0],(-7,0,2)],2)
    assert merge_c(r,r,[],[],True,2) == (r,0)
    assert merge_c(r,r,[],[(-7,0,1)],False,2) == (r,1)
    assert merge_c(r,r,p,[],False,2,0) == (r,1)
    assert merge_c([],[],[(1,1,2,3,2)],[],False,2) == ([(-2,1,1)],1)
    for streams, exp in [([[],[]], [5]), ([[{"qid":5,"shard":0}],[]],[5])]:
        try:
            list(strict_join(streams, exp, 2))
        except ValueError:
            continue
        raise AssertionError("short input accepted")


def nominate(groups, send=8, streaming=True):
    # groups contains (first doc, weighted caps by term, observed rows).
    # A row is (doc, [(unique term ordinal, weighted observed impact), ...]).
    if send <= 0:
        raise ValueError("send")
    top, hidden = [], None
    def fold(u, d):
        nonlocal hidden
        if u > 0:
            key = (-u,d)
            hidden = key if hidden is None else min(hidden,key)
    def lose(k):
        fold(-k[1],k[2])
    for start, caps, rows in groups:
        s = sum(caps)
        fold(s,start)
        for d, obs in rows:
            seen = {t for t,_ in obs}
            if len(seen) != len(obs):
                raise ValueError("repeated term")
            lo = sum(x for _,x in obs)
            if streaming:
                hi = lo + s - sum(caps[t] for t,_ in obs)
            else:
                hi = lo + sum(c for t,c in enumerate(caps) if t not in seen)
            key = (-lo,-hi,d)
            top.append(key)
            if streaming:
                top.sort()
                if len(top) > send:
                    lose(top.pop())
    top.sort()
    for key in top[send:]:
        lose(key)
    return top[:send], hidden

def test_nominate():
    from random import Random
    r = Random(27042)
    for _ in range(1000):
        nt = r.randrange(1,17)
        groups = []
        for base in range(0,80,20):
            caps = [r.randrange(9) for _ in range(nt)]
            rows = []
            for d in range(base,base+r.randrange(20)):
                obs = [(t,r.randrange(caps[t],14))
                       for t in r.sample(range(nt),r.randrange(1,nt+1))]
                rows.append((d,obs))
            groups.append((base,caps,rows))
        for k in (1,8):
            assert nominate(groups,k) == nominate(groups,k,False)
    g = [(0,[0,0],[(3,[(0,5)]),(1,[(1,5)]),(8,[(1,6)])])]
    assert nominate(g,2) == ([(-6,-6,8),(-5,-5,1)],(-5,3))



def fifth_slots(lists, coordinated=True):
    # One range, all long terms. Value is [(doc, positive impact), ...].
    top, fringe = {}, defaultdict(list)
    for term, rows in sorted(lists.items()):
        if len(set(d for d,_ in rows)) != len(rows):
            raise ValueError("duplicate posting")
        top[term] = sorted(rows, key=lambda p:(-p[1],p[0]))[:12]
        for rank, (d, impact) in enumerate(top[term][4:12], 5):
            fringe[d].append((term,rank,impact))
    edges, assigned = [], {}
    if coordinated:
        for d, options in fringe.items():
            if 2 <= len(options) <= 8:
                for (a,i,x),(b,j,y) in combinations(sorted(options),2):
                    edges.append((max(i,j),i+j,-min(x,y),d,a,b))
        for _,_,_,d,a,b in sorted(edges):
            if a not in assigned and b not in assigned:
                assigned[a] = assigned[b] = d
    out = {}
    for t, rows in top.items():
        kept = rows[:4]
        if len(rows) >= 5:
            pick = assigned.get(t,rows[4][0])
            kept.append(next(p for p in rows[4:] if p[0] == pick))
        ids = {d for d,_ in kept}
        cap = max((x for d,x in rows if d not in ids),default=0)
        out[t] = (kept,cap)
    return out

def test_fifth():
    lists = {t:[(10*t+i,20-i) for i in range(5)]+[(99,15),(40+t,9)]
             for t in (0,1)}
    c, p = fifth_slots(lists), fifth_slots(lists,False)
    for t in lists:
        assert c[t][0][-1] == (99,15) and c[t][1] == 16
        assert p[t][0][-1] == (10*t+4,16) and p[t][1] == 15
        assert c[t][0][:4] == p[t][0][:4]
    assert sum(dict(c[t][0]).get(99,0) for t in lists) == 30
    assert sum(dict(p[t][0]).get(99,0) for t in lists) == 0
    assert fifth_slots({1:[]})[1] == ([],0)



def disk_row(pairs, loss, rate, f, r, contacts=40, other=0., gbps=6.):
    # other = additional MB per parent on the busiest host for this sensitivity
    # uniform contact sample over logical shards, same owner as first wave
    n = len(pairs)
    if n == 0 or rate <= 0 or not 0 <= contacts <= n:
        raise ValueError("geometry")
    loads = Counter()
    for a,b in pairs:
        if a == b:
            raise ValueError("copies")
        loads[b if a == loss else a] += 1
        loads[a if b == loss else b] += 1
    assert sum(loads.values()) == 2*n and loss not in loads
    a = max(loads.values()) / 2
    spare = 1000*gbps/rate - a*f - other
    repair = a*contacts/n*r
    return dict(a=a, spare=spare, repair=repair, remaining=spare-repair,
                max_r=spare*n/(a*contacts) if contacts else None,
                need=rate*(a*f+repair+other)/1000)

def test_disk():
    def geometry(h):
        return [(s%h,h+(s%h+s//h)%h) for s in range(953)]
    for rate,h,f,r,target in [(60,23,3.8315,5.32,14.8493),
                              (90,23,3.0148,4.,-.16984),
                              (120,30,3.0148,4.,-.92305)]:
        out = disk_row(geometry(h),None,rate,f,r)
        assert abs(out["remaining"]-target) < .0001
        assert out["a"] == ceil(953/h)/2
    for lost in range(46):
        assert disk_row(geometry(23),lost,60,3.8315,5.32)["a"] >= 21



def paired_delta(a,b,seed=270037,draws=20000):
    if len(a) != len(b) or not a or not 0 < seed < (1<<32):
        raise ValueError("pairs")
    v = [x-y for x,y in zip(a,b)]
    n, mask = len(v), (1<<32)-1
    z = []
    for _ in range(draws):
        total = 0.
        for _ in range(n):
            seed ^= (seed << 13) & mask
            seed ^= seed >> 17
            seed ^= (seed << 5) & mask
            total += v[(seed*n)>>32]
        z.append(total/n)
    z.sort()
    return (sum(v)/n, *(z[ceil(draws*q)-1] for q in (.025,.05,.95,.975)))

def test_paired():
    assert paired_delta([1.,0.],[1.,0.],draws=100) == (0.,)*5
    assert paired_delta([1.],[0.],draws=100) == (1.,)*5
    x = paired_delta([1.,0.,0.],[0.,1.,0.],draws=1000)
    assert x[0] == 0 and x[1] <= x[2] < 0 < x[3] <= x[4]

if __name__ == "__main__":
    test_coverage()
    test_nominate()
    test_fifth()
    test_disk()
    test_paired()
    print("27A fixtures passed: coverage, nominate, fifth, disk, paired")
