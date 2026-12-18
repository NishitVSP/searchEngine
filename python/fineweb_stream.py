"""Stream FineWeb pages as JSONL to stdout, to pipe into `se index --corpus /dev/stdin`.

Reads files [first, first + count) of a FineWeb sample folder (sorted by name). The next file
downloads while the current one is read, and each parquet is deleted once read, so peak disk is
about two files (~4.3 GB) and the corpus is never stored. Page ids are global,
file_index * 10_000_000 + row, so shards built from different files never collide.

Also writes the corpus's homepages (id<TAB>host) for the navigational test, and a JSON summary.
With --site-fields each page also gets the site, home and homet fields of sitefields.py
(--pop: Common Crawl popularity ranks for the home fields).

usage: fineweb_stream.py --first 0 --count 5 --tmp DIR --homepages FILE --stats FILE > corpus.jsonl
"""
import argparse, json, os, queue, sys, threading, time, urllib.parse
from pathlib import Path

REPO = "HuggingFaceFW/fineweb"
ID_STRIDE = 10_000_000  # > rows in any FineWeb parquet file (~1M)


def homepage_host(url: str):
    """Host of a site's front page (path "/" or empty, no query), without "www."; else None."""
    u = urllib.parse.urlsplit(url)
    if u.path in ("", "/") and not u.query:
        return (u.hostname or "").lower().removeprefix("www.") or None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="sample/100BT")
    ap.add_argument("--first", type=int, required=True, help="index of the first file")
    ap.add_argument("--count", type=int, required=True, help="number of files")
    ap.add_argument("--limit", type=int, default=0, help="stop after this many pages (0: all)")
    ap.add_argument("--tmp", type=Path, required=True)
    ap.add_argument("--homepages", type=Path, required=True)
    ap.add_argument("--stats", type=Path, required=True)
    ap.add_argument("--keep", action="store_true", help="keep the parquet files (already-downloaded data)")
    ap.add_argument("--site-fields", action="store_true", help="add the site, home and homet fields")
    ap.add_argument("--pop", type=Path, help="domain<TAB>rank (sitefields.py pop)")
    a = ap.parse_args()
    sf = None
    if a.site_fields:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from sitefields import SiteFields, load_pop
        sf = SiteFields(load_pop(a.pop) if a.pop else None)

    import pyarrow.parquet as pq
    from huggingface_hub import HfApi, hf_hub_download

    files = sorted(f.path for f in HfApi().list_repo_tree(REPO, path_in_repo=a.path, repo_type="dataset")
                   if f.path.endswith(".parquet"))
    chosen = list(enumerate(files))[a.first:a.first + a.count]
    if len(chosen) < a.count:
        sys.exit(f"only {len(files)} files under {a.path}")

    # Download one file ahead of the reader.
    ready: queue.Queue = queue.Queue(maxsize=1)

    def fetch():
        try:
            for idx, name in chosen:
                for attempt in range(5):
                    try:
                        ready.put((idx, name, hf_hub_download(REPO, name, repo_type="dataset", local_dir=a.tmp)))
                        break
                    except Exception as e:  # network hiccups: retry with backoff
                        if attempt == 4:
                            raise
                        print(f"download {name} failed ({e}); retrying", file=sys.stderr)
                        time.sleep(30 * (attempt + 1))
        except Exception as e:
            ready.put(e)
        ready.put(None)

    threading.Thread(target=fetch, daemon=True).start()

    try:  # hand freed Arrow memory back to the OS at once (the laptop has 7.7 GB)
        import pyarrow as pa
        pa.jemalloc_set_decay_ms(0)
    except Exception:
        pass
    out = sys.stdout.buffer
    pages, text_bytes, homes, t0 = 0, 0, 0, time.time()
    done = False
    with open(a.homepages, "w", encoding="utf-8") as hf:
        while not done:
            item = ready.get()
            if item is None:
                break
            if isinstance(item, Exception):
                raise item
            idx, name, local = item
            row = 0
            # stream column pages instead of whole row groups, so memory stays ~100s of MB
            pf = pq.ParquetFile(local, pre_buffer=False, buffer_size=1 << 22)
            for batch in pf.iter_batches(batch_size=4_000, columns=["url", "text"], use_threads=False):
                for url, text in zip(batch.column("url").to_pylist(), batch.column("text").to_pylist()):
                    doc = idx * ID_STRIDE + row
                    row += 1
                    rec = {"id": doc, "url": url, "text": text}
                    if sf is not None:
                        rec.update(sf.fields(url))
                    out.write((json.dumps(rec, ensure_ascii=False) + "\n").encode())
                    pages += 1
                    text_bytes += len(text)
                    if (host := homepage_host(url)) is not None:
                        hf.write(f"{doc}\t{host}\n")
                        homes += 1
                    if a.limit and pages >= a.limit:
                        done = True
                        break
                if done:
                    break
            if not a.keep:
                os.remove(local)
            print(f"{name}: {row} pages, {pages} total, {time.time() - t0:.0f} s", file=sys.stderr)
    out.flush()
    a.stats.write_text(json.dumps({"path": a.path, "first_file": a.first, "files": [n for _, n in chosen],
                                   "pages": pages, "text_bytes": text_bytes, "homepages": homes,
                                   "seconds": round(time.time() - t0, 1)}, indent=1))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # the indexer stopped reading (e.g. --limit); not an error
        os._exit(0)
