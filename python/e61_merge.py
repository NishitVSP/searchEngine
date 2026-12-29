"""Read only encrypted, unjudged E61 packets. Build the private union and a public list seal."""
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tarfile
from collections import Counter
from pathlib import Path

from e61_shard import ROOT, MODEL, SETS, dump, lines, read, require, sha

REG = read(ROOT/"docs/registry-28b.json")
ARMS = tuple(REG["arms"])
K, N = REG["K"], REG["shards"]
PUBLIC = ROOT/"runs/phase28b"
WAVES = ("I0", "R3")


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def unpack(work):
    """Authenticate each CMS packet before parsing. Accept four named regular files only."""
    files = list((work/"packets").rglob("*.der"))
    names = {f"shard-{i}.der":i for i in range(N)}
    require(len(files)==N and {p.name for p in files}==set(names), "incomplete or duplicate shard packets")
    accepted = {"summary.json","dl21.jsonl","dl22.jsonl","texts.jsonl"}
    for p in sorted(files):
        dest = work/"shards"/str(names[p.name])
        dest.mkdir(parents=True, exist_ok=True)
        tmp = dest/"body.tgz"
        try:
            subprocess.run(["openssl","cms","-decrypt","-binary","-inform","DER","-in",str(p),
                            "-inkey",str(work/"key.pem"),"-recip",str(work/"recipient.crt"),"-out",str(tmp)],check=True)
            with tarfile.open(tmp,"r:gz") as arc:
                items = arc.getmembers()
                require(len(items)==4 and {m.name for m in items}==accepted
                        and all(m.isfile() and 0<m.size<48_000_000 for m in items)
                        and sum(m.size for m in items)<80_000_000, "packet structure")
                for m in items:
                    with arc.extractfile(m) as source, (dest/m.name).open("wb") as out:
                        shutil.copyfileobj(source,out)
        finally:
            tmp.unlink(missing_ok=True)
        require(read(dest/"summary.json")["shard"]==names[p.name],"packet identity")


def key(h, sid, unit):
    ext, sc, doc = h
    return (-sc*unit,sid,doc,str(ext))


def top(local, units, k=K):
    require(len(local)==len(units) and all(math.isfinite(u) and u>0 for u in units), "unit coverage")
    flat = sorted(key(h,sid,units[sid]) for sid,hits in enumerate(local) for h in hits)
    require(len({r[3] for r in flat})==len(flat), "duplicate page")
    return flat[:k]


def demand(waves, exact, units, lengths, k=K):
    """E44 at the actual cross-shard key. Compare scores in the same units as the exact merge."""
    require(len(waves)==len(exact)==len(lengths)==len(units), "packet coverage")
    kept = [z[0] for z in waves]
    first = top(kept,units,k)
    kth = first[-1][:3] if len(first)==k else None
    contacts = ranges = retries = 0
    repaired = []
    for sid,(hits,certs,retry) in enumerate(waves):
        rl = lengths[sid]
        need = {r for r,c in certs if c is not None and
                (kth is None or (-c*units[sid],sid,r*rl)<=kth)}
        contacts += int(bool(need))
        ranges += len(need)
        retries += int(retry)
        found = {h[2]:h for h in hits}
        require(len(found)==len(hits),"duplicate retained ID")
        for h in exact[sid]:
            if h[2] in found:
                require(found[h[2]]==h,"incorrect retained hit")
            if h[2]//rl in need:
                found[h[2]]=h
        repaired.append(list(found.values()))
    target = top(exact,units,k)
    return {"contacts":contacts,"ranges":ranges,"retries":retries,"initial_exact":int(first==target),
            "mismatches":int(top(repaired,units,k)!=target)}


def valid_controls(heads):
    for a in ("R0","R3"):
        require(heads[a]==heads[a+"old"],"ordered global control mismatch: "+a)


def by_set(dirs, meta, s):
    units = [m["unit"] for m in meta]
    lengths = [(m["docs"]+63)//64 for m in meta]
    raw = [lines(p/f"{s}.jsonl") for p in dirs]
    n = SETS[s]
    require(all(len(rr)==n for rr in raw),"query count")
    stats = {a:Counter() for a in ARMS}
    hrows = {a:[] for a in (*ARMS,"R0old","R3old","H")}
    traces = {a:[] for a in WAVES}
    dfs, texts = {}, {}
    for batch in zip(*raw):
        ref = batch[0]["q"]
        q = ref["qid"]
        require(q not in texts and all(x["q"]["qid"]==q and x["q"]["text"]==ref["text"] for x in batch),
                "cross-shard identity")
        texts[q] = ref["text"]
        freq = Counter()
        for x in batch:
            for t in x["q"]["stems"]:
                freq[t["stem"]]+=t["df"]
        dfs[f"{s}\t{q}"]=dict(freq)
        heads = {}
        for a in hrows:
            local = [x["heads"][a] for x in batch]
            for sid,rows in enumerate(local):
                require(len(rows)<=K and all((ext>>40)//5==sid and 0<=doc<meta[sid]["docs"] and sc>0
                                             for ext,sc,doc in rows), "foreign hit")
                if a in ARMS:
                    domain = batch[sid]["domains"][a]
                    require(len(set(domain))==len(domain) and all(0<=r<64 for r in domain)
                            and all(d//lengths[sid] in domain for _,_,d in rows), "unrouted hit")
                    stats[a]["visits"]+=len(domain)
            heads[a] = top(local, units)
            require(len(heads[a])==K, "short global head")
            hrows[a].append([q,[x[3] for x in heads[a]]])
        valid_controls(heads)
        for a in ARMS:
            overlap = len(set(heads["H"]) & set(heads[a]))
            identity = sum(d//lengths[sid] in batch[sid]["domains"][a] for _,sid,d,_ in heads["H"])
            require(overlap==identity, "whole-shard overlap identity")
            stats[a]["H_hits"]+=overlap
            stats[a]["R3_hits"]+=len(set(heads["R3"]) & set(heads[a]))
        for a in WAVES:
            waves = [x["waves"][a] for x in batch]
            exact = [x["heads"][a] for x in batch]
            traces[a].append(demand(waves,exact,units,lengths))
    stat = {"queries":n,"sha256":{a:digest(l) for a,l in hrows.items()},
            "controls_identical":2*n, "coverage":stats,"repair":traces,
            "fallback":sum(m["sets"][s]["check"].get("fallback",0) for m in meta)}
    return stat,{a:hrows[a] for a in ARMS},texts,dfs


def merge(work):
    dirs = [work/"shards"/str(i) for i in range(N)]
    meta = [read(d/"summary.json") for d in dirs]
    require(sum(m["docs"] for m in meta)==REG["passages"], "v2 corpus size")
    for sid,m in enumerate(meta):
        require(m["shard"]==sid and m["model"]==MODEL and m["members"]==REG["tar_members_sha256"]
                and m["cutoff"]==(4096*m["docs"]+104938070)//104938071, "generation")
    out = work/"union"
    out.mkdir(exist_ok=True)
    stats, heads, df, pairs = {}, {}, {}, set()
    for s in SETS:
        st,h,t,f = by_set(dirs,meta,s)
        stats[s],heads[s]=st,h
        df.update(f)
        pairs.update((s,q,d) for a in ARMS for q,docs in h[a] for d in docs)
        (out/f"{s}.tsv").write_text("".join(f"{q}\t{txt}\n" for q,txt in t.items()),
                                   encoding="utf8", newline="\n")
    dump(out/"heads.json",heads)
    dump(out/"df.json",{"n_docs":REG["passages"],"df":df})
    (out/"pairs.tsv").write_text("".join("\t".join(z)+"\n" for z in sorted(pairs)),newline="\n")
    need = {d for _,_,d in pairs}
    with (out/"texts.jsonl").open("w",encoding="utf8",newline="\n") as dst:
        for p in dirs:
            with (p/"texts.jsonl").open(encoding="utf8") as src:
                for l in src:
                    row = json.loads(l)
                    d = str(row["id"])
                    if d in need:
                        require(isinstance(row["text"],str), "invalid body")
                        dst.write(l)
                        need.remove(d)
    require(not need,"missing evidence")
    seal = {"round":"28B","registration":"2f9290f","sets":stats,"shards":meta,
            "pairs":len(pairs),"private_hashes":{name:sha(out/name) for name in
                ("heads.json","df.json","pairs.tsv","texts.jsonl","dl21.tsv","dl22.tsv")}}
    return seal


def check_seal(work):
    public = PUBLIC/"heads.json"
    require(subprocess.check_output(["git","show","HEAD:runs/phase28b/heads.json"],cwd=ROOT)
            ==public.read_bytes(),"uncommitted list hashes")
    seal=read(public)
    for name,h in seal["private_hashes"].items():
        require(sha(work/"union"/name)==h,"private inputs changed")
    return seal


if __name__=="__main__":
    mode,work=sys.argv[1],Path(sys.argv[2]).resolve()
    require(not work.is_relative_to(ROOT),"scratch must be outside checkout")
    if mode=="unpack":
        unpack(work)
    elif mode=="merge":
        seal=merge(work)
        PUBLIC.mkdir(exist_ok=True)
        target=PUBLIC/"heads.json"
        if target.exists():
            require(read(target)==seal,"seal drift")
        else:
            dump(target,seal)
        print("Verified 14 shards, ordered controls, queries and union",seal["pairs"])
    elif mode=="check":
        check_seal(work)
    else:
        raise SystemExit("expected unpack, merge or check")
