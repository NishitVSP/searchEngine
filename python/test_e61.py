"""Offline E61 validity, negative mutations, frozen decision and keyed repair oracles."""
from copy import deepcopy
import json
from random import Random
from tempfile import TemporaryDirectory
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from e61_merge import PUBLIC, ROOT, REG, ARMS, K, demand, top, valid_controls, by_set
from e61_results import build, decision, repairs, validate
from e61_shard import read, require, sha


def reject(fn):
    try:
        fn()
    except (ValueError,KeyError):
        return
    raise ValueError("bad input accepted")


def synthetic_merge():
    """Exercise the private merge without touching judgments or using any real packets."""
    with TemporaryDirectory(prefix="test-e61-") as tmp:
        dirs=[Path(tmp)/str(i) for i in range(2)]
        meta=[{"docs":6400,"unit":u,"sets":{"dl21":{"check":{}}}} for u in (1.,.5)]
        for sid,p in enumerate(dirs):
            p.mkdir()
            hits=[[(5*sid<<40)+i,100-i,i] for i in range(K//2)]
            row={"heads":dict.fromkeys(("R0","R3","I0","R0old","R3old","H"),hits),
                 "domains":dict.fromkeys(ARMS,[0]),
                 "waves":dict.fromkeys(("I0","R3"),[hits[:4],[[0,96]],False])}
            with (p/"dl21.jsonl").open("w") as dest:
                for i in range(53):
                    row["q"]={"qid":str(i),"text":"fixture","stems":[{"stem":"word","df":3}]}
                    print(json.dumps(row),file=dest)
        st,h,t,df=by_set(dirs,meta,"dl21")
        require(df["dl21\t0"]=={"word":6} and len(t)==53 and len(h["I0"][0][1])==K,"merge panel")
        require(st["coverage"]["I0"]["H_hits"]==53*K and
                all(not r["mismatches"] for r in st["repair"]["I0"]),"exact reconstruction")
        f=dirs[1]/"dl21.jsonl"
        rows=f.read_text().splitlines()
        bad=json.loads(rows[0])
        bad["heads"]["R0old"][0][0]+=200
        rows[0]=json.dumps(bad)
        f.write_text("\n".join(rows)+"\n")
        reject(lambda: by_set(dirs,meta,"dl21"))


def fixtures():
    synthetic_merge()
    require(decision(-.003,.014)["pass"] and decision(.005,.005)["pass"],"inclusive gates")
    require(not decision(-.003001,.05)["pass"] and not decision(.004999,.005)["pass"], "strict misses")
    reject(lambda: decision(.1,float("nan")))
    reject(lambda: valid_controls({"R0":[1,2],"R0old":[2,1],"R3":[1],"R3old":[1]}))
    reject(lambda: top([[[1,5,7]],[[1,4,1]]],[1.,1.]))
    reject(lambda: top([[]],[0]))
    # A tie in a better shard matters. A certificate that can only tie in a later shard does not.
    a,b,c = [1,5,2], [2,10,1], [3,5,2]
    w=[([],[(0,5)],False),([b],[(0,None)],False),([],[(0,5)],False)]
    r=demand(w,[[a],[b],[c]],[1.,.5,1.],[10,10,10],k=1)
    require(r["contacts"]==1 and r["initial_exact"]==0 and r["mismatches"]==0,"shard tie")
    bad=[([],[(0,4)],False),*w[1:]]
    require(demand(bad,[[a],[b],[c]],[1.,.5,1.],[10]*3,1)["mismatches"]==1,"missed repair")
    require(demand([([],[(0,5)],True)],[[a]],[1.],[10],1)["contacts"]==1,"open threshold")
    rng=Random(61028)
    for _ in range(250):
        ns=rng.randint(1,6)
        units=[rng.choice([.25,.5,1.,2.]) for _ in range(ns)]
        sizes=[10]*ns
        full,waves=[],[]
        k=rng.randint(1,20)
        controls=[]
        for sid in range(ns):
            rows=[[sid*100+i,rng.randint(1,14),i] for i in range(rng.randrange(1,41))]
            rows.sort(key=lambda r:(-r[1],r[2]))
            keep=[r for r in rows[:k] if rng.random()<.4]
            certs=[]
            for rg in range(4):
                omitted=[h[1] for h in rows if h[2]//10==rg and h not in keep]
                certs.append([rg,max(omitted,default=None)])
            full.append(rows[:k])
            waves.append([keep,certs,False])
            controls.extend([(-h[1]*units[sid],sid,h[2],str(h[0])) for h in rows])
        require(top(full,units,k)==sorted(controls)[:k], "truncation")
        require(demand(waves,full,units,sizes,k)["mismatches"]==0,"bounded repair")
    return True


def evidence():
    d=read(PUBLIC/"summary.json")
    require(d==build(),"forecast or aggregate drift")
    require(sha(ROOT/"runs/phase27c/models/I-full.txt")==REG["model_sha256"],"model drift")
    require(d["deployed"]=="R3" and d["bill_change_usd"]==0,"deployment")
    h=read(PUBLIC/"heads.json")
    for case in range(6):
        x=deepcopy(h)
        if case==0:
            x["shards"].pop()
        elif case==1:
            x["shards"][0]["sets"]["dl22"]["check"]["route_mismatch"]=1
        elif case==2:
            x["shards"][1]["model"]="bad"
        elif case==3:
            x["sets"]["dl21"]["sha256"]["R0old"]="0"*64
        elif case==4:
            x["sets"]["dl22"]["coverage"]["I0"]["visits"]+=1
        else:
            x["pairs"]=0
        reject(lambda: validate(x))
    x=deepcopy(h)
    x["sets"]["dl21"]["repair"]["I0"].pop()
    reject(lambda: repairs(x))
    records=read(PUBLIC/"metrics.json")
    for s in REG["queries"]:
        for arm in ARMS:
            require(all(set(r)=={"ndcg","oracle","unjudged","recall"} for r in records["sets"][s][arm]),
                    "metric schema")
    return True


if __name__=="__main__":
    fixtures()
    if "--fixtures" not in sys.argv:
        evidence()
    print("E61 review OK")
