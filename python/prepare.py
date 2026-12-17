"""Download and convert the Phase 0 datasets into the harness's formats.

Outputs under DATA (default ~/se-data):
  fineweb/fineweb-<N>.jsonl.zst   {"id","url","text"} for the first N FineWeb sample-10BT pages
  fineweb/urls-<N>.tsv            id<TAB>url
  msmarco/passages.jsonl.zst      MS MARCO v1 passages (8.8M)
  msmarco/{dl19,dl20,dev}.tsv     queries; qrels in TREC format next to them
  nav/queries-<N>.tsv, nav/qrels-<N>.txt   navigational test built from Tranco + FineWeb homepages
Every step is skipped when its output already exists.
"""
import argparse, json, os, subprocess, sys, urllib.parse, urllib.request, zipfile
from pathlib import Path


def zst_writer(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(["zstd", "-q", "-f", "-T0", "-3", "-o", str(path)], stdin=subprocess.PIPE)
    return proc


def convert_part(job):
    """Rows [0, limit) of one parquet file -> part files, ids starting at `first`."""
    local, first, limit, out, urls = job
    import pyarrow.parquet as pq
    proc = zst_writer(Path(out))
    i = first
    with open(urls, "w", encoding="utf-8") as uf:
        for batch in pq.ParquetFile(local).iter_batches(batch_size=20_000, columns=["url", "text"]):
            for url, text in zip(batch.column("url").to_pylist(), batch.column("text").to_pylist()):
                if i - first >= limit:
                    break
                proc.stdin.write((json.dumps({"id": i, "url": url, "text": text}, ensure_ascii=False) + "\n").encode())
                uf.write(f"{i}\t{url}\n")
                i += 1
    proc.stdin.close(); proc.wait()
    return i - first


def fineweb(data: Path, n: int, workers: int = 2):
    """First n pages of FineWeb sample-10BT, ids 0..n-1 in file order. Files are downloaded and
    converted in parallel; zstd frames and URL lists are concatenated in order. Each converter
    holds a ~1 GB parquet row group (~1.8 GB RSS), so 2 workers fit in 8 GB of RAM."""
    out = data / "fineweb" / f"fineweb-{n}.jsonl.zst"
    urls = data / "fineweb" / f"urls-{n}.tsv"
    if out.exists() and urls.exists():
        print(f"fineweb: {out} exists"); return
    from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
    import pyarrow.parquet as pq
    from huggingface_hub import HfApi, hf_hub_download
    files = sorted(f.path for f in HfApi().list_repo_tree("HuggingFaceFW/fineweb", path_in_repo="sample/10BT", repo_type="dataset")
                   if f.path.endswith(".parquet"))
    get = lambda name: hf_hub_download("HuggingFaceFW/fineweb", name, repo_type="dataset", local_dir=data / "fineweb" / "parquet")
    # About 1M pages per file: fetch that many in parallel, then more one at a time if short.
    est = min(len(files), max(1, -(-n // 1_000_000)))
    with ThreadPoolExecutor(workers) as ex:
        local = list(ex.map(get, files[:est]))
    count = lambda p: pq.ParquetFile(p).metadata.num_rows
    have = sum(count(p) for p in local)
    while have < n and est < len(files):
        local.append(get(files[est]))
        have += count(local[-1])
        est += 1
    jobs, first = [], 0
    for k, path in enumerate(local):
        if first >= n:
            break
        rows = min(pq.ParquetFile(path).metadata.num_rows, n - first)
        part = out.with_name(f"{out.name}.part{k:03d}")
        jobs.append((path, first, rows, str(part), str(part) + ".urls"))
        first += rows
    if first < n:
        raise SystemExit(f"fineweb: only {first} pages in the first {est} files")
    print(f"fineweb: converting {len(jobs)} files with {workers} workers")
    with ProcessPoolExecutor(workers) as ex:
        done = sum(ex.map(convert_part, jobs))
    # Write to temporary names and rename at the end, so an interrupted run leaves no partial corpus.
    tmp_out, tmp_urls = out.with_name(out.name + ".tmp"), urls.with_name(urls.name + ".tmp")
    with open(tmp_out, "wb") as fo, open(tmp_urls, "w", encoding="utf-8") as fu:
        for _, _, _, part, purls in jobs:
            with open(part, "rb") as f:
                while chunk := f.read(1 << 24):
                    fo.write(chunk)
            fu.write(Path(purls).read_text(encoding="utf-8"))
            os.remove(part); os.remove(purls)
    os.replace(tmp_urls, urls)
    os.replace(tmp_out, out)
    print(f"fineweb: wrote {done} pages to {out}")


def msmarco(data: Path):
    import ir_datasets
    d = data / "msmarco"
    passages = d / "passages.jsonl.zst"
    if not passages.exists():
        proc = zst_writer(passages)
        for i, doc in enumerate(ir_datasets.load("msmarco-passage").docs_iter()):
            proc.stdin.write((json.dumps({"id": int(doc.doc_id), "url": "", "text": doc.text}, ensure_ascii=False) + "\n").encode())
            if (i + 1) % 2_000_000 == 0:
                print(f"msmarco: {i + 1} passages")
        proc.stdin.close(); proc.wait()
    for name, ds in [("dl19", "msmarco-passage/trec-dl-2019/judged"), ("dl20", "msmarco-passage/trec-dl-2020/judged"),
                     ("dev", "msmarco-passage/dev/small")]:
        q, r = d / f"{name}.tsv", d / f"{name}.qrels"
        if q.exists() and r.exists():
            continue
        dataset = ir_datasets.load(ds)
        with open(q, "w", encoding="utf-8") as f:
            for query in dataset.queries_iter():
                f.write(f"{query.query_id}\t{query.text}\n")
        with open(r, "w", encoding="utf-8") as f:
            for qr in dataset.qrels_iter():
                f.write(f"{qr.query_id} 0 {qr.doc_id} {qr.relevance}\n")
        print(f"msmarco: wrote {q.name} and {r.name}")


def tranco(data: Path) -> Path:
    csv = data / "tranco" / "top-1m.csv"
    if not csv.exists():
        csv.parent.mkdir(parents=True, exist_ok=True)
        z = csv.parent / "top-1m.csv.zip"
        req = urllib.request.Request("https://tranco-list.eu/top-1m.csv.zip", headers={"User-Agent": "se-bench/0.1"})
        with urllib.request.urlopen(req, timeout=120) as r, open(z, "wb") as f:
            f.write(r.read())
        with zipfile.ZipFile(z) as zf:
            zf.extract("top-1m.csv", csv.parent)
    return csv


def nav(data: Path, n: int, max_targets: int = 1000):
    q_out, r_out = data / "nav" / f"queries-{n}.tsv", data / "nav" / f"qrels-{n}.txt"
    if q_out.exists() and r_out.exists():
        print(f"nav: {q_out} exists"); return
    rank = {}
    for line in open(tranco(data), encoding="utf-8"):
        r, dom = line.strip().split(",", 1)
        rank[dom.lower()] = int(r)
    homes = {}
    for line in open(data / "fineweb" / f"urls-{n}.tsv", encoding="utf-8"):
        doc, url = line.rstrip("\n").split("\t", 1)
        u = urllib.parse.urlsplit(url)
        host = (u.hostname or "").lower().removeprefix("www.")
        if u.path in ("", "/") and not u.query and host in rank:
            homes.setdefault(host, []).append(doc)
    targets = sorted(homes, key=rank.get)[:max_targets]
    q_out.parent.mkdir(parents=True, exist_ok=True)
    with open(q_out, "w", encoding="utf-8") as fq, open(r_out, "w", encoding="utf-8") as fr:
        for host in targets:
            label = host.split(".")[0]          # "github.com" -> "github"
            fq.write(f"{host}\t{label}\n")
            for doc in homes[host]:
                fr.write(f"{host} 0 {doc} 1\n")
    print(f"nav: {len(targets)} navigational targets with a homepage in the corpus")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path.home() / "se-data")
    ap.add_argument("--pages", type=int, default=1_000_000)
    ap.add_argument("--skip-msmarco", action="store_true")
    a = ap.parse_args()
    os.environ.setdefault("IR_DATASETS_HOME", str(a.data / "ir_datasets"))
    fineweb(a.data, a.pages)
    nav(a.data, a.pages)
    if not a.skip_msmarco:
        msmarco(a.data)
