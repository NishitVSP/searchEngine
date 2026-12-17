"""Print the Phase 1 report from a run directory written by scripts/phase1.sh, and save summary.json.

usage: phase1_report.py OUT_DIR
"""
import json, sys, time
from pathlib import Path


def load(out: Path, name: str):
    p = out / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


def main(out: Path):
    rep = {p.stem: json.loads(p.read_text()) for p in sorted(out.glob("*.json")) if p.name != "summary.json"}
    rep["created"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out / "summary.json").write_text(json.dumps(rep, indent=1))

    print("\n=== Phase 1: our engine (se) ===")
    for corpus in ("msmarco", "fineweb"):
        m = rep.get(f"{corpus}-index")
        if not m:
            continue
        n, b = m["docs"], m["bytes"]
        parts = ", ".join(f"{k} {v / n:.1f}" for k, v in b.items())
        print(f"{corpus}: {n:,} pages, {m['postings'] / n:.0f} postings/page, {m['bytes_per_doc']:.1f} bytes/page ({parts})")
        print(f"  build {m['build']['docs_per_second']:,.0f} pages/s on {m['build']['threads']} threads "
              f"(invert {m['build']['invert_seconds']:.0f} s, merge {m['build']['merge_seconds']:.0f} s, {m['build']['runs']} runs)")

    pm = rep.get("pisa-msmarco-index")
    if pm:
        n = pm["docs"]
        print(f"PISA msmarco: {pm['bytes_per_doc']:.1f} bytes/page (" + ", ".join(f"{k} {v / n:.1f}" for k, v in pm["bytes"].items())
              + f"), built in {pm['build_seconds']:.0f} s (parsing limited to 4 threads to fit 8 GB)")

    print("\nQuality (BM25, k1=0.9, b=0.4)       nDCG@10   MRR@10   R@1000")
    anserini = {"dl19": (0.5058, None, 0.7501), "dl20": (0.4796, None, 0.7863), "dev": (None, 0.1840, 0.8526)}
    for s in ("dl19", "dl20", "dev"):
        for eng in ("msmarco", "pisa-msmarco"):
            q = rep.get(f"{eng}-{s}.quality")
            if q:
                label = "se" if eng == "msmarco" else "PISA"
                print(f"  {s.upper():5} {label:5}                          {q['nDCG@10']:.4f}   {q['MRR@10']:.4f}   {q['R@1000']:.4f}")
        a = anserini[s]
        fmt = lambda x: f"{x:.4f}" if x is not None else "  -   "
        print(f"  {s.upper():5} Anserini (published)            {fmt(a[0])}   {fmt(a[1])}   {fmt(a[2])}")

    print("\nLatency, top-10, one thread (mean / p50 / p99 ms; ns per page = mean / pages)")
    for name in sorted(k for k in rep if k.startswith(("msmarco-dl", "msmarco-dev", "fineweb-dev", "fineweb-nav"))):
        r = rep[name]
        if not isinstance(r, dict) or "throughput_qps" not in r:
            continue
        print(f"  {name:28} {r['mean_ms']:7.2f} {r['p50_ms']:7.2f} {r['p99_ms']:7.2f}   {r['ns_per_doc']:.3f} ns/page"
              f"   {r['throughput_qps']:,.0f} QPS on {r['threads']} threads")
    for name in sorted(k for k in rep if k.startswith("pisa-") and k.endswith("-latency")):
        r = rep[name]
        print(f"  {name:28} {r['mean_ms']:7.2f} {r['p50_ms']:7.2f} {r['p99_ms']:7.2f}   {r['ns_per_doc']:.3f} ns/page")

    nav = rep.get("fineweb-nav.quality")
    if nav:
        print(f"\nNavigational hit@1 on FineWeb: {nav['hit@1']:.3f} over {nav['targets']} Tranco homepages")

    sb = rep.get("store-bench")
    if sb:
        print(f"\nText store ({sb['corpus_pages']:,} pages, every 20th measured)")
        print("  codec      level  dict MB  bytes/page  ratio  MB/s/core  decode us/page")
        for r in sb["rows"]:
            print(f"  {r['codec']:10} {r['level']:5}  {r['dict_bytes'] / 2**20:7.0f}  {r['bytes_per_page']:10.0f}  "
                  f"{r['ratio']:5.2f}  {r['compress_mb_s_per_core']:9.1f}  {r['decode_us_per_page']:14.1f}")
    print(f"\nFull report: {out / 'summary.json'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
