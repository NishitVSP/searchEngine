"""MS MARCO documents for the navigational experiment (NAVIGATION.md, E1).

  stream --roots ROOTS [--site-fields] [--pop FILE] [--anchors]  > corpus.jsonl
      All 3.2M documents as JSONL for `se index --corpus /dev/stdin`: id = the number in
      "D1234", text = title + body, url, and optionally the site/home/homet fields
      (sitefields.py) and anchor (the anchor texts of msmarco-document/anchor-text, joined).
      ROOTS gets id<TAB>host for documents whose URL is a site root.
  queries OUT_DIR --roots ROOTS
      dl19, dl20: TREC DL 2019/2020 document queries with judgments
      dev:        MS MARCO document dev queries (one relevant document each)
      orcas-dev, orcas-test: navigational ORCAS queries, those whose clicked documents include
                  a site root; relevant = the clicked roots. Split by query-id hash into dev
                  and test, 5,000 each (the 5,000 with the smallest hash).
      Each as NAME.tsv (qid<TAB>text) and NAME.qrels (TREC format, numeric doc ids).
"""
import argparse, hashlib, json, os, sys, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def num(doc_id: str) -> int:
    return int(doc_id.lstrip("D"))


def is_root(url: str) -> str:
    """The host if `url` is a site root (path "" or "/", no query), else ""."""
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return ""
    if u.path in ("", "/") and not u.query and u.hostname:
        return u.hostname.lower().removeprefix("www.")
    return ""


def stream(a):
    import ir_datasets
    sf = None
    if a.site_fields:
        sys.path.insert(0, str(HERE))
        from sitefields import SiteFields, load_pop
        sf = SiteFields(load_pop(a.pop) if a.pop else None)
    anchors = {}
    if a.anchors:
        for d in ir_datasets.load("msmarco-document/anchor-text").docs_iter():
            anchors[num(d.doc_id)] = " ".join(d.anchors)
        print(f"anchors for {len(anchors)} documents", file=sys.stderr)
    out = sys.stdout.buffer
    n = 0
    with open(a.roots, "w", encoding="utf-8") as fr:
        for d in ir_datasets.load("msmarco-document").docs_iter():
            i = num(d.doc_id)
            rec = {"id": i, "url": d.url, "text": f"{d.title}\n{d.body}"}
            if sf is not None:
                rec.update(sf.fields(d.url))
            if a.anchors:
                rec["anchor"] = anchors.get(i, "")
            out.write((json.dumps(rec, ensure_ascii=False) + "\n").encode())
            if host := is_root(d.url):
                fr.write(f"{i}\t{host}\n")
            n += 1
            if a.limit and n >= a.limit:
                break
    out.flush()
    print(f"{n} documents", file=sys.stderr)


def write_set(out: Path, name: str, queries, qrels):
    with open(out / f"{name}.tsv", "w", encoding="utf-8") as f:
        for qid, text in queries:
            f.write(f"{qid}\t{' '.join(text.split())}\n")
    with open(out / f"{name}.qrels", "w", encoding="utf-8") as f:
        for qid, doc, rel in qrels:
            f.write(f"{qid} 0 {doc} {rel}\n")
    print(f"{name}: {len(queries)} queries, {len(qrels)} judgments", file=sys.stderr)


def queries(a):
    import ir_datasets
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, ds in [("dl19", "msmarco-document/trec-dl-2019/judged"), ("dl20", "msmarco-document/trec-dl-2020/judged"),
                     ("dev", "msmarco-document/dev")]:
        d = ir_datasets.load(ds)
        write_set(out, name, [(q.query_id, q.text) for q in d.queries_iter()],
                  [(r.query_id, num(r.doc_id), r.relevance) for r in d.qrels_iter()])
    roots = {}
    for line in open(a.roots, encoding="utf-8"):
        i, host = line.rstrip("\n").split("\t")
        roots[int(i)] = host
    orcas = ir_datasets.load("msmarco-document/orcas")
    clicked = {}
    for r in orcas.qrels_iter():
        i = num(r.doc_id)
        if i in roots:
            clicked.setdefault(r.query_id, set()).add(i)
    h = lambda q: hashlib.md5(q.encode()).hexdigest()
    split = {"orcas-dev": [], "orcas-test": []}
    for q in sorted(clicked, key=h):
        s = "orcas-dev" if int(h(q)[-1], 16) % 2 == 0 else "orcas-test"
        if len(split[s]) < a.per_split:
            split[s].append(q)
    want = {q: s for s, qs in split.items() for q in qs}
    texts = {q.query_id: q.text for q in orcas.queries_iter() if q.query_id in want}
    print(f"orcas: {len(clicked)} queries clicked a site root", file=sys.stderr)
    for s, qs in split.items():
        write_set(out, s, [(q, texts[q]) for q in qs if q in texts],
                  [(q, d, 1) for q in qs if q in texts for d in sorted(clicked[q])])


if __name__ == "__main__":
    os.environ.setdefault("IR_DATASETS_HOME", str(Path.home() / ".ir_datasets"))
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("stream")
    p.add_argument("--roots", required=True)
    p.add_argument("--site-fields", action="store_true")
    p.add_argument("--pop")
    p.add_argument("--anchors", action="store_true")
    p.add_argument("--limit", type=int, default=0, help="stop after this many documents (0: all)")
    q = sub.add_parser("queries")
    q.add_argument("out")
    q.add_argument("--roots", required=True)
    q.add_argument("--per-split", type=int, default=5000)
    a = ap.parse_args()
    try:
        stream(a) if a.cmd == "stream" else queries(a)
    except BrokenPipeError:
        os._exit(0)
