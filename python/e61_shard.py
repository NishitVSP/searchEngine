"""Private 28B shard builder. Use the archived 24E workload, never relevance grades."""
import hashlib
import json
import sys
from pathlib import Path

SETS = {"dl21": 53, "dl22": 76}
MODEL = "b041816971bcb607579b687b261f9fb37cc9eab05763d6071ff900b313ca3bf5"
ROOT = Path(__file__).resolve().parents[1]


def require(test, why):
    if not test:
        raise ValueError(why)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def lines(p):
    with p.open(encoding="utf8") as f:
        return [json.loads(x) for x in f]


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=1, allow_nan=False)+"\n", encoding="utf8", newline="\n")


def tab(p):
    rows = [l.split("\t", 1) for l in p.read_text(encoding="utf8").splitlines()]
    require(len(dict(rows)) == len(rows), "duplicate ID")
    return dict(rows)


def prep(w):
    a = w/"old"
    m = read(a/"meta.json")
    require(sha(ROOT/"runs/phase27c/models/I-full.txt") == MODEL, "frozen model")
    require(len(read(w/"members.json"))==70, "member layout")
    for s,n in SETS.items():
        old = a/"x"/s
        ids = [r["qid"] for r in lines(old/"b0-Q-k160.jsonl")]
        q = {r["qid"]: r["text"] for r in lines(old/"q.qt.jsonl")}
        b = tab(a/f"budgets-Q-{s}.tsv")
        b3 = tab(a/f"budgets-Q3-{s}.tsv")
        route = tab(a/f"{s}.route")
        require(len(ids)==len(set(ids))==n and set(ids)==set(b)==set(b3) and set(ids)<=route.keys(), "roster")
        require(all(int(b[i])+3==int(b3[i]) for i in ids), "budget")
        (w/f"{s}.tsv").write_text("".join(f"{i}\t{q[i]}\n" for i in ids), encoding="utf8", newline="\n")
    print(m["docs"])


def compact(w, shard):
    a, out = w/"old", w/"private"
    out.mkdir(exist_ok=True)
    meta = read(w/"idx/meta.json")
    orig = read(a/"meta.json")
    for key in ("docs","postings","terms","score_unit","impact_bits","k1"):
        require(meta[key] == orig[key], "24E generation mismatch: "+key)
    require(read(w/"data/counts.json")["part"]==meta["docs"], "document count")
    summary = {"shard":shard, "docs":meta["docs"], "unit":meta["score_unit"], "sets":{},
               "members":sha(w/"members.json"), "model":MODEL,
               "cutoff":(4096*meta["docs"]+104938070)//104938071}
    with (w/"union.trec").open("w") as trec:
        for s,n in SETS.items():
            v = read(w/f"{s}-check.json")
            require(v["clean"] and v["requests"]==n and v["model_fnv64"]=="7f75aef7eec26979"
                    and v["route_impl_served"]=="fast" and v["u_reuse_rejected"] is None
                    and v["counters"]["rows_checked"]>0, "reference or manifest check")
            x = a/"x"/s
            names = {"R0":"Q","R3":"Q3"}
            prev = {arm:lines(x/f"b0-{name}-k160.jsonl") for arm,name in names.items()}
            ctrl = {arm:lines(w/f"{s}-{arm}.jsonl") for arm in names}
            old_h = lines(x/"b0-H.jsonl")
            heads = lines(w/f"{s}-I0.jsonl")
            old_q = {q["qid"]:q for q in lines(x/"q.qt.jsonl")}
            q = lines(w/f"{s}.qt.jsonl")
            require(all(len(rows)==n for rows in [*prev.values(),*ctrl.values(),old_h,heads,q]), "truncated runs")
            st = {"queries":n,"local_control_differences":dict.fromkeys(names,0),
                  "check":v["counters"],"route_sha256":sha(a/f"{s}.route"),
                  "Q_sha256":sha(a/f"budgets-Q-{s}.tsv"),"Q3_sha256":sha(a/f"budgets-Q3-{s}.tsv")}
            with (out/f"{s}.jsonl").open("w",encoding="utf8",newline="\n") as dest:
                for i,(qq,h) in enumerate(zip(q,heads)):
                    qid = qq["qid"]
                    require(qq==old_q[qid] and old_h[i]["qid"]==qid and h["ord"]==i, "analysis or roster drift")
                    row = {"q":qq, "heads":{"H":old_h[i]["b0"][:160],"I0":h["b0"]},
                           "domains":{"I0":h["domain"]}, "waves":{arm:h[arm] for arm in ("I0","R3")}}
                    for arm in names:
                        r, old = ctrl[arm][i],prev[arm][i]
                        require(qid==r["qid"]==old["qid"] and r["domain"]==old["domain"], "control domain")
                        row["heads"][arm]=r["b0"]
                        row["heads"][arm+"old"]=old["b0"]
                        row["domains"][arm]=r["domain"]
                        st["local_control_differences"][arm]+=int(r["b0"]!=old["b0"])
                    require(h["native"]==row["domains"]["R3"] and len(h["domain"])==len(row["domains"]["R0"]),
                            "served route or selected size")
                    for arm in ("I0","R0","R3"):
                        for ext,_,_ in row["heads"][arm]:
                            print("0 Q0",ext,"0 0 stub",file=trec)
                    print(json.dumps(row,separators=(",",":")),file=dest)
            summary["sets"][s]=st
    dump(out/"summary.json",summary)
    print("accepted shard",shard,meta["docs"],"documents")


if __name__ == "__main__":
    if sys.argv[1]=="prep":
        prep(Path(sys.argv[2]))
    elif sys.argv[1]=="compact":
        compact(Path(sys.argv[2]),int(sys.argv[3]))
    else:
        raise SystemExit("expected prep or compact")
