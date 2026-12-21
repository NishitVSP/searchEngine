"""Writes PLAN.md's cost tables from cost_model.py, between the markers
<!-- cost:begin --> and <!-- cost:end -->, so the plan never drifts from the model.

usage: python python/plan_cost.py            (rewrites PLAN.md in place)
"""

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cost_model as cm  # noqa: E402

HW = {"AX102": "AX102: 16 cores, 128 GB, 2x1.92 TB NVMe, $304", "SX135": "SX135: 8x22 TB HDD, $529",
      "AX42": "AX42: 8 cores, 1 Gbit, $119", "GEX45": "GEX45: RTX PRO 4000 Blackwell, $249",
      "GPU": "hourly rented GPUs", "B2": "Backblaze B2, $6.95/TB", "cloud": "cloud"}
LABEL = {"index_bytes": "Index bytes per page, BM25 text + URL", "text_bytes": "Page text bytes per page",
         "ns_per_doc": "Time per page of an exhaustive search (ns)", "probe_frac": "Query time vs exhaustive search",
         "qps": "Queries per second", "price_mult": "Hardware price multiplier", "pages": "Pages",
         "anchor_bytes": "Link text per page", "gpu_docs_s": "Page encoder throughput (pages/s per GPU)",
         "crawler_gbps": "Crawler throughput (Gbit/s)", "training_usd": "Retraining spend",
         "fetch_bytes": "Bytes per fetch", "fetch_overhead": "Fetches per indexed page", "lsr_ns_mult": "",
         "builder_docs_s": "Index builder throughput", "link_sort_rate": "Link sorting rate",
         "links_per_page": "Outlinks per page", "head_extra_bytes": "Head-tier extra bytes", "nav_bytes": "Navigation bytes",
         "parse_pages_core_s": "Parse speed per core"}


def k(x):
    return f"${x / 1e3:,.1f}k"


def section():
    b = cm.Inputs()
    lines, tot, info = cm.bill(b)
    out = ["### Base case (generated from cost_model.py by python/plan_cost.py)", "",
           "| Line | Hardware | Count | $/month |", "|---|---|---:|---:|"]
    for name, hw, n, c in lines:
        out.append(f"| {name} | {HW.get(hw, hw)} | {n} | {c:,.0f} |")
    out += [f"| Subtotal | | | {info['subtotal']:,.0f} |", f"| Contingency {b.contingency:.0%} | | | {tot - info['subtotal']:,.0f} |",
            f"| **Total** | | | **{tot:,.0f}** |", "",
            f"Index {info['index_tb']:.1f} TB across both replicas; {info['cores_needed']:,.0f} CPU cores needed for queries; "
            f"{info['pages_per_s']:,.0f} new pages/s; crawl {info['crawl_gbps']:.2f} Gbit/s.", "",
            "### What each input would need, alone, for the total to cross $30k", "",
            "| Input | Base | Value at $30k |", "|---|---:|---:|"]
    for f, hi in [("ns_per_doc", 20), ("probe_frac", 1.0), ("qps", 100_000), ("price_mult", 5), ("pages", 1e12),
                  ("index_bytes", 5000), ("text_bytes", 50_000)]:
        be = cm.break_even(b, f, hi)
        out.append(f"| {LABEL[f]} | {getattr(b, f):,.4g} | {'no value' if be is None else ('any' if be == float('inf') else f'{be:,.4g}')} |")
    rows = []
    for f, (lo, hi) in cm.RANGES.items():
        ta, tb = cm.total(replace(b, **{f: lo})), cm.total(replace(b, **{f: hi}))
        rows.append((abs(tb - ta), f, lo, hi))
    rows.sort(reverse=True)
    out += ["", "### Where the uncertainty is", "", "| Input | Range | Swing in total |", "|---|---|---:|"]
    for sw, f, lo, hi in rows[:7]:
        out.append(f"| {LABEL.get(f) or f} | {lo:,.4g} to {hi:,.4g} | {k(sw)} |")
    out += ["", "### Cost by corpus size and load", "", "| Pages | 30 QPS | 100 QPS | 300 QPS |", "|---|---:|---:|---:|"]
    for n in (10e9, 30e9, 100e9, 200e9):
        r = [cm.total(replace(b, pages=n, head_pages=n * 0.05, qps=q)) for q in (30, 100, 300)]
        out.append(f"| {n / 1e9:g}B | " + " | ".join(k(x) for x in r) + " |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = Path(__file__).resolve().parent.parent / "PLAN.md"
    s = p.read_text(encoding="utf-8")
    a, z = s.index("<!-- cost:begin -->"), s.index("<!-- cost:end -->")
    p.write_text(s[: a + len("<!-- cost:begin -->")] + "\n" + section() + s[z:], encoding="utf-8", newline="\n")
