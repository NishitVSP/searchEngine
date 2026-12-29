"""Offline E62 test on the frozen E61 packets. No labels or model inference."""
import gzip
import math
import sys
from collections import Counter
from pathlib import Path

from e61_eval import load_scores
from e61_merge import PUBLIC, ROOT, SETS, K, REG, check_seal
from e61_shard import read, require, sha, dump

SPEC = read(ROOT/"docs/registry-e62.json")


def grouping(rows):
    """Stable exact equality on (token type boundary, complete token tuple)."""
    first = {}
    take = []
    for j, row in enumerate(rows):
        take.append(first.setdefault(row, j))
    return take


def inspect(rows, logits, old=None):
    n=len(rows)
    require(n==len(logits) and all(math.isfinite(x) for x in logits), "invalid logits")
    take=grouping(rows)
    groups={}
    for j,r in enumerate(take):
        groups.setdefault(r,[]).append(logits[j])
    sizes=Counter(map(len,groups.values()))
    spread=max(max(g)-min(g) for g in groups.values())
    def order(scores):
        return sorted(range(n),key=lambda j:-scores[j])[:10]
    orig=order(logits)
    proposed=order([logits[j] for j in take])
    d={"saved":n-len(groups),"sizes":{str(k):v for k,v in sorted(sizes.items())},"spread":spread,
       "order_changes":int(orig!=proposed),"membership_changes":int(set(orig)!=set(proposed))}
    if old is not None:
        require(n==len(old) and all(math.isfinite(x) for x in old), "archived logits")
        swaps=[(i,j) for i,j in zip(orig,order(old)) if i!=j]
        d.update(changed_slots=len(swaps),identical_input_swaps=sum(take[i]==take[j] for i,j in swaps))
    return d


def assemble(work):
    from transformers import AutoTokenizer
    import e13
    from e10_models import JUDGE, JUDGE_REV
    require((JUDGE,JUDGE_REV)==(REG["judge"],REG["revision"]), "tokenizer")
    out=work/"union"
    check_seal(work)
    require(sha(out/"judge-0.tsv")==read(PUBLIC/"metrics.json")["judge"]["sha256"], "logit digest")
    tok=AutoTokenizer.from_pretrained(JUDGE,revision=JUDGE_REV,local_files_only=True)
    sep=tok.convert_tokens_to_ids(e13.SEP_TOKEN)
    heads=read(out/"heads.json")
    stats=read(out/"df.json")
    texts={}
    import json
    with (out/"texts.jsonl").open(encoding="utf8") as f:
        for line in f:
            x=json.loads(line)
            texts[str(x["id"])]=x["text"]
    new=load_scores(out)
    with gzip.open(ROOT/"runs/phase24e/v2/judge-all.tsv.gz","rt") as f:
        old={(s,q,d):float(z) for s,q,d,z in (l.split() for l in f)}
    result={}
    for s,n in SETS.items():
        qtext=dict(line.rstrip("\n").split("\t",1) for line in (out/f"{s}.tsv").open(encoding="utf8"))
        result[s]={a:[] for a in SPEC["arms"]}
        for i,(q,t) in enumerate(qtext.items()):
            qi=tok(t,add_special_tokens=False)["input_ids"][:29]
            sdf=stats["df"].get(f"{s}\t{q}",{})
            qidf={st:e13.bm25_idf(sdf.get(st,1),stats["n_docs"]) for w in e13.lex_tokens(t)
                  if w not in e13.STOP for st in [e13.STEM.stemWord(w)]}
            inputs={}
            for a in SPEC["arms"]:
                qid,docs=heads[s][a][i]
                require(qid==q and len(docs)==K, "frozen roster")
                for d in docs:
                    if d in inputs:
                        continue
                    x=tok(texts[d][:12000],add_special_tokens=False)["input_ids"][:240]
                    di=list(e13.lead_plus_evidence(tok.convert_ids_to_tokens(x),x,qidf,sep)[0]) if len(x)>192 else x
                    pair=[tok.cls_token_id]+qi+[tok.sep_token_id]+di+[tok.sep_token_id]
                    inputs[d]=(len(qi)+2,tuple(pair))
                ref=[old[s,q,d] for d in docs] if a=="R3" else None
                result[s][a].append(inspect([inputs[d] for d in docs],[new[s,q,d] for d in docs],ref))
        require(len(qtext)==n,"query count")
    return result


def summarize(rows):
    hist=Counter()
    for r in rows:
        sizes={int(k):v for k,v in r["sizes"].items()}
        require(all(1<=k<=K and 0<v<=K for k,v in sizes.items())
                and sum(k*v for k,v in sizes.items())==K and r["saved"]==K-sum(sizes.values()), "group totals")
        require(0<=r["membership_changes"]<=r["order_changes"]<=1 and 0<=r["spread"]<math.inf,
                "order or spread")
        require(0<=r.get("identical_input_swaps",0)<=r.get("changed_slots",0)<=10,"slot count")
        hist.update(sizes)
    d={k:sum(r.get(k,0) for r in rows) for k in ("saved","order_changes","membership_changes")}
    if "changed_slots" in rows[0]:
        for k in ("changed_slots","identical_input_swaps"):
            d[k]=sum(r[k] for r in rows)
    d.update(queries=len(rows),pairs=len(rows)*K,saved_fraction=d["saved"]/(len(rows)*K),
             max_spread=max(r["spread"] for r in rows),group_counts={str(k):v for k,v in sorted(hist.items())})
    return d


def build(records):
    d={"type":"offline saved-logit counterfactual","registration":"44d5bf6","sets":{}}
    require(set(records)==set(SETS),"cohorts")
    for a in SPEC["arms"]:
        rows=[]
        for s,n in SETS.items():
            z=records[s][a]
            require(len(z)==n and all(("changed_slots" in x)==(a=="R3") for x in z),"cohort completeness")
            d["sets"].setdefault(s,{})[a]=summarize(z)
            rows.extend(z)
        g=summarize(rows)
        g["pass"]=(g["saved_fraction"]>=SPEC["min_saved"] and g["order_changes"]<=SPEC["order_changes_max"]
                   and g["max_spread"]<=SPEC["spread_max"])
        d[a]=g
    d["forecasts"]=[]
    for f in SPEC["forecasts"]:
        a,k=f["path"].split(".")
        v=d[a][k]
        d["forecasts"].append(f|{"value":v,"status":"held" if f["min"]<=v<=f["max"] else "missed"})
    held=sum(f["status"]=="held" for f in d["forecasts"])
    d["outcomes"]={"held":held,"missed":5-held}
    base=read(PUBLIC/"summary.json")["ledger"]
    d["ledger"]={"evaluated":base["evaluated"]+5,"held":base["held"]+held,"missed":base["missed"]+5-held}
    return d


def fixtures():
    # Same token IDs with a different boundary must remain distinct.
    x,y=(2,(1,2,3)),(1,(1,2,3))
    require(grouping([x,y,x,y])==[0,1,0,1],"segment boundary")
    row=inspect([x,y,x],[1.,0.,1.000002],[1.,0.,1.])
    require(row["saved"]==1 and row["order_changes"]==1 and row["membership_changes"]==0
            and row["changed_slots"]==row["identical_input_swaps"]==2,"near tie")
    require(inspect([x]*K,[1.]*K)["order_changes"]==0,"stable ties")
    return True


def verify():
    records=read(PUBLIC/"reuse-counts.json")
    require(read(PUBLIC/"reuse.json")==build(records),"reuse accounting")
    records["dl21"]["R3"][0]["saved"]+=1
    try:
        build(records)
    except ValueError:
        return fixtures()
    raise ValueError("altered group count accepted")


if __name__=="__main__":
    fixtures()
    if sys.argv[1:] == ["--check"]:
        verify()
    elif sys.argv[1:] != ["--fixtures"]:
        records=assemble(Path(sys.argv[1]))
        result=build(records)
        dump(PUBLIC/"reuse-counts.json",records)
        dump(PUBLIC/"reuse.json",result)
        verify()
        print(result["R3"],result["I0"],result["ledger"])
