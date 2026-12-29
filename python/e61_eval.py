"""28B. Separate the sealed list check, one fp32 inference, and one evaluation."""
import gc
import io
import math
import os
import subprocess
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

from e61_merge import ARMS, K, PUBLIC, REG, SETS, check_seal, digest
from e61_shard import ROOT, dump, read, require, sha


def judge(work):
    import torch
    from e10_models import JUDGE, JUDGE_REV
    from e19v2 import judge as infer

    seal = check_seal(work)
    out = work/"union"
    require(not (out/"judge.json").exists(), "already judged")
    require((JUDGE, JUDGE_REV)==(REG["judge"], REG["revision"]), "wrong judge")
    require(torch.cuda.is_available() and torch.get_default_dtype()==torch.float32, "need CUDA fp32")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                      JUDGE_DEVICE="cuda", JUDGE_THREADS="1")
    torch.set_num_interop_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.set_float32_matmul_precision("highest")
    free,total=torch.cuda.mem_get_info()
    require(free>2*2**30, "insufficient idle device memory")
    # Leave at least 1 GiB of the 3.5 GiB allowance for CUDA outside the PyTorch allocator.
    torch.cuda.set_per_process_memory_fraction(min(2.5*2**30,free-2**30)/total)
    start=time.monotonic()
    status={"model":JUDGE, "revision":JUDGE_REV,"device":torch.cuda.get_device_name(),
            "dtype":"fp32", "tf32":False, "torch":str(torch.__version__), "oom":[]}
    for size in (32,16,8):
        os.environ["JUDGE_BATCH"]=str(size)
        try:
            infer(out, out/"texts.jsonl", 0, 1)
            torch.cuda.synchronize()
            status.update(batch=size, elapsed_s=time.monotonic()-start,
                          peak_reserved_B=torch.cuda.max_memory_reserved(),
                          peak_allocated_B=torch.cuda.max_memory_allocated())
            break
        except torch.cuda.OutOfMemoryError:
            status["oom"].append(size)
            if size==8:
                raise
        gc.collect()
        torch.cuda.empty_cache()
    path=out/"judge-0.tsv"
    scores=load_scores(out)
    require(len(scores)==seal["pairs"],"incomplete inference")
    status.update(pairs=len(scores),sha256=sha(path))
    dump(out/"judge.json",status)
    print(status)


def load_scores(out):
    expected = [tuple(l.split()) for l in (out/"pairs.tsv").read_text().splitlines()]
    rows = [l.split() for l in (out/"judge-0.tsv").read_text().splitlines()]
    require([tuple(r[:3]) for r in rows]==expected and len(expected)==len(set(expected)), "judge key drift")
    scores = {(s,q,d):float(v) for s,q,d,v in rows}
    require(all(math.isfinite(v) for v in scores.values()),"nonfinite judge output")
    return scores


def metrics(head, logits, rel):
    from e26_matrix import evaluate_prefix
    scored = evaluate_prefix(head,K,logits,rel)
    ideal = evaluate_prefix(head,K,{d:rel.get(d,0) for d in head},rel)
    top = sorted(head,key=lambda d:-logits[d])[:10]
    pos = sum(g>=2 for g in rel.values())
    return {"ndcg":scored,"oracle":ideal,
            "recall":sum(rel.get(d,0)>=2 for d in head)/pos if pos else None,
            "unjudged":sum(d not in rel for d in top)/10}


def extract_grades(work):
    """Fetch the original packed labels only after both the Git seal and inference are complete."""
    check_seal(work)
    out=work/"union"
    require(read(out/"judge.json")["sha256"]==sha(out/"judge-0.tsv"),"unsealed logits")
    require(not (work/"evaluation.started").exists(),"already evaluated")
    url="repos/NishitVSP/searchEngine/actions/artifacts/17733485628/zip"
    data=subprocess.check_output(["gh","api",url],cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for s in SETS:
            name=f"{s}.qrels"
            require(z.getinfo(name).file_size<64_000_000,"unexpected archive")
            with (work/name).open("xb") as f:
                f.write(z.read(name))


def score(work):
    """Grades are admitted only here. Finish both sets and store anonymized metrics in one pass."""
    seal=check_seal(work)
    out=work/"union"
    judge_info=read(out/"judge.json")
    require(judge_info["sha256"]==sha(out/"judge-0.tsv"), "logit file changed")
    scores=load_scores(out)
    heads=read(out/"heads.json")
    for s,n in SETS.items():
        canonical=[q for q,_ in heads[s]["I0"]]
        require(len(canonical)==len(set(canonical))==n,"query count")
        for a in ARMS:
            rows=heads[s][a]
            require(digest(rows)==seal["sets"][s]["sha256"][a],"list hash mismatch")
            require([q for q,_ in rows]==canonical and all(len(set(ds))==len(ds)==K for q,ds in rows),
                    "panel drift")
            require(all((s,q,d) in scores for q,ds in rows for d in ds),"missing score")
        require((work/f"{s}.qrels").is_file(),"missing evaluation input")
    require(not (PUBLIC/"metrics.json").exists(),"already evaluated")
    result={"judge":judge_info,"sets":{},"grade_file_hashes":{}}
    with (work/"evaluation.started").open("x") as marker:
        marker.write("Sealed evaluation\n")
    for s in SETS:
        rel=defaultdict(dict)
        with (work/f"{s}.qrels").open(encoding="utf8") as source:
            for l in source:
                q,_,d,g=l.split()
                rel[q][d]=int(g)
        require(set(rel)=={q for q,_ in heads[s]["I0"]},"assessed roster differs")
        result["grade_file_hashes"][s]=sha(work/f"{s}.qrels")
        result["sets"][s]={a:[metrics(ds,{d:scores[(s,q,d)] for d in ds},rel[q]) for q,ds in heads[s][a]]
                           for a in ARMS}
    dump(PUBLIC/"metrics.json",result)
    print("Both sealed cohorts evaluated once")


if __name__=="__main__":
    mode,work=sys.argv[1],Path(sys.argv[2]).resolve()
    require(not work.is_relative_to(ROOT),"scratch must be outside checkout")
    {"judge":judge,"extract-grades":extract_grades,"score":score}[mode](work)
