"""E4e (LEARNED.md section 13): bytes and latency vs shard size for BM25, the learned index and the
URL field; power-law fits and the ratios extrapolated to 14M pages.

usage: python e4e_report.py RUN_DIR > RUN_DIR/summary.md   (also writes RUN_DIR/summary.json)
"""

import json
import math
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])
TARGET = 14e6


def j(name):
    f = d / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def fit(xs, ys):  # y = a * x^b, least squares in log space
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    b = sum((x - mx) * (y - my) for x, y in zip(lx, ly)) / sum((x - mx) ** 2 for x in lx)
    return math.exp(my - b * mx), b


sizes = sorted(int(m.group(1)) for f in d.glob("lsr-*-p0.4-fwdev.json") if (m := re.match(r"lsr-(\d+)-p0", f.name)))
rows = []
for n in sizes:
    bi, li, ui = j(f"bm25-{n}-prod-index"), j(f"lsr-{n}-p0.4-index"), j(f"url-{n}-prod-index")
    bt = (j(f"bm25-{n}-prod-fwdev")["mean_ms"] + j(f"bm25-{n}-prod-again-fwdev")["mean_ms"]) / 2
    lt, ut = j(f"lsr-{n}-p0.4-fwdev")["mean_ms"], j(f"url-{n}-prod-fwdev")["mean_ms"]
    shared = li["bytes"]["doc_table"] / li["docs"]
    comb = li["bytes_per_doc"] + ui["bytes_per_doc"] - shared
    rows.append({"pages": n, "bm25_bytes": bi["bytes_per_doc"], "lsr_bytes": li["bytes_per_doc"], "url_bytes": ui["bytes_per_doc"],
                 "comb_bytes": comb, "bm25_ms": bt, "lsr_ms": lt, "url_ms": ut, "comb_ms": lt + ut,
                 "bytes_ratio": comb / bi["bytes_per_doc"], "time_ratio": (lt + ut) / bt,
                 "bm25_postings": bi["postings"] / bi["docs"], "lsr_postings": li["postings"] / li["docs"]})
out = {"sizes": sizes, "rows": rows}
if len(rows) >= 2:
    xs = [r["pages"] for r in rows]
    fits = {k: fit(xs, [r[k] for r in rows]) for k in ("bm25_bytes", "comb_bytes", "bm25_ms", "lsr_ms", "url_ms", "comb_ms")}
    out["fits"] = {k: {"a": a, "b": b} for k, (a, b) in fits.items()}
    ext = {k: a * TARGET ** b for k, (a, b) in fits.items()}
    out["at_14M"] = ext
    out["bytes_ratio_14M"] = ext["comb_bytes"] / ext["bm25_bytes"]
    out["time_ratio_14M"] = ext["comb_ms"] / ext["bm25_ms"]
enc = [json.loads(l) for l in (d / "encode.log").read_text().splitlines() if l.startswith("{")] if (d / "encode.log").exists() else []
if enc:
    out["encode_pages_per_s"] = sum(e["passages"] for e in enc) / sum(e["seconds"] for e in enc)
(d / "summary.json").write_text(json.dumps(out, indent=2))

print("## E4e: size and latency vs shard size (FineWeb sample-100BT, MS MARCO dev questions)\n")
print("| Pages | BM25 B/page | Learned 40% B/page | URL B/page | Learned + URL vs BM25, bytes | BM25 ms | Learned ms | URL ms | Learned + URL vs BM25, time |")
print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for r in rows:
    print(f"| {r['pages']:,} | {r['bm25_bytes']:.1f} | {r['lsr_bytes']:.1f} | {r['url_bytes']:.1f} | {r['bytes_ratio']:.3f}x | "
          f"{r['bm25_ms']:.3f} | {r['lsr_ms']:.3f} | {r['url_ms']:.3f} | {r['time_ratio']:.3f}x |")
if "fits" in out:
    print("\nFits (y = a n^b): " + ", ".join(f"{k} b = {v['b']:.3f}" for k, v in out["fits"].items()))
    print(f"\nExtrapolated to 14M pages: bytes ratio {out['bytes_ratio_14M']:.3f}x, time ratio {out['time_ratio_14M']:.3f}x")
if enc:
    print(f"\nEncoding: {out['encode_pages_per_s']:.0f} pages/s over {sum(e['passages'] for e in enc):,} pages")
