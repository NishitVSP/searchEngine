"""Small offline integration test for the two strict U routes, capture and independent audit."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(binary):
    with tempfile.TemporaryDirectory(prefix="served28-") as tmp:
        w = Path(tmp)
        idx = w / "idx"
        def invoke(*args, expect=True):
            p = subprocess.run([str(binary), *map(str, args)], cwd=ROOT, capture_output=True, text=True, timeout=120)
            if (p.returncode == 0) != expect:
                raise RuntimeError(f"unexpected {args[0]} status {p.returncode} {p.stderr[-400:]}")
            return p.stdout

        with (w/"pages.jsonl").open("w",encoding="utf8",newline="\n") as f:
            for i in range(6400):
                text = "alpha beta gamma words " * (i%4+1) + ("fish" if i%11 else "cat") + " two"
                print(json.dumps({"id":i,"url":f"local/{i}","text":text}),file=f)
        with (w/"req").open("w", encoding="utf8",newline="\n") as f:
            for i in range(10):
                print(json.dumps({"ord":i,"route":list(range(64)),"q":"fish alpha cat" if i%2 else "alpha beta","budget":4}),file=f)
        invoke("index","--corpus",w/"pages.jsonl","--out",idx,"--field","text:1:0.4","--threads",2)
        invoke("range-stats","--index",idx,"--ranges",64,"--min-df",4096)
        invoke("e31-manifest","--index",idx,"--ranges",64)
        common = ["--index",idx,"--manifest",idx/"e31-manifest.json","--stamp",w/"stamp"]
        invoke("e38-verify",*common)
        invoke("e40-sidecar","--index",idx,"--ranges",64)
        invoke("e42-manifest","--index",idx)
        model = ROOT/"runs/phase27c/models/I-full.txt"
        for label, flags in (("R",[]), ("I",["--champion-manifest",idx/"rc40-64.manifest.json","--route-model",model])):
            import shlex
            server = shlex.join(list(map(str,[binary,"e38-serve","--floor","--engine","u","--workers",2,
                                               "--summary",w/"srv",*common,*flags])))
            subprocess.run([sys.executable,"-B",str(ROOT/"python/e38_load.py"),"run","--server",server,"--requests",w/"req",
                            "--warm",w/"req","--mode","closed:2","--out",w/"out","--summary",w/"sum","--summary-in",
                            w/"srv","--capture",w/"wire"],check=True,timeout=120,stdout=subprocess.DEVNULL)
            args = ["e58-audit", *common,*flags,"--requests",w/"req","--replies",w/"wire"]
            res = json.loads(invoke(*args))
            if res["mismatches"] or res["requests"] != 10 or res["outside_160"] == 0:
                raise ValueError(f"bad wire fixture {label}")
            frames = [json.loads(line) for line in (w/"wire").read_text().splitlines()]
            frames[0]["retained"][-1][1] += 1
            (w/"wire").write_text("".join(json.dumps(x)+"\n" for x in frames), newline="\n")
            invoke(*args,expect=False)
        (w/"wrong").write_bytes(model.read_bytes()[:-1])
        invoke("e38-serve","--floor",*common,"--champion-manifest",idx/"rc40-64.manifest.json",
               "--route-model",w/"wrong",expect=False)
        # A private E61 export uses exact scores over the served I0 domain.
        (w/"qs").write_text("a\tfish alpha cat\nb\talpha beta\n")
        (w/"rt").write_text("".join(q+"\t"+",".join(map(str,range(64)))+"\n" for q in "ab"))
        for b in (4,7):
            (w/str(b)).write_text(f"a\t{b}\nb\t{b}\n")
        result = json.loads(invoke("e48-check","--index",idx,"--manifest",idx/"e31-manifest.json",
                                   "--queries",w/"qs","--route",w/"rt","--budgets",w/"4",
                                   "--ref-budgets",w/"7","--model",model,"--exact-out",w/"hits","--web",0))
        rows = [json.loads(line) for line in (w/"hits").read_text().splitlines()]
        if not result["clean"] or [r["ord"] for r in rows] != [0,1] or not all(
                len(r["domain"]) == 4 and len(r["native"]) == 7 and len(r["b0"]) == 160
                and r["I0"][0] and r["R3"][0] for r in rows):
            raise ValueError("E61 export")
    print("E58 U and I0 wire checks passed, altered replies and wrong model refused")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    run(parser.parse_args().binary.resolve())
