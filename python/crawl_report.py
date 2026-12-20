"""E6a (CRAWL.md): merge the per-file replay results and the index counts into one summary.

usage: python crawl_report.py RESULTS_DIR > summary.md   (also writes RESULTS_DIR/summary.json)
"""

import json
import statistics
import sys
from pathlib import Path

d = Path(sys.argv[1])
hosts = d / "hosts-replay.json"
if hosts.exists():
    h = json.loads(hosts.read_text())["by_host"]
    sel = json.loads((d / "hosts.json").read_text())
    print(f"## E6b: link text deduped within a site ({h['hosts']} hosts, {h['pages']:,} pages, "
          f"from {sel['draws']} draws in {sel['index_file'].rsplit('/', 1)[-1]})\n")
    print("| Measure (mean over hosts) | Measured | Predicted |\n|---|---:|---:|")
    print(f"| Control, raw link text per page | {h['raw_per_page_mean_over_hosts']:,.0f} | 1,500-2,500 |")
    print(f"| Deduped within the site, raw | {h['dedup_raw_per_page_mean_over_hosts']:,.0f} | 300-1,000 |")
    print(f"| Deduped within the site, zstd | {h['dedup_zstd_per_page_mean_over_hosts']:,.0f} | 150-500 |")
    print(f"| Share left after deduping | {h['kept_share_mean_over_hosts']:.1%} | 15-50% |")
    print(f"\nPage-weighted: control {h['raw_per_page_page_weighted']:,.0f}, deduped {h['dedup_raw_per_page_page_weighted']:,.0f} raw; "
          f"zstd ratio {h['dedup_zstd_ratio']:.3f}\n")
reps = [json.loads(p.read_text()) for p in sorted(d.glob("replay-*.json"))]
if not reps:
    sys.exit(0)
idx = json.loads((d / "index.json").read_text()) if (d / "index.json").exists() else None
sort = json.loads((d / "sort.json").read_text()) if (d / "sort.json").exists() else None

S = lambda k: sum(r[k] for r in reps)
resp, html = S("responses"), S("html_pages")
parsed = html - S("html_parse_errors")


def w(group, key):  # mean over parsed HTML pages, weighted by each file's pages
    return sum(r[group][key] * (r["html_pages"] - r["html_parse_errors"]) for r in reps) / parsed


enc = {}
for r in reps:
    for k, v in r["wire_encodings"].items():
        enc[k] = enc.get(k, 0) + v
dup = S("dup_exact_html") / html
m = {
    "files": len(reps),
    "responses": resp,
    "html_pages": html,
    "html_share": html / resp,
    "truncated_share": S("truncated") / resp,
    "wire_encoding_share": {k: v / resp for k, v in sorted(enc.items())},
    "fetch_bytes_mean": sum(r["bytes"]["wire_sum"] for r in reps) / resp,
    "headers_mean": sum(r["bytes"]["headers_mean"] * r["responses"] for r in reps) / resp,
    "html_wire_mean": sum(r["bytes"]["html_wire_mean"] * r["html_pages"] for r in reps) / html,
    "html_wire_median_of_files": statistics.median(r["bytes"]["html_wire_median"] for r in reps),
    "html_payload_mean": sum(r["bytes"]["html_payload_mean"] * r["html_pages"] for r in reps) / html,
    "dup_exact_share": dup,
    "near_dup_share": S("near_dup_html") / max(S("simhash_pages"), 1),
    "links_per_page": w("links", "per_page"),
    "unique_links_per_page": w("links", "unique_per_page"),
    "unique_external_per_page": w("links", "unique_external_per_page"),
    "anchor_pairs_per_page": w("anchors", "pairs_per_page"),
    "anchor_raw_bytes_per_page": w("anchors", "raw_bytes_per_page"),
    "anchor_raw_external_bytes_per_page": w("anchors", "raw_external_bytes_per_page"),
    "anchor_zstd_bytes_per_page": w("anchors", "zstd_text_bytes_per_page"),
    "urls_discovered_per_page": sum(r["urls_discovered_per_page"] * (r["html_pages"] - r["html_parse_errors"]) for r in reps) / parsed,
    "html_pages_per_s_core": parsed / sum(r["time"]["html_s"] for r in reps),
    "read_and_html_pages_per_s_core": parsed / sum(r["time"]["html_s"] + r["time"]["read_s"] for r in reps),
    "html_pages_per_s_core_by_file": [round(r["time"]["html_pages_per_s"]) for r in reps],
}
m["external_share"] = m["unique_external_per_page"] / m["unique_links_per_page"]
if idx:
    m["index"] = idx
    m["fetch_overhead"] = idx["fetches_per_capture"] / (1 - dup)
if sort:
    m["sort"] = sort
    m["link_sort_rate_ax102"] = sort["parallel_records_per_s"] * 2
(d / "summary.json").write_text(json.dumps(m, indent=2))

print(f"## E6a: Common Crawl replay ({m['files']} WARC files, {resp:,} fetches, {html:,} HTML pages)\n")
rows = [
    ("Bytes per successful fetch, mean (headers + payload as sent)", f"{m['fetch_bytes_mean']:,.0f}", "20,000-40,000"),
    ("HTML pages: bytes on the wire, mean / median of files", f"{m['html_wire_mean']:,.0f} / {m['html_wire_median_of_files']:,.0f}", ""),
    ("HTML pages: decoded payload, mean", f"{m['html_payload_mean']:,.0f}", ""),
    ("HTML share of successful fetches", f"{m['html_share']:.1%}", "90-99%"),
    ("Fetches per successful capture (index)", f"{idx['fetches_per_capture']:.3f}" if idx else "-", "1.25-1.7"),
    ("Exact duplicates within a file, share of HTML pages", f"{dup:.2%}", "0.5-5%"),
    ("Near-duplicates within a file (SimHash ≤ 3 bits)", f"{m['near_dup_share']:.2%}", ""),
    ("Links per HTML page, all / unique targets", f"{m['links_per_page']:.1f} / {m['unique_links_per_page']:.1f}", "60-140 unique"),
    ("Share of unique targets on another host", f"{m['external_share']:.1%}", "15-35%"),
    ("Link text per page, raw (unique target + text)", f"{m['anchor_raw_bytes_per_page']:,.0f}", "800-2,500"),
    ("Link text per page, other hosts only, raw", f"{m['anchor_raw_external_bytes_per_page']:,.0f}", ""),
    ("Link text per page, zstd", f"{m['anchor_zstd_bytes_per_page']:,.0f}", "200-800"),
    ("URLs discovered per page within a file", f"{m['urls_discovered_per_page']:.1f}", "3-15"),
    ("HTML step, pages/s on one runner core", f"{m['html_pages_per_s_core']:,.0f}", "200-800"),
    ("Reading + HTML step, pages/s on one core", f"{m['read_and_html_pages_per_s_core']:,.0f}", ""),
    ("Link sort, records/s on the runner", f"{sort['parallel_records_per_s']:,.0f} ({sort['threads']} threads)" if sort else "-", "≥ 20M"),
]
print("| Measure | Measured | Predicted |\n|---|---:|---:|")
for a, b, c in rows:
    print(f"| {a} | {b} | {c} |")
print(f"\nWire encodings: " + ", ".join(f"{k} {v:.1%}" for k, v in m["wire_encoding_share"].items()) + f"; truncated {m['truncated_share']:.2%}")
if idx:
    print(f"\nIndex rows: " + ", ".join(f"{k} {v:,}" for k, v in idx["rows"].items()))
    print("crawldiagnostics status (2 files): " + ", ".join(f"{k} {v:.1%}" for k, v in idx["crawldiagnostics_status_share_2_files"].items()))
    print(f"\nfetch_overhead = {idx['fetches_per_capture']:.3f} / (1 - {dup:.4f}) = {m['fetch_overhead']:.3f}")
print(f"HTML step per file (pages/s): {m['html_pages_per_s_core_by_file']}")
