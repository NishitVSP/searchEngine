"""Queries for the Phase 3 shards, written to OUT_DIR:
  dev.tsv          MS MARCO dev (small) queries, qid<TAB>text: the latency and overlap workload
  nav.tsv          navigational queries for the top Tranco domains: qid = domain, text = its label
                   ("github.com" -> "github"); the merge step keeps those whose homepage is in the
                   corpus, so shards need not know the corpus
  tranco.tsv       domain<TAB>rank for the same domains

usage: phase3_setup.py OUT_DIR [--domains 10000]
"""
import argparse, io, os, urllib.request, zipfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--domains", type=int, default=10_000)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    import ir_datasets
    with open(a.out / "dev.tsv", "w", encoding="utf-8") as f:
        for q in ir_datasets.load("msmarco-passage/dev/small").queries_iter():
            f.write(f"{q.query_id}\t{q.text}\n")

    req = urllib.request.Request("https://tranco-list.eu/top-1m.csv.zip", headers={"User-Agent": "se-bench/0.1"})
    with urllib.request.urlopen(req, timeout=300) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    seen = set()
    with open(a.out / "nav.tsv", "w", encoding="utf-8") as fq, open(a.out / "tranco.tsv", "w", encoding="utf-8") as fr:
        for line in io.TextIOWrapper(z.open("top-1m.csv"), encoding="utf-8"):
            rank, dom = line.strip().split(",", 1)
            dom = dom.lower().removeprefix("www.")
            if dom in seen:
                continue
            seen.add(dom)
            fq.write(f"{dom}\t{dom.split('.')[0]}\n")
            fr.write(f"{dom}\t{rank}\n")
            if len(seen) >= a.domains:
                break
    print({p.name: sum(1 for _ in open(p, encoding="utf-8")) for p in a.out.glob("*.tsv")})


if __name__ == "__main__":
    os.environ.setdefault("IR_DATASETS_HOME", str(Path.home() / ".ir_datasets"))
    main()
