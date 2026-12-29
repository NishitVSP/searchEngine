"""Public, id-free E61 accounting. Only the bootstrap needs NumPy."""
import math
from pathlib import Path
import sys

from e61_merge import ARMS, K, N, PUBLIC, REG, SETS, WAVES
from e61_shard import ROOT, MODEL, dump, read, require, sha


def mean(x):
    return math.fsum(x)/len(x)


def decision(d21,d22):
    require(all(math.isfinite(x) for x in (d21,d22)), "missing delta")
    each=min(d21,d22)>=REG["gate"]["min_each"]
    avg=(d21+d22)/2
    both=avg>=REG["gate"]["mean_min"]
    return {"each":each,"mean":avg,"mean_pass":both,"pass":each and both}


def validate(seal):
    require(seal["registration"]=="2f9290f" and set(seal["sets"])==set(SETS), "registration")
    shards=seal["shards"]
    require([m["shard"] for m in shards]==list(range(N)) and sum(m["docs"] for m in shards)==REG["passages"],
            "shard coverage")
    for m in shards:
        require(m["members"]==REG["tar_members_sha256"] and m["model"]==MODEL and m["unit"]>0
                and m["cutoff"]==(4096*m["docs"]+104938070)//104938071, "generation")
        for s,n in SETS.items():
            v=m["sets"][s]
            c=v["check"]
            require(v["queries"]==c["requests"]==n and c["rows_checked"]>0
                    and all(not x for k,x in c.items() if "mismatch" in k or k in
                            ("unproved","bypass","size_changed","hit_outside_domain","duplicate_hit")), "shard checks")
    for s,n in SETS.items():
        v=seal["sets"][s]
        h=v["sha256"]
        require(v["queries"]==n and v["controls_identical"]==2*n
                and set(h)=={"I0","R0","R3","H","R0old","R3old"}
                and h["R0"]==h["R0old"] and h["R3"]==h["R3old"]
                and all(len(x)==64 and int(x,16)>=0 for x in h.values()),"control seals")
        cov=v["coverage"]
        require(cov["R0"]["visits"]==cov["I0"]["visits"]<=cov["R3"]["visits"]<=64*N*n
                and all(0<=c[k]<=n*K for c in cov.values() for k in ("H_hits","R3_hits"))
                and cov["R3"]["R3_hits"]==n*K,"coverage")
        require(sum(m["sets"][s]["check"].get("fallback",0) for m in shards)==v["fallback"],"fallback")
    require(sum(SETS.values())*K<=seal["pairs"]<=sum(SETS.values())*K*3, "pair count")


def repairs(seal):
    d={"reconstruction_mismatches":0}
    for a in WAVES:
        all_rows=[]
        for s,n in SETS.items():
            rows=seal["sets"][s]["repair"][a]
            require(len(rows)==n and all(0<=r["contacts"]<=N and r["contacts"]<=r["ranges"]<=64*r["contacts"]
                 and 0<=r["retries"]<=N and r["mismatches"] in (0,1) and r["initial_exact"] in (0,1)
                 for r in rows),"repair panel")
            all_rows+=rows
        c=sorted(r["contacts"] for r in all_rows)
        d[a]={"queries":len(c),"contacts_mean":mean(c),"contacts_median":c[len(c)//2],
              "contacts_p99":c[math.ceil(len(c)*.99)-1],"contacts_total":sum(c),
              "ranges_mean":mean([r["ranges"] for r in all_rows]),
              **{k:sum(r[k] for r in all_rows) for k in ("retries","initial_exact","mismatches")}}
        d["reconstruction_mismatches"]+=d[a]["mismatches"]
    return d


def differences(data):
    return {a+"_"+b:[x["ndcg"]-y["ndcg"] for x,y in zip(data[a],data[b],strict=True)]
            for a,b in (("I0","R3"),("I0","R0"),("R3","R0"))}


def bootstrap(metrics):
    import numpy as np
    from e26_matrix import boot
    b=REG["bootstrap"]
    return {s:boot({k:np.array(v) for k,v in differences(metrics["sets"][s]).items()},n,
                   seed=b["seed"],draws=b["draws"]) for s,n in SETS.items()}


def cohort(s, data, stat, ci):
    n=SETS[s]
    old=read(ROOT/f"runs/phase24e/v2/eval-{s}.json")["cohorts"]["all"]["means"]
    out={"queries":n,"arms":{},"paired":{}}
    require(set(data)==set(ARMS),"arm coverage")
    for a in ARMS:
        rows=data[a]
        require(len(rows)==n and all(0<=r["ndcg"]<=r["oracle"]+1e-12 and 0<=r["oracle"]<=1+1e-12
                and (r["recall"] is None or 0<=r["recall"]<=1) and 0<=r["unjudged"]<=1 for r in rows), "metrics")
        g={k:mean([r[k] for r in rows if r[k] is not None]) for k in ("ndcg","oracle","recall","unjudged")}
        g["recall_queries"]=sum(r["recall"] is not None for r in rows)
        g["ordering_gap"]=g["oracle"]-g["ndcg"]
        g.update(mean_ranges=stat["coverage"][a]["visits"]/(N*n),
                 overlap_H=stat["coverage"][a]["H_hits"]/(K*n),overlap_R3=stat["coverage"][a]["R3_hits"]/(K*n))
        if a!="I0":
            ctrl=old[{"R0":"Q/160","R3":"Q3/160"}[a]]
            g.update(previous=ctrl,drift=g["ndcg"]-ctrl)
        out["arms"][a]=g
    for key,d in differences(data).items():
        lo,hi=ci[key]
        require(-1<=lo<=hi<=1,"bootstrap interval")
        out[key]=mean(d)
        out["paired"][key]={"ci95":[lo,hi],"wins":sum(x>0 for x in d),"losses":sum(x<0 for x in d),
                            "ties":sum(x==0 for x in d)}
    return out


def forecasts(summary):
    rows=[]
    source=read(ROOT/"docs/registry-28a.json")["forecasts"][-2:]
    require(REG["forecasts"][:2]==source,"inherited intervals")
    for f in REG["forecasts"]:
        v=summary
        for k in f["path"].split("."):
            v=v[k]
        status="held" if f["min"]<=v<=f["max"] else "missed"
        rows.append(f|{"value":v,"status":status})
    return rows


def build():
    seal=read(PUBLIC/"heads.json")
    validate(seal)
    scored=read(PUBLIC/"metrics.json")
    j=scored["judge"]
    require(j["model"]==REG["judge"] and j["revision"]==REG["revision"] and j["dtype"]=="fp32"
            and j["tf32"] is False and j["pairs"]==seal["pairs"] and j["peak_reserved_B"]<=3.5*2**30
            and j["batch"] in (32,16,8) and j["oom"]==[b for b in (32,16) if b>j["batch"]],"judge settings")
    ci=read(PUBLIC/"bootstrap.json")
    quality={s:cohort(s,scored["sets"][s],seal["sets"][s],ci[s]) for s in SETS}
    quality["gate"]=decision(quality["dl21"]["I0_R3"],quality["dl22"]["I0_R3"])
    d={"round":"28B","e61":quality,"repair":repairs(seal),"pairs":j["pairs"],"deployed":"R3",
       "bill_change_usd":0,"spend_usd":0,"pages":REG["passages"],"registration":seal["registration"],
       "types":{"quality":"measured on v2","repair":"14-shard plan replay using actual certificates",
                "953_shards":"unverified","deployment":"unchanged"},
       "sha256":{p:sha(PUBLIC/p) for p in ("heads.json","metrics.json","bootstrap.json")}}
    d["forecasts"]=forecasts(d)
    h=sum(r["status"]=="held" for r in d["forecasts"])
    d["outcomes"]={"held":h,"missed":5-h,"unscored":0}
    d["ledger"]={"evaluated":493,"held":371+h,"missed":117+5-h}
    return d


if __name__=="__main__":
    if sys.argv[1:] == ["--write"]:
        dump(PUBLIC/"bootstrap.json",bootstrap(read(PUBLIC/"metrics.json")))
        d=build()
        dump(PUBLIC/"summary.json",d)
        print(d["e61"]["gate"],d["repair"],d["outcomes"])
    elif sys.argv[1:] == ["--bootstrap"]:
        from test_e28a import equal
        require(equal(bootstrap(read(PUBLIC/"metrics.json")),read(PUBLIC/"bootstrap.json")),"paired bootstrap")
        print("28B paired intervals reproduce")
    else:
        raise SystemExit("--write or --bootstrap")
