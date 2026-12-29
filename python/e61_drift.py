"""Descriptive post-evaluation audit of existing public control logits. No labels, inference or scoring."""
import gzip
import math
import statistics
import sys
from pathlib import Path

from e61_merge import PUBLIC, ROOT, SETS, check_seal
from e61_shard import dump, read, require, sha
from e61_eval import load_scores


def compare(work):
    check_seal(work)
    out=work/"union"
    require(sha(out/"judge-0.tsv")==read(PUBLIC/"metrics.json")["judge"]["sha256"],"logit digest")
    new=load_scores(out)
    old={}
    with gzip.open(ROOT/"runs/phase24e/v2/judge-all.tsv.gz","rt") as src:
        for line in src:
            s,q,d,z=line.split()
            old[(s,q,d)]=float(z)
    heads=read(out/"heads.json")
    result={"type":"post hoc control logit audit only","old_pairs":len(old),"new_pairs":len(new),
            "common_pairs":len(new.keys() & old.keys()),"controls":{}}
    for s,n in SETS.items():
        cells={}
        for a in ("R0","R3"):
            from_order=[]
            changed=0
            changed_set=0
            largest_flip=0
            for q,docs in heads[s][a]:
                x=[old[s,q,d] for d in docs]
                y=[new[s,q,d] for d in docs]
                from_order.extend(abs(i-j) for i,j in zip(x,y))
                u=sorted(range(len(x)),key=lambda i:-x[i])[:10]
                v=sorted(range(len(y)),key=lambda i:-y[i])[:10]
                changed+=int(u!=v)
                changed_set+=int(set(u)!=set(v))
                for i,j in zip(u,v):
                    if i!=j:
                        largest_flip=max(largest_flip,abs(x[i]-x[j]))
            z=sorted(from_order)
            cells[a]={"queries":n,"pairs":len(z),"median_abs":statistics.median(z),
                      "p99_abs":z[math.ceil(len(z)*.99)-1],"max_abs":z[-1],"count_gt_0.0001":sum(t>1e-4 for t in z),
                      "changed_order_at_10":changed,"changed_set_at_10":changed_set,"max_old_gap_changed_slot":largest_flip}
        result["controls"][s]=cells
    return result


if __name__=="__main__":
    result=compare(Path(sys.argv[1]))
    dump(PUBLIC/"drift.json",result)
    print(result)
